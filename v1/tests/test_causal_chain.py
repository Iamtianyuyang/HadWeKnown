"""因果链分析器测试"""

import math
import pytest
from v1.analysis.causal_chain import (
    CausalChain,
    _compute_confidence,
    _find_turning_point,
    _extract_trigger_event,
    _build_state_snapshot,
    extract_causal_chains,
)


def _make_daily(agent_id: str, name: str, day: int, score: float, **kwargs) -> dict:
    row = {
        "day": day,
        "agent_id": agent_id,
        "name": name,
        "daily_score": score,
        "score": score,
        "score_delta": 0.0,
        "mood": kwargs.get("mood", 0.5),
        "anxiety_level": kwargs.get("anxiety_level", 0.5),
        "sleep_hours": kwargs.get("sleep_hours", 7.0),
        "study_hours": kwargs.get("study_hours", 6.0),
        "decision": kwargs.get("decision", f"Day {day} decision"),
        "exam_label": kwargs.get("exam_label"),
        "entertainment_activity": kwargs.get("entertainment_activity"),
        "had_future_memory": kwargs.get("had_future_memory", False),
        "future_memory": kwargs.get("future_memory"),
    }
    return row


class TestConfidence:
    def test_z_score_basic(self):
        assert _compute_confidence(10.0, [0.0, 0.0, 0.0, 0.0, 10.0]) > 0.5

    def test_z_score_zero_std(self):
        assert _compute_confidence(5.0, [5.0, 5.0, 5.0]) == 0.5

    def test_z_score_empty(self):
        assert _compute_confidence(5.0, []) == 0.5

    def test_confidence_range(self):
        result = _compute_confidence(100.0, [0.0, 1.0, -1.0, 2.0])
        assert 0.0 <= result <= 1.0


class TestFindTurningPoint:
    def test_returns_best_day(self):
        daily_a = [_make_daily("a1", "Test", d, 500 + d * 2) for d in range(5)]
        daily_b = [_make_daily("a1", "Test", d, 500 + d * 2 + (30 if d == 3 else 0)) for d in range(5)]

        result = _find_turning_point(daily_a, daily_b)
        assert result is not None
        day, delta, row_a, row_b = result
        assert day == 3
        assert delta == 30.0

    def test_returns_none_for_empty(self):
        assert _find_turning_point([], []) is None

    def test_returns_none_for_no_overlap(self):
        daily_a = [_make_daily("a1", "T", 0, 500)]
        daily_b = [_make_daily("a1", "T", 10, 500)]
        assert _find_turning_point(daily_a, daily_b) is None


class TestExtractTriggerEvent:
    def test_exam_label(self):
        row_a = {"exam_label": "期中考试", "entertainment_activity": None}
        row_b = {"exam_label": None, "entertainment_activity": None}
        result = _extract_trigger_event(row_a, row_b)
        assert "期中考试" in result

    def test_entertainment(self):
        row_a = {"exam_label": None, "entertainment_activity": "打游戏"}
        row_b = {"exam_label": None, "entertainment_activity": None}
        result = _extract_trigger_event(row_a, row_b)
        assert "打游戏" in result

    def test_no_events(self):
        row_a = {"exam_label": None, "entertainment_activity": None, "daily_score": 500, "score": 500}
        row_b = {"exam_label": None, "entertainment_activity": None, "daily_score": 520, "score": 520}
        result = _extract_trigger_event(row_a, row_b)
        assert "优于" in result


class TestBuildStateSnapshot:
    def test_extracts_known_keys(self):
        row = {"mood": 0.6, "anxiety_level": 0.4, "sleep_hours": 7.5, "unknown": 999}
        snapshot = _build_state_snapshot(row)
        assert snapshot["mood"] == 0.6
        assert snapshot["anxiety_level"] == 0.4
        assert snapshot["sleep_hours"] == 7.5
        assert "unknown" not in snapshot

    def test_handles_missing_keys(self):
        snapshot = _build_state_snapshot({})
        assert snapshot == {}


class TestExtractCausalChains:
    def test_basic_extraction(self):
        daily_a = [_make_daily("a1", "Alice", d, 500 + d) for d in range(10)]
        daily_b = [_make_daily("a1", "Alice", d, 500 + d + (20 if d >= 5 else 0)) for d in range(10)]

        chains = extract_causal_chains(daily_a, daily_b, top_n=3)
        assert len(chains) == 1
        assert chains[0].agent_id == "a1"
        assert chains[0].agent_name == "Alice"
        assert chains[0].outcome_delta > 0
        assert 0.0 <= chains[0].confidence <= 1.0
        assert chains[0].narrative != ""

    def test_top_n_limit(self):
        agents_a = []
        agents_b = []
        for i in range(5):
            for d in range(10):
                agents_a.append(_make_daily(f"a{i}", f"Student{i}", d, 500 + d))
                agents_b.append(_make_daily(f"a{i}", f"Student{i}", d, 500 + d + (10 * (i + 1) if d >= 5 else 0)))

        chains = extract_causal_chains(agents_a, agents_b, top_n=3)
        assert len(chains) <= 3

    def test_paradox_detection(self):
        daily_a = [_make_daily("a1", "Bob", d, 600 - d) for d in range(10)]
        daily_b = [_make_daily("a1", "Bob", d, 600 - d - 15, had_future_memory=True) for d in range(10)]

        chains = extract_causal_chains(daily_a, daily_b, top_n=3)
        assert len(chains) == 1
        assert chains[0].is_paradox is True

    def test_empty_input(self):
        chains = extract_causal_chains([], [], top_n=3)
        assert chains == []

    def test_no_common_agents(self):
        daily_a = [_make_daily("a1", "Alice", d, 500) for d in range(5)]
        daily_b = [_make_daily("a2", "Bob", d, 500) for d in range(5)]
        chains = extract_causal_chains(daily_a, daily_b, top_n=3)
        assert chains == []


class TestCausalChainDict:
    def test_to_dict(self):
        chain = CausalChain(
            agent_id="a1",
            agent_name="Test",
            turning_point_day=5,
            trigger_event="exam",
            decision_change="changed",
            state_before={"score": 500},
            state_after={"score": 530},
            outcome_delta=30.0,
            confidence=0.8,
            narrative="test narrative",
        )
        d = chain.to_dict()
        assert d["agent_id"] == "a1"
        assert d["outcome_delta"] == 30.0
        assert d["is_paradox"] is False
