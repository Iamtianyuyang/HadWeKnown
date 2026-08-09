from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CheatingResult:
    cheat_type: str | None
    subject: str | None
    score_bonus: float
    was_caught: bool
    consequences: dict = field(default_factory=dict)


@dataclass
class SuperPerformanceResult:
    perf_type: str
    subject: str
    bonus: float


class ExamEvents:

    CHEAT_TYPES = ["leaked_paper", "phone_search", "note_pass", "peek"]

    CHEAT_CONFIGS = {
        "peek": {
            "bonus_range": (3, 8),
            "catch_range": (0.05, 0.15),
            "penalty": 20,
            "mood_delta": -0.15,
            "anxiety_delta": 0.08,
            "study_hours_delta": 0,
        },
        "note_pass": {
            "bonus_range": (5, 12),
            "catch_range": (0.10, 0.25),
            "penalty": 30,
            "mood_delta": -0.2,
            "anxiety_delta": 0.12,
            "study_hours_delta": 0,
        },
        "phone_search": {
            "bonus_range": (10, 20),
            "catch_range": (0.15, 0.35),
            "penalty": 999,
            "mood_delta": -0.25,
            "anxiety_delta": 0.18,
            "study_hours_delta": -1,
        },
        "leaked_paper": {
            "bonus_range": (15, 30),
            "catch_range": (0.02, 0.05),
            "penalty": 999,
            "mood_delta": -0.3,
            "anxiety_delta": 0.2,
            "study_hours_delta": 0,
        },
    }

    def __init__(self, rng_seed=None, cheating_config=None, super_config=None, config=None):
        self._rng = random.Random(rng_seed)
        self._cheating_config = cheating_config or {}
        self._super_config = super_config or {}
        from v1.scenarios.config import ScenarioConfig
        self._config = config or ScenarioConfig.build_default()

    def cheating_probability(self, profile, pool, exam_importance):
        personality = profile.get("personality", {})
        drive = min(personality.get("drive", 0.5), 0.99)
        anxiety = pool.get("anxiety_level", 0.5)
        resilience = personality.get("resilience", 0.5)
        cheating_tendency = personality.get("cheating_tendency", 0.0)
        score = pool.get("score", 500)

        base_tendency = (
            drive / (1 - drive) * 0.3
            + (anxiety - 0.5) * 0.25
            - resilience * 0.15
            + cheating_tendency
        )

        importance_map = self._config.milestones.importance_table
        imp = importance_map.get(exam_importance, 1.0)

        score_factor = max(0, (500 - score) / 500) * 0.2

        peek = base_tendency * imp * 0.6 + score_factor
        note = base_tendency * imp * 0.3 + score_factor * 0.5
        phone = base_tendency * imp * 0.15 + score_factor * 0.3
        leaked = 0.01

        if exam_importance == self._config.milestones.final_milestone_label:
            peek *= 0.1
            note *= 0.1
            phone *= 0.1
            leaked *= 0.1

        return {
            "peek": max(0, min(0.5, peek)),
            "note_pass": max(0, min(0.5, note)),
            "phone_search": max(0, min(0.5, phone)),
            "leaked_paper": max(0, min(0.5, leaked)),
        }

    def check_cheating(self, profile, pool, exam_importance, subject):
        probs = self.cheating_probability(profile, pool, exam_importance)

        # "major exams" = 任何 importance > 1.0 的里程碑
        importance_map = self._config.milestones.importance_table
        major_exams = {label for label, imp in importance_map.items() if imp >= 1.0}

        for cheat_type in self.CHEAT_TYPES:
            prob = probs[cheat_type]
            if self._rng.random() < prob:
                config = self.CHEAT_CONFIGS[cheat_type]
                bonus = self._rng.uniform(*config["bonus_range"])
                catch_prob = self._rng.uniform(*config["catch_range"])
                was_caught = self._rng.random() < catch_prob

                consequences = {}
                if was_caught:
                    consequences["penalty"] = config["penalty"]
                    consequences["mood_delta"] = config["mood_delta"]
                    consequences["anxiety_delta"] = config["anxiety_delta"]
                    consequences["study_hours_delta"] = config["study_hours_delta"]
                    if exam_importance in major_exams:
                        consequences["anxiety_delta"] += 0.1

                return CheatingResult(
                    cheat_type=cheat_type,
                    subject=subject,
                    score_bonus=bonus,
                    was_caught=was_caught,
                    consequences=consequences,
                )

        return CheatingResult(
            cheat_type=None,
            subject=None,
            score_bonus=0.0,
            was_caught=False,
            consequences={},
        )

    def check_super_performance(self, profile, pool, subject):
        personality = profile.get("personality", {})
        resilience = personality.get("resilience", 0.5)
        mood = pool.get("mood", 0.5)
        anxiety = pool.get("anxiety_level", 0.5)
        sleep_hours = pool.get("sleep_hours", 6.5)

        if sleep_hours < 5.8:
            sleep_factor = 0.8
        elif sleep_hours < 7.2:
            sleep_factor = 1.0
        else:
            sleep_factor = 1.08

        insight_prob = resilience * 0.05 * mood * (1 - anxiety)
        full_super_prob = 0.02 * mood * (1 - anxiety) * sleep_factor

        roll = self._rng.random()
        if roll < insight_prob:
            return SuperPerformanceResult(
                perf_type="insight",
                subject=subject,
                bonus=self._rng.uniform(5, 15),
            )
        if roll < insight_prob + full_super_prob:
            return SuperPerformanceResult(
                perf_type="full_super",
                subject=subject,
                bonus=self._rng.uniform(15, 30),
            )
        return None

    def compute_anxiety_volatility(self, current, last_7d):
        from statistics import mean

        return abs(current - mean(last_7d))

    def apply_consequences(self, pool, result, profile):
        if not result.was_caught:
            return

        consequences = result.consequences
        pool["mood"] = max(0.0, min(1.0, pool.get("mood", 0.5) + consequences.get("mood_delta", 0)))
        pool["anxiety_level"] = max(0.0, min(1.0, pool.get("anxiety_level", 0.5) + consequences.get("anxiety_delta", 0)))
        pool["study_hours"] = max(4.0, min(12.0, pool.get("study_hours", 8.0) + consequences.get("study_hours_delta", 0)))

        personality = profile.get("personality", {})
        resilience = personality.get("resilience", 0.5)
        cheating_tendency = personality.get("cheating_tendency", 0.0)
        if resilience < 0.3 and cheating_tendency > 0:
            profile["personality"]["cheating_tendency"] = cheating_tendency + 0.01
