"""AI 引导的场景生成器

使用 LLM 生成自定义场景：
- 根据用户描述生成角色
- 根据场景生成事件池
- 根据需求调整仿真参数
"""

from __future__ import annotations

import json
from typing import Any

from .templates import ScenarioTemplate, get_template


class ScenarioGenerator:
    """场景生成器"""

    def __init__(self, llm: Any = None):
        self.llm = llm

    async def generate_from_description(
        self,
        description: str,
        agent_count: int = 10,
        total_days: int = 365,
    ) -> ScenarioTemplate:
        """根据用户描述生成场景

        Args:
            description: 用户描述的场景（如"高三学生的高考冲刺"）
            agent_count: 生成的角色数量
            total_days: 仿真天数

        Returns:
            生成的场景模板
        """
        if not self.llm:
            raise RuntimeError("LLM not configured. Please set API key first.")

        prompt = f"""你是一个场景设计师。请根据以下描述，设计一个社会仿真实验场景。

描述：{description}

请生成一个 JSON 格式的场景配置，包含以下字段：
{{
  "id": "场景ID（英文小写）",
  "name": "场景名称",
  "description": "场景描述（50字以内）",
  "icon": "一个emoji图标",
  "category": "分类（education/career/relationship/life）",
  "tags": ["标签1", "标签2", ...],
  "total_days": {total_days},
  "agent_count": {agent_count},
  "agent_profiles": [
    {{
      "id": "角色ID",
      "name": "角色名",
      "archetype": "角色类型",
      "background": "背景故事",
      "goal": "目标",
      "core_conflict": "核心矛盾",
      "personality": {{"anxiety": 0.5, "social": 0.5, "discipline": 0.5, "resilience": 0.5}}
    }}
  ],
  "environment": {{
    "exam_days": [],
    "holiday_interval": 30,
    "peer_interaction_probability": 0.1
  }},
  "event_keywords": ["关键词1", "关键词2", ...],
  "prompt_template": "你是{name}，一个...。你的目标是{goal}。你的核心矛盾是{core_conflict}。"
}}

请生成 {agent_count} 个有不同性格和背景的角色。每个人物要有独特的性格和矛盾。
只输出 JSON，不要其他内容。"""

        response = await self.llm.acompletion(prompt)
        content = response.content.strip()

        # 尝试解析 JSON
        try:
            # 移除可能的 markdown 代码块标记
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

            data = json.loads(content)
            return ScenarioTemplate(**data)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"Failed to parse generated scenario: {e}\nRaw response: {content[:200]}")

    async def generate_agents(
        self,
        template: ScenarioTemplate,
        count: int = 5,
    ) -> list[dict[str, Any]]:
        """为现有场景生成更多角色

        Args:
            template: 现有场景模板
            count: 生成的角色数量

        Returns:
            生成的角色列表
        """
        if not self.llm:
            raise RuntimeError("LLM not configured.")

        existing_names = [a.get("name", "") for a in template.agent_profiles]
        existing_archetypes = [a.get("archetype", "") for a in template.agent_profiles]

        prompt = f"""你是一个角色设计师。请为以下场景生成 {count} 个新角色。

场景：{template.name} - {template.description}
已有角色：{', '.join(existing_names)}
已有类型：{', '.join(existing_archetypes)}

请生成 JSON 格式的角色列表，每个角色包含：
{{
  "id": "角色ID",
  "name": "角色名",
  "archetype": "角色类型（不要重复已有类型）",
  "background": "背景故事",
  "goal": "目标",
  "core_conflict": "核心矛盾",
  "personality": {{"anxiety": 0.5, "social": 0.5, "discipline": 0.5, "resilience": 0.5}}
}}

只输出 JSON 数组，不要其他内容。"""

        response = await self.llm.acompletion(prompt)
        content = response.content.strip()

        try:
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

            return json.loads(content)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"Failed to parse generated agents: {e}")

    async def generate_events(
        self,
        template: ScenarioTemplate,
        count: int = 20,
    ) -> list[dict[str, Any]]:
        """为现有场景生成更多事件

        Args:
            template: 现有场景模板
            count: 生成的事件数量

        Returns:
            生成的事件列表
        """
        if not self.llm:
            raise RuntimeError("LLM not configured.")

        prompt = f"""你是一个事件设计师。请为以下场景生成 {count} 个日常事件。

场景：{template.name} - {template.description}
事件关键词：{', '.join(template.event_keywords)}

请生成 JSON 格式的事件列表，每个事件包含：
{{
  "id": "事件ID",
  "category": "事件类别",
  "template": "事件描述模板（用{{name}}表示角色名）",
  "base_probability": 0.02,
  "conditions": ["any"],
  "effects": {{"mood": 0.05, "anxiety": -0.03}}
}}

事件要真实、有细节、有感染力。只输出 JSON 数组，不要其他内容。"""

        response = await self.llm.acompletion(prompt)
        content = response.content.strip()

        try:
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

            return json.loads(content)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"Failed to parse generated events: {e}")
