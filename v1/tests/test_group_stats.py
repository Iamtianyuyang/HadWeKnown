"""群体统计测试"""

import pytest
from v1.analysis.group_stats import get_group_stats, get_group_comparison, _tier, TIER_ORDER


def _make_final(agent_id: str, score: float, **kwargs) -> dict:
    return {
        "agent_id": agent_id,
        "name": kwargs.get("name", agent_id),
        "daily_score": score,
        "score": score,
        "final_exam_score": kwargs.get("final_exam_score"),
        "avg_mood": kwargs.get("avg_mood", 0.5),
    }


def _make_daily(agent_id: str, day: int, **kwargs) -> dict:
    return {
        "day": day,
        "agent_id": agent_id,
        "name": kwargs.get("name", agent_id),
        "daily_score": kwargs.get("score", 500),
        "score": kwargs.get("score", 500),
        "mood": kwargs.get("mood", 0.5),
        "anxiety_level": kwargs.get("anxiety_level", 0.5),
        "sleep_hours": kwargs.get("sleep_hours", 7.0),
        "study_hours": kwargs.get("study_hours", 6.0),
    }


class TestTier:
    def test_s_tier(self):
        assert _tier(660) == "S"
        assert _tier(650) == "S"

    def test_a_tier(self):
        assert _tier(600) == "A"
        assert _tier(620) == "A"

    def test_f_tier(self):
        assert _tier(300) == "F"
        assert _tier(399) == "F"


class TestGetGroupStats:
    def test_basic_grouping(self):
        finals = [
            _make_final("a1", 660),  # S
            _make_final("a2", 610),  # A
            _make_final("a3", 560),  # B
            _make_final("a4", 490),  # C
            _make_final("a5", 410),  # D
            _make_final("a6", 300),  # F
        ]
        stats = get_group_stats(finals)
        tiers = [s.tier for s in stats]
        assert "S" in tiers
        assert "A" in tiers
        assert "B" in tiers
        assert "F" in tiers
        assert len(stats) == 6

    def test_empty_input(self):
        assert get_group_stats([]) == []

    def test_with_daily_data(self):
        finals = [_make_final("a1", 560)]
        daily = [_make_daily("a1", d, mood=0.6, anxiety_level=0.4, sleep_hours=7.5) for d in range(5)]
        stats = get_group_stats(finals, daily)
        assert len(stats) == 1
        assert stats[0].tier == "B"
        assert stats[0].count == 1
        assert stats[0].avg_mood > 0

    def test_to_dict(self):
        stats = get_group_stats([_make_final("a1", 560)])
        d = stats[0].to_dict()
        assert d["tier"] == "B"
        assert d["count"] == 1


class TestGetGroupComparison:
    def test_basic_comparison(self):
        finals_a = [_make_final("a1", 560), _make_final("a2", 610)]
        finals_b = [_make_final("a1", 580), _make_final("a2", 630)]
        result = get_group_comparison(finals_a, finals_b)
        assert "groups" in result
        assert "tier_a" in result
        assert "tier_b" in result
        assert len(result["groups"]) > 0

    def test_empty_comparison(self):
        result = get_group_comparison([], [])
        assert result["groups"] == []
