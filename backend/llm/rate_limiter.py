"""令牌桶限流器 — 控制 API 请求速率

防止并发请求过多触发 rate limit。
"""

from __future__ import annotations

import asyncio
import time
from typing import Optional


class TokenBucketRateLimiter:
    """令牌桶限流器

    以固定速率补充令牌，每次请求消耗一个令牌。
    当令牌耗尽时，请求等待直到有新令牌可用。

    Args:
        max_tokens: 令牌桶容量（最大并发数）
        refill_rate: 令牌补充速率（个/秒）
        initial_tokens: 初始令牌数（默认等于 max_tokens）
    """

    def __init__(
        self,
        max_tokens: int = 10,
        refill_rate: float = 5.0,
        initial_tokens: Optional[int] = None,
    ):
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self._tokens = float(initial_tokens if initial_tokens is not None else max_tokens)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

        # 统计
        self._total_acquired = 0
        self._total_waited = 0
        self._total_wait_time = 0.0

    def _refill(self) -> None:
        """补充令牌（无锁，调用方需持有锁）"""
        now = time.monotonic()
        elapsed = now - self._last_refill
        new_tokens = elapsed * self.refill_rate
        self._tokens = min(self.max_tokens, self._tokens + new_tokens)
        self._last_refill = now

    async def acquire(self, timeout: float = 60.0) -> None:
        """获取一个令牌

        Args:
            timeout: 最大等待时间（秒）

        Raises:
            TimeoutError: 等待超时
        """
        start = time.monotonic()

        while True:
            async with self._lock:
                self._refill()
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    self._total_acquired += 1
                    wait_time = time.monotonic() - start
                    if wait_time > 0.01:
                        self._total_waited += 1
                        self._total_wait_time += wait_time
                    return

            # 计算需要等待的时间
            async with self._lock:
                self._refill()
                if self._tokens >= 1.0:
                    continue
                deficit = 1.0 - self._tokens
                wait_seconds = deficit / self.refill_rate

            # 检查超时
            elapsed = time.monotonic() - start
            if elapsed + wait_seconds > timeout:
                raise TimeoutError(
                    f"Rate limiter timeout after {elapsed:.1f}s. "
                    f"Tokens: {self._tokens:.1f}/{self.max_tokens}, "
                    f"Refill rate: {self.refill_rate}/s"
                )

            # 等待一小段时间再检查
            await asyncio.sleep(min(wait_seconds, 0.1))

    async def release(self) -> None:
        """释放一个令牌（可选，用于提前归还）"""
        async with self._lock:
            self._tokens = min(self.max_tokens, self._tokens + 1.0)

    def get_stats(self) -> dict:
        """获取限流器统计"""
        return {
            "max_tokens": self.max_tokens,
            "refill_rate": self.refill_rate,
            "current_tokens": round(self._tokens, 1),
            "total_acquired": self._total_acquired,
            "total_waited": self._total_waited,
            "avg_wait_time": round(
                self._total_wait_time / max(self._total_waited, 1), 3
            ),
        }

    def reset(self) -> None:
        """重置限流器"""
        self._tokens = float(self.max_tokens)
        self._last_refill = time.monotonic()
        self._total_acquired = 0
        self._total_waited = 0
        self._total_wait_time = 0.0
