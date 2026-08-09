"""令牌桶限流器（backend/llm/rate_limiter.py）测试。"""

from __future__ import annotations

import asyncio

import pytest

from backend.llm.rate_limiter import TokenBucketRateLimiter


class TestTokenBucketRateLimiter:
    @pytest.mark.asyncio
    async def test_initial_tokens_full(self):
        rl = TokenBucketRateLimiter(max_tokens=5, refill_rate=10.0)
        assert rl._tokens == 5.0

    @pytest.mark.asyncio
    async def test_acquire_consumes_token(self):
        rl = TokenBucketRateLimiter(max_tokens=3, refill_rate=100.0)
        await rl.acquire()
        await rl.acquire()
        await rl.acquire()
        assert rl._total_acquired == 3
        assert rl._tokens < 0.01  # 消耗殆尽（微小 refill 残留可忽略）

    @pytest.mark.asyncio
    async def test_acquire_waits_for_refill(self):
        # 1 令牌，每秒补充 10 个 → 等 0.1s 就有新令牌
        rl = TokenBucketRateLimiter(max_tokens=1, refill_rate=10.0)
        await rl.acquire()
        assert rl._tokens < 1.0
        start = asyncio.get_event_loop().time()
        await rl.acquire(timeout=5.0)
        elapsed = asyncio.get_event_loop().time() - start
        assert elapsed >= 0.05
        assert rl._total_acquired == 2

    @pytest.mark.asyncio
    async def test_acquire_timeout(self):
        # 无令牌且补充极慢 → 超时
        rl = TokenBucketRateLimiter(max_tokens=1, refill_rate=0.001)
        await rl.acquire()
        start = asyncio.get_event_loop().time()
        with pytest.raises(TimeoutError):
            await rl.acquire(timeout=0.1)
        assert asyncio.get_event_loop().time() - start < 5.0

    @pytest.mark.asyncio
    async def test_release_returns_token(self):
        rl = TokenBucketRateLimiter(max_tokens=2, refill_rate=100.0)
        await rl.acquire()
        await rl.release()
        assert rl._tokens == 2.0

    @pytest.mark.asyncio
    async def test_release_never_exceeds_max(self):
        rl = TokenBucketRateLimiter(max_tokens=2, refill_rate=100.0)
        await rl.release()
        await rl.release()
        assert rl._tokens == 2.0

    @pytest.mark.asyncio
    async def test_refill_caps_at_max(self):
        rl = TokenBucketRateLimiter(max_tokens=10, refill_rate=1000.0)
        await asyncio.sleep(0.05)
        rl._refill()
        assert rl._tokens == 10.0

    @pytest.mark.asyncio
    async def test_get_stats(self):
        rl = TokenBucketRateLimiter(max_tokens=5, refill_rate=10.0)
        await rl.acquire()
        stats = rl.get_stats()
        assert stats["max_tokens"] == 5
        assert stats["refill_rate"] == 10.0
        assert stats["current_tokens"] == 4.0
        assert stats["total_acquired"] == 1
        assert stats["total_waited"] == 0
        assert "avg_wait_time" in stats

    @pytest.mark.asyncio
    async def test_reset(self):
        rl = TokenBucketRateLimiter(max_tokens=5, refill_rate=10.0)
        await rl.acquire()
        await rl.acquire()
        rl.reset()
        assert rl._tokens == 5.0
        assert rl._total_acquired == 0
        assert rl._total_waited == 0

    @pytest.mark.asyncio
    async def test_concurrent_acquires(self):
        rl = TokenBucketRateLimiter(max_tokens=4, refill_rate=100.0)
        results = await asyncio.gather(
            *(rl.acquire() for _ in range(4)), return_exceptions=True
        )
        assert all(r is None for r in results)
        assert rl._total_acquired == 4
        assert rl._tokens < 1.0

    @pytest.mark.asyncio
    async def test_concurrent_exhaustion(self):
        # 5 个并发请求但只有 2 个令牌，其余等待补充
        rl = TokenBucketRateLimiter(max_tokens=2, refill_rate=50.0)
        results = await asyncio.gather(
            *(rl.acquire(timeout=2.0) for _ in range(5)), return_exceptions=True
        )
        assert all(r is None for r in results)
        assert rl._total_acquired == 5
