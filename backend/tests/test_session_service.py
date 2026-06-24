"""SessionService 测试"""

import json
import pytest
from pathlib import Path
from backend.services.session_service import SessionService


def _make_service(tmp_path: Path) -> SessionService:
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    return SessionService(output_dir, config_dir)


class TestSessionService:
    def test_create_session(self, tmp_path):
        svc = _make_service(tmp_path)
        metadata = svc.create(name="test session")
        assert metadata["name"] == "test session"
        assert "id" in metadata
        assert metadata["has_timeline_a"] is False

    def test_list_sessions_empty(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.list_all() == []

    def test_list_sessions(self, tmp_path):
        svc = _make_service(tmp_path)
        svc.create(name="s1")
        svc.create(name="s2")
        sessions = svc.list_all()
        assert len(sessions) == 2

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
