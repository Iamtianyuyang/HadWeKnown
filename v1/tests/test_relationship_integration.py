"""关系系统集成测试（引擎 enable_relationships）。"""

from __future__ import annotations

import asyncio
import json
import random
from pathlib import Path

import pytest

from v1.simulation.engine import SimulationEngine
from v1.simulation.environment import SimulationEnvironment
from v1.simulation.event_bus import EventBus
from v1.simulation.random_events import RandomEventPool
from v1.simulation.relationship import initialize_relationships
from v1.simulation.run import _build_agents, _build_llm, _load_simulation_config, _resolve_run_params
from v1.scenarios.config import ScenarioConfig

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


def _setup(rng_seed: int = 42, end_day: int = 0):
    random.seed(rng_seed)
    cfg = _load_simulation_config(CONFIG_DIR)
    params = _resolve_run_params(
        cfg, steps=None, start_date=None, start_day=0, end_day=end_day, rewind_day=0,
        request_interval_seconds=0.0, rng_seed=rng_seed,
    )
    scfg = ScenarioConfig.build_default()
    llm = _build_llm(cfg, scenario_config=scfg)
    agents = _build_agents(
        CONFIG_DIR, llm, params["rng_seed"],
        score_model=cfg.get("score_model", {}), scenario_config=scfg,
    )
    env = SimulationEnvironment(
        total_days=max(scfg.time.total_days, params["end_day"] + 1),
        start_date=params["start_date"], rng_seed=params["rng_seed"],
        environment_tuning=cfg.get("environment_tuning", {}) or {},
        score_model=cfg.get("score_model", {}) or {},
        random_event_pool=RandomEventPool(), config=scfg,
    )
    return cfg, params, scfg, agents, env


class TestInitializeRelationships:
    def test_single_agent_no_crash(self):
        """单 agent 时初始化不应崩溃（边界：randint 空范围）。"""
        cfg, params, scfg, agents, _ = _setup()
        managers = initialize_relationships(agents[:1], rng_seed=42)
        assert len(managers) == 1
        assert managers[agents[0].id].relationships == {}

    def test_multi_agent_network(self):
        cfg, params, scfg, agents, _ = _setup()
        managers = initialize_relationships(agents, rng_seed=42)
        assert len(managers) == len(agents)
        # 每个 agent 至少有 3 个核心关系（反向注册可能使其超过 5）
        counts = [len(m.relationships) for m in managers.values()]
        assert all(c >= 3 for c in counts)
        assert all(c <= len(agents) - 1 for c in counts)
        # 双向性：A 认识 B 时 B 也认识 A
        my_id = agents[0].id
        a = managers[my_id]
        for other_id in a.relationships:
            assert my_id in managers[other_id].relationships

    def test_deterministic(self):
        cfg, params, scfg, agents, _ = _setup()
        m1 = initialize_relationships(agents, rng_seed=7)
        m2 = initialize_relationships(agents, rng_seed=7)
        v1 = {aid: {k: r.value for k, r in m.relationships.items()} for aid, m in m1.items()}
        v2 = {aid: {k: r.value for k, r in m.relationships.items()} for aid, m in m2.items()}
        assert v1 == v2


class TestEngineRelationships:
    @pytest.mark.asyncio
    async def test_enable_injects_managers(self):
        cfg, params, scfg, agents, env = _setup()
        engine = SimulationEngine(env=env, event_bus=EventBus(), rng_seed=42)
        await engine.run_timeline(
            agents, timeline="A", start_day=0, end_day=0,
            llm_max_concurrency=4, rewind_day=0, enable_relationships=True,
        )
        assert all(a.relationship_manager is not None for a in agents)
        # 互动后关系值有历史记录
        any_history = any(
            rel.history for a in agents
            for rel in (a.relationship_manager.relationships.values() if a.relationship_manager else [])
        )
        assert any_history or env.peer_interaction_probability == 0.0

    @pytest.mark.asyncio
    async def test_disabled_keeps_none(self):
        cfg, params, scfg, agents, env = _setup()
        engine = SimulationEngine(env=env, event_bus=EventBus(), rng_seed=42)
        await engine.run_timeline(
            agents, timeline="A", start_day=0, end_day=0,
            llm_max_concurrency=4, rewind_day=0, enable_relationships=False,
        )
        assert all(a.relationship_manager is None for a in agents)

    @pytest.mark.asyncio
    async def test_relationship_data_shape(self):
        """关系数据可序列化为前端格式（source/target/type/strength）。"""
        cfg, params, scfg, agents, env = _setup()
        engine = SimulationEngine(env=env, event_bus=EventBus(), rng_seed=42)
        await engine.run_timeline(
            agents, timeline="A", start_day=0, end_day=1,
            llm_max_concurrency=4, rewind_day=0, enable_relationships=True,
        )
        rows = []
        seen = set()
        for a in agents:
            rm = a.relationship_manager
            if rm is None:
                continue
            for rel in rm.relationships.values():
                key = tuple(sorted((a.id, rel.agent_id)))
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    "source_id": a.id,
                    "target_id": rel.agent_id,
                    "type": rel.relation_type.value,
                    "strength": round(rel.value, 3),
                })
        assert rows, "应有关系数据"
        assert all(r["type"] in {"friend", "rival", "crush", "deskmate", "neutral"} for r in rows)
        assert all(-1.0 <= r["strength"] <= 1.0 for r in rows)
        json.dumps(rows, ensure_ascii=False)  # 可序列化
