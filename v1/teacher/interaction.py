from __future__ import annotations

import uuid
from typing import Any


def clamp_soft_state_delta(value: float, limit: float = 0.12) -> float:
    """Clamp a soft-state delta so one interaction cannot cause extreme swings."""
    return max(-limit, min(limit, float(value)))


def build_teacher_interaction(
    *,
    day: int,
    timeline: str,
    source: str,
    scope: str,
    teacher_role: str,
    target_agent_ids: list[str],
    message: str,
    intent: str | None = None,
    tone: str | None = None,
) -> dict[str, Any]:
    """Create a normalized teacher interaction event dict."""
    return {
        "id": f"ti_{uuid.uuid4().hex[:8]}",
        "day": day,
        "timeline": timeline,
        "source": source,
        "scope": scope,
        "teacher_role": teacher_role,
        "target_agent_ids": list(target_agent_ids),
        "message": message,
        "intent": intent,
        "tone": tone,
        "student_interpretation": None,
        "state_effect_summary": None,
        "visibility": ["overview", "student_detail", "replay"],
    }
