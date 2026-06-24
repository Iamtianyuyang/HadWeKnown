"""OpenAI 兼容 Provider — 支持所有 OpenAI 兼容的 API

支持 DeepSeek, GLM, Kimi, Qwen, OpenAI 等所有兼容 OpenAI 格式的 API。
通过 base_url 切换提供商。

改进：
- 接入令牌桶限流器
- 429 错误特殊处理（更长退避）
- 结构化日志
- 请求/响应详细记录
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
from backend.llm.rate_limiter import TokenBucketRateLimiter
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
        rate_limiter: Optional[TokenBucketRateLimiter] = None,
        concurrency_limit: int = 8,
    ):
        super().__init__()
        self._config = config
        self._cache = cache or SemanticCache(enabled=False)
        self._circuit_breaker = circuit_breaker or CircuitBreaker()
        self._rate_limiter = rate_limiter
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

        流程：缓存检查 -> 限流 -> 熔断器 -> 并发控制 -> 重试循环
        """
        request_id = f"req_{id(prompt) & 0xFFFF:04x}"
        prompt_preview = prompt[:80].replace("\n", " ")

        # 1. 缓存检查
        cached = self._cache.get(prompt)
        if cached is not None:
            logger.debug(f"[{request_id}] Cache hit: {prompt_preview}...")
            response = LLMResponse(
                content=cached,
                model=self._config.model,
                provider=self.provider,
                cached=True,
            )
            self._record_success(response)
            return response

        # 2. 限流（如果配置了限流器）
        if self._rate_limiter:
            try:
                await self._rate_limiter.acquire(timeout=60.0)
            except TimeoutError as e:
                logger.warning(f"[{request_id}] Rate limiter timeout: {e}")
                self._record_failure()
                raise

        # 3. 熔断器检查
        await self._circuit_breaker.acquire()

        # 4. 并发控制
        async with self._semaphore:
            # 5. 重试循环
            max_attempts = self._config.max_retries + 1
            last_error: Optional[Exception] = None

            for attempt in range(max_attempts):
                start_time = time.time()
                try:
                    logger.info(
                        f"[{request_id}] LLM request attempt {attempt + 1}/{max_attempts} "
                        f"model={self._config.model} prompt={prompt_preview}..."
                    )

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

                    logger.info(
                        f"[{request_id}] LLM response OK "
                        f"latency={latency:.2f}s "
                        f"tokens={llm_response.usage.get('total_tokens', 0)} "
                        f"content={content[:60]}..."
                    )
                    return llm_response

                except CircuitBreakerOpenError:
                    raise
                except asyncio.TimeoutError:
                    last_error = TimeoutError(f"Request timeout after {self._config.timeout}s")
                    logger.warning(
                        f"[{request_id}] Timeout attempt {attempt + 1}/{max_attempts} "
                        f"after {self._config.timeout}s"
                    )
                except Exception as e:
                    last_error = e
                    error_str = str(e)

                    # 429 Rate Limit 特殊处理
                    is_rate_limit = "429" in error_str or "rate" in error_str.lower()
                    if is_rate_limit:
                        logger.warning(
                            f"[{request_id}] Rate limited (429) attempt {attempt + 1}/{max_attempts}: {e}"
                        )
                    else:
                        logger.warning(
                            f"[{request_id}] Error attempt {attempt + 1}/{max_attempts}: {e}"
                        )

                # 记录失败
                await self._circuit_breaker.record_failure()

                # 指数退避（429 错误使用更长退避）
                if attempt < max_attempts - 1:
                    is_rate_limit = last_error and (
                        "429" in str(last_error) or "rate" in str(last_error).lower()
                    )
                    if is_rate_limit:
                        # 429 错误：更长退避，最大 60 秒
                        backoff = min(2 ** attempt * 2.0, 60.0)
                        logger.info(f"[{request_id}] Rate limit backoff: {backoff:.1f}s")
                    else:
                        # 其他错误：标准退避，最大 30 秒
                        backoff = min(2 ** attempt * 0.8, 30.0)
                    await asyncio.sleep(backoff)

            # 所有重试都失败
            self._record_failure()
            raise RuntimeError(
                f"[{request_id}] All {max_attempts} attempts failed. "
                f"Last error: {last_error}"
            )

    async def acompletion_batch(self, prompts: List[str], **kwargs) -> List[LLMResponse]:
        """批量补全 — 并行执行

        使用 asyncio.gather 并行处理多个请求。
        失败的请求返回错误响应而不是抛出异常。
        """
        batch_id = f"batch_{int(time.time()) & 0xFFFF:04x}"
        logger.info(f"[{batch_id}] Starting batch of {len(prompts)} requests")

        start_time = time.time()
        tasks = [self.acompletion(prompt, **kwargs) for prompt in prompts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 将异常转换为错误响应
        responses = []
        error_count = 0
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_count += 1
                logger.error(f"[{batch_id}] Batch request {i} failed: {result}")
                responses.append(LLMResponse(
                    content=f"[Error: {result}]",
                    model=self._config.model,
                    provider=self.provider,
                ))
            else:
                responses.append(result)

        elapsed = time.time() - start_time
        logger.info(
            f"[{batch_id}] Batch complete: {len(responses)} responses, "
            f"{error_count} errors, {elapsed:.2f}s total"
        )

        return responses

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息（包含限流器和熔断器状态）"""
        stats = super().get_stats()
        stats["circuit_breaker"] = self._circuit_breaker.get_stats()
        if self._rate_limiter:
            stats["rate_limiter"] = self._rate_limiter.get_stats()
        return stats
