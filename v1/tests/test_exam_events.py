from v1.blocks.exam_events import ExamEvents, CheatingResult, SuperPerformanceResult


def _high_anxiety_low_score_profile():
    return {
        "personality": {
            "drive": 0.8,
            "anxiety": 0.8,
            "resilience": 0.2,
            "cheating_tendency": 0.1,
        },
    }


def _high_anxiety_low_score_pool():
    return {
        "anxiety_level": 0.8,
        "score": 350,
        "mood": 0.4,
        "sleep_hours": 5.5,
        "study_hours": 8.0,
    }


def _good_student_profile():
    return {
        "personality": {
            "drive": 0.3,
            "anxiety": 0.3,
            "resilience": 0.8,
            "cheating_tendency": 0.0,
        },
    }


def _good_student_pool():
    return {
        "anxiety_level": 0.3,
        "score": 650,
        "mood": 0.7,
        "sleep_hours": 7.0,
        "study_hours": 10.0,
    }


def test_probability_ordering():
    ee = ExamEvents(rng_seed=42)
    probs = ee.cheating_probability(
        _high_anxiety_low_score_profile(),
        _high_anxiety_low_score_pool(),
        "月考",
    )
    assert probs["peek"] >= probs["note_pass"]
    assert probs["note_pass"] >= probs["phone_search"]
    assert probs["phone_search"] >= probs["leaked_paper"]


def test_gaokao_reduction():
    ee = ExamEvents(rng_seed=42)
    profile = _high_anxiety_low_score_profile()
    pool = _high_anxiety_low_score_pool()
    regular = ee.cheating_probability(profile, pool, "月考")
    gaokao = ee.cheating_probability(profile, pool, "高考")
    assert gaokao["peek"] < regular["peek"]
    assert gaokao["note_pass"] < regular["note_pass"]
    assert gaokao["phone_search"] < regular["phone_search"]


def test_low_prob_for_good_students():
    ee = ExamEvents(rng_seed=42)
    probs = ee.cheating_probability(
        _good_student_profile(),
        _good_student_pool(),
        "月考",
    )
    for p in probs.values():
        assert p < 0.15


def test_no_cheat_when_low_prob():
    ee = ExamEvents(rng_seed=123)
    result = ee.check_cheating(
        _good_student_profile(),
        _good_student_pool(),
        "月考",
        "math",
    )
    assert result.cheat_type is None
    assert result.score_bonus == 0.0
    assert result.was_caught is False


def test_cheating_can_trigger():
    triggered = False
    for seed in range(200):
        ee = ExamEvents(rng_seed=seed)
        result = ee.check_cheating(
            _high_anxiety_low_score_profile(),
            _high_anxiety_low_score_pool(),
            "期末",
            "math",
        )
        if result.cheat_type is not None:
            triggered = True
            assert result.score_bonus > 0
            assert result.subject == "math"
            break
    assert triggered, "Cheating should trigger for high-anxiety low-score student"


def test_caught_has_consequences():
    for seed in range(500):
        ee = ExamEvents(rng_seed=seed)
        result = ee.check_cheating(
            _high_anxiety_low_score_profile(),
            _high_anxiety_low_score_pool(),
            "期末",
            "math",
        )
        if result.cheat_type is not None and result.was_caught:
            assert result.consequences["penalty"] is not None
            assert result.consequences["mood_delta"] < 0
            assert result.consequences["anxiety_delta"] > 0

            pool = _high_anxiety_low_score_pool()
            profile = _high_anxiety_low_score_profile()
            old_mood = pool["mood"]
            old_anxiety = pool["anxiety_level"]
            ee.apply_consequences(pool, result, profile)
            assert pool["mood"] < old_mood
            assert pool["anxiety_level"] > old_anxiety
            return

    assert False, "Should find at least one caught case in 500 seeds"


def test_super_performance_rare():
    count = 0
    total = 5000
    for seed in range(total):
        ee = ExamEvents(rng_seed=seed)
        result = ee.check_super_performance(
            _good_student_profile(),
            _good_student_pool(),
            "math",
        )
        if result is not None:
            count += 1
    assert count / total < 0.1, f"Super performance too common: {count/total}"


def test_anxiety_volatility():
    ee = ExamEvents(rng_seed=42)
    volatility = ee.compute_anxiety_volatility(0.7, [0.5, 0.6, 0.5, 0.4, 0.6, 0.5, 0.5])
    assert abs(volatility - 0.1857) < 0.01
