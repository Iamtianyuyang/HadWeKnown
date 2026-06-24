from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Any, Callable

# Global log callback - can be set to forward logs to webui
_log_callback: Callable[[dict[str, Any]], None] | None = None
_log_context: dict[str, Any] = {}  # Store timeline, day, etc.


def set_log_callback(callback: Callable[[dict[str, Any]], None] | None) -> None:
    """Set a callback to receive log entries for webui."""
    global _log_callback
    _log_callback = callback


def set_log_context(**context: Any) -> None:
    """Set context (timeline, day, etc.) for log entries."""
    global _log_context
    _log_context = context.copy()


def clear_log_context() -> None:
    """Clear the log context."""
    global _log_context
    _log_context = {}


class WebUIHandler(logging.Handler):
    """Custom logging handler that forwards logs to webui via callback."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            entry = {
                "level": record.levelname.lower(),
                "message": self.format(record),
                "logger_name": record.name,
            }
            # Add context
            entry.update(_log_context)

            # Forward via callback if set
            if _log_callback:
                _log_callback(entry)
        except Exception:
            self.handleError(record)


# Configure logging for LLM API requests
logger = logging.getLogger("v1.simulation.llm")
logger.setLevel(logging.DEBUG)
logger.propagate = False  # Don't propagate to root logger

# Clear existing handlers
logger.handlers = []

# Add console handler
console_handler = logging.StreamHandler()
console_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
console_handler.setFormatter(console_formatter)
console_handler.setLevel(logging.INFO)  # Only INFO+ to console
logger.addHandler(console_handler)

# Add webui handler
webui_handler = WebUIHandler()
webui_formatter = logging.Formatter("%(message)s")  # Simple message for webui
webui_handler.setFormatter(webui_formatter)
webui_handler.setLevel(logging.DEBUG)  # All levels to webui
logger.addHandler(webui_handler)


class CircuitBreakerError(Exception):
    """熔断器打开时抛出的错误。"""
    pass


@dataclass
class CircuitBreaker:
    """熔断器，防止持续请求失败的服务。"""
    failure_threshold: int = 5  # 连续失败阈值
    recovery_timeout: float = 30.0  # 恢复等待时间（秒）
    half_open_max_calls: int = 2  # 半开状态允许的请求数

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 2,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        self._state: str = "closed"  # closed, open, half_open
        self._failure_count: int = 0
        self._last_failure_time: float = 0.0
        self._half_open_calls: int = 0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """获取执行权限，熔断器打开时抛出异常。"""
        async with self._lock:
            now = time.time()

            if self._state == "open":
                if now - self._last_failure_time >= self.recovery_timeout:
                    # 切换到半开状态
                    self._state = "half_open"
                    self._half_open_calls = 0
                else:
                    raise CircuitBreakerError(
                        f"Circuit breaker is open, waiting {self.recovery_timeout - (now - self._last_failure_time):.1f}s"
                    )

            if self._state == "half_open":
                if self._half_open_calls >= self.half_open_max_calls:
                    raise CircuitBreakerError("Circuit breaker half-open limit reached")
                self._half_open_calls += 1

    async def record_success(self) -> None:
        """记录成功，重置熔断器。"""
        async with self._lock:
            self._failure_count = 0
            if self._state in ("open", "half_open"):
                self._state = "closed"
            self._half_open_calls = 0

    async def record_failure(self) -> None:
        """记录失败，可能触发熔断器打开。"""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()

            if self._state == "half_open":
                # 半开状态下失败立即打开
                self._state = "open"
            elif self._state == "closed" and self._failure_count >= self.failure_threshold:
                self._state = "open"

    def state(self) -> str:
        return self._state


class RateLimiter:
    """令牌桶限流。"""

    def __init__(self, max_tokens: int = 20, refill_rate: float = 5.0) -> None:
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self._max_tokens = max_tokens
        self._tokens = max_tokens
        self._refill_rate = refill_rate  # 每秒补充的令牌数
        self._last_refill = time.perf_counter()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1, timeout: float = 10.0) -> bool:
        """获取令牌，返回是否成功。"""
        start_time = time.perf_counter()

        async with self._lock:
            while True:
                now = time.perf_counter()

                # 补充令牌
                elapsed = now - self._last_refill
                new_tokens = elapsed * self._refill_rate
                self._tokens = min(self._max_tokens, self._tokens + new_tokens)
                self._last_refill = now

                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True

                if now - start_time >= timeout:
                    return False

                # 计算需要等待的时间
                wait_time = (tokens - self._tokens) / self._refill_rate
                wait_time = min(wait_time, 0.1)  # 最多等待 0.1 秒再检查
                await asyncio.sleep(wait_time)


class BaseLLM:
    provider: str = "base"

    def __init__(self) -> None:
        self.call_count = 0
        self.cache_hits = 0
        self.total_latency_seconds = 0.0
        self.batch_count = 0  # 统计批量请求次数
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=30.0,
            half_open_max_calls=2
        )
        self.rate_limiter = RateLimiter(
            max_tokens=20,  # 桶容量
            refill_rate=5.0   # 每秒补充 5 个令牌
        )

    async def acompletion(self, prompt: str) -> str:
        raise NotImplementedError

    async def acompletion_batch(self, prompts: list[str]) -> list[str]:
        """
        批量完成接口 - 默认逐个调用。
        子类可以覆盖此方法以实现真正的批量请求。
        """
        results = []
        for prompt in prompts:
            result = await self.acompletion(prompt)
            results.append(result)
        return results

    def stats(self) -> dict[str, Any]:
        avg_latency = self.total_latency_seconds / self.call_count if self.call_count else 0.0
        return {
            "provider": self.provider,
            "call_count": self.call_count,
            "cache_hits": self.cache_hits,
            "batch_count": self.batch_count,
            "avg_latency_seconds": round(avg_latency, 4),
            "circuit_breaker": self.circuit_breaker.state(),
        }


class RuleBasedLLM(BaseLLM):
    """无外部依赖的本地占位 LLM。"""

    provider = "rule_based"

    def __init__(self) -> None:
        super().__init__()

    @staticmethod
    def _pick(prompt: str, options: list[str]) -> str:
        if not options:
            return ""
        idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % len(options)
        return options[idx]

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        p = prompt
        name = "我"
        if "你是" in p:
            try:
                name = p.split("你是", 1)[1].split("，", 1)[0]
            except Exception:
                name = "我"

        exam_ctx = any(k in p for k in ["月考", "期中", "一模", "二模", "高考"])
        has_future = "来自未来的记忆" in p
        high_anxiety = "anxiety=0.7" in p or "anxiety=0.8" in p or "anxiety=0.9" in p
        high_social = "social=0.7" in p or "social=0.8" in p or "social=0.9" in p
        low_discipline = "discipline=0.2" in p or "discipline=0.3" in p or "discipline=0.4" in p

        if has_future:
            options = [
                f"我是{name}，我先用25分钟重做昨天最错的数学题组，再写3条复盘，避免重蹈覆辙。",
                f"我是{name}，我今晚把英语错题按语法分类，只做两类薄弱点，防止再次失分。",
                f"我是{name}，我会先稳住情绪，按番茄钟完成物理专题，再记录一次卡点原因。",
            ]
            return self._pick(p, options)
        if exam_ctx and high_anxiety:
            options = [
                f"我是{name}，考前先做10分钟呼吸和公式默写，再做一套中等题，先把手感找回来。",
                f"我是{name}，我先把焦虑写成清单，只解最关键3题，避免被难题拖垮。",
            ]
            return self._pick(p, options)
        if high_social:
            options = [
                f"我是{name}，我先和同桌互讲一题化学大题，再独立完成同类题检验是否真懂。",
                f"我是{name}，我会先答疑30分钟，再锁定自己语文阅读错因，避免只顾别人。",
            ]
            return self._pick(p, options)
        if low_discipline:
            options = [
                f"我是{name}，我先关掉手机45分钟，只做数学填空12题，完成后再休息10分钟。",
                f"我是{name}，我把今天拆成三段任务，每段只做一科，先把最容易拖延的英语完成。",
            ]
            return self._pick(p, options)

        options = [
            f"我是{name}，我先完成今天最弱科目的错题复盘，再用30分钟做同类迁移题巩固。",
            f"我是{name}，我会先做一套限时训练，再按失分点回补知识，确保今天有可见进步。",
            f"我是{name}，我先把学习计划压缩为三件事，逐项打勾执行，避免低效熬时长。",
        ]
        return self._pick(p, options)


class MockLLM(BaseLLM):
    """测试模式 LLM Mock - 不需要真实 API 调用
    
    特点：
    - 从 JSON 文件读取预定义响应（约10000条）
    - 确定性响应（相同输入相同输出）
    - 基于学生上下文智能匹配响应
    - 无网络依赖，适合快速测试
    """
    
    provider = "mock"
    
    def __init__(self, mode: str = "deterministic") -> None:
        super().__init__()
        self.mode = mode
        self._call_log: list[str] = []
        self._responses: list[dict] = []
        self._responses_by_scene: dict[str, list[str]] = {}
        self._load_responses()
    
    def _load_responses(self) -> None:
        """从 JSON 文件加载响应"""
        import json as json_module
        from pathlib import Path
        
        # 尝试从多个位置加载
        possible_paths = [
            Path(__file__).parent.parent.parent / "config" / "mock_responses.json",
            Path("v1/config/mock_responses.json"),
        ]
        
        for path in possible_paths:
            if path.exists():
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json_module.load(f)
                        self._responses = data.get("responses", [])
                        # 按场景分组
                        for item in self._responses:
                            scene = item.get("scene", "general")
                            response = item.get("response", "")
                            if scene not in self._responses_by_scene:
                                self._responses_by_scene[scene] = []
                            self._responses_by_scene[scene].append(response)
                        return
                except Exception:
                    pass
        
        # 如果加载失败，使用默认响应
        self._responses_by_scene = {
            "general": [
                "我会按计划复习，先回顾昨天的知识点，再预习明天的内容。",
                "我先做30分钟限时训练，然后分析错题原因，确保真正掌握。",
            ]
        }
    
    @staticmethod
    def _pick(prompt: str, options: list[str]) -> str:
        if not options:
            return ""
        idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % len(options)
        return options[idx]
    
    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        self._call_log.append(prompt[:100])
        
        # 解析学生信息
        name = "我"
        if "你是" in prompt:
            try:
                name = prompt.split("你是", 1)[1].split("，", 1)[0]
            except Exception:
                name = "我"
        
        # 解析上下文，确定场景
        has_future = "来自未来的记忆" in prompt
        exam_ctx = any(k in prompt for k in ["月考", "期中", "一模", "二模", "高考"])
        high_anxiety = any(f"anxiety={v}" in prompt for v in ["0.7", "0.8", "0.9"])
        high_social = any(f"social={v}" in prompt for v in ["0.7", "0.8", "0.9"])
        low_discipline = any(f"discipline={v}" in prompt for v in ["0.2", "0.3", "0.4"])
        
        # 根据上下文选择场景
        if has_future:
            scene = "future_memory"
        elif exam_ctx and high_anxiety:
            scene = "exam_anxiety"
        elif high_social:
            scene = "social_type"
        elif low_discipline:
            scene = "low_discipline"
        else:
            # 根据时间随机选择场景
            import random
            scenes = ["general", "morning", "afternoon", "evening", "weekend"]
            scene = random.choice(scenes)
        
        # 从对应场景获取响应
        if scene in self._responses_by_scene and self._responses_by_scene[scene]:
            response = self._pick(prompt, self._responses_by_scene[scene])
        elif "general" in self._responses_by_scene and self._responses_by_scene["general"]:
            response = self._pick(prompt, self._responses_by_scene["general"])
        else:
            response = f"我是{name}，我会按计划完成今天的学习任务。"
        
        # 将{name}占位符替换为实际学生名字
        response = response.replace("{name}", name)
        
        return response
    
    def get_call_log(self) -> list[str]:
        """获取调用记录"""
        return self._call_log.copy()


@dataclass
class OpenAICompatConfig:
    api_key: str
    base_url: str
    model: str
    temperature: float = 0.7
    max_tokens: int = 512
    timeout_seconds: int = 30
    max_retries: int = 2
    retry_base_seconds: float = 0.8
    retry_max_seconds: float = 8.0
    enable_response_cache: bool = False
    cache_max_entries: int = 500
    cache_semantic_key: bool = True  # 使用语义化缓存键而非完整 prompt
    enable_batch_requests: bool = False  # 启用批量请求
    batch_size: int = 4  # 每批包含的请求数量
    batch_format: str = "separator"  # 批量格式：separator（分隔线）或 json（JSON 格式）
    # 防阻塞配置
    circuit_failure_threshold: int = 5  # 熔断器失败阈值
    circuit_recovery_timeout: float = 30.0  # 熔断器恢复时间
    rate_limit_max_tokens: int = 20  # 限流器最大令牌数
    rate_limit_refill_rate: float = 5.0  # 限流器令牌补充速率
    request_timeout_soft: float = 10.0  # 软超时（提前取消）
    enable_concurrency_limit: bool = True  # 启用并发限制
    max_concurrent_requests: int = 8  # 最大并发请求数


class PromptNormalizer:
    """Prompt 规范化器，用于生成语义化缓存键。"""

    # 需要标准化的数字模式
    _SCORE_PATTERN = re.compile(r"当前成绩[：:]\s*\d+\.?\d*\s*分")
    _MOOD_PATTERN = re.compile(r"今日情绪[：:]\s*\d+\.?\d*")
    _ANXIETY_PATTERN = re.compile(r"焦虑水平[：:]\s*\d+\.?\d*")
    _SLEEP_PATTERN = re.compile(r"昨夜睡眠[：:]\s*\d+\.?\d*\s*小时")
    _STUDY_HOURS_PATTERN = re.compile(r"今日计划学习时长[：:]\s*\d+\.?\d*\s*小时")
    _DAYS_LEFT_PATTERN = re.compile(r"距高考还有\s*\d+\s*天")

    # 性格参数模式 - 保留范围类别而不是具体数值
    _PERSONALITY_PATTERN = re.compile(
        r"性格参数（0-1）[：:]\s*anxiety=(\d+\.?\d*)\s*,\s*social=(\d+\.?\d*)\s*,\s*discipline=(\d+\.?\d*)"
    )

    @classmethod
    def _bucketize(cls, value: float) -> str:
        """将连续值分桶为离散类别。"""
        if value < 0.2:
            return "very_low"
        if value < 0.4:
            return "low"
        if value < 0.6:
            return "medium"
        if value < 0.8:
            return "high"
        return "very_high"

    @classmethod
    def normalize_for_cache(cls, prompt: str) -> str:
        """
        生成语义化缓存键：
        - 移除微小变化的数值（成绩、情绪等）
        - 将连续值分桶
        - 保留核心语义特征
        """
        key = prompt

        # 替换变化的数值为固定标记
        key = cls._SCORE_PATTERN.sub("当前成绩：{score}", key)
        key = cls._MOOD_PATTERN.sub("今日情绪：{mood}", key)
        key = cls._ANXIETY_PATTERN.sub("焦虑水平：{anxiety}", key)
        key = cls._SLEEP_PATTERN.sub("昨夜睡眠：{sleep}小时", key)
        key = cls._STUDY_HOURS_PATTERN.sub("今日计划学习时长：{study_hours}小时", key)
        key = cls._DAYS_LEFT_PATTERN.sub("距高考还有{days_left}天", key)

        # 分桶性格参数
        def _replace_personality(match: re.Match) -> str:
            anxiety = float(match.group(1))
            social = float(match.group(2))
            discipline = float(match.group(3))
            return (
                f"性格参数（0-1）：anxiety={cls._bucketize(anxiety)},"
                f"social={cls._bucketize(social)},discipline={cls._bucketize(discipline)}"
            )

        key = cls._PERSONALITY_PATTERN.sub(_replace_personality, key)

        # 压缩空白字符
        key = re.sub(r"\s+", " ", key).strip()

        return key

    @classmethod
    def fingerprint(cls, prompt: str) -> str:
        """生成规范化后的 prompt 指纹。"""
        normalized = cls.normalize_for_cache(prompt)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class OpenAICompatibleLLM(BaseLLM):
    provider = "openai"

    def __init__(self, cfg: OpenAICompatConfig) -> None:
        super().__init__()
        try:
            from openai import AsyncOpenAI
        except Exception as e:  # pragma: no cover
            raise RuntimeError("openai package is required for request_type=openai") from e
        self._cfg = cfg
        self._client = AsyncOpenAI(
            api_key=cfg.api_key,
            base_url=cfg.base_url,
        )
        self._model = cfg.model
        self._api_key = cfg.api_key
        self._api_base = cfg.base_url
        self._cache: dict[str, str] = {}
        self._cache_order: list[str] = []

        # 配置熔断器和限流器
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=cfg.circuit_failure_threshold,
            recovery_timeout=cfg.circuit_recovery_timeout,
            half_open_max_calls=2
        )
        self.rate_limiter = RateLimiter(
            max_tokens=cfg.rate_limit_max_tokens,
            refill_rate=cfg.rate_limit_refill_rate
        )

        # 并发控制
        self._concurrency_semaphore: asyncio.Semaphore | None = None
        if cfg.enable_concurrency_limit:
            self._concurrency_semaphore = asyncio.Semaphore(cfg.max_concurrent_requests)

    def _get_cache_key(self, prompt: str) -> str:
        """获取缓存键，根据配置决定是否使用语义化键。"""
        if self._cfg.cache_semantic_key:
            return PromptNormalizer.fingerprint(prompt)
        return prompt

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        if str(exc).strip().lower() == "empty response from llm":
            return True
        status_code = getattr(exc, "status_code", None)
        if status_code in {408, 409, 429, 500, 502, 503, 504}:
            return True
        name = exc.__class__.__name__.lower()
        retryable_names = [
            "ratelimit",
            "timeout",
            "connection",
            "apierror",
            "servererror",
            "serviceunavailable",
        ]
        return any(key in name for key in retryable_names)

    def _cache_get(self, prompt: str) -> str | None:
        if not self._cfg.enable_response_cache:
            return None
        key = self._get_cache_key(prompt)
        value = self._cache.get(key)
        if value is not None:
            self.cache_hits += 1
        return value

    def _cache_set(self, prompt: str, value: str) -> None:
        if not self._cfg.enable_response_cache:
            return
        key = self._get_cache_key(prompt)
        if key in self._cache:
            self._cache[key] = value
            return
        if len(self._cache_order) >= max(1, int(self._cfg.cache_max_entries)):
            old = self._cache_order.pop(0)
            self._cache.pop(old, None)
        self._cache[key] = value
        self._cache_order.append(key)

    @staticmethod
    def _extract_wrapped_content(text: str) -> str:
        raw = (text or "").strip()
        if not raw:
            return raw

        candidate = raw
        if raw.lower().startswith("full response:"):
            candidate = raw.split(":", 1)[1].strip()

        if not (candidate.startswith("{") and candidate.endswith("}")):
            return raw

        try:
            payload = json.loads(candidate)
        except Exception:
            return raw

        try:
            choices = payload.get("choices") or []
            first = choices[0] if choices else {}
            message = first.get("message") or {}
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
        except Exception:
            pass
        return raw

    async def acompletion(self, prompt: str) -> str:
        request_id = f"req_{id(prompt) & 0xFFFF:04x}"
        prompt_preview = prompt[:60].replace("\n", " ")

        cached = self._cache_get(prompt)
        if cached is not None:
            logger.debug(f"[{request_id}] Cache hit: {prompt_preview}...")
            return cached

        # 检查熔断器
        await self.circuit_breaker.acquire()

        # 获取限流令牌（增加超时到 30 秒）
        if not await self.rate_limiter.acquire(timeout=30.0):
            await self.circuit_breaker.record_failure()
            logger.warning(f"[{request_id}] Rate limit timeout after 30s, tokens: {self.rate_limiter._tokens:.1f}/{self.rate_limiter.max_tokens}")
            raise RuntimeError("Rate limit exceeded, request timed out waiting for tokens")

        # 并发控制
        if self._concurrency_semaphore:
            await self._concurrency_semaphore.acquire()

        try:
            max_attempts = max(1, int(self._cfg.max_retries) + 1)
            last_exc: Exception | None = None

            for attempt in range(max_attempts):
                start = time.perf_counter()
                try:
                    # 使用软超时，比硬超时更激进
                    use_timeout = self._cfg.request_timeout_soft if attempt == 0 else self._cfg.timeout_seconds

                    # 日志请求信息
                    logger.info(f"[{request_id}] LLM request attempt {attempt + 1}/{max_attempts} model={self._model} prompt={prompt_preview}...")
                    logger.debug(f"[{request_id}] Request details - temperature: {self._cfg.temperature}, max_tokens: {self._cfg.max_tokens}, timeout: {use_timeout}s")

                    # 使用 OpenAI 客户端调用
                    resp = await asyncio.wait_for(
                        self._client.chat.completions.create(
                            model=self._model,
                            messages=[{"role": "user", "content": prompt}],
                            temperature=self._cfg.temperature,
                            max_tokens=self._cfg.max_tokens,
                            timeout=use_timeout,
                        ),
                        timeout=use_timeout
                    )

                    latency = time.perf_counter() - start

                    # 日志响应信息
                    logger.info(f"[{request_id}] LLM response OK latency={latency:.2f}s")

                    # Check finish_reason
                    finish_reason = None
                    if hasattr(resp.choices[0], 'finish_reason'):
                        finish_reason = resp.choices[0].finish_reason
                        if finish_reason == 'length':
                            logger.warning(f"Response truncated due to max_tokens limit (finish_reason={finish_reason}), consider increasing max_tokens")
                        elif finish_reason != 'stop' and finish_reason is not None:
                            logger.debug(f"Finish reason: {finish_reason}")

                    # 尝试将响应转换为字典以便日志记录
                    try:
                        resp_dict = resp.model_dump() if hasattr(resp, 'model_dump') else dict(resp)
                        logger.debug(f"Full response: {json.dumps(resp_dict, ensure_ascii=False)}")
                    except Exception:
                        logger.debug(f"Response object: {resp}")

                    # 只取最终回答内容，不使用 reasoning 字段，避免把思维过程写入“当日决策”
                    msg = resp.choices[0].message
                    content = ""
                    if hasattr(msg, 'content') and msg.content:
                        content = msg.content
                    elif hasattr(msg, 'model_dump'):
                        msg_dict = msg.model_dump()
                        if isinstance(msg_dict.get('content'), str):
                            content = msg_dict.get('content', '')
                    content = self._extract_wrapped_content(str(content or "").strip())
                    logger.debug(f"[{request_id}] Response content: {content[:100]}...")

                    if not content:
                        logger.warning(f"[{request_id}] Empty response from LLM")
                        raise RuntimeError("empty response from LLM")

                    self.call_count += 1
                    self.total_latency_seconds += latency
                    self._cache_set(prompt, content)
                    await self.circuit_breaker.record_success()
                    logger.info(f"[{request_id}] LLM call complete, latency={latency:.2f}s, content_len={len(content)}")
                    return content

                except asyncio.TimeoutError:
                    # 软超时，记录但可以重试
                    self.total_latency_seconds += time.perf_counter() - start
                    last_exc = RuntimeError(f"Request soft timeout after {use_timeout}s")
                    logger.warning(f"[{request_id}] Timeout attempt {attempt + 1}/{max_attempts}: {last_exc}")
                    if attempt >= max_attempts - 1:
                        break
                    logger.debug(f"[{request_id}] Retrying after timeout...")

                except Exception as exc:  # pragma: no cover
                    self.total_latency_seconds += time.perf_counter() - start
                    last_exc = exc
                    logger.warning(f"[{request_id}] Error attempt {attempt + 1}/{max_attempts}: {exc}")
                    if attempt >= max_attempts - 1 or not self._is_retryable(exc):
                        break

                    # 更快的退避策略：使用较短的初始延迟和较小的抖动
                    # 对于 429 (rate limit)，使用更长的等待时间
                    status_code = getattr(exc, "status_code", None)
                    if status_code == 429:
                        # 限流错误，使用更长的退避时间
                        backoff = min(
                            60.0,  # 最大 60 秒
                            float(self._cfg.retry_base_seconds) * (2.0 ** attempt),
                        )
                        logger.warning(f"[{request_id}] Rate limited (429), backoff: {backoff:.1f}s")
                    else:
                        backoff = min(
                            float(self._cfg.retry_max_seconds),
                            float(self._cfg.retry_base_seconds) * (1.5 ** attempt),
                        )
                    # 更小的抖动范围
                    jitter = random.uniform(0, backoff * 0.1)
                    wait_time = backoff + jitter
                    logger.debug(f"[{request_id}] Retrying in {wait_time:.2f}s...")
                    await asyncio.sleep(wait_time)

            # 所有重试都失败
            await self.circuit_breaker.record_failure()
            logger.error(f"[{request_id}] All {max_attempts} attempts failed. Last error: {last_exc}")
            if last_exc is not None:
                raise last_exc
            raise RuntimeError(f"[{request_id}] LLM request failed unexpectedly")

        finally:
            if self._concurrency_semaphore:
                self._concurrency_semaphore.release()

    async def acompletion_batch(self, prompts: list[str]) -> list[str]:
        """
        批量请求：先检查缓存，未命中的使用批量处理。
        支持两种格式：
        - separator: 使用分隔线分隔回答
        - json: 返回 JSON 格式的回答数组
        """
        logger.info(f"Batch request received: {len(prompts)} prompts")
        logger.debug(f"Batch format: {self._cfg.batch_format if self._cfg.enable_batch_requests else 'disabled (using single requests)'}")

        if not self._cfg.enable_batch_requests or len(prompts) <= 1:
            # 批量未启用或只有一个请求，走单个请求流程
            logger.debug("Batch requests disabled or only 1 prompt, using single request flow")
            return await super().acompletion_batch(prompts)

        # 第一步：检查缓存
        results: list[str | None] = []
        uncached_prompts: list[tuple[int, str]] = []  # (索引, prompt)

        for idx, prompt in enumerate(prompts):
            cached = self._cache_get(prompt)
            if cached is not None:
                results.append(cached)
            else:
                results.append(None)
                uncached_prompts.append((idx, prompt))

        logger.info(f"Cache hits: {len(prompts) - len(uncached_prompts)}/{len(prompts)}, uncached: {len(uncached_prompts)}")

        if not uncached_prompts:
            # 全部命中缓存
            logger.info("All prompts hit cache, returning cached results")
            return [r for r in results if r is not None]

        self.batch_count += 1

        # 根据配置选择批量格式
        if self._cfg.batch_format == "json":
            logger.info("Using JSON batch format")
            return await self._acompletion_batch_json(results, uncached_prompts)
        else:
            logger.info("Using separator batch format")
            return await self._acompletion_batch_separator(results, uncached_prompts)

    async def _acompletion_batch_json(self, results: list[str | None], uncached_prompts: list[tuple[int, str]]) -> list[str]:
        """JSON 格式的批量请求：返回 JSON 数组。"""
        import json

        max_attempts = max(1, int(self._cfg.max_retries) + 1)
        last_exc: Exception | None = None
        batch_start = time.perf_counter()

        # 构建 JSON 格式的批量请求
        batch_prompt = (
            "请同时回答以下多个问题，返回一个纯 JSON 数组（不要任何 markdown 格式，不要代码块标记），数组中每个元素是对应问题的回答字符串。\n\n"
            f"JSON 格式：[\"回答1\", \"回答2\", \"回答3\"]\n\n"
            "问题列表：\n"
        )
        for idx, (orig_idx, prompt) in enumerate(uncached_prompts):
            batch_prompt += f"{idx + 1}. {prompt}\n\n"

        logger.info(f"JSON batch prompt created for {len(uncached_prompts)} prompts")
        logger.debug(f"Full JSON batch prompt: {batch_prompt}")

        # 批量请求也检查熔断器
        await self.circuit_breaker.acquire()

        # 获取限流令牌（批量请求消耗更多令牌）
        batch_tokens = min(len(uncached_prompts), 5)  # 最多消耗 5 个令牌
        if not await self.rate_limiter.acquire(tokens=batch_tokens, timeout=5.0):
            logger.warning("Rate limit exceeded for batch request, falling back to single requests")
            await self.circuit_breaker.record_failure()
            # 退回到逐个请求
            for orig_idx, prompt in uncached_prompts:
                single_result = await self.acompletion(prompt)
                results[orig_idx] = single_result
            return [r for r in results if r is not None]

        for attempt in range(max_attempts):
            try:
                # 批量请求也使用软超时
                use_timeout = self._cfg.request_timeout_soft * 1.5 if attempt == 0 else self._cfg.timeout_seconds * 2

                logger.info(f"Sending JSON batch LLM API request (attempt {attempt + 1}/{max_attempts}, timeout: {use_timeout}s)")

                resp = await asyncio.wait_for(
                    self._client.chat.completions.create(
                        model=self._model,
                        messages=[{"role": "user", "content": batch_prompt}],
                        temperature=self._cfg.temperature,
                        max_tokens=self._cfg.max_tokens * len(uncached_prompts),
                        timeout=use_timeout,
                    ),
                    timeout=use_timeout
                )

                latency = time.perf_counter() - batch_start
                logger.info(f"JSON batch LLM API response received (total latency: {latency:.2f}s)")

                # 尝试将响应转换为字典以便日志记录
                try:
                    resp_dict = resp.model_dump() if hasattr(resp, 'model_dump') else dict(resp)
                    logger.debug(f"Full batch response: {json.dumps(resp_dict, ensure_ascii=False)}")
                except Exception:
                    logger.debug(f"Batch response object: {resp}")

                content = self._extract_wrapped_content((resp.choices[0].message.content or "").strip())
                logger.debug(f"Batch response content: {content}")

                if not content:
                    logger.warning("Empty batch response from LLM")
                    raise RuntimeError("empty batch response from LLM")

                # 解析 JSON 响应
                # 尝试提取 JSON（可能被 markdown 包裹）
                json_str = content
                # 如果有 markdown 代码块，提取其中的内容
                if "```json" in content:
                    json_str = content.split("```json", 1)[1].split("```", 1)[0].strip()
                elif "```" in content:
                    json_str = content.split("```", 1)[1].split("```", 1)[0].strip()

                # 尝试解析 JSON
                parsed = json.loads(json_str)

                # 提取回答数组
                responses: list[str] = []
                if isinstance(parsed, list):
                    responses = parsed
                elif isinstance(parsed, dict):
                    # 尝试从字典中找数组
                    for key in ["answers", "responses", "results", "output"]:
                        if key in parsed and isinstance(parsed[key], list):
                            responses = parsed[key]
                            break
                    # 如果没找到，尝试取所有值
                    if not responses:
                        responses = [str(v) for v in parsed.values() if isinstance(v, (str, int, float))]

                # 确保都是字符串
                responses = [str(r).strip() for r in responses]

                # 确保数量匹配
                if len(responses) < len(uncached_prompts):
                    # 响应数量不足，退回到逐个请求
                    for orig_idx, prompt in uncached_prompts:
                        single_result = await self.acompletion(prompt)
                        results[orig_idx] = single_result
                    await self.circuit_breaker.record_success()
                    return [r for r in results if r is not None]

                # 填充结果
                for idx, (orig_idx, prompt) in enumerate(uncached_prompts):
                    if idx < len(responses):
                        response_text = responses[idx].strip()
                        results[orig_idx] = response_text
                        self._cache_set(prompt, response_text)

                self.call_count += len(uncached_prompts)
                self.total_latency_seconds += time.perf_counter() - batch_start
                await self.circuit_breaker.record_success()

                return [r for r in results if r is not None]

            except json.JSONDecodeError as exc:
                last_exc = RuntimeError(f"Failed to parse JSON response: {exc}")
                if attempt >= max_attempts - 1:
                    break
                # JSON 解析失败，下次尝试用分隔线格式
                await asyncio.sleep(0.5)
            except Exception as exc:
                last_exc = exc
                if attempt >= max_attempts - 1 or not self._is_retryable(exc):
                    break
                backoff = min(
                    float(self._cfg.retry_max_seconds),
                    float(self._cfg.retry_base_seconds) * (1.5 ** attempt),
                )
                await asyncio.sleep(backoff + random.uniform(0, backoff * 0.1))

        # 批量失败，记录熔断器并退回到逐个请求
        await self.circuit_breaker.record_failure()
        for orig_idx, prompt in uncached_prompts:
            single_result = await self.acompletion(prompt)
            results[orig_idx] = single_result
        return [r for r in results if r is not None]

    async def _acompletion_batch_separator(self, results: list[str | None], uncached_prompts: list[tuple[int, str]]) -> list[str]:
        """分隔线格式的批量请求：使用「---回答分隔线---」分隔回答。"""
        max_attempts = max(1, int(self._cfg.max_retries) + 1)
        last_exc: Exception | None = None
        batch_start = time.perf_counter()

        # 将多个 prompt 打包成一个请求
        # 使用编号格式来组织多个请求
        batch_prompt = "请同时回答以下多个问题，每个回答用「---回答分隔线---」分隔：\n\n"
        for idx, (orig_idx, prompt) in enumerate(uncached_prompts):
            batch_prompt += f"【问题 {idx + 1}】\n{prompt}\n\n"

        logger.info(f"Separator batch prompt created for {len(uncached_prompts)} prompts")
        logger.debug(f"Full separator batch prompt: {batch_prompt}")

        # 批量请求也检查熔断器
        await self.circuit_breaker.acquire()

        # 获取限流令牌（批量请求消耗更多令牌）
        batch_tokens = min(len(uncached_prompts), 5)  # 最多消耗 5 个令牌
        if not await self.rate_limiter.acquire(tokens=batch_tokens, timeout=5.0):
            logger.warning("Rate limit exceeded for separator batch request, falling back to single requests")
            await self.circuit_breaker.record_failure()
            # 退回到逐个请求
            for orig_idx, prompt in uncached_prompts:
                single_result = await self.acompletion(prompt)
                results[orig_idx] = single_result
            return [r for r in results if r is not None]

        for attempt in range(max_attempts):
            try:
                # 批量请求也使用软超时
                use_timeout = self._cfg.request_timeout_soft * 1.5 if attempt == 0 else self._cfg.timeout_seconds * 2

                logger.info(f"Sending separator batch LLM API request (attempt {attempt + 1}/{max_attempts}, timeout: {use_timeout}s)")

                resp = await asyncio.wait_for(
                    self._client.chat.completions.create(
                        model=self._model,
                        messages=[{"role": "user", "content": batch_prompt}],
                        temperature=self._cfg.temperature,
                        max_tokens=self._cfg.max_tokens * len(uncached_prompts),
                        timeout=use_timeout,
                    ),
                    timeout=use_timeout
                )

                latency = time.perf_counter() - batch_start
                logger.info(f"Separator batch LLM API response received (total latency: {latency:.2f}s)")

                # 尝试将响应转换为字典以便日志记录
                try:
                    import json
                    resp_dict = resp.model_dump() if hasattr(resp, 'model_dump') else dict(resp)
                    logger.debug(f"Full separator batch response: {json.dumps(resp_dict, ensure_ascii=False)}")
                except Exception:
                    logger.debug(f"Separator batch response object: {resp}")

                content = self._extract_wrapped_content((resp.choices[0].message.content or "").strip())
                logger.debug(f"Separator batch response content: {content}")

                if not content:
                    logger.warning("Empty separator batch response from LLM")
                    raise RuntimeError("empty batch response from LLM")

                # 解析批量响应
                # 先尝试用分隔线分割
                responses = content.split("---回答分隔线---")

                # 如果没有分隔线，尝试按问题编号分割
                if len(responses) == 1:
                    # 尝试通过 "【问题" 或 "【回答" 分割
                    responses = re.split(r"【问题\s*\d+】|【回答\s*\d+】", content)
                    # 过滤空字符串
                    responses = [r.strip() for r in responses if r.strip()]

                # 确保数量匹配
                if len(responses) < len(uncached_prompts):
                    # 响应数量不足，退回到逐个请求
                    pass
                    # 逐个请求未命中的
                    for orig_idx, prompt in uncached_prompts:
                        single_result = await self.acompletion(prompt)
                        results[orig_idx] = single_result
                    await self.circuit_breaker.record_success()
                    return [r for r in results if r is not None]

                # 填充结果
                for idx, (orig_idx, prompt) in enumerate(uncached_prompts):
                    if idx < len(responses):
                        response_text = responses[idx].strip()
                        results[orig_idx] = response_text
                        self._cache_set(prompt, response_text)

                self.call_count += len(uncached_prompts)
                self.total_latency_seconds += time.perf_counter() - batch_start
                await self.circuit_breaker.record_success()

                return [r for r in results if r is not None]

            except Exception as exc:
                last_exc = exc
                if attempt >= max_attempts - 1 or not self._is_retryable(exc):
                    break
                backoff = min(
                    float(self._cfg.retry_max_seconds),
                    float(self._cfg.retry_base_seconds) * (1.5 ** attempt),
                )
                await asyncio.sleep(backoff + random.uniform(0, backoff * 0.1))

        # 批量失败，记录熔断器并退回到逐个请求
        await self.circuit_breaker.record_failure()
        for orig_idx, prompt in uncached_prompts:
            single_result = await self.acompletion(prompt)
            results[orig_idx] = single_result
        return [r for r in results if r is not None]
