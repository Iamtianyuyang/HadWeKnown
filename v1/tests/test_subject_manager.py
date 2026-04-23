from v1.blocks.subject_manager import SubjectManager, SubjectState


def test_subject_manager_init_from_scores():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    assert mgr.total_score() == 620
    assert abs(mgr.subjects["chinese"].ability - 115 / (150 * 0.9)) < 0.01
    assert mgr.subjects["math"].max_score == 150
    assert mgr.subjects["physics"].max_score == 100


def test_subject_manager_default_initialization():
    mgr = SubjectManager(total_score=500)
    assert mgr.total_score() == 500
    for s in SubjectManager.SUBJECTS:
        assert s in mgr.subjects


import random


def test_daily_update_produces_per_subject_deltas():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    deltas = mgr.daily_update(
        decision="复盘数学错题，做了三道变式题",
        mood=0.6, anxiety=0.5, sleep_hours=7.0, study_hours=8, rng=random.Random(42),
    )
    assert set(deltas.keys()) == set(SubjectManager.SUBJECTS)
    assert mgr.total_score() != 620
    assert mgr.subjects["math"].daily_delta != 0


def test_imbalance_penalty_for_uneven_scores():
    initial = {"chinese": 130, "math": 140, "english": 120,
               "physics": 90, "chemistry": 88, "biology": 20}
    mgr = SubjectManager(initial_scores=initial)
    assert mgr.imbalance_penalty() > 0
    assert "biology" in mgr.get_weak_subjects()


def test_weak_subject_anxiety_amplified():
    initial = {"chinese": 90, "math": 140, "english": 120,
               "physics": 85, "chemistry": 80, "biology": 20}
    mgr = SubjectManager(initial_scores=initial)
    mgr.daily_update("发呆走神", mood=0.3, anxiety=0.8,
                     sleep_hours=5.0, study_hours=4, rng=random.Random(42))
    assert mgr.subjects["biology"].is_weak


def test_subject_manager_serialization_roundtrip():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    mgr.daily_update("刷数学题", mood=0.6, anxiety=0.5,
                     sleep_hours=7.0, study_hours=8, rng=random.Random(1))
    data = mgr.to_dict()
    restored = SubjectManager.from_dict(data)
    assert abs(restored.total_score() - mgr.total_score()) < 0.01
    for name in SubjectManager.SUBJECTS:
        assert abs(restored.subjects[name].score - mgr.subjects[name].score) < 0.01
        assert restored.subjects[name].is_weak == mgr.subjects[name].is_weak
