from __future__ import annotations

import random
from dataclasses import dataclass, asdict
from statistics import mean, pstdev
from typing import Any

from v1.blocks.decision_effects import score_method_factor
from v1.blocks.decision_schema import Decision
from v1.scenarios.config import ScenarioConfig, ScoreDimension


@dataclass
class SubjectState:
    score: float
    max_score: float
    ability: float
    is_weak: bool = False
    daily_delta: float = 0.0


class SubjectManager:
    """学科分数管理器。学科定义从 ScenarioConfig.subjects 读取，不再硬编码。"""

    # Backward-compat class constants: reflect default (gaokao) config.
    # For instance-specific subject list, use `mgr.subject_names`.
    SUBJECTS: list[str] = [d.name for d in ScenarioConfig.build_default().subjects]
    MAX_SCORES: dict[str, float] = {d.name: d.max_score for d in ScenarioConfig.build_default().subjects}
    GROWTH_RATES: dict[str, float] = {d.name: d.growth_rate for d in ScenarioConfig.build_default().subjects}
    MATTHEW_EFFECT: dict[str, float] = {d.name: d.matthew_effect for d in ScenarioConfig.build_default().subjects}

    def __init__(
        self,
        initial_scores: dict[str, float] | None = None,
        total_score: float | None = None,
        score_model: dict | None = None,
        config: ScenarioConfig | None = None,
    ) -> None:
        self._config = config or ScenarioConfig.build_default()
        self._subjects_cfg: list[ScoreDimension] = self._config.subjects
        sm = score_model or {}
        self._score_min = float(sm.get("score_min", 200.0))
        self._score_max = float(sm.get("score_max", 750.0))
        self.subjects: dict[str, SubjectState] = {}
        if initial_scores is not None:
            for dim in self._subjects_cfg:
                sc = initial_scores.get(dim.name, 0.0)
                mx = dim.max_score
                ability = min(1.0, sc / (mx * 0.9)) if sc > 0 else 0.1
                self.subjects[dim.name] = SubjectState(score=sc, max_score=mx, ability=ability)
        elif total_score is not None:
            avg_rate = total_score / sum(d.max_score for d in self._subjects_cfg)
            for dim in self._subjects_cfg:
                sc = avg_rate * dim.max_score
                ability = min(1.0, sc / (dim.max_score * 0.9))
                self.subjects[dim.name] = SubjectState(score=sc, max_score=dim.max_score, ability=ability)
        self._clamp_total_score()
        self._update_weak_labels()

    @property
    def subject_names(self) -> list[str]:
        return [d.name for d in self._subjects_cfg]

    def _dimension(self, name: str) -> ScoreDimension:
        for d in self._subjects_cfg:
            if d.name == name:
                return d
        raise KeyError(f"Subject '{name}' not in config")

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
        """偏科惩罚（按比例标准差衡量）。

        原实现 pstdev*30 过强：中等偏科(pstdev≈0.06)每科每天扣 ~0.3 分，
        完全吞掉学习增益导致分数系统负漂移。降权至 *8 后，
        惩罚量级与每日学习增益(0.05~0.15/科)可比，仍保留偏科约束力。
        """
        rates = list(self.score_rates().values())
        return pstdev(rates) * 8 if len(rates) > 1 else 0.0

    def _update_weak_labels(self) -> None:
        rates = self.score_rates()
        if not rates:
            return
        avg = mean(rates.values())
        for name, s in self.subjects.items():
            s.is_weak = rates[name] < avg - 0.15

    def method_factor(self, subject: str, decision: Decision | str) -> float:
        """Compute method factor in [0.1, 1.2] for a given subject.

        Structured decision path:
        - non-study action -> 0.1 (minimal)
        - study without subject -> 0.7 * base (general study, applies to all)
        - study targeting this subject -> full base
        - study targeting different subject -> 0.2 * base (spillover)
        """
        if isinstance(decision, str):
            return 0.5
        primary = decision.primary_action
        if primary.type != "study":
            return 0.1
        base = score_method_factor(decision)
        if primary.subject is None:
            return max(0.1, min(1.2, base * 0.7))
        if primary.subject == subject:
            return max(0.1, min(1.2, base))
        # 溢出效应: 学数学对英语也有 45% 效率(轮换科目时每科平均 mf ~0.47;
        # 此前 0.2 使轮换学习者每科实际效率仅 0.29,均衡发展被惩罚)
        return max(0.1, min(1.2, base * 0.45))

    def daily_update(
        self,
        decision: Decision | str,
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
        daily_gain = float(sm.get("daily_gain_scale", 0.30))
        noise_sigma = float(sm.get("daily_noise_sigma", 0.25))

        state = soft_state or {}
        motivation = float(state.get("motivation", 0.6))
        confidence = float(state.get("confidence", 0.55))
        fatigue = float(state.get("fatigue", 0.35))
        discipline = float(state.get("discipline_risk", 0.3))
        teacher_trust = float(state.get("teacher_trust", 0.5))
        strategy_clarity = float(state.get("strategy_clarity", 0.5))

        # 偏科调节系数：pstdev 0.1 -> 效率 85%，pstdev 0.2 -> 70%（封顶 70%）
        # 原实现为每科扣分（imb/6 恒定），量级压过学习增益导致分数系统负漂移；
        # 乘性调节保留"偏科受限"语义且不会产生负收益。
        imb_ratio = min(0.30, self.imbalance_penalty() / 8 * 1.5)
        balance_factor = 1.0 - imb_ratio
        deltas: dict[str, float] = {}

        primary = decision.primary_action if isinstance(decision, Decision) else None
        is_study = primary is not None and primary.type == "study"
        is_negative = primary is not None and primary.type in ("negative", "superstition")
        weak_subject_targeted = False
        if primary is not None and primary.subject is not None:
            weak_subject_targeted = (
                primary.subject in self.get_weak_subjects()
            )

        n_subjects = max(1, len(self.subject_names))

        for name in self.subject_names:
            s = self.subjects[name]
            mf = self.method_factor(name, decision)

            # Ceiling factor: 边际递减，避免负值（放宽：高分段仍保留学习收益）
            score_ratio = s.score / s.max_score
            ceiling_factor = max(0.25, 1.0 - score_ratio * 0.6)

            # 马太效应: 非线性，高能力者优势更大
            matthew = 1.0 + self._dimension(name).matthew_effect * max(0, s.ability - 0.5) ** 1.3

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

            # 疲劳惩罚: 高疲劳降低学习效率（放宽：0.95 疲劳时效率 ~0.81，
            # 此前 0.3 系数在疲劳饱和时仅剩 0.715，加剧恶性循环）
            fatigue_penalty = 1.0 - fatigue * 0.2

            # 动机加成: 高动机提升学习效果
            motivation_bonus = 1.0 + (motivation - 0.5) * 0.3

            # 自律加成: 低自律风险=高自律
            discipline_bonus = 1.0 + (1.0 - discipline) * 0.15

            # 策略清晰度: 明确的学习策略提升效率
            strategy_bonus = 1.0 + strategy_clarity * 0.2

            # 信心加成: 适度信心提升学习效果
            confidence_bonus = 1.0 + (confidence - 0.5) * 0.2

            # 弱科额外投入: 若决策明确针对弱科，提升学习效果
            weak_bonus = 1.25 if (s.is_weak and weak_subject_targeted and
                                  isinstance(decision, Decision) and
                                  decision.primary_action.subject == name) else 1.0

            # 学习增益仅 study 动作（非目标科经 spillover 仍正增益）；
            # 非学习动作按状态调制自然退化，避免"休息也涨分"
            if is_study:
                gain_terms = (
                    (mood_factor * mood_weight + mf * method_weight)
                    * effective_hours
                    * daily_gain
                )
            else:
                decay = daily_gain * (1.4 if is_negative else 0.9)
                gain_terms = -decay * (0.6 + mood * 0.8) * sleep_factor

            base = (
                gain_terms
                * sleep_factor
                * ceiling_factor
                * self._dimension(name).growth_rate
                * matthew
                * anxiety_factor
                * fatigue_penalty
                * motivation_bonus
                * discipline_bonus
                * strategy_bonus
                * confidence_bonus
                * weak_bonus
                * (balance_factor if is_study else 1.0)
                / n_subjects
            )
            noise = rng.gauss(0, noise_sigma)
            delta = base + noise
            s.score = max(0.0, min(s.max_score, s.score + delta))
            s.daily_delta = delta
            # 弱科能力成长加速（追赶机制），强科保持原速
            ability_gain = 0.001 * abs(delta) * self._dimension(name).growth_rate
            if s.is_weak:
                ability_gain *= 1.5
            s.ability = min(1.0, s.ability + ability_gain)
            deltas[name] = round(delta, 4)

        self._clamp_total_score()
        self._update_weak_labels()
        return deltas

    def to_dict(self) -> dict:
        return {name: asdict(s) for name, s in self.subjects.items()}

    @classmethod
    def from_dict(
        cls, data: dict, config: ScenarioConfig | None = None, score_model: dict | None = None
    ) -> SubjectManager:
        cfg = config or ScenarioConfig.build_default()
        mgr = cls.__new__(cls)
        mgr._config = cfg
        mgr._subjects_cfg = cfg.subjects
        sm = score_model or {}
        mgr._score_min = float(sm.get("score_min", 200.0))
        mgr._score_max = float(sm.get("score_max", 750.0))
        mgr.subjects = {}
        for dim in cfg.subjects:
            d = data[dim.name]
            mgr.subjects[dim.name] = SubjectState(**d)
        mgr._clamp_total_score()
        mgr._update_weak_labels()
        return mgr
