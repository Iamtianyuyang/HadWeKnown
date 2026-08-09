"""熔断器（v1/simulation/llm.py::CircuitBreaker）测试。

从 backend/llm 迁移：v1 是生产唯一实现。
三态：closed -> open -> half_open。
"""

from __future__ import annotations

import asyncio

import pytest

from v1.simulation.llm import CircuitBreaker, CircuitBreakerError


class TestCircuitBreaker:
    @pytest.mark.asyncio
    async def test_normal_operation(self):
        cb = CircuitBreaker(failure_threshold=5, recovery_timeout=30.0)
        for _ in range(10):
            await cb.acquire()
            await cb.record_success()
        assert cb.state() == "closed"

    @pytest.mark.asyncio
    async def test_circuit_opens_after_threshold(self):
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)
        for _ in range(3):
            await cb.acquire()
            await cb.record_failure()
        assert cb.state() == "open"
        with pytest.raises(CircuitBreakerError):
            await cb.acquire()

    @pytest.mark.asyncio
    async def test_circuit_recovers_to_half_open_then_closed(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.05, half_open_max_calls=2)
        for _ in range(2):
            await cb.acquire()
            await cb.record_failure()
        assert cb.state() == "open"

        # 恢复超时后，下一次 acquire 会触发 open -> half_open 转换并放行
        await asyncio.sleep(0.1)
        await cb.acquire()
        assert cb.state() == "half_open"

        # 半开状态下成功请求关闭熔断器
        await cb.record_success()
        assert cb.state() == "closed"

    @pytest.mark.asyncio
    async def test_half_open_failure_reopens(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.05, half_open_max_calls=2)
        for _ in range(2):
            await cb.acquire()
            await cb.record_failure()
        await asyncio.sleep(0.1)
        await cb.acquire()  # 触发 half_open
        assert cb.state() == "half_open"

        await cb.record_failure()
        assert cb.state() == "open"

    @pytest.mark.asyncio
    async def test_half_open_limits_calls(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.05, half_open_max_calls=1)
        for _ in range(2):
            await cb.acquire()
            await cb.record_failure()
        await asyncio.sleep(0.1)
        await cb.acquire()  # 触发 half_open 并占用唯一试探名额
        assert cb.state() == "half_open"

        with pytest.raises(CircuitBreakerError):
            await cb.acquire()  # 超过 half_open_max_calls

    @pytest.mark.asyncio
    async def test_success_resets_failure_count(self):
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)
        await cb.record_failure()
        await cb.record_failure()
        await cb.record_success()
        await cb.record_failure()
        assert cb.state() == "closed"  # 未达阈值
