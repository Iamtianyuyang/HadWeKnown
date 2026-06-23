"""LLM 模块测试"""

import pytest
import asyncio

from backend.config.settings import LLMProviderConfig
from backend.llm.base import BaseLLM, LLMResponse
from backend.llm.registry import LLMRegistry
from backend.llm.cache import SemanticCache
from backend.llm.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

# 导入 Provider 以触发注册
import backend.llm.providers.openai  # noqa: F401
import backend.llm.providers.rule_based  # noqa: F401


class TestLLMRegistry:
    """测试 Provider 注册表"""

    def test_register_and_create(self):
        """测试注册和创建 Provider"""
        @LLMRegistry.register("test_provider")
        class TestProvider(BaseLLM):
            provider = "test_provider"
            def __init__(self, config=None, **kwargs):
                super().__init__()
            async def acompletion(self, prompt, **kwargs):
                return LLMResponse(content="test", model="test", provider="test_provider")

        assert LLMRegistry.is_registered("test_provider")
        config = LLMProviderConfig(provider="test_provider", api_key="test", base_url="http://test", model="test")
        llm = LLMRegistry.create(config)
        assert isinstance(llm, TestProvider)

    def test_unknown_provider(self):
        """测试未知 Provider 报错"""
        with pytest.raises(ValueError, match="Unknown LLM provider"):
            LLMRegistry.get("nonexistent_provider")

    def test_list_providers(self):
        """测试列出 Provider"""
        providers = LLMRegistry.list_providers()
        assert "openai" in providers
        assert "rule_based" in providers


class TestSemanticCache:
    """测试语义缓存"""

    def test_basic_cache(self):
        """测试基本缓存功能"""
        cache = SemanticCache(max_entries=10)
        assert cache.get("test") is None

        cache.set("test", "response")
        assert cache.get("test") == "response"

    def test_cache_eviction(self):
        """测试缓存淘汰"""
        cache = SemanticCache(max_entries=3)
        cache.set("a", "1")
        cache.set("b", "2")
        cache.set("c", "3")
        cache.set("d", "4")  # 应该淘汰 "a"

        assert cache.get("a") is None
        assert cache.get("d") == "4"

    def test_cache_stats(self):
        """测试缓存统计"""
        cache = SemanticCache()
        cache.set("test", "response")
        cache.get("test")  # hit
        cache.get("other")  # miss

        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1


class TestCircuitBreaker:
    """测试熔断器"""

    @pytest.mark.asyncio
    async def test_normal_operation(self):
        """测试正常操作"""
        cb = CircuitBreaker(failure_threshold=3)
        assert cb.state.value == "closed"

        await cb.acquire()  # 应该成功
        await cb.record_success()

    @pytest.mark.asyncio
    async def test_circuit_opens(self):
        """测试熔断器打开"""
        cb = CircuitBreaker(failure_threshold=3)

        # 触发 3 次失败
        for _ in range(3):
            await cb.record_failure()

        assert cb.state.value == "open"
        with pytest.raises(CircuitBreakerOpenError):
            await cb.acquire()

    @pytest.mark.asyncio
    async def test_circuit_recovery(self):
        """测试熔断器恢复"""
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

        # 触发熔断
        await cb.record_failure()
        await cb.record_failure()
        assert cb.state.value == "open"

        # 等待恢复
        await asyncio.sleep(0.2)
        assert cb.state.value == "half_open"

        # 成功恢复
        await cb.acquire()
        await cb.record_success()
        assert cb.state.value == "closed"
