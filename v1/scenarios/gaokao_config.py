"""高考情景配置：参考实装。

把所有高考-specific 数据从核心代码搬到此处。核心消费 `ScenarioConfig` 接口，
不再有任何"高考"/"高三"/"月考"字面量。

数据来源：
- environment.py 的 KEY_EVENTS / EXAM_DAYS / MONTH_HOLIDAY_STARTS / 校园生活事件
- subject_manager.py 的 SUBJECTS / MAX_SCORES / GROWTH_RATES / MATTHEW_EFFECT
- inject.py 的 _university_by_score / FUTURE_MEMORY_TEMPLATE
- exam_events.py 的 importance_map
- student_agent.py 的 peer dialogue 池
"""

from __future__ import annotations

from v1.scenarios.config import (
    MemoryConfig,
    MilestoneConfig,
    NarrativeConfig,
    ScenarioConfig,
    ScoreDimension,
    TimeConfig,
)


class GaokaoConfig:
    """高考情景配置工厂。"""

    @staticmethod
    def build() -> ScenarioConfig:
        return ScenarioConfig(
            scenario_id="gaokao",
            scenario_name="高考冲刺",
            scenario_category="education",
            time=TimeConfig(
                total_days=365,
                start_date="2024-08-01",
                holiday_starts=[20, 48, 76, 104, 132, 160, 188, 216, 244, 272, 300, 328],
                rest_cycle_days=7,
            ),
            subjects=[
                ScoreDimension(
                    name="chinese", display_name="语文",
                    max_score=150, growth_rate=0.6, matthew_effect=0.3,
                ),
                ScoreDimension(
                    name="math", display_name="数学",
                    max_score=150, growth_rate=1.0, matthew_effect=0.8,
                ),
                ScoreDimension(
                    name="english", display_name="英语",
                    max_score=150, growth_rate=0.7, matthew_effect=0.4,
                ),
                ScoreDimension(
                    name="physics", display_name="物理",
                    max_score=100, growth_rate=0.85, matthew_effect=0.6,
                ),
                ScoreDimension(
                    name="chemistry", display_name="化学",
                    max_score=100, growth_rate=0.8, matthew_effect=0.5,
                ),
                ScoreDimension(
                    name="biology", display_name="生物",
                    max_score=100, growth_rate=0.9, matthew_effect=0.4,
                ),
            ],
            milestones=MilestoneConfig(
                schedule={
                    30: "月考#1",
                    60: "月考#2",
                    90: "期中考试",
                    105: "家长会",
                    150: "期末考试",
                    180: "开学",
                    210: "一模",
                    270: "二模",
                    330: "停课冲刺",
                    355: "考前一周",
                    365: "高考",
                },
                importance_table={
                    "月考": 1.0,
                    "期中": 1.2,
                    "期末": 1.3,
                    "一模": 1.1,
                    "二模": 1.1,
                    "高考": 0.3,
                },
                final_milestone_label="高考",
                final_score_bonus={
                    "anxiety_scale": 0.75,
                    "noise_scale": 0.7,
                    "drive_bonus": 3.0,
                    "base_bonus": 8.0,
                },
            ),
            narrative=NarrativeConfig(
                day_narrative_format="高三第{day}天",
                days_until_label="距离高考还有{N}天",
                days_until_target="高考",
                exam_context_keywords=["月考", "期中", "一模", "二模", "高考"],
                peer_dialogue_pool={
                    "much_better_social": [
                        "嘿，你最近怎么样？我{my_score:.0f}分，感觉还行。要不要一起复习数学？",
                        "你作业写完了吗？我{my_score:.0f}分，要不要对一下答案？",
                        "今天老师讲的那个题你会吗？我{my_score:.0f}分，咱们讨论一下？",
                    ],
                    "much_better_quiet": [
                        "还行吧，{my_score:.0f}分。你呢？",
                        "别提了，作业太多了，写到半夜。你写完了吗？",
                        "今天食堂的菜真难吃，你买了啥？",
                    ],
                    "much_worse_social": [
                        "你最近太厉害了{peer_score:.0f}分！能不能教教我那个物理题？",
                        "你笔记能借我抄一下吗？我{my_score:.0f}分，最近状态好差。",
                        "你平时怎么复习的啊？{peer_score:.0f}分太强了，求分享经验！",
                    ],
                    "much_worse_quiet": [
                        "呃...你{peer_score:.0f}分真好，我只有{my_score:.0f}...",
                        "今天又被老师骂了，你有没有被叫家长啊？",
                        "听说你上次考试全班前十，怎么做到的啊？",
                    ],
                    "similar": [
                        "嘿，要不要一起去小卖部？",
                        "你{peer_score:.0f}分，我{my_score:.0f}分，咱们差不多啊！",
                        "今天作业太多了，你觉得最后一题怎么做？",
                        "听说下周月考，你复习得怎么样了？",
                        "体育课又被占了，好烦啊，你呢？",
                        "晚上一起刷题吗？我请你喝奶茶！",
                        "你有没有觉得最近压力好大？我感觉要崩溃了。",
                        "班主任今天找你谈话了吗？我昨天被训了半小时。",
                        "你想考哪个大学啊？我最近一直在想这个问题。",
                        "食堂新出的那个盖饭你吃过吗？听说特别难吃。",
                    ],
                },
                event_pool={
                    "campus_life": [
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
                    ],
                    "homework_pressure": [
                        "【作业压力】今天的作业堆成山，预计要写到晚上12点以后。",
                    ],
                    "ranking_published": [
                        "【排名公布】{exam_label}成绩排名出来了，有人欢喜有人愁。",
                    ],
                    "parent_meeting": [
                        "【家长会】家长会上老师点名批评了几个同学，你侥幸过关。",
                    ],
                    "evening_violation": [
                        "【晚自习】有人在晚自习偷偷吃泡面，香味弥漫整个教室。",
                        "【晚自习】后排同学传纸条被老师当场抓获。",
                        "【晚自习】有人偷偷用手机被没收，家长被叫来学校。",
                    ],
                    "physical_drowsy": [
                        "【生理状态】昨晚失眠到凌晨2点，今天一整天都困倦难耐。",
                        "【生理状态】午餐吃的太油腻，下午上课昏昏欲睡。",
                        "【生理状态】最近熬夜太多，黑眼圈越来越重。",
                    ],
                    "physical_sick": [
                        "【身体不适】早上起来头晕，量了体温有点低烧。",
                        "【身体不适】肚子突然疼得厉害，可能是吃坏东西了。",
                        "【身体不适】来例假了，肚子胀疼得没心情学习。",
                        "【身体不适】牙疼又发作了，半边脸都肿了。",
                        "【身体不适】感冒了，鼻子堵得难受，纸巾用了一包。",
                    ],
                    "weather": [
                        "【天气影响】突然下暴雨，操场积水严重，课间操取消了。",
                        "【天气影响】今天雾霾严重，体育课只能在教室做操。",
                        "【天气影响】高温38度，教室像蒸笼，根本静不下心。",
                        "【天气影响】大雪纷飞，教室里冷得像冰窖，手指都冻僵了。",
                    ],
                    "emergency": [
                        "【突发状况】教室的空调突然坏了，维修师傅说要明天才能修好。",
                        "【突发状况】同桌突然呕吐，全班一阵骚乱后他被送去了医务室。",
                        "【突发状况】英语听力广播突然没声音了，全班只能干等。",
                        "【突发状况】地震演习突然开始，大家慌乱中冲到操场。",
                    ],
                    "breakdown": [
                        "【情绪崩溃】你突然怀疑自己，今天很难专注。",
                    ],
                    "breakthrough": [
                        "【顿悟时刻】某个长期卡住的知识点突然想通了。",
                    ],
                    "family_pressure_high": [
                        "【家庭压力】家里提醒你保持优势，不要松懈。",
                    ],
                    "family_pressure_normal": [
                        "【家庭压力】家里谈起高考，期待你考上理想学校。",
                    ],
                    "monthly_exam_marker": [
                        "【月考】按配置触发的月度考试节点。",
                    ],
                    "pre_final_eve": [
                        "【考前前夜】明天就是最终考试了。",
                    ],
                    "monthly_holiday": [
                        "【月假】今天下午放学后可离校，直到明天18:00返校。",
                    ],
                    "monthly_holiday_return": [
                        "【月假返校】今晚返校，晚自习照常进行。",
                    ],
                    "weekly_rest": [
                        "【周日小假】中午到傍晚有6小时自由休息时间。",
                    ],
                    "teacher_talk": [
                        "【老师谈话】最近状态下滑明显，班主任约你课后谈话。",
                    ],
                },
            ),
            memory=MemoryConfig(
                destination_tiers=[
                    (680.0, "清华大学"),
                    (650.0, "浙江大学"),
                    (620.0, "武汉大学"),
                    (560.0, "普通一本大学"),
                    (500.0, "普通二本大学"),
                    (0.0, "专科院校"),
                ],
                future_memory_template=(
                    "你经历了完整的高考备考，最终考了 {score} 分，被 {university} 录取。\n"
                    "你最后悔的事：{biggest_regret}\n"
                    "你认为最应该改变的：{key_change}\n"
                    "{turning_points}\n"
                    "{rewind_context}，你带着这段记忆重新出发。"
                ),
            ),
            peer_interaction_probability=0.1,
            fallback_subjects=["math", "english", "physics", "chinese"],
        )
