from __future__ import annotations

import asyncio
import pytest

from v1.memory.episodic_memory import (
    EpisodicMemory,
    MemoryEntry,
)


def _make_entry(day: int, **overrides) -> MemoryEntry:
    defaults = dict(
        day=day,
        decision="studied math",
        context="normal day",
        mood=0.6,
        anxiety=0.4,
        score=500.0 + day,
        subject_deltas={"math": 2.0},
        event_tags=[],
        emotional_valence=0.0,
    )
    defaults.update(overrides)
    return MemoryEntry(**defaults)


def test_add_and_get_recent():
    mem = EpisodicMemory(window_size=5, compression_interval=30)
    for i in range(8):
        mem.add_entry(_make_entry(i))
    recent = mem.get_recent(3)
    assert len(recent) == 3
    assert recent[0].day == 5
    assert recent[2].day == 7


def test_window_overflow_triggers_compression():
    mem = EpisodicMemory(window_size=5, compression_interval=5)
    for i in range(10):
        mem.add_entry(_make_entry(i))
    assert len(mem.archive) == 1
    assert mem.archive[0].period_start == 0
    assert mem.archive[0].period_end == 4
    assert len(mem.window) == 5


def test_emotional_index_tracks_key_events():
    mem = EpisodicMemory(window_size=30, compression_interval=30)
    mem.add_entry(_make_entry(1, event_tags=["breakdown"], emotional_valence=-0.5))
    assert len(mem.emotional_index.key_events) == 1
    assert mem.emotional_index.key_events[0].event_type == "breakdown"


def test_anxiety_peak_tracking():
    mem = EpisodicMemory(window_size=30, compression_interval=30)
    mem.add_entry(_make_entry(1, anxiety=0.85, decision="exam panic"))
    peaks = mem.get_anxiety_peaks()
    assert len(peaks) == 1
    assert peaks[0].value == 0.85
    assert peaks[0].trigger == "exam panic"


def test_search_archive_by_keywords():
    mem = EpisodicMemory(window_size=5, compression_interval=5)
    for i in range(5):
        tags = ["月考失利"] if i == 2 else []
        mem.add_entry(_make_entry(i, event_tags=tags, decision="day" + str(i)))
    mem.add_entry(_make_entry(5))
    mem.add_entry(_make_entry(6))
    mem.add_entry(_make_entry(7))
    mem.add_entry(_make_entry(8))
    mem.add_entry(_make_entry(9))
    assert len(mem.archive) >= 1
    results = mem.search_archive(["月考失利"])
    assert len(results) >= 1


def test_simple_memory_interface_compatibility():
    mem = EpisodicMemory(window_size=30, compression_interval=30)

    async def run():
        await mem.add_message(
            content="今天数学有进步很开心",
            day=1,
            mood=0.8,
            anxiety=0.2,
            score=500.0,
            subject_deltas={"math": 3.0},
            event_tags=[],
        )
        await mem.add_message(
            content="考试焦虑失眠",
            day=2,
            mood=0.3,
            anxiety=0.9,
            score=500.0,
            subject_deltas={},
            event_tags=["breakdown"],
        )
        msgs = await mem.get_all_messages()
        assert len(msgs) == 2
        assert "Day 1" in msgs[0]["content"]
        await mem.clear()
        msgs_after = await mem.get_all_messages()
        assert len(msgs_after) == 0

    asyncio.run(run())


def test_trajectory_point_on_weekly():
    mem = EpisodicMemory(window_size=30, compression_interval=30)
    mem.add_entry(_make_entry(7, mood=0.7))
    mem.add_entry(_make_entry(14, mood=0.5))
    trend = mem.get_mood_trend(last_n_weeks=4)
    assert len(trend) == 2
    assert trend[0].day == 7
    assert trend[1].day == 14


def test_get_key_events_filter():
    mem = EpisodicMemory(window_size=30, compression_interval=30)
    mem.add_entry(_make_entry(1, event_tags=["breakdown"], emotional_valence=-0.5))
    mem.add_entry(_make_entry(2, event_tags=["breakthrough"], emotional_valence=0.5))
    assert len(mem.get_key_events()) == 2
    assert len(mem.get_key_events(event_type="breakdown")) == 1
