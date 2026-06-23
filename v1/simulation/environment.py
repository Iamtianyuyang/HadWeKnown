from __future__ import annotations

from datetime import date, timedelta
import random
from typing import Any

from v1.blocks.exam_events import ExamEvents
from v1.simulation.random_events import RandomEventPool


class HighSchoolEnvironment:
    KEY_EVENTS = {
        30: "【月考#1】今天月考成绩公布，班级排名出来了。",
        60: "【月考#2】第二次月考，竞争氛围明显加剧。",
        90: "【期中考试】成绩将发给家长，压力骤增。",
        105: "【家长会】老师会与家长沟通你近期状态。",
        150: "【期末考试】一学期结束，成绩将影响寒假安排。",
        180: "【开学】第二学期开始，进入决战阶段。",
        210: "【一模】第一次全市模拟考，这是最重要参考数据。",
        270: "【二模】距离高考只剩40天，最后一次系统评估。",
        330: "【停课冲刺】正式停课，每天刷题与讲评。",
        355: "【考前一周】老师要求减压，但你很难真正放松。",
        365: "【高考】今天是高考，发挥这一年的全部积累。",
    }

    MONTH_HOLIDAY_STARTS = [20, 48, 76, 104, 132, 160, 188, 216, 244, 272, 300, 328]
    EXAM_DAYS = {
        30: "月考#1",
        60: "月考#2",
        90: "期中考试",
        150: "期末考试",
        210: "一模",
        270: "二模",
        365: "高考",
    }

    def __init__(
        self,
        total_days: int = 365,
        start_date: str = "2024-08-01",
        rng_seed: int | None = None,
        environment_tuning: dict | None = None,
        score_model: dict | None = None,
        random_event_pool: RandomEventPool | None = None,
    ) -> None:
        self.total_days = total_days
        self.current_day = 0
        self.start_date = date.fromisoformat(start_date)
        self._rng = random.Random(rng_seed)
        tuning = environment_tuning or {}
        self.peer_interaction_probability = float(tuning.get("peer_interaction_probability", 0.1))
        self.breakdown_probability_base = float(tuning.get("breakdown_probability_base", 0.05))
        self.breakthrough_probability_base = float(tuning.get("breakthrough_probability_base", 0.03))
        self.family_pressure_interval_days = int(tuning.get("family_pressure_interval_days", 60))
        self.monthly_exam_interval_days = int(tuning.get("monthly_exam_interval_days", 30))
        self.score_model = score_model or {}
        self.exam_events = ExamEvents(rng_seed=rng_seed)
        self.current_day_events: list[str] = []  # 存储当天的所有事件
        self._random_event_pool = random_event_pool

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
        base = (
            f"今天是高三第{actual_day + 1}天（{calendar_day.isoformat()} {weekday}），"
            f"距离高考还有{max(self.total_days - actual_day, 0)}天。{rest_hint}"
        )
        return base + (" " + " ".join(events) if events else "")

    def _get_events(self, day: int, recent_scores: list[float] | None = None, profile: dict | None = None, agent_pool: dict[str, Any] | None = None) -> list[str]:
        events: list[str] = []
        key_event = self.KEY_EVENTS.get(day)
        if key_event:
            events.append(key_event)

        # 从随机事件池抽取事件
        if self._random_event_pool and agent_pool:
            state = {
                "anxiety": float(agent_pool.get("anxiety_level", 0.5)),
                "mood": float(agent_pool.get("mood", 0.5)),
                "sleep": float(agent_pool.get("sleep_hours", 6.5)),
                "fatigue": float(agent_pool.get("fatigue", 0.35)),
                "social": float(((profile or {}).get("personality", {}) or {}).get("social", 0.5)),
                "score_trend": float(agent_pool.get("_score_trend", 0)),
            }
            days_until_exam = max(0, self.total_days - day)
            triggered = self._random_event_pool.roll_events(state, self._rng, day, days_until_exam)
            for event in triggered:
                events.append(event.template)
                self._random_event_pool.apply_event_effects(event, agent_pool)
        if day > 0 and self.monthly_exam_interval_days > 0 and day % self.monthly_exam_interval_days == 0:
            if not any("月考" in e for e in events):
                events.append("【月考】按配置触发的月度考试节点。")
        if day == 364:
            events.append("【高考前夜】明天就是高考了。")
        if day in self.MONTH_HOLIDAY_STARTS:
            events.append("【月假】今天下午放学后可离校，直到明天18:00返校。")
        if day in [d + 1 for d in self.MONTH_HOLIDAY_STARTS]:
            events.append("【月假返校】今晚返校，晚自习照常进行。")
        if day % 7 == 6:
            events.append("【周日小假】中午到傍晚有6小时自由休息时间。")

        # E-02 老师谈话：最近30天成绩下滑超过40
        if recent_scores and len(recent_scores) >= 30:
            if recent_scores[-30] - recent_scores[-1] > 40:
                events.append("【老师谈话】最近状态下滑明显，班主任约你课后谈话。")

        # E-04 家庭压力：每60天
        if day > 0 and day % self.family_pressure_interval_days == 0:
            archetype = (profile or {}).get("archetype", "")
            if "学霸" in archetype:
                events.append("【家庭压力】家里提醒你保持优势，不要松懈。")
            else:
                events.append("【家庭压力】家里谈起高考，期待你考上理想学校。")

        # 情绪崩溃/顿悟（由画像倾向触发）
        anxiety = float(((profile or {}).get("personality", {}) or {}).get("anxiety", 0.5))
        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))
        if anxiety > 0.75 and self._rng.random() < self.breakdown_probability_base:
            events.append("【情绪崩溃】你突然怀疑自己，今天很难专注。")
        if drive > 0.8 and self._rng.random() < self.breakthrough_probability_base:
            events.append("【顿悟时刻】某个长期卡住的知识点突然想通了。")

        # E-03 同学互动：10%
        if self._rng.random() < self.peer_interaction_probability:
            events.append(
                self._rng.choice(
                    [
                        "【同学互动】老师课后找你谈了话。",
                        "【同学互动】和同学发生了一次争论。",
                        "【同学互动】家里来了亲戚，谈起你的未来。",
                        "【同学互动】今天的午饭特别难吃，心情受了影响。",
                        "【同学互动】你帮助了一个同学解答题目。",
                        "【校园生活】体育课又被数学老师占了，大家敢怒不敢言。",
                        "【校园生活】晚自习突然停电，全班欢呼后点起蜡烛继续学习。",
                        "【校园生活】同桌转学了，你换了个爱说话的新同桌。",
                        "【校园生活】老师拖堂了15分钟，课间只够上厕所。",
                        "【校园生活】食堂今天吃出了虫子，大家只能啃面包。",
                        "【校园生活】作业太多写到凌晨1点，第二天上课打瞌睡。",
                        "【校园生活】被老师点名批评，说你退步明显。",
                        "【校园生活】收到一封匿名情书，你一整天都心不在焉。",
                        "【校园生活】运动会你报了3000米，全班都在给你加油。",
                        "【校园生活】艺术节班上要出节目，大家都在出主意。",
                        "【校园生活】同桌考了全班第一，你压力山大。",
                        "【校园生活】班主任换了，新老师特别严格。",
                        "【校园生活】班级重新调整座位，你被调到最后一排。",
                    ]
                )
            )

        # E-05 中国高中特有事件（基于时间和概率）
        # 作业太多（中期以后概率增加）
        if day > 100 and self._rng.random() < 0.05:
            events.append("【作业压力】今天的作业堆成山，预计要写到晚上12点以后。")
        # 考试排名公布（每次大考后）
        if day in self.EXAM_DAYS:
            events.append(f"【排名公布】{self.EXAM_DAYS[day]}成绩排名出来了，有人欢喜有人愁。")
        # 家长会（期中考试后）
        if day == 105:
            events.append("【家长会】家长会上老师点名批评了几个同学，你侥幸过关。")
        # 晚自习违纪（随机）
        if self._rng.random() < 0.03:
            events.append(self._rng.choice([
                "【晚自习】有人在晚自习偷偷吃泡面，香味弥漫整个教室。",
                "【晚自习】后排同学传纸条被老师当场抓获。",
                "【晚自习】有人偷偷用手机被没收，家长被叫来学校。",
            ]))

        # E-06 生理状态事件（随机触发）
        # 困倦（每天5%概率）
        if self._rng.random() < 0.05:
            events.append(self._rng.choice([
                "【生理状态】昨晚失眠到凌晨2点，今天一整天都困倦难耐。",
                "【生理状态】午餐吃的太油腻，下午上课昏昏欲睡。",
                "【生理状态】最近熬夜太多，黑眼圈越来越重。",
            ]))
        # 身体不适（每3天约1次）
        if day > 0 and day % 3 == 0 and self._rng.random() < 0.15:
            events.append(self._rng.choice([
                "【身体不适】早上起来头晕，量了体温有点低烧。",
                "【身体不适】肚子突然疼得厉害，可能是吃坏东西了。",
                "【身体不适】来例假了，肚子胀疼得没心情学习。",
                "【身体不适】牙疼又发作了，半边脸都肿了。",
                "【身体不适】感冒了，鼻子堵得难受，纸巾用了一包。",
            ]))
        # 天气影响（随机）
        if self._rng.random() < 0.04:
            events.append(self._rng.choice([
                "【天气影响】突然下暴雨，操场积水严重，课间操取消了。",
                "【天气影响】今天雾霾严重，体育课只能在教室做操。",
                "【天气影响】高温38度，教室像蒸笼，根本静不下心。",
                "【天气影响】大雪纷飞，教室里冷得像冰窖，手指都冻僵了。",
            ]))
        # 突发状况（低概率）
        if self._rng.random() < 0.02:
            events.append(self._rng.choice([
                "【突发状况】教室的空调突然坏了，维修师傅说要明天才能修好。",
                "【突发状况】同桌突然呕吐，全班一阵骚乱后他被送去了医务室。",
                "【突发状况】英语听力广播突然没声音了，全班只能干等。",
                "【突发状况】地震演习突然开始，大家慌乱中冲到操场。",
            ]))

        # 存储当天事件供后端获取
        self.current_day_events = events
        return events

    def get_rest_type(self, day: int) -> str:
        day_of_week = day % 7
        if day in self.MONTH_HOLIDAY_STARTS:
            return "月假-周六"
        if day in [d + 1 for d in self.MONTH_HOLIDAY_STARTS]:
            return "月假-周日"
        if day_of_week == 6:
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

        # 月假：恢复更多，但高压家庭可能抵消
        base_gain = 0.18
        if anxiety > 0.7:
            base_gain -= 0.08
        pool["mood"] = max(0.0, min(1.0, float(pool.get("mood", 0.5)) + base_gain))
        if drive > 0.85:
            pool["study_hours"] = min(12.0, float(pool.get("study_hours", 8)) + 0.3)
        else:
            pool["study_hours"] = max(4.0, float(pool.get("study_hours", 8)) - 0.6)

    def get_exam_label(self, day: int) -> str | None:
        return self.EXAM_DAYS.get(day)

    def is_exam_day(self, day: int) -> bool:
        return day in self.EXAM_DAYS

    def simulate_exam_score(self, pool: dict, day: int, profile: dict | None = None, subject_manager=None) -> float:
        if subject_manager is None:
            return self._simulate_exam_score_legacy(pool, day, profile)

        from v1.blocks.subject_manager import SubjectManager

        mood = float(pool.get("mood",0.5))
        anxiety = float(pool.get("anxiety_level", 0.5))
        sleep_hours = float(pool.get("sleep_hours", 6.5))
        drive = float(((profile or {}).get("personality", {}) or {}).get("drive", 0.5))
        exam_label = self.EXAM_DAYS.get(day, "")

        # === Exam difficulty randomization ===
        # 60% medium, 25% easy, 15% hard (using weighted random)
        difficulty_roll = self._rng.random()
        if difficulty_roll < 0.60:
            difficulty = "medium"
            difficulty_factor = 1.0
        elif difficulty_roll < 0.85:
            difficulty = "easy"
            difficulty_factor = 1.08  # 8% easier
        else:
            difficulty = "hard"
            difficulty_factor = 0.92  # 8% harder

        # Store for potential use in cheating/events
        pool["_exam_difficulty"] = difficulty
        exam_label_full = f"{exam_label}({difficulty})" if exam_label else f"考试({difficulty})"

        anxiety_history = pool.get("_anxiety_history", [])
        if anxiety_history:
            recent = anxiety_history[-7:]
            volatility = abs(anxiety - (sum(recent) / len(recent)))
        else:
            volatility = 0.0

        subject_scores: dict[str, float] = {}

        for subject in SubjectManager.SUBJECTS:
            subj = subject_manager.subjects[subject]
            base = subj.score
            mood_bonus = (mood - 0.5) * float(self.score_model.get("exam_mood_bonus_scale", 12))
            anxiety_penalty = max(0.0, anxiety - 0.55) * float(self.score_model.get("exam_anxiety_penalty_scale", 20))
            sleep_bonus = -10 if sleep_hours < 5.5 else (3 if sleep_hours >= 7.0 else 0)
            drive_bonus = (drive - 0.5) * 6
            noise = self._rng.gauss(0, float(self.score_model.get("exam_noise_sigma", 8.0)))

            if day == 365:
                anxiety_penalty *= 0.75
                noise *= 0.7
                drive_bonus += 3
                base += 8

            exam_score = (base + mood_bonus - anxiety_penalty + sleep_bonus + drive_bonus + noise) * difficulty_factor

            cheating_result = self.exam_events.check_cheating(profile, pool, exam_label_full, subject)
            if cheating_result.cheat_type and not cheating_result.was_caught:
                exam_score += cheating_result.score_bonus
            if cheating_result.was_caught:
                exam_score = max(0, exam_score - cheating_result.consequences.get("score_penalty", cheating_result.consequences.get("penalty", 0)))
                self.exam_events.apply_consequences(pool, cheating_result, profile)

            super_result = self.exam_events.check_super_performance(profile, pool, subject)
            if super_result:
                exam_score += super_result.bonus
                pool["_super_bonus_pending_retraction"] = super_result.bonus * 0.6

            if "_super_bonus_pending_retraction" in pool:
                exam_score -= pool.pop("_super_bonus_pending_retraction")

            anxiety_vol_penalty = volatility * 10
            exam_score -= anxiety_vol_penalty

            exam_score = max(0, min(subj.max_score, exam_score))
            subject_scores[subject] = round(exam_score, 1)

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
        noise = self._rng.gauss(0, float(self.score_model.get("exam_noise_sigma", 8.0)))
        if day == 365:
            anxiety_penalty *= float(self.score_model.get("gaokao_anxiety_scale", 0.75))
            noise *= float(self.score_model.get("gaokao_noise_scale", 0.7))
            drive_bonus += float(self.score_model.get("gaokao_drive_bonus", 3.0))
            base += float(self.score_model.get("gaokao_bonus", 8.0))

        exam_score = base + mood_bonus - anxiety_penalty + sleep_bonus + drive_bonus + noise
        score_min = float(self.score_model.get("score_min", 200.0))
        score_max = float(self.score_model.get("score_max", 750.0))
        return round(max(score_min, min(score_max, exam_score)), 1)

    def advance(self) -> None:
        self.current_day += 1
