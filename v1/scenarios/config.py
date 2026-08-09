"""情景配置抽象。

把所有情景相关数据从模拟核心中抽出，核心代码消费 `ScenarioConfig` 接口。
具体情景（如 GaokaoConfig）实装此抽象；ScenarioGenerator 可用 LLM 生成新情景。

子配置：
- TimeConfig: 时间相关（总天数、起始日期、月假、休息周期）
- ScoreDimension: 单个评分维度（科目/能力）
- MilestoneConfig: 里程碑/考试时间表
- NarrativeConfig: 文本模板和对话池
- MemoryConfig: 未来记忆模板和"目的地"分层
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass
class ScoreDimension:
    """单个评分维度（如科目、能力）。"""
    name: str             # "math" / "technical_skill"
    display_name: str     # "数学" / "技术能力"
    max_score: float      # 150
    growth_rate: float    # 0.6-1.0
    matthew_effect: float # 0.3-0.8

    @classmethod
    def from_dict(cls, data: dict) -> "ScoreDimension":
        return cls(
            name=str(data["name"]),
            display_name=str(data.get("display_name", data["name"])),
            max_score=float(data.get("max_score", 100.0)),
            growth_rate=float(data.get("growth_rate", 0.8)),
            matthew_effect=float(data.get("matthew_effect", 0.5)),
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TimeConfig:
    """时间相关配置。"""
    total_days: int = 365
    start_date: str = "2024-08-01"
    holiday_starts: list[int] = field(default_factory=list)
    rest_cycle_days: int = 7  # 7=每周休息

    @classmethod
    def from_dict(cls, data: dict) -> "TimeConfig":
        return cls(
            total_days=int(data.get("total_days", 365)),
            start_date=str(data.get("start_date", "2024-08-01")),
            holiday_starts=list(data.get("holiday_starts", [])),
            rest_cycle_days=int(data.get("rest_cycle_days", 7)),
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MilestoneConfig:
    """里程碑/考试时间表。"""
    schedule: dict[int, str] = field(default_factory=dict)
    importance_table: dict[str, float] = field(default_factory=dict)
    final_milestone_label: str = ""  # 用作 final score 的标签
    final_score_bonus: dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "MilestoneConfig":
        schedule_raw = data.get("schedule", {}) or {}
        schedule = {int(k): str(v) for k, v in schedule_raw.items()}
        importance_raw = data.get("importance_table", {}) or {}
        importance = {str(k): float(v) for k, v in importance_raw.items()}
        return cls(
            schedule=schedule,
            importance_table=importance,
            final_milestone_label=str(data.get("final_milestone_label", "")),
            final_score_bonus=dict(data.get("final_score_bonus", {}) or {}),
        )

    def to_dict(self) -> dict:
        return {
            "schedule": {str(k): v for k, v in self.schedule.items()},
            "importance_table": dict(self.importance_table),
            "final_milestone_label": self.final_milestone_label,
            "final_score_bonus": dict(self.final_score_bonus),
        }


@dataclass
class NarrativeConfig:
    """文本模板和对话池。"""
    day_narrative_format: str = "第{day}天"  # "高三第{day}天" / "创业第{day}天"
    days_until_label: str = "距离目标还有{N}天"
    days_until_target: str = "目标"  # "高考" / "A轮"
    exam_context_keywords: list[str] = field(default_factory=list)
    peer_dialogue_pool: dict[str, list[str]] = field(default_factory=dict)
    event_pool: dict[str, list[str]] = field(default_factory=dict)  # environment 事件，按 category 分组

    @classmethod
    def from_dict(cls, data: dict) -> "NarrativeConfig":
        pool_raw = data.get("peer_dialogue_pool", {}) or {}
        pool = {str(k): list(v) for k, v in pool_raw.items()}
        event_raw = data.get("event_pool", {}) or {}
        events = {str(k): list(v) for k, v in event_raw.items()}
        return cls(
            day_narrative_format=str(data.get("day_narrative_format", "第{day}天")),
            days_until_label=str(data.get("days_until_label", "距离目标还有{N}天")),
            days_until_target=str(data.get("days_until_target", "目标")),
            exam_context_keywords=list(data.get("exam_context_keywords", [])),
            peer_dialogue_pool=pool,
            event_pool=events,
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MemoryConfig:
    """未来记忆模板和目的地分层。"""
    destination_tiers: list[tuple[float, str]] = field(default_factory=list)
    future_memory_template: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "MemoryConfig":
        tiers_raw = data.get("destination_tiers", []) or []
        tiers: list[tuple[float, str]] = []
        for entry in tiers_raw:
            if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                tiers.append((float(entry[0]), str(entry[1])))
        return cls(
            destination_tiers=tiers,
            future_memory_template=str(data.get("future_memory_template", "")),
        )

    def to_dict(self) -> dict:
        return {
            "destination_tiers": [[t, n] for t, n in self.destination_tiers],
            "future_memory_template": self.future_memory_template,
        }


@dataclass
class ScenarioConfig:
    """完整情景配置。核心代码消费此接口，不再依赖任何具体情景的硬编码。"""
    scenario_id: str = "default"
    scenario_name: str = "默认情景"
    scenario_category: str = "generic"  # education/career/romance/startup
    time: TimeConfig = field(default_factory=TimeConfig)
    subjects: list[ScoreDimension] = field(default_factory=list)
    milestones: MilestoneConfig = field(default_factory=MilestoneConfig)
    narrative: NarrativeConfig = field(default_factory=NarrativeConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    peer_interaction_probability: float = 0.1
    fallback_subjects: list[str] = field(default_factory=list)

    @classmethod
    def build_default(cls) -> "ScenarioConfig":
        """默认情景：高考。"""
        from v1.scenarios.gaokao_config import GaokaoConfig
        return GaokaoConfig.build()

    @classmethod
    def from_dict(cls, data: dict) -> "ScenarioConfig":
        subjects_data = data.get("subjects", []) or []
        subjects = [ScoreDimension.from_dict(s) for s in subjects_data]
        return cls(
            scenario_id=str(data.get("scenario_id", "default")),
            scenario_name=str(data.get("scenario_name", "默认情景")),
            scenario_category=str(data.get("scenario_category", "generic")),
            time=TimeConfig.from_dict(data.get("time", {}) or {}),
            subjects=subjects,
            milestones=MilestoneConfig.from_dict(data.get("milestones", {}) or {}),
            narrative=NarrativeConfig.from_dict(data.get("narrative", {}) or {}),
            memory=MemoryConfig.from_dict(data.get("memory", {}) or {}),
            peer_interaction_probability=float(data.get("peer_interaction_probability", 0.1)),
            fallback_subjects=list(data.get("fallback_subjects", []) or []),
        )

    @classmethod
    def from_json(cls, raw: str) -> "ScenarioConfig":
        """从 JSON 字符串反序列化。容错：失败返回 build_default()。"""
        if not raw or not raw.strip():
            return cls.build_default()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            try:
                start = raw.find("{")
                end = raw.rfind("}")
                if start < 0 or end <= start:
                    raise
                data = json.loads(raw[start : end + 1])
            except Exception:
                return cls.build_default()
        if not isinstance(data, dict):
            return cls.build_default()
        return cls.from_dict(data)

    @classmethod
    def load_from_file(cls, path: str | Path) -> "ScenarioConfig":
        """从 JSON 文件加载。"""
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Scenario config not found: {path}")
        data = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "scenario_category": self.scenario_category,
            "time": self.time.to_dict(),
            "subjects": [s.to_dict() for s in self.subjects],
            "milestones": self.milestones.to_dict(),
            "narrative": self.narrative.to_dict(),
            "memory": self.memory.to_dict(),
            "peer_interaction_probability": self.peer_interaction_probability,
            "fallback_subjects": list(self.fallback_subjects),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def save_to_file(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.to_json(), encoding="utf-8")

    def validate(self) -> list[str]:
        """返回错误信息列表，空列表=valid。"""
        errors: list[str] = []
        if not self.scenario_id:
            errors.append("scenario_id is empty")
        if not self.scenario_name:
            errors.append("scenario_name is empty")
        if self.time.total_days <= 0:
            errors.append(f"time.total_days must be positive, got {self.time.total_days}")
        if not self.subjects:
            errors.append("subjects is empty")
        if len(self.subjects) < 3:
            errors.append(f"subjects should have at least 3 dimensions, got {len(self.subjects)}")
        if not self.milestones.schedule:
            errors.append("milestones.schedule is empty")
        if not self.milestones.final_milestone_label:
            errors.append("milestones.final_milestone_label is empty")
        if self.milestones.final_milestone_label not in self.milestones.schedule.values():
            errors.append(
                f"final_milestone_label '{self.milestones.final_milestone_label}' "
                f"not found in milestones.schedule values"
            )
        if not self.narrative.days_until_target:
            errors.append("narrative.days_until_target is empty")
        if not self.memory.future_memory_template:
            errors.append("memory.future_memory_template is empty")
        if not self.memory.destination_tiers:
            errors.append("memory.destination_tiers is empty")
        return errors

    def get_subject(self, name: str) -> ScoreDimension | None:
        for s in self.subjects:
            if s.name == name:
                return s
        return None

    def get_subject_names(self) -> list[str]:
        return [s.name for s in self.subjects]

    def get_destination(self, score: float, score_max: float | None = None) -> str:
        """根据分数返回目的地名称。

        阈值可以是绝对值（gaokao: 680）或比例（startup: 0.85）。
        本方法将两者统一为比例比较：
        - score 归一化为 [0, 1]（若 > 1 视为绝对值，除以 score_max）
        - threshold 归一化为 [0, 1]（若 > 1 视为绝对值，除以 score_max）

        Args:
            score: 分数。绝对值（如 700）或比例（如 0.93）。
            score_max: 最大分。None 时用 subjects 总和；若 score 已是比例则不影响。
        """
        if not self.memory.destination_tiers:
            return ""
        if score_max is None:
            score_max = sum(s.max_score for s in self.subjects) or 750.0
        score_ratio = score / score_max if score > 1.0 else score
        for threshold, name in self.memory.destination_tiers:
            thresh_ratio = threshold / score_max if threshold > 1.0 else threshold
            if score_ratio >= thresh_ratio:
                return name
        return self.memory.destination_tiers[-1][1]


def load_scenario(scenario_id: str, scenarios_dir: str | Path | None = None) -> ScenarioConfig:
    """加载情景配置。

    查找顺序：
    1. 内置 hardcoded configs（GaokaoConfig）
    2. scenarios_dir/generated/<id>.json
    3. scenarios_dir/<id>/config.json

    找不到则抛 FileNotFoundError。
    """
    if scenario_id == "gaokao":
        from v1.scenarios.gaokao_config import GaokaoConfig
        return GaokaoConfig.build()

    base = Path(scenarios_dir) if scenarios_dir else Path("v1/scenarios")
    candidates = [
        base / "generated" / f"{scenario_id}.json",
        base / scenario_id / "config.json",
        base / f"{scenario_id}.json",
    ]
    for path in candidates:
        if path.exists():
            return ScenarioConfig.load_from_file(path)
    raise FileNotFoundError(
        f"Scenario '{scenario_id}' not found. Searched: {[str(p) for p in candidates]}"
    )


def list_scenarios(scenarios_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """列出所有可用情景。返回 [{id, name, category, source}, ...]。"""
    result: list[dict[str, Any]] = [
        {
            "id": "gaokao",
            "name": "高考冲刺",
            "category": "education",
            "source": "builtin",
        }
    ]
    base = Path(scenarios_dir) if scenarios_dir else Path("v1/scenarios")
    generated = base / "generated"
    if generated.exists():
        for p in sorted(generated.glob("*.json")):
            try:
                cfg = ScenarioConfig.load_from_file(p)
                result.append({
                    "id": cfg.scenario_id,
                    "name": cfg.scenario_name,
                    "category": cfg.scenario_category,
                    "source": f"generated:{p.name}",
                })
            except Exception:
                continue
    return result
