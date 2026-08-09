"""预设场景模板

每个模板定义了一个完整的仿真场景：
- 名称、描述、图标
- 学生/角色配置
- 环境配置
- 事件池
- 默认参数
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from v1.scenarios.config import ScenarioConfig


@dataclass
class ScenarioTemplate:
    """场景模板"""
    id: str
    name: str
    description: str
    icon: str
    category: str  # education, career, relationship, life
    tags: list[str]

    # 仿真配置
    total_days: int = 365
    start_date: str = "2024-08-01"
    agent_count: int = 20

    # 学生/角色配置模板
    agent_profiles: list[dict[str, Any]] = field(default_factory=list)

    # 环境配置
    environment: dict[str, Any] = field(default_factory=dict)

    # 事件池（关键词触发）
    event_keywords: list[str] = field(default_factory=list)

    # LLM prompt 模板
    prompt_template: str = ""

    # 默认参数
    default_params: dict[str, Any] = field(default_factory=dict)

    # ScenarioConfig（结构化配置；仅 gaokao 模板默认带 config，其他模板留 None 表示 stub）
    config: "ScenarioConfig | None" = None


# 预设场景列表
TEMPLATES: dict[str, ScenarioTemplate] = {}


def _register(template: ScenarioTemplate) -> None:
    """注册场景模板"""
    TEMPLATES[template.id] = template


# ============================================================
# 1. 高考冲刺（默认场景）
# ============================================================
def _gaokao_config():
    from v1.scenarios.gaokao_config import GaokaoConfig
    return GaokaoConfig.build()


_register(ScenarioTemplate(
    id="gaokao",
    name="高考冲刺",
    description="高三学生的365天冲刺之路。每天面对学业压力、同学关系、家庭期望，最终走向高考考场。",
    icon="🎓",
    category="education",
    tags=["高考", "高中", "学业", "压力", "成长"],
    total_days=365,
    start_date="2024-08-01",
    agent_count=20,
    agent_profiles=[
        {
            "id": "student_001",
            "name": "陈明",
            "archetype": "努力型学霸",
            "background": "普通家庭，父母都是工人，从小成绩优异，是全家的希望。",
            "goal": "考上清华北大，不辜负父母期望。",
            "core_conflict": "想放松但不敢，怕一松懈就掉下去。",
            "personality": {"anxiety": 0.7, "social": 0.4, "discipline": 0.9, "resilience": 0.6},
        },
        {
            "id": "student_002",
            "name": "林小雨",
            "archetype": "聪明但不努力",
            "background": "家庭条件好，父母都是高知，从小被夸聪明。",
            "goal": "考上985，但不想太累。",
            "core_conflict": "知道自己该努力，但总是提不起劲。",
            "personality": {"anxiety": 0.3, "social": 0.7, "discipline": 0.3, "resilience": 0.5},
        },
        {
            "id": "student_003",
            "name": "王大壮",
            "archetype": "逆袭型",
            "background": "农村家庭，基础差，但特别能吃苦。",
            "goal": "考上一本，改变命运。",
            "core_conflict": "基础太差，怎么追都追不上，但不想放弃。",
            "personality": {"anxiety": 0.6, "social": 0.5, "discipline": 0.8, "resilience": 0.9},
        },
        {
            "id": "student_004",
            "name": "赵一诺",
            "archetype": "焦虑型",
            "background": "中产家庭，父母期望很高，从小上各种补习班。",
            "goal": "考上重点大学，不让父母失望。",
            "core_conflict": "压力太大，经常失眠，但不敢跟父母说。",
            "personality": {"anxiety": 0.9, "social": 0.3, "discipline": 0.7, "resilience": 0.3},
        },
        {
            "id": "student_005",
            "name": "周可",
            "archetype": "文艺型",
            "background": "喜欢文学和艺术，但被逼着学理科。",
            "goal": "考上大学，但想学自己喜欢的专业。",
            "core_conflict": "想追梦但怕没出路，想听话但不甘心。",
            "personality": {"anxiety": 0.5, "social": 0.6, "discipline": 0.5, "resilience": 0.6},
        },
    ],
    environment={
        "exam_days": [30, 60, 90, 150, 210, 270, 365],
        "holiday_interval": 30,
        "peer_interaction_probability": 0.1,
    },
    event_keywords=["考试", "作业", "复习", "成绩", "排名", "老师", "家长", "补习", "高考"],
    prompt_template="你是{name}，一个高三学生。你的目标是{goal}。你的核心矛盾是{core_conflict}。今天是高三第{day}天。",
    default_params={
        "rewind_day": 180,
        "request_interval_seconds": 0,
    },
    config=_gaokao_config(),
))


# ============================================================
# 2. 职场新人
# ============================================================
_register(ScenarioTemplate(
    id="career",
    name="职场新人",
    description="大学毕业后的第一年职场生活。面对工作压力、同事关系、职业迷茫，寻找自己的方向。",
    icon="💼",
    category="career",
    tags=["职场", "工作", "成长", "迷茫", "压力"],
    total_days=365,
    start_date="2024-07-01",
    agent_count=15,
    agent_profiles=[
        {
            "id": "worker_001",
            "name": "李想",
            "archetype": "理想主义者",
            "background": "名校毕业，满怀热情进入大厂。",
            "goal": "做出有意义的产品，改变世界。",
            "core_conflict": "理想很丰满，现实很骨感，每天都在做螺丝钉的活。",
            "personality": {"anxiety": 0.5, "social": 0.6, "discipline": 0.7, "resilience": 0.6},
        },
        {
            "id": "worker_002",
            "name": "张小凡",
            "archetype": "务实派",
            "background": "普通本科，只想好好赚钱养家。",
            "goal": "升职加薪，买房买车。",
            "core_conflict": "想努力但不知道方向，怕选错路。",
            "personality": {"anxiety": 0.6, "social": 0.5, "discipline": 0.8, "resilience": 0.7},
        },
        {
            "id": "worker_003",
            "name": "王美丽",
            "archetype": "社交达人",
            "background": "情商高，人脉广，但专业能力一般。",
            "goal": "靠关系和人脉往上爬。",
            "core_conflict": "知道能力不够，但不知道怎么补。",
            "personality": {"anxiety": 0.4, "social": 0.9, "discipline": 0.4, "resilience": 0.5},
        },
    ],
    environment={
        "work_days": list(range(0, 365, 5)),  # 每5天一个工作周期
        "meeting_probability": 0.2,
        "deadline_probability": 0.1,
    },
    event_keywords=["工作", "会议", "项目", "加班", "升职", "同事", "领导", "汇报", "KPI"],
    prompt_template="你是{name}，一个职场新人。你的目标是{goal}。你的核心矛盾是{core_conflict}。今天是你入职的第{day}天。",
    default_params={
        "rewind_day": 180,
        "request_interval_seconds": 0,
    },
))


# ============================================================
# 3. 恋爱实验
# ============================================================
_register(ScenarioTemplate(
    id="romance",
    name="恋爱实验",
    description="大学生的恋爱故事。面对感情选择、异地恋、分手、复合，探索爱情的多种可能。",
    icon="💕",
    category="relationship",
    tags=["恋爱", "感情", "大学", "青春", "成长"],
    total_days=365,
    start_date="2024-09-01",
    agent_count=10,
    agent_profiles=[
        {
            "id": "lover_001",
            "name": "小明",
            "archetype": "纯情男生",
            "background": "大二学生，第一次谈恋爱，什么都不懂。",
            "goal": "和喜欢的人在一起。",
            "core_conflict": "想表达但怕被拒绝，想靠近但怕打扰。",
            "personality": {"anxiety": 0.7, "social": 0.4, "discipline": 0.6, "resilience": 0.5},
        },
        {
            "id": "lover_002",
            "name": "小红",
            "archetype": "独立女生",
            "background": "大二学生，成绩好，有主见，但感情上很迷茫。",
            "goal": "找到一个真正懂自己的人。",
            "core_conflict": "想独立但又渴望被爱，想信任但怕受伤。",
            "personality": {"anxiety": 0.5, "social": 0.6, "discipline": 0.7, "resilience": 0.7},
        },
    ],
    environment={
        "date_probability": 0.1,
        "conflict_probability": 0.05,
        "exam_stress_probability": 0.2,
    },
    event_keywords=["约会", "聊天", "吵架", "冷战", "和好", "表白", "分手", "思念", "异地"],
    prompt_template="你是{name}，一个大学生。你的目标是{goal}。你的核心矛盾是{core_conflict}。今天是你恋爱的第{day}天。",
    default_params={
        "rewind_day": 180,
        "request_interval_seconds": 0,
    },
))


# ============================================================
# 4. 考研二战
# ============================================================
_register(ScenarioTemplate(
    id="postgrad",
    name="考研二战",
    description="第一次考研失败后的二战之路。面对经济压力、自我怀疑、家长期望，再次冲刺。",
    icon="📚",
    category="education",
    tags=["考研", "二战", "压力", "坚持", "逆袭"],
    total_days=300,
    start_date="2024-07-01",
    agent_count=10,
    agent_profiles=[
        {
            "id": "postgrad_001",
            "name": "小李",
            "archetype": "不甘心型",
            "background": "第一次差5分，不甘心，决定二战。",
            "goal": "考上目标院校的研究生。",
            "core_conflict": "怕再失败，但更怕放弃后后悔。",
            "personality": {"anxiety": 0.7, "social": 0.3, "discipline": 0.8, "resilience": 0.8},
        },
        {
            "id": "postgrad_002",
            "name": "小王",
            "archetype": "被迫型",
            "background": "找不到好工作，被家长逼着考研。",
            "goal": "考上研究生，给家里一个交代。",
            "core_conflict": "不想考但不敢说，想工作但没机会。",
            "personality": {"anxiety": 0.6, "social": 0.5, "discipline": 0.5, "resilience": 0.4},
        },
    ],
    environment={
        "exam_days": [100, 200, 300],
        "library_probability": 0.3,
        "doubt_probability": 0.15,
    },
    event_keywords=["考研", "复习", "真题", "模考", "图书馆", "焦虑", "失眠", "放弃", "坚持"],
    prompt_template="你是{name}，一个考研二战的学生。你的目标是{goal}。你的核心矛盾是{core_conflict}。今天是二战的第{day}天。",
    default_params={
        "rewind_day": 150,
        "request_interval_seconds": 0,
    },
))


# ============================================================
# 5. 创业维艰
# ============================================================
_register(ScenarioTemplate(
    id="startup",
    name="创业维艰",
    description="小团队创业的第一年。面对资金压力、团队矛盾、市场变化，寻找活下去的方式。",
    icon="🚀",
    category="career",
    tags=["创业", "团队", "压力", "坚持", "成长"],
    total_days=365,
    start_date="2024-01-01",
    agent_count=8,
    agent_profiles=[
        {
            "id": "founder_001",
            "name": "张总",
            "archetype": "技术型创始人",
            "background": "技术出身，有想法但不懂管理。",
            "goal": "做出产品，找到商业模式。",
            "core_conflict": "想专注技术但不得不做管理，想坚持但现实很残酷。",
            "personality": {"anxiety": 0.6, "social": 0.4, "discipline": 0.7, "resilience": 0.8},
        },
        {
            "id": "founder_002",
            "name": "李总",
            "archetype": "销售型创始人",
            "background": "销售出身，人脉广但技术不懂。",
            "goal": "拿到融资，把公司做大。",
            "core_conflict": "会画饼但怕兑现不了，会社交但怕被人看穿。",
            "personality": {"anxiety": 0.5, "social": 0.9, "discipline": 0.5, "resilience": 0.6},
        },
    ],
    environment={
        "meeting_probability": 0.3,
        "deadline_probability": 0.2,
        "funding_probability": 0.05,
    },
    event_keywords=["项目", "客户", "融资", "团队", "加班", "产品", "市场", "竞争", "坚持"],
    prompt_template="你是{name}，一个创业者。你的目标是{goal}。你的核心矛盾是{core_conflict}。今天是创业的第{day}天。",
    default_params={
        "rewind_day": 180,
        "request_interval_seconds": 0,
    },
))


def list_templates() -> list[dict[str, Any]]:
    """列出所有场景模板"""
    return [
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "icon": t.icon,
            "category": t.category,
            "tags": t.tags,
            "agent_count": t.agent_count,
            "total_days": t.total_days,
        }
        for t in TEMPLATES.values()
    ]


def get_template(template_id: str) -> ScenarioTemplate | None:
    """获取场景模板"""
    return TEMPLATES.get(template_id)
