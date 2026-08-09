import asyncio
import os
import sys
import types

import pytest

from v1.simulation.run import _build_llm
from v1.simulation.llm import RuleBasedLLM, PromptNormalizer, OpenAICompatConfig, OpenAICompatibleLLM


class _FakeCompletions:
    def __init__(self):
        self.called = 0

    async def create(self, **kwargs):
        self.called += 1

        class _Resp:
            class _Choice:
                class _Msg:
                    content = "ok-from-fake-openai"

                message = _Msg()

            choices = [_Choice()]

        return _Resp()


class _FakeOpenAIClient:
    def __init__(self, **kwargs):
        self.chat = types.SimpleNamespace(completions=_FakeCompletions())


class _FakeAsyncOpenAI:
    def __init__(self, **kwargs):
        self.chat = types.SimpleNamespace(completions=_FakeCompletions())


def test_openai_provider_path_calls_client(monkeypatch):
    # Mock the AsyncOpenAI import
    fake_module = types.SimpleNamespace(AsyncOpenAI=_FakeAsyncOpenAI)
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    llm = _build_llm(
        {
            "llm_request": {
                "request_type": "openai",
                "allow_openai_under_pytest": True,
                "api_key": "k",
                "base_url": "https://example.com/v1",
                "model": "demo",
            }
        }
    )

    out = asyncio.run(llm.acompletion("hello"))

    assert llm.provider == "openai"
    assert llm.call_count == 1
    assert out == "ok-from-fake-openai"


def test_openai_is_disabled_under_pytest_by_default(monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "1")
    llm = _build_llm(
        {
            "llm_request": {
                "request_type": "openai",
                "api_key": "k",
                "base_url": "https://example.com/v1",
                "model": "demo",
            }
        }
    )
    assert isinstance(llm, RuleBasedLLM)


def test_prompt_normalizer_removes_numeric_variations():
    prompt1 = (
        "你是张三，高三学生。\n"
        "当前状态：\n"
        "- 距高考还有 300 天\n"
        "- 当前成绩：500.5 分\n"
        "- 今日情绪：0.65\n"
        "- 焦虑水平：0.45\n"
        "- 昨夜睡眠：7.5 小时\n"
        "- 今日计划学习时长：8.0 小时\n"
        "今日情况：复习数学\n"
    )
    prompt2 = (
        "你是张三，高三学生。\n"
        "当前状态：\n"
        "- 距高考还有 299 天\n"
        "- 当前成绩：502.0 分\n"
        "- 今日情绪：0.68\n"
        "- 焦虑水平：0.48\n"
        "- 昨夜睡眠：7.2 小时\n"
        "- 今日计划学习时长：7.8 小时\n"
        "今日情况：复习数学\n"
    )
    key1 = PromptNormalizer.fingerprint(prompt1)
    key2 = PromptNormalizer.fingerprint(prompt2)
    assert key1 == key2


def test_prompt_normalizer_preserves_core_semantics():
    prompt1 = (
        "你是张三，高三学生。\n"
        "性格参数（0-1）：anxiety=0.5, social=0.5, discipline=0.5\n"
        "今日情况：复习数学\n"
    )
    prompt2 = (
        "你是张三，高三学生。\n"
        "性格参数（0-1）：anxiety=0.5, social=0.5, discipline=0.5\n"
        "今日情况：复习英语\n"
    )
    key1 = PromptNormalizer.fingerprint(prompt1)
    key2 = PromptNormalizer.fingerprint(prompt2)
    assert key1 != key2


def test_prompt_normalizer_bucketizes_personality():
    prompt_low = (
        "你是张三，高三学生。\n"
        "性格参数（0-1）：anxiety=0.15, social=0.25, discipline=0.35\n"
        "今日情况：复习\n"
    )
    prompt_high = (
        "你是张三，高三学生。\n"
        "性格参数（0-1）：anxiety=0.65, social=0.75, discipline=0.85\n"
        "今日情况：复习\n"
    )
    key_low = PromptNormalizer.fingerprint(prompt_low)
    key_high = PromptNormalizer.fingerprint(prompt_high)
    assert key_low != key_high


def test_semantic_cache_enabled(monkeypatch):
    class _FakeCompletions:
        def __init__(self):
            self.called = 0

        async def create(self, **kwargs):
            self.called += 1
            class _Resp:
                class _Choice:
                    class _Msg:
                        content = "cached-response"
                    message = _Msg()
                choices = [_Choice()]
            return _Resp()

    class _FakeAsyncOpenAI:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=_FakeCompletions())

    fake_module = types.SimpleNamespace(AsyncOpenAI=_FakeAsyncOpenAI)
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    cfg = OpenAICompatConfig(
        api_key="test",
        base_url="https://example.com",
        model="test-model",
        enable_response_cache=True,
        cache_semantic_key=True,
    )
    llm = OpenAICompatibleLLM(cfg)

    prompt1 = (
        "你是张三，高三学生。\n"
        "当前状态：\n"
        "- 距高考还有 300 天\n"
        "- 当前成绩：500.0 分\n"
        "- 今日情绪：0.6\n"
        "今日情况：复习数学\n"
    )
    prompt2 = (
        "你是张三，高三学生。\n"
        "当前状态：\n"
        "- 距高考还有 299 天\n"
        "- 当前成绩：501.0 分\n"
        "- 今日情绪：0.62\n"
        "今日情况：复习数学\n"
    )

    # First call
    result1 = asyncio.run(llm.acompletion(prompt1))
    assert result1 == "cached-response"
    assert llm.call_count == 1
    assert llm.cache_hits == 0

    # Second call with slightly different prompt should hit cache
    result2 = asyncio.run(llm.acompletion(prompt2))
    assert result2 == "cached-response"
    assert llm.call_count == 1  # No new call
    assert llm.cache_hits == 1


# === RuleBasedLLM 行为（从 backend/llm/providers/rule_based 迁移） ===

class TestRuleBasedLLM:
    def _make(self):
        return RuleBasedLLM()

    def test_deterministic_same_prompt(self):
        llm = self._make()
        r1 = asyncio.run(llm.acompletion("今天学习复习数学，状态不错"))
        r2 = asyncio.run(llm.acompletion("今天学习复习数学，状态不错"))
        assert r1 == r2

    def test_call_count_tracked(self):
        llm = self._make()
        asyncio.run(llm.acompletion("今天学习"))
        asyncio.run(llm.acompletion("今天学习"))
        assert llm.call_count == 2

    def test_stats_shape(self):
        llm = self._make()
        asyncio.run(llm.acompletion("今天学习"))
        stats = llm.stats()
        assert stats["provider"] == "rule_based"
        assert stats["call_count"] == 1
        assert "avg_latency_seconds" in stats
        assert "circuit_breaker" in stats

    def test_batch_serial(self):
        llm = self._make()
        results = asyncio.run(llm.acompletion_batch(["提示A", "提示B"]))
        assert len(results) == 2
        assert llm.call_count == 2


# === OpenAICompatibleLLM 可靠性组合（从 backend/llm/providers/openai 迁移） ===

class TestOpenAICompatibleReliability:
    """缓存命中时不再调用客户端；连续失败触发熔断。"""

    def _make_llm(self, **overrides):
        cfg = OpenAICompatConfig(
            api_key="test",
            base_url="https://example.com",
            model="test-model",
            enable_response_cache=True,
            cache_semantic_key=True,
            circuit_failure_threshold=3,
            circuit_recovery_timeout=30.0,
            **overrides,
        )
        return OpenAICompatibleLLM(cfg)

    @staticmethod
    def _install_fake_openai(monkeypatch, impl):
        class _FakeCompletions:
            def __init__(self, _impl=impl):
                self.impl = _impl
                self.called = 0

            async def create(self, **kwargs):
                self.called += 1
                return await self.impl()

        class _FakeClient:
            def __init__(self, _impl=impl, **kwargs):
                self.chat = types.SimpleNamespace(completions=_FakeCompletions(_impl))

        class _FakeAsyncOpenAI:
            def __init__(self, _impl=impl, **kwargs):
                self.chat = types.SimpleNamespace(completions=_FakeCompletions(_impl))

        fake_module = types.SimpleNamespace(AsyncOpenAI=_FakeAsyncOpenAI)
        monkeypatch.setitem(sys.modules, "openai", fake_module)
        return _FakeAsyncOpenAI

    def test_cache_hit_skips_client(self, monkeypatch):
        seen = {"n": 0}

        async def impl():
            seen["n"] += 1
            return _make_response("hello")

        self._install_fake_openai(monkeypatch, impl)
        llm = self._make_llm()
        prompt = "你是张三。当前成绩：500 分。今日情绪：0.6。复习数学。"

        r1 = asyncio.run(llm.acompletion(prompt))
        r2 = asyncio.run(llm.acompletion(prompt))
        assert r1 == "hello"
        assert r2 == "hello"
        assert seen["n"] == 1  # 第二次命中缓存，未调用客户端
        assert llm.cache_hits == 1

    def test_all_failures_open_circuit(self, monkeypatch):
        async def impl():
            raise RuntimeError("boom")

        self._install_fake_openai(monkeypatch, impl)
        llm = self._make_llm()
        prompt = "测试提示词"

        for _ in range(3):
            with pytest.raises(Exception):
                asyncio.run(llm.acompletion(prompt))

        assert llm.circuit_breaker.state() == "open"

    def test_success_recovers_circuit(self, monkeypatch):
        calls = {"n": 0}

        async def impl():
            calls["n"] += 1
            if calls["n"] <= 3:
                raise RuntimeError("boom")
            return _make_response("recovered")

        self._install_fake_openai(monkeypatch, impl)
        llm = self._make_llm()
        prompt = "测试提示词"

        for _ in range(3):
            with pytest.raises(Exception):
                asyncio.run(llm.acompletion(prompt))
        assert llm.circuit_breaker.state() == "open"

        # 熔断打开后直接拒绝（不调用客户端）
        with pytest.raises(Exception):
            asyncio.run(llm.acompletion(prompt))
        assert calls["n"] == 3

        # 恢复超时后进入 half_open，成功则关闭
        llm.circuit_breaker._last_failure_time = 0.0
        result = asyncio.run(llm.acompletion(prompt))
        assert result == "recovered"
        assert llm.circuit_breaker.state() == "closed"


def _make_response(content: str):
    class _Msg:
        pass

    _Msg.content = content

    class _Choice:
        message = _Msg()

    class _Resp:
        choices = [_Choice()]
        model = "test-model"
        usage = None

    return _Resp()
