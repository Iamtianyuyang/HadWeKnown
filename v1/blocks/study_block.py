from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from v1.teacher.interaction import clamp_soft_state_delta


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
            mem_context = self.agent.memory.build_context_for_prompt(context)
            if mem_context:
                mem_section = f"\n{mem_context}\n"

        teacher_section = ""
        recent_teacher = pool.get("recent_teacher_interactions") or []
        if recent_teacher:
            lines = []
            for event in recent_teacher[-3:]:
                lines.append(f"- {event.get('teacher_role', '老师')}（{event.get('scope', 'individual')}）: {event.get('message', '')}")
            teacher_section = "\n最近老师互动：\n" + "\n".join(lines) + "\n"

        return (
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
            f"- 今日计划学习时长：{pool['study_hours']} 小时\n"
            f"{subject_section}\n"
            f"{mem_section}"
            f"{teacher_section}"
            f"今日情况：{context}\n"
            f"【重要指令】\n"
            f"1. 直接输出你的回答，不要任何思考过程或分析；\n"
            f"2. 必须是第一人称；\n"
            f"3. 必须体现你的核心矛盾和至少一个性格参数；\n"
            f"4. 不能使用泛化模板句（如'优先修正薄弱科目，减少内耗'）；\n"
            f"5. 给出一个今天可执行的具体动作（可以是学习、课堂小动作、娱乐放松等）；\n"
            f"   可选的动作类型：\n"
            f"   - 学习类：复盘错题、专项练习、整理笔记、刷题、请教同学、抄作业、对答案、问同学作业、去老师办公室问题、抄笔记、借笔记、参加补习班、考前突击复习、通宵复习\n"
            f"   - 课堂类：发呆走神、传纸条、课上睡觉、偷偷看小说、戴耳机听音乐、课间趴桌子睡觉、偷偷吃零食、写便利贴、偷偷带手机、撕书、摔东西、哭、转笔、打瞌睡、偷看手机、吃零食、传纸条、照镜子、修指甲\n"
            f"   - 课间类：课间操、跑操、打球、运动、食堂排队时背书、午休时间打球、晚自习偷看课外书、课间聊天、上厕所、去小卖部、趴桌子休息、和同桌聊天、借修正液、去办公室交作业\n"
            f"   - 娱乐类：玩手机游戏、看电影、和朋友聚餐、周末逛街、刷视频、追剧、看小说、听音乐、吃泡面、喝奶茶、吃零食、聊八卦、聊明星、讨论游戏\n"
            f"   - 迷信类：考试前拜神、求好运、转发锦鲤、穿幸运色衣服、带护身符、考前不洗头\n"
            f"   - 休息类：补觉睡觉、校园散步、听听音乐、什么也不做、趴桌子休息、发呆、看窗外、发白日梦\n"
            f"   - 状态类：困倦、饥饿、生病、头晕、肚子疼、来例假、感冒、发烧、牙疼\n"
            f"6. 80字以内。"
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

        mood = float(pool["mood"]) + self._mood_delta(decision)
        mood += (0.55 - mood) * 0.08
        pool["mood"] = max(0.2, min(0.95, mood))
        pool["anxiety_level"] = max(0.05, min(0.95, float(pool["anxiety_level"]) + self._anxiety_delta(decision, context)))
        pool["sleep_hours"] = max(4.5, min(8.5, float(pool["sleep_hours"]) + self._sleep_delta(pool, context)))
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

    def _mood_delta(self, decision: str) -> float:
        # 正面情绪行为
        positive = ["专注", "坚持", "进步", "突破", "相信", "放松", "开心", "愉快", "散步", "聊天", "聚会", "听音乐", "运动", "睡觉", "补觉", "请教", "去老师办公室", "总结", "整理", "复盘"]
        # 负面情绪行为
        negative = ["放弃", "焦虑", "崩溃", "失眠", "无力", "担心", "害怕", "紧张", "自责", "后悔", "撕书", "摔东西", "哭", "失眠"]
        # 中国高中特有但情绪中性或轻微正面（压力释放）
        stress_release = ["课间操", "跑操", "打球", "运动", "食堂排队背书", "午休打球", "课间聊天", "抄笔记", "借笔记", "听音乐"]
        # 娱乐活动（短期提升情绪，可能有罪恶感）
        entertainment = ["发呆", "走神", "看小说", "玩游戏", "刷视频", "追剧", "玩手机游戏", "逛街", "看电影", "和朋友聚餐"]
        # 迷信行为（心理安慰，短期正面）
        superstition = ["拜神", "求好运", "转发锦鲤"]

        score = sum(1 for w in positive if w in decision) - sum(1 for w in negative if w in decision)
        # 压力释放活动
        score += sum(0.5 for w in stress_release if w in decision)
        # 娱乐活动通常会提升情绪但可能带来焦虑
        if any(w in decision for w in entertainment):
            score += 0.5  # 短期情绪提升
        # 迷信行为（心理安慰）
        if any(w in decision for w in superstition):
            score += 0.3  # 短期心理安慰
        return score * 0.02

    def _score_delta(self, pool: dict[str, Any], decision: str) -> float:
        if hasattr(self.agent, 'subject_manager') and self.agent.subject_manager:
            old_total = self.agent.subject_manager.total_score()
            self.agent.subject_manager.daily_update(
                decision,
                float(pool["mood"]),
                float(pool.get("anxiety_level", 0.5)),
                float(pool.get("sleep_hours", 6.5)),
                float(pool["study_hours"]),
                self._score_model,
                self._rng,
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
        current_anxiety = float(pool.get("anxiety_level", 0.5))
        baseline_anxiety = float(profile.get("personality", {}).get("anxiety", 0.5))
        days_until_gaokao = self.params.days_until_gaokao
        day = int(pool.get("day", 0))

        # Mean reversion: anxiety naturally drifts back toward baseline
        reversion_speed = 0.08
        mean_reversion = (baseline_anxiety - current_anxiety) * reversion_speed

        delta = mean_reversion  # Start with natural decay toward baseline

        # Exam events increase anxiety (diminishing effect as anxiety gets higher)
        if any(word in context for word in ["月考", "期中", "一模", "二模", "高考"]):
            delta += 0.04 * (1.0 - current_anxiety)  # Diminishing returns

        # Study actions reduce anxiety more effectively
        if any(word in decision for word in ["复盘", "拆解", "计划", "坚持", "专注", "整理"]):
            delta -= 0.03

        # Breakdown/negative emotions increase anxiety
        if any(word in decision for word in ["崩溃", "无力", "放弃", "焦虑", "担心", "紧张"]):
            delta += 0.05 * (1.0 - current_anxiety)

        # Entertainment guilt (only if not counterbalanced by true relaxation)
        entertainment_guilt = ["游戏", "玩游戏", "刷视频", "追剧", "看小说", "发呆", "走神", "逛街"]
        if any(word in decision for word in entertainment_guilt):
            true_relaxation = ["散步", "听音乐", "运动", "跑步", "聊天", "朋友"]
            if not any(word in decision for word in true_relaxation):
                delta += 0.015  # Reduced from 0.02

        # True relaxation reduces anxiety more effectively
        true_relaxation = ["散步", "听音乐", "运动", "跑步", "聊天", "朋友"]
        if any(word in decision for word in true_relaxation):
            delta -= 0.025

        # Pre-exam peak: anxiety builds up naturally as exam approaches (but with cap)
        days_to_gaokao = max(0, days_until_gaokao - day)
        if 0 < days_to_gaokao <= 30:
            # Only increase if below 0.85 (prevent overflow)
            if current_anxiety < 0.85:
                delta += 0.003 * (31 - days_to_gaokao) / 30  # Ramps up slightly before exam

        return delta

    def _sleep_delta(self, pool: dict[str, Any], context: str) -> float:
        anxiety = float(pool.get("anxiety_level",0.5))
        base = -0.08 if anxiety > 0.7 else 0.02
        if "周日小假" in context or "月假" in context:
            base += 0.3
        if "考前一周" in context or "高考前夜" in context:
            base -= 0.25
        # 中国高中特有：作业太多写到凌晨
        if "作业太多" in context or "通宵" in pool.get("last_decision", ""):
            base -= 0.5  # 睡眠不足
        # 体育课被占，能量没消耗，睡不好
        if "体育课" in context:
            base -= 0.1
        return base + self._rng.gauss(0, 0.05)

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
