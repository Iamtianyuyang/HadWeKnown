from __future__ import annotations

import math
from dataclasses import dataclass, asdict


@dataclass
class KeyEvent:
    agent_id: str
    agent_name: str
    day: int
    event_type: str
    severity: float
    description: str
    metric_before: float
    metric_after: float

    def to_dict(self) -> dict:
        return asdict(self)


EVENT_TYPES = {
    "score_surge": "分数骤升",
    "score_drop": "分数骤降",
    "mood_collapse": "情绪崩溃",
    "anxiety_spike": "焦虑飙升",
}


def _compute_severity(delta: float, std: float) -> float:
    if std == 0:
        return 0.5
    z = abs(delta) / std
    return min(1.0, round(z / 3.0, 4))


def detect_key_events(
    daily_data: list[dict],
    score_threshold: float = 20.0,
    mood_threshold: float = 0.2,
    anxiety_threshold: float = 0.2,
) -> list[KeyEvent]:
    by_agent: dict[str, list[dict]] = {}
    for row in daily_data:
        by_agent.setdefault(row["agent_id"], []).append(row)

    all_score_deltas = []
    all_mood_changes = []
    all_anxiety_changes = []

    for aid, rows in by_agent.items():
        sorted_rows = sorted(rows, key=lambda r: r["day"])
        for i in range(1, len(sorted_rows)):
            prev = sorted_rows[i - 1]
            curr = sorted_rows[i]

            sd = abs(float(curr.get("score_delta", 0) or 0))
            all_score_deltas.append(sd)

            pm = float(prev.get("mood", 0.5) or 0.5)
            cm = float(curr.get("mood", 0.5) or 0.5)
            all_mood_changes.append(abs(cm - pm))

            pa = float(prev.get("anxiety_level", 0.5) or 0.5)
            ca = float(curr.get("anxiety_level", 0.5) or 0.5)
            all_anxiety_changes.append(abs(ca - pa))

    def _std(values: list[float]) -> float:
        if len(values) < 2:
            return 1.0
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return math.sqrt(variance)

    score_std = _std(all_score_deltas)
    mood_std = _std(all_mood_changes)
    anxiety_std = _std(all_anxiety_changes)

    events: list[KeyEvent] = []

    for aid, rows in by_agent.items():
        sorted_rows = sorted(rows, key=lambda r: r["day"])
        name = sorted_rows[0].get("name", aid) if sorted_rows else aid

        for i in range(1, len(sorted_rows)):
            prev = sorted_rows[i - 1]
            curr = sorted_rows[i]
            day = curr["day"]

            score_delta = float(curr.get("score_delta", 0) or 0)
            if abs(score_delta) >= score_threshold:
                event_type = "score_surge" if score_delta > 0 else "score_drop"
                score_a = float(prev.get("daily_score") or prev.get("score", 0))
                score_b = float(curr.get("daily_score") or curr.get("score", 0))
                severity = _compute_severity(abs(score_delta), score_std)
                events.append(KeyEvent(
                    agent_id=aid,
                    agent_name=name,
                    day=day,
                    event_type=event_type,
                    severity=severity,
                    description=f"分数{'上升' if score_delta > 0 else '下降'}{abs(score_delta):.1f}分",
                    metric_before=round(score_a, 2),
                    metric_after=round(score_b, 2),
                ))

            pm = float(prev.get("mood", 0.5) or 0.5)
            cm = float(curr.get("mood", 0.5) or 0.5)
            mood_change = cm - pm
            if mood_change <= -mood_threshold:
                severity = _compute_severity(abs(mood_change), mood_std)
                events.append(KeyEvent(
                    agent_id=aid,
                    agent_name=name,
                    day=day,
                    event_type="mood_collapse",
                    severity=severity,
                    description=f"情绪从{pm:.2f}骤降到{cm:.2f}",
                    metric_before=round(pm, 4),
                    metric_after=round(cm, 4),
                ))

            pa = float(prev.get("anxiety_level", 0.5) or 0.5)
            ca = float(curr.get("anxiety_level", 0.5) or 0.5)
            anxiety_change = ca - pa
            if anxiety_change >= anxiety_threshold:
                severity = _compute_severity(abs(anxiety_change), anxiety_std)
                events.append(KeyEvent(
                    agent_id=aid,
                    agent_name=name,
                    day=day,
                    event_type="anxiety_spike",
                    severity=severity,
                    description=f"焦虑从{pa:.2f}飙升到{ca:.2f}",
                    metric_before=round(pa, 4),
                    metric_after=round(ca, 4),
                ))

    events.sort(key=lambda e: (-e.severity, e.day))
    return events
