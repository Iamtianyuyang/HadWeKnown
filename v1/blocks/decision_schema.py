"""结构化决策 schema。

替代旧的关键词匹配决策解析：LLM 直接输出符合本 schema 的 JSON，
状态更新由 `decision_effects.apply_decision_to_pool` 消费。

ActionSpec.type 与 method 是受控词汇，`decision_effects.ACTION_EFFECTS`
按 (type, method) 查表得到基础 delta，再经性格/状态调制。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any


ACTION_TYPES = (
    "study",
    "social",
    "rest",
    "entertainment",
    "stress_release",
    "negative",
    "superstition",
)

STUDY_METHODS = (
    "review_errors",
    "drill_practice",
    "review_notes",
    "targeted_practice",
    "summarize",
    "ask_peer",
    "ask_teacher",
    "free_study",
)
SOCIAL_METHODS = ("chat", "gathering", "make_friends")
REST_METHODS = ("sleep", "relax", "do_nothing")
ENTERTAINMENT_METHODS = ("games", "video", "novel", "music")
STRESS_RELEASE_METHODS = ("exercise", "walk", "sports")
NEGATIVE_METHODS = ("give_up", "breakdown", "cheat")
SUPERSTITION_METHODS = ("pray", "luck")

ALL_METHODS_BY_TYPE: dict[str, tuple[str, ...]] = {
    "study": STUDY_METHODS,
    "social": SOCIAL_METHODS,
    "rest": REST_METHODS,
    "entertainment": ENTERTAINMENT_METHODS,
    "stress_release": STRESS_RELEASE_METHODS,
    "negative": NEGATIVE_METHODS,
    "superstition": SUPERSTITION_METHODS,
}

VALID_SUBJECTS = ("chinese", "math", "english", "physics", "chemistry", "biology")

DEFAULT_SUBJECTS = VALID_SUBJECTS  # backward-compat module-level constant


@dataclass
class ActionSpec:
    type: str
    method: str
    duration_hours: float = 1.5
    intensity: float = 0.6
    subject: str | None = None
    target_peer_id: str | None = None

    @classmethod
    def coerce(cls, raw: Any, valid_subjects: list[str] | None = None) -> "ActionSpec":
        if not isinstance(raw, dict):
            return cls(type="study", method="free_study")
        action_type = str(raw.get("type", "study")).strip().lower()
        if action_type not in ACTION_TYPES:
            action_type = "study"
        valid_methods = ALL_METHODS_BY_TYPE.get(action_type, ())
        method = str(raw.get("method", "")).strip().lower()
        if method not in valid_methods:
            method = valid_methods[0] if valid_methods else "free_study"
        subject = raw.get("subject")
        if isinstance(subject, str):
            subject = subject.strip().lower()
            if valid_subjects is not None:
                if subject not in valid_subjects:
                    subject = None
            elif subject not in VALID_SUBJECTS:
                subject = None
        elif subject is not None:
            subject = None
        try:
            duration = float(raw.get("duration_hours", 1.5))
        except (TypeError, ValueError):
            duration = 1.5
        duration = max(0.25, min(4.0, duration))
        try:
            intensity = float(raw.get("intensity", 0.6))
        except (TypeError, ValueError):
            intensity = 0.6
        intensity = max(0.0, min(1.0, intensity))
        target_peer = raw.get("target_peer_id")
        if isinstance(target_peer, str) and target_peer.strip():
            target_peer = target_peer.strip()
        else:
            target_peer = None
        return cls(
            type=action_type,
            method=method,
            duration_hours=duration,
            intensity=intensity,
            subject=subject,
            target_peer_id=target_peer,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "method": self.method,
            "duration_hours": self.duration_hours,
            "intensity": self.intensity,
            "subject": self.subject,
            "target_peer_id": self.target_peer_id,
        }


@dataclass
class EmotionReport:
    mood_shift: float = 0.0
    anxiety_shift: float = 0.0
    fatigue_shift: float = 0.0

    @classmethod
    def coerce(cls, raw: Any) -> "EmotionReport":
        if not isinstance(raw, dict):
            return cls()
        def _clamp(v: Any, default: float = 0.0) -> float:
            try:
                return max(-1.0, min(1.0, float(v)))
            except (TypeError, ValueError):
                return default
        return cls(
            mood_shift=_clamp(raw.get("mood_shift", 0.0)),
            anxiety_shift=_clamp(raw.get("anxiety_shift", 0.0)),
            fatigue_shift=_clamp(raw.get("fatigue_shift", 0.0)),
        )


@dataclass
class Decision:
    narrative: str
    primary_action: ActionSpec
    secondary_action: ActionSpec | None = None
    emotion_report: EmotionReport = field(default_factory=EmotionReport)
    reflection: str = ""
    future_memory_referenced: bool = False

    @classmethod
    def from_json(
        cls,
        raw: str,
        *,
        profile: dict[str, Any] | None = None,
        pool: dict[str, Any] | None = None,
        context: str = "",
        valid_subjects: list[str] | None = None,
    ) -> "Decision":
        if not isinstance(raw, str) or not raw.strip():
            return cls.fallback(profile or {}, pool or {}, context)
        data = _extract_json_object(raw)
        if data is None:
            return cls.fallback(profile or {}, pool or {}, context)
        try:
            narrative = str(data.get("narrative", "")).strip()
            if not narrative:
                narrative = _fallback_narrative(profile or {})
            narrative = narrative[:200]
            primary = ActionSpec.coerce(data.get("primary_action"), valid_subjects=valid_subjects)
            secondary_raw = data.get("secondary_action")
            secondary = (
                ActionSpec.coerce(secondary_raw, valid_subjects=valid_subjects)
                if secondary_raw else None
            )
            emotion = EmotionReport.coerce(data.get("emotion_report"))
            reflection = str(data.get("reflection", "")).strip()[:200]
            future_ref = bool(data.get("future_memory_referenced", False))
            return cls(
                narrative=narrative,
                primary_action=primary,
                secondary_action=secondary,
                emotion_report=emotion,
                reflection=reflection,
                future_memory_referenced=future_ref,
            )
        except Exception:
            return cls.fallback(profile or {}, pool or {}, context)

    @classmethod
    def fallback(
        cls,
        profile: dict[str, Any],
        pool: dict[str, Any],
        context: str = "",
    ) -> "Decision":
        name = str(profile.get("name", "我"))
        weak_subject = _infer_weak_subject(pool, context)
        weak_label = _subject_zh(weak_subject)
        return cls(
            narrative=f"我是{name}，先用45分钟复盘{weak_label}错题，再做同类3题并记录1条改进点。",
            primary_action=ActionSpec(
                type="study",
                method="review_errors",
                subject=weak_subject,
                duration_hours=1.5,
                intensity=0.6,
            ),
            secondary_action=None,
            emotion_report=EmotionReport(mood_shift=0.01, anxiety_shift=-0.01, fatigue_shift=0.02),
            reflection="先把当天的薄弱点搞清楚",
            future_memory_referenced=bool(pool.get("future_memory")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "narrative": self.narrative,
            "primary_action": self.primary_action.to_dict(),
            "secondary_action": self.secondary_action.to_dict() if self.secondary_action else None,
            "emotion_report": {
                "mood_shift": self.emotion_report.mood_shift,
                "anxiety_shift": self.emotion_report.anxiety_shift,
                "fatigue_shift": self.emotion_report.fatigue_shift,
            },
            "reflection": self.reflection,
            "future_memory_referenced": self.future_memory_referenced,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)


def _extract_json_object(text: str) -> dict[str, Any] | None:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n?", "", text, count=1)
        text = re.sub(r"\n?```\s*$", "", text, count=1)
        text = text.strip()
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            return None
        text = text[start : end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def _fallback_narrative(profile: dict[str, Any]) -> str:
    name = str(profile.get("name", "我"))
    return f"我是{name}，按计划完成今天的学习任务。"


def _infer_weak_subject(pool: dict[str, Any], context: str) -> str | None:
    subjects = pool.get("subjects")
    if isinstance(subjects, dict):
        try:
            weakest = min(
                subjects.items(),
                key=lambda kv: float(kv[1].get("score", 0)) / max(1.0, float(kv[1].get("max_score", 1))),
                default=(None, None),
            )
            if weakest[0]:
                return weakest[0]
        except Exception:
            pass
    ctx_hint = {
        "数学": "math", "语文": "chinese", "英语": "english",
        "物理": "physics", "化学": "chemistry", "生物": "biology",
    }
    for zh, en in ctx_hint.items():
        if zh in context:
            return en
    return "math"


def _subject_zh(subject: str | None) -> str:
    return {
        "chinese": "语文", "math": "数学", "english": "英语",
        "physics": "物理", "chemistry": "化学", "biology": "生物",
    }.get(subject or "", "数学")
