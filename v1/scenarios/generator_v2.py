"""情景生成器：用 LLM 从自然语言描述生成 ScenarioConfig。

主要入口：
- `ScenarioGenerator(llm).generate_config(description)` -> ScenarioConfig
- `ScenarioGenerator(llm).generate_with_agents(description, agent_count)` -> (ScenarioConfig, agent_profiles)

容错策略：
- LLM 输出非 JSON / 缺字段 -> 用 GaokaoConfig 默认值兜底
- subject 数量 < 3 或 > 10 -> 兜底
- milestone 缺 final_milestone_label -> 用 schedule 最后一项
"""

from __future__ import annotations

import json
from typing import Any

from v1.scenarios.config import (
    MemoryConfig,
    MilestoneConfig,
    NarrativeConfig,
    ScenarioConfig,
    ScoreDimension,
    TimeConfig,
)
from v1.scenarios.gaokao_config import GaokaoConfig


SCHEMA_DEFINITION = """{
  "scenario_id": "string (英文短标识，如 startup/career/romance)",
  "scenario_name": "string (中文情景名)",
  "scenario_category": "education | career | romance | startup | life",
  "time": {
    "total_days": "int (默认 365)",
    "start_date": "string YYYY-MM-DD",
    "holiday_starts": "list[int] (休息日起始天，可为空)",
    "rest_cycle_days": "int (默认 7=每周)"
  },
  "subjects": [
    {
      "name": "string (英文标识，如 technical_skill)",
      "display_name": "string (中文显示名)",
      "max_score": "number (默认 100)",
      "growth_rate": "number 0.6-1.0",
      "matthew_effect": "number 0.3-0.8"
    }
  ],
  "milestones": {
    "schedule": {"day_int": "milestone_name", ...},
    "importance_table": {"milestone_name": "number 0.3-1.3", ...},
    "final_milestone_label": "string (用作最终成绩的里程碑名)",
    "final_score_bonus": {"anxiety_scale": 0.75, "noise_scale": 0.7, "drive_bonus": 3.0, "base_bonus": 8.0}
  },
  "narrative": {
    "day_narrative_format": "string (含{day}占位符)",
    "days_until_label": "string (含{N}占位符)",
    "days_until_target": "string (目标名，如 A轮)",
    "exam_context_keywords": "list[str]",
    "peer_dialogue_pool": {"bucket_name": ["dialogue1", "dialogue2"], ...},
    "event_pool": {"category": ["event1", "event2"], ...}
  },
  "memory": {
    "destination_tiers": [["threshold_number", "destination_name"], ...],
    "future_memory_template": "string (含{score}/{university}/{biggest_regret}/{key_change}/{turning_points}/{rewind_context}/{target} 占位符)"
  },
  "peer_interaction_probability": "number 0-1",
  "fallback_subjects": "list[str]"
}"""

EXAMPLE_DESCRIPTION = "5人创业团队，从天使轮到 A 轮 365 天，重点在产品/融资/团队协作"

EXAMPLE_OUTPUT = """{
  "scenario_id": "startup",
  "scenario_name": "创业冲刺",
  "scenario_category": "startup",
  "time": {
    "total_days": 365,
    "start_date": "2024-01-01",
    "holiday_starts": [],
    "rest_cycle_days": 7
  },
  "subjects": [
    {"name": "technical_skill", "display_name": "技术能力", "max_score": 100, "growth_rate": 0.9, "matthew_effect": 0.6},
    {"name": "communication", "display_name": "沟通能力", "max_score": 100, "growth_rate": 0.7, "matthew_effect": 0.4},
    {"name": "leadership", "display_name": "领导力", "max_score": 100, "growth_rate": 0.6, "matthew_effect": 0.5},
    {"name": "fundraising", "display_name": "融资能力", "max_score": 100, "growth_rate": 0.5, "matthew_effect": 0.3},
    {"name": "product_vision", "display_name": "产品洞察", "max_score": 100, "growth_rate": 0.8, "matthew_effect": 0.5}
  ],
  "milestones": {
    "schedule": {"30": "天使轮pitch", "90": "Q1 review", "180": "产品上线", "270": "B轮pitch", "365": "A轮close"},
    "importance_table": {"天使轮pitch": 0.8, "Q1 review": 1.0, "产品上线": 1.2, "B轮pitch": 1.1, "A轮close": 0.3},
    "final_milestone_label": "A轮close",
    "final_score_bonus": {"anxiety_scale": 0.75, "noise_scale": 0.7, "drive_bonus": 3.0, "base_bonus": 8.0}
  },
  "narrative": {
    "day_narrative_format": "创业第{day}天",
    "days_until_label": "距离A轮还有{N}天",
    "days_until_target": "A轮",
    "exam_context_keywords": ["天使轮", "Q1", "产品上线", "B轮", "A轮"],
    "peer_dialogue_pool": {
      "similar": ["嘿，今天的会开了多久？", "你这个迭代推进得怎么样了？", "融资 BP 改完了吗？"]
    },
    "event_pool": {
      "campus_life": ["【团队】有人加班到很晚。", "【团队】产品评审会推迟了。"],
      "breakdown": ["【崩溃】连续加班让某人崩溃了。"]
    }
  },
  "memory": {
    "destination_tiers": [[0.85, "独角兽"], [0.7, "A轮成功"], [0.5, "被收购"], [0.3, "破产清算"]],
    "future_memory_template": "你经历了完整的创业周期，最终估值 {score} 分（{destination}）。你最后悔的事：{biggest_regret}。你认为最应该改变的：{key_change}。{turning_points}。{rewind_context}，你带着这段记忆重新出发。"
  },
  "peer_interaction_probability": 0.15,
  "fallback_subjects": ["technical_skill", "communication"]
}"""


class ScenarioGenerator:
    """从自然语言描述生成 ScenarioConfig。"""

    def __init__(self, llm: Any) -> None:
        self._llm = llm

    async def generate_config(self, description: str) -> ScenarioConfig:
        """主入口：自然语言描述 -> ScenarioConfig。

        流程：
        1. LLM 生成 ScenarioConfig JSON
        2. parse + validate
        3. 失败字段用 GaokaoConfig 默认值兜底
        """
        prompt = self._build_prompt(description)
        raw = await self._llm.acompletion(prompt)
        config = ScenarioConfig.from_json(raw)
        errors = config.validate()
        if errors:
            config = self._repair(config, errors)
        return config

    async def generate_with_agents(
        self, description: str, agent_count: int = 5
    ) -> tuple[ScenarioConfig, list[dict[str, Any]]]:
        """生成 config + agent profiles。"""
        config = await self.generate_config(description)
        agents = self._generate_agent_profiles(config, agent_count)
        return config, agents

    def _build_prompt(self, description: str) -> str:
        return (
            "你是情景设计助手。根据用户描述生成 ScenarioConfig JSON。\n\n"
            "## Schema\n"
            f"{SCHEMA_DEFINITION}\n\n"
            "## 示例输入\n"
            f"描述：{EXAMPLE_DESCRIPTION}\n\n"
            "## 示例输出\n"
            f"{EXAMPLE_OUTPUT}\n\n"
            "## 约束\n"
            "1. 只返回 JSON，不要任何其他文本或解释。\n"
            "2. subjects 至少 3 个，至多 10 个维度。\n"
            "3. milestones.schedule 至少 3 个时间点。\n"
            "4. final_milestone_label 必须在 milestones.schedule 的值中出现。\n"
            "5. peer_dialogue_pool 至少包含 'similar' 桶（3+ 条对话）。\n"
            "6. event_pool 至少包含 'campus_life' 桶（3+ 条事件）。\n"
            "7. destination_tiers 按 threshold 降序排列。\n"
            "8. future_memory_template 必须包含 {score}/{university}/{biggest_regret}/{key_change}/{turning_points}/{rewind_context} 占位符。\n\n"
            f"## 用户描述\n{description}\n"
        )

    def _repair(self, config: ScenarioConfig, errors: list[str]) -> ScenarioConfig:
        """对缺失/无效字段用 GaokaoConfig 默认值兜底。"""
        default = GaokaoConfig.build()
        for err in errors:
            if "scenario_id" in err:
                config.scenario_id = config.scenario_id or "generated"
            elif "scenario_name" in err:
                config.scenario_name = config.scenario_name or "生成的情景"
            elif "total_days" in err:
                config.time.total_days = default.time.total_days
            elif "subjects is empty" in err or "subjects should have at least 3" in err:
                if not config.subjects:
                    config.subjects = default.subjects
            elif "milestones.schedule is empty" in err:
                config.milestones.schedule = default.milestones.schedule
            elif "final_milestone_label is empty" in err:
                if config.milestones.schedule:
                    last_day = max(config.milestones.schedule.keys())
                    config.milestones.final_milestone_label = config.milestones.schedule[last_day]
                else:
                    config.milestones.final_milestone_label = default.milestones.final_milestone_label
            elif "final_milestone_label" in err and "not found" in err:
                if config.milestones.schedule:
                    last_day = max(config.milestones.schedule.keys())
                    config.milestones.final_milestone_label = config.milestones.schedule[last_day]
            elif "days_until_target is empty" in err:
                config.narrative.days_until_target = config.milestones.final_milestone_label or "目标"
            elif "future_memory_template is empty" in err:
                config.memory.future_memory_template = default.memory.future_memory_template
            elif "destination_tiers is empty" in err:
                config.memory.destination_tiers = default.memory.destination_tiers
        return config

    def _generate_agent_profiles(
        self, config: ScenarioConfig, agent_count: int
    ) -> list[dict[str, Any]]:
        """生成简单 agent profiles（不调 LLM，纯模板）。"""
        archetypes = [
            ("勤勉型", 0.7, 0.4, 0.9, 0.6),
            ("聪明懒散型", 0.3, 0.7, 0.3, 0.5),
            ("逆袭型", 0.6, 0.5, 0.8, 0.9),
            ("焦虑型", 0.9, 0.3, 0.7, 0.3),
            ("平衡型", 0.5, 0.6, 0.5, 0.6),
        ]
        profiles = []
        for i in range(agent_count):
            archetype, anxiety, social, discipline, resilience = archetypes[i % len(archetypes)]
            profiles.append({
                "id": f"agent_{i+1:03d}",
                "name": f"角色{i+1}",
                "archetype": archetype,
                "background": f"{config.scenario_name}场景下的{archetype}角色",
                "goal": f"在{config.narrative.days_until_target}中取得好成绩",
                "core_conflict": "想努力又想放松",
                "personality": {
                    "anxiety": anxiety,
                    "social": social,
                    "discipline": discipline,
                    "resilience": resilience,
                },
            })
        return profiles


async def generate_and_save(
    description: str,
    output_path: str,
    llm: Any | None = None,
) -> ScenarioConfig:
    """便捷函数：生成 config 并保存到文件。"""
    if llm is None:
        from v1.simulation.llm import RuleBasedLLM
        llm = RuleBasedLLM()
    generator = ScenarioGenerator(llm)
    config = await generator.generate_config(description)
    config.save_to_file(output_path)
    return config
