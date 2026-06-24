from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict


@dataclass
class CausalChain:
    agent_id: str
    agent_name: str
    turning_point_day: int
    trigger_event: str
    decision_change: str
    state_before: dict[str, float]
    state_after: dict[str, float]
    outcome_delta: float
    confidence: float
    narrative: str
    is_paradox: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _z_score(value: float, mean: float, std: float) -> float:
    if std == 0:
        return 0.0
    return round((value - mean) / std, 4)


def _compute_confidence(delta: float, all_deltas: list[float]) -> float:
    if not all_deltas or len(all_deltas) < 2:
        return 0.5
    mean = sum(all_deltas) / len(all_deltas)
    variance = sum((d - mean) ** 2 for d in all_deltas) / len(all_deltas)
    std = math.sqrt(variance)
    z = abs(_z_score(delta, mean, std))
    confidence = min(1.0, round(z / 3.0 + 0.5, 4))
    return confidence


def _find_turning_point(
    daily_a: list[dict],
    daily_b: list[dict],
) -> tuple[int, float, dict, dict] | None:
    by_day_a = {row["day"]: row for row in daily_a}
    by_day_b = {row["day"]: row for row in daily_b}

    common_days = sorted(set(by_day_a.keys()) & set(by_day_b.keys()))
    if not common_days:
        return None

    best_day = None
    best_abs_delta = -1.0
    best_row_a = None
    best_row_b = None

    for day in common_days:
        row_a = by_day_a[day]
        row_b = by_day_b[day]
        score_a = float(row_a.get("exam_score") or row_a.get("daily_score") or row_a.get("score", 0))
        score_b = float(row_b.get("exam_score") or row_b.get("daily_score") or row_b.get("score", 0))
        abs_delta = abs(score_b - score_a)
        if abs_delta > best_abs_delta:
            best_abs_delta = abs_delta
            best_day = day
            best_row_a = row_a
            best_row_b = row_b

    if best_day is None:
        return None

    return best_day, best_abs_delta, best_row_a, best_row_b


def _extract_trigger_event(row_a: dict, row_b: dict) -> str:
    events_a = []
    events_b = []

    if row_a.get("exam_label"):
        events_a.append(f"A轮: {row_a['exam_label']}")
    if row_b.get("exam_label"):
        events_b.append(f"B轮: {row_b['exam_label']}")
    if row_a.get("entertainment_activity"):
        events_a.append(f"A轮娱乐: {row_a['entertainment_activity']}")
    if row_b.get("entertainment_activity"):
        events_b.append(f"B轮娱乐: {row_b['entertainment_activity']}")

    if events_a or events_b:
        return "; ".join(events_a + events_b)

    score_a = float(row_a.get("daily_score") or row_a.get("score", 0))
    score_b = float(row_b.get("daily_score") or row_b.get("score", 0))
    if score_b > score_a:
        return "B轮整体状态优于A轮"
    elif score_b < score_a:
        return "B轮整体状态劣于A轮"
    return "两轮状态接近"


def _extract_decision_change(row_a: dict, row_b: dict) -> str:
    dec_a = row_a.get("decision", "")
    dec_b = row_b.get("decision", "")
    if dec_a == dec_b:
        return "决策未发生变化"
    if dec_a and dec_b:
        return f"A轮决策: {dec_a[:50]}...; B轮决策: {dec_b[:50]}..."
    return "决策信息不完整"


def _build_state_snapshot(row: dict) -> dict[str, float]:
    keys = ["mood", "anxiety_level", "sleep_hours", "study_hours", "score", "daily_score"]
    snapshot = {}
    for k in keys:
        val = row.get(k)
        if val is not None:
            snapshot[k] = round(float(val), 4)
    return snapshot


def _build_narrative(
    agent_name: str,
    turning_day: int,
    trigger: str,
    decision: str,
    delta: float,
    is_paradox: bool,
) -> str:
    direction = "提升" if delta > 0 else "降低"
    paradox_note = "（悖论：知道未来反而更差）" if is_paradox else ""
    return (
        f"{agent_name}在第{turning_day}天出现关键转折。"
        f"触发事件：{trigger}。"
        f"决策变化：{decision}。"
        f"最终成绩{direction}{abs(delta):.1f}分{paradox_note}。"
    )


def extract_causal_chains(
    timeline_a: list[dict],
    timeline_b: list[dict],
    regrets: dict[str, dict] | None = None,
    top_n: int = 3,
) -> list[CausalChain]:
    by_agent_a: dict[str, list[dict]] = {}
    by_agent_b: dict[str, list[dict]] = {}
    for row in timeline_a:
        by_agent_a.setdefault(row["agent_id"], []).append(row)
    for row in timeline_b:
        by_agent_b.setdefault(row["agent_id"], []).append(row)

    common_agents = set(by_agent_a.keys()) & set(by_agent_b.keys())
    regrets = regrets or {}

    all_deltas = []
    candidate_chains: list[tuple[str, float, CausalChain]] = []

    for agent_id in common_agents:
        daily_a = sorted(by_agent_a[agent_id], key=lambda r: r["day"])
        daily_b = sorted(by_agent_b[agent_id], key=lambda r: r["day"])

        result = _find_turning_point(daily_a, daily_b)
        if result is None:
            continue

        turning_day, abs_delta, row_a, row_b = result

        score_a = float(row_a.get("exam_score") or row_a.get("daily_score") or row_a.get("score", 0))
        score_b = float(row_b.get("exam_score") or row_b.get("daily_score") or row_b.get("score", 0))
        delta = score_b - score_a
        all_deltas.append(delta)

        agent_name = row_a.get("name", agent_id)
        trigger = _extract_trigger_event(row_a, row_b)
        decision = _extract_decision_change(row_a, row_b)
        state_before = _build_state_snapshot(row_a)
        state_after = _build_state_snapshot(row_b)

        regret_info = regrets.get(agent_id, {})
        is_paradox = regret_info.get("is_paradox", False)
        if not is_paradox and delta < 0:
            future_mem_a = any(r.get("had_future_memory") for r in daily_a if r.get("had_future_memory"))
            future_mem_b = any(r.get("had_future_memory") for r in daily_b if r.get("had_future_memory"))
            if not future_mem_a and future_mem_b:
                is_paradox = True

        narrative = _build_narrative(agent_name, turning_day, trigger, decision, delta, is_paradox)

        chain = CausalChain(
            agent_id=agent_id,
            agent_name=agent_name,
            turning_point_day=turning_day,
            trigger_event=trigger,
            decision_change=decision,
            state_before=state_before,
            state_after=state_after,
            outcome_delta=round(delta, 2),
            confidence=0.0,
            narrative=narrative,
            is_paradox=is_paradox,
        )
        candidate_chains.append((agent_id, abs_delta, chain))

    for _, _, chain in candidate_chains:
        chain.confidence = _compute_confidence(chain.outcome_delta, all_deltas)

    candidate_chains.sort(key=lambda x: x[1], reverse=True)
    return [chain for _, _, chain in candidate_chains[:top_n]]
