"""每日学习决策 Block。

LLM 直接输出结构化 Decision JSON，状态更新由 `decision_effects.apply_decision_to_pool`
驱动。本模块负责：
1. 构造 LLM prompt（提供 profile/state/subjects/memory/relationship 上下文 + JSON schema）
2. 调用 LLM，解析为 Decision 对象（容错回退）
3. 应用 Decision 到 agent.custom_data_pool（与 factor_graph/state_interactions 联动）

旧的 8 个关键词 delta 函数已删除，状态变化完全由结构化 schema 驱动。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from v1.blocks.decision_effects import apply_decision_to_pool, get_active_relationships
from v1.blocks.decision_schema import ActionSpec, Decision, EmotionReport
from v1.scenarios.config import ScenarioConfig
from v1.simulation.state_interactions import StateInteractionSystem
from v1.teacher.interaction import clamp_soft_state_delta


CLAMP_RANGES: dict[str, tuple[float, float]] = {
    "mood": (0.2, 0.95),
    "anxiety_level": (0.05, 0.95),
    "sleep_hours": (4.5, 8.5),
    "fatigue": (0.0, 0.95),
    "motivation": (0.1, 0.95),
    "confidence": (0.1, 0.95),
    "discipline_risk": (0.05, 0.9),
    "strategy_clarity": (0.1, 0.95),
    "teacher_trust": (0.05, 0.95),
    "support_need": (0.05, 0.95),
    "study_hours": (4.0, 12.0),
}


@dataclass
class StudyBlockParams:
    days_until_target: int = 365

    @property
    def days_until_gaokao(self) -> int:  # backward-compat alias
        return self.days_until_target

    @days_until_gaokao.setter
    def days_until_gaokao(self, value: int) -> None:
        self.days_until_target = value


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
        factor_graph: Any | None = None,
        config: ScenarioConfig | None = None,
    ) -> None:
        self.llm = llm
        self.agent = agent
        self.params = params or StudyBlockParams()
        self._rng = random.Random(rng_seed)
        self._score_model = score_model or {}
        self._factor_graph = factor_graph
        self._state_interactions = StateInteractionSystem()
        self._config = config or ScenarioConfig.build_default()

    # ------------------------------------------------------------------ #
    # Prompt 构造
    # ------------------------------------------------------------------ #

    def _build_state_snapshot(self, pool: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        personality = profile.get("personality", {})
        score_history = pool.get("_score_history", [])
        score_trend = 0.0
        if len(score_history) >= 3:
            recent = score_history[-3:]
            score_trend = recent[-1] - recent[0]
        day = int(pool.get("day", 0))
        days_until = max(0, self.params.days_until_gaokao - day)
        total_days = max(1, self._config.time.total_days)
        exam_proximity = max(0, 1.0 - days_until / total_days)
        return {
            "anxiety": float(pool.get("anxiety_level", 0.5)),
            "sleep": float(pool.get("sleep_hours", 6.5)),
            "mood": float(pool.get("mood", 0.5)),
            "fatigue": float(pool.get("fatigue", 0.35)),
            "motivation": float(pool.get("motivation", 0.6)),
            "confidence": float(pool.get("confidence", 0.55)),
            "social": float(personality.get("social", 0.5)),
            "resilience": float(personality.get("resilience", 0.5)),
            "discipline": float(personality.get("discipline", 0.5)),
            "score_trend": score_trend,
            "exam_proximity": exam_proximity,
        }

    def _apply_factor_graph(self, pool: dict[str, Any], profile: dict[str, Any]) -> tuple[list[str], float]:
        """应用因子图联动。

        Returns:
            (active_relationships, score_delta)：score 目标的影响单独返回，
            由调用方按比例分配到各科（_apply_delta 对 score 是 no-op）。
        """
        if self._factor_graph is None:
            return [], 0.0
        state = self._build_state_snapshot(pool, profile)
        influences = self._factor_graph.compute_influences(state)
        score_delta = float(influences.pop("score", 0.0))
        for factor, delta in influences.items():
            self._apply_delta(pool, factor, delta)
        score_history = pool.get("_score_history", [])
        score_history.append(float(pool.get("score", 500)))
        pool["_score_history"] = score_history[-10:]
        return self._factor_graph.get_active_relationships(state), score_delta

    def build_prompt(self, context: str) -> str:
        profile = self.agent.profile
        pool = self.agent.custom_data_pool
        personality = profile.get("personality", {})
        if "anxiety_level" not in pool:
            pool["anxiety_level"] = float(personality.get("anxiety", 0.5))
        if "sleep_hours" not in pool:
            pool["sleep_hours"] = 6.5

        future_mem = pool.get("future_memory") or ""
        future_section = (
            f"\n[来自未来的记忆]\n{future_mem}\n" if future_mem else ""
        )

        subject_section = ""
        if hasattr(self.agent, "subject_manager") and self.agent.subject_manager:
            sm = self.agent.subject_manager
            subject_lines = []
            subject_names = sm.subject_names
            for name in subject_names:
                s = sm.subjects[name]
                weak_mark = " [弱科]" if s.is_weak else ""
                subject_lines.append(f"  {name}: {s.score:.1f}/{s.max_score}{weak_mark}")
            subject_section = "\n[各科状态]\n" + "\n".join(subject_lines) + "\n"

        mem_section = ""
        if hasattr(self.agent, "memory") and hasattr(self.agent.memory, "build_context_for_prompt"):
            current_day = int(pool.get("day", 0))
            mem_context = self.agent.memory.build_context_for_prompt(context, current_day)
            if mem_context:
                mem_section = f"\n[近期记忆]\n{mem_context}\n"

        teacher_section = ""
        recent_teacher = pool.get("recent_teacher_interactions") or []
        if recent_teacher:
            lines = []
            for event in recent_teacher[-3:]:
                lines.append(
                    f"- {event.get('teacher_role', '老师')}（{event.get('scope', 'individual')}）: "
                    f"{event.get('message', '')}"
                )
            teacher_section = "\n[最近老师互动]\n" + "\n".join(lines) + "\n"

        relationship_section = ""
        if self._factor_graph is not None:
            state = self._build_state_snapshot(pool, profile)
            active_rels = self._factor_graph.get_active_relationships(state)
            if active_rels:
                relationship_section = "\n[当前身心状态联动]\n" + "\n".join(f"- {r}" for r in active_rels) + "\n"

        interaction_section = ""
        active_interactions = pool.get("_active_interactions", [])
        if active_interactions:
            interaction_section = "\n[当前状态联动]\n" + "\n".join(f"- {r}" for r in active_interactions) + "\n"

        relationship_context = ""
        if hasattr(self.agent, "relationship_manager") and self.agent.relationship_manager:
            relationship_context = self.agent.relationship_manager.get_relationship_context()
            if relationship_context:
                relationship_context = f"\n[人际关系]\n{relationship_context}\n"

        mood_text = _mood_desc(float(pool.get("mood", 0.5)))
        anxiety_text = _anxiety_desc(float(pool.get("anxiety_level", 0.5)))
        sleep_text = _sleep_desc(float(pool.get("sleep_hours", 6.5)))
        fatigue_text = _fatigue_desc(float(pool.get("fatigue", 0.35)))

        anxiety_p = float(personality.get("anxiety", 0.5))
        social_p = float(personality.get("social", 0.5))
        discipline_p = float(personality.get("discipline", 0.5))
        personality_desc = []
        if anxiety_p > 0.6:
            personality_desc.append("容易紧张")
        elif anxiety_p < 0.4:
            personality_desc.append("心态平稳")
        if social_p > 0.6:
            personality_desc.append("外向好动")
        elif social_p < 0.4:
            personality_desc.append("内向安静")
        if discipline_p > 0.6:
            personality_desc.append("自律性强")
        elif discipline_p < 0.4:
            personality_desc.append("比较随性")
        personality_text = "、".join(personality_desc) if personality_desc else "普通学生"

        schema_text = _SCHEMA_DEFINITION
        example_text = _EXAMPLE_DECISION

        return (
            f"你是{profile['name']}，{profile.get('background', '')}。\n"
            f"你的目标：{profile.get('goal', '')}\n"
            f"你的核心矛盾：{profile.get('core_conflict', '')}\n"
            f"你的性格特点：{personality_text}\n"
            f"anxiety={float(pool.get('anxiety_level', 0.5)):.2f}\n"
            f"social={social_p:.2f}\n"
            f"discipline={discipline_p:.2f}\n"
            f"{future_section}\n"
            f"[当前状态]\n"
            f"- 距{self._config.narrative.days_until_target}还有 {self.params.days_until_target - int(pool['day'])} 天\n"
            f"- 当前成绩：{pool['score']:.0f} 分\n"
            f"- 心情：{mood_text}\n"
            f"- 状态：{anxiety_text}，{sleep_text}，{fatigue_text}\n"
            f"{subject_section}\n"
            f"{mem_section}"
            f"{teacher_section}"
            f"{relationship_section}"
            f"{interaction_section}"
            f"{relationship_context}"
            f"[今日情况]\n{context}\n\n"
            f"[输出要求]\n"
            f"返回一个 JSON 对象，必须严格符合以下 schema：\n"
            f"{schema_text}\n\n"
            f"示例：\n{example_text}\n\n"
            f"约束：\n"
            f"1. narrative 是 80 字以内的第一人称内心独白，体现性格与核心矛盾。\n"
            f"2. primary_action.type 必须从枚举值中选；method 必须与 type 匹配。\n"
            f"3. emotion_report 反映你做完决定后的内心感受（-1 到 1）。\n"
            f"4. 只返回 JSON，不要任何其他文本或解释。\n"
        )

    # ------------------------------------------------------------------ #
    # 决策应用
    # ------------------------------------------------------------------ #

    def update_from_decision(self, decision: Decision | str, context: str) -> Decision:
        """根据结构化决策更新 agent 状态。"""
        profile = self.agent.profile
        pool = self.agent.custom_data_pool

        if isinstance(decision, str):
            decision = Decision.from_json(
                decision, profile=profile, pool=pool, context=context
            )

        if "anxiety_level" not in pool:
            pool["anxiety_level"] = float(profile.get("personality", {}).get("anxiety", 0.5))
        if "sleep_hours" not in pool:
            pool["sleep_hours"] = 6.5

        pool["day"] = int(pool.get("day", 0)) + 1

        pending_effect = pool.pop("pending_teacher_effect", None) or {}
        for field in ("motivation", "confidence", "teacher_trust", "strategy_clarity",
                      "fatigue", "discipline_risk", "support_need"):
            if field in pending_effect:
                current = float(pool.get(field, 0.5))
                delta = clamp_soft_state_delta(float(pending_effect[field]))
                pool[field] = max(0.0, min(1.0, current + delta))

        deltas = apply_decision_to_pool(
            decision, pool, profile, context,
            exam_keywords=self._config.narrative.exam_context_keywords,
        )
        for key, delta in deltas.items():
            if key == "score_method":
                continue
            self._apply_delta(pool, key, delta)

        mood_inertia = (0.55 - float(pool.get("mood", 0.5))) * 0.08
        if mood_inertia:
            self._apply_delta(pool, "mood", mood_inertia)

        # 焦虑基线回归（向 0.5）：防止焦虑粘滞（此前焦虑只能靠动作下降）
        anxiety_regression = (0.5 - float(pool.get("anxiety_level", 0.5))) * 0.06
        if anxiety_regression:
            self._apply_delta(pool, "anxiety", anxiety_regression)

        # 疲劳基线回归（向 0.35）：疲劳是可恢复资源，不学习也会自然恢复；
        # 此前无回归机制，study 动作持续积累导致疲劳饱和(0.95)、
        # 学习效率被打到 7 折，是长程分数下滑的根源
        fatigue_regression = (0.35 - float(pool.get("fatigue", 0.35))) * 0.12
        if fatigue_regression:
            self._apply_delta(pool, "fatigue", fatigue_regression)

        state_snapshot = self._build_state_snapshot(pool, profile)
        interaction_effects = self._state_interactions.compute_interactions(state_snapshot)
        # 状态联动的 score 影响单独收集（_apply_delta 对 score 是 no-op）
        score_interaction_delta = float(interaction_effects.pop("score", 0.0))
        for target, delta in interaction_effects.items():
            self._apply_delta(pool, target, delta)
        active_rules = self._state_interactions.get_active_rules(state_snapshot)
        if active_rules:
            pool["_active_interactions"] = active_rules

        active_relationships, score_graph_delta = self._apply_factor_graph(pool, profile)
        if active_relationships:
            pool["_active_relationships"] = active_relationships

        # 汇总状态联动 + 因子图对 score 的影响，按各科占比分配
        score_linkage_delta = score_interaction_delta + score_graph_delta
        if score_linkage_delta and hasattr(self.agent, "subject_manager") and self.agent.subject_manager:
            sm = self.agent.subject_manager
            current_total = sm.total_score()
            if current_total > 0:
                for name, subj in sm.subjects.items():
                    share = subj.score / current_total
                    subj.score = max(0.0, min(subj.max_score, subj.score + score_linkage_delta * share))
            pool["score"] = sm.total_score()

        score_min = float(self._score_model.get("score_min", 200.0))
        score_max = float(self._score_model.get("score_max", 750.0))
        old_total = 0.0
        if hasattr(self.agent, "subject_manager") and self.agent.subject_manager:
            old_total = self.agent.subject_manager.total_score()
            soft_state = {
                "motivation": float(pool.get("motivation", 0.6)),
                "confidence": float(pool.get("confidence", 0.55)),
                "fatigue": float(pool.get("fatigue", 0.35)),
                "discipline_risk": float(pool.get("discipline_risk", 0.3)),
                "teacher_trust": float(pool.get("teacher_trust", 0.5)),
                "strategy_clarity": float(pool.get("strategy_clarity", 0.5)),
            }
            self.agent.subject_manager.daily_update(
                decision,
                float(pool["mood"]),
                float(pool.get("anxiety_level", 0.5)),
                float(pool.get("sleep_hours", 6.5)),
                float(pool["study_hours"]),
                self._score_model,
                self._rng,
                soft_state,
            )
            pool["score"] = self.agent.subject_manager.total_score()
            pool["subjects"] = self.agent.subject_manager.to_dict()
            score_delta = self.agent.subject_manager.total_score() - old_total
        else:
            pool["score"] = max(score_min, min(score_max, float(pool["score"]) + 0.5))
            score_delta = 0.5

        pool["score_delta"] = round(score_delta, 4)

        base_hours = float(pool.get("study_hours_base", 8.0))
        current_hours = float(pool.get("study_hours", base_hours))
        if decision.primary_action.type == "study":
            target_hours = base_hours + decision.primary_action.duration_hours - 1.5
        elif decision.primary_action.type == "rest":
            target_hours = base_hours - decision.primary_action.duration_hours * 0.3
        elif decision.primary_action.type == "entertainment":
            target_hours = base_hours - decision.primary_action.duration_hours * 0.5
        elif decision.primary_action.type == "social":
            target_hours = base_hours - decision.primary_action.duration_hours * 0.4
        else:
            target_hours = base_hours
        adjusted_hours = current_hours + (target_hours - current_hours) * 0.4
        pool["study_hours"] = max(4.0, min(12.0, adjusted_hours))

        active_rels = get_active_relationships(decision)
        if active_rels:
            existing = list(pool.get("_active_interactions", []) or [])
            existing.extend(active_rels)
            pool["_active_interactions"] = existing

        return decision

    async def forward(self, context: str) -> Decision:
        profile = self.agent.profile
        pool = self.agent.custom_data_pool

        prompt = self.build_prompt(context)
        try:
            raw = await self.llm.acompletion(prompt)
        except Exception:
            raw = ""

        decision = Decision.from_json(
            raw, profile=profile, pool=pool, context=context,
            valid_subjects=self._config.get_subject_names(),
        )
        return self.update_from_decision(decision, context)

    # ------------------------------------------------------------------ #
    # 内部工具
    # ------------------------------------------------------------------ #

    def _apply_delta(self, pool: dict[str, Any], key: str, delta: float) -> None:
        if abs(delta) < 1e-9:
            return
        if key == "sleep":
            current = float(pool.get("sleep_hours", 6.5))
            pool["sleep_hours"] = max(4.5, min(8.5, current + delta))
        elif key == "score":
            pass  # score 由 subject_manager 管理
        elif key == "social":
            pass  # social 是 personality 不变
        else:
            current = float(pool.get(key, 0.5))
            lo, hi = CLAMP_RANGES.get(key, (0.0, 1.0))
            pool[key] = max(lo, min(hi, current + delta))


# ---------------------------------------------------------------------- #
# Prompt 文本工具
# ---------------------------------------------------------------------- #

def _mood_desc(val: float) -> str:
    if val >= 0.8: return "心情很好"
    if val >= 0.6: return "心情还不错"
    if val >= 0.4: return "心情一般"
    if val >= 0.2: return "心情不太好"
    return "心情很低落"


def _anxiety_desc(val: float) -> str:
    if val >= 0.8: return "非常焦虑"
    if val >= 0.6: return "有点焦虑"
    if val >= 0.4: return "比较平静"
    if val >= 0.2: return "很放松"
    return "完全没有压力"


def _sleep_desc(val: float) -> str:
    if val >= 8: return "睡得很充足"
    if val >= 7: return "睡得还不错"
    if val >= 6: return "睡得一般"
    if val >= 5: return "没怎么睡好"
    return "严重失眠"


def _fatigue_desc(val: float) -> str:
    if val >= 0.8: return "累得不行"
    if val >= 0.6: return "有点疲惫"
    if val >= 0.4: return "精力还行"
    if val >= 0.2: return "精力充沛"
    return "满血复活"


_SCHEMA_DEFINITION = """{
  "narrative": "string, 80字以内第一人称内心独白",
  "primary_action": {
    "type": "study | social | rest | entertainment | stress_release | negative | superstition",
    "subject": "chinese | math | english | physics | chemistry | biology | null",
    "method": "见下方 method 枚举",
    "duration_hours": "number, 0.5-4.0",
    "intensity": "number, 0.0-1.0",
    "target_peer_id": "string | null"
  },
  "secondary_action": "同 primary_action 结构或 null",
  "emotion_report": {
    "mood_shift": "number, -1.0 to 1.0",
    "anxiety_shift": "number, -1.0 to 1.0",
    "fatigue_shift": "number, -1.0 to 1.0"
  },
  "reflection": "string, 简短反思",
  "future_memory_referenced": "boolean"
}

method 枚举（按 type 分组）：
- study: review_errors, drill_practice, review_notes, targeted_practice, summarize, ask_peer, ask_teacher, free_study
- social: chat, gathering, make_friends
- rest: sleep, relax, do_nothing
- entertainment: games, video, novel, music
- stress_release: exercise, walk, sports
- negative: give_up, breakdown, cheat
- superstition: pray, luck"""


_EXAMPLE_DECISION = """{
  "narrative": "我是陈明，今天先复盘昨天数学错题，再做同类题巩固，避免重蹈覆辙。",
  "primary_action": {
    "type": "study",
    "subject": "math",
    "method": "review_errors",
    "duration_hours": 1.5,
    "intensity": 0.7,
    "target_peer_id": null
  },
  "secondary_action": null,
  "emotion_report": {
    "mood_shift": 0.02,
    "anxiety_shift": -0.02,
    "fatigue_shift": 0.03
  },
  "reflection": "巩固薄弱点是当务之急",
  "future_memory_referenced": false
}"""
