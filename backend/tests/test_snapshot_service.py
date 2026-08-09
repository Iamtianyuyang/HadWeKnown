"""SnapshotService（backend/services/snapshot_service.py）测试。

对 v1.memory 的依赖通过 monkeypatch 隔离。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.services.snapshot_service import SnapshotService


class _StubAgent:
    def __init__(self, agent_id: str):
        self.id = agent_id
        self.custom_data_pool = {"score": 500.0}
        self.profile = {"archetype": "diligent"}


@pytest.fixture
def svc():
    return SnapshotService()


class TestSnapshotService:
    @pytest.mark.asyncio
    async def test_save_delegates(self, svc, tmp_path, monkeypatch):
        import backend.services.snapshot_service as snap_svc

        captured = {}

        async def fake_save_snapshot(agents, tag, base_dir):
            captured["agents"] = agents
            captured["tag"] = tag
            captured["base_dir"] = base_dir
            return base_dir / "snap_1.json"

        monkeypatch.setattr(snap_svc, "save_snapshot", fake_save_snapshot)
        agents = [_StubAgent("a1")]
        path = await svc.save(agents, tag="manual", base_dir=tmp_path)
        assert path == tmp_path / "snap_1.json"
        assert captured["tag"] == "manual"
        assert captured["agents"] is agents

    @pytest.mark.asyncio
    async def test_load_delegates(self, svc, tmp_path, monkeypatch):
        import backend.services.snapshot_service as snap_svc

        captured = {}

        async def fake_load_snapshot(path, agents):
            captured["path"] = path
            captured["agents"] = agents

        monkeypatch.setattr(snap_svc, "load_snapshot", fake_load_snapshot)
        agents = [_StubAgent("a1")]
        snap_path = tmp_path / "snap.json"
        await svc.load(agents, snap_path)
        assert captured["path"] == snap_path
        assert captured["agents"] is agents

    @pytest.mark.asyncio
    async def test_build_regrets(self, svc, monkeypatch):
        import backend.services.snapshot_service as snap_svc

        captured = {}

        async def fake_generate_regret(agent):
            captured[agent.id] = agent
            return {"agent_id": agent.id, "regret": f"后悔-{agent.id}"}

        monkeypatch.setattr(snap_svc, "generate_regret", fake_generate_regret)
        agents = [_StubAgent("a1"), _StubAgent("a2")]
        regrets = await svc.build_regrets(agents)
        assert set(regrets.keys()) == {"a1", "a2"}
        assert regrets["a1"]["regret"] == "后悔-a1"

    def test_inject_memories(self, svc, monkeypatch):
        import backend.services.snapshot_service as snap_svc

        captured = {}

        def fake_inject(agent, regret, reset_dynamic_state, rewind_day, rewind_date):
            captured[agent.id] = {
                "regret": regret,
                "reset_dynamic_state": reset_dynamic_state,
                "rewind_day": rewind_day,
                "rewind_date": rewind_date,
            }

        monkeypatch.setattr(snap_svc, "inject_future_memory", fake_inject)
        agents = [_StubAgent("a1")]
        regrets = {"a1": {"regret": "r"}}
        svc.inject_memories(agents, regrets, rewind_day=10, rewind_date="2024-08-11")
        assert captured["a1"]["rewind_day"] == 10
        assert captured["a1"]["rewind_date"] == "2024-08-11"
        assert captured["a1"]["reset_dynamic_state"] is False
        assert captured["a1"]["regret"] == {"regret": "r"}

    def test_inject_memories_without_rewind(self, svc, monkeypatch):
        import backend.services.snapshot_service as snap_svc

        captured = {}

        def fake_inject(agent, regret, reset_dynamic_state, rewind_day, rewind_date):
            captured["rewind_day"] = rewind_day
            captured["rewind_date"] = rewind_date

        monkeypatch.setattr(snap_svc, "inject_future_memory", fake_inject)
        svc.inject_memories([_StubAgent("a1")], {"a1": {}}, rewind_day=None, rewind_date=None)
        assert captured["rewind_day"] is None
        assert captured["rewind_date"] is None
