"""LLM Provider 注册表 — 参考 LiteLLM 的 Provider 模式

使用装饰器注册 Provider，支持动态扩展。
"""

from __future__ import annotations

from typing import Any, Dict, Type

from backend.config.settings import LLMProviderConfig
from backend.llm.base import BaseLLM


class LLMRegistry:
    """Provider 注册表

    使用方法:
        @LLMRegistry.register("openai")
        class OpenAILLM(BaseLLM):
            ...

        # 创建实例
        llm = LLMRegistry.create(config)
    """

    _providers: Dict[str, Type[BaseLLM]] = {}

    @classmethod
    def register(cls, name: str):
        """装饰器：注册 Provider

        Args:
            name: Provider 名称（如 "openai", "rule_based"）
        """
        def decorator(provider_cls: Type[BaseLLM]):
            cls._providers[name] = provider_cls
            return provider_cls
        return decorator

    @classmethod
    def get(cls, name: str) -> Type[BaseLLM]:
        """获取 Provider 类

        Args:
            name: Provider 名称

        Raises:
            ValueError: 如果 Provider 不存在
        """
        if name not in cls._providers:
            available = list(cls._providers.keys())
            raise ValueError(
                f"Unknown LLM provider: '{name}'. Available: {available}"
            )
        return cls._providers[name]

    @classmethod
    def create(cls, config: LLMProviderConfig, **kwargs) -> BaseLLM:
        """根据配置创建 LLM 实例

        Args:
            config: LLM 配置
            **kwargs: 传递给 Provider 构造函数的额外参数

        Returns:
            BaseLLM 实例
        """
        provider_cls = cls.get(config.provider)
        return provider_cls(config=config, **kwargs)

    @classmethod
    def list_providers(cls) -> list[str]:
        """列出所有已注册的 Provider"""
        return list(cls._providers.keys())

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """检查 Provider 是否已注册"""
        return name in cls._providers
