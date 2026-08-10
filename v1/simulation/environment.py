"""模拟环境：生成每日上下文、考试、休息、随机事件。

所有情景相关数据通过 `ScenarioConfig` 注入。本模块不再持有任何 gaokao/高三/月考
字面量。
"""

from __future__ import annotations

from datetime import date, timedelta
import random
from typing import Any

from v1.blocks.exam_events import ExamEvents
from v1.scenarios.config import ScenarioConfig
from v1.simulation.random_events import RandomEventPool


class SimulationEnvironment:
    """通用模拟环境。消费 ScenarioConfig，不再绑定具体情景。"""

    def __init__(
        self,
        total_days: int | None = None,
        start_date: str | None = None,
        rng_seed: int | None = None,
        environment_tuning: dict | None = None,
        score_model: dict | None = None,
        random_event_pool: RandomEventPool | None = None,
        config: ScenarioConfig | None = None,
    ) -> None:
        self._config = config or ScenarioConfig.build_default()
        self.total_days = total_days if total_days is not None else self._config.time.total_days
        self.current_day = 0
        sd = start_date or self._config.time.start_date
        self.start_date = date.fromisoformat(sd)
        self._rng = random.Random(rng_seed)
        tuning = environment_tuning or {}
        self.peer_interaction_probability = float(
            tuning.get("peer_interaction_probability", self._config.peer_interaction_probability)
        )
        self.breakdown_probability_base = float(tuning.get("breakdown_probability_base", 0.05))
        self.breakthrough_probability_base = float(tuning.get("breakthrough_probability_base", 0.03))
        self.family_pressure_interval_days = int(tuning.get("family_pressure_interval_days", 60))
        self.monthly_exam_interval_days = int(tuning.get("monthly_exam_interval_days", 30))
        self.score_model = score_model or {}
        self.exam_events = ExamEvents(rng_seed=rng_seed)
        self.current_day_events: list[str] = []
        self._random_event_pool = random_event_pool

    @property
    def config(self) -> ScenarioConfig:
        return self._config

    async def get_context(
        self,
        agent_id: str,
        day: int | None = None,
        recent_scores: list[float] | None = None,
        profile: dict | None = None,
        agent_pool: dict[str, Any] | None = None,
    ) -> str:
        actual_day = self.current_day if day is None else day
        calendar_day = self.start_date + timedelta(days=actual_day)
        events = self._get_events(actual_day, recent_scores=recent_scores, profile=profile, agent_pool=agent_pool)
        weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][calendar_day.weekday()]
        rest_type = self.get_rest_type(actual_day)
        rest_hint = f" 今日节奏：{rest_type}。" if rest_type != "正常上课日" else ""
        day_narrative = self._config.narrative.day_narrative_format.format(day=actual_day + 1)
        days_until_label = self._config.narrative.days_until_label.format(
            N=max(self.total_days - actual_day, 0)
        )
        base = (
            f"今天是{day_narrative}（{calendar_day.isoformat()} {weekday}），"
            f"{days_until_label}。{rest_hint}"
        )
        return base + (" " + " ".join(events) if events else "")

    def _get_events(
        self,
        day: int,
        recent_scores: list[float] | None = None,
        profile: dict | None = None,
        agent_pool: dict[str, Any] | None = None,
    ) -> list[str]:
        events: list[str] = []
        event_pool = self._config.narrative.event_pool
        key_event = self._config.milestones.schedule.get(day)
        if key_event:
            events.append(f"【{key_event}】")

        if self._random_event_pool and agent_pool:
            state = {
                "anxiety": float(agent_pool.get("anxiety_level", 0.5)),
                "mood": float(agent_pool.get("mood", 0.5)),
                "sleep": float(agent_pool.get("sleep_hours", 6.5)),
                "fatigue": float(agent_pool.get("fatigue", 0.35)),
                "social": float(((profile or {}).get("personality", {}) or {}).get("social", 0.5)),
                "score_trend": float(agent_pool.get("_score_trend", 0)),
            }
            days_until_milestone = max(0, self.total_days - day)
            triggered = self._random_event_pool.roll_events(
                state, self._rng, day, days_until_milestone,
                scenario_id=self._config.scenario_id,
            )
            for event in triggered:
                events.append(event.template)
                self._random_event_pool.apply_event_effects(event, agent_pool)

        exam_keywords = self._config.narrative.exam_context_keywords
        if day > 0 and self.monthly_exam_interval_days > 0 and day % self.monthly_exam_interval_days == 0:
            if not any(kw in e for e in events for kw in exam_keywords):
                marker = self._pick_event("monthly_exam_marker", "")
                if marker:
                    events.append(marker)

        if day == self._config.time.total_days - 1:
            pre_eve = self._pick_event("pre_final_eve", "")
            if pre_eve:
                events.append(pre_eve)

        if day in self._config.time.holiday_starts:
            holiday = self._pick_event("monthly_holiday", "")
            if holiday:
                events.append(holiday)

        if day in [d + 1 for d in self._config.time.holiday_starts]:
            ret = self._pick_event("monthly_holiday_return", "")
            if ret:
                events.append(ret)

        if self._config.time.rest_cycle_days > 0 and day % self._config.time.rest_cycle_days == self._config.time.rest_cycle_days - 1:
            rest = self._pick_event("weekly_rest", "")
            if rest:
                events.append(rest)

        if recent_scores and len(recent_scores) >= 30:
            if recent_scores[-30] - recent_scores[-1] > 40:
                talk = self._pick_event("teacher_talk", "")
                if talk:
                    events.append(talk)

        if day > 0 and day % self.family_pressure_interval_days == 0:
            archetype = (profile or {}).get("archetype", "")
            key = "family_pressure_high" if "学霸" in archetype else "family_pressure_normal"
            fp = self._pick_event(key, "")
            if fp:
                events.append(fp)

        anxiety = float(((profile or {}).get("personality", {}) or {}).get("anxiety", 0.5))
        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))
        if anxiety > 0.75 and self._rng.random() < self.breakdown_probability_base:
            bd = self._pick_event("breakdown", "")
            if bd:
                events.append(bd)
        if drive > 0.8 and self._rng.random() < self.breakthrough_probability_base:
            bt = self._pick_event("breakthrough", "")
            if bt:
                events.append(bt)

        if self._rng.random() < self.peer_interaction_probability:
            campus = self._pick_event("campus_life", "")
            if campus:
                events.append(campus)

        if day > 100 and self._rng.random() < 0.05:
            hw = self._pick_event("homework_pressure", "")
            if hw:
                events.append(hw)

        exam_label = self._config.milestones.schedule.get(day)
        if exam_label:
            ranking_template = self._pick_event("ranking_published", "")
            if ranking_template:
                events.append(ranking_template.format(exam_label=exam_label))

        parent_meeting_day = next(
            (d for d, label in self._config.milestones.schedule.items()
             if "家长会" in label),
            None,
        )
        if parent_meeting_day is not None and day == parent_meeting_day:
            pm = self._pick_event("parent_meeting", "")
            if pm:
                events.append(pm)

        if self._rng.random() < 0.03:
            ev = self._pick_event("evening_violation", "")
            if ev:
                events.append(ev)

        if self._rng.random() < 0.05:
            dr = self._pick_event("physical_drowsy", "")
            if dr:
                events.append(dr)

        if day > 0 and day % 3 == 0 and self._rng.random() < 0.15:
            sk = self._pick_event("physical_sick", "")
            if sk:
                events.append(sk)

        if self._rng.random() < 0.04:
            w = self._pick_event("weather", "")
            if w:
                events.append(w)

        if self._rng.random() < 0.02:
            em = self._pick_event("emergency", "")
            if em:
                events.append(em)

        self.current_day_events = events
        return events

    def _pick_event(self, category: str, default: str = "") -> str:
        options = self._config.narrative.event_pool.get(category, [])
        if not options:
            return default
        return self._rng.choice(options)

    def get_rest_type(self, day: int) -> str:
        day_of_week = day % self._config.time.rest_cycle_days if self._config.time.rest_cycle_days > 0 else 0
        if day in self._config.time.holiday_starts:
            return "月假-周六"
        if day in [d + 1 for d in self._config.time.holiday_starts]:
            return "月假-周日"
        if day_of_week == self._config.time.rest_cycle_days - 1:
            return "周日小假"
        return "正常上课日"

    def apply_rest_effects(self, pool: dict, day: int, profile: dict | None = None) -> None:
        rest = self.get_rest_type(day)
        if rest == "正常上课日":
            return

        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))
        social = float(((profile or {}).get("personality", {}) or {}).get("social", 0.5))
        anxiety = float(((profile or {}).get("personality", {}) or {}).get("anxiety", 0.5))

        if rest == "周日小假":
            if social > 0.7:
                pool["mood"] = min(1.0, float(pool.get("mood", 0.5)) + 0.2)
                pool["anxiety_level"] = min(1.0, float(pool.get("anxiety_level", anxiety)) + 0.05)
                pool["study_hours"] = max(4.0, float(pool.get("study_hours", 8)) - 0.8)
            elif drive > 0.8:
                pool["study_hours"] = min(12.0, float(pool.get("study_hours", 8)) + 0.5)
                pool["mood"] = min(1.0, float(pool.get("mood", 0.5)) + 0.05)
            else:
                pool["mood"] = min(1.0, float(pool.get("mood", 0.5)) + 0.12)
                pool["study_hours"] = max(4.0, float(pool.get("study_hours", 8)) - 0.4)
            return

        base_gain = 0.18
        if anxiety > 0.7:
            base_gain -= 0.08
        pool["mood"] = max(0.0, min(1.0, float(pool.get("mood", 0.5)) + base_gain))
        if drive > 0.85:
            pool["study_hours"] = min(12.0, float(pool.get("study_hours", 8)) + 0.3)
        else:
            pool["study_hours"] = max(4.0, float(pool.get("study_hours", 8)) - 0.6)

    def get_exam_label(self, day: int) -> str | None:
        return self._config.milestones.schedule.get(day)

    def is_exam_day(self, day: int) -> bool:
        return day in self._config.milestones.schedule

    def simulate_exam_score(
        self, pool: dict, day: int, profile: dict | None = None, subject_manager=None
    ) -> float:
        if subject_manager is None:
            return self._simulate_exam_score_legacy(pool, day, profile)

        mood = float(pool.get("mood", 0.5))
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))
        exam_label = self._config.milestones.schedule.get(day, "")

        difficulty_roll = self._rng.random()
        if difficulty_roll < 0.60:
            difficulty = "medium"
            difficulty_factor = 1.0
        elif difficulty_roll < 0.85:
            difficulty = "easy"
            difficulty_factor = 1.08
        else:
            difficulty = "hard"
            difficulty_factor = 0.92

        pool["_exam_difficulty"] = difficulty
        exam_label_full = f"{exam_label}({difficulty})" if exam_label else f"考试({difficulty})"

        anxiety_history = pool.get("_anxiety_history", [])
        if anxiety_history:
            recent = anxiety_history[-7:]
            volatility = abs(anxiety - (sum(recent) / len(recent)))
        else:
            volatility = 0.0

        subject_scores: dict[str, float] = {}
        subject_names = self._config.get_subject_names()
        # 同一场考试最多一次作弊（此前每科独立判定，一场最多可作弊 6 次）
        cheated_this_exam = False

        for subject_name in subject_names:
            subj = subject_manager.subjects[subject_name]
            base = subj.score
            mood_bonus = (mood - 0.5) * float(self.score_model.get("exam_mood_bonus_scale", 12))
            anxiety_penalty = max(0.0, anxiety - 0.55) * float(self.score_model.get("exam_anxiety_penalty_scale", 20))
            sleep_bonus = -10 if sleep_hours < 5.5 else (3 if sleep_hours >= 7.0 else 0)
            drive_bonus = (drive - 0.5) * 6
            noise = self._rng.gauss(0, float(self.score_model.get("exam_noise_sigma", 5.0)))

            if day == self._config.time.total_days - 1:
                # 最后一天（day 从 0 开始，total_days-1 是高考日）；
                # 此前写成 day == total_days 恒假，final bonus 从未生效
                bonus = self._config.milestones.final_score_bonus
                anxiety_penalty *= float(bonus.get("anxiety_scale", 0.75))
                noise *= float(bonus.get("noise_scale", 0.7))
                drive_bonus += float(bonus.get("drive_bonus", 3.0))
                base += float(bonus.get("base_bonus", 8.0))

            exam_score = (base + mood_bonus - anxiety_penalty + sleep_bonus + drive_bonus + noise) * difficulty_factor

            cheating_result = None
            if not cheated_this_exam:
                cheating_result = self.exam_events.check_cheating(profile, pool, exam_label_full, subject_name)
                if cheating_result.cheat_type:
                    cheated_this_exam = True
            if cheating_result is not None and cheating_result.cheat_type and not cheating_result.was_caught:
                exam_score += cheating_result.score_bonus
            if cheating_result is not None and cheating_result.was_caught:
                exam_score = max(
                    0,
                    exam_score - cheating_result.consequences.get(
                        "score_penalty", cheating_result.consequences.get("penalty", 0)
                    ),
                )
                self.exam_events.apply_consequences(pool, cheating_result, profile)

            super_result = self.exam_events.check_super_performance(profile, pool, subject_name)
            if super_result:
                # 超常发挥 40% 留存（模拟发挥中的水分，避免一次性加成过大）
                exam_score += super_result.bonus * 0.4

            anxiety_vol_penalty = volatility * 10
            exam_score -= anxiety_vol_penalty

            exam_score = max(0, min(subj.max_score, exam_score))
            subject_scores[subject_name] = round(exam_score, 1)

        pool["exam_subject_scores"] = subject_scores
        pool["exam_difficulty"] = difficulty
        total = sum(subject_scores.values())
        score_min = float(self.score_model.get("score_min", 200.0))
        score_max = float(self.score_model.get("score_max", 750.0))
        return round(max(score_min, min(score_max, total)), 1)

    def _simulate_exam_score_legacy(self, pool: dict, day: int, profile: dict | None = None) -> float:
        base = float(pool.get("score", 500.0))
        mood = float(pool.get("mood", 0.5))
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))

        mood_bonus = (mood - 0.5) * float(self.score_model.get("exam_mood_bonus_scale", 12))
        anxiety_penalty = max(0.0, anxiety - 0.55) * float(self.score_model.get("exam_anxiety_penalty_scale", 20))
        sleep_bonus = -10 if sleep_hours < 5.5 else (3 if sleep_hours >= 7.0 else 0)
        drive_bonus = (drive - 0.5) * 6
        noise = self._rng.gauss(0, float(self.score_model.get("exam_noise_sigma", 5.0)))
        if day == self._config.time.total_days - 1:
            bonus = self._config.milestones.final_score_bonus
            anxiety_penalty *= float(self.score_model.get("final_anxiety_scale", bonus.get("anxiety_scale", 0.75)))
            noise *= float(self.score_model.get("final_noise_scale", bonus.get("noise_scale", 0.7)))
            drive_bonus += float(self.score_model.get("final_drive_bonus", bonus.get("drive_bonus", 3.0)))
            base += float(self.score_model.get("final_base_bonus", bonus.get("base_bonus", 8.0)))

        exam_score = base + mood_bonus - anxiety_penalty + sleep_bonus + drive_bonus + noise
        score_min = float(self.score_model.get("score_min", 200.0))
        score_max = float(self.score_model.get("score_max", 750.0))
        return round(max(score_min, min(score_max, exam_score)), 1)

    def advance(self) -> None:
        self.current_day += 1


# Backward-compat alias: HighSchoolEnvironment -> SimulationEnvironment
# Deprecated; will be removed in a future phase.
HighSchoolEnvironment = SimulationEnvironment
