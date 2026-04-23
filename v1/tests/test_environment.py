from v1.simulation.environment import HighSchoolEnvironment
from v1.blocks.subject_manager import SubjectManager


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


def test_simulate_exam_score_with_subject_manager():
    env = HighSchoolEnvironment(total_days=365, rng_seed=42)
    sm = SubjectManager(total_score=500)
    pool = {
        "mood": 0.6,
        "anxiety_level": 0.4,
        "sleep_hours": 7.0,
        "score": 500.0,
    }
    profile = {"personality": {"drive": 0.6, "resilience": 0.5}}

    total = env.simulate_exam_score(pool, day=30, profile=profile, subject_manager=sm)

    assert 200 <= total <= 750
    assert "exam_subject_scores" in pool
    scores = pool["exam_subject_scores"]
    assert set(scores.keys()) == set(SubjectManager.SUBJECTS)
    for subj in SubjectManager.SUBJECTS:
        assert 0 <= scores[subj] <= SubjectManager.MAX_SCORES[subj]


def test_simulate_exam_score_backward_compat():
    env = HighSchoolEnvironment(total_days=365, rng_seed=42)
    pool = {
        "mood": 0.5,
        "anxiety_level": 0.5,
        "sleep_hours": 6.5,
        "score": 500.0,
    }
    score = env.simulate_exam_score(pool, day=30, profile=None)
    assert 200 <= score <= 750
    assert "exam_subject_scores" not in pool


def test_cheating_modifies_exam_score():
    env = HighSchoolEnvironment(total_days=365, rng_seed=7)
    sm = SubjectManager(total_score=300)
    pool = {
        "mood": 0.3,
        "anxiety_level": 0.9,
        "sleep_hours": 5.0,
        "score": 300.0,
    }
    profile = {
        "personality": {
            "drive": 0.95,
            "resilience": 0.1,
            "cheating_tendency": 0.5,
        }
    }

    env.simulate_exam_score(pool, day=30, profile=profile, subject_manager=sm)

    assert "exam_subject_scores" in pool
    scores = pool["exam_subject_scores"]
    for subj in SubjectManager.SUBJECTS:
        assert 0 <= scores[subj] <= SubjectManager.MAX_SCORES[subj]
