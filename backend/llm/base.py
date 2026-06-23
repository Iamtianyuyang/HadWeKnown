"""LLM 基类 — 定义统一的 LLM 接口

所有 LLM Provider 必须实现此基类。
参考 LiteLLM 的 Provider 抽象模式。
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class LLMResponse:
    """LLM 响应"""
    content: str
    model: str
    provider: str
    usage: Dict[str, int] = field(default_factory=dict)  # {"prompt_tokens": 0, "completion_tokens": 0}
    latency: float = 0.0
    cached: bool = False
    finish_reason: str = "stop"


@dataclass
class LLMStats:
    """LLM 使用统计"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    cache_hits: int = 0
    total_tokens: int = 0
    total_latency: float = 0.0

    @property
    def avg_latency(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.total_latency / self.successful_requests

    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests


class BaseLLM(ABC):
    """LLM 基类

    所有 Provider 必须实现 acompletion 方法。
    提供默认的 stats 追踪和批量调用支持。
    """

    provider: str = "base"

    def __init__(self) -> None:
        self.stats = LLMStats()

    @abstractmethod
    async def acompletion(self, prompt: str, **kwargs) -> LLMResponse:
        """异步补全 — 核心方法

        Args:
            prompt: 用户输入的 prompt
            **kwargs: Provider 特定参数（temperature, max_tokens 等）

        Returns:
            LLMResponse 对象
        """
        ...

    async def acompletion_batch(self, prompts: List[str], **kwargs) -> List[LLMResponse]:
        """批量补全 — 默认串行实现

        子类可以覆盖此方法实现真正的并行调用。
        """
        results = []
        for prompt in prompts:
            result = await self.acompletion(prompt, **kwargs)
            results.append(result)
        return results

    def _record_success(self, response: LLMResponse) -> None:
        """记录成功请求"""
        self.stats.total_requests += 1
        self.stats.successful_requests += 1
        self.stats.total_tokens += response.usage.get("total_tokens", 0)
        self.stats.total_latency += response.latency
        if response.cached:
            self.stats.cache_hits += 1

    def _record_failure(self) -> None:
        """记录失败请求"""
        self.stats.total_requests += 1
        self.stats.failed_requests += 1

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "provider": self.provider,
            "total_requests": self.stats.total_requests,
            "successful_requests": self.stats.successful_requests,
            "failed_requests": self.stats.failed_requests,
            "cache_hits": self.stats.cache_hits,
            "total_tokens": self.stats.total_tokens,
            "avg_latency": round(self.stats.avg_latency, 2),
            "success_rate": round(self.stats.success_rate, 4),
        }
