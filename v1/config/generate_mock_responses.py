#!/usr/bin/env python3
"""Generate ~10000 MockLLM responses for student learning decisions."""

import json
import random

random.seed(42)

SUBJECTS = [
    "数学", "语文", "英语", "物理", "化学", "生物", "历史", "地理", "政治",
    "数学作业", "语文作文", "英语阅读", "物理实验", "化学复习", "生物笔记",
    "数学竞赛", "英语听力", "语文古诗", "数学公式", "英语语法", "物理公式",
    "数学错题本", "英语单词", "语文阅读理解", "数学压轴题", "英语完形填空",
    "高数", "线性代数", "概率论", "离散数学", "数据结构", "算法",
]

ACTIONS = [
    "完成", "复习", "预习", "练习", "整理笔记", "背诵", "默写",
    "刷题", "总结", "巩固", "强化", "突破", "攻克", "梳理",
    "深入学习", "认真研究", "仔细阅读", "反复练习", "系统复习", "重点突破",
    "整理", "归纳", "梳理", "攻克", "消化", "理解", "掌握",
]

TIME_FRAMES = [
    "今天", "明天", "这周", "周末", "下周", "本学期", "假期",
    "明天早上", "今天下午", "今晚", "这周末", "下周末",
    "明天上午", "今天晚上", "明天下午", "这周五", "周六上午",
    "周日", "周一", "周二", "周三", "周四",
]

METHODS = [
    "用思维导图", "通过做真题", "结合课本", "跟着老师节奏", "自己总结",
    "和同学讨论", "看网课", "刷练习册", "整理错题", "反复背诵",
    "用费曼学习法", "用番茄工作法", "分块复习", "间隔重复", "主动回忆",
    "画思维导图", "列提纲", "做笔记", "画重点", "写总结",
    "通过看视频", "用Anki卡片", "做思维导图", "画知识框架", "列错题集",
]

REASONS = [
    "因为明天有考试", "因为老师要求的", "因为这块内容不熟",
    "因为这是重点", "因为之前错太多", "因为想提高成绩",
    "因为快要期中考试了", "因为上次没考好", "因为老师说很重要",
    "因为这是难点", "因为想拿高分", "因为时间紧迫",
    "因为基础薄弱", "因为想冲刺满分", "因为之前没认真学",
    "因为这是必考内容", "因为想进前十", "因为老师要检查",
    "因为快期末了", "因为这是高考重点",
]

GOALS = [
    "争取考到90分", "争取及格", "争取进步10名", "争取满分",
    "争取进入前十", "争取提高20分", "争取不拖后腿", "争取班级前五",
    "争取年级前50", "争取突破80分", "争取掌握全部知识点",
    "争取不再犯同样的错误", "争取做到举一反三",
]

LOCATIONS = [
    "在图书馆", "在家里", "在教室", "在自习室", "在咖啡厅",
    "在宿舍", "在书房", "在卧室", "在阳台", "在公园",
    "在补习班", "在机房", "在实验室",
]

DURATIONS = [
    "1小时", "2小时", "30分钟", "半小时", "45分钟",
    "1.5小时", "2.5小时", "3小时", "4小时", "一个上午",
    "一个下午", "一整个晚上",
]


def generate_unique_responses(templates, count):
    """Generate unique responses from templates by filling placeholders."""
    responses = set()
    attempts = 0
    max_attempts = count * 20
    NAME_PLACEHOLDER = "<<<NAME>>>"

    while len(responses) < count and attempts < max_attempts:
        template = random.choice(templates)
        resp = template.replace("{name}", NAME_PLACEHOLDER)
        resp = resp.format(
            subject=random.choice(SUBJECTS),
            action=random.choice(ACTIONS),
            method=random.choice(METHODS),
            reason=random.choice(REASONS),
            goal=random.choice(GOALS),
            time=random.choice(TIME_FRAMES),
            location=random.choice(LOCATIONS),
            duration=random.choice(DURATIONS),
        )
        resp = resp.replace(NAME_PLACEHOLDER, "{name}")
        responses.add(resp)
        attempts += 1

    return list(responses)


FUTURE_MEMORY_TEMPLATES = [
    "{name}计划明天先完成{subject}的{action}，然后{method}来{reason}。他还打算周末{action}{subject}。",
    "{name}记得上周老师说过要重点复习{subject}，所以今天{action}{subject}。明天还要{action}{subject}。",
    "{name}说下个月有{subject}考试，所以从现在开始每天{action}2小时{subject}。",
    "{name}提前规划好这周的学习：周一周三{action}{subject}，周二周四{action}{subject}，争取{goal}。",
    "{name}回想起上次{subject}考得不好，决定这次要{action}{subject}，争取{goal}。",
    "{name}计划假期每天早上{action}1小时{subject}，下午{action}{subject}，晚上{action}。",
    "{name}说期末考试{subject}占比大，所以现在开始{action}{subject}，每天{method}。",
    "{name}已经规划好考前一个月的复习计划：第一周{action}{subject}，第二周{action}{subject}。",
    "{name}记得老师说{subject}的{action}很重要，所以今天特意{action}。",
    "{name}想到下周要交{subject}作业，今天必须{action}{subject}，明天{action}{subject}。",
    "{name}说高考{subject}很关键，从高一就开始{action}{subject}。",
    "{name}计划这学期{action}3遍{subject}，每周{method}。",
    "{name}提前准备明天的{subject}测验，今晚{action}相关知识点。",
    "{name}记得上学期{subject}期末考试前很慌，这次提前{action}{subject}。",
    "{name}说下个月英语竞赛，所以现在每天{action}2小时英语。",
    "{name}已经制定好寒假{subject}学习计划，每天{action}{duration}。",
    "{name}说暑假要{action}{subject}，{method}来提高效率。",
    "{name}提前预习了下学期的{subject}，{method}。",
    "{name}记得上次{subject}考试的教训，这次提前{action}。",
    "{name}说中考{subject}很重要，现在就要开始{action}。",
    "{name}计划每天{action}{subject}{duration}，{goal}。",
    "{name}已经安排好这周的学习任务，{action}{subject}两次。",
    "{name}说高三时间紧，要提前{action}{subject}。",
    "{name}准备假期{action}{subject}，{method}来巩固基础。",
    "{name}记得老师说过{subject}需要长期积累，所以每天{action}。",
    "{name}说下个月有{subject}竞赛，现在要{action}。",
    "{name}提前规划好期末复习：第一阶段{action}{subject}，第二阶段{method}。",
    "{name}已经想好怎么{action}{subject}了，{method}来提高效率。",
    "{name}说要趁假期{action}{subject}，开学就轻松了。",
    "{name}计划{action}{subject}三次，{goal}。",
]

EXAM_ANXIETY_TEMPLATES = [
    "{name}很担心明天的{subject}考试，今晚要{action}到很晚。{reason}。",
    "{name}说考试快到了，压力很大，必须疯狂{action}{subject}。",
    "{name}焦虑地表示{subject}还没复习完，今晚{method}也要{action}。",
    "{name}担心考不好被父母说，所以今天{action}{subject}到深夜。",
    "{name}因为{subject}没把握，想{method}来提高信心。",
    "{name}紧张得睡不着，决定起来{action}{subject}。",
    "{name}说一想到考试就紧张，但还是要{action}{subject}。",
    "{name}害怕{subject}考砸，今天{action}了3遍还是不放心。",
    "{name}焦虑地说离考试只有3天了，{subject}还有好多没看。",
    "{name}说上次{subject}没考好，这次要{action}到满分。",
    "{name}考前综合征犯了，什么都看不进去，但还是要{action}{subject}。",
    "{name}说选择题容易丢分，要{action}每种题型。",
    "{name}担心{subject}主观题扣分，准备{method}。",
    "{name}因为紧张把公式忘了，今晚要{action}所有{subject}公式。",
    "{name}说考试前焦虑让她学不进去，但还是要硬着头皮{action}。",
    "{name}模拟考{subject}才及格，现在要{action}冲刺。",
    "{name}说一模{subject}考砸了，二模必须{action}。",
    "{name}担心{subject}拉低总分，今天{action}{subject}{duration}。",
    "{name}说考试前总是失眠，但还是要{action}{subject}。",
    "{name}焦虑地翻着{subject}课本，{method}来最后冲刺。",
    "{name}说还有2天就要考试了，{subject}还没复习完。",
    "{name}紧张到手心出汗，但还是要{action}{subject}。",
    "{name}说考前压力大到想哭，但还是要{action}。",
    "{name}害怕{subject}不及格，今天{action}了一整天。",
    "{name}说考试焦虑让她效率很低，但还是要{action}。",
    "{name}担心{subject}拖后腿，今晚要{action}到很晚。",
    "{name}说每次考试前都这样，但这次{subject}真的很重要。",
    "{name}焦虑地列出了{subject}的知识点，{method}。",
    "{name}说考前心态很重要，但就是控制不住紧张。",
    "{name}准备考前最后冲刺，今晚{action}{subject}{duration}。",
]

SOCIAL_TYPE_TEMPLATES = [
    "{name}约了同学一起{action}{subject}，{method}。",
    "{name}和几个朋友组建了{subject}学习小组，每周{action}两次。",
    "{name}说一个人学不下去，要找人一起{action}{subject}。",
    "{name}和同桌约定互相{action}{subject}，互相监督。",
    "{name}想参加{subject}兴趣班，和大家一起{action}。",
    "{name}说和同学讨论{subject}效率更高，今天约了3个人。",
    "{name}和好朋友比赛谁先{action}完{subject}。",
    "{name}准备在学习群里分享{subject}笔记，一起{action}。",
    "{name}和室友约好今晚一起{action}{subject}，互相提问。",
    "{name}说独立学习太无聊，想找同学一起{action}。",
    "{name}参加了学校的{subject}社团，每周活动一次。",
    "{name}和朋友约了周末去图书馆{action}{subject}。",
    "{name}说在B站看了{subject}学习视频，要分享给同学。",
    "{name}和同学约了线上一起{action}{subject}。",
    "{name}说一起{action}{subject}比一个人效率高多了。",
    "{name}约了学霸同学一起{action}{subject}，{method}。",
    "{name}和同学组建了{subject}刷题小组，每天{action}。",
    "{name}说和朋友{action}{subject}更有动力。",
    "{name}和室友比赛谁{subject}考得好，一起{action}。",
    "{name}准备在学习群里分享{subject}笔记，互相{action}。",
    "{name}和同学约了去咖啡厅{action}{subject}。",
    "{name}说小组学习{subject}效果好，今天约了4个人。",
    "{name}和朋友一起{action}{subject}，{goal}。",
    "{name}参加了{subject}学习小组，每周讨论一次。",
    "{name}约了同学一起{action}{subject}，互相监督。",
    "{name}说和同学一起{action}{subject}更有氛围。",
    "{name}和同桌约好每天{action}1小时{subject}。",
    "{name}准备和朋友一起{action}{subject}，{method}。",
    "{name}说和同学讨论{subject}能发现自己的盲点。",
    "{name}约了同学一起{action}{subject}，争取{goal}。",
]

LOW_DISCIPLINE_TEMPLATES = [
    "{name}说先玩一会儿手机再{action}{subject}。",
    "{name}计划{action}{subject}，但总是忍不住刷短视频。",
    "{name}说今天状态不好，{action}{subject}拖到了晚上。",
    "{name}本来要{action}{subject}，但朋友叫他出去玩了。",
    "{name}说坐不住，{action}{subject}不到30分钟就想休息。",
    "{name}计划好了{action}{subject}，但一打开手机就放不下了。",
    "{name}说今天偷懒了，{subject}还没{action}。",
    "{name}本来想{action}{subject}，结果睡着了。",
    "{name}说自律太难了，{action}{subject}总是三分钟热度。",
    "{name}想{action}{subject}但总是被游戏吸引。",
    "{name}说今天又没完成{action}{subject}的计划。",
    "{name}在{action}{subject}的时候分心看了小说。",
    "{name}说{subject}太枯燥了，{action}起来好痛苦。",
    "{name}本来要{action}{subject}，结果看了一晚上电视。",
    "{name}说控制不住自己，{action}{subject}计划又泡汤了。",
    "{name}说{subject}好难，学着学着就想玩手机。",
    "{name}计划{action}{subject}，但一直拖延到深夜。",
    "{name}说今天又没忍住，打了3小时游戏。",
    "{name}本来要{action}{subject}，结果刷了一晚上抖音。",
    "{name}说{subject}太无聊了，学不进去。",
    "{name}计划{action}{subject}，但总是被打断。",
    "{name}说今天效率很低，{action}{subject}一下午只做了一点。",
    "{name}本来要{action}{subject}，结果和朋友聊了一晚上。",
    "{name}说{subject}太难了，想放弃。",
    "{name}计划{action}{subject}，但总是被社交媒体分心。",
    "{name}说今天又没完成计划，{subject}还没开始。",
    "{name}本来要{action}{subject}，结果看了一天漫画。",
    "{name}说{subject}学不进去，{action}起来好累。",
    "{name}计划{action}{subject}，但总是拖到最后一刻。",
    "{name}说今天又偷懒了，{subject}还没动。",
]

MORNING_TEMPLATES = [
    "{name}早上6点起床{action}{subject}，{method}。",
    "{name}说早上头脑清醒，适合{action}{subject}。",
    "{name}每天早起{action}1小时{subject}，{reason}。",
    "{name}早自习时间{action}{subject}，效率很高。",
    "{name}说早上记忆力好，适合{action}{subject}。",
    "{name}早上{action}30分钟{subject}，精神状态很好。",
    "{name}说早起的鸟儿有虫吃，每天{action}{subject}。",
    "{name}早上{method}来{action}{subject}。",
    "{name}说早上背{subject}比晚上效果好。",
    "{name}每天早上固定{action}1小时{subject}。",
    "{name}早上和同学一起{action}{subject}。",
    "{name}说早起后{action}{subject}效率翻倍。",
    "{name}晨读时间{action}{subject}，{method}。",
    "{name}说早上{action}{subject}是最佳时间段。",
    "{name}早上{action}{subject}，准备今天的课程。",
    "{name}早上6点半起床，{action}{subject}{duration}。",
    "{name}说早起{action}{subject}一整天都有精神。",
    "{name}每天早上{action}{subject}，已经坚持一个月了。",
    "{name}早上{action}{subject}，{method}来巩固记忆。",
    "{name}说早上{action}{subject}比晚上效率高。",
    "{name}早起后{action}{subject}，{goal}。",
    "{name}早上{action}{subject}，准备今天的考试。",
    "{name}说早上头脑最清醒，适合{action}{subject}。",
    "{name}每天早起{action}{subject}，{method}。",
    "{name}早上{action}{subject}，{reason}。",
    "{name}说早起{action}{subject}是好习惯。",
    "{name}早上{action}2小时{subject}，效率很高。",
    "{name}说早上{action}{subject}能记住更多。",
    "{name}早起后{action}{subject}，{method}。",
    "{name}每天早上固定{action}{subject}{duration}。",
]

AFTERNOON_TEMPLATES = [
    "{name}下午放学后{action}{subject}，{method}。",
    "{name}说下午适合{action}{subject}，因为刚学完相关知识。",
    "{name}下午自习课{action}{subject}，{reason}。",
    "{name}午休后{action}{subject}，{method}。",
    "{name}说下午头脑比较活跃，适合做{subject}难题。",
    "{name}下午{action}2小时{subject}，{reason}。",
    "{name}下午和同学一起{action}{subject}。",
    "{name}说下午适合{action}{subject}，因为上午刚上了课。",
    "{name}下午课间休息时{action}{subject}。",
    "{name}说下午{action}{subject}比晚上效率高。",
    "{name}下午{action}{subject}，准备明天的课程。",
    "{name}下午在图书馆{action}{subject}。",
    "{name}说下午是学习{subject}的最佳时间。",
    "{name}下午{action}{subject}，{method}来巩固。",
    "{name}说下午状态最好，适合{action}{subject}。",
    "{name}下午放学后{action}{subject}{duration}。",
    "{name}说下午{action}{subject}效率很高。",
    "{name}下午在教室{action}{subject}，{method}。",
    "{name}说下午刚学完{subject}，趁热打铁{action}。",
    "{name}下午{action}{subject}，{goal}。",
    "{name}说下午{action}{subject}能记住更多。",
    "{name}下午和同桌一起{action}{subject}。",
    "{name}说下午{action}{subject}比早上效果好。",
    "{name}下午自习时{action}{subject}，{method}。",
    "{name}说下午{action}{subject}很适合。",
    "{name}下午{action}{subject}，准备晚上的课程。",
    "{name}说下午头脑活跃，适合{action}{subject}。",
    "{name}下午在自习室{action}{subject}。",
    "{name}说下午{action}{subject}效率翻倍。",
    "{name}下午{action}{subject}，{reason}。",
]

EVENING_TEMPLATES = [
    "{name}晚上{action}{subject}到11点，{reason}。",
    "{name}说晚上安静，适合{action}{subject}。",
    "{name}晚自习时间{action}{subject}，{method}。",
    "{name}晚上{action}2小时{subject}，{reason}。",
    "{name}说晚上脑子转得快，适合{action}{subject}。",
    "{name}晚上{action}{subject}，{method}来放松。",
    "{name}晚上和室友一起{action}{subject}。",
    "{name}说晚上是学习{subject}的黄金时间。",
    "{name}晚上{action}{subject}到深夜，{reason}。",
    "{name}晚上{action}{subject}，然后早点休息。",
    "{name}说晚上适合{action}{subject}，因为没人打扰。",
    "{name}晚上在宿舍{action}{subject}。",
    "{name}说晚上{action}{subject}效率很高。",
    "{name}晚上{action}{subject}，{method}来提高效率。",
    "{name}说晚上要{action}{subject}，因为明天有课。",
    "{name}晚上{action}{subject}{duration}，{goal}。",
    "{name}说晚上安静，{action}{subject}效果好。",
    "{name}晚自习{action}{subject}，{method}。",
    "{name}说晚上是{action}{subject}的最佳时间。",
    "{name}晚上{action}{subject}，准备明天的考试。",
    "{name}说晚上脑子转得快，{action}{subject}效率高。",
    "{name}晚上和同学一起{action}{subject}。",
    "{name}说晚上{action}{subject}能记住更多。",
    "{name}晚上在图书馆{action}{subject}。",
    "{name}说晚上适合{action}{subject}，{reason}。",
    "{name}晚上{action}{subject}，{goal}。",
    "{name}说晚上要{action}{subject}，因为明天要交作业。",
    "{name}晚上{action}{subject}，{method}来巩固。",
    "{name}说晚上是学习{subject}的黄金时间段。",
    "{name}晚上{action}{subject}到很晚，{reason}。",
]

WEEKEND_TEMPLATES = [
    "{name}周末在家{action}{subject}，{method}。",
    "{name}说周末时间充裕，适合系统{action}{subject}。",
    "{name}周末去图书馆{action}{subject}，{reason}。",
    "{name}周末和朋友约了{action}{subject}。",
    "{name}说周末要把{subject}落下的内容补上。",
    "{name}周末{action}{subject}一整天，{reason}。",
    "{name}说周末是{action}{subject}的好机会。",
    "{name}周末在家{action}3小时{subject}，{method}。",
    "{name}说周末要{action}{subject}，因为平时没时间。",
    "{name}周末{action}{subject}，准备下周的考试。",
    "{name}周末和同学一起{action}{subject}。",
    "{name}说周末要集中{action}{subject}，因为平时太忙。",
    "{name}周末在咖啡厅{action}{subject}。",
    "{name}说周末{action}{subject}是最佳时间段。",
    "{name}周末{action}{subject}，{method}来提高效率。",
    "{name}周末在家{action}{subject}{duration}，{goal}。",
    "{name}说周末时间多，适合{action}{subject}。",
    "{name}周末去自习室{action}{subject}。",
    "{name}说周末要{action}{subject}，因为平时太忙了。",
    "{name}周末{action}{subject}，准备下周的测验。",
    "{name}说周末是{action}{subject}的好时机。",
    "{name}周末和同学约了去图书馆{action}{subject}。",
    "{name}说周末要集中精力{action}{subject}。",
    "{name}周末在家{action}{subject}，{method}来提高效率。",
    "{name}说周末{action}{subject}效果好。",
    "{name}周末{action}{subject}，{reason}。",
    "{name}说周末要{action}{subject}，因为平时没空。",
    "{name}周末在咖啡厅{action}{subject}，{method}。",
    "{name}说周末是{action}{subject}的最佳时间。",
    "{name}周末和朋友一起{action}{subject}，{goal}。",
]

GENERAL_TEMPLATES = [
    "{name}今天{action}{subject}，{reason}。",
    "{name}说要{action}{subject}，{method}。",
    "{name}准备{action}{subject}，{goal}。",
    "{name}正在{action}{subject}，{reason}。",
    "{name}说{subject}很重要，要认真{action}。",
    "{name}{action}{subject}，{method}来提高效率。",
    "{name}说今天要{action}{subject}，{reason}。",
    "{name}正在认真{action}{subject}，{method}。",
    "{name}准备花{duration}{action}{subject}，{goal}。",
    "{name}说{action}{subject}是当务之急，{reason}。",
    "{name}今天计划{action}{subject}，{method}。",
    "{name}说要先把{subject}{action}了，{reason}。",
    "{name}正在{action}{subject}，{method}。",
    "{name}准备认真{action}{subject}，{goal}。",
    "{name}说今天一定要{action}{subject}，{reason}。",
    "{name}今天{action}{subject}{duration}，{goal}。",
    "{name}说{subject}太重要了，必须{action}。",
    "{name}准备{action}{subject}，{method}来提高效率。",
    "{name}今天在{location}{action}{subject}。",
    "{name}说{action}{subject}是提升成绩的关键。",
    "{name}今天{action}{subject}，感觉{reason}。",
    "{name}说{subject}考试要来了，必须{action}。",
    "{name}准备{method}来{action}{subject}。",
    "{name}说{action}{subject}很重要，{reason}。",
    "{name}今天{action}{subject}，{goal}。",
    "{name}说{subject}是重点，要{action}。",
    "{name}今天{action}{subject}，{method}。",
    "{name}准备{action}{subject}，{goal}。",
    "{name}说{subject}太难了，但还是要{action}。",
    "{name}想{method}来攻克{subject}这个难关。",
]


EXTRA_COMBO_TEMPLATES = [
    "{name}决定{action}{subject}，因为{reason}。",
    "{name}说要{method}来{action}{subject}，{goal}。",
    "{name}今天{action}{subject}，打算{method}。",
    "{name}准备{action}{subject}，{reason}，争取{goal}。",
    "{name}说{subject}太难了，但还是要{action}。",
    "{name}想{method}来攻克{subject}这个难关。",
    "{name}今天{action}了{subject}的笔记，{reason}。",
    "{name}说要{action}{subject}，{goal}，加油！",
    "{name}准备{action}{subject}，希望{goal}。",
    "{name}说{action}{subject}是提升成绩的关键。",
    "{name}今天{action}{subject}，感觉{reason}。",
    "{name}说{subject}考试要来了，必须{action}。",
    "{name}准备{method}来{action}{subject}。",
    "{name}说{action}{subject}很重要，{reason}。",
    "{name}今天{action}{subject}，{goal}。",
    "{name}在{location}{action}{subject}，{method}。",
    "{name}说要{action}{subject}，{goal}。",
    "{name}今天{action}{subject}，{reason}。",
    "{name}准备{action}{subject}，{method}。",
    "{name}说{subject}是当务之急，{reason}。",
    "{name}计划{action}{subject}，{goal}。",
    "{name}今天在{location}{action}{subject}，{method}。",
    "{name}说{action}{subject}很重要，要认真{action}。",
    "{name}准备{duration}{action}{subject}，{reason}。",
    "{name}说{subject}太难了，{method}来学。",
    "{name}今天{action}{subject}，{method}来提高效率。",
    "{name}说要{action}{subject}，因为{reason}。",
    "{name}准备在{location}{action}{subject}，{goal}。",
    "{name}说{subject}是重点，{reason}。",
    "{name}今天{action}{subject}，争取{goal}。",
    "{name}计划{action}{subject}，{method}。",
    "{name}说要{action}{subject}，{reason}。",
    "{name}准备{action}{subject}，{goal}。",
    "{name}今天在{location}{action}{subject}，{reason}。",
    "{name}说{subject}考试快到了，必须{action}。",
    "{name}准备{method}来{action}{subject}，{goal}。",
    "{name}说{action}{subject}是当务之急。",
    "{name}今天{action}{subject}，{reason}。",
    "{name}准备{action}{subject}，{method}来提高效率。",
    "{name}说{subject}很重要，要认真{action}。",
    "{name}计划{action}{subject}，{goal}。",
    "{name}今天在{location}{action}{subject}，{method}。",
    "{name}说要{action}{subject}，{reason}。",
    "{name}准备{duration}{action}{subject}，{goal}。",
    "{name}说{subject}太难了，但还是要{action}。",
    "{name}今天{action}{subject}，{method}。",
    "{name}说要{action}{subject}，{reason}，争取{goal}。",
    "{name}准备{action}{subject}，{method}来提高效率。",
    "{name}说{subject}是重点，要{action}。",
    "{name}今天在{location}{action}{subject}，{reason}。",
    "{name}说{action}{subject}很重要。",
]


def main():
    print("Generating mock responses...")

    responses = []
    scene_configs = [
        ("future_memory", FUTURE_MEMORY_TEMPLATES, 500),
        ("exam_anxiety", EXAM_ANXIETY_TEMPLATES, 500),
        ("social_type", SOCIAL_TYPE_TEMPLATES, 500),
        ("low_discipline", LOW_DISCIPLINE_TEMPLATES, 500),
        ("morning", MORNING_TEMPLATES, 1000),
        ("afternoon", AFTERNOON_TEMPLATES, 1000),
        ("evening", EVENING_TEMPLATES, 1000),
        ("weekend", WEEKEND_TEMPLATES, 1000),
        ("general", GENERAL_TEMPLATES, 4000),
    ]

    for scene_name, templates, count in scene_configs:
        print(f"  Generating {count} responses for {scene_name}...")
        scene_responses = generate_unique_responses(templates, count)
        for resp in scene_responses:
            responses.append({"scene": scene_name, "response": resp})
        print(f"    -> Got {len(scene_responses)} unique responses")

    total = len(responses)
    print(f"\nTotal unique responses: {total}")

    if total < 10000:
        extra_needed = 10000 - total
        print(f"  Generating {extra_needed} extra combo responses...")
        extra = generate_unique_responses(EXTRA_COMBO_TEMPLATES, extra_needed)
        for resp in extra:
            responses.append({"scene": "general", "response": resp})
        print(f"    -> Got {len(extra)} unique extra responses")

    random.shuffle(responses)
    responses = responses[:10000]

    output = {"responses": responses}
    output_path = "/home/tianyy/code/HadWeKnown/v1/config/mock_responses.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\nDone! Total responses: {len(responses)}")
    print(f"File saved to: {output_path}")

    from collections import Counter
    scene_counts = Counter(r["scene"] for r in responses)
    print("\nScene distribution:")
    for scene, count in sorted(scene_counts.items()):
        print(f"  {scene}: {count}")


if __name__ == "__main__":
    main()
