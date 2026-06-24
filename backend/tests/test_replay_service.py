"""ReplayService 测试"""

import json
import pytest
from pathlib import Path
from backend.services.replay_service import ReplayService


def _make_service(tmp_path: Path) -> ReplayService:
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return ReplayService(output_dir)


class TestReplayService:
    def test_prepare_dir(self, tmp_path):
        svc = _make_service(tmp_path)
        replay_dir = svc.prepare_dir("A")
        assert replay_dir.exists()
        assert replay_dir.name == "replay"

    def test_prepare_dir_clear(self, tmp_path):
        svc = _make_service(tmp_path)
        replay_dir = svc.prepare_dir("A", clear=True)
        index_path = replay_dir / "index.json"
        assert index_path.exists()
        data = json.loads(index_path.read_text())
        assert data["days"] == []

    def test_list_days_empty(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_days("A") == []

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

    def test_invalid_timeline(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_days("C") == []
        assert svc.get_day("C", 1) is None
