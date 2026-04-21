from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any


@dataclass
class StudyBlockParams:
    days_until_gaokao: int = 365


class StudyBlock:
    """每日学习决策 Block。"""

    ParamsType = StudyBlockParams

    def __init__(
        self,
        llm: Any,
        agent: Any,
        params: StudyBlockParams | None = None,
        rng_seed: int | None = None,
        score_model: dict[str, Any] | None = None,
    ) -> None:
        self.llm = llm
        self.agent = agent
        self.params = params or StudyBlockParams()
        self._rng = random.Random(rng_seed)
        self._score_model = score_model or {}

    async def forward(self, context: str) -> str:
        profile = self.agent.profile
        pool = self.agent.custom_data_pool
        personality = profile.get("personality", {})
        if "anxiety_level" not in pool:
            pool["anxiety_level"] = float(personality.get("anxiety", 0.5))
        if "sleep_hours" not in pool:
            pool["sleep_hours"] = 6.5

        future_mem = pool.get("future_memory") or ""
        future_section = f"\n【来自未来的记忆】\n{future_mem}" if future_mem else ""

        prompt = (
            f"你是{profile['name']}，{profile.get('background', '')}。\n"
            f"你的目标：{profile.get('goal', '')}\n"
            f"你的核心矛盾：{profile.get('core_conflict', '')}\n"
            f"你的性格参数（0-1）：anxiety={personality.get('anxiety', 0.5)}, social={personality.get('social', 0.5)}, discipline={personality.get('discipline', 0.5)}\n"
            f"{future_section}\n"
            f"当前状态：\n"
            f"- 距高考还有 {self.params.days_until_gaokao - int(pool['day'])} 天\n"
            f"- 当前成绩：{pool['score']:.1f} 分\n"
            f"- 今日情绪：{pool['mood']:.2f}\n"
            f"- 焦虑水平：{pool['anxiety_level']:.2f}\n"
            f"- 昨夜睡眠：{pool['sleep_hours']:.1f} 小时\n"
            f"- 今日计划学习时长：{pool['study_hours']} 小时\n\n"
            f"今日情况：{context}\n"
            "要求：\n"
            "1) 必须是第一人称；\n"
            "2) 必须体现你的核心矛盾和至少一个性格参数；\n"
            "3) 不能使用泛化模板句（如“优先修正薄弱科目，减少内耗”）；\n"
            "4) 给出一个今天可执行的具体动作（含科目/时段/方法之一）；\n"
            "5) 80字以内。"
        )

        decision = await self.llm.acompletion(prompt)

        pool["day"] = int(pool.get("day", 0)) + 1
        mood = float(pool["mood"]) + self._mood_delta(decision)
        # 情绪回归：长期围绕中枢波动，避免单向累加到 1.0
        mood += (0.55 - mood) * 0.08
        pool["mood"] = max(0.2, min(0.95, mood))
        pool["anxiety_level"] = max(0.0, min(1.0, float(pool["anxiety_level"]) + self._anxiety_delta(decision, context)))
        pool["sleep_hours"] = max(4.5, min(8.5, float(pool["sleep_hours"]) + self._sleep_delta(pool, context)))
        score_min = float(self._score_model.get("score_min", 200.0))
        score_max = float(self._score_model.get("score_max", 750.0))
        pool["score"] = max(score_min, min(score_max, float(pool["score"]) + self._score_delta(pool, decision)))

        # 学习时长回归个人基线，避免长期漂移
        base_hours = float(pool.get("study_hours_base", 8.0))
        current_hours = float(pool.get("study_hours", base_hours))
        adjusted_hours = current_hours + (base_hours - current_hours) * 0.2
        pool["study_hours"] = max(4.0, min(12.0, adjusted_hours))

        return decision

    def _mood_delta(self, decision: str) -> float:
        positive = ["专注", "坚持", "进步", "突破", "相信"]
        negative = ["放弃", "焦虑", "崩溃", "失眠", "无力"]
        score = sum(1 for w in positive if w in decision) - sum(1 for w in negative if w in decision)
        return score * 0.02

    def _score_delta(self, pool: dict[str, Any], decision: str) -> float:
        mood = float(pool["mood"])
        study_hours = float(pool["study_hours"])
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        current_score = float(pool.get("score", 500.0))
        method_factor = self._method_factor(decision)
        sleep_factor = 0.8 if sleep_hours < 5.8 else (1.0 if sleep_hours < 7.2 else 1.08)
        anxiety_penalty_scale = float(self._score_model.get("anxiety_penalty_scale", 0.7))
        anxiety_penalty = max(0.0, anxiety - 0.6) * anxiety_penalty_scale
        score_ceiling_factor = max(0.18, (760.0 - current_score) / 360.0)
        mood_weight = float(self._score_model.get("mood_weight", 0.6))
        method_weight = float(self._score_model.get("method_weight", 0.4))
        model_gain = float(self._score_model.get("daily_gain_scale", 0.08))
        noise_sigma = float(self._score_model.get("daily_noise_sigma", 0.5))
        base = (
            (mood * mood_weight + method_factor * method_weight)
            * study_hours
            * model_gain
            * sleep_factor
            * score_ceiling_factor
            - anxiety_penalty
        )
        noise = self._rng.gauss(0, noise_sigma)
        return base + noise

    def _anxiety_delta(self, decision: str, context: str) -> float:
        delta = 0.0
        if any(word in context for word in ["月考", "期中", "一模", "二模", "高考"]):
            delta += 0.05
        if any(word in decision for word in ["复盘", "拆解", "计划", "坚持"]):
            delta -= 0.03
        if any(word in decision for word in ["崩溃", "无力", "放弃"]):
            delta += 0.06
        return delta

    def _sleep_delta(self, pool: dict[str, Any], context: str) -> float:
        anxiety = float(pool.get("anxiety_level", 0.5))
        base = -0.08 if anxiety > 0.7 else 0.02
        if "周日小假" in context or "月假" in context:
            base += 0.3
        if "考前一周" in context or "高考前夜" in context:
            base -= 0.25
        return base + self._rng.gauss(0, 0.05)

    def _method_factor(self, decision: str) -> float:
        positive = ["复盘", "错题", "拆解", "计划", "弱科", "规律"]
        negative = ["盲刷", "摆烂", "拖延", "随机"]
        score = 0.5
        score += sum(0.08 for w in positive if w in decision)
        score -= sum(0.1 for w in negative if w in decision)
        return max(0.2, min(1.0, score))
