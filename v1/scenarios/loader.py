"""场景加载器 — 从文件系统加载场景配置"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .templates import ScenarioTemplate, TEMPLATES


def load_scenario_from_dir(scenario_dir: Path) -> ScenarioTemplate:
    """从目录加载场景配置

    目录结构:
        scenario_dir/
        ├── README.md          # 场景描述
        ├── agents.json        # 角色配置
        ├── config.md          # 仿真参数
        ├── events.md          # 事件池
        └── prompt.md          # Prompt 模板
    """
    # 读取 agents.json
    agents_file = scenario_dir / "agents.json"
    if not agents_file.exists():
        raise FileNotFoundError(f"agents.json not found in {scenario_dir}")
    agent_profiles = json.loads(agents_file.read_text(encoding="utf-8"))

    # 读取 README.md (场景描述)
    readme_file = scenario_dir / "README.md"
    description = ""
    if readme_file.exists():
        content = readme_file.read_text(encoding="utf-8")
        # 提取第一段作为描述
        lines = content.strip().split("\n")
        for line in lines:
            if line.startswith("# "):
                continue
            if line.strip() and not line.startswith("##"):
                description = line.strip()
                break

    # 读取 config.md (仿真参数)
    config_file = scenario_dir / "config.md"
    config = {}
    if config_file.exists():
        content = config_file.read_text(encoding="utf-8")
        # 解析简单的 key: value 格式
        for line in content.split("\n"):
            if "|" in line and "参数" not in line and "---" not in line:
                parts = [p.strip() for p in line.split("|") if p.strip()]
                if len(parts) >= 2:
                    key = parts[0].strip()
                    value = parts[1].strip()
                    # 尝试转换为数字
                    try:
                        value = int(value)
                    except ValueError:
                        try:
                            value = float(value)
                        except ValueError:
                            pass
                    config[key] = value

    # 读取 prompt.md
    prompt_file = scenario_dir / "prompt.md"
    prompt_template = ""
    if prompt_file.exists():
        content = prompt_file.read_text(encoding="utf-8")
        # 提取角色模板部分
        if "## 角色模板" in content:
            start = content.index("## 角色模板")
            end = content.index("## ", start + 10) if "## " in content[start + 10:] else len(content)
            prompt_template = content[start:end].strip()

    # 构建 ScenarioTemplate
    scenario_id = scenario_dir.name
    return ScenarioTemplate(
        id=scenario_id,
        name=scenario_id.replace("_", " ").title(),
        description=description,
        icon="📚",
        category="education",
        tags=[],
        total_days=config.get("总天数", 365),
        start_date="2024-08-01",
        agent_count=len(agent_profiles),
        agent_profiles=agent_profiles,
        environment={},
        event_keywords=[],
        prompt_template=prompt_template,
        default_params={
            "rewind_day": config.get("回溯天数", 180),
            "request_interval_seconds": 0,
        },
    )


def load_all_scenarios(scenarios_dir: Path) -> dict[str, ScenarioTemplate]:
    """加载所有场景"""
    result = {}

    # 加载预定义场景（从 templates.py）
    result.update(TEMPLATES)

    # 加载文件系统中的场景
    if scenarios_dir.exists():
        for scenario_path in scenarios_dir.iterdir():
            if scenario_path.is_dir() and (scenario_path / "agents.json").exists():
                try:
                    scenario = load_scenario_from_dir(scenario_path)
                    result[scenario.id] = scenario
                except Exception as e:
                    print(f"Warning: Failed to load scenario {scenario_path}: {e}")

    return result


def get_scenario(scenario_id: str, scenarios_dir: Path = None) -> ScenarioTemplate | None:
    """获取场景"""
    # 先从预定义场景中查找
    if scenario_id in TEMPLATES:
        return TEMPLATES[scenario_id]

    # 从文件系统中查找
    if scenarios_dir:
        scenario_path = scenarios_dir / scenario_id
        if scenario_path.exists():
            return load_scenario_from_dir(scenario_path)

    return None
