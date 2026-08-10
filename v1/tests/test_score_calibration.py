"""分数模型校准测试 — 固化 R1 校准后的行为。

目标（防止回归到负漂移/无约束状态）：
- 均衡学生持续学习 30 天：总分必须显著上升（学习有正收益）
- 偏科学生持续学习 30 天：不暴跌（偏科受限但非惩罚性）
- 休息 30 天：基本持平（轻微退化，不涨分）
- 摆烂 30 天：明确退化
- 差状态（低情绪/高焦虑/缺觉）学习：收益低于正常状态
- 高分段学习：仍有正收益（ceiling 抑制但不归零）
"""

from __future__ import annotations

import random

from v1.blocks.decision_schema import ActionSpec, Decision
from v1.blocks.subject_manager import SubjectManager
from v1.scenarios.config import ScenarioConfig

BALANCED = {"chinese": 100, "math": 110, "english": 95, "physics": 80, "chemistry": 70, "biology": 45}
IMBALANCED = {"chinese": 130, "math": 140, "english": 120, "physics": 40, "chemistry": 35, "biology": 30}
HIGH_SCORE = {"chinese": 118, "math": 125, "english": 115, "physics": 94, "chemistry": 87, "biology": 81}

cfg = ScenarioConfig.build_default()

STUDY = Decision(narrative="n", primary_action=ActionSpec(type="study", method="review_errors", subject="math", duration_hours=2.0, intensity=0.8))
REST = Decision(narrative="n", primary_action=ActionSpec(type="rest", method="sleep", duration_hours=8.0, intensity=0.9))
NEGATIVE = Decision(narrative="n", primary_action=ActionSpec(type="negative", method="give_up", duration_hours=1.0, intensity=0.8))


def _run(decision, initial, days=30, seed=42, mood=0.6, anxiety=0.5, sleep=7.0, fatigue=0.35):
    rng = random.Random(seed)
    sm = SubjectManager(initial_scores=dict(initial), config=cfg)
    soft = {"motivation": 0.6, "confidence": 0.55, "fatigue": fatigue, "discipline_risk": 0.3,
            "teacher_trust": 0.5, "strategy_clarity": 0.5}
    start = sm.total_score()
    for _ in range(days):
        sm.daily_update(decision, mood=mood, anxiety=anxiety, sleep_hours=sleep, study_hours=8.0,
                        score_model={}, rng=rng, soft_state=soft)
    return round(sm.total_score() - start, 1)


class TestScoreCalibration:
    def test_study_gains(self):
        """均衡学生持续学习 30 天：总分显著上升。"""
        delta = _run(STUDY, BALANCED)
        assert delta > 10.0, f"学习 30 天应显著上升，实际 {delta}"

    def test_study_imbalanced_no_collapse(self):
        """偏科学生持续学习：不暴跌（偏科受限但非惩罚性）。"""
        delta = _run(STUDY, IMBALANCED)
        assert delta > 0.0, f"偏科学习不应负漂移，实际 {delta}"
        # 偏科者收益应低于均衡者（受限语义）
        balanced = _run(STUDY, BALANCED)
        assert delta < balanced, f"偏科收益应低于均衡，实际 {delta} vs {balanced}"

    def test_rest_no_gain(self):
        """休息 30 天：不涨分（可轻微退化）。"""
        delta = _run(REST, BALANCED)
        assert delta < 5.0, f"休息不应涨分，实际 {delta}"

    def test_negative_decays(self):
        """摆烂 30 天：明确退化。"""
        delta = _run(NEGATIVE, BALANCED)
        assert delta < -1.0, f"摆烂应退化，实际 {delta}"

    def test_bad_state_less_gain(self):
        """差状态学习收益低于正常状态。"""
        good = _run(STUDY, BALANCED, mood=0.7, sleep=7.5, fatigue=0.3)
        bad = _run(STUDY, BALANCED, mood=0.3, anxiety=0.8, sleep=5.0, fatigue=0.7)
        assert bad < good, f"差状态收益应更低，实际 {bad} vs {good}"

    def test_high_score_still_gains(self):
        """高分段学习仍有正收益（ceiling 抑制但不归零）。"""
        delta = _run(STUDY, HIGH_SCORE, days=30)
        assert delta > 5.0, f"高分段学习应有正收益，实际 {delta}"

    def test_weak_subject_catches_up(self):
        """弱科追赶：针对弱科学习时弱科增长快于强科。"""
        rng = random.Random(3)
        sm = SubjectManager(initial_scores=dict(BALANCED), config=cfg)
        soft = {"motivation": 0.6, "confidence": 0.55, "fatigue": 0.35, "discipline_risk": 0.3,
                "teacher_trust": 0.5, "strategy_clarity": 0.5}
        weak = sm.get_weak_subjects()[0]  # biology
        decision = Decision(narrative="n", primary_action=ActionSpec(
            type="study", method="targeted_practice", subject=weak, duration_hours=2.5, intensity=0.9))
        before = {k: v.score for k, v in sm.subjects.items()}
        for _ in range(30):
            sm.daily_update(decision, mood=0.6, anxiety=0.5, sleep_hours=7.0, study_hours=8.0,
                            score_model={}, rng=rng, soft_state=soft)
        weak_gain = sm.subjects[weak].score - before[weak]
        strong_gain = sm.subjects["math"].score - before["math"]
        assert weak_gain > strong_gain, f"弱科追赶应快于强科: {weak_gain} vs {strong_gain}"
