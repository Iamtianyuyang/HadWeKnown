"""结构化决策 -> 状态 delta 映射。

替代 `study_block._mood_delta/_anxiety_delta/_sleep_delta/_method_factor/_update_soft_state` 共 ~440 行
关键词匹配逻辑。每个 (action.type, action.method) 组合在 ACTION_EFFECTS 表中
查找基础 delta，再经性格/状态调制。

`apply_decision_to_pool` 是单一入口，返回 delta 字典；由
`study_block.update_from_decision` 统一应用到 pool。
"""

from __future__ import annotations

from typing import Any

from v1.blocks.decision_schema import ActionSpec, Decision


ACTION_EFFECTS: dict[tuple[str, str], dict[str, float]] = {
    # === Study ===
    ("study", "review_errors"):     {"mood": +0.020, "score_method": +0.20, "fatigue": +0.025, "strategy_clarity": +0.020},
    ("study", "drill_practice"):    {"mood": +0.000, "score_method": +0.10, "fatigue": +0.040, "confidence": +0.010},
    ("study", "review_notes"):      {"mood": +0.010, "score_method": +0.08, "fatigue": +0.020, "strategy_clarity": +0.015},
    ("study", "targeted_practice"): {"mood": +0.020, "score_method": +0.15, "fatigue": +0.035, "strategy_clarity": +0.025},
    ("study", "summarize"):         {"mood": +0.010, "score_method": +0.12, "fatigue": +0.020, "strategy_clarity": +0.030},
    ("study", "ask_peer"):          {"mood": +0.025, "score_method": +0.10, "fatigue": +0.020, "social": +0.010, "confidence": +0.010},
    ("study", "ask_teacher"):       {"mood": +0.020, "score_method": +0.12, "fatigue": +0.020, "teacher_trust": +0.020, "confidence": +0.015},
    ("study", "free_study"):        {"mood": +0.005, "score_method": +0.05, "fatigue": +0.030},

    # === Social ===
    ("social", "chat"):             {"mood": +0.030, "anxiety": -0.020, "fatigue": -0.010, "social": +0.020},
    ("social", "gathering"):        {"mood": +0.040, "anxiety": -0.020, "fatigue": -0.020, "social": +0.030},
    ("social", "make_friends"):     {"mood": +0.040, "anxiety": -0.030, "social": +0.040},

    # === Rest ===
    ("rest", "sleep"):              {"mood": +0.030, "anxiety": -0.020, "fatigue": -0.050, "sleep_hours": +0.500},
    ("rest", "relax"):              {"mood": +0.020, "anxiety": -0.020, "fatigue": -0.030, "sleep_hours": +0.200},
    ("rest", "do_nothing"):         {"mood": -0.010, "anxiety": +0.005, "fatigue": -0.015, "discipline_risk": +0.005},

    # === Entertainment ===
    ("entertainment", "games"):    {"mood": +0.040, "anxiety": +0.015, "fatigue": -0.020, "discipline_risk": +0.020, "sleep_hours": -0.100},
    ("entertainment", "video"):     {"mood": +0.035, "anxiety": +0.015, "fatigue": -0.020, "discipline_risk": +0.020, "sleep_hours": -0.100},
    ("entertainment", "novel"):     {"mood": +0.030, "anxiety": +0.010, "fatigue": -0.015, "discipline_risk": +0.015},
    ("entertainment", "music"):     {"mood": +0.030, "anxiety": -0.010, "fatigue": -0.015},

    # === Stress release ===
    ("stress_release", "exercise"): {"mood": +0.040, "anxiety": -0.030, "fatigue": +0.010, "sleep_hours": +0.150, "motivation": +0.010},
    ("stress_release", "walk"):     {"mood": +0.030, "anxiety": -0.025, "fatigue": -0.020, "sleep_hours": +0.050},
    ("stress_release", "sports"):   {"mood": +0.040, "anxiety": -0.030, "fatigue": +0.020, "sleep_hours": +0.100, "social": +0.010},

    # === Negative ===
    ("negative", "give_up"):        {"mood": -0.050, "anxiety": +0.050, "motivation": -0.040, "discipline_risk": +0.040, "confidence": -0.030, "score_method": -0.100},
    ("negative", "breakdown"):      {"mood": -0.070, "anxiety": +0.070, "motivation": -0.050, "confidence": -0.040, "score_method": -0.150, "sleep_hours": -0.300},
    ("negative", "cheat"):          {"mood": +0.020, "anxiety": +0.050, "confidence": -0.020, "discipline_risk": +0.060, "score_method": +0.050},

    # === Superstition ===
    ("superstition", "pray"):       {"mood": +0.015, "anxiety": -0.010, "score_method": -0.050},
    ("superstition", "luck"):       {"mood": +0.010, "anxiety": -0.005, "score_method": -0.050},
}

TYPE_FALLBACK_EFFECTS: dict[str, dict[str, float]] = {
    "study":          {"score_method": +0.05, "fatigue": +0.030},
    "social":         {"mood": +0.020, "social": +0.010},
    "rest":           {"fatigue": -0.020},
    "entertainment":  {"mood": +0.030, "discipline_risk": +0.010},
    "stress_release": {"mood": +0.030, "anxiety": -0.020},
    "negative":       {"mood": -0.030, "anxiety": +0.030},
    "superstition":   {"mood": +0.010},
}

BASELINE_REGRESSION: dict[str, float] = {
    "mood": 0.08,
    "anxiety": 0.08,
}

VALID_DELTA_KEYS = (
    "mood", "anxiety", "sleep_hours", "fatigue",
    "motivation", "confidence", "discipline_risk",
    "strategy_clarity", "teacher_trust",
    "social", "score_method",
)


def _action_base_deltas(action: ActionSpec) -> dict[str, float]:
    """Look up base deltas for an action, scaled by duration and intensity."""
    key = (action.type, action.method)
    base = ACTION_EFFECTS.get(key)
    if base is None:
        base = TYPE_FALLBACK_EFFECTS.get(action.type, {})
    if not base:
        return {}
    duration_scale = max(0.5, min(2.0, action.duration_hours / 1.5))
    intensity_scale = max(0.3, min(1.5, 0.5 + action.intensity))
    scale = duration_scale * intensity_scale
    return {k: v * scale for k, v in base.items()}


def apply_decision_to_pool(
    decision: Decision,
    pool: dict[str, Any],
    profile: dict[str, Any],
    context: str = "",
    exam_keywords: list[str] | None = None,
) -> dict[str, float]:
    """Compute state deltas from a structured decision.

    Returns a dict mapping pool keys to deltas. Caller is responsible for
    applying and clamping to field-specific bounds.

    Personality/state modulation:
    - resilience: buffers negative mood/anxiety deltas
    - discipline: amplifies positive study score_method
    - social: amplifies social action mood gains
    - high anxiety: amplifies entertainment guilt
    - sleep deprivation: amplifies fatigue cost

    Args:
        exam_keywords: List of exam-context keywords (e.g., ["月考","期中","高考"]).
            If None, uses a default gaokao-flavored list. Callers should pass
            config.narrative.exam_context_keywords for scenario-aware detection.
    """
    personality = profile.get("personality", {}) if isinstance(profile, dict) else {}
    resilience = float(personality.get("resilience", 0.5))
    discipline = float(personality.get("discipline", 0.5))
    social_p = float(personality.get("social", 0.5))

    deltas: dict[str, float] = {}

    primary = decision.primary_action
    for k, v in _action_base_deltas(primary).items():
        deltas[k] = deltas.get(k, 0.0) + v

    if decision.secondary_action is not None:
        secondary = _action_base_deltas(decision.secondary_action)
        for k, v in secondary.items():
            deltas[k] = deltas.get(k, 0.0) + v * 0.5

    er = decision.emotion_report
    deltas["mood"] = deltas.get("mood", 0.0) + er.mood_shift * 0.3
    deltas["anxiety"] = deltas.get("anxiety", 0.0) + er.anxiety_shift * 0.3
    deltas["fatigue"] = deltas.get("fatigue", 0.0) + er.fatigue_shift * 0.3

    mood_delta = deltas.get("mood", 0.0)
    if mood_delta < 0:
        deltas["mood"] = mood_delta * (1.0 - resilience * 0.4)

    anxiety_delta = deltas.get("anxiety", 0.0)
    if anxiety_delta > 0:
        deltas["anxiety"] = anxiety_delta * (1.0 - resilience * 0.4)

    if primary.type == "study" and deltas.get("score_method", 0.0) > 0:
        deltas["score_method"] = deltas["score_method"] * (1.0 + discipline * 0.2)

    if primary.type == "social" and deltas.get("mood", 0.0) > 0:
        deltas["mood"] = deltas["mood"] * (1.0 + social_p * 0.3)

    current_anxiety = float(pool.get("anxiety_level", 0.5))
    if primary.type == "entertainment" and current_anxiety > 0.6:
        guilt = (current_anxiety - 0.6) * 0.5
        deltas["anxiety"] = deltas.get("anxiety", 0.0) + 0.02 * guilt

    current_sleep = float(pool.get("sleep_hours", 6.5))
    if current_sleep < 5.5 and deltas.get("fatigue", 0.0) > 0:
        deltas["fatigue"] = deltas["fatigue"] * 1.3

    keywords = exam_keywords if exam_keywords is not None else ("月考", "期中", "一模", "二模", "高考")
    is_exam = any(w in context for w in keywords)
    if is_exam and primary.type == "negative":
        deltas["mood"] = deltas.get("mood", 0.0) * 1.3
        deltas["anxiety"] = deltas.get("anxiety", 0.0) * 1.3

    if primary.type == "stress_release" and current_anxiety > 0.7:
        deltas["anxiety"] = deltas.get("anxiety", 0.0) * 1.2

    return deltas


def score_method_factor(decision: Decision) -> float:
    """Convert the decision's primary action into a method_factor in [0.1, 1.2].

    Used by `subject_manager.daily_update` to weight study effectiveness.
    Replaces the old keyword-scan `_method_factor`.
    """
    primary = decision.primary_action
    base = ACTION_EFFECTS.get((primary.type, primary.method), {})
    method_boost = float(base.get("score_method", 0.0))
    if method_boost == 0.0:
        fallback = TYPE_FALLBACK_EFFECTS.get(primary.type, {})
        method_boost = float(fallback.get("score_method", 0.0))

    intensity_scale = max(0.3, min(1.5, 0.5 + primary.intensity))
    duration_scale = max(0.5, min(2.0, primary.duration_hours / 1.5))
    scaled = method_boost * intensity_scale * duration_scale

    factor = 0.5 + scaled
    if primary.type == "study":
        factor += 0.0
    elif primary.type in ("rest", "social"):
        factor = max(0.2, factor - 0.2)
    elif primary.type == "entertainment":
        factor = max(0.1, factor - 0.3)
    elif primary.type == "negative":
        factor = max(0.1, factor - 0.4)
    elif primary.type == "superstition":
        factor = max(0.15, factor - 0.2)

    if decision.secondary_action is not None:
        sec = decision.secondary_action
        sec_base = ACTION_EFFECTS.get((sec.type, sec.method), {})
        sec_method = float(sec_base.get("score_method", 0.0))
        if sec_method > 0:
            factor += sec_method * 0.3

    return max(0.1, min(1.2, factor))


def get_active_relationships(decision: Decision) -> list[str]:
    """Return human-readable descriptions of active effects, for prompt context.

    Replaces the previous "active relationships" derived from keyword scanning.
    """
    primary = decision.primary_action
    desc_map = {
        ("study", "review_errors"): "复盘错题，强化薄弱点",
        ("study", "ask_peer"): "和同学讨论，加深理解",
        ("study", "ask_teacher"): "找老师答疑",
        ("study", "targeted_practice"): "针对性专项训练",
        ("study", "summarize"): "总结归纳知识体系",
        ("rest", "sleep"): "保证睡眠恢复精力",
        ("entertainment", "games"): "玩游戏放松（可能产生罪恶感）",
        ("stress_release", "exercise"): "运动释放压力",
        ("negative", "give_up"): "放弃心态，状态下滑",
        ("negative", "breakdown"): "情绪崩溃",
    }
    lines = []
    primary_desc = desc_map.get((primary.type, primary.method))
    if primary_desc:
        lines.append(primary_desc)
    if decision.emotion_report.mood_shift < -0.2:
        lines.append("情绪明显下滑")
    elif decision.emotion_report.mood_shift > 0.2:
        lines.append("情绪明显上扬")
    if decision.emotion_report.anxiety_shift > 0.2:
        lines.append("焦虑上升")
    elif decision.emotion_report.anxiety_shift < -0.2:
        lines.append("焦虑缓解")
    return lines
