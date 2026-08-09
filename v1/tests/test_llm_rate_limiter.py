"""令牌桶限流器（v1/simulation/llm.py::RateLimiter）测试。

从 backend/llm 迁移：v1 是生产唯一实现。
"""

from __future__ import annotations

import asyncio

import pytest

from v1.simulation.llm import RateLimiter


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_initial_tokens_full(self):
        rl = RateLimiter(max_tokens=5, refill_rate=10.0)
        assert await rl.acquire() is True

    @pytest.mark.asyncio
    async def test_acquire_consumes_token(self):
        rl = RateLimiter(max_tokens=1, refill_rate=0.0)
        assert await rl.acquire() is True
        # 桶已空且不补充 -> 立即失败
        assert await rl.acquire(timeout=0.01) is False

    @pytest.mark.asyncio
    async def test_acquire_waits_for_refill(self):
        rl = RateLimiter(max_tokens=1, refill_rate=10.0)
        assert await rl.acquire() is True
        # 等待 ~0.2s 后应能获取新令牌
        assert await rl.acquire(timeout=1.0) is True

    @pytest.mark.asyncio
    async def test_acquire_timeout(self):
        """超时返回 False（不抛异常）。"""
        rl = RateLimiter(max_tokens=1, refill_rate=0.0)
        assert await rl.acquire() is True
        assert await rl.acquire(timeout=0.05) is False

    @pytest.mark.asyncio
    async def test_refill_caps_at_max(self):
        rl = RateLimiter(max_tokens=3, refill_rate=1000.0)
        for _ in range(3):
            assert await rl.acquire() is True
        # 桶容量固定为 max_tokens
        assert await rl.acquire(timeout=0.0) is False

    @pytest.mark.asyncio
    async def test_concurrent_acquires(self):
        """并发获取不超过桶容量。"""
        rl = RateLimiter(max_tokens=4, refill_rate=0.0)
        results = await asyncio.gather(
            *[rl.acquire(timeout=0.0) for _ in range(8)],
            return_exceptions=True,
        )
        successes = sum(1 for r in results if r is True)
        assert successes == 4
