from __future__ import annotations

import random
from dataclasses import dataclass, asdict
from statistics import mean, pstdev


@dataclass
class SubjectState:
    score: float
    max_score: float
    ability: float
    is_weak: bool = False
    daily_delta: float = 0.0


class SubjectManager:

    SUBJECTS = ["chinese", "math", "english", "physics", "chemistry", "biology"]
    MAX_SCORES = {
        "chinese": 150, "math": 150, "english": 150,
        "physics": 100, "chemistry": 100, "biology": 100,
    }
    GROWTH_RATES = {
        "chinese": 0.6, "math": 1.0, "english": 0.7,
        "physics": 0.85, "chemistry": 0.8, "biology": 0.9,
    }
    MATTHEW_EFFECT = {
        "chinese": 0.3, "math": 0.8, "english": 0.4,
        "physics": 0.6, "chemistry": 0.5, "biology": 0.4,
    }
    SUBJECT_HIGH_EFFICIENCY = {
        "chinese": ["阅读", "作文", "古诗文", "文言文", "素材", "赏析"],
        "math": ["推导", "证明", "归纳", "变式", "举一反三", "错题", "复盘"],
        "english": ["听力", "阅读理解", "完形", "作文模板", "词汇", "语法"],
        "physics": ["受力分析", "模型", "推导", "实验", "公式", "电磁"],
        "chemistry": ["方程式", "实验", "推断", "有机", "离子", "摩尔"],
        "biology": ["背诵", "记忆", "知识点", "遗传", "实验", "细胞"],
    }
    MEDIUM_EFFICIENCY = ["刷题", "做题", "练习", "看书", "学习", "自习", "复习"]
    LOW_EFFICIENCY = ["发呆", "走神", "睡觉", "小说", "漫画", "游戏", "视频", "追剧"]
    NEGATIVE = ["盲刷", "摆烂", "拖延", "随机", "放弃", "崩溃"]

    def __init__(
        self,
        initial_scores: dict[str, float] | None = None,
        total_score: float | None = None,
        score_model: dict | None = None,
    ) -> None:
        sm = score_model or {}
        self._score_min = float(sm.get("score_min", 200.0))
        self._score_max = float(sm.get("score_max", 750.0))
        self.subjects: dict[str, SubjectState] = {}
        if initial_scores is not None:
            for name in self.SUBJECTS:
                sc = initial_scores.get(name, 0.0)
                mx = self.MAX_SCORES[name]
                ability = min(1.0, sc / (mx * 0.9)) if sc > 0 else 0.1
                self.subjects[name] = SubjectState(score=sc, max_score=mx, ability=ability)
        elif total_score is not None:
            avg_rate = total_score / 750.0
            for name in self.SUBJECTS:
                mx = self.MAX_SCORES[name]
                sc = avg_rate * mx
                ability = min(1.0, sc / (mx * 0.9))
                self.subjects[name] = SubjectState(score=sc, max_score=mx, ability=ability)
        self._clamp_total_score()
        self._update_weak_labels()

    def total_score(self) -> float:
        return sum(s.score for s in self.subjects.values())

    def _clamp_total_score(self) -> None:
        total = self.total_score()
        if not self.subjects:
            return
        if self._score_min <= total <= self._score_max:
            return

        target = self._score_min if total < self._score_min else self._score_max
        if total <= 0:
            max_total = sum(s.max_score for s in self.subjects.values())
            if max_total <= 0:
                return
            for s in self.subjects.values():
                s.score = target * (s.max_score / max_total)
            return

        scale = target / total
        for s in self.subjects.values():
            s.score = max(0.0, min(s.max_score, s.score * scale))

        adjusted_total = self.total_score()
        if adjusted_total <= 0:
            return
        if abs(adjusted_total - target) < 0.01:
            return

        remainder = target - adjusted_total
        ordered = sorted(
            self.subjects.values(),
            key=lambda subject: subject.max_score - subject.score,
            reverse=remainder > 0,
        )
        for subject in ordered:
            if abs(remainder) < 0.01:
                break
            if remainder > 0:
                headroom = subject.max_score - subject.score
                if headroom <= 0:
                    continue
                delta = min(headroom, remainder)
                subject.score += delta
                remainder -= delta
            else:
                reducible = subject.score
                if reducible <= 0:
                    continue
                delta = min(reducible, -remainder)
                subject.score -= delta
                remainder += delta

    def get_weak_subjects(self) -> list[str]:
        return [name for name, s in self.subjects.items() if s.is_weak]

    def score_rates(self) -> dict[str, float]:
        return {name: s.score / s.max_score for name, s in self.subjects.items()}

    def imbalance_penalty(self) -> float:
        rates = list(self.score_rates().values())
        return pstdev(rates) * 30 if len(rates) > 1 else 0.0

    def _update_weak_labels(self) -> None:
        rates = self.score_rates()
        if not rates:
            return
        avg = mean(rates.values())
        for name, s in self.subjects.items():
            s.is_weak = rates[name] < avg - 0.15

    def method_factor(self, subject: str, decision: str) -> float:
        score = 0.5
        high_words = self.SUBJECT_HIGH_EFFICIENCY.get(subject, [])
        score += sum(0.08 for w in high_words if w in decision)
        has_high = any(w in decision for w in high_words)
        if not has_high and any(w in decision for w in self.MEDIUM_EFFICIENCY):
            score += 0.03
        score -= sum(0.12 for w in self.LOW_EFFICIENCY if w in decision)
        score -= sum(0.15 for w in self.NEGATIVE if w in decision)
        return max(0.1, min(1.2, score))

    def daily_update(
        self,
        decision: str,
        mood: float,
        anxiety: float,
        sleep_hours: float,
        study_hours: float,
        score_model: dict | None = None,
        rng: random.Random | None = None,
        soft_state: dict | None = None,
    ) -> dict[str, float]:
        if rng is None:
            rng = random.Random()
        sm = score_model or {}
        anxiety_penalty_scale = float(sm.get("anxiety_penalty_scale", 0.7))
        mood_weight = float(sm.get("mood_weight", 0.6))
        method_weight = float(sm.get("method_weight", 0.4))
        daily_gain = float(sm.get("daily_gain_scale", 0.08))
        noise_sigma = float(sm.get("daily_noise_sigma", 0.5))

        state = soft_state or {}
        motivation = float(state.get("motivation", 0.6))
        confidence = float(state.get("confidence", 0.55))
        fatigue = float(state.get("fatigue", 0.35))
        discipline = float(state.get("discipline_risk", 0.3))
        teacher_trust = float(state.get("teacher_trust", 0.5))
        strategy_clarity = float(state.get("strategy_clarity", 0.5))

        imb = self.imbalance_penalty()
        deltas: dict[str, float] = {}

        for name in self.SUBJECTS:
            s = self.subjects[name]
            mf = self.method_factor(name, decision)

            # Ceiling factor: 边际递减，避免负值
            score_ratio = s.score / s.max_score
            ceiling_factor = max(0.15, 1.0 - score_ratio * 0.8)

            # 马太效应: 非线性，高能力者优势更大
            matthew = 1.0 + self.MATTHEW_EFFECT[name] * max(0, s.ability - 0.5) ** 1.3

            # 焦虑效应: 倒U型，适度焦虑提升专注力
            optimal_anxiety = 0.45
            anxiety_distance = abs(anxiety - optimal_anxiety)
            anxiety_effect = 1.0 - anxiety_distance * 0.6
            if anxiety > 0.7:
                anxiety_effect -= (anxiety - 0.7) * anxiety_penalty_scale * (1.5 if s.is_weak else 1.0)
            anxiety_factor = max(0.4, anxiety_effect)

            # 情绪因子: 弱科需要更高情绪才能有效学习
            if not s.is_weak and mood > 0.6:
                mood_factor = mood * 1.15
            else:
                mood_factor = mood * 0.95 + 0.05

            # 睡眠因子: 非线性，严重不足惩罚更大
            if sleep_hours < 5.0:
                sleep_factor = 0.6
            elif sleep_hours < 6.0:
                sleep_factor = 0.8
            elif sleep_hours < 7.0:
                sleep_factor = 0.95
            elif sleep_hours < 8.0:
                sleep_factor = 1.05
            else:
                sleep_factor = 1.1

            # 学习时长: 边际递减效应
            effective_hours = study_hours ** 0.85

            # 疲劳惩罚: 高疲劳降低学习效率
            fatigue_penalty = 1.0 - fatigue * 0.3

            # 动机加成: 高动机提升学习效果
            motivation_bonus = 1.0 + (motivation - 0.5) * 0.3

            # 自律加成: 低自律风险=高自律
            discipline_bonus = 1.0 + (1.0 - discipline) * 0.15

            # 策略清晰度: 明确的学习策略提升效率
            strategy_bonus = 1.0 + strategy_clarity * 0.2

            # 信心加成: 适度信心提升学习效果
            confidence_bonus = 1.0 + (confidence - 0.5) * 0.2

            # 弱科额外投入: 弱科需要更多关注
            weak_bonus = 1.15 if s.is_weak and "弱科" in decision else 1.0

            base = (
                (mood_factor * mood_weight + mf * method_weight)
                * effective_hours
                * daily_gain
                * sleep_factor
                * ceiling_factor
                * self.GROWTH_RATES[name]
                * matthew
                * anxiety_factor
                * fatigue_penalty
                * motivation_bonus
                * discipline_bonus
                * strategy_bonus
                * confidence_bonus
                * weak_bonus
                / 6
                - imb / 6
            )
            noise = rng.gauss(0, noise_sigma)
            delta = base + noise
            s.score = max(0.0, min(s.max_score, s.score + delta))
            s.daily_delta = delta
            s.ability = min(1.0, s.ability + 0.001 * abs(delta) * self.GROWTH_RATES[name])
            deltas[name] = round(delta, 4)

        self._clamp_total_score()
        self._update_weak_labels()
        return deltas

    def to_dict(self) -> dict:
        return {name: asdict(s) for name, s in self.subjects.items()}

    @classmethod
    def from_dict(cls, data: dict) -> SubjectManager:
        mgr = cls.__new__(cls)
        mgr._score_min = 200.0
        mgr._score_max = 750.0
        mgr.subjects = {}
        for name in cls.SUBJECTS:
            d = data[name]
            mgr.subjects[name] = SubjectState(**d)
        mgr._clamp_total_score()
        mgr._update_weak_labels()
        return mgr
