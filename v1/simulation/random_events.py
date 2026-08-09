"""随机事件池：预定义事件模板 + 概率触发 + 上下文感知。

事件按类别组织，触发概率受学生当前状态影响：
- 高焦虑学生更容易触发负面事件
- 高社交学生更容易触发社交事件
- 距考试越近，压力事件概率越高
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RandomEvent:
    id: str
    category: str          # family, social, health, school, surprise, pressure, daily, mental, relationship
    template: str          # 事件描述模板
    base_probability: float  # 基础概率 (0~1)
    conditions: list[str]  # 触发条件标签
    effects: dict[str, float]  # 对各因子的影响 {factor: delta}
    description: str = ""  # 人类可读描述
    relationship_effects: dict[str, float] | None = None  # 对关系的影响 {other_id: delta}
    scenario: str | None = None  # 所属情景 ID；None=通用事件，所有场景可用


class RandomEventPool:
    """随机事件池。"""

    def __init__(self) -> None:
        self.events: list[RandomEvent] = []
        self._load_core_events()
        self._generate_variations()
        # 给现有所有事件打 scenario="gaokao" tag（向后兼容：现有 1724 行事件都默认属于 gaokao）
        for event in self.events:
            if event.scenario is None:
                event.scenario = "gaokao"
        # 加入一组通用事件（scenario=None），保证非 gaokao 场景也有事件可触发
        self._load_generic_events()

    def _load_generic_events(self) -> None:
        """通用事件：与具体情景无关，所有场景共享。"""
        generic_events = [
            RandomEvent(id="generic_family_argument", category="family",
                template="【家庭变故】家人之间发生了争执，影响了你的心情。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.08, "anxiety": 0.06, "sleep": -0.3},
                scenario=None),
            RandomEvent(id="generic_health_cold", category="health",
                template="【身体不适】感冒了，效率下降。",
                base_probability=0.04, conditions=["any"],
                effects={"mood": -0.05, "sleep": -0.2, "fatigue": 0.1},
                scenario=None),
            RandomEvent(id="generic_weather_rain", category="daily",
                template="【天气影响】今天一直在下雨，出门不便。",
                base_probability=0.05, conditions=["any"],
                effects={"mood": -0.03},
                scenario=None),
            RandomEvent(id="generic_sleep_insomnia", category="mental",
                template="【睡眠】昨晚失眠，今天精神不济。",
                base_probability=0.04, conditions=["any"],
                effects={"mood": -0.04, "sleep": -0.4, "fatigue": 0.15},
                scenario=None),
            RandomEvent(id="generic_social_chat", category="social",
                template="【社交】和朋友聊了一会儿，心情好多了。",
                base_probability=0.05, conditions=["any"],
                effects={"mood": 0.05, "anxiety": -0.03, "social": 0.02},
                scenario=None),
            RandomEvent(id="generic_breakthrough", category="mental",
                template="【顿悟】某个长期困扰的问题突然有了思路。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.08, "confidence": 0.04},
                scenario=None),
        ]
        self.events.extend(generic_events)

    def _load_core_events(self) -> None:
        """加载核心手写事件。"""
        self.events = [
            # === 家庭类 ===
            RandomEvent(id="family_argument", category="family",
                template="【家庭变故】父母昨晚吵架了，你一整夜没睡好。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.08, "anxiety": 0.06, "sleep": -0.3}),
            RandomEvent(id="family_visit", category="family",
                template="【家庭来访】亲戚来家里做客，聊起你的学习成绩，压力好大。",
                base_probability=0.02, conditions=["any"],
                effects={"anxiety": 0.04, "mood": -0.03}),
            RandomEvent(id="family_support", category="family",
                template="【家庭支持】妈妈特意做了你爱吃的菜，说不管考怎样都支持你。",
                base_probability=0.025, conditions=["any"],
                effects={"mood": 0.06, "anxiety": -0.04}),
            RandomEvent(id="family_financial", category="family",
                template="【经济压力】听到父母在讨论家里的经济状况，你心里很不是滋味。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.05, "anxiety": 0.05, "motivation": 0.03}),
            RandomEvent(id="family_divorce_rumor", category="family",
                template="【家庭风波】无意中听到父母在讨论离婚的事，你躲在房间里哭了很久。",
                base_probability=0.008, conditions=["any"],
                effects={"mood": -0.12, "anxiety": 0.10, "motivation": -0.05}),
            RandomEvent(id="family_proud", category="family",
                template="【家庭骄傲】爸爸在亲戚面前夸你学习刻苦，你既开心又有压力。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.04, "anxiety": 0.02}),
            RandomEvent(id="family_sick_parent", category="family",
                template="【家人生病】妈妈住院了，你心里很担心，上课根本听不进去。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": -0.10, "anxiety": 0.08, "score": -5.0}),
            RandomEvent(id="family_reunion", category="family",
                template="【家庭团聚】全家人一起吃了顿团圆饭，感觉温暖又安心。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.07, "anxiety": -0.03}),
            RandomEvent(id="family_comparison", category="family",
                template="【比较压力】妈妈又提了隔壁家的孩子考了多少分，你心里很烦。",
                base_probability=0.035, conditions=["any"],
                effects={"mood": -0.05, "anxiety": 0.04}),
            RandomEvent(id="family_encouragement", category="family",
                template="【家人鼓励】爸爸给你写了一封信，说为你感到骄傲，你看着看着眼眶湿了。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": 0.08, "motivation": 0.05, "anxiety": -0.03}),

            # === 社交类 ===
            RandomEvent(id="peer_conflict", category="social",
                template="【同学矛盾】和好朋友因为一件小事闹了别扭，冷战了一天。",
                base_probability=0.04, conditions=["social_normal"],
                effects={"mood": -0.06, "anxiety": 0.03}),
            RandomEvent(id="peer_deepening", category="social",
                template="【友谊加深】和同学深夜聊天，发现大家都有同样的焦虑，反而安心了。",
                base_probability=0.03, conditions=["social_high"],
                effects={"mood": 0.05, "anxiety": -0.04}),
            RandomEvent(id="peer_isolated", category="social",
                template="【被孤立】发现同学们在背后议论你，一整天都闷闷不乐。",
                base_probability=0.02, conditions=["social_low"],
                effects={"mood": -0.10, "anxiety": 0.08}),
            RandomEvent(id="crush", category="social",
                template="【暗恋】注意到隔壁班的那个人今天看了你一眼，心跳加速了一整天。",
                base_probability=0.025, conditions=["any"],
                effects={"mood": 0.04, "motivation": 0.02}),
            RandomEvent(id="peer_help", category="social",
                template="【同学帮助】学霸同桌主动帮你讲了一道困扰你很久的题，豁然开朗。",
                base_probability=0.035, conditions=["any"],
                effects={"mood": 0.04, "confidence": 0.03, "score": 2.0}),
            RandomEvent(id="breakup", category="social",
                template="【分手】和喜欢的人说了再见，心里空落落的，什么都提不起劲。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": -0.12, "motivation": -0.06, "anxiety": 0.03}),
            RandomEvent(id="new_friend", category="social",
                template="【新朋友】转学生来了，你主动和他聊天，发现很聊得来。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.05, "social": 0.03}),
            RandomEvent(id="peer_jealousy", category="social",
                template="【嫉妒】同桌考了全班第一，你嘴上恭喜，心里却酸酸的。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.04, "motivation": 0.03}),
            RandomEvent(id="group_project", category="social",
                template="【小组合作】分组做课题，你被推选为组长，既紧张又有点自豪。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.03, "confidence": 0.02, "fatigue": 0.02}),
            RandomEvent(id="rumor", category="social",
                template="【谣言】有人传你喜欢某某，你一整天都被起哄，又气又好笑。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.03, "anxiety": 0.02}),
            RandomEvent(id="best_friend_move", category="social",
                template="【好友转学】最好的朋友要转学了，你帮她搬东西时忍不住哭了。",
                base_probability=0.008, conditions=["any"],
                effects={"mood": -0.10, "social": -0.05}),
            RandomEvent(id="peer_competition", category="social",
                template="【良性竞争】你和同学打赌下次考试谁分高，学习动力一下子上来了。",
                base_probability=0.025, conditions=["any"],
                effects={"motivation": 0.05, "anxiety": 0.02}),
            RandomEvent(id="classmate_birthday", category="social",
                template="【生日惊喜】同学们给你过了一个惊喜生日，你感动得说不出话。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": 0.10, "social": 0.03}),
            RandomEvent(id="peer_mentor", category="social",
                template="【学长指导】高三学长回校分享经验，你记了满满一页笔记。",
                base_probability=0.015, conditions=["any"],
                effects={"motivation": 0.04, "confidence": 0.02, "score": 1.0}),

            # === 关系类（影响关系值）===
            RandomEvent(id="rel_study_together", category="relationship",
                template="【一起学习】你和{friend}一起在图书馆刷题，互相讨论难题，感觉进步很快。",
                base_probability=0.04, conditions=["has_friend"],
                effects={"mood": 0.04, "motivation": 0.03},
                relationship_effects={"{friend}": 0.08}),
            RandomEvent(id="rel_share_food", category="relationship",
                template="【分享零食】{friend}把家里带来的零食分给你，你觉得很温暖。",
                base_probability=0.03, conditions=["has_friend"],
                effects={"mood": 0.03},
                relationship_effects={"{friend}": 0.05}),
            RandomEvent(id="rel_quarrel", category="relationship",
                template="【吵架】你和{friend}因为一件小事吵了一架，两个人都赌气不说话。",
                base_probability=0.02, conditions=["has_friend"],
                effects={"mood": -0.06, "anxiety": 0.03},
                relationship_effects={"{friend}": -0.15}),
            RandomEvent(id="rel_reconcile", category="relationship",
                template="【和好】你主动找{friend}道歉，两个人和好如初，关系反而更好了。",
                base_probability=0.015, conditions=["has_rival"],
                effects={"mood": 0.05, "anxiety": -0.03},
                relationship_effects={"{rival}": 0.20}),
            RandomEvent(id="rel_cheat_copy", category="relationship",
                template="【抄作业】{friend}抄了你的作业，你心里有点不爽，但又不好意思拒绝。",
                base_probability=0.02, conditions=["has_friend"],
                effects={"mood": -0.02, "anxiety": 0.02},
                relationship_effects={"{friend}": -0.05}),
            RandomEvent(id="rel_help_study", category="relationship",
                template="【辅导功课】你帮{friend}讲了一道难题，看到他恍然大悟的样子，你也很有成就感。",
                base_probability=0.03, conditions=["has_friend"],
                effects={"mood": 0.04, "confidence": 0.03},
                relationship_effects={"{friend}": 0.10}),
            RandomEvent(id="rel_secret_share", category="relationship",
                template="【分享秘密】{friend}告诉你一个秘密，你觉得被信任的感觉很好。",
                base_probability=0.02, conditions=["has_friend"],
                effects={"mood": 0.03, "social": 0.02},
                relationship_effects={"{friend}": 0.12}),
            RandomEvent(id="rel_betrayal", category="relationship",
                template="【背叛】发现{friend}在背后说你坏话，你很受伤。",
                base_probability=0.01, conditions=["has_friend"],
                effects={"mood": -0.10, "anxiety": 0.05, "trust": -0.1},
                relationship_effects={"{friend}": -0.25}),
            RandomEvent(id="rel_rival_win", category="relationship",
                template="【竞争胜利】你在考试中超过了{rival}，心里暗暗得意。",
                base_probability=0.02, conditions=["has_rival"],
                effects={"mood": 0.05, "confidence": 0.04},
                relationship_effects={"{rival}": -0.05}),
            RandomEvent(id="rel_rival_lose", category="relationship",
                template="【竞争失利】{rival}考得比你好，你心里很不服气。",
                base_probability=0.02, conditions=["has_rival"],
                effects={"mood": -0.04, "motivation": 0.03, "anxiety": 0.02},
                relationship_effects={"{rival}": -0.08}),
            RandomEvent(id="rel_crush_confess", category="relationship",
                template="【表白】你鼓起勇气向{crush}表白，被温柔地拒绝了，但你觉得解脱了。",
                base_probability=0.005, conditions=["has_crush"],
                effects={"mood": -0.05, "anxiety": -0.03},
                relationship_effects={"{crush}": -0.10}),
            RandomEvent(id="rel_crush_notice", category="relationship",
                template="【暗恋互动】{crush}今天主动找你说话，你心跳加速，一整天都很开心。",
                base_probability=0.02, conditions=["has_crush"],
                effects={"mood": 0.06, "motivation": 0.02},
                relationship_effects={"{crush}": 0.05}),
            RandomEvent(id="rel_group_study", category="relationship",
                template="【小组学习】你和几个同学组成学习小组，互相监督，效率很高。",
                base_probability=0.03, conditions=["has_friend"],
                effects={"mood": 0.03, "motivation": 0.04, "score": 1.5},
                relationship_effects={"{friend}": 0.06}),
            RandomEvent(id="rel_sports_together", category="relationship",
                template="【一起运动】你和{friend}一起打球，出了一身汗，感觉压力小了很多。",
                base_probability=0.025, conditions=["has_friend"],
                effects={"mood": 0.04, "fatigue": -0.03, "anxiety": -0.02},
                relationship_effects={"{friend}": 0.07}),

            # === 健康类 ===
            RandomEvent(id="catch_cold", category="health",
                template="【生病】感冒了，鼻子堵得难受，上课根本集中不了注意力。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.06, "fatigue": 0.08, "score": -3.0}),
            RandomEvent(id="stomachache", category="health",
                template="【身体不适】吃坏肚子了，跑了一天厕所，晚自习根本撑不住。",
                base_probability=0.025, conditions=["any"],
                effects={"mood": -0.04, "fatigue": 0.06, "study_hours": -1.0}),
            RandomEvent(id="insomnia", category="health",
                template="【失眠】躺在床上翻来覆去就是睡不着，一看手机已经凌晨3点了。",
                base_probability=0.04, conditions=["anxiety_high"],
                effects={"sleep": -1.5, "fatigue": 0.05, "mood": -0.04}),
            RandomEvent(id="good_sleep", category="health",
                template="【睡了个好觉】昨晚10点就睡了，一觉到天亮，感觉满血复活。",
                base_probability=0.03, conditions=["any"],
                effects={"sleep": 0.8, "mood": 0.05, "fatigue": -0.06}),
            RandomEvent(id="headache", category="health",
                template="【头疼】太阳穴突突地跳，可能是最近压力太大了。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.04, "fatigue": 0.04}),
            RandomEvent(id="backache", category="health",
                template="【腰酸背痛】坐了一整天，腰都直不起来了。",
                base_probability=0.025, conditions=["any"],
                effects={"fatigue": 0.03, "mood": -0.02}),
            RandomEvent(id="eye_strain", category="health",
                template="【眼睛疲劳】看了一天书，眼睛干涩得睁不开。",
                base_probability=0.03, conditions=["any"],
                effects={"fatigue": 0.03}),
            RandomEvent(id="period_pain", category="health",
                template="【生理期】肚子疼得厉害，暖宝宝贴了一排还是难受。",
                base_probability=0.04, conditions=["any"],
                effects={"mood": -0.06, "fatigue": 0.05, "study_hours": -1.5}),
            RandomEvent(id="exercise_good", category="health",
                template="【运动后】跑完步出了一身汗，感觉整个人都精神了。",
                base_probability=0.025, conditions=["any"],
                effects={"mood": 0.05, "fatigue": -0.04, "sleep": 0.3}),
            RandomEvent(id="weight_gain", category="health",
                template="【体重焦虑】发现最近胖了好几斤，心里有点焦虑。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": -0.03, "anxiety": 0.02}),
            RandomEvent(id="allergy", category="health",
                template="【过敏】花粉过敏犯了，喷嚏打个不停，纸巾用了一包。",
                base_probability=0.02, conditions=["any"],
                effects={"fatigue": 0.03, "mood": -0.02}),
            RandomEvent(id="dental_pain", category="health",
                template="【牙疼】智齿发作了，半边脸都肿了，根本没法专心。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.05, "fatigue": 0.04}),
            RandomEvent(id="fever", category="health",
                template="【发烧】量了体温38.5度，只能请假在家躺着。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.07, "fatigue": 0.10, "score": -4.0, "study_hours": -3.0}),
            RandomEvent(id="nosebleed", category="health",
                template="【流鼻血】上课上到一半突然流鼻血，赶紧跑出教室。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.03, "anxiety": 0.01}),

            # === 学校类 ===
            RandomEvent(id="teacher_change", category="school",
                template="【换老师】数学老师调走了，新来的老师讲课风格完全不同，很不适应。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": -0.04, "anxiety": 0.03, "score": -2.0}),
            RandomEvent(id="class_reshuffle", category="school",
                template="【班级调整】学校重新分班了，你被分到一个陌生的班级。",
                base_probability=0.005, conditions=["any"],
                effects={"mood": -0.06, "anxiety": 0.05}),
            RandomEvent(id="school_event", category="school",
                template="【校园活动】学校组织了运动会，你报了800米，全班给你加油。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.06, "fatigue": 0.03}),
            RandomEvent(id="public_praise", category="school",
                template="【公开表扬】班主任在全班面前表扬了你最近的进步，同学们都看着你。",
                base_probability=0.015, conditions=["score_rising"],
                effects={"mood": 0.08, "confidence": 0.06, "anxiety": -0.03}),
            RandomEvent(id="public_criticize", category="school",
                template="【被批评】上课走神被老师点名批评，全班都在看你，脸火辣辣的。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": -0.07, "anxiety": 0.04, "confidence": -0.03}),
            RandomEvent(id="homework_overload", category="school",
                template="【作业压力】今天布置了五张卷子，写到凌晨一点才写完。",
                base_probability=0.04, conditions=["any"],
                effects={"fatigue": 0.06, "mood": -0.04, "sleep": -0.5}),
            RandomEvent(id="class_dismissed_early", category="school",
                template="【提前放学】老师有事提前放了，你意外多了一小时自由时间。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.04}),
            RandomEvent(id="fire_drill", category="school",
                template="【消防演习】突然响起警报，全校紧急疏散到操场。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": 0.02, "fatigue": 0.01}),
            RandomEvent(id="power_outage", category="school",
                template="【停电】晚自习突然停电了，全班欢呼后点起蜡烛继续学习。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": 0.05}),
            RandomEvent(id="teacher_encouragement", category="school",
                template="【老师鼓励】课后老师单独找你谈话，说你最近进步很大，继续加油。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.06, "confidence": 0.04, "motivation": 0.03}),
            RandomEvent(id="substitute_teacher", category="school",
                template="【代课老师】今天来了个代课老师，讲得一塌糊涂，等于白上了一节课。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": -0.03, "score": -1.0}),
            RandomEvent(id="school_trip", category="school",
                template="【春游】学校组织春游，你和同学们玩得很开心。",
                base_probability=0.008, conditions=["any"],
                effects={"mood": 0.08, "fatigue": 0.02}),
            RandomEvent(id="exam_leak_rumor", category="school",
                template="【泄题传闻】听说有人提前拿到了考试题，你不知道是真是假。",
                base_probability=0.01, conditions=["any"],
                effects={"anxiety": 0.03, "mood": -0.02}),
            RandomEvent(id="class_monitor", category="school",
                template="【当选班干部】你被选为学习委员，多了一份责任也多了一份动力。",
                base_probability=0.01, conditions=["any"],
                effects={"motivation": 0.04, "confidence": 0.03, "fatigue": 0.02}),

            # === 压力类 ===
            RandomEvent(id="exam_dream", category="pressure",
                template="【噩梦】梦见高考交白卷，吓醒后一身冷汗，再也睡不着。",
                base_probability=0.025, conditions=["exam_near"],
                effects={"anxiety": 0.06, "sleep": -0.5, "mood": -0.04}),
            RandomEvent(id="rank_compare", category="pressure",
                template="【排名对比】看到上次考试排名，你比竞争对手低了20名，心里很不是滋味。",
                base_probability=0.03, conditions=["any"],
                effects={"anxiety": 0.05, "motivation": 0.03}),
            RandomEvent(id="parent_expectation", category="pressure",
                template="【父母期望】妈妈打电话说'你一定能考上好大学'，你听着却觉得压力更大了。",
                base_probability=0.025, conditions=["any"],
                effects={"anxiety": 0.04, "mood": -0.02}),
            RandomEvent(id="countdown_anxiety", category="pressure",
                template="【倒计时】黑板上的高考倒计时又少了一天，心跳不自觉加快了。",
                base_probability=0.03, conditions=["exam_near"],
                effects={"anxiety": 0.04}),
            RandomEvent(id="peer_pace", category="pressure",
                template="【同辈压力】发现同学们都在刷题到凌晨，你觉得自己太松懈了。",
                base_probability=0.03, conditions=["any"],
                effects={"anxiety": 0.03, "motivation": 0.02, "fatigue": 0.02}),
            RandomEvent(id="self_doubt", category="pressure",
                template="【自我怀疑】突然觉得自己怎么努力都赶不上别人，很沮丧。",
                base_probability=0.025, conditions=["any"],
                effects={"mood": -0.08, "confidence": -0.05, "anxiety": 0.04}),
            RandomEvent(id="future_worry", category="pressure",
                template="【未来焦虑】想到如果考不上好大学以后该怎么办，越想越慌。",
                base_probability=0.03, conditions=["any"],
                effects={"anxiety": 0.05, "mood": -0.03}),
            RandomEvent(id="teacher_pressure", category="pressure",
                template="【老师施压】老师说'这次月考再退步就叫家长'，你心里一紧。",
                base_probability=0.02, conditions=["any"],
                effects={"anxiety": 0.06, "mood": -0.04}),

            # === 意外/惊喜类 ===
            RandomEvent(id="lucky_find", category="surprise",
                template="【意外收获】在旧笔记本里发现了一张考前整理的知识点清单，正好是弱科的。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.04, "confidence": 0.03, "score": 1.5}),
            RandomEvent(id="random_kindness", category="surprise",
                template="【陌生善意】食堂阿姨多给你打了一勺菜，说'多吃点，学习辛苦了'。",
                base_probability=0.03, conditions=["any"],
                effects={"mood": 0.03}),
            RandomEvent(id="breakthrough", category="surprise",
                template="【顿悟时刻】突然想通了一道困扰你很久的题型，兴奋得想跳起来。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": 0.06, "confidence": 0.05, "score": 3.0}),
            RandomEvent(id="bad_luck", category="surprise",
                template="【倒霉事】自行车胎爆了，走了半小时才到学校，迟到了还被记名。",
                base_probability=0.02, conditions=["any"],
                effects={"mood": -0.05, "fatigue": 0.03}),
            RandomEvent(id="good_news", category="surprise",
                template="【好消息】听说今年高考题会比较简单，你松了一口气。",
                base_probability=0.015, conditions=["any"],
                effects={"anxiety": -0.04, "mood": 0.03}),
            RandomEvent(id="lost_wallet", category="surprise",
                template="【丢钱包】发现钱包不见了，里面有这个月的生活费，急得团团转。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": -0.08, "anxiety": 0.05}),
            RandomEvent(id="found_money", category="surprise",
                template="【捡到钱】在路上捡到了50块钱，犹豫了一下还是交到了失物招领处。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": 0.03, "confidence": 0.01}),
            RandomEvent(id="unexpected_gift", category="surprise",
                template="【意外礼物】收到了一个匿名礼物，打开是一本你想要很久的参考书。",
                base_probability=0.01, conditions=["any"],
                effects={"mood": 0.06, "motivation": 0.03}),
            RandomEvent(id="phone_break", category="surprise",
                template="【手机摔了】手机屏幕摔碎了，修要好几百，不敢跟家里说。",
                base_probability=0.015, conditions=["any"],
                effects={"mood": -0.06, "anxiety": 0.03}),
            RandomEvent(id="scholarship_news", category="surprise",
                template="【奖学金消息】听说学校有奖学金名额，你觉得自己有机会，动力满满。",
                base_probability=0.01, conditions=["score_rising"],
                effects={"motivation": 0.06, "confidence": 0.03}),
        ]

    def _generate_variations(self) -> None:
        """用模板组合生成大量变体事件，扩充到 ~10000 个。"""
        base_events = list(self.events)
        idx = len(self.events)

        # === 模板变体生成器 ===

        # 1. 家庭场景变体
        family_scenes = [
            ("父母", ["吵架", "冷战", "讨论你的成绩", "商量你的未来", "在客厅叹气", "看你的眼神让你不自在"]),
            ("妈妈", ["唠叨你不好好学习", "偷偷给你塞零花钱", "在你房间门口徘徊欲言又止", "做了你最爱吃的红烧肉", "在电话里跟亲戚夸你", "在你面前哭了"]),
            ("爸爸", ["沉默地抽烟", "拍了拍你的肩膀什么也没说", "给你买了新台灯", "喝醉了说了些心里话", "在阳台叹气", "给你写了一封信"]),
            ("爷爷奶奶", ["打电话问你考得怎么样", "给你寄了一箱土特产", "说'别太累了'", "在电话里哭了", "说'我们家就指望你了'"]),
            ("弟弟妹妹", ["在你学习时捣乱", "偷偷给你送了杯牛奶", "考试比你高了被拿来比较", "生病了你很担心", "画了一幅画送给你"]),
            ("家里", ["来了一堆亲戚", "装修噪音吵得你没法学习", "停电了只能点蜡烛看书", "网络断了", "热水器坏了洗了冷水澡"]),
        ]

        family_effects_negative = [
            {"mood": -0.06, "anxiety": 0.04},
            {"mood": -0.08, "anxiety": 0.05, "sleep": -0.2},
            {"mood": -0.05, "anxiety": 0.03, "motivation": -0.02},
            {"mood": -0.07, "anxiety": 0.06},
        ]
        family_effects_positive = [
            {"mood": 0.05, "anxiety": -0.03},
            {"mood": 0.06, "motivation": 0.03},
            {"mood": 0.04, "confidence": 0.02},
            {"mood": 0.07, "anxiety": -0.04, "motivation": 0.02},
        ]

        idx = len(self.events)
        for person, scenes in family_scenes:
            for scene in scenes:
                is_negative = any(w in scene for w in ["吵架", "冷战", "叹气", "压力", "比较", "唠叨", "捣乱", "哭了", "叹气", "不自在", "沉默", "喝醉"])
                effects = random.choice(family_effects_negative if is_negative else family_effects_positive)
                template = f"【家庭】{person}{scene}，你心里{'很不是滋味' if is_negative else '暖暖的'}。"
                self.events.append(RandomEvent(
                    id=f"family_var_{idx}", category="family",
                    template=template, base_probability=0.015,
                    conditions=["any"], effects=dict(effects)))
                idx += 1

        # 2. 社交场景变体
        social_scenes = [
            ("和同桌", ["吵架了", "和好了", "一起刷题", "分享了零食", "传纸条被发现", "互相鼓励", "聊了一晚上理想"]),
            ("和好朋友", ["闹了误会", "一起逃了体育课", "深夜聊天谈心", "互相比较成绩", "一起吃了顿好的", "在操场上散步"]),
            ("和同学", ["发生了一次争论", "合作完成了一个项目", "在食堂一起吃饭", "在图书馆偶遇", "一起参加了社团活动"]),
            ("被同学", ["嘲笑了一次考试成绩", "夸奖了你的进步", "背后说你坏话", "邀请你参加生日聚会", "借了你的笔记没还"]),
            ("和隔壁班的", ["对视了一眼", "在走廊擦肩而过", "在图书馆偶遇", "一起参加了一个活动"]),
        ]

        social_effects_negative = [
            {"mood": -0.05, "anxiety": 0.03},
            {"mood": -0.07, "anxiety": 0.04, "confidence": -0.02},
            {"mood": -0.06, "anxiety": 0.03},
        ]
        social_effects_positive = [
            {"mood": 0.05, "social": 0.02},
            {"mood": 0.04, "confidence": 0.02},
            {"mood": 0.06, "anxiety": -0.03},
            {"mood": 0.03, "motivation": 0.02},
        ]

        for person, scenes in social_scenes:
            for scene in scenes:
                is_negative = any(w in scene for w in ["吵架", "争论", "嘲笑", "坏话", "闹了", "没还", "被发现"])
                effects = random.choice(social_effects_negative if is_negative else social_effects_positive)
                template = f"【社交】{person}{scene}，{'心里闷闷的' if is_negative else '心情不错'}。"
                self.events.append(RandomEvent(
                    id=f"social_var_{idx}", category="social",
                    template=template, base_probability=0.015,
                    conditions=["any"], effects=dict(effects)))
                idx += 1

        # 3. 学习场景变体
        study_scenes = [
            ("数学", ["有一道大题完全不会", "突然搞懂了一种解法", "考试计算错误丢了20分", "老师讲了一个巧妙的解法", "刷了三套卷子", "整理了错题本"]),
            ("英语", ["阅读理解全错了", "作文被老师当范文读了", "背了50个单词", "听力一个都没听懂", "完形填空全对了"]),
            ("物理", ["受力分析画错了", "电磁感应终于想通了", "实验题完全没思路", "公式推导做出来了", "力学大题拿了满分"]),
            ("化学", ["有机推断题卡了半天", "实验操作被老师表扬了", "方程式配平总是出错", "终于搞懂了摩尔计算"]),
            ("语文", ["作文写跑题了", "古诗文默写全对了", "文言文翻译一个都不会", "阅读理解拿了高分"]),
            ("生物", ["遗传题终于会做了", "实验设计题没思路", "背了一晚上知识点", "图画得很好被表扬了"]),
        ]

        study_effects_bad = [
            {"mood": -0.04, "confidence": -0.03, "score": -2.0},
            {"mood": -0.05, "anxiety": 0.03, "score": -1.5},
            {"mood": -0.03, "anxiety": 0.02, "score": -1.0},
        ]
        study_effects_good = [
            {"mood": 0.04, "confidence": 0.03, "score": 2.0},
            {"mood": 0.05, "motivation": 0.03, "score": 1.5},
            {"mood": 0.03, "confidence": 0.02, "score": 1.0},
        ]

        for subject, scenes in study_scenes:
            for scene in scenes:
                is_negative = any(w in scene for w in ["不会", "错", "没", "跑题", "出错", "卡", "一个都"])
                effects = random.choice(study_effects_bad if is_negative else study_effects_good)
                template = f"【学习·{subject}】{scene}，{'有点沮丧' if is_negative else '很有成就感'}。"
                self.events.append(RandomEvent(
                    id=f"study_var_{idx}", category="daily",
                    template=template, base_probability=0.02,
                    conditions=["any"], effects=dict(effects)))
                idx += 1

        # 4. 日常生活变体
        daily_scenes_weather = [
            ("暴雨", {"mood": -0.02, "fatigue": 0.02}),
            ("大雪", {"mood": 0.02}),
            ("雾霾", {"mood": -0.03, "fatigue": 0.02}),
            ("高温38度", {"mood": -0.04, "fatigue": 0.03}),
            ("阳光明媚", {"mood": 0.04}),
            ("凉爽宜人", {"mood": 0.03}),
            ("闷热潮湿", {"mood": -0.03, "fatigue": 0.02}),
            ("大风", {"mood": -0.01}),
        ]

        daily_scenes_food = [
            ("食堂的菜特别难吃", {"mood": -0.03}),
            ("食堂出了新菜还挺好吃", {"mood": 0.03}),
            ("外卖被偷了", {"mood": -0.05, "anxiety": 0.02}),
            ("吃到了家乡的味道", {"mood": 0.04}),
            ("和同学一起吃了顿好的", {"mood": 0.04, "social": 0.02}),
            ("喝了杯奶茶心情好了很多", {"mood": 0.04}),
            ("泡面成了主食", {"mood": -0.02, "fatigue": 0.02}),
        ]

        daily_scenes_transport = [
            ("公交车上被人踩了一脚", {"mood": -0.02}),
            ("骑车差点被车撞了", {"mood": -0.06, "anxiety": 0.04}),
            ("下雨天没带伞淋了一身", {"mood": -0.04, "fatigue": 0.02}),
            ("路上看到了一只可爱的小猫", {"mood": 0.03}),
            ("迟到了被记名", {"mood": -0.04, "anxiety": 0.02}),
            ("今天一路绿灯心情很好", {"mood": 0.02}),
        ]

        daily_scenes_misc = [
            ("手机收到一条好消息", {"mood": 0.04}),
            ("手机收到一条坏消息", {"mood": -0.05, "anxiety": 0.03}),
            ("看了一部感人的电影", {"mood": 0.03}),
            ("听了一首歌突然想哭", {"mood": -0.02}),
            ("在书店发现了一本好书", {"mood": 0.03, "motivation": 0.02}),
            ("在操场散步心情好了很多", {"mood": 0.04, "anxiety": -0.02}),
            ("晚上看到了很美的月亮", {"mood": 0.03}),
            ("被蚊子咬了好几个包", {"mood": -0.02}),
            ("洗了个热水澡感觉活过来了", {"mood": 0.03, "fatigue": -0.03}),
            ("做了一个很美的梦", {"mood": 0.03}),
            ("做了一个噩梦", {"mood": -0.04, "anxiety": 0.02}),
            ("收到了一封感谢信", {"mood": 0.05, "confidence": 0.02}),
            ("被陌生人夸奖了", {"mood": 0.04, "confidence": 0.02}),
            ("排队排了很久", {"mood": -0.02, "fatigue": 0.01}),
            ("发现了一家好吃的小店", {"mood": 0.03}),
            ("理发师剪坏了", {"mood": -0.04}),
            ("穿了新衣服被夸了", {"mood": 0.03}),
            ("眼镜坏了看不清黑板", {"mood": -0.03, "anxiety": 0.02}),
        ]

        for scene, effects in daily_scenes_weather:
            self.events.append(RandomEvent(
                id=f"daily_weather_{idx}", category="daily",
                template=f"【天气】今天{scene}，{'心情也跟着受影响' if any(v < 0 for v in effects.values()) else '感觉还不错'}。",
                base_probability=0.03, conditions=["any"], effects=dict(effects)))
            idx += 1

        for scene, effects in daily_scenes_food:
            self.events.append(RandomEvent(
                id=f"daily_food_{idx}", category="daily",
                template=f"【饮食】{scene}。",
                base_probability=0.025, conditions=["any"], effects=dict(effects)))
            idx += 1

        for scene, effects in daily_scenes_transport:
            self.events.append(RandomEvent(
                id=f"daily_transport_{idx}", category="daily",
                template=f"【通勤】{scene}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        for scene, effects in daily_scenes_misc:
            self.events.append(RandomEvent(
                id=f"daily_misc_{idx}", category="daily",
                template=f"【日常】{scene}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 5. 心理状态变体
        mental_scenes = [
            ("突然感到一阵莫名的恐慌", {"mood": -0.06, "anxiety": 0.06}),
            ("突然觉得一切都没意义", {"mood": -0.08, "motivation": -0.05}),
            ("在厕所里偷偷哭了一场", {"mood": -0.05, "anxiety": -0.02}),
            ("对着镜子笑了笑，觉得自己还行", {"mood": 0.04, "confidence": 0.03}),
            ("突然很想家", {"mood": -0.04, "anxiety": 0.02}),
            ("觉得自己被全世界抛弃了", {"mood": -0.10, "anxiety": 0.06}),
            ("突然充满了斗志", {"mood": 0.06, "motivation": 0.06}),
            ("觉得自己什么都做不好", {"mood": -0.07, "confidence": -0.05}),
            ("对未来充满了期待", {"mood": 0.05, "motivation": 0.04}),
            ("突然觉得很平静", {"mood": 0.04, "anxiety": -0.04}),
            ("压力大到想摔东西", {"mood": -0.06, "anxiety": 0.05}),
            ("觉得自己被误解了", {"mood": -0.05, "anxiety": 0.03}),
            ("突然想通了一些事", {"mood": 0.05, "anxiety": -0.03}),
            ("对自己的未来感到迷茫", {"mood": -0.04, "anxiety": 0.04, "motivation": -0.02}),
            ("觉得自己比想象中坚强", {"mood": 0.04, "confidence": 0.04, "resilience": 0.02}),
            ("突然很想找人倾诉", {"mood": -0.03, "social": 0.02}),
            ("觉得自己在浪费时间", {"mood": -0.05, "anxiety": 0.03, "motivation": -0.02}),
            ("突然感到一阵幸福感", {"mood": 0.06}),
            ("对别人的成功感到焦虑", {"mood": -0.04, "anxiety": 0.04}),
            ("觉得自己很幸运", {"mood": 0.05, "confidence": 0.02}),
        ]

        for scene, effects in mental_scenes:
            self.events.append(RandomEvent(
                id=f"mental_{idx}", category="mental",
                template=f"【内心】{scene}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 6. 考试相关变体
        exam_scenes = [
            ("考前一周", "突然觉得什么都没复习好", {"anxiety": 0.06, "mood": -0.04}),
            ("考前一周", "把错题本翻了一遍", {"anxiety": -0.02, "confidence": 0.02, "score": 1.0}),
            ("考前一周", "和同学一起在教室复习到很晚", {"fatigue": 0.04, "motivation": 0.03}),
            ("考前一晚", "翻来覆去睡不着", {"sleep": -1.0, "anxiety": 0.05}),
            ("考前一晚", "把重点过了一遍就睡了", {"anxiety": -0.02, "sleep": 0.2}),
            ("考试当天", "早上起来肚子疼", {"mood": -0.05, "fatigue": 0.04}),
            ("考试当天", "深呼吸走进考场", {"anxiety": -0.03}),
            ("考试中", "第一题就不会做", {"anxiety": 0.06, "mood": -0.04}),
            ("考试中", "题目比预想的简单", {"anxiety": -0.04, "mood": 0.04}),
            ("考试中", "时间不够了还有两道大题", {"anxiety": 0.05}),
            ("考试中", "旁边同学一直在抖腿", {"mood": -0.02, "anxiety": 0.02}),
            ("考试后", "和同学对答案发现错了好多", {"mood": -0.08, "anxiety": 0.05}),
            ("考试后", "感觉发挥得还不错", {"mood": 0.06, "confidence": 0.04}),
            ("考试后", "不敢和别人对答案", {"anxiety": 0.03}),
            ("出成绩", "比预期高了很多", {"mood": 0.10, "confidence": 0.06}),
            ("出成绩", "比预期低了很多", {"mood": -0.10, "anxiety": 0.06, "confidence": -0.05}),
            ("出成绩", "和上次差不多", {"mood": 0.01}),
        ]

        for period, scene, effects in exam_scenes:
            self.events.append(RandomEvent(
                id=f"exam_{idx}", category="pressure",
                template=f"【{period}】{scene}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 7. 师生互动变体
        teacher_scenes = [
            ("班主任", "找你谈话了解最近状态", {"mood": 0.03, "anxiety": 0.02}),
            ("班主任", "在家长会上表扬了你", {"mood": 0.05, "confidence": 0.03}),
            ("班主任", "批评你最近上课走神", {"mood": -0.05, "anxiety": 0.03}),
            ("数学老师", "课后单独给你讲了一道难题", {"mood": 0.04, "confidence": 0.02, "score": 1.5}),
            ("数学老师", "说你最近退步很明显", {"mood": -0.06, "anxiety": 0.04}),
            ("英语老师", "夸你作文写得好", {"mood": 0.05, "confidence": 0.03}),
            ("英语老师", "让你在全班面前朗读课文", {"mood": -0.03, "anxiety": 0.03}),
            ("物理老师", "说你有学物理的天赋", {"mood": 0.05, "confidence": 0.04, "motivation": 0.03}),
            ("物理老师", "布置了一堆额外作业", {"mood": -0.03, "fatigue": 0.03}),
            ("化学老师", "在实验课上表扬了你", {"mood": 0.04, "confidence": 0.02}),
            ("语文老师", "把你的作文当范文读了", {"mood": 0.06, "confidence": 0.04}),
            ("体育老师", '说"你们学习太辛苦了，今天放松一下"', {"mood": 0.05}),
            ("心理老师", "做了一次心理辅导", {"mood": 0.04, "anxiety": -0.04}),
        ]

        for teacher, scene, effects in teacher_scenes:
            self.events.append(RandomEvent(
                id=f"teacher_{idx}", category="school",
                template=f"【师生】{teacher}{scene}。",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 8. 自习/课堂场景变体
        class_scenes = [
            ("上课时突然被点名回答问题", {"anxiety": 0.04, "confidence": -0.02}),
            ("上课时走神了整整一节课", {"score": -1.0, "mood": -0.02}),
            ("上课时听懂了一个很难的知识点", {"mood": 0.04, "confidence": 0.03, "score": 1.0}),
            ("自习时效率特别高", {"mood": 0.03, "score": 1.5}),
            ("自习时一直在发呆", {"mood": -0.03, "score": -0.5}),
            ("晚自习时偷偷看了会小说", {"mood": 0.02, "score": -0.5, "anxiety": 0.01}),
            ("晚自习时被巡堂老师抓到玩手机", {"mood": -0.06, "anxiety": 0.04}),
            ("课堂上和同学传纸条", {"mood": 0.02}),
            ("课堂上睡着了被老师叫醒", {"mood": -0.05, "anxiety": 0.03}),
            ("课间时在走廊上眺望远方", {"mood": 0.02, "fatigue": -0.02}),
            ("课间时被同学拉去打球", {"mood": 0.03, "fatigue": 0.02}),
            ("午休时在桌子上趴了一会", {"fatigue": -0.04, "mood": 0.01}),
            ("午休时去图书馆看书", {"mood": 0.02, "score": 0.5}),
        ]

        for scene, effects in class_scenes:
            self.events.append(RandomEvent(
                id=f"class_{idx}", category="daily",
                template=f"【课堂】{scene}。",
                base_probability=0.025, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 9. 季节/时间变体
        seasonal = [
            ("开学季", "新学期开始了，你给自己定了新目标", {"motivation": 0.05}),
            ("秋天", "窗外的叶子黄了，你突然有点伤感", {"mood": -0.02}),
            ("冬天", "教室里冷得像冰窖，手指都冻僵了", {"fatigue": 0.03, "mood": -0.02}),
            ("冬天", "下了第一场雪，同学们都很兴奋", {"mood": 0.04}),
            ("春天", "花开了，心情也跟着好起来", {"mood": 0.04}),
            ("夏天", "热得根本静不下心来学习", {"fatigue": 0.04, "mood": -0.03}),
            ("中秋节", "不能回家，在学校吃月饼", {"mood": -0.03}),
            ("国庆节", "放了几天假终于可以休息了", {"mood": 0.06, "fatigue": -0.05}),
            ("元旦", "新的一年到了，希望一切顺利", {"mood": 0.03, "motivation": 0.03}),
            ("元宵节", "在学校吃了汤圆，想家了", {"mood": -0.02}),
            ("清明节", "放假一天，在家休息", {"mood": 0.03, "fatigue": -0.03}),
            ("端午节", "吃了粽子，和同学一起看了龙舟赛", {"mood": 0.04}),
        ]

        for season, scene, effects in seasonal:
            self.events.append(RandomEvent(
                id=f"seasonal_{idx}", category="daily",
                template=f"【{season}】{scene}。",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # 10. 大量细节变体（通过组合生成）
        detail_templates = [
            ("今天{person}说了一句话让你想了很久", "mental", {"mood": -0.02, "anxiety": 0.02}),
            ("在{place}遇到了一个很久没见的朋友", "social", {"mood": 0.04, "social": 0.02}),
            ("{activity}的时候突然想到了一个解题思路", "daily", {"mood": 0.03, "score": 1.0}),
            ("发现{item}不见了，找了半天", "daily", {"mood": -0.03, "anxiety": 0.02}),
            ("收到了{person}的一条鼓励短信", "social", {"mood": 0.04, "motivation": 0.02}),
            ("在{place}看到了{scene_detail}", "daily", {"mood": 0.02}),
            ("今天{activity}时状态特别好", "daily", {"mood": 0.03, "confidence": 0.02}),
            ("{person}今天对你特别{attitude}", "social", {"mood": 0.03}),
            ("{person}今天对你特别{attitude_bad}", "social", {"mood": -0.04, "anxiety": 0.02}),
            ("在{place}听到了{sound_effect}", "daily", {"mood": 0.02}),
        ]

        persons = ["老师", "同学", "同桌", "班长", "学委", "班主任", "妈妈", "爸爸", "朋友", "室友"]
        places = ["教室", "操场", "食堂", "图书馆", "走廊", "校门口", "小卖部", "厕所", "天台", "宿舍"]
        activities = ["做题", "背书", "复习", "听课", "自习", "跑步", "吃饭", "走路", "发呆", "看书"]
        items = ["笔", "橡皮", "课本", "手机", "钱包", "钥匙", "水杯", "笔记本", "耳机", "手表"]
        scenes_detail = ["一对老夫妻在散步", "一群孩子在玩耍", "一只流浪猫", "一朵很美的花", "一片落叶", "一道彩虹"]
        attitudes = ["热情", "温柔", "耐心", "友善", "关心"]
        attitudes_bad = ["冷淡", "严厉", "不耐烦", "敷衍"]
        sound_effects = ["一首好听的歌", "有人在弹吉他", "远处的笑声", "风吹过树叶的声音", "雨滴打在窗户上的声音"]

        for template, category, effects in detail_templates:
            for _ in range(20):  # 每个模板生成20个变体
                filled = template.format(
                    person=random.choice(persons),
                    place=random.choice(places),
                    activity=random.choice(activities),
                    item=random.choice(items),
                    scene_detail=random.choice(scenes_detail),
                    attitude=random.choice(attitudes),
                    attitude_bad=random.choice(attitudes_bad),
                    sound_effect=random.choice(sound_effects),
                )
                self.events.append(RandomEvent(
                    id=f"detail_{idx}", category=category,
                    template=f"【日常】{filled}。",
                    base_probability=0.01, conditions=["any"], effects=dict(effects)))
                idx += 1

        # 11. 组合事件（两个因素叠加）
        combo_pairs = [
            ("考试前一晚", "还下着暴雨", {"anxiety": 0.06, "sleep": -0.5, "mood": -0.04}),
            ("心情不好的时候", "同桌还一直在旁边叹气", {"mood": -0.06, "anxiety": 0.03}),
            ("感冒了", "正好赶上月考", {"mood": -0.08, "fatigue": 0.06, "score": -4.0}),
            ("被老师批评了", "回到座位发现作业本不见了", {"mood": -0.08, "anxiety": 0.05}),
            ("考试进步了", "爸妈特别开心", {"mood": 0.08, "confidence": 0.05, "motivation": 0.04}),
            ("失眠了", "第二天还有体育测试", {"fatigue": 0.06, "mood": -0.05}),
            ("和朋友吵架了", "正好赶上生日", {"mood": -0.08, "social": -0.02}),
            ("作业没写完", "老师说要检查", {"anxiety": 0.06, "mood": -0.05}),
            ("手机被没收了", "还被叫了家长", {"mood": -0.10, "anxiety": 0.06}),
            ("考了全班第一", "但好朋友考砸了", {"mood": 0.02, "anxiety": 0.02}),
        ]

        for scene1, scene2, effects in combo_pairs:
            self.events.append(RandomEvent(
                id=f"combo_{idx}", category="daily",
                template=f"【组合】{scene1}，{scene2}。",
                base_probability=0.01, conditions=["any"], effects=dict(effects)))
            idx += 1

        # === 大规模组合生成 ===

        # A. 人物 × 动作 × 结果
        people = [
            "同桌", "班长", "学委", "好朋友", "室友", "邻座同学", "后桌同学",
            "转学生", "插班生", "留级生", "体育委员", "文艺委员", "课代表",
        ]
        actions_positive = [
            ("主动教你做题", {"score": 1.5, "mood": 0.03, "confidence": 0.02}),
            ("分享了复习资料", {"score": 1.0, "mood": 0.02}),
            ("夸你最近进步了", {"mood": 0.04, "confidence": 0.03}),
            ("请你吃了零食", {"mood": 0.03}),
            ("帮你占了座", {"mood": 0.02}),
            ("和你一起刷题", {"score": 1.0, "mood": 0.02, "motivation": 0.02}),
            ("给你讲了一个笑话", {"mood": 0.03}),
            ("帮你带了饭", {"mood": 0.02}),
            ("在你难过时安慰了你", {"mood": 0.05, "anxiety": -0.03}),
            ("和你一起跑步放松", {"mood": 0.03, "fatigue": -0.02, "sleep": 0.2}),
            ("送了你一本参考书", {"mood": 0.03, "score": 0.5}),
            ("帮你解答了一个疑惑", {"mood": 0.03, "confidence": 0.02}),
            ("鼓励你不要放弃", {"mood": 0.04, "motivation": 0.04}),
            ("和你讨论了学习方法", {"mood": 0.02, "score": 0.5}),
            ("帮你检查了作业", {"mood": 0.02}),
        ]
        actions_negative = [
            ("抄袭你的作业被你发现了", {"mood": -0.04, "anxiety": 0.02}),
            ("在背后说了你坏话", {"mood": -0.06, "anxiety": 0.04}),
            ("不小心弄坏了你的东西", {"mood": -0.04}),
            ("考试时偷看你的答案", {"mood": -0.03, "anxiety": 0.03}),
            ("借了你的钱没还", {"mood": -0.04, "anxiety": 0.02}),
            ("把你告诉他的秘密说出去了", {"mood": -0.07, "anxiety": 0.04, "social": -0.02}),
            ("在你面前炫耀成绩", {"mood": -0.04, "anxiety": 0.03}),
            ("故意不理你", {"mood": -0.05, "anxiety": 0.03}),
            ("在老师面前告了你的状", {"mood": -0.05, "anxiety": 0.04}),
            ("抢了你的座位", {"mood": -0.03}),
        ]

        for person in people:
            for action, effects in actions_positive:
                self.events.append(RandomEvent(
                    id=f"peer_pos_{idx}", category="social",
                    template=f"【同学】{person}{action}。",
                    base_probability=0.012, conditions=["any"], effects=dict(effects)))
                idx += 1
            for action, effects in actions_negative:
                self.events.append(RandomEvent(
                    id=f"peer_neg_{idx}", category="social",
                    template=f"【同学】{person}{action}。",
                    base_probability=0.008, conditions=["any"], effects=dict(effects)))
                idx += 1

        # B. 科目 × 题型 × 结果
        subjects = ["数学", "英语", "物理", "化学", "语文", "生物"]
        question_types = ["选择题", "填空题", "大题", "实验题", "作文", "阅读理解", "完形填空", "计算题", "推导题", "证明题"]
        results_bad = [
            ("完全没思路", {"score": -2.0, "mood": -0.04, "anxiety": 0.03}),
            ("算错了", {"score": -1.5, "mood": -0.03}),
            ("时间不够没做完", {"score": -1.0, "mood": -0.03, "anxiety": 0.02}),
            ("审题错误", {"score": -1.5, "mood": -0.03}),
            ("公式记混了", {"score": -1.0, "mood": -0.02}),
        ]
        results_good = [
            ("全对了", {"score": 2.0, "mood": 0.05, "confidence": 0.03}),
            ("思路很清晰", {"score": 1.5, "mood": 0.04, "confidence": 0.02}),
            ("比上次进步了", {"score": 1.0, "mood": 0.04, "motivation": 0.02}),
            ("做题速度很快", {"score": 1.0, "mood": 0.03}),
            ("找到了巧妙解法", {"score": 1.5, "mood": 0.05, "confidence": 0.03}),
        ]

        for subject in subjects:
            for qtype in question_types:
                for result, effects in results_bad + results_good:
                    self.events.append(RandomEvent(
                        id=f"study_{idx}", category="daily",
                        template=f"【学习】{subject}{qtype}{result}。",
                        base_probability=0.01, conditions=["any"], effects=dict(effects)))
                    idx += 1

        # C. 时间 × 场景 × 感受
        times = ["早上", "上午", "中午", "下午", "傍晚", "晚自习", "深夜", "凌晨"]
        time_scenes = [
            ("起床时觉得很累", {"fatigue": 0.03, "mood": -0.02}),
            ("在教室里发呆", {"mood": -0.02}),
            ("吃饭时和同学聊天", {"mood": 0.02, "social": 0.01}),
            ("在图书馆看书", {"mood": 0.02, "score": 0.5}),
            ("在操场上散步", {"mood": 0.03, "anxiety": -0.02}),
            ("做题做到一半困了", {"fatigue": 0.03, "mood": -0.02}),
            ("突然想到了一个知识点", {"mood": 0.03, "score": 0.5}),
            ("被窗外的风景吸引了", {"mood": 0.02}),
            ("听到隔壁班在上音乐课", {"mood": 0.02}),
            ("看到黑板上的倒计时", {"anxiety": 0.02}),
            ("发现忘带课本了", {"mood": -0.03, "anxiety": 0.02}),
            ("偷偷看了一眼手机", {"mood": 0.01, "anxiety": 0.01}),
            ("和同桌对视笑了", {"mood": 0.03}),
            ("打了个盹", {"fatigue": -0.03, "mood": 0.01}),
            ("写了一封信给未来的自己", {"mood": 0.02, "motivation": 0.03}),
        ]

        for time in times:
            for scene, effects in time_scenes:
                self.events.append(RandomEvent(
                    id=f"time_{idx}", category="daily",
                    template=f"【{time}】{scene}。",
                    base_probability=0.012, conditions=["any"], effects=dict(effects)))
                idx += 1

        # D. 情绪 × 触发 × 反应
        emotions = [
            ("焦虑", {"anxiety": 0.04, "mood": -0.03}),
            ("开心", {"mood": 0.05}),
            ("愤怒", {"mood": -0.06, "anxiety": 0.03}),
            ("悲伤", {"mood": -0.06, "motivation": -0.03}),
            ("恐惧", {"anxiety": 0.05, "mood": -0.04}),
            ("惊喜", {"mood": 0.06}),
            ("嫉妒", {"mood": -0.04, "motivation": 0.02}),
            ("羞耻", {"mood": -0.05, "anxiety": 0.03}),
            ("自豪", {"mood": 0.05, "confidence": 0.04}),
            ("孤独", {"mood": -0.05, "anxiety": 0.02}),
            ("感恩", {"mood": 0.04, "social": 0.02}),
            ("迷茫", {"mood": -0.03, "anxiety": 0.03, "motivation": -0.02}),
            ("平静", {"mood": 0.03, "anxiety": -0.03}),
            ("兴奋", {"mood": 0.05, "motivation": 0.03}),
            ("疲惫", {"fatigue": 0.05, "mood": -0.03}),
            ("释然", {"mood": 0.04, "anxiety": -0.04}),
            ("紧张", {"anxiety": 0.04, "mood": -0.02}),
            ("期待", {"mood": 0.03, "motivation": 0.03}),
            ("失望", {"mood": -0.05, "confidence": -0.03}),
            ("满足", {"mood": 0.04, "confidence": 0.02}),
        ]
        triggers = [
            "看到成绩单时", "和同学聊天时", "独自一人时", "上课时", "做题时",
            "吃饭时", "睡前", "起床时", "跑步时", "听歌时",
            "看到父母时", "想到未来时", "回忆过去时", "被表扬时", "被批评时",
        ]

        for emotion, effects in emotions:
            for trigger in triggers:
                self.events.append(RandomEvent(
                    id=f"emo_{idx}", category="mental",
                    template=f"【情绪】{trigger}突然感到一阵{emotion}。",
                    base_probability=0.01, conditions=["any"], effects=dict(effects)))
                idx += 1

        # E. 季节 × 天气 × 活动
        seasons_weather = [
            ("春天", "阳光明媚", {"mood": 0.04}),
            ("春天", "下着绵绵细雨", {"mood": -0.02}),
            ("春天", "刮大风", {"mood": -0.01}),
            ("夏天", "酷热难耐", {"fatigue": 0.04, "mood": -0.03}),
            ("夏天", "突然下暴雨", {"mood": -0.02}),
            ("夏天", "空调开得很足", {"mood": 0.02}),
            ("秋天", "天高气爽", {"mood": 0.04}),
            ("秋天", "落叶纷飞", {"mood": 0.02}),
            ("秋天", "有点凉意", {"mood": 0.02}),
            ("冬天", "寒风刺骨", {"fatigue": 0.03, "mood": -0.02}),
            ("冬天", "下雪了", {"mood": 0.03}),
            ("冬天", "教室暖气不足", {"fatigue": 0.02, "mood": -0.02}),
        ]
        weather_activities = [
            ("在教室里学习", {"score": 0.5}),
            ("在操场上活动", {"mood": 0.02, "fatigue": 0.01}),
            ("在食堂吃饭", {"mood": 0.01}),
            ("在图书馆看书", {"score": 0.5, "mood": 0.02}),
            ("在宿舍休息", {"fatigue": -0.03}),
            ("在走廊上透气", {"mood": 0.02}),
        ]

        for season, weather, weather_effects in seasons_weather:
            for activity, activity_effects in weather_activities:
                combined = dict(weather_effects)
                for k, v in activity_effects.items():
                    combined[k] = combined.get(k, 0) + v
                self.events.append(RandomEvent(
                    id=f"season_act_{idx}", category="daily",
                    template=f"【{season}】{weather}，{activity}。",
                    base_probability=0.01, conditions=["any"], effects=combined))
                idx += 1

        # F. 食物 × 反应
        foods = [
            ("红烧肉", {"mood": 0.03}),
            ("麻辣烫", {"mood": 0.03}),
            ("泡面", {"mood": 0.01, "fatigue": 0.01}),
            ("包子", {"mood": 0.02}),
            ("炒饭", {"mood": 0.02}),
            ("面条", {"mood": 0.02}),
            ("饺子", {"mood": 0.03}),
            ("炸鸡", {"mood": 0.04}),
            ("奶茶", {"mood": 0.04}),
            ("水果", {"mood": 0.02, "fatigue": -0.01}),
            ("面包", {"mood": 0.01}),
            ("盒饭", {"mood": 0.01}),
            ("烧烤", {"mood": 0.04}),
            ("火锅", {"mood": 0.05}),
            ("冰淇淋", {"mood": 0.03}),
            ("咖啡", {"mood": 0.02, "fatigue": -0.02}),
            ("牛奶", {"mood": 0.02, "sleep": 0.1}),
            ("鸡蛋", {"mood": 0.01}),
        ]
        food_reactions = [
            ("吃到了，心情好了不少", 0),
            ("发现今天的特别好吃", 0.01),
            ("今天的不太新鲜", -0.02),
            ("排队排了很久才买到", -0.01),
            ("和同学一起分享了", 0.02),
            ("食堂阿姨多给了一些", 0.02),
        ]

        for food, food_effects in foods:
            for reaction, mood_adj in food_reactions:
                combined = dict(food_effects)
                combined["mood"] = combined.get("mood", 0) + mood_adj
                self.events.append(RandomEvent(
                    id=f"food_{idx}", category="daily",
                    template=f"【饮食】{food}，{reaction}。",
                    base_probability=0.01, conditions=["any"], effects=combined))
                idx += 1

        # G. 体育活动 × 感受
        sports = [
            ("跑步", {"mood": 0.03, "fatigue": 0.02, "sleep": 0.2}),
            ("打篮球", {"mood": 0.04, "fatigue": 0.03, "social": 0.02}),
            ("打羽毛球", {"mood": 0.03, "fatigue": 0.02}),
            ("踢足球", {"mood": 0.04, "fatigue": 0.03, "social": 0.02}),
            ("跳绳", {"mood": 0.02, "fatigue": 0.02}),
            ("做操", {"mood": 0.02}),
            ("散步", {"mood": 0.03, "anxiety": -0.02}),
            ("瑜伽", {"mood": 0.03, "anxiety": -0.03}),
            ("乒乓球", {"mood": 0.03, "social": 0.02}),
        ]
        sport_reactions = [
            "出了一身汗，感觉很爽",
            "虽然累但心情好了很多",
            "和同学一起运动很开心",
            "运动完后学习效率提高了",
            "有点受伤但还好",
            "今天状态不错发挥很好",
        ]

        for sport, sport_effects in sports:
            for reaction in sport_reactions:
                self.events.append(RandomEvent(
                    id=f"sport_{idx}", category="daily",
                    template=f"【运动】{sport}，{reaction}。",
                    base_probability=0.01, conditions=["any"], effects=dict(sport_effects)))
                idx += 1

        # H. 娱乐 × 感受
        entertainments = [
            ("看小说", {"mood": 0.03, "score": -0.5}),
            ("刷短视频", {"mood": 0.02, "score": -0.5, "fatigue": 0.01}),
            ("追剧", {"mood": 0.03, "score": -0.5}),
            ("听音乐", {"mood": 0.04, "anxiety": -0.02}),
            ("玩游戏", {"mood": 0.04, "score": -0.5, "anxiety": 0.01}),
            ("看漫画", {"mood": 0.03}),
            ("和朋友聊天", {"mood": 0.04, "social": 0.02}),
            ("逛街", {"mood": 0.04, "fatigue": 0.02}),
            ("看电影", {"mood": 0.04}),
            ("唱歌", {"mood": 0.05, "anxiety": -0.02}),
            ("画画", {"mood": 0.03, "anxiety": -0.02}),
            ("写日记", {"mood": 0.03, "anxiety": -0.02}),
            ("弹吉他", {"mood": 0.04}),
            ("做手工", {"mood": 0.03}),
            ("拍照", {"mood": 0.02}),
        ]
        entertainment_reactions = [
            "放松了一会",
            "但有点罪恶感",
            "心情好了很多",
            "停不下来",
            "很享受这段时光",
            "暂时忘记了烦恼",
        ]

        for ent, ent_effects in entertainments:
            for reaction in entertainment_reactions:
                combined = dict(ent_effects)
                if "罪恶感" in reaction:
                    combined["anxiety"] = combined.get("anxiety", 0) + 0.02
                self.events.append(RandomEvent(
                    id=f"ent_{idx}", category="daily",
                    template=f"【娱乐】{ent}，{reaction}。",
                    base_probability=0.01, conditions=["any"], effects=combined))
                idx += 1

        # I. 内心独白系列
        inner_monologues = [
            ("我到底在干什么", {"mood": -0.04, "anxiety": 0.03}),
            ("我是不是比别人笨", {"mood": -0.05, "confidence": -0.04}),
            ("我好想回家", {"mood": -0.04, "anxiety": 0.02}),
            ("我真的能考上大学吗", {"anxiety": 0.04, "mood": -0.03}),
            ("我已经很努力了", {"mood": 0.03, "confidence": 0.02}),
            ("我不会让爸妈失望的", {"motivation": 0.04, "anxiety": 0.02}),
            ("今天也要加油", {"mood": 0.03, "motivation": 0.03}),
            ("我好像有点进步了", {"mood": 0.04, "confidence": 0.03}),
            ("别人怎么都比我强", {"mood": -0.05, "anxiety": 0.04}),
            ("我需要休息一下", {"fatigue": -0.03, "mood": 0.02}),
            ("时间过得好快", {"anxiety": 0.02}),
            ("我还来得及吗", {"anxiety": 0.03, "mood": -0.02}),
            ("我一定要坚持下去", {"motivation": 0.04}),
            ("我好累啊", {"fatigue": 0.03, "mood": -0.03}),
            ("我不能放弃", {"motivation": 0.05, "anxiety": 0.01}),
            ("也许我可以的", {"mood": 0.03, "confidence": 0.03}),
            ("我恨这个考试制度", {"mood": -0.04, "anxiety": 0.02}),
            ("我只想好好睡一觉", {"fatigue": 0.02, "mood": -0.02}),
            ("我相信自己", {"mood": 0.04, "confidence": 0.04}),
            ("我好迷茫", {"mood": -0.03, "anxiety": 0.03, "motivation": -0.02}),
        ]

        for monologue, effects in inner_monologues:
            self.events.append(RandomEvent(
                id=f"inner_{idx}", category="mental",
                template=f"【内心独白】脑海里突然闪过一个念头：「{monologue}」",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # J. 梦境系列
        dreams = [
            ("梦见自己在考场上一道题都不会", {"anxiety": 0.04, "mood": -0.03}),
            ("梦见考了全校第一", {"mood": 0.04, "confidence": 0.02}),
            ("梦见和好朋友吵架了", {"mood": -0.03, "anxiety": 0.02}),
            ("梦见回到了小时候", {"mood": 0.03}),
            ("梦见被老师批评", {"anxiety": 0.03, "mood": -0.02}),
            ("梦见高考结束了", {"mood": 0.04, "anxiety": -0.03}),
            ("梦见在天上飞", {"mood": 0.04}),
            ("梦见被人追赶", {"anxiety": 0.03, "mood": -0.02}),
            ("梦见去世的亲人", {"mood": -0.05, "anxiety": 0.02}),
            ("梦见自己变聪明了", {"mood": 0.03, "confidence": 0.02}),
            ("梦见迟到", {"anxiety": 0.03}),
            ("梦见和喜欢的人在一起", {"mood": 0.05}),
            ("梦见作业没写完", {"anxiety": 0.03, "mood": -0.02}),
            ("梦见放假了", {"mood": 0.04}),
            ("梦见迷路了", {"anxiety": 0.02, "mood": -0.02}),
        ]

        for dream, effects in dreams:
            self.events.append(RandomEvent(
                id=f"dream_{idx}", category="mental",
                template=f"【梦境】{dream}，醒来后{'心情久久不能平复' if any(v > 0 for v in effects.values()) else '心里有点不安'}。",
                base_probability=0.012, conditions=["any"], effects=dict(effects)))
            idx += 1

        # K. 回忆系列
        memories = [
            ("想起了小学时的快乐时光", {"mood": 0.04}),
            ("想起了初中时的好朋友", {"mood": 0.03, "social": 0.01}),
            ("想起了以前被老师表扬的场景", {"mood": 0.03, "confidence": 0.02}),
            ("想起了以前被欺负的经历", {"mood": -0.05, "anxiety": 0.03}),
            ("想起了爸妈为你付出的一切", {"mood": 0.03, "motivation": 0.03}),
            ("想起了自己的梦想", {"mood": 0.03, "motivation": 0.04}),
            ("想起了以前偷懒的日子", {"mood": -0.03, "anxiety": 0.02}),
            ("想起了第一次考试失败", {"mood": -0.03, "anxiety": 0.02}),
            ("想起了和同学一起奋斗的日子", {"mood": 0.04, "motivation": 0.03}),
            ("想起了小时候的自己", {"mood": 0.03}),
        ]

        for memory, effects in memories:
            self.events.append(RandomEvent(
                id=f"memory_{idx}", category="mental",
                template=f"【回忆】{memory}。",
                base_probability=0.012, conditions=["any"], effects=dict(effects)))
            idx += 1

        # L. 未来想象系列
        futures = [
            ("想象自己考上理想大学的样子", {"mood": 0.04, "motivation": 0.04}),
            ("想象自己落榜的场景", {"anxiety": 0.05, "mood": -0.04}),
            ("想象毕业后和同学各奔东西", {"mood": -0.02}),
            ("想象以后的工作生活", {"mood": 0.02, "motivation": 0.02}),
            ("想象高考结束那天", {"mood": 0.03, "anxiety": -0.02}),
            ("想象自己站在大学门口", {"mood": 0.04, "motivation": 0.03}),
            ("想象如果复读一年", {"anxiety": 0.04, "mood": -0.03}),
            ("想象出国读书", {"mood": 0.03, "motivation": 0.02}),
            ("想象和喜欢的人上同一所大学", {"mood": 0.04, "motivation": 0.03}),
            ("想象自己成为别人羡慕的人", {"mood": 0.04, "confidence": 0.03}),
        ]

        for future, effects in futures:
            self.events.append(RandomEvent(
                id=f"future_{idx}", category="mental",
                template=f"【想象】{future}。",
                base_probability=0.012, conditions=["any"], effects=dict(effects)))
            idx += 1

        # M. 课堂细节 × 科目 × 动作
        class_actions = [
            ("认真听讲", {"score": 0.5, "mood": 0.01}),
            ("走神了", {"score": -0.5, "mood": -0.01}),
            ("打瞌睡", {"score": -0.5, "fatigue": -0.02}),
            ("偷偷吃零食", {"mood": 0.02}),
            ("传纸条", {"mood": 0.02}),
            ("被点名回答问题", {"anxiety": 0.02}),
            ("回答正确被表扬", {"mood": 0.03, "confidence": 0.02}),
            ("回答错误被批评", {"mood": -0.03, "anxiety": 0.02}),
            ("做了笔记", {"score": 0.3}),
            ("没听懂", {"mood": -0.02, "anxiety": 0.02}),
            ("听懂了", {"mood": 0.02, "confidence": 0.01}),
            ("和同学讨论", {"mood": 0.02, "social": 0.01}),
            ("举手提问", {"confidence": 0.02}),
            ("在课本上画画", {"mood": 0.01}),
            ("看窗外发呆", {"mood": 0.01}),
        ]

        for subject in subjects:
            for action, effects in class_actions:
                self.events.append(RandomEvent(
                    id=f"class_{idx}", category="daily",
                    template=f"【课堂·{subject}】{action}。",
                    base_probability=0.012, conditions=["any"], effects=dict(effects)))
                idx += 1

        # N. 晚自习场景
        night_study = [
            ("效率很高，刷了三套卷子", {"score": 1.5, "mood": 0.03}),
            ("一直在发呆", {"score": -0.5, "mood": -0.02}),
            ("偷偷看了会手机", {"mood": 0.02, "anxiety": 0.01}),
            ("和同学讨论问题", {"score": 0.5, "mood": 0.02, "social": 0.01}),
            ("困得不行趴桌子睡了", {"fatigue": -0.03, "score": -0.3}),
            ("被巡堂老师发现玩手机", {"mood": -0.05, "anxiety": 0.04}),
            ("整理了今天的笔记", {"score": 0.5, "mood": 0.02}),
            ("做错题做到崩溃", {"mood": -0.05, "anxiety": 0.03}),
            ("突然开窍了一道难题", {"mood": 0.05, "confidence": 0.03, "score": 1.0}),
            ("和同桌偷偷聊天", {"mood": 0.03, "social": 0.01}),
            ("写了一封信给未来的自己", {"mood": 0.02, "motivation": 0.03}),
            ("在草稿纸上涂鸦", {"mood": 0.01}),
            ("做了一套数学卷子", {"score": 0.8, "mood": 0.02}),
            ("背了一晚上英语单词", {"score": 0.5, "fatigue": 0.03}),
            ("复习了明天要考的内容", {"anxiety": -0.02, "score": 0.5}),
        ]

        for scene, effects in night_study:
            self.events.append(RandomEvent(
                id=f"night_{idx}", category="daily",
                template=f"【晚自习】{scene}。",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # O. 课间场景
        break_scenes = [
            ("和同学在走廊上聊天", {"mood": 0.03, "social": 0.02}),
            ("去小卖部买了零食", {"mood": 0.03}),
            ("在教室里趴桌子休息", {"fatigue": -0.03}),
            ("去操场走了两圈", {"mood": 0.02, "fatigue": -0.02}),
            ("和同学打了一会球", {"mood": 0.03, "fatigue": 0.01}),
            ("去厕所躲了一会清净", {"mood": 0.01}),
            ("被同学拉去聊天", {"mood": 0.02, "social": 0.01}),
            ("在教室里刷题", {"score": 0.3, "mood": 0.01}),
            ("去办公室问了老师问题", {"score": 0.5, "confidence": 0.02}),
            ("和同学分享了零食", {"mood": 0.03, "social": 0.02}),
            ("看到隔壁班的 crush", {"mood": 0.03}),
            ("被班主任叫去谈话", {"anxiety": 0.03}),
            ("在走廊上发呆看天", {"mood": 0.02, "anxiety": -0.01}),
            ("去图书馆借了本书", {"mood": 0.02}),
            ("和同学讨论了八卦", {"mood": 0.03, "social": 0.01}),
        ]

        for scene, effects in break_scenes:
            self.events.append(RandomEvent(
                id=f"break_{idx}", category="daily",
                template=f"【课间】{scene}。",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # P. 家庭互动 × 父母 × 话题
        parent_topics = [
            ("问你考了多少分", {"anxiety": 0.04}),
            ("说你瘦了要多吃点", {"mood": 0.02}),
            ("给你买了新衣服", {"mood": 0.03}),
            ("说邻居家孩子考了多少分", {"mood": -0.04, "anxiety": 0.03}),
            ("给你做了好吃的", {"mood": 0.04}),
            ("说'别太累了'", {"mood": 0.03, "anxiety": -0.02}),
            ("说'我们相信你'", {"mood": 0.04, "motivation": 0.03}),
            ("给你塞了零花钱", {"mood": 0.03}),
            ("问你在学校过得好不好", {"mood": 0.02}),
            ("说'考不好也没关系'", {"mood": 0.03, "anxiety": -0.03}),
            ("说'你看看人家'", {"mood": -0.05, "anxiety": 0.04}),
            ("给你报了补习班", {"mood": -0.03, "anxiety": 0.02, "fatigue": 0.02}),
            ("说'高考是唯一的出路'", {"anxiety": 0.05, "mood": -0.03}),
            ("说'不管怎样爸妈都支持你'", {"mood": 0.05, "anxiety": -0.03}),
            ("在你面前哭了", {"mood": -0.06, "anxiety": 0.04}),
            ("给你写了一封信", {"mood": 0.05, "motivation": 0.03}),
        ]

        for parent in ["妈妈", "爸爸", "爷爷", "奶奶"]:
            for topic, effects in parent_topics:
                self.events.append(RandomEvent(
                    id=f"parent_{idx}", category="family",
                    template=f"【家庭】{parent}{topic}。",
                    base_probability=0.012, conditions=["any"], effects=dict(effects)))
                idx += 1

        # Q. 天气 × 心情组合
        weather_moods = [
            ("晴天", "阳光照进教室", {"mood": 0.03}),
            ("阴天", "天灰蒙蒙的", {"mood": -0.02}),
            ("雨天", "听着雨声发呆", {"mood": 0.01}),
            ("雨天", "没带伞淋了一身", {"mood": -0.04, "fatigue": 0.02}),
            ("雪天", "看到雪花很开心", {"mood": 0.04}),
            ("雪天", "路上滑差点摔倒", {"mood": -0.02, "anxiety": 0.01}),
            ("大风", "头发被吹乱了", {"mood": -0.01}),
            ("雾霾", "口罩戴了一天", {"mood": -0.02, "fatigue": 0.01}),
            ("高温", "教室像蒸笼", {"fatigue": 0.03, "mood": -0.03}),
            ("凉爽", "秋高气爽", {"mood": 0.03}),
        ]

        for weather, detail, effects in weather_moods:
            self.events.append(RandomEvent(
                id=f"weather_{idx}", category="daily",
                template=f"【天气】{weather}，{detail}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        # R. 考试科目 × 具体场景
        exam_subject_scenes = [
            ("语文作文写跑题了", {"score": -5.0, "mood": -0.06, "anxiety": 0.04}),
            ("语文古诗文默写全对", {"score": 2.0, "mood": 0.04}),
            ("数学最后一道大题做出来了", {"score": 3.0, "mood": 0.06, "confidence": 0.04}),
            ("数学选择题错了三道", {"score": -3.0, "mood": -0.05}),
            ("英语听力全对", {"score": 2.0, "mood": 0.05, "confidence": 0.03}),
            ("英语作文被扣了很多分", {"score": -3.0, "mood": -0.04}),
            ("物理实验题完全不会", {"score": -4.0, "mood": -0.06, "anxiety": 0.04}),
            ("物理大题解题思路很清晰", {"score": 3.0, "mood": 0.05, "confidence": 0.03}),
            ("化学方程式配平全对", {"score": 2.0, "mood": 0.04}),
            ("化学有机推断卡住了", {"score": -3.0, "mood": -0.04, "anxiety": 0.03}),
            ("生物遗传题做出来了", {"score": 2.0, "mood": 0.04, "confidence": 0.02}),
            ("生物实验设计没思路", {"score": -2.0, "mood": -0.03}),
        ]

        for scene, effects in exam_subject_scenes:
            self.events.append(RandomEvent(
                id=f"exam_subj_{idx}", category="pressure",
                template=f"【考试】{scene}。",
                base_probability=0.015, conditions=["any"], effects=dict(effects)))
            idx += 1

        # S. 生活琐事
        life_trivia = [
            ("洗衣服时发现口袋里有纸币", {"mood": 0.03}),
            ("袜子找不到了另一只", {"mood": -0.01}),
            ("牙膏用完了", {"mood": -0.01}),
            ("手机充电器坏了", {"mood": -0.03, "anxiety": 0.02}),
            ("发现衣服穿反了", {"mood": -0.02}),
            ("眼镜框歪了", {"mood": -0.02}),
            ("钥匙忘带了", {"mood": -0.03, "anxiety": 0.02}),
            ("快递到了", {"mood": 0.03}),
            ("发现了一个好用的文具", {"mood": 0.02}),
            ("钢笔没水了", {"mood": -0.01}),
            ("发现书包破了个洞", {"mold": -0.02}),
            ("水杯漏水了", {"mood": -0.02}),
            ("收到了明信片", {"mood": 0.03}),
            ("发现了一首好听的歌", {"mood": 0.03}),
            ("手机贴膜碎了", {"mood": -0.02}),
        ]

        for trivia, effects in life_trivia:
            if "mold" in effects:
                effects["mood"] = effects.pop("mold")
            self.events.append(RandomEvent(
                id=f"trivia_{idx}", category="daily",
                template=f"【琐事】{trivia}。",
                base_probability=0.01, conditions=["any"], effects=dict(effects)))
            idx += 1

        # T. 校园传说/都市传说
        campus_legends = [
            ("听说学校以前是坟地", {"mood": -0.01}),
            ("听说顶楼闹过鬼", {"mood": -0.01}),
            ("听说以前有学长在操场表白成功了", {"mood": 0.02}),
            ("听说食堂大妈以前是五星级大厨", {"mood": 0.02}),
            ("听说图书馆有宝藏", {"mood": 0.02}),
            ("听说校长年轻时也是学渣", {"mood": 0.03}),
            ("听说隔壁班有人中了彩票", {"mood": 0.02}),
            ("听说高考题是大学老师出的", {"anxiety": 0.02}),
            ("听说今年高考会很难", {"anxiety": 0.03}),
            ("听说明年高考要改革", {"anxiety": 0.02}),
        ]

        for legend, effects in campus_legends:
            self.events.append(RandomEvent(
                id=f"legend_{idx}", category="school",
                template=f"【传闻】{legend}。",
                base_probability=0.01, conditions=["any"], effects=dict(effects)))
            idx += 1

        # U. 作业场景
        homework_scenes = [
            ("作业写到凌晨两点", {"fatigue": 0.06, "sleep": -0.5, "mood": -0.04}),
            ("作业被表扬了", {"mood": 0.04, "confidence": 0.02}),
            ("作业没带被罚站", {"mood": -0.05, "anxiety": 0.03}),
            ("作业太多写不完", {"mood": -0.04, "anxiety": 0.03, "fatigue": 0.03}),
            ("作业很少提前写完了", {"mood": 0.04}),
            ("抄了同学的作业", {"mood": 0.01, "anxiety": 0.02}),
            ("作业全对", {"mood": 0.04, "confidence": 0.03}),
            ("作业错了很多", {"mood": -0.04, "anxiety": 0.02}),
            ("帮同学讲作业", {"mood": 0.03, "social": 0.02}),
            ("作业本忘在学校了", {"mood": -0.03, "anxiety": 0.02}),
        ]

        for scene, effects in homework_scenes:
            self.events.append(RandomEvent(
                id=f"homework_{idx}", category="daily",
                template=f"【作业】{scene}。",
                base_probability=0.02, conditions=["any"], effects=dict(effects)))
            idx += 1

        # V. 老师 × 行为组合
        teacher_behaviors = [
            ("拖堂了15分钟", {"mood": -0.02}),
            ("提前下课了", {"mood": 0.03}),
            ("讲了一个笑话", {"mood": 0.03}),
            ("发火了摔了书", {"mood": -0.05, "anxiety": 0.04}),
            ("表扬了全班", {"mood": 0.03}),
            ("批评了全班", {"mood": -0.04, "anxiety": 0.03}),
            ("放了一部纪录片", {"mood": 0.04}),
            ("让自习", {"mood": 0.02}),
            ("突然袭击考试", {"anxiety": 0.05, "mood": -0.04}),
            ("取消了作业", {"mood": 0.06}),
            ("加了作业", {"mood": -0.04, "fatigue": 0.02}),
            ("讲了一个励志故事", {"mood": 0.03, "motivation": 0.03}),
            ("说自己当年也是学渣", {"mood": 0.03}),
            ("分享了自己的高考经历", {"mood": 0.02, "motivation": 0.02}),
            ("说'你们是我带过最差的一届'", {"mood": -0.04}),
            ("说'你们是我带过最好的一届'", {"mood": 0.03}),
        ]

        for teacher in ["班主任", "数学老师", "英语老师", "物理老师", "化学老师", "语文老师", "生物老师"]:
            for behavior, effects in teacher_behaviors:
                self.events.append(RandomEvent(
                    id=f"tbehav_{idx}", category="school",
                    template=f"【老师】{teacher}{behavior}。",
                    base_probability=0.01, conditions=["any"], effects=dict(effects)))
                idx += 1

        # W. 身体部位 × 不适
        body_issues = [
            ("头疼", {"mood": -0.04, "fatigue": 0.04}),
            ("肚子疼", {"mood": -0.04, "fatigue": 0.03}),
            ("腰酸", {"fatigue": 0.03, "mood": -0.02}),
            ("脖子僵", {"fatigue": 0.02, "mood": -0.02}),
            ("眼睛干涩", {"fatigue": 0.03}),
            ("肩膀酸", {"fatigue": 0.02}),
            ("膝盖疼", {"mood": -0.02}),
            ("脚麻", {"mood": -0.01}),
            ("手冷", {"mood": -0.01}),
            ("嗓子疼", {"mood": -0.03}),
            ("流鼻涕", {"mood": -0.02}),
            ("咳嗽", {"mood": -0.02}),
            ("打喷嚏", {"mood": -0.01}),
            ("胃不舒服", {"mood": -0.03, "fatigue": 0.02}),
            ("心跳加速", {"anxiety": 0.03}),
        ]

        body_causes = [
            "可能是压力太大了",
            "可能是没睡好",
            "可能是坐太久了",
            "可能是天气变化",
            "可能是吃坏了东西",
            "不知道为什么",
        ]

        for issue, effects in body_issues:
            for cause in body_causes:
                self.events.append(RandomEvent(
                    id=f"body_{idx}", category="health",
                    template=f"【身体】{issue}，{cause}。",
                    base_probability=0.01, conditions=["any"], effects=dict(effects)))
                idx += 1

        # X. 大量随机组合事件（冲刺到10000）
        # 用更多细节模板生成
        extra_templates = [
            "在{place}的时候{event}",
            "今天{event}，{reaction}",
            "{time}{event}，{feeling}",
        ]
        extra_events = [
            "发现了一本好书", "听到了一首好歌", "看到了一只猫", "收到了一条消息",
            "被老师表扬了", "被同学夸了", "做对了一道难题", "考试进步了",
            "迟到了", "忘带东西了", "丢了东西", "捡到了东西",
            "和同学吵架了", "和同学和好了", "交到了新朋友", "失去了朋友",
            "被批评了", "被罚了", "被表扬了", "被奖励了",
            "感冒了", "发烧了", "肚子疼", "牙疼",
            "失眠了", "做噩梦了", "睡过头了", "精神很好",
            "想家了", "想朋友了", "想未来了", "想过去",
            "焦虑了", "害怕了", "紧张了", "放松了",
            "开心了", "难过", "愤怒了", "平静了",
            "被蚊子咬了", "被雨淋了", "被风吹了", "被太阳晒了",
        ]
        extra_reactions = [
            "心情不错", "有点沮丧", "没什么感觉", "很意外",
            "很感动", "很生气", "很开心", "很担心",
            "有点累", "很精神", "很困", "很饿",
        ]
        extra_feelings = [
            "觉得还不错", "有点失落", "没什么感觉", "有点开心",
            "有点难过", "有点焦虑", "很平静", "很烦躁",
        ]

        places_list = ["教室", "操场", "食堂", "图书馆", "走廊", "校门口", "小卖部", "宿舍", "厕所", "天台"]
        times_list = ["早上", "中午", "下午", "傍晚", "晚上", "深夜"]

        for template in extra_templates:
            for _ in range(200):
                if "{place}" in template:
                    filled = template.format(
                        place=random.choice(places_list),
                        event=random.choice(extra_events),
                        reaction=random.choice(extra_reactions),
                        time=random.choice(times_list),
                        feeling=random.choice(extra_feelings),
                    )
                elif "{time}" in template:
                    filled = template.format(
                        place=random.choice(places_list),
                        event=random.choice(extra_events),
                        reaction=random.choice(extra_reactions),
                        time=random.choice(times_list),
                        feeling=random.choice(extra_feelings),
                    )
                else:
                    filled = template.format(
                        place=random.choice(places_list),
                        event=random.choice(extra_events),
                        reaction=random.choice(extra_reactions),
                        time=random.choice(times_list),
                        feeling=random.choice(extra_feelings),
                    )
                # 随机分配效果
                effect_pool = [
                    {"mood": random.uniform(-0.06, 0.06)},
                    {"anxiety": random.uniform(-0.04, 0.04)},
                    {"confidence": random.uniform(-0.03, 0.03)},
                    {"motivation": random.uniform(-0.03, 0.03)},
                    {"fatigue": random.uniform(-0.03, 0.03)},
                ]
                effects = random.choice(effect_pool)
                self.events.append(RandomEvent(
                    id=f"extra_{idx}", category="daily",
                    template=f"【日常】{filled}。",
                    base_probability=0.008, conditions=["any"], effects=dict(effects)))
                idx += 1

        # Y. 细节变体 × 更多组合（最终冲刺）
        micro_templates = [
            ("在{place}{action}时{result}", "daily"),
            ("{time}在{place}遇到{person}，{interaction}", "social"),
            ("{subject}{test_type}{result}，{reaction}", "daily"),
            ("{person}说了一句{quote}，{feeling}", "social"),
        ]

        actions_detail = ["学习", "看书", "做题", "休息", "吃饭", "走路", "发呆", "聊天", "运动", "睡觉"]
        results_detail = [
            "突然想到一个好主意", "感觉效率很高", "走神了", "被吓了一跳",
            "发现了一个问题", "解决了一个问题", "感觉很累", "精神很好",
        ]
        persons_detail = ["同学", "朋友", "老师", "家长", "陌生人", "学长", "学妹"]
        interactions_detail = [
            "聊了几句", "打了个招呼", "一起走了一段", "互相鼓励",
            "讨论了学习", "分享了零食", "互相抱怨", "一起笑了",
        ]
        quotes = [
            "你最近怎么样", "加油", "别放弃", "你行的",
            "一起努力", "别太累了", "你进步了", "继续加油",
            "我相信你", "你很棒", "别想太多", "顺其自然",
        ]
        feelings_detail = [
            "你心里暖暖的", "你有点感动", "你没什么感觉", "你有点烦",
            "你很开心", "你有点难过", "你很意外", "你有点紧张",
        ]
        test_types = ["小测", "月考", "周考", "单元测试", "模拟考"]
        results_test = [
            "全对了", "错了几道", "时间不够", "比上次好",
            "比上次差", "发挥正常", "超常发挥", "失常了",
        ]
        reactions_test = [
            "很开心", "有点失望", "没什么感觉", "松了一口气",
            "更紧张了", "很有信心", "有点担心", "觉得还好",
        ]

        for template, category in micro_templates:
            for _ in range(1700):
                if "{place}" in template and "{action}" in template:
                    filled = template.format(
                        place=random.choice(places_list),
                        action=random.choice(actions_detail),
                        result=random.choice(results_detail),
                        time=random.choice(times_list),
                        person=random.choice(persons_detail),
                        interaction=random.choice(interactions_detail),
                        subject=random.choice(subjects),
                        test_type=random.choice(test_types),
                        quote=random.choice(quotes),
                        feeling=random.choice(feelings_detail),
                        reaction=random.choice(reactions_test),
                    )
                elif "{time}" in template:
                    filled = template.format(
                        place=random.choice(places_list),
                        action=random.choice(actions_detail),
                        result=random.choice(results_detail),
                        time=random.choice(times_list),
                        person=random.choice(persons_detail),
                        interaction=random.choice(interactions_detail),
                        subject=random.choice(subjects),
                        test_type=random.choice(test_types),
                        quote=random.choice(quotes),
                        feeling=random.choice(feelings_detail),
                        reaction=random.choice(reactions_test),
                    )
                elif "{subject}" in template:
                    filled = template.format(
                        place=random.choice(places_list),
                        action=random.choice(actions_detail),
                        result=random.choice(results_detail),
                        time=random.choice(times_list),
                        person=random.choice(persons_detail),
                        interaction=random.choice(interactions_detail),
                        subject=random.choice(subjects),
                        test_type=random.choice(test_types),
                        quote=random.choice(quotes),
                        feeling=random.choice(feelings_detail),
                        reaction=random.choice(reactions_test),
                    )
                else:
                    filled = template.format(
                        place=random.choice(places_list),
                        action=random.choice(actions_detail),
                        result=random.choice(results_detail),
                        time=random.choice(times_list),
                        person=random.choice(persons_detail),
                        interaction=random.choice(interactions_detail),
                        subject=random.choice(subjects),
                        test_type=random.choice(test_types),
                        quote=random.choice(quotes),
                        feeling=random.choice(feelings_detail),
                        reaction=random.choice(reactions_test),
                    )
                effects = {"mood": random.uniform(-0.05, 0.05)}
                self.events.append(RandomEvent(
                    id=f"micro_{idx}", category=category,
                    template=f"【日常】{filled}。",
                    base_probability=0.006, conditions=["any"], effects=dict(effects)))
                idx += 1

    def roll_events(
        self,
        state: dict[str, Any],
        rng: random.Random,
        day: int,
        days_until_exam: int = 365,
        scenario_id: str | None = None,
    ) -> list[RandomEvent]:
        """根据当前状态和概率触发事件。

        Args:
            scenario_id: 当前情景 ID。事件 scenario=None（通用）或 scenario==scenario_id 才会触发。
        """
        triggered = []
        anxiety = float(state.get("anxiety", 0.5))
        social = float(state.get("social", 0.5))
        score_trend = float(state.get("score_trend", 0))
        exam_proximity = max(0, 1.0 - days_until_exam / 365.0)

        for event in self.events:
            if scenario_id is not None and event.scenario is not None and event.scenario != scenario_id:
                continue
            if not self._check_conditions(event, state, days_until_exam):
                continue

            adjusted_prob = event.base_probability
            adjusted_prob *= self._get_state_multiplier(event, state, exam_proximity)

            if rng.random() < adjusted_prob:
                triggered.append(event)

        return triggered

    def _check_conditions(
        self,
        event: RandomEvent,
        state: dict[str, Any],
        days_until_exam: int,
    ) -> bool:
        anxiety = float(state.get("anxiety", 0.5))
        social = float(state.get("social", 0.5))
        score_trend = float(state.get("score_trend", 0))

        for cond in event.conditions:
            if cond == "any":
                continue
            elif cond == "anxiety_high" and anxiety < 0.6:
                return False
            elif cond == "social_high" and social < 0.6:
                return False
            elif cond == "social_low" and social >= 0.4:
                return False
            elif cond == "social_normal" and (social < 0.3 or social > 0.8):
                return False
            elif cond == "exam_near" and days_until_exam > 90:
                return False
            elif cond == "score_rising" and score_trend <= 5:
                return False
        return True

    def _get_state_multiplier(
        self,
        event: RandomEvent,
        state: dict[str, Any],
        exam_proximity: float,
    ) -> float:
        multiplier = 1.0
        anxiety = float(state.get("anxiety", 0.5))
        social = float(state.get("social", 0.5))

        if anxiety > 0.7:
            if any(e < 0 for e in event.effects.values()):
                multiplier *= 1.3

        if event.category == "pressure" and exam_proximity > 0.5:
            multiplier *= 1.0 + exam_proximity * 0.5

        if event.category == "social" and social > 0.6:
            multiplier *= 1.2

        if event.id == "peer_isolated" and social < 0.3:
            multiplier *= 1.5

        return multiplier

    def apply_event_effects(
        self,
        event: RandomEvent,
        pool: dict[str, Any],
    ) -> None:
        for factor, delta in event.effects.items():
            if factor == "sleep":
                current = float(pool.get("sleep_hours", 6.5))
                pool["sleep_hours"] = max(4.5, min(8.5, current + delta))
            elif factor == "score":
                current = float(pool.get("score", 500))
                pool["score"] = max(200, min(750, current + delta))
            elif factor == "study_hours":
                current = float(pool.get("study_hours", 8))
                pool["study_hours"] = max(4.0, min(12.0, current + delta))
            elif factor == "social":
                pass
            else:
                current = float(pool.get(factor, 0.5))
                pool[factor] = max(0.05, min(0.95, current + delta))
