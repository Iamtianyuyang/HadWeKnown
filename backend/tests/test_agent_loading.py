"""Agent 加载与构建（simulation_service.load_agents / _build_agents）测试。

原 AgentManager（backend/core/agent_manager.py）为死代码（生产路径
使用 simulation_service._build_agents），其测试迁移至此覆盖生产实现。
"""

from __future__ import annotations

import pytest
import yaml

from backend.services.simulation_service import SimulationService

MINIMAL_CFG = {
    "llm_request": {
        "request_type": "rule_based",
        "api_key": "",
        "base_url": "http://test.local/v1",
        "model": "test-model",
    },
    "run": {"start_day": 0, "end_day": 5, "rewind_day": 0},
}


def _write_agent(dir_path, fname: str, cfg: dict) -> None:
    (dir_path / fname).write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")


def _make_service(tmp_path) -> SimulationService:
    config_dir = tmp_path / "config"
    agents_dir = config_dir / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "simulation.yaml").write_text(
        yaml.safe_dump(MINIMAL_CFG, allow_unicode=True), encoding="utf-8"
    )
    output_dir = tmp_path / "output"
    output_dir.mkdir(exist_ok=True)
    return SimulationService(config_dir=config_dir, output_dir=output_dir)


class TestLoadAgents:
    def test_load_empty_dir(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.load_agents(tmp_path / "config" / "agents") == []

    def test_load_missing_dir(self, tmp_path):
        svc = _make_service(tmp_path)
        assert svc.load_agents(tmp_path / "nope") == []

    def test_load_skips_non_agent_files(self, tmp_path):
        svc = _make_service(tmp_path)
        agents_dir = tmp_path / "config" / "agents"
        _write_agent(agents_dir, "agent_001.yaml", {"id": "agent_001", "name": "A"})
        (agents_dir / "README.md").write_text("not an agent", encoding="utf-8")
        (agents_dir / "other.yaml").write_text("x: 1\n", encoding="utf-8")
        configs = svc.load_agents(agents_dir)
        assert len(configs) == 1
        assert configs[0]["id"] == "agent_001"


class TestBuildAgents:
    def _agent_cfg(self, agent_id: str, name: str) -> dict:
        return {
            "id": agent_id,
            "name": name,
            "profile": {"archetype": "diligent", "personality": {"anxiety": 0.4}},
            "data_pool": {"score": 500.0, "mood": 0.6, "study_hours": 8.0, "subjects": {"数学": 110}},
        }

    def test_build_single_agent(self, tmp_path):
        svc = _make_service(tmp_path)
        _write_agent(tmp_path / "config" / "agents", "agent_001.yaml", self._agent_cfg("agent_001", "小明"))
        agents = svc._build_agents(MINIMAL_CFG, rng_seed=42)
        assert len(agents) == 1
        agent = agents[0]
        assert agent.id == "agent_001"
        assert agent.name == "小明"
        assert agent.profile["archetype"] == "diligent"
        assert agent.llm is not None
        assert svc.llm is agent.llm

    def test_build_multiple_with_seeds(self, tmp_path):
        svc = _make_service(tmp_path)
        agents_dir = tmp_path / "config" / "agents"
        for i in range(3):
            _write_agent(agents_dir, f"agent_{i:03d}.yaml", self._agent_cfg(f"agent_{i}", f"学生{i}"))
        agents = svc._build_agents(MINIMAL_CFG, rng_seed=42)
        assert len(agents) == 3
        # 不同 agent 使用不同 seed → rng 序列不同
        assert agents[0]._rng.getstate() != agents[1]._rng.getstate()

    def test_build_fails_fast_on_broken(self, tmp_path):
        """缺失 id 的配置直接抛 KeyError（快速失败，避免静默跳过掩盖配置错误）。"""
        svc = _make_service(tmp_path)
        agents_dir = tmp_path / "config" / "agents"
        (agents_dir / "agent_001_broken.yaml").write_text("name: no-id\n", encoding="utf-8")
        with pytest.raises(KeyError):
            svc._build_agents(MINIMAL_CFG, rng_seed=42)

    def test_build_uses_rule_based_llm(self, tmp_path):
        svc = _make_service(tmp_path)
        _write_agent(tmp_path / "config" / "agents", "agent_001.yaml", self._agent_cfg("agent_001", "小明"))
        agents = svc._build_agents(MINIMAL_CFG, rng_seed=42)
        from v1.simulation.llm import RuleBasedLLM
        assert isinstance(agents[0].llm, RuleBasedLLM)
