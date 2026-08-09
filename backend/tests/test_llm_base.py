"""LLM 基类（backend/llm/base.py）与注册表补充测试。"""

from __future__ import annotations

import pytest

from backend.llm.base import BaseLLM, LLMResponse, LLMStats


class TestLLMStats:
    def test_defaults(self):
        stats = LLMStats()
        assert stats.total_requests == 0
        assert stats.successful_requests == 0
        assert stats.failed_requests == 0
        assert stats.cache_hits == 0
        assert stats.total_tokens == 0

    def test_avg_latency_empty(self):
        assert LLMStats().avg_latency == 0.0

    def test_avg_latency(self):
        stats = LLMStats(successful_requests=2, total_latency=3.0)
        assert stats.avg_latency == 1.5

    def test_success_rate_empty(self):
        assert LLMStats().success_rate == 0.0

    def test_success_rate(self):
        stats = LLMStats(total_requests=10, successful_requests=7)
        assert stats.success_rate == 0.7

    def test_success_rate_all_failed(self):
        stats = LLMStats(total_requests=5, successful_requests=0)
        assert stats.success_rate == 0.0


class _RecordingLLM(BaseLLM):
    """测试用 LLM：记录调用并返回固定响应。"""

    provider = "recording"

    def __init__(self):
        super().__init__()
        self.calls: list[str] = []

    async def acompletion(self, prompt: str, **kwargs) -> LLMResponse:
        self.calls.append(prompt)
        return LLMResponse(content=f"echo:{prompt}", model="test", provider=self.provider)


class TestBaseLLM:
    @pytest.mark.asyncio
    async def test_acompletion_batch_serial_order(self):
        llm = _RecordingLLM()
        results = await llm.acompletion_batch(["p1", "p2", "p3"])
        assert len(results) == 3
        assert llm.calls == ["p1", "p2", "p3"]
        assert results[0].content == "echo:p1"
        assert results[2].content == "echo:p3"

    @pytest.mark.asyncio
    async def test_record_success(self):
        llm = _RecordingLLM()
        response = LLMResponse(
            content="c", model="m", provider="recording",
            usage={"total_tokens": 100}, latency=0.5, cached=False,
        )
        llm._record_success(response)
        stats = llm.get_stats()
        assert stats["total_requests"] == 1
        assert stats["successful_requests"] == 1
        assert stats["total_tokens"] == 100
        assert stats["avg_latency"] == 0.5
        assert stats["success_rate"] == 1.0

    @pytest.mark.asyncio
    async def test_record_cached_response(self):
        llm = _RecordingLLM()
        response = LLMResponse(content="c", model="m", provider="recording", cached=True)
        llm._record_success(response)
        stats = llm.get_stats()
        assert stats["cache_hits"] == 1
        assert stats["successful_requests"] == 1

    def test_record_failure(self):
        llm = _RecordingLLM()
        llm._record_failure()
        llm._record_failure()
        stats = llm.get_stats()
        assert stats["total_requests"] == 2
        assert stats["failed_requests"] == 2
        assert stats["successful_requests"] == 0
        assert stats["success_rate"] == 0.0

    def test_get_stats_fields(self):
        llm = _RecordingLLM()
        stats = llm.get_stats()
        assert set(stats.keys()) == {
            "provider", "total_requests", "successful_requests", "failed_requests",
            "cache_hits", "total_tokens", "avg_latency", "success_rate",
        }
        assert stats["provider"] == "recording"

    def test_llm_response_defaults(self):
        resp = LLMResponse(content="c", model="m", provider="p")
        assert resp.usage == {}
        assert resp.latency == 0.0
        assert resp.cached is False
        assert resp.finish_reason == "stop"

    def test_abstract_method(self):
        with pytest.raises(TypeError):
            BaseLLM()  # noqa: abstractmethod
