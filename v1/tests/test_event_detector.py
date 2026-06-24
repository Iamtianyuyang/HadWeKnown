"""关键事件检测测试"""

import pytest
from v1.analysis.event_detector import detect_key_events, KeyEvent, EVENT_TYPES


def _make_daily(agent_id: str, name: str, day: int, score: float, **kwargs) -> dict:
    return {
        "day": day,
        "agent_id": agent_id,
        "name": name,
        "daily_score": score,
        "score": score,
        "score_delta": kwargs.get("score_delta", 0),
        "mood": kwargs.get("mood", 0.5),
        "anxiety_level": kwargs.get("anxiety_level", 0.5),
    }


class TestDetectKeyEvents:
    def test_score_surge(self):
        daily = [
            _make_daily("a1", "Alice", 0, 500, score_delta=0),
            _make_daily("a1", "Alice", 1, 500, score_delta=0),
            _make_daily("a1", "Alice", 2, 530, score_delta=30),
        ]
        events = detect_key_events(daily, score_threshold=20)
        score_events = [e for e in events if e.event_type == "score_surge"]
        assert len(score_events) == 1
        assert score_events[0].day == 2
        assert score_events[0].metric_after == 530

    def test_score_drop(self):
        daily = [
            _make_daily("a1", "Bob", 0, 600, score_delta=0),
            _make_daily("a1", "Bob", 1, 570, score_delta=-30),
        ]
        events = detect_key_events(daily, score_threshold=20)
        drop_events = [e for e in events if e.event_type == "score_drop"]
        assert len(drop_events) == 1
        assert drop_events[0].severity > 0

    def test_mood_collapse(self):
        daily = [
            _make_daily("a1", "Carol", 0, 500, mood=0.8),
            _make_daily("a1", "Carol", 1, 500, mood=0.5),
        ]
        events = detect_key_events(daily, mood_threshold=0.2)
        mood_events = [e for e in events if e.event_type == "mood_collapse"]
        assert len(mood_events) == 1

    def test_anxiety_spike(self):
        daily = [
            _make_daily("a1", "Dave", 0, 500, anxiety_level=0.3),
            _make_daily("a1", "Dave", 1, 500, anxiety_level=0.6),
        ]
        events = detect_key_events(daily, anxiety_threshold=0.2)
        anxiety_events = [e for e in events if e.event_type == "anxiety_spike"]
        assert len(anxiety_events) == 1

    def test_no_events_below_threshold(self):
        daily = [
            _make_daily("a1", "Eve", 0, 500, score_delta=0, mood=0.5, anxiety_level=0.5),
            _make_daily("a1", "Eve", 1, 505, score_delta=5, mood=0.48, anxiety_level=0.52),
        ]
        events = detect_key_events(daily, score_threshold=20, mood_threshold=0.2, anxiety_threshold=0.2)
        assert len(events) == 0

    def test_empty_input(self):
        assert detect_key_events([]) == []

    def test_sorted_by_severity(self):
        daily = [
            _make_daily("a1", "A", 0, 500, score_delta=0),
            _make_daily("a1", "A", 1, 560, score_delta=60),
            _make_daily("a1", "A", 2, 530, score_delta=-30),
        ]
        events = detect_key_events(daily, score_threshold=20)
        if len(events) >= 2:
            assert events[0].severity >= events[1].severity

    def test_multiple_agents(self):
        daily = [
            _make_daily("a1", "Alice", 0, 500, score_delta=0),
            _make_daily("a1", "Alice", 1, 530, score_delta=30),
            _make_daily("a2", "Bob", 0, 600, score_delta=0),
            _make_daily("a2", "Bob", 1, 560, score_delta=-40),
        ]
        events = detect_key_events(daily, score_threshold=20)
        agent_ids = {e.agent_id for e in events}
        assert "a1" in agent_ids
        assert "a2" in agent_ids


class TestKeyEvent:
    def test_to_dict(self):
        event = KeyEvent(
            agent_id="a1",
            agent_name="Test",
            day=1,
            event_type="score_surge",
            severity=0.8,
            description="test",
            metric_before=500,
            metric_after=530,
        )
        d = event.to_dict()
        assert d["agent_id"] == "a1"
        assert d["event_type"] == "score_surge"


class TestEventTypes:
    def test_all_types_defined(self):
        assert "score_surge" in EVENT_TYPES
        assert "score_drop" in EVENT_TYPES
        assert "mood_collapse" in EVENT_TYPES
        assert "anxiety_spike" in EVENT_TYPES
