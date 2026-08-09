"""检查点管理（backend/core/checkpoint.py）测试。"""

from __future__ import annotations

import json

import pytest

from backend.core.checkpoint import CheckpointManager


class _StubAgent:
    def __init__(self, agent_id: str, name: str, score: float):
        self.id = agent_id
        self.name = name
        self.custom_data_pool = {"score": score, "mood": 0.6}
        self.profile = {"archetype": "diligent"}


@pytest.fixture
def manager(tmp_path):
    return CheckpointManager(tmp_path / "output")


class TestCheckpointManager:
    @pytest.mark.asyncio
    async def test_save_creates_file(self, manager):
        agents = [_StubAgent("a1", "小明", 500.0)]
        path = await manager.save(day=3, timeline="A", agents=agents, daily_history=[{"day": 1}])
        assert path.exists()
        assert path.name == "checkpoint_A_0003.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["version"] == 1
        assert data["day"] == 3
        assert data["timeline"] == "A"
        assert data["agents"][0]["id"] == "a1"
        assert data["agents"][0]["data_pool"]["score"] == 500.0
        assert data["daily_history"] == [{"day": 1}]

    @pytest.mark.asyncio
    async def test_save_with_env_state(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        path = await manager.save(
            day=1, timeline="B", agents=agents, daily_history=[], env_state={"day": 1}
        )
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["env_state"] == {"day": 1}

    @pytest.mark.asyncio
    async def test_load_missing(self, manager):
        assert await manager.load(day=99, timeline="A") is None

    @pytest.mark.asyncio
    async def test_load_roundtrip(self, manager):
        agents = [_StubAgent("a1", "小明", 520.5)]
        await manager.save(day=5, timeline="A", agents=agents, daily_history=[{"day": 5}])
        data = await manager.load(day=5, timeline="A")
        assert data is not None
        assert data["agents"][0]["data_pool"]["score"] == 520.5
        assert data["daily_history"][0]["day"] == 5

    @pytest.mark.asyncio
    async def test_load_corrupt_returns_none(self, manager):
        path = manager.checkpoint_dir / "checkpoint_A_0001.json"
        path.write_text("{corrupt json", encoding="utf-8")
        assert await manager.load(day=1, timeline="A") is None

    @pytest.mark.asyncio
    async def test_find_latest(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        await manager.save(day=1, timeline="A", agents=agents, daily_history=[])
        await manager.save(day=2, timeline="A", agents=agents, daily_history=[])
        latest = await manager.find_latest()
        assert latest["day"] == 2

    @pytest.mark.asyncio
    async def test_find_latest_none(self, manager):
        assert await manager.find_latest() is None

    @pytest.mark.asyncio
    async def test_find_latest_by_timeline(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        await manager.save(day=1, timeline="A", agents=agents, daily_history=[])
        await manager.save(day=1, timeline="B", agents=agents, daily_history=[])
        await manager.save(day=2, timeline="A", agents=agents, daily_history=[])
        latest_a = await manager.find_latest(timeline="A")
        latest_b = await manager.find_latest(timeline="B")
        assert latest_a["day"] == 2
        assert latest_b["day"] == 1

    @pytest.mark.asyncio
    async def test_list_checkpoints(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        await manager.save(day=1, timeline="A", agents=agents, daily_history=[])
        await manager.save(day=2, timeline="B", agents=agents, daily_history=[])
        items = await manager.list_checkpoints()
        assert len(items) == 2
        days = {item["day"] for item in items}
        timelines = {item["timeline"] for item in items}
        assert days == {1, 2}
        assert timelines == {"A", "B"}
        assert all("path" in item and "timestamp" in item and "agent_count" in item for item in items)

    @pytest.mark.asyncio
    async def test_list_checkpoints_filtered(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        await manager.save(day=1, timeline="A", agents=agents, daily_history=[])
        await manager.save(day=1, timeline="B", agents=agents, daily_history=[])
        items = await manager.list_checkpoints(timeline="A")
        assert len(items) == 1
        assert items[0]["timeline"] == "A"

    @pytest.mark.asyncio
    async def test_cleanup_removes_old(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        for day in range(1, 8):
            await manager.save(day=day, timeline="A", agents=agents, daily_history=[])
        removed = await manager.cleanup(keep_last=3)
        assert removed == 4
        remaining = sorted(p.name for p in manager.checkpoint_dir.glob("checkpoint_*.json"))
        assert len(remaining) == 3
        assert remaining[-1] == "checkpoint_A_0007.json"

    @pytest.mark.asyncio
    async def test_cleanup_keeps_all_when_small(self, manager):
        agents = [_StubAgent("a1", "n", 500.0)]
        for day in range(1, 4):
            await manager.save(day=day, timeline="A", agents=agents, daily_history=[])
        assert await manager.cleanup(keep_last=5) == 0
        assert len(list(manager.checkpoint_dir.glob("checkpoint_*.json"))) == 3

    @pytest.mark.asyncio
    async def test_cleanup_empty(self, manager):
        assert await manager.cleanup() == 0
