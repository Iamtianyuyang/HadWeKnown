"""AgentManager（backend/core/agent_manager.py）测试。"""

from __future__ import annotations

import pytest
import yaml

from backend.core.agent_manager import AgentManager
from backend.llm.base import BaseLLM, LLMResponse


class _StubLLM(BaseLLM):
    provider = "stub"

    async def acompletion(self, prompt: str, **kwargs) -> LLMResponse:
        return LLMResponse(content="ok", model="stub", provider="stub")


def _write_agent(dir_path, fname: str, cfg: dict) -> None:
    (dir_path / fname).write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")


@pytest.fixture
def agents_dir(tmp_path):
    d = tmp_path / "agents"
    d.mkdir()
    return d


class TestAgentManager:
    def test_load_configs_empty(self, tmp_path):
        manager = AgentManager(tmp_path / "no_agents")
        assert manager.load_configs() == []

    def test_load_configs_missing_dir(self, tmp_path):
        manager = AgentManager(tmp_path / "missing")
        assert manager.load_configs() == []

    def test_load_configs_sorted(self, agents_dir):
        _write_agent(agents_dir, "agent_002_b.yaml", {"id": "b", "name": "B"})
        _write_agent(agents_dir, "agent_001_a.yaml", {"id": "a", "name": "A"})
        manager = AgentManager(agents_dir)
        configs = manager.load_configs()
        assert [c["id"] for c in configs] == ["a", "b"]

    def test_load_configs_skips_invalid(self, agents_dir):
        _write_agent(agents_dir, "agent_001_ok.yaml", {"id": "ok", "name": "OK"})
        (agents_dir / "agent_002_bad.yaml").write_text("not: [valid: yaml: :::", encoding="utf-8")
        (agents_dir / "agent_003_no_id.yaml").write_text("name: no-id\n", encoding="utf-8")
        manager = AgentManager(agents_dir)
        configs = manager.load_configs()
        assert len(configs) == 1
        assert configs[0]["id"] == "ok"

    def test_create_agents(self, agents_dir):
        _write_agent(
            agents_dir,
            "agent_001.yaml",
            {
                "id": "agent_001",
                "name": "小明",
                "profile": {"archetype": "diligent", "personality": {"anxiety": 0.4}},
                "data_pool": {"score": 500.0, "mood": 0.6, "study_hours": 8.0, "subjects": {"数学": 110}},
            },
        )
        manager = AgentManager(agents_dir)
        agents = manager.create_agents(llm=_StubLLM(), rng_seed=42)
        assert len(agents) == 1
        agent = agents[0]
        assert agent.id == "agent_001"
        assert agent.name == "小明"
        assert agent.profile["archetype"] == "diligent"
        assert agent.llm is not None
        assert manager.get_agents() == agents
        assert manager.get_agent("agent_001") is agent
        assert manager.get_agent("nonexistent") is None

    def test_create_agents_multiple_with_seeds(self, agents_dir):
        for i in range(3):
            _write_agent(
                agents_dir,
                f"agent_{i:03d}.yaml",
                {
                    "id": f"agent_{i}",
                    "name": f"学生{i}",
                    "profile": {"archetype": "diligent"},
                    "data_pool": {"score": 500.0, "mood": 0.5, "study_hours": 8.0},
                },
            )
        manager = AgentManager(agents_dir)
        agents = manager.create_agents(llm=_StubLLM(), rng_seed=42)
        assert len(agents) == 3
        # 不同 agent 使用不同 seed → 行为应有差异（rng 序列不同）
        assert agents[0]._rng.getstate() != agents[1]._rng.getstate()

    def test_create_agents_skips_broken(self, agents_dir):
        (agents_dir / "agent_001_broken.yaml").write_text("name: no-id\n", encoding="utf-8")
        _write_agent(
            agents_dir,
            "agent_002_ok.yaml",
            {"id": "agent_002", "name": "好学生", "profile": {}, "data_pool": {"score": 500.0, "mood": 0.5, "study_hours": 8.0}},
        )
        manager = AgentManager(agents_dir)
        agents = manager.create_agents(llm=_StubLLM())
        assert len(agents) == 1
        assert agents[0].id == "agent_002"
