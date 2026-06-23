"""熔断器 — 防止级联故障

三态模型：closed（正常）-> open（熔断）-> half_open（试探）
参考 Hystrix / resilience4j 的设计。
"""

from __future__ import annotations

import asyncio
import time
from enum import Enum
from typing import Optional


class CircuitState(str, Enum):
    """熔断器状态"""
    CLOSED = "closed"          # 正常状态，允许请求通过
    OPEN = "open"              # 熔断状态，拒绝所有请求
    HALF_OPEN = "half_open"    # 试探状态，允许有限请求通过


class CircuitBreakerOpenError(Exception):
    """熔断器打开异常"""
    pass


class CircuitBreaker:
    """熔断器

    当连续失败次数超过阈值时，熔断器打开，拒绝所有请求。
    经过恢复超时后，进入半开状态，允许有限请求通过。
    如果试探请求成功，熔断器关闭；否则重新打开。

    Args:
        failure_threshold: 连续失败阈值
        recovery_timeout: 恢复等待时间（秒）
        half_open_max_calls: 半开状态允许的最大请求数
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 2,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        """获取当前状态，自动检查是否应该从 OPEN 转为 HALF_OPEN"""
        if self._state == CircuitState.OPEN:
            if self._last_failure_time is not None:
                elapsed = time.time() - self._last_failure_time
                if elapsed >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0
        return self._state

    async def acquire(self) -> None:
        """获取请求许可

        Raises:
            CircuitBreakerOpenError: 熔断器打开时抛出
        """
        current_state = self.state

        if current_state == CircuitState.OPEN:
            raise CircuitBreakerOpenError(
                f"Circuit breaker is OPEN. "
                f"Will retry after {self.recovery_timeout}s. "
                f"Failures: {self._failure_count}/{self.failure_threshold}"
            )

        if current_state == CircuitState.HALF_OPEN:
            if self._half_open_calls >= self.half_open_max_calls:
                raise CircuitBreakerOpenError(
                    f"Circuit breaker is HALF_OPEN. "
                    f"Max half-open calls ({self.half_open_max_calls}) reached."
                )
            self._half_open_calls += 1

    async def record_success(self) -> None:
        """记录成功请求"""
        if self._state == CircuitState.HALF_OPEN:
            # 半开状态成功 -> 关闭熔断器
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._half_open_calls = 0
        elif self._state == CircuitState.CLOSED:
            # 正常状态成功 -> 重置失败计数
            self._failure_count = 0

    async def record_failure(self) -> None:
        """记录失败请求"""
        self._failure_count += 1
        self._last_failure_time = time.time()

        if self._state == CircuitState.HALF_OPEN:
            # 半开状态失败 -> 重新打开熔断器
            self._state = CircuitState.OPEN
            self._half_open_calls = 0
        elif self._state == CircuitState.CLOSED:
            if self._failure_count >= self.failure_threshold:
                # 连续失败超过阈值 -> 打开熔断器
                self._state = CircuitState.OPEN

    def get_stats(self) -> dict:
        """获取熔断器统计"""
        return {
            "state": self.state.value,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "half_open_calls": self._half_open_calls,
        }

    def reset(self) -> None:
        """重置熔断器到初始状态"""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
        self._half_open_calls = 0
