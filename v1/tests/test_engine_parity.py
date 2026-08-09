"""引擎行为等价测试 — SimulationEngine vs 重构前 CLI 版 golden 数据。

golden 数据由重构前的 v1/simulation/run.py::_run_timeline 生成
（v1/tests/golden/engine_parity.json），覆盖：相同配置 + rng_seed 下
4 天的 daily 数值列必须逐行一致，防止引擎重构引入行为漂移。
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from v1.simulation.engine import SimulationEngine
from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.event_bus import EventBus
from v1.simulation.random_events import RandomEventPool
from v1.simulation.run import _build_agents, _build_llm, _load_simulation_config, _resolve_run_params
from v1.scenarios.config import ScenarioConfig

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"
GOLDEN_PATH = Path(__file__).resolve().parent / "golden" / "engine_parity.json"

# 对比的数值列（不含衍生字段 score_delta 与决策文本）
COMPARE_KEYS = [
    "day", "agent_id", "daily_score", "score", "mood", "anxiety_level",
    "sleep_hours", "study_hours", "exam_score", "had_future_memory",
]


@pytest.fixture(scope="module")
def golden():
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def engine_payload():
    # 与 golden 生成脚本一致：构造前固定全局 random 序列
    # （agents/env 构造与 random_events 均消费全局 random，seed 时机必须对齐）
    random.seed(42)
    cfg = _load_simulation_config(CONFIG_DIR)
    params = _resolve_run_params(
        cfg, steps=None, start_date=None, start_day=0, end_day=3, rewind_day=0,
        request_interval_seconds=0.0, rng_seed=42,
    )
    scfg = ScenarioConfig.build_default()
    llm = _build_llm(cfg, scenario_config=scfg)
    agents = _build_agents(
        CONFIG_DIR, llm, params["rng_seed"],
        score_model=cfg.get("score_model", {}), scenario_config=scfg,
    )
    env = HighSchoolEnvironment(
        total_days=max(scfg.time.total_days, params["end_day"] + 1),
        start_date=params["start_date"],
        rng_seed=params["rng_seed"],
        environment_tuning=cfg.get("environment_tuning", {}) or {},
        score_model=cfg.get("score_model", {}) or {},
        random_event_pool=RandomEventPool(),
        config=scfg,
    )
    import asyncio

    async def _run():
        engine = SimulationEngine(env=env, event_bus=EventBus(), rng_seed=params["rng_seed"])
        return await engine.run_timeline(
            agents,
            timeline="A",
            start_day=params["start_day"],
            end_day=params["end_day"],
            request_interval_seconds=0.0,
            llm_max_concurrency=4,
            rewind_day=params["rewind_day"],
        )

    return asyncio.run(_run())


class TestEngineParity:
    def test_golden_exists(self, golden):
        assert golden["daily"], "golden 数据为空，请重新生成"

    def test_daily_numeric_parity(self, golden, engine_payload):
        """daily 数值列必须与 golden 逐行一致（相同 seed 下行为等价）。"""
        golden_rows = [
            {k: r.get(k) for k in COMPARE_KEYS}
            for r in golden["daily"]
        ]
        engine_rows = [
            {k: r.get(k) for k in COMPARE_KEYS}
            for r in engine_payload["daily"]
        ]
        assert len(engine_rows) == len(golden_rows), (
            f"行数不一致: engine={len(engine_rows)} golden={len(golden_rows)}"
        )
        for i, (g, e) in enumerate(zip(golden_rows, engine_rows)):
            assert g == e, f"第 {i} 行数值不一致:\n  golden={g}\n  engine={e}"

    def test_daily_row_count(self, engine_payload):
        """20 agents × 4 天 = 80 行。"""
        assert len(engine_payload["daily"]) == 80

    def test_final_summary_shape(self, engine_payload):
        finals = engine_payload["final"]
        assert len(finals) == 20
        for f in finals:
            assert "agent_id" in f and "daily_score" in f and "avg_mood" in f
            assert "decision_day_rewind" in f

    def test_teacher_events_emitted(self, engine_payload):
        assert "teacher_events" in engine_payload


class TestEngineEvents:
    @pytest.mark.asyncio
    async def test_day_events_sequence(self):
        """事件序列: day_started -> agent_updated*N -> day_completed -> timeline_completed。"""
        from v1.simulation.event_bus import (
            AGENT_UPDATED, DAY_COMPLETED, DAY_STARTED, TIMELINE_COMPLETED,
        )

        cfg = _load_simulation_config(CONFIG_DIR)
        params = _resolve_run_params(
            cfg, steps=None, start_date=None, start_day=0, end_day=1, rewind_day=0,
            request_interval_seconds=0.0, rng_seed=7,
        )
        scfg = ScenarioConfig.build_default()
        llm = _build_llm(cfg, scenario_config=scfg)
        agents = _build_agents(
            CONFIG_DIR, llm, params["rng_seed"],
            score_model=cfg.get("score_model", {}), scenario_config=scfg,
        )
        env = HighSchoolEnvironment(
            total_days=max(scfg.time.total_days, params["end_day"] + 1),
            start_date=params["start_date"],
            rng_seed=params["rng_seed"],
            environment_tuning=cfg.get("environment_tuning", {}) or {},
            score_model=cfg.get("score_model", {}) or {},
            random_event_pool=RandomEventPool(),
            config=scfg,
        )

        bus = EventBus()
        sequence: list[str] = []
        updates: list[int] = []

        async def on_start(data):
            sequence.append(f"start:{data['day']}")

        async def on_updated(data):
            sequence.append(f"updated:{data['agent_id']}")
            updates.append(data["agents_done"])

        async def on_completed(data):
            sequence.append(f"completed:{data['day']}")

        async def on_timeline_done(data):
            sequence.append(f"timeline_done:{data['timeline']}")

        bus.on(DAY_STARTED, on_start)
        bus.on(AGENT_UPDATED, on_updated)
        bus.on(DAY_COMPLETED, on_completed)
        bus.on(TIMELINE_COMPLETED, on_timeline_done)

        engine = SimulationEngine(env=env, event_bus=bus, rng_seed=params["rng_seed"])
        await engine.run_timeline(
            agents, timeline="A",
            start_day=0, end_day=1,
            llm_max_concurrency=4, rewind_day=0,
        )

        assert sequence[0] == "start:0"
        assert sequence[-2] == "completed:1"
        assert sequence[-1] == "timeline_done:A"
        assert len(updates) == len(agents) * 2  # 每天每个 agent 一次

