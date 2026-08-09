"""SimulationEnvironment 用 ScenarioConfig 的端到端验证。"""

import asyncio

import pytest

from v1.agents.student_agent import StudentAgent
from v1.scenarios.config import ScenarioConfig
from v1.scenarios.gaokao_config import GaokaoConfig
from v1.simulation.environment import SimulationEnvironment, HighSchoolEnvironment
from v1.simulation.llm import RuleBasedLLM


def test_simulation_environment_default_uses_gaokao():
    env = SimulationEnvironment()
    assert env.config.scenario_id == "gaokao"
    assert env.total_days == 365


def test_simulation_environment_with_gaokao_config():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg)
    assert env.config.scenario_id == "gaokao"


def test_simulation_environment_with_startup_config():
    from v1.scenarios.config import load_scenario
    cfg = load_scenario("startup")
    env = SimulationEnvironment(config=cfg)
    assert env.config.scenario_id == "startup"
    assert env.total_days == 365
    # startup has no monthly holidays
    assert env.config.time.holiday_starts == []


def test_simulation_environment_day_30_has_monthly_exam():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    ctx = asyncio.run(env.get_context(
        "test", day=30,
        agent_pool={"anxiety_level": 0.5, "mood": 0.5, "sleep_hours": 6.5, "fatigue": 0.3},
        profile={"personality": {"social": 0.5}},
    ))
    assert "月考#1" in ctx


def test_simulation_environment_day_365_has_final_milestone():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    ctx = asyncio.run(env.get_context(
        "test", day=365,
        agent_pool={"anxiety_level": 0.5, "mood": 0.5, "sleep_hours": 6.5, "fatigue": 0.3},
        profile={"personality": {"social": 0.5}},
    ))
    assert cfg.milestones.final_milestone_label in ctx


def test_simulation_environment_day_narrative_format_applied():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    ctx = asyncio.run(env.get_context("test", day=0))
    # day_narrative_format = "高三第{day}天" -> day=1 -> "高三第1天"
    assert "高三第1天" in ctx


def test_simulation_environment_days_until_target_in_context():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    ctx = asyncio.run(env.get_context("test", day=0))
    # days_until_label = "距离高考还有{N}天" with N=365
    assert "距离高考还有365天" in ctx


def test_simulation_environment_get_exam_label_uses_config():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg)
    assert env.get_exam_label(30) == "月考#1"
    assert env.get_exam_label(365) == "高考"
    assert env.get_exam_label(100) is None


def test_simulation_environment_simulate_exam_score_uses_config_subjects():
    cfg = GaokaoConfig.build()
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    from v1.blocks.subject_manager import SubjectManager
    sm = SubjectManager(total_score=500, config=cfg)
    pool = {"mood": 0.6, "anxiety_level": 0.4, "sleep_hours": 7.0, "score": 500.0}
    profile = {"personality": {"drive": 0.6, "resilience": 0.5}}
    total = env.simulate_exam_score(pool, day=30, profile=profile, subject_manager=sm)
    assert 200 <= total <= 750
    assert "exam_subject_scores" in pool
    # Subjects should match config
    assert set(pool["exam_subject_scores"].keys()) == set(cfg.get_subject_names())


def test_high_school_environment_alias_works():
    """Backward-compat: HighSchoolEnvironment is an alias for SimulationEnvironment."""
    env = HighSchoolEnvironment()
    assert isinstance(env, SimulationEnvironment)
    assert env.config.scenario_id == "gaokao"


def test_simulation_environment_startup_runs_5_days():
    """End-to-end: run startup scenario for 5 days with 1 agent."""
    from v1.scenarios.config import load_scenario
    cfg = load_scenario("startup")
    env = SimulationEnvironment(config=cfg, rng_seed=42)
    llm = RuleBasedLLM()
    agent = StudentAgent(
        agent_id="test_001", name="测试",
        profile={
            "name": "测试",
            "background": "测试背景",
            "goal": "测试目标",
            "core_conflict": "测试冲突",
            "personality": {"anxiety": 0.5, "social": 0.5, "discipline": 0.5, "resilience": 0.5},
        },
        data_pool={"score": 500, "mood": 0.6, "study_hours": 8, "day": 0, "future_memory": "", "subjects": {}},
        llm=llm, config=cfg,
    )

    async def run_5_days():
        for day in range(5):
            ctx = await env.get_context(
                agent.id, day=day,
                agent_pool=agent.custom_data_pool, profile=agent.profile,
            )
            decision = await agent.run(ctx)
            env.advance()
        return agent.custom_data_pool

    final_pool = asyncio.run(run_5_days())
    assert final_pool["day"] == 5
    assert 200 <= final_pool["score"] <= 750
    # Subjects should be startup's, not gaokao's
    assert "technical_skill" in final_pool["subjects"]
