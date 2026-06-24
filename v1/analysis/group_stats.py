from __future__ import annotations

from dataclasses import dataclass, asdict


def _tier(score: float) -> str:
    if score >= 650:
        return "S"
    if score >= 600:
        return "A"
    if score >= 550:
        return "B"
    if score >= 480:
        return "C"
    if score >= 400:
        return "D"
    return "F"


TIER_ORDER = ["S", "A", "B", "C", "D", "F"]


@dataclass
class GroupStats:
    tier: str
    count: int
    avg_score: float
    avg_mood: float
    avg_anxiety: float
    avg_sleep: float
    avg_study: float

    def to_dict(self) -> dict:
        return asdict(self)


def _avg(values: list[float]) -> float:
    if not values:
        return 0.0
    return round(sum(values) / len(values), 4)


def get_group_stats(
    final_data: list[dict],
    daily_data: list[dict] | None = None,
) -> list[GroupStats]:
    tier_agents: dict[str, list[dict]] = {t: [] for t in TIER_ORDER}

    for row in final_data:
        score = float(row.get("final_exam_score") or row.get("daily_score") or row.get("score", 0))
        tier = _tier(score)
        tier_agents[tier].append(row)

    daily_by_agent: dict[str, list[dict]] = {}
    if daily_data:
        for row in daily_data:
            daily_by_agent.setdefault(row["agent_id"], []).append(row)

    results = []
    for tier in TIER_ORDER:
        agents = tier_agents[tier]
        if not agents:
            continue

        scores = []
        moods = []
        anxieties = []
        sleeps = []
        studies = []

        for agent in agents:
            aid = agent["agent_id"]
            agent_daily = daily_by_agent.get(aid, [])

            score = float(agent.get("final_exam_score") or agent.get("daily_score") or agent.get("score", 0))
            scores.append(score)

            mood = agent.get("avg_mood")
            if mood is not None:
                moods.append(float(mood))

            if agent_daily:
                anxieties.extend([float(d.get("anxiety_level", 0)) for d in agent_daily if d.get("anxiety_level") is not None])
                sleeps.extend([float(d.get("sleep_hours", 0)) for d in agent_daily if d.get("sleep_hours") is not None])
                studies.extend([float(d.get("study_hours", 0)) for d in agent_daily if d.get("study_hours") is not None])

        results.append(GroupStats(
            tier=tier,
            count=len(agents),
            avg_score=_avg(scores),
            avg_mood=_avg(moods) if moods else 0.0,
            avg_anxiety=_avg(anxieties) if anxieties else 0.0,
            avg_sleep=_avg(sleeps) if sleeps else 0.0,
            avg_study=_avg(studies) if studies else 0.0,
        ))

    return results


def get_group_comparison(
    final_a: list[dict],
    final_b: list[dict],
    daily_a: list[dict] | None = None,
    daily_b: list[dict] | None = None,
) -> dict:
    stats_a = get_group_stats(final_a, daily_a)
    stats_b = get_group_stats(final_b, daily_b)

    by_tier_a = {s.tier: s for s in stats_a}
    by_tier_b = {s.tier: s for s in stats_b}

    comparison = []
    for tier in TIER_ORDER:
        a = by_tier_a.get(tier)
        b = by_tier_b.get(tier)
        if a and b:
            comparison.append({
                "tier": tier,
                "count_a": a.count,
                "count_b": b.count,
                "avg_score_a": a.avg_score,
                "avg_score_b": b.avg_score,
                "score_delta": round(b.avg_score - a.avg_score, 2),
                "avg_mood_a": a.avg_mood,
                "avg_mood_b": b.avg_mood,
                "avg_anxiety_a": a.avg_anxiety,
                "avg_anxiety_b": b.avg_anxiety,
            })
        elif a:
            comparison.append({"tier": tier, "count_a": a.count, "count_b": 0, "avg_score_a": a.avg_score})
        elif b:
            comparison.append({"tier": tier, "count_a": 0, "count_b": b.count, "avg_score_b": b.avg_score})

    return {"groups": comparison, "tier_a": [s.to_dict() for s in stats_a], "tier_b": [s.to_dict() for s in stats_b]}
