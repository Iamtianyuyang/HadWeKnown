"""未来记忆生成与注入。

未来记忆模板和"目的地"分层从 ScenarioConfig.memory 读取，不再硬编码中国大学。
"""

from __future__ import annotations

import json
from typing import Any

from v1.scenarios.config import ScenarioConfig


def _destination_by_score(config: ScenarioConfig, score: float, score_max: float | None = None) -> str:
    """根据分数返回目的地名称。score_max 默认为 config.subjects 总和。"""
    return config.get_destination(score, score_max=score_max)


def _build_turning_points_text(agent: Any) -> str:
    parts: list[str] = []
    if hasattr(agent.memory, "get_key_events"):
        key_events = agent.memory.get_key_events()
        if key_events:
            parts.append("关键转折点：")
            for ke in key_events[:5]:
                parts.append(f"  - Day {ke.day}: {ke.event_type}")
    if hasattr(agent.memory, "get_anxiety_peaks"):
        anxiety_peaks = agent.memory.get_anxiety_peaks()
        if anxiety_peaks:
            parts.append("焦虑峰值时刻：")
            for ap in anxiety_peaks[:3]:
                parts.append(f"  - Day {ap.day}: 焦虑 {ap.value:.2f} ({ap.trigger})")
    return "\n".join(parts) if parts else ""


async def generate_regret(
    agent: Any,
    llm_client: Any | None = None,
    config: ScenarioConfig | None = None,
) -> dict[str, Any]:
    cfg = config or ScenarioConfig.build_default()
    messages = await agent.memory.get_all_messages()
    recent = "\n".join(m.get("content", "") for m in messages[-30:])
    final_score = round(float(agent.custom_data_pool.get("score", 0)), 1)

    turning_points = _build_turning_points_text(agent)
    destination = _destination_by_score(cfg, final_score)
    target = cfg.narrative.days_until_target

    if llm_client is not None:
        prompt = (
            f"你是{agent.profile['name']}，{target}最终{final_score}分（目的地：{destination}）。\n"
            f"最近经历：\n{recent}\n"
            f"{turning_points}\n"
            "返回JSON: biggest_regret,key_change"
        )
        try:
            raw = await llm_client.acompletion(prompt)
            parsed = json.loads(raw)
            regret = str(parsed.get("biggest_regret", "复习节奏不稳定"))
            change = str(parsed.get("key_change", "更早修正薄弱科目"))
        except (json.JSONDecodeError, Exception):
            # LLM 失败/解析失败：回退到确定性文案，保证 B 线可启动
            regret = "在焦虑时没有及时调整复习节奏"
            change = "更早聚焦最薄弱环节并坚持复盘"
    else:
        regret = "在焦虑时没有及时调整复习节奏"
        change = "更早聚焦最薄弱环节并坚持复盘"

    return {
        "final_score": final_score,
        "destination": destination,
        "university": destination,  # backward-compat alias
        "biggest_regret": regret,
        "key_change": change,
        "history_excerpt": recent[-500:],
        "turning_points": turning_points,
    }


def inject_future_memory(
    agent: Any,
    regret: dict[str, Any],
    reset_dynamic_state: bool = True,
    rewind_day: int | None = None,
    rewind_date: str | None = None,
    config: ScenarioConfig | None = None,
) -> None:
    cfg = config or ScenarioConfig.build_default()
    target = cfg.narrative.days_until_target
    if rewind_day is None:
        rewind_context = f"现在是{target}周期第一天"
    else:
        day_label = cfg.narrative.day_narrative_format.format(day=int(rewind_day) + 1)
        rewind_context = f"现在是{day_label}（Day {int(rewind_day)}）"
    if rewind_date:
        rewind_context = f"{rewind_context}，日期 {rewind_date}"

    template = cfg.memory.future_memory_template
    text = template.format(
        score=regret["final_score"],
        university=regret.get("destination") or regret.get("university", ""),
        destination=regret.get("destination") or regret.get("university", ""),
        biggest_regret=regret["biggest_regret"],
        key_change=regret["key_change"],
        turning_points=regret.get("turning_points", ""),
        rewind_context=rewind_context,
        target=target,
    )
    agent.custom_data_pool["future_memory"] = text
    if reset_dynamic_state:
        agent.custom_data_pool["score"] = agent.initial_data_pool["score"]
        agent.custom_data_pool["mood"] = agent.initial_data_pool["mood"]
        agent.custom_data_pool["study_hours"] = agent.initial_data_pool["study_hours"]
        agent.custom_data_pool["day"] = 0


# Backward-compat: keep FUTURE_MEMORY_TEMPLATE export for any external consumers
FUTURE_MEMORY_TEMPLATE = (
    "你经历了完整的{target}备考，最终考了 {score} 分，被 {university} 录取。\n"
    "你最后悔的事：{biggest_regret}\n"
    "你认为最应该改变的：{key_change}\n"
    "{turning_points}\n"
    "{rewind_context}，你带着这段记忆重新出发。"
)


def _university_by_score(score: float) -> str:
    """Deprecated: use config.get_destination() instead. Backward-compat shim."""
    return ScenarioConfig.build_default().get_destination(score)
