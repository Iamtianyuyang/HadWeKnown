"""SessionService 测试（含 save_current / load / 回放读取）"""

import json
import pytest
from pathlib import Path

from backend.services.session_service import SessionService
from backend.services.simulation_service import RuntimeConfig


def _make_service(tmp_path: Path) -> SessionService:
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    return SessionService(output_dir, config_dir)


def _seed_output_data(output_dir: Path) -> None:
    """在输出目录构造 timeline_a/timeline_b 与辅助文件。"""
    (output_dir / "timeline_a").mkdir(parents=True)
    (output_dir / "timeline_a" / "results.json").write_text(
        json.dumps({"timeline": "A", "daily": []}), encoding="utf-8"
    )
    (output_dir / "timeline_a" / "replay").mkdir(parents=True)
    (output_dir / "timeline_a" / "replay" / "day_001.json").write_text(
        json.dumps({"day": 1}), encoding="utf-8"
    )
    (output_dir / "timeline_b").mkdir(parents=True)
    (output_dir / "timeline_b" / "results.json").write_text(
        json.dumps({"timeline": "B", "daily": []}), encoding="utf-8"
    )
    (output_dir / "regrets.json").write_text(json.dumps({"a1": {}}), encoding="utf-8")
    (output_dir / "snapshots").mkdir()
    (output_dir / "snapshots" / "snap1.json").write_text("{}", encoding="utf-8")


class TestSessionService:
    def test_create_session(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create(name="test session")
        assert metadata["name"] == "test session"
        assert "id" in metadata
        assert metadata["has_timeline_a"] is False
        assert metadata["has_timeline_b"] is False
        assert metadata["timeline_a_days"] == []
        assert metadata["description"] == ""

    def test_list_sessions_empty(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_all() == []

    def test_list_sessions(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.create(name="s1")
        svc.create(name="s2")
        sessions = svc.list_all()
        assert len(sessions) == 2

    def test_list_sessions_sorted_by_created(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.create(name="first")
        svc.create(name="second")
        sessions = svc.list_all()
        assert sessions[0]["name"] == "second"  # 最新在前

    def test_list_sessions_skips_corrupt(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.create(name="ok")
        bad_dir = tmp_path / "output" / "sessions" / "badid"
        bad_dir.mkdir(parents=True)
        (bad_dir / "metadata.json").write_text("{corrupt", encoding="utf-8")
        sessions = svc.list_all()
        assert len(sessions) == 1
        assert sessions[0]["name"] == "ok"

    def test_get_session(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create(name="test")
        result = svc.get(metadata["id"])
        assert result is not None
        assert result["name"] == "test"

    def test_get_nonexistent_session(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.get("nonexistent") is None

    def test_delete_session(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create(name="test")
        assert svc.delete(metadata["id"]) is True
        assert svc.get(metadata["id"]) is None

    def test_delete_nonexistent_session(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.delete("nonexistent") is False

    def test_create_with_default_name(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create()
        assert metadata["name"].startswith("session_")

    def test_create_with_description(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create(name="test", description="my description")
        assert metadata["description"] == "my description"

    def test_create_uses_runtime(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.set_runtime_getter(lambda: RuntimeConfig(5, 100, 20, "2025-03-01", 0.1, 7))
        metadata = svc.create(name="with-runtime")
        assert metadata["start_day"] == 5
        assert metadata["end_day"] == 100
        assert metadata["rewind_day"] == 20
        assert metadata["start_date"] == "2025-03-01"
        assert metadata["rng_seed"] == 7


class TestSaveAndLoad:
    def test_save_current_creates_session(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.set_replay_days_getter(lambda timeline: [1, 2] if timeline == "A" else [])
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(name="存档")
        assert metadata["has_timeline_a"] is True
        assert metadata["timeline_a_days"] == [1, 2]
        # timeline_a 被复制到会话目录
        session_dir = tmp_path / "output" / "sessions" / metadata["id"]
        assert (session_dir / "timeline_a" / "results.json").exists()
        assert (session_dir / "timeline_b" / "results.json").exists()
        assert (session_dir / "regrets.json").exists()
        assert (session_dir / "snapshots" / "snap1.json").exists()

    def test_save_current_to_existing_session(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        created = svc.create(name="existing")
        metadata = svc.save_current(session_id=created["id"])
        assert metadata["id"] == created["id"]
        assert metadata["has_timeline_a"] is True

    def test_save_current_to_unknown_id_creates(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(session_id="unknown_id", name="新会话")
        assert metadata["id"] != "unknown_id"
        assert metadata["has_timeline_a"] is True

    def test_save_current_no_data(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.save_current(name="empty")
        assert metadata["has_timeline_a"] is False
        assert metadata["has_timeline_b"] is False

    def test_load_restores_output(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(name="存档")
        # 清空输出目录
        for item in svc.output_dir.iterdir():
            if item.name != "sessions":
                if item.is_dir():
                    import shutil

                    shutil.rmtree(item)
                else:
                    item.unlink()
        assert not (svc.output_dir / "timeline_a").exists()
        # 加载
        assert svc.load(metadata["id"]) is True
        assert (svc.output_dir / "timeline_a" / "results.json").exists()
        assert (svc.output_dir / "timeline_b" / "results.json").exists()
        assert (svc.output_dir / "regrets.json").exists()
        assert (svc.output_dir / "snapshots" / "snap1.json").exists()
        # sessions 目录保留
        assert (svc.output_dir / "sessions").exists()

    def test_load_nonexistent(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.load("nonexistent") is False

    def test_get_replay_day(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(name="s")
        payload = svc.get_replay_day(metadata["id"], "A", 1)
        assert payload == {"day": 1}

    def test_get_replay_day_missing(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(name="s")
        assert svc.get_replay_day(metadata["id"], "A", 99) is None
        assert svc.get_replay_day(metadata["id"], "C", 1) is None
        assert svc.get_replay_day("nonexistent", "A", 1) is None

    def test_list_replay_days(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.set_replay_days_getter(lambda t: [1, 2] if t == "A" else [3])
        _seed_output_data(svc.output_dir)
        metadata = svc.save_current(name="s")
        assert svc.list_replay_days(metadata["id"], "A") == [1, 2]
        assert svc.list_replay_days(metadata["id"], "B") == [3]
        assert svc.list_replay_days(metadata["id"], "C") == []
        assert svc.list_replay_days("nonexistent", "A") == []

    def test_metadata_updated_at_changes(self, tmp_path):
        svc = _make_service(tmp_path)
        _seed_output_data(svc.output_dir)
        created = svc.create(name="s")
        before = created["updated_at"]
        saved = svc.save_current(session_id=created["id"])
        assert saved["updated_at"] >= before
