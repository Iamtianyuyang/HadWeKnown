"""LLM Provider 测试：rule_based（确定性）与 openai（mock 客户端）。

openai provider 通过替换 AsyncOpenAI 客户端模拟：缓存命中、重试、429 退避、
熔断、限流、批量、全部失败等路径。
"""

from __future__ import annotations

import asyncio

import pytest

from backend.config.settings import LLMProviderConfig
from backend.llm.base import LLMResponse
from backend.llm.cache import SemanticCache
from backend.llm.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError
from backend.llm.providers.rule_based import RuleBasedProvider
from backend.llm.rate_limiter import TokenBucketRateLimiter

# 触发注册
import backend.llm.providers.openai  # noqa: F401
from backend.llm.providers.openai import OpenAIProvider


# === RuleBasedProvider ===

class TestRuleBasedProvider:
    @pytest.fixture
    def llm(self):
        config = LLMProviderConfig(provider="rule_based", api_key="", base_url="", model="test")
        return RuleBasedProvider(config=config)

    @pytest.mark.asyncio
    async def test_deterministic_same_prompt(self, llm):
        r1 = await llm.acompletion("今天学习复习数学，状态不错")
        r2 = await llm.acompletion("今天学习复习数学，状态不错")
        assert r1.content == r2.content

    @pytest.mark.asyncio
    async def test_different_prompt_may_differ(self, llm):
        r1 = await llm.acompletion("今天学习复习数学，状态不错")
        r2 = await llm.acompletion("完全不同的 prompt 内容 abc")
        # 不同 prompt 大概率不同（确定性 seed 由 prompt 决定）
        assert r1.content != r2.content

    @pytest.mark.asyncio
    async def test_pool_selection_future_memory(self, llm):
        r = await llm.acompletion("如果你有来自未来的记忆，你会后悔什么")
        assert r.content in RuleBasedProvider.RESPONSE_POOLS["future_memory"]

    @pytest.mark.asyncio
    async def test_pool_selection_exam(self, llm):
        r = await llm.acompletion("明天要考试了，我很焦虑紧张")
        assert r.content in RuleBasedProvider.RESPONSE_POOLS["exam_anxiety"]

    @pytest.mark.asyncio
    async def test_pool_selection_social(self, llm):
        r = await llm.acompletion("今天和同学朋友聊天")
        assert r.content in RuleBasedProvider.RESPONSE_POOLS["social"]

    @pytest.mark.asyncio
    async def test_pool_selection_study(self, llm):
        r = await llm.acompletion("我决定复习做笔记刷题")
        assert r.content in RuleBasedProvider.RESPONSE_POOLS["study"]

    @pytest.mark.asyncio
    async def test_default_pool(self, llm):
        r = await llm.acompletion("zzz qqq xxx")
        assert r.content in RuleBasedProvider.RESPONSE_POOLS["default"]

    @pytest.mark.asyncio
    async def test_response_metadata(self, llm):
        r = await llm.acompletion("测试")
        assert r.provider == "rule_based"
        assert r.model == "rule-based"
        assert r.latency > 0
        assert r.usage["total_tokens"] > 0

    @pytest.mark.asyncio
    async def test_stats_recorded(self, llm):
        await llm.acompletion("测试")
        await llm.acompletion("测试")
        stats = llm.get_stats()
        assert stats["total_requests"] == 2
        assert stats["successful_requests"] == 2

    @pytest.mark.asyncio
    async def test_batch(self, llm):
        results = await llm.acompletion_batch(["学习复习", "考试焦虑", "同学聊天"])
        assert len(results) == 3
        assert all(isinstance(r, LLMResponse) for r in results)


# === OpenAIProvider（mock 客户端） ===

class FakeChoice:
    def __init__(self, content: str, finish_reason: str = "stop"):
        self.message = type("Msg", (), {"content": content})()
        self.finish_reason = finish_reason


class FakeUsage:
    prompt_tokens = 10
    completion_tokens = 20


class FakeCompletion:
    def __init__(self, content: str):
        self.choices = [FakeChoice(content)]
        self.model = "fake-model"
        self.usage = FakeUsage()


class FakeCompletions:
    """可编程的 chat.completions 桩。"""

    def __init__(self):
        self.calls = 0
        self.responses: list[Exception | FakeCompletion] = []

    async def create(self, **kwargs):
        self.calls += 1
        self.last_kwargs = kwargs
        if not self.responses:
            return FakeCompletion("default response")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class FakeChat:
    def __init__(self):
        self.completions = FakeCompletions()


class FakeClient:
    def __init__(self, completions: FakeCompletions | None = None):
        self.chat = FakeChat()
        if completions is not None:
            self.chat.completions = completions


@pytest.fixture
def fake_completions():
    return FakeCompletions()


@pytest.fixture
def openai_llm(fake_completions, monkeypatch):
    """构造使用 FakeClient 的 OpenAIProvider。"""
    config = LLMProviderConfig(
        provider="openai",
        api_key="test-key",
        base_url="http://fake/v1",
        model="fake-model",
        temperature=0.5,
        max_tokens=256,
        timeout=5.0,
        max_retries=2,
    )
    fake = FakeClient(fake_completions)

    import openai as openai_pkg

    monkeypatch.setattr(openai_pkg, "AsyncOpenAI", lambda **kw: fake)
    llm = OpenAIProvider(config=config, cache=SemanticCache(enabled=True, max_entries=100))
    llm._client = fake
    return llm


class TestOpenAIProvider:
    @pytest.mark.asyncio
    async def test_success_path(self, openai_llm, fake_completions):
        fake_completions.responses = [FakeCompletion("你好")]
        response = await openai_llm.acompletion("prompt")
        assert response.content == "你好"
        assert response.provider == "openai"
        assert fake_completions.calls == 1
        # 记录成功
        stats = openai_llm.get_stats()
        assert stats["successful_requests"] == 1

    @pytest.mark.asyncio
    async def test_cache_hit_skips_request(self, openai_llm, fake_completions):
        fake_completions.responses = [FakeCompletion("缓存内容")]
        r1 = await openai_llm.acompletion("相同的 prompt")
        assert r1.cached is False
        r2 = await openai_llm.acompletion("相同的 prompt")
        assert r2.cached is True
        assert r2.content == "缓存内容"
        assert fake_completions.calls == 1  # 第二次不请求
        # 语义归一化：相似 prompt 命中同一缓存
        r3 = await openai_llm.acompletion("相同的 prompt mood:0.72")
        r4 = await openai_llm.acompletion("相同的 prompt mood:0.73")
        assert r4.cached is True
        assert r3.content == r4.content

    @pytest.mark.asyncio
    async def test_cache_disabled(self, openai_llm, fake_completions):
        openai_llm._cache = SemanticCache(enabled=False)
        fake_completions.responses = [FakeCompletion("a"), FakeCompletion("b")]
        await openai_llm.acompletion("p")
        await openai_llm.acompletion("p")
        assert fake_completions.calls == 2

    @pytest.mark.asyncio
    async def test_retry_success_after_failure(self, openai_llm, fake_completions):
        fake_completions.responses = [RuntimeError("boom"), FakeCompletion("恢复成功")]
        response = await openai_llm.acompletion("p")
        assert response.content == "恢复成功"
        assert fake_completions.calls == 2

    @pytest.mark.asyncio
    async def test_all_retries_fail_raises(self, openai_llm, fake_completions):
        fake_completions.responses = [RuntimeError("e1"), RuntimeError("e2"), RuntimeError("e3")]
        with pytest.raises(RuntimeError, match="All 3 attempts failed"):
            await openai_llm.acompletion("p")
        assert fake_completions.calls == 3
        stats = openai_llm.get_stats()
        assert stats["failed_requests"] == 1

    @pytest.mark.asyncio
    async def test_timeout_retry(self, openai_llm, fake_completions):
        openai_llm._config.timeout = 0.1

        async def _slow(**kwargs):
            fake_completions.calls += 1
            await asyncio.sleep(5)
            return FakeCompletion("late")

        fake_completions.create = _slow  # type: ignore[assignment]
        with pytest.raises(RuntimeError, match="All 3 attempts failed"):
            await openai_llm.acompletion("p")
        assert fake_completions.calls == 3

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens(self, openai_llm, fake_completions):
        openai_llm._config.max_retries = 0
        openai_llm._circuit_breaker = CircuitBreaker(failure_threshold=1, recovery_timeout=60)
        fake_completions.responses = [RuntimeError("e1")]
        with pytest.raises(RuntimeError, match="All 1 attempts failed"):
            await openai_llm.acompletion("p")
        # 熔断已打开，第二次直接拒绝（不发起请求）
        calls_after_fail = fake_completions.calls
        with pytest.raises(CircuitBreakerOpenError):
            await openai_llm.acompletion("p")
        assert fake_completions.calls == calls_after_fail

    @pytest.mark.asyncio
    async def test_batch_returns_error_responses(self, openai_llm, fake_completions):
        openai_llm._config.max_retries = 0
        fake_completions.responses = [RuntimeError("bad1"), RuntimeError("bad2")]
        results = await openai_llm.acompletion_batch(["p1", "p2"])
        assert len(results) == 2
        assert all("[Error:" in r.content for r in results)

    @pytest.mark.asyncio
    async def test_get_stats_includes_circuit_breaker(self, openai_llm):
        stats = openai_llm.get_stats()
        assert "circuit_breaker" in stats
        assert stats["circuit_breaker"]["state"] == "closed"

    @pytest.mark.asyncio
    async def test_get_stats_includes_rate_limiter(self, openai_llm):
        openai_llm._rate_limiter = TokenBucketRateLimiter(max_tokens=10, refill_rate=5.0)
        stats = openai_llm.get_stats()
        assert "rate_limiter" in stats
        assert stats["rate_limiter"]["max_tokens"] == 10

    @pytest.mark.asyncio
    async def test_rate_limiter_timeout_recorded(self, openai_llm):
        openai_llm._rate_limiter = TokenBucketRateLimiter(max_tokens=0, refill_rate=0.0001)
        with pytest.raises(TimeoutError):
            await openai_llm.acompletion("p")
        stats = openai_llm.get_stats()
        assert stats["failed_requests"] == 1

    def test_init_requires_openai_package(self, monkeypatch):
        import sys

        monkeypatch.setitem(sys.modules, "openai", None)
        config = LLMProviderConfig(provider="openai", api_key="k", base_url="http://x", model="m")
        with pytest.raises(RuntimeError, match="openai"):
            OpenAIProvider(config=config)
