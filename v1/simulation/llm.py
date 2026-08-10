from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

# Global log callbacks - can be set to forward logs to webui.
# 支持多个实例叠加注册（互不覆盖）；_log_context 为最后设置者的上下文。
_log_callbacks: list[Callable[[dict[str, Any]], None]] = []
_log_context: dict[str, Any] = {}  # Store timeline, day, etc.


def set_log_callback(
    callback: Callable[[dict[str, Any]], None] | None,
) -> Callable[[], None]:
    """注册日志回调（可叠加）。返回注销函数。

    多 SimulationService 实例共存时，各自注册的回调都会收到日志
    （由实例自行决定是否处理），互不覆盖。
    """
    if callback is not None and callback not in _log_callbacks:
        _log_callbacks.append(callback)

    def _unregister() -> None:
        if callback in _log_callbacks:
            _log_callbacks.remove(callback)

    return _unregister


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

            # Forward via all registered callbacks
            for cb in _log_callbacks:
                try:
                    cb(entry)
                except Exception:
                    pass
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

                # refill_rate <= 0 时令牌永不补充，避免除零
                if self._refill_rate <= 0:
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


# === 本地决策生成（RuleBasedLLM / MockLLM 共享） ===
# 状态/性格驱动的多样化动作池：同 prompt 恒同输出（确定性），
# 但不同状态/性格/场景产生不同的行为分布（此前全部输出 study，测试环境失去行为多样性）。

# 动作条目: (action_type, subject, method, intensity, weight, narrative_suffix, future_ref)
_STUDY_SUBJECTS = ("math", "english", "chinese", "physics", "chemistry", "biology")

_BASE_ACTIONS = [
    ("study", None, "free_study", 0.65, 16, "按计划完成今天的学习任务", False),
    ("study", "math", "drill_practice", 0.70, 12, "做一套数学限时训练", False),
    ("study", "math", "review_errors", 0.70, 10, "复盘数学错题，整理同类题型", False),
    ("study", "english", "review_notes", 0.60, 8, "整理英语笔记，过一遍语法", False),
    ("study", "physics", "targeted_practice", 0.70, 7, "针对物理薄弱点做专项练习", False),
    ("study", "chemistry", "ask_teacher", 0.65, 5, "找老师问化学推断题的思路", False),
    ("study", "chinese", "summarize", 0.60, 5, "总结语文阅读的答题套路", False),
    ("study", "biology", "review_notes", 0.60, 4, "复习生物笔记并默写重点", False),
    ("rest", None, "relax", 0.50, 8, "晚饭后散步，放松一下", False),
    ("rest", None, "sleep", 0.80, 6, "今天早点睡，保证睡眠", False),
    ("social", None, "chat", 0.60, 6, "和同学聊天，心情轻松了一些", False),
    ("social", None, "gathering", 0.60, 2, "参加班级集体活动", False),
    ("entertainment", None, "video", 0.60, 4, "看了一会儿视频放松", False),
    ("entertainment", None, "games", 0.60, 3, "打了一会儿游戏", False),
    ("entertainment", None, "novel", 0.50, 2, "翻了一会儿课外书", False),
    ("stress_release", None, "exercise", 0.70, 7, "去操场跑步，出一身汗", False),
    ("stress_release", None, "walk", 0.50, 3, "在校园里散步平静心情", False),
    ("negative", None, "give_up", 0.60, 2, "学不进去，发呆摆烂了一会儿", False),
    ("negative", None, "breakdown", 0.70, 1, "压力太大，情绪有点崩溃", False),
]

# 弱科标记: "[弱科]" 出现在该科行 -> 针对弱科学习
_WEAK_RE = re.compile(r"^\s{2}([^:：]+): [0-9.]+/[0-9.]+ \[弱科\]", re.MULTILINE)


def _weighted_pick(prompt: str, entries: list[tuple[Any, int]]) -> Any:
    """确定性加权选择（prompt hash 驱动）。"""
    total = sum(w for _, w in entries)
    if total <= 0:
        return entries[0][0] if entries else None
    idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % total
    for item, w in entries:
        if idx < w:
            return item
        idx -= w
    return entries[-1][0]


def _detect_mood(prompt: str) -> str:
    m = re.search(r"心情[:：]\s*(\S+)", prompt)
    if not m:
        return "normal"
    text = m.group(1)
    if "很低落" in text or "不太好" in text or "严重失眠" in text:
        return "low"
    if "很好" in text or "还不错" in text:
        return "high"
    return "normal"


def _detect_rest(prompt: str) -> bool:
    return ("今日节奏" in prompt and ("小假" in prompt or "月假" in prompt or "休息" in prompt))


def _detect_sleep_deprived(prompt: str) -> bool:
    """解析睡眠描述（prompt 格式: "状态：...，睡得一般，..."）-> 缺觉。"""
    return any(kw in prompt for kw in ("没怎么睡好", "严重失眠", "睡得一般"))


def _resolve_varied_action(
    prompt: str, scene: dict[str, Any], valid_subjects: list[str] | None = None
) -> dict[str, Any]:
    """按状态/性格/场景调制动作池后确定性选择。

    valid_subjects: 场景配置的科目名（如 ["语文","数学",...]）；
    科目选择必须与配置一致，否则会被 ActionSpec.coerce 校验丢弃。
    """
    entries = [[list(a), a[4]] for a in _BASE_ACTIONS]  # a[4] 是权重; 可变权重

    def _scale(action_type, factor):
        for i, (act, w) in enumerate(entries):
            if act[0] == action_type:
                entries[i][1] = max(1, int(w * factor))

    # 场景调制
    if scene["has_future"]:
        # 未来记忆: 几乎总是针对弱科复盘
        subject = _pick_weak_subject(prompt, valid_subjects) or (
            valid_subjects[0] if valid_subjects else "math"
        )
        return {
            "type": "study", "subject": subject, "method": "review_errors",
            "intensity": 0.75, "future_ref": True,
            "narrative_suffix": "想起未来的记忆，今晚专注复盘最容易出错的部分",
        }
    if scene["exam_ctx"]:
        _scale("study", 2.0)
        _scale("entertainment", 0.4)
        _scale("negative", 0.6)
    if scene["high_anxiety"]:
        _scale("stress_release", 2.5)
        _scale("negative", 1.8)
        _scale("study", 0.85)
    if scene["high_social"]:
        _scale("social", 2.5)
    if scene["low_discipline"]:
        _scale("entertainment", 2.2)
        _scale("negative", 2.0)
        _scale("study", 0.7)
    mood = _detect_mood(prompt)
    if mood == "low":
        _scale("social", 1.6)
        _scale("rest", 1.6)
        _scale("negative", 1.5)
        _scale("study", 0.8)
    if _detect_rest(prompt):
        _scale("study", 0.5)
        _scale("social", 2.0)
        _scale("entertainment", 2.2)
        _scale("rest", 2.0)
    if _detect_sleep_deprived(prompt):
        # 缺觉时优先补觉：rest 权重提升，学习强度降低
        _scale("rest", 2.5)
        _scale("study", 0.7)

    action = _weighted_pick(prompt, entries)
    action_type, subject, method, intensity, _w, suffix, future_ref = action
    # study 且无明确科目时, 按 prompt 弱科标记或轮换选择科目
    if action_type == "study" and subject is None:
        subject = _pick_weak_subject(prompt, valid_subjects) or _pick_subject(prompt, valid_subjects)
    return {
        "type": action_type, "subject": subject, "method": method,
        "intensity": intensity, "future_ref": future_ref,
        "narrative_suffix": suffix,
    }


def _pick_subject(prompt: str, valid_subjects: list[str] | None = None) -> str:
    subjects = valid_subjects or list(_STUDY_SUBJECTS)
    if not subjects:
        return "math"
    return subjects[int(hashlib.md5((prompt + "#subject").encode("utf-8")).hexdigest(), 16) % len(subjects)]


def _pick_weak_subject(prompt: str, valid_subjects: list[str] | None = None) -> str | None:
    """解析 prompt 中的 [弱科] 标记（50% 概率针对弱科；科目名须在配置中）。"""
    m = _WEAK_RE.findall(prompt)
    if not m:
        return None
    subject = m[0].strip()
    if valid_subjects is not None and subject not in valid_subjects:
        return None
    if int(hashlib.md5((prompt + "#weak").encode("utf-8")).hexdigest(), 16) % 2 == 0:
        return subject
    return None


class RuleBasedLLM(BaseLLM):
    """无外部依赖的本地占位 LLM，输出结构化 Decision JSON。"""

    provider = "rule_based"

    def __init__(self, config: Any = None) -> None:
        super().__init__()
        from v1.scenarios.config import ScenarioConfig
        self._config: ScenarioConfig = config or ScenarioConfig.build_default()

    @property
    def _exam_keywords(self) -> tuple[str, ...]:
        return tuple(self._config.narrative.exam_context_keywords) or ("月考", "期中", "一模", "二模", "高考")

    @staticmethod
    def _pick(prompt: str, options: list[str]) -> str:
        if not options:
            return ""
        idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % len(options)
        return options[idx]

    @staticmethod
    def _extract_name(prompt: str) -> str:
        if "你是" in prompt:
            try:
                return prompt.split("你是", 1)[1].split("，", 1)[0]
            except Exception:
                pass
        return "我"

    @staticmethod
    def _detect_scene(prompt: str, exam_keywords: tuple[str, ...] = ()) -> dict[str, Any]:
        has_future = "[来自未来的记忆]" in prompt or "来自未来的记忆" in prompt
        exam_ctx = any(k in prompt for k in exam_keywords) if exam_keywords else False
        anxiety_match = re.search(r"^anxiety=([0-9.]+)", prompt, re.MULTILINE)
        anxiety = float(anxiety_match.group(1)) if anxiety_match else 0.5
        social_match = re.search(r"^social=([0-9.]+)", prompt, re.MULTILINE)
        social = float(social_match.group(1)) if social_match else 0.5
        discipline_match = re.search(r"^discipline=([0-9.]+)", prompt, re.MULTILINE)
        discipline = float(discipline_match.group(1)) if discipline_match else 0.5
        return {
            "has_future": has_future,
            "exam_ctx": exam_ctx,
            "high_anxiety": anxiety > 0.65,
            "high_social": social > 0.65,
            "low_discipline": discipline < 0.4,
        }

    def _build_decision_json(self, prompt: str) -> str:
        scene = self._detect_scene(prompt, exam_keywords=self._exam_keywords)
        name = self._extract_name(prompt)
        action = _resolve_varied_action(prompt, scene, valid_subjects=self._config.get_subject_names())
        narrative = f"我是{name}，{action['narrative_suffix']}"
        decision = {
            "narrative": narrative,
            "primary_action": {
                "type": action["type"],
                "subject": action["subject"],
                "method": action["method"],
                "duration_hours": 1.5 if action["type"] == "study" else 1.0,
                "intensity": action["intensity"],
                "target_peer_id": None,
            },
            "secondary_action": None,
            "emotion_report": {
                "mood_shift": 0.02 if action["type"] in ("social", "entertainment", "rest", "stress_release") else (0.01 if action["type"] == "study" else -0.03),
                "anxiety_shift": -0.02 if action["type"] in ("social", "rest", "stress_release") else (0.02 if action["type"] in ("entertainment", "negative") else 0.0),
                "fatigue_shift": 0.03 if action["type"] == "study" else (0.0 if action["type"] == "rest" else 0.01),
            },
            "reflection": "今天按计划执行",
            "future_memory_referenced": action["future_ref"],
        }
        return json.dumps(decision, ensure_ascii=False)

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        return self._build_decision_json(prompt)


class MockLLM(BaseLLM):
    """测试模式 LLM Mock - 不需要真实 API 调用

    特点：
    - 输出结构化 Decision JSON（与 RuleBasedLLM 同 schema）
    - 确定性响应（相同输入相同输出）
    - 基于场景检测选择 primary_action
    - 无网络依赖，适合快速测试
    """

    provider = "mock"

    def __init__(self, mode: str = "deterministic", config: Any = None) -> None:
        super().__init__()
        self.mode = mode
        self._call_log: list[str] = []
        self._narratives_by_scene: dict[str, list[str]] = {}
        from v1.scenarios.config import ScenarioConfig
        self._config: ScenarioConfig = config or ScenarioConfig.build_default()

    @property
    def _exam_keywords(self) -> tuple[str, ...]:
        return tuple(self._config.narrative.exam_context_keywords) or ("月考", "期中", "一模", "二模", "高考")
        self._load_responses()

    def _load_responses(self) -> None:
        """从 JSON 文件加载 narrative 候选（作为 Decision.narrative 的来源）。"""
        possible_paths = [
            Path(__file__).parent.parent.parent / "config" / "mock_responses.json",
            Path("v1/config/mock_responses.json"),
        ]
        for path in possible_paths:
            if not path.exists():
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data.get("responses", []):
                    scene = item.get("scene", "general")
                    response = item.get("response", "")
                    if not response:
                        continue
                    self._narratives_by_scene.setdefault(scene, []).append(response)
                return
            except Exception:
                continue

    @staticmethod
    def _pick(prompt: str, options: list[str]) -> str:
        if not options:
            return ""
        idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % len(options)
        return options[idx]

    @staticmethod
    def _extract_name(prompt: str) -> str:
        if "你是" in prompt:
            try:
                return prompt.split("你是", 1)[1].split("，", 1)[0]
            except Exception:
                pass
        return "我"

    @staticmethod
    def _detect_scene(prompt: str, exam_keywords: tuple[str, ...] = ()) -> dict[str, Any]:
        has_future = "[来自未来的记忆]" in prompt or "来自未来的记忆" in prompt
        exam_ctx = any(k in prompt for k in exam_keywords) if exam_keywords else False
        anxiety_match = re.search(r"^anxiety=([0-9.]+)", prompt, re.MULTILINE)
        anxiety = float(anxiety_match.group(1)) if anxiety_match else 0.5
        social_match = re.search(r"^social=([0-9.]+)", prompt, re.MULTILINE)
        social = float(social_match.group(1)) if social_match else 0.5
        discipline_match = re.search(r"^discipline=([0-9.]+)", prompt, re.MULTILINE)
        discipline = float(discipline_match.group(1)) if discipline_match else 0.5
        return {
            "has_future": has_future,
            "exam_ctx": exam_ctx,
            "high_anxiety": anxiety > 0.65,
            "high_social": social > 0.65,
            "low_discipline": discipline < 0.4,
        }

    SCENE_ACTION_MAP: dict[str, dict[str, Any]] = {
        "future_memory": {"type": "study", "subject": "math", "method": "review_errors", "intensity": 0.7, "future_ref": True},
        "exam_anxiety":  {"type": "study", "subject": "math", "method": "drill_practice", "intensity": 0.6, "future_ref": False},
        "social_type":  {"type": "study", "subject": "chinese", "method": "ask_peer", "intensity": 0.7, "future_ref": False},
        "low_discipline": {"type": "study", "subject": "math", "method": "targeted_practice", "intensity": 0.75, "future_ref": False},
        "general":      {"type": "study", "subject": "math", "method": "review_errors", "intensity": 0.7, "future_ref": False},
        "morning":      {"type": "study", "subject": None, "method": "free_study", "intensity": 0.65, "future_ref": False},
        "afternoon":    {"type": "study", "subject": "math", "method": "drill_practice", "intensity": 0.7, "future_ref": False},
        "evening":      {"type": "study", "subject": None, "method": "review_notes", "intensity": 0.65, "future_ref": False},
        "weekend":      {"type": "rest", "subject": None, "method": "relax", "intensity": 0.5, "future_ref": False},
    }

    def _resolve_scene(self, prompt: str, scene: dict[str, Any]) -> str:
        if scene["has_future"]:
            return "future_memory"
        if scene["exam_ctx"] and scene["high_anxiety"]:
            return "exam_anxiety"
        if scene["high_social"]:
            return "social_type"
        if scene["low_discipline"]:
            return "low_discipline"
        import random as _random
        scenes = ["general", "morning", "afternoon", "evening", "weekend"]
        if self.mode == "random":
            return _random.choice(scenes)
        return self._pick(prompt, scenes)

    def _build_decision_json(self, prompt: str) -> str:
        scene_info = self._detect_scene(prompt, exam_keywords=self._exam_keywords)
        name = self._extract_name(prompt)
        action = _resolve_varied_action(prompt, scene_info, valid_subjects=self._config.get_subject_names())

        # narrative 优先从场景候选池取（保留原有多样性），否则用动作后缀
        narratives = self._narratives_by_scene.get("general")
        if narratives:
            narrative = self._pick(prompt, narratives).replace("{name}", name)
        else:
            narrative = f"我是{name}，{action['narrative_suffix']}"

        decision = {
            "narrative": narrative,
            "primary_action": {
                "type": action["type"],
                "subject": action["subject"],
                "method": action["method"],
                "duration_hours": 1.5 if action["type"] == "study" else 1.0,
                "intensity": action["intensity"],
                "target_peer_id": None,
            },
            "secondary_action": None,
            "emotion_report": {
                "mood_shift": 0.02 if action["type"] in ("social", "entertainment", "rest", "stress_release") else (0.01 if action["type"] == "study" else -0.03),
                "anxiety_shift": -0.02 if action["type"] in ("social", "rest", "stress_release") else (0.02 if action["type"] in ("entertainment", "negative") else 0.0),
                "fatigue_shift": 0.03 if action["type"] == "study" else (0.0 if action["type"] == "rest" else 0.01),
            },
            "reflection": "今天按计划执行",
            "future_memory_referenced": action["future_ref"],
        }
        return json.dumps(decision, ensure_ascii=False)

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        self._call_log.append(prompt[:100])
        return self._build_decision_json(prompt)

    def get_call_log(self) -> list[str]:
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
    enable_structured_output: bool = True  # 请求 JSON 结构化输出（response_format=json_object）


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

        # 结构化输出支持探测：首次失败时降级为纯文本
        self._supports_response_format: bool | None = None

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
                    create_kwargs: dict[str, Any] = {
                        "model": self._model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": self._cfg.temperature,
                        "max_tokens": self._cfg.max_tokens,
                        "timeout": use_timeout,
                    }
                    if (
                        self._cfg.enable_structured_output
                        and self._supports_response_format is not False
                    ):
                        create_kwargs["response_format"] = {"type": "json_object"}

                    try:
                        resp = await asyncio.wait_for(
                            self._client.chat.completions.create(**create_kwargs),
                            timeout=use_timeout,
                        )
                    except (TypeError, ValueError) as schema_err:
                        # 客户端不接受 response_format 参数（旧版 SDK）
                        if "response_format" in create_kwargs:
                            self._supports_response_format = False
                            logger.warning(
                                f"[{request_id}] response_format unsupported by SDK, "
                                f"downgrading: {schema_err}"
                            )
                            create_kwargs.pop("response_format", None)
                            resp = await asyncio.wait_for(
                                self._client.chat.completions.create(**create_kwargs),
                                timeout=use_timeout,
                            )
                        else:
                            raise
                    except Exception as exc:
                        # 服务端不支持 response_format 时降级重试一次
                        msg_lower = str(exc).lower()
                        supports_flag_unknown = self._supports_response_format is None
                        looks_unsupported = any(
                            kw in msg_lower
                            for kw in (
                                "response_format",
                                "json_object",
                                "unrecognized argument",
                                "unsupported parameter",
                                "unknown parameter",
                                "bad request",
                            )
                        )
                        if (
                            "response_format" in create_kwargs
                            and supports_flag_unknown
                            and looks_unsupported
                        ):
                            self._supports_response_format = False
                            logger.warning(
                                f"[{request_id}] response_format unsupported by server, "
                                f"downgrading to plain text"
                            )
                            create_kwargs.pop("response_format", None)
                            resp = await asyncio.wait_for(
                                self._client.chat.completions.create(**create_kwargs),
                                timeout=use_timeout,
                            )
                        else:
                            raise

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
