from __future__ import annotations

import json
from typing import Any

FUTURE_MEMORY_TEMPLATE = """
你经历了完整的高考备考，最终考了 {score} 分，被 {university} 录取。
你最后悔的事：{biggest_regret}
你认为最应该改变的：{key_change}
{turning_points}
{rewind_context}，你带着这段记忆重新出发。
""".strip()


def _university_by_score(score: float) -> str:
    if score >= 680:
        return "清华大学"
    if score >= 650:
        return "浙江大学"
    if score >= 620:
        return "武汉大学"
    if score >= 560:
        return "普通一本大学"
    if score >= 500:
        return "普通二本大学"
    return "专科院校"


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


async def generate_regret(agent: Any, llm_client: Any | None = None) -> dict[str, Any]:
    messages = await agent.memory.get_all_messages()
    recent = "\n".join(m.get("content", "") for m in messages[-30:])
    final_score = round(float(agent.custom_data_pool.get("score", 0)), 1)

    turning_points = _build_turning_points_text(agent)

    if llm_client is not None:
        prompt = (
            f"你是{agent.profile['name']}，高考最终{final_score}分。\n"
            f"最近经历：\n{recent}\n"
            f"{turning_points}\n"
            "返回JSON: biggest_regret,key_change"
        )
        raw = await llm_client.acompletion(prompt)
        try:
            parsed = json.loads(raw)
            regret = str(parsed.get("biggest_regret", "复习节奏不稳定"))
            change = str(parsed.get("key_change", "更早修正薄弱科目"))
        except json.JSONDecodeError:
            regret = "复习节奏不稳定"
            change = "更早修正薄弱科目"
    else:
        regret = "在焦虑时没有及时调整复习节奏"
        change = "更早聚焦最薄弱学科并坚持复盘"

    return {
        "final_score": final_score,
        "university": _university_by_score(final_score),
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
) -> None:
    if rewind_day is None:
        rewind_context = "现在是高三第一天"
    else:
        rewind_context = f"现在是高三第 {int(rewind_day) + 1} 天（Day {int(rewind_day)}）"
    if rewind_date:
        rewind_context = f"{rewind_context}，日期 {rewind_date}"

    text = FUTURE_MEMORY_TEMPLATE.format(
        score=regret["final_score"],
        university=regret["university"],
        biggest_regret=regret["biggest_regret"],
        key_change=regret["key_change"],
        turning_points=regret.get("turning_points", ""),
        rewind_context=rewind_context,
    )
    agent.custom_data_pool["future_memory"] = text
    if reset_dynamic_state:
        agent.custom_data_pool["score"] = agent.initial_data_pool["score"]
        agent.custom_data_pool["mood"] = agent.initial_data_pool["mood"]
        agent.custom_data_pool["study_hours"] = agent.initial_data_pool["study_hours"]
        agent.custom_data_pool["day"] = 0
