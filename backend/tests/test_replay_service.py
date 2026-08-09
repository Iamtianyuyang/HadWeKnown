"""ReplayService 测试（含 build_day_payload）"""

import json
import pytest
from pathlib import Path

from backend.services.replay_service import ReplayService
from backend.services.simulation_service import RuntimeConfig


def _make_service(tmp_path: Path) -> ReplayService:
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return ReplayService(output_dir)


class _StubAgent:
    def __init__(self, agent_id: str, name: str, profile: dict, data_pool: dict):
        self.id = agent_id
        self.name = name
        self.profile = profile
        self.custom_data_pool = data_pool


class TestReplayService:
    def test_prepare_dir(self, tmp_path):
        svc = _make_service(tmp_path)
        replay_dir = svc.prepare_dir("A")
        assert replay_dir.exists()
        assert replay_dir.name == "replay"
        assert replay_dir.parent.name == "timeline_a"

    def test_prepare_dir_clear(self, tmp_path):
        svc = _make_service(tmp_path)
        replay_dir = svc.prepare_dir("A", clear=True)
        index_path = replay_dir / "index.json"
        assert index_path.exists()
        data = json.loads(index_path.read_text())
        assert data["days"] == []

    def test_prepare_dir_lowercase_timeline(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.prepare_dir("a")
        svc.prepare_dir("A")
        # 大小写归一为 timeline_a
        assert list((tmp_path / "output").iterdir()) == [tmp_path / "output" / "timeline_a"]

    def test_list_days_empty(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_days("A") == []

    def test_list_days_invalid_timeline(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_days("C") == []

    def test_get_day_nonexistent(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.get_day("A", 1) is None

    def test_persist_day(self, tmp_path):
        svc = _make_service(tmp_path)
        payload = {"day": 1, "agents": []}
        svc.persist_day("A", 1, payload)
        assert 1 in svc.replay_days["A"]

    def test_get_day_after_persist(self, tmp_path):
        svc = _make_service(tmp_path)
        payload = {"day": 5, "test": True}
        svc.persist_day("A", 5, payload)
        result = svc.get_day("A", 5)
        assert result is not None
        assert result["test"] is True

    def test_list_days_after_persist(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.persist_day("A", 3, {"day": 3})
        svc.persist_day("A", 1, {"day": 1})
        svc.persist_day("A", 5, {"day": 5})
        days = svc.list_days("A")
        assert days == [1, 3, 5]

    def test_persist_day_idempotent(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.persist_day("A", 2, {"day": 2})
        svc.persist_day("A", 2, {"day": 2})
        assert svc.replay_days["A"] == [2]

    def test_invalid_timeline(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_days("C") == []
        assert svc.get_day("C", 1) is None

    def test_index_written_on_persist(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.persist_day("A", 4, {"day": 4})
        index = json.loads((tmp_path / "output" / "timeline_a" / "replay" / "index.json").read_text())
        assert index == {"timeline": "A", "days": [4]}


class TestBuildDayPayload:
    def _service_with_getters(self, tmp_path: Path) -> ReplayService:
        svc = _make_service(tmp_path)
        agent = _StubAgent(
            "agent_001",
            "小明",
            {"archetype": "diligent", "background": "普通", "goal": "一本", "core_conflict": "时间", "personality": {"anxiety": 0.5}},
            {"score": 500.0, "mood": 0.6, "day": 1},
        )
        svc.set_agents_getter(lambda: [agent])
        svc.set_results_store_getter(
            lambda: {"A": {"agent_001": [{"day": 0, "score": 498.0}, {"day": 1, "score": 500.0}]}}
        )
        svc.set_runtime_getter(lambda: RuntimeConfig(0, 10, 3, "2024-08-01", 0.0, 42))
        svc.set_config_getter(lambda: {"run": {"end_day": 10}, "llm_request": {"request_type": "mock"}})
        return svc

    def test_build_day_payload_structure(self, tmp_path):
        svc = self._service_with_getters(tmp_path)
        rows = [
            {"day": 1, "agent_id": "agent_001", "daily_score": 500.0, "mood": 0.6, "anxiety_level": 0.5, "sleep_hours": 6.5, "study_hours": 8.0},
        ]
        live = {"day": 1, "timeline": "A", "agents": []}
        payload = svc.build_day_payload("A", 1, "月考", rows, live)
        assert payload["version"] == 2
        assert payload["timeline"] == "A"
        assert payload["day"] == 1
        assert payload["date"] == "2024-08-02"
        assert payload["event"] == "月考"
        assert payload["live_update"] == live
        assert payload["simulation_config"]["run"]["end_day"] == 10

        # summary
        summary = payload["summary"]
        assert summary["agents_count"] == 1
        assert summary["avg_daily_score"] == 500.0
        assert summary["min_daily_score"] == 500.0
        assert summary["max_daily_score"] == 500.0
        assert summary["score_spread"] == 0.0

        # agents
        agent_payload = payload["agents"][0]
        assert agent_payload["id"] == "agent_001"
        assert agent_payload["name"] == "小明"
        assert agent_payload["today"]["daily_score"] == 500.0
        assert len(agent_payload["history"]) == 2
        assert agent_payload["state_snapshot"]["score"] == 500.0

    def test_build_day_payload_summary_averages(self, tmp_path):
        svc = self._service_with_getters(tmp_path)
        rows = [
            {"day": 1, "agent_id": "a1", "daily_score": 500.0, "mood": 0.6, "anxiety_level": 0.4, "sleep_hours": 7.0, "study_hours": 8.0},
            {"day": 1, "agent_id": "a2", "daily_score": 520.0, "mood": 0.8, "anxiety_level": 0.6, "sleep_hours": 5.0, "study_hours": 10.0},
        ]
        payload = svc.build_day_payload("A", 1, None, rows, {})
        summary = payload["summary"]
        assert summary["agents_count"] == 2
        assert summary["avg_daily_score"] == 510.0
        assert summary["avg_mood"] == 0.7
        assert summary["min_daily_score"] == 500.0
        assert summary["max_daily_score"] == 520.0
        assert summary["score_spread"] == 20.0

    def test_build_day_payload_empty_rows(self, tmp_path):
        svc = self._service_with_getters(tmp_path)
        payload = svc.build_day_payload("A", 1, None, [], {})
        summary = payload["summary"]
        assert summary["agents_count"] == 0
        assert summary["min_daily_score"] is None
        assert summary["score_spread"] is None
        # 没有 rows 时 agents 仍来自 getter
        assert payload["agents"][0]["id"] == "agent_001"

    def test_build_day_payload_no_runtime(self, tmp_path):
        svc = _make_service(tmp_path)
        agent = _StubAgent("a1", "n", {}, {"score": 1.0})
        svc.set_agents_getter(lambda: [agent])
        payload = svc.build_day_payload("A", 1, None, [], {})
        assert payload["date"] is None
        assert payload["simulation_config"] == {}
