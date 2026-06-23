from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from v1.teacher.interaction import clamp_soft_state_delta
from v1.simulation.state_interactions import StateInteractionSystem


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
        factor_graph: Any | None = None,
    ) -> None:
        self.llm = llm
        self.agent = agent
        self.params = params or StudyBlockParams()
        self._rng = random.Random(rng_seed)
        self._score_model = score_model or {}
        self._factor_graph = factor_graph
        self._state_interactions = StateInteractionSystem()

    def _build_state_snapshot(self, pool: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        """构建因子关系图所需的状态快照。"""
        personality = profile.get("personality", {})
        # 计算成绩趋势（最近几天的变化）
        score_history = pool.get("_score_history", [])
        score_trend = 0.0
        if len(score_history) >= 3:
            recent = score_history[-3:]
            score_trend = recent[-1] - recent[0]

        # 计算考试临近度
        day = int(pool.get("day", 0))
        days_until = max(0, self.params.days_until_gaokao - day)
        exam_proximity = max(0, 1.0 - days_until / 365.0)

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

    def _apply_factor_graph(
        self,
        pool: dict[str, Any],
        profile: dict[str, Any],
    ) -> list[str]:
        """应用因子关系图的影响，返回激活的关系描述。"""
        if self._factor_graph is None:
            return []

        state = self._build_state_snapshot(pool, profile)
        influences = self._factor_graph.compute_influences(state)

        # 应用影响到 pool
        for factor, delta in influences.items():
            if factor == "sleep":
                current = float(pool.get("sleep_hours", 6.5))
                pool["sleep_hours"] = max(4.5, min(8.5, current + delta))
            elif factor == "score":
                # score 影响记录为趋势，不直接改分数（由 daily_update 处理）
                pass
            elif factor == "mood":
                current = float(pool.get("mood", 0.5))
                pool["mood"] = max(0.2, min(0.95, current + delta))
            elif factor == "anxiety":
                current = float(pool.get("anxiety_level", 0.5))
                pool["anxiety_level"] = max(0.05, min(0.95, current + delta))
            elif factor == "fatigue":
                current = float(pool.get("fatigue", 0.35))
                pool["fatigue"] = max(0.0, min(0.95, current + delta))
            elif factor == "motivation":
                current = float(pool.get("motivation", 0.6))
                pool["motivation"] = max(0.1, min(0.95, current + delta))
            elif factor == "confidence":
                current = float(pool.get("confidence", 0.55))
                pool["confidence"] = max(0.1, min(0.95, current + delta))

        # 记录成绩历史（用于计算趋势）
        score_history = pool.get("_score_history", [])
        score_history.append(float(pool.get("score", 500)))
        pool["_score_history"] = score_history[-10:]  # 保留最近10天

        return self._factor_graph.get_active_relationships(state)

    def build_prompt(self, context: str) -> str:
        """构建 LLM prompt（用于批量请求）。"""
        profile = self.agent.profile
        pool = self.agent.custom_data_pool
        personality = profile.get("personality", {})
        if "anxiety_level" not in pool:
            pool["anxiety_level"] = float(personality.get("anxiety", 0.5))
        if "sleep_hours" not in pool:
            pool["sleep_hours"] = 6.5

        future_mem = pool.get("future_memory") or ""
        future_section = f"\n【来自未来的记忆】\n{future_mem}" if future_mem else ""

        subject_section = ""
        if hasattr(self.agent, 'subject_manager') and self.agent.subject_manager:
            sm = self.agent.subject_manager
            subject_lines = []
            for name in sm.SUBJECTS:
                s = sm.subjects[name]
                weak_mark = " [弱科]" if s.is_weak else ""
                subject_lines.append(f"  {name}: {s.score:.1f}/{s.max_score}{weak_mark}")
            subject_section = "\n各科状态：\n" + "\n".join(subject_lines) + "\n"

        mem_section = ""
        if hasattr(self.agent, 'memory') and hasattr(self.agent.memory, 'build_context_for_prompt'):
            current_day = int(pool.get('day', 0))
            mem_context = self.agent.memory.build_context_for_prompt(context, current_day)
            if mem_context:
                mem_section = f"\n{mem_context}\n"

        teacher_section = ""
        recent_teacher = pool.get("recent_teacher_interactions") or []
        if recent_teacher:
            lines = []
            for event in recent_teacher[-3:]:
                lines.append(f"- {event.get('teacher_role', '老师')}（{event.get('scope', 'individual')}）: {event.get('message', '')}")
            teacher_section = "\n最近老师互动：\n" + "\n".join(lines) + "\n"

        # 因子关系上下文
        relationship_section = ""
        if self._factor_graph is not None:
            state = self._build_state_snapshot(pool, profile)
            active_rels = self._factor_graph.get_active_relationships(state)
            if active_rels:
                relationship_section = "\n当前身心状态联动：\n" + "\n".join(f"- {r}" for r in active_rels) + "\n"

        # 状态联动上下文
        interaction_section = ""
        active_interactions = pool.get("_active_interactions", [])
        if active_interactions:
            interaction_section = "\n当前状态联动：\n" + "\n".join(f"- {r}" for r in active_interactions) + "\n"

        # 人际关系上下文
        relationship_context = ""
        if hasattr(self.agent, 'relationship_manager') and self.agent.relationship_manager:
            relationship_context = self.agent.relationship_manager.get_relationship_context()
            if relationship_context:
                relationship_context = f"\n{relationship_context}\n"

        # 将数值指标转换为自然语言描述
        def _mood_desc(val):
            if val >= 0.8: return "心情很好"
            if val >= 0.6: return "心情还不错"
            if val >= 0.4: return "心情一般"
            if val >= 0.2: return "心情不太好"
            return "心情很低落"

        def _anxiety_desc(val):
            if val >= 0.8: return "非常焦虑"
            if val >= 0.6: return "有点焦虑"
            if val >= 0.4: return "比较平静"
            if val >= 0.2: return "很放松"
            return "完全没有压力"

        def _sleep_desc(val):
            if val >= 8: return "睡得很充足"
            if val >= 7: return "睡得还不错"
            if val >= 6: return "睡得一般"
            if val >= 5: return "没怎么睡好"
            return "严重失眠"

        def _fatigue_desc(val):
            if val >= 0.8: return "累得不行"
            if val >= 0.6: return "有点疲惫"
            if val >= 0.4: return "精力还行"
            if val >= 0.2: return "精力充沛"
            return "满血复活"

        mood_text = _mood_desc(float(pool.get('mood', 0.5)))
        anxiety_text = _anxiety_desc(float(pool.get('anxiety_level', 0.5)))
        sleep_text = _sleep_desc(float(pool.get('sleep_hours', 6.5)))
        fatigue_text = _fatigue_desc(float(pool.get('fatigue', 0.35)))

        # 性格描述
        anxiety_p = float(personality.get('anxiety', 0.5))
        social_p = float(personality.get('social', 0.5))
        discipline_p = float(personality.get('discipline', 0.5))
        personality_desc = []
        if anxiety_p > 0.6: personality_desc.append("容易紧张")
        elif anxiety_p < 0.4: personality_desc.append("心态平稳")
        if social_p > 0.6: personality_desc.append("外向好动")
        elif social_p < 0.4: personality_desc.append("内向安静")
        if discipline_p > 0.6: personality_desc.append("自律性强")
        elif discipline_p < 0.4: personality_desc.append("比较随性")
        personality_text = "、".join(personality_desc) if personality_desc else "普通学生"

        return (
            f"你是{profile['name']}，{profile.get('background', '')}。\n"
            f"你的目标：{profile.get('goal', '')}\n"
            f"你的核心矛盾：{profile.get('core_conflict', '')}\n"
            f"你的性格特点：{personality_text}\n"
            f"{future_section}\n"
            f"当前状态：\n"
            f"- 距高考还有 {self.params.days_until_gaokao - int(pool['day'])} 天\n"
            f"- 当前成绩：{pool['score']:.0f} 分\n"
            f"- 心情：{_mood_desc(float(pool.get('mood', 0.5)))}\n"
            f"- 状态：{_anxiety_desc(float(pool.get('anxiety_level', 0.5)))}，{_sleep_desc(float(pool.get('sleep_hours', 6.5)))}，{_fatigue_desc(float(pool.get('fatigue', 0.35)))}\n"
            f"{subject_section}\n"
            f"{mem_section}"
            f"{teacher_section}"
            f"{relationship_section}"
            f"{interaction_section}"
            f"{relationship_context}"
            f"今日情况：{context}\n"
            f"【重要指令】\n"
            f"1. 直接输出你的回答，不要任何思考过程或分析；\n"
            f"2. 必须是第一人称，像在写日记或跟朋友聊天；\n"
            f"3. 必须体现你的核心矛盾和性格特点，让回答有个人特色；\n"
            f"4. 不能使用泛化模板句（如'优先修正薄弱科目，减少内耗'）；\n"
            f"5. 严格禁止：回答中不能出现任何数字（包括小数、百分比、分数值）；\n"
            f"6. 严格禁止：不能说'焦虑指数'、'情绪值'、'信心分数'、'压力值'等任何带数字的表述；\n"
            f"7. 用自然的内心独白表达感受，比如'有点烦'、'状态不错'、'提不起劲'、'心里慌'；\n"
            f"8. 给出一个今天可执行的具体动作，要具体到做什么、怎么做；\n"
            f"9. 可以表达矛盾心理（比如'想学又想玩'）、犹豫不决、突然的想法等真实心理；\n"
            f"10. 80字以内。"
        )

    def update_from_decision(self, decision: str, context: str) -> str:
        """根据决策更新 agent 状态（用于批量请求）。"""
        profile = self.agent.profile
        pool = self.agent.custom_data_pool

        if not str(decision or "").strip():
            decision = self._fallback_decision(profile, pool, context)

        if "anxiety_level" not in pool:
            pool["anxiety_level"] = float(profile.get("personality", {}).get("anxiety", 0.5))
        if "sleep_hours" not in pool:
            pool["sleep_hours"] = 6.5

        pool["day"] = int(pool.get("day", 0)) + 1

        # Apply bounded teacher soft-state effects
        pending_effect = pool.pop("pending_teacher_effect", None) or {}
        for field in ["motivation", "confidence", "teacher_trust", "strategy_clarity", "fatigue", "discipline_risk", "support_need"]:
            if field in pending_effect:
                current = float(pool.get(field, 0.5))
                delta = clamp_soft_state_delta(float(pending_effect[field]))
                pool[field] = max(0.0, min(1.0, current + delta))

        # 更新软状态
        self._update_soft_state(decision, pool, profile)

        mood = float(pool["mood"]) + self._mood_delta(decision, context)
        mood += (0.55 - mood) * 0.08
        pool["mood"] = max(0.2, min(0.95, mood))
        pool["anxiety_level"] = max(0.05, min(0.95, float(pool["anxiety_level"]) + self._anxiety_delta(decision, context)))
        pool["sleep_hours"] = max(4.5, min(8.5, float(pool["sleep_hours"]) + self._sleep_delta(pool, context)))

        # 应用状态联动系统
        state_snapshot = self._build_state_snapshot(pool, profile)
        interaction_effects = self._state_interactions.compute_interactions(state_snapshot)

        # 应用联动影响
        for target, delta in interaction_effects.items():
            if target == "sleep":
                pool["sleep_hours"] = max(4.5, min(8.5, float(pool.get("sleep_hours", 6.5)) + delta))
            elif target == "mood":
                pool["mood"] = max(0.2, min(0.95, float(pool.get("mood", 0.5)) + delta))
            elif target == "anxiety":
                pool["anxiety_level"] = max(0.05, min(0.95, float(pool.get("anxiety_level", 0.5)) + delta))
            elif target == "fatigue":
                pool["fatigue"] = max(0.0, min(0.95, float(pool.get("fatigue", 0.3)) + delta))
            elif target == "motivation":
                pool["motivation"] = max(0.1, min(0.95, float(pool.get("motivation", 0.6)) + delta))
            elif target == "score":
                # 分数影响记录为趋势，不直接改分数
                pass

        # 记录激活的联动规则
        active_rules = self._state_interactions.get_active_rules(state_snapshot)
        if active_rules:
            pool["_active_interactions"] = active_rules

        # 应用因子关系图的联动影响
        active_relationships = self._apply_factor_graph(pool, profile)
        if active_relationships:
            pool["_active_relationships"] = active_relationships
        score_min = float(self._score_model.get("score_min", 200.0))
        score_max = float(self._score_model.get("score_max", 750.0))
        pool["score"] = max(score_min, min(score_max, float(pool["score"]) + self._score_delta(pool, decision)))

        base_hours = float(pool.get("study_hours_base", 8.0))
        current_hours = float(pool.get("study_hours", base_hours))
        adjusted_hours = current_hours + (base_hours - current_hours) * 0.2
        pool["study_hours"] = max(4.0, min(12.0, adjusted_hours))

        return decision

    async def forward(self, context: str) -> str:
        profile = self.agent.profile
        pool = self.agent.custom_data_pool

        prompt = self.build_prompt(context)

        try:
            decision = await self.llm.acompletion(prompt)
        except Exception:
            decision = self._fallback_decision(profile, pool, context)

        return self.update_from_decision(decision, context)

    def _update_soft_state(self, decision: str, pool: dict[str, Any], profile: dict[str, Any]) -> None:
        """根据决策更新软状态（动机、信心、疲劳等）。"""
        personality = profile.get("personality", {})
        resilience = float(personality.get("resilience", 0.5))
        discipline = float(personality.get("discipline", 0.5))
        social = float(personality.get("social", 0.5))

        # 动机变化
        motivation_delta = 0.0
        if any(word in decision for word in ["坚持", "专注", "努力", "奋斗", "相信"]):
            motivation_delta += 0.02
        if any(word in decision for word in ["放弃", "摆烂", "无力", "崩溃"]):
            motivation_delta -= 0.03
        if any(word in decision for word in ["进步", "突破", "提高"]):
            motivation_delta += 0.03
        pool["motivation"] = max(0.1, min(0.95, float(pool.get("motivation", 0.6)) + motivation_delta))

        # 信心变化
        confidence_delta = 0.0
        if any(word in decision for word in ["进步", "突破", "相信", "掌握"]):
            confidence_delta += 0.025
        if any(word in decision for word in ["失败", "退步", "不会", "不懂", "焦虑"]):
            confidence_delta -= 0.02
        # 韧性缓冲信心下降
        if confidence_delta < 0:
            confidence_delta *= (1.0 - resilience * 0.4)
        pool["confidence"] = max(0.1, min(0.95, float(pool.get("confidence", 0.55)) + confidence_delta))

        # 疲劳变化
        fatigue_delta = 0.0
        if any(word in decision for word in ["通宵", "熬夜", "刷题", "做题", "学习"]):
            fatigue_delta += 0.03
        if any(word in decision for word in ["休息", "睡觉", "补觉", "放松", "散步", "运动"]):
            fatigue_delta -= 0.04
        if any(word in decision for word in ["发呆", "走神", "游戏", "视频"]):
            fatigue_delta -= 0.02
        # 疲劳自然衰减
        fatigue_delta -= 0.01
        pool["fatigue"] = max(0.0, min(0.95, float(pool.get("fatigue", 0.35)) + fatigue_delta))

        # 自律风险变化（低值=高自律）
        discipline_delta = 0.0
        if any(word in decision for word in ["计划", "整理", "复盘", "总结", "规律"]):
            discipline_delta -= 0.015
        if any(word in decision for word in ["摆烂", "拖延", "放弃", "游戏", "视频"]):
            discipline_delta += 0.02
        # 习惯养成: 高自律的人更容易保持
        if float(pool.get("discipline_risk", 0.3)) < 0.3:
            discipline_delta -= 0.005
        pool["discipline_risk"] = max(0.05, min(0.9, float(pool.get("discipline_risk", 0.3)) + discipline_delta))

        # 策略清晰度变化
        strategy_delta = 0.0
        if any(word in decision for word in ["计划", "整理", "复盘", "总结", "专项", "针对性"]):
            strategy_delta += 0.02
        if any(word in decision for word in ["盲刷", "随机", "随便", "无目的"]):
            strategy_delta -= 0.02
        pool["strategy_clarity"] = max(0.1, min(0.95, float(pool.get("strategy_clarity", 0.5)) + strategy_delta))

    def _fallback_decision(self, profile: dict[str, Any], pool: dict[str, Any], context: str) -> str:
        name = str(profile.get("name", "我"))
        weak_subject = "数学"
        if "英语" in context:
            weak_subject = "英语"
        elif "物理" in context:
            weak_subject = "物理"
        elif "语文" in context:
            weak_subject = "语文"
        study_hours = float(pool.get("study_hours", 8.0))
        minutes = 45 if study_hours >= 7 else 30
        return f"我是{name}，先用{minutes}分钟复盘{weak_subject}错题，再做同类3题并记录1条改进点。"

    def _mood_delta(self, decision: str, context: str = "") -> float:
        pool = self.agent.custom_data_pool
        profile = self.agent.profile
        personality = profile.get("personality", {})
        current_mood = float(pool.get("mood", 0.5))
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        fatigue = float(pool.get("fatigue", 0.35))
        social = float(personality.get("social", 0.5))
        resilience = float(personality.get("resilience", 0.5))

        # 情绪惯性: 情绪倾向于保持当前状态
        mood_inertia = (0.5 - current_mood) * 0.05

        # 正面情绪行为
        positive = ["专注", "坚持", "进步", "突破", "相信", "放松", "开心", "愉快", "散步", "聊天", "聚会", "听音乐", "运动", "睡觉", "补觉", "请教", "去老师办公室", "总结", "整理", "复盘"]
        # 负面情绪行为
        negative = ["放弃", "焦虑", "崩溃", "失眠", "无力", "担心", "害怕", "紧张", "自责", "后悔", "撕书", "摔东西", "哭"]
        # 中国高中特有但情绪中性或轻微正面（压力释放）
        stress_release = ["课间操", "跑操", "打球", "运动", "食堂排队背书", "午休打球", "课间聊天", "抄笔记", "借笔记", "听音乐"]
        # 娱乐活动（短期提升情绪，可能有罪恶感）
        entertainment = ["发呆", "走神", "看小说", "玩游戏", "刷视频", "追剧", "玩手机游戏", "逛街", "看电影", "和朋友聚餐"]
        # 迷信行为（心理安慰，短期正面）
        superstition = ["拜神", "求好运", "转发锦鲤"]
        # 社交互动
        social_activities = ["聊天", "聚会", "朋友", "同学", "同桌"]

        # 基础情绪变化
        positive_score = sum(1 for w in positive if w in decision)
        negative_score = sum(1 for w in negative if w in decision)
        base_delta = (positive_score - negative_score) * 0.03

        # 压力释放活动: 根据社交属性调整效果
        stress_release_score = sum(1 for w in stress_release if w in decision)
        stress_delta = stress_release_score * 0.02 * (1.0 + social * 0.3)

        # 娱乐活动: 短期提升但可能有罪恶感
        entertainment_delta = 0.0
        if any(w in decision for w in entertainment):
            # 社交属性高的人娱乐后罪恶感低
            guilt_factor = max(0.3, 1.0 - social * 0.5)
            # 焦虑高的人娱乐后罪恶感更强
            anxiety_guilt = anxiety * 0.3 if anxiety > 0.6 else 0.0
            entertainment_delta = 0.04 * (1.0 - guilt_factor - anxiety_guilt)

        # 迷信行为: 心理安慰效果，焦虑越高效果越明显
        superstition_delta = 0.0
        if any(w in decision for w in superstition):
            superstition_delta = 0.025 * (1.0 + anxiety * 0.5)

        # 社交互动: 根据社交属性调整
        social_delta = 0.0
        if any(w in decision for w in social_activities):
            social_delta = 0.02 * social

        # 睡眠影响: 睡眠不足降低情绪
        sleep_mood_effect = 0.0
        if sleep_hours < 5.5:
            sleep_mood_effect = -0.04
        elif sleep_hours < 6.5:
            sleep_mood_effect = -0.02
        elif sleep_hours > 7.5:
            sleep_mood_effect = 0.02

        # 疲劳影响: 高疲劳降低情绪
        fatigue_mood_effect = -fatigue * 0.03

        # 焦虑影响: 高焦虑降低情绪
        anxiety_mood_effect = 0.0
        if anxiety > 0.7:
            anxiety_mood_effect = -(anxiety - 0.7) * 0.1

        # 韧性加成: 高韧性的人情绪恢复更快
        resilience_bonus = 0.0
        if current_mood < 0.4:
            resilience_bonus = resilience * 0.02

        # 考试压力: 考试期间情绪波动更大
        exam_stress = 0.0
        if any(word in context for word in ["月考", "期中", "一模", "二模", "高考"]):
            exam_stress = -0.02 * (1.0 - resilience * 0.5)

        total_delta = (
            mood_inertia
            + base_delta
            + stress_delta
            + entertainment_delta
            + superstition_delta
            + social_delta
            + sleep_mood_effect
            + fatigue_mood_effect
            + anxiety_mood_effect
            + resilience_bonus
            + exam_stress
        )

        return total_delta

    def _score_delta(self, pool: dict[str, Any], decision: str) -> float:
        if hasattr(self.agent, 'subject_manager') and self.agent.subject_manager:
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
            return self.agent.subject_manager.total_score() - old_total
        mood = float(pool["mood"])
        study_hours = float(pool["study_hours"])
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        current_score = float(pool.get("score", 500.0))
        day = int(pool.get("day", 0))
        method_factor = self._method_factor(decision)
        sleep_factor = 0.8 if sleep_hours < 5.8 else (1.0 if sleep_hours < 7.2 else 1.08)
        anxiety_penalty_scale = float(self._score_model.get("anxiety_penalty_scale", 0.7))
        anxiety_penalty = max(0.0, anxiety - 0.6) * anxiety_penalty_scale
        score_ceiling_factor = max(0.18, (760.0 - current_score) / 360.0)
        mood_weight = float(self._score_model.get("mood_weight", 0.6))
        method_weight = float(self._score_model.get("method_weight", 0.4))
        model_gain = float(self._score_model.get("daily_gain_scale", 0.08))
        noise_sigma = float(self._score_model.get("daily_noise_sigma", 0.5))

        # === Systematic review bonus ===
        # As the year progresses, systematic review improves scores
        days_total = self.params.days_until_gaokao
        progress = day / max(days_total, 1)

        # Systematic review bonus: starts small, grows, then plateaus
        if progress < 0.3:  # First 3 months: foundation building
            sys_bonus = progress * 0.15  # 0 to 0.045
        elif progress < 0.7:  # Mid term: systematization
            sys_bonus = 0.045 + (progress - 0.3) * 0.4  # 0.045 to 0.205
        else:  # Final sprint: review plateau, test-taking skills
            sys_bonus = 0.205 + (progress - 0.7) * 0.1  # 0.205 to 0.235

        base = (
            (mood * mood_weight + method_factor * method_weight + sys_bonus)
            * study_hours
            * model_gain
            * sleep_factor
            * score_ceiling_factor
            - anxiety_penalty
        )
        noise = self._rng.gauss(0, noise_sigma)
        return base + noise

    def _anxiety_delta(self, decision: str, context: str) -> float:
        pool = self.agent.custom_data_pool
        profile = self.agent.profile
        personality = profile.get("personality", {})
        current_anxiety = float(pool.get("anxiety_level", 0.5))
        baseline_anxiety = float(personality.get("anxiety", 0.5))
        resilience = float(personality.get("resilience", 0.5))
        social = float(personality.get("social", 0.5))
        discipline = float(personality.get("discipline", 0.5))
        days_until_gaokao = self.params.days_until_gaokao
        day = int(pool.get("day", 0))
        mood = float(pool.get("mood", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))

        # 均值回归: 焦虑自然回归基线
        reversion_speed = 0.08
        mean_reversion = (baseline_anxiety - current_anxiety) * reversion_speed

        delta = mean_reversion

        # 适度焦虑效应: 适度焦虑提升专注力（倒U型）
        optimal_anxiety = 0.45
        if abs(current_anxiety - optimal_anxiety) < 0.15:
            # 在最优区间内，焦虑稳定
            delta *= 0.5

        # 考试事件: 焦虑增加（边际递减）
        if any(word in context for word in ["月考", "期中", "一模", "二模", "高考"]):
            exam_anxiety = 0.05 * (1.0 - current_anxiety * 0.5)
            # 高韧性缓解考试焦虑
            exam_anxiety *= (1.0 - resilience * 0.4)
            delta += exam_anxiety

        # 学习行为: 有效学习降低焦虑
        effective_study = ["复盘", "拆解", "计划", "坚持", "专注", "整理", "总结", "请教", "专项"]
        if any(word in decision for word in effective_study):
            study_relief = 0.04
            # 高自律的人学习后焦虑降低更多
            study_relief *= (1.0 + discipline * 0.3)
            delta -= study_relief

        # 负面情绪: 焦虑增加（韧性缓冲）
        negative_emotions = ["崩溃", "无力", "放弃", "焦虑", "担心", "紧张"]
        if any(word in decision for word in negative_emotions):
            negative_impact = 0.06 * (1.0 - current_anxiety * 0.3)
            negative_impact *= (1.0 - resilience * 0.5)
            delta += negative_impact

        # 娱乐负罪感: 个体差异化
        entertainment_guilt = ["游戏", "玩游戏", "刷视频", "追剧", "看小说", "发呆", "走神", "逛街"]
        if any(word in decision for word in entertainment_guilt):
            true_relaxation = ["散步", "听音乐", "运动", "跑步", "聊天", "朋友"]
            if not any(word in decision for word in true_relaxation):
                # 社交属性高的人娱乐后罪恶感低
                guilt_factor = max(0.3, 1.0 - social * 0.4)
                # 焦虑高的人罪恶感更强
                anxiety_amplifier = 1.0 + max(0, current_anxiety - 0.5) * 0.5
                guilt_delta = 0.02 * guilt_factor * anxiety_amplifier
                delta += guilt_delta

        # 真正放松: 有效降低焦虑
        true_relaxation = ["散步", "听音乐", "运动", "跑步", "聊天", "朋友"]
        if any(word in decision for word in true_relaxation):
            relaxation_relief = 0.03
            # 社交属性高的人放松效果更好
            relaxation_relief *= (1.0 + social * 0.3)
            delta -= relaxation_relief

        # 睡眠影响: 睡眠不足增加焦虑
        if sleep_hours < 5.5:
            delta += 0.03
        elif sleep_hours < 6.5:
            delta += 0.01
        elif sleep_hours > 7.5:
            delta -= 0.01

        # 情绪影响: 低情绪增加焦虑
        if mood < 0.4:
            delta += 0.02
        elif mood > 0.7:
            delta -= 0.01

        # 考前焦虑峰值: 非线性增长
        days_to_gaokao = max(0, days_until_gaokao - day)
        if 0 < days_to_gaokao <= 60:
            # 指数增长而非线性
            urgency = (60 - days_to_gaokao) / 60
            exam_pressure = 0.005 * urgency ** 1.5
            # 只有在焦虑不高时才增加
            if current_anxiety < 0.85:
                delta += exam_pressure

        # 社交支持: 高社交属性的人焦虑更稳定
        social_stability = social * 0.01
        delta -= social_stability

        return delta

    def _sleep_delta(self, pool: dict[str, Any], context: str) -> float:
        anxiety = float(pool.get("anxiety_level", 0.5))
        mood = float(pool.get("mood", 0.5))
        fatigue = float(pool.get("fatigue", 0.35))
        study_hours = float(pool.get("study_hours", 8.0))
        current_sleep = float(pool.get("sleep_hours", 6.5))
        profile = self.agent.profile
        personality = profile.get("personality", {})
        resilience = float(personality.get("resilience", 0.5))
        discipline = float(personality.get("discipline", 0.5))

        # 基础睡眠趋势: 回归健康睡眠
        healthy_sleep = 7.0
        base = (healthy_sleep - current_sleep) * 0.1

        # 焦虑影响: 高焦虑降低睡眠质量
        if anxiety > 0.7:
            base -= 0.15 * (anxiety - 0.7)
        elif anxiety > 0.6:
            base -= 0.05 * (anxiety - 0.6)

        # 情绪影响: 低情绪影响睡眠
        if mood < 0.4:
            base -= 0.1
        elif mood < 0.5:
            base -= 0.05

        # 疲劳影响: 高疲劳可能改善睡眠（身体需要恢复）
        if fatigue > 0.7:
            base += 0.1
        elif fatigue > 0.5:
            base += 0.05

        # 学习时长影响: 过长学习时间影响睡眠
        if study_hours > 10:
            base -= 0.15
        elif study_hours > 9:
            base -= 0.08

        # 考前压力
        if "考前一周" in context or "高考前夜" in context:
            base -= 0.3
        elif any(word in context for word in ["月考", "期中", "一模", "二模"]):
            base -= 0.1

        # 假期恢复
        if "周日小假" in context or "月假" in context:
            base += 0.25
            # 高韧性的人假期恢复更好
            base += resilience * 0.1

        # 作业压力
        if "作业太多" in context or "通宵" in pool.get("last_decision", ""):
            base -= 0.4

        # 体育活动: 有助于睡眠
        if any(word in context for word in ["体育课", "运动", "打球", "跑操"]):
            base += 0.08

        # 天气影响
        if any(word in context for word in ["暴雨", "大雪", "雾霾"]):
            base -= 0.05

        # 生理状态
        if any(word in context for word in ["失眠", "发烧", "肚子疼", "牙疼"]):
            base -= 0.2

        # 自律影响: 高自律的人有更规律的作息
        base += discipline * 0.05

        # 韧性影响: 高韧性的人压力下睡眠更稳定
        if anxiety > 0.6:
            base += resilience * 0.05

        noise = self._rng.gauss(0, 0.05)
        return base + noise

    def _method_factor(self, decision: str) -> float:
        # 高效学习行为
        high_efficiency = ["复盘", "错题", "拆解", "计划", "弱科", "规律", "整理", "总结", "请教", "专项", "请教同学", "去老师办公室"]
        # 中等学习行为（中国高中特有）
        medium_study = ["抄作业", "对答案", "问同学作业", "抄笔记", "借笔记", "参加补习班", "考前突击", "通宵复习", "刷题", "做题", "练习", "看书", "学习", "自习", "复习"]
        # 课间活动（对分数帮助小但对身心有益）
        break_activity = ["课间操", "跑操", "打球", "运动", "食堂排队背书", "午休打球", "晚自习偷看课外书", "课间聊天"]
        # 低效率/娱乐行为（对分数提升帮助不大）
        low_efficiency = ["发呆", "走神", "睡觉", "小说", "漫画", "游戏", "视频", "追剧", "聊天", "散步", "音乐", "娱乐", "玩手机游戏", "刷视频", "看小说", "听音乐"]
        # 负面行为
        negative = ["盲刷", "摆烂", "拖延", "随机", "放弃", "崩溃", "撕书", "摔东西", "哭"]
        # 迷信行为（对分数无帮助）
        superstition = ["拜神", "求好运", "转发锦鲤"]

        score = 0.5
        # 高效学习行为加分
        score += sum(0.08 for w in high_efficiency if w in decision)
        # 中等学习行为加分（如果没同时有高效行为）
        if any(w in decision for w in medium_study) and not any(w in decision for w in high_efficiency):
            score += 0.04
        # 课间活动（轻微减分或略增，取决于类型）
        if any(w in decision for w in ["课间操", "跑操", "打球", "运动"]):
            score += 0.02  # 运动对身心有益，略有帮助
        elif any(w in decision for w in break_activity):
            score -= 0.02  # 其他课间活动略微减分
        # 低效率/娱乐行为减分
        score -= sum(0.10 for w in low_efficiency if w in decision)
        # 迷信行为（无助于分数）
        if any(w in decision for w in superstition):
            score -= 0.05
        # 严重负面行为大幅减分
        score -= sum(0.15 for w in negative if w in decision)

        return max(0.1, min(1.2, score))
