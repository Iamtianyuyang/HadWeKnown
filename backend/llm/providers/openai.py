"""OpenAI 兼容 Provider — 支持所有 OpenAI 兼容的 API

支持 DeepSeek, GLM, Kimi, Qwen, OpenAI 等所有兼容 OpenAI 格式的 API。
通过 base_url 切换提供商。
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional

from backend.config.settings import LLMProviderConfig
from backend.llm.base import BaseLLM, LLMResponse
from backend.llm.cache import SemanticCache
from backend.llm.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError
from backend.llm.registry import LLMRegistry

logger = logging.getLogger(__name__)


@LLMRegistry.register("openai")
class OpenAIProvider(BaseLLM):
    """OpenAI 兼容 Provider

    使用 openai Python 包的 AsyncOpenAI 客户端。
    支持任何 OpenAI 兼容的 API（通过 base_url 配置）。
    """

    provider = "openai"

    def __init__(
        self,
        config: LLMProviderConfig,
        cache: Optional[SemanticCache] = None,
        circuit_breaker: Optional[CircuitBreaker] = None,
        concurrency_limit: int = 8,
    ):
        super().__init__()
        self._config = config
        self._cache = cache or SemanticCache(enabled=False)
        self._circuit_breaker = circuit_breaker or CircuitBreaker()
        self._semaphore = asyncio.Semaphore(concurrency_limit)

        # 延迟导入 openai，避免未安装时报错
        try:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=config.api_key,
                base_url=config.base_url,
            )
        except ImportError:
            raise RuntimeError(
                "openai package is required for OpenAI provider. "
                "Install it with: pip install openai"
            )

    async def acompletion(self, prompt: str, **kwargs) -> LLMResponse:
        """异步补全

        流程：缓存检查 -> 熔断器 -> 并发控制 -> 重试循环
        """
        # 1. 缓存检查
        cached = self._cache.get(prompt)
        if cached is not None:
            logger.debug(f"Cache hit for prompt: {prompt[:80]}...")
            response = LLMResponse(
                content=cached,
                model=self._config.model,
                provider=self.provider,
                cached=True,
            )
            self._record_success(response)
            return response

        # 2. 熔断器检查
        await self._circuit_breaker.acquire()

        # 3. 并发控制
        async with self._semaphore:
            # 4. 重试循环
            max_attempts = self._config.max_retries + 1
            last_error: Optional[Exception] = None

            for attempt in range(max_attempts):
                start_time = time.time()
                try:
                    logger.info(f"LLM request attempt {attempt + 1}/{max_attempts}")

                    response = await asyncio.wait_for(
                        self._client.chat.completions.create(
                            model=self._config.model,
                            messages=[{"role": "user", "content": prompt}],
                            temperature=self._config.temperature,
                            max_tokens=self._config.max_tokens,
                        ),
                        timeout=self._config.timeout,
                    )

                    latency = time.time() - start_time
                    content = response.choices[0].message.content or ""

                    # 构建响应
                    llm_response = LLMResponse(
                        content=content,
                        model=response.model,
                        provider=self.provider,
                        usage={
                            "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                            "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                            "total_tokens": (response.usage.prompt_tokens + response.usage.completion_tokens) if response.usage else 0,
                        },
                        latency=latency,
                        finish_reason=response.choices[0].finish_reason or "stop",
                    )

                    # 缓存响应
                    self._cache.set(prompt, content)

                    # 记录成功
                    await self._circuit_breaker.record_success()
                    self._record_success(llm_response)

                    logger.info(f"LLM response received (latency: {latency:.2f}s)")
                    return llm_response

                except CircuitBreakerOpenError:
                    raise
                except asyncio.TimeoutError:
                    last_error = TimeoutError(f"Request timeout after {self._config.timeout}s")
                    logger.warning(f"Timeout (attempt {attempt + 1}/{max_attempts})")
                except Exception as e:
                    last_error = e
                    logger.warning(f"Error (attempt {attempt + 1}/{max_attempts}): {e}")

                # 记录失败
                await self._circuit_breaker.record_failure()

                # 指数退避
                if attempt < max_attempts - 1:
                    backoff = min(2 ** attempt * 0.8, 30.0)
                    await asyncio.sleep(backoff)

            # 所有重试都失败
            self._record_failure()
            raise RuntimeError(f"All {max_attempts} attempts failed. Last error: {last_error}")

    async def acompletion_batch(self, prompts: List[str], **kwargs) -> List[LLMResponse]:
        """批量补全 — 并行执行

        使用 asyncio.gather 并行处理多个请求。
        """
        tasks = [self.acompletion(prompt, **kwargs) for prompt in prompts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 将异常转换为错误响应
        responses = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Batch request {i} failed: {result}")
                responses.append(LLMResponse(
                    content=f"[Error: {result}]",
                    model=self._config.model,
                    provider=self.provider,
                ))
            else:
                responses.append(result)

        return responses
