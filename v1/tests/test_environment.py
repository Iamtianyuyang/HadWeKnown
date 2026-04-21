from v1.simulation.environment import HighSchoolEnvironment


def test_environment_events_and_day_advance(asyncio_run):
    env = HighSchoolEnvironment(total_days=365, rng_seed=1)

    ctx_day_30 = asyncio_run(env.get_context("agent_001", day=30))
    assert "月考#1" in ctx_day_30

    ctx_day_181 = asyncio_run(env.get_context("agent_001", day=180))
    assert "第二学期开始" in ctx_day_181

    pool = {"mood": 0.5, "study_hours": 8}
    env.apply_rest_effects(pool, day=6, profile={"personality": {"social": 0.8, "anxiety": 0.6}})
    assert pool["mood"] > 0.5

    env.advance()
    assert env.current_day == 1
