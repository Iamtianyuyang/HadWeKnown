from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from v1.analysis.causal_chain import CausalChain


def _subject_name_map() -> dict[str, str]:
    return {
        "chinese": "语文",
        "math": "数学",
        "english": "英语",
        "physics": "物理",
        "chemistry": "化学",
        "biology": "生物",
    }


def export_markdown(
    comparison: dict,
    causal_chains: list[CausalChain],
    output_path: str | Path | None = None,
) -> str:
    summary = comparison.get("summary", {})
    agents = comparison.get("agents", [])
    subj_map = _subject_name_map()

    improved = [a for a in agents if a.get("score_delta", 0) > 0]
    declined = [a for a in agents if a.get("score_delta", 0) < 0]
    paradox = [a for a in agents if a.get("paradox_case") or a.get("is_paradox")]

    top_benefit = sorted(improved, key=lambda x: x.get("score_delta", 0), reverse=True)[:3]
    top_paradox = sorted(paradox, key=lambda x: x.get("score_delta", 0))[:3]

    subject_names = list(subj_map.keys())
    subject_avg_delta: dict[str, float] = {}
    for subj in subject_names:
        deltas = [
            a["subject_deltas"][subj]
            for a in agents
            if a.get("subject_deltas") and subj in a["subject_deltas"]
        ]
        if deltas:
            subject_avg_delta[subj] = round(sum(deltas) / len(deltas), 2)

    sorted_subjects = sorted(subject_avg_delta.items(), key=lambda x: x[1], reverse=True)

    lines = [
        "# Had We Known 分析报告",
        "",
        f"> 生成时间：{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## 核心结论",
        f"1. 第二轮更好 {len(improved)} 人，更差 {len(declined)} 人，不变 {len(agents) - len(improved) - len(declined)} 人。",
        f"2. 受益最大：{', '.join(a['name'] for a in top_benefit) or '无'}。",
        f"3. 悖论样本（知道未来反而更差）：{len(paradox)} 人（代表：{', '.join(a['name'] for a in top_paradox) or '无'}）。",
        "",
        "## 因果链分析（Top 转折点）",
    ]

    if causal_chains:
        for i, chain in enumerate(causal_chains, 1):
            paradox_tag = " ⚠️ 悖论" if chain.is_paradox else ""
            lines.extend([
                f"### {i}. {chain.agent_name}{paradox_tag}",
                f"- **转折天数**: Day {chain.turning_point_day}",
                f"- **分数变化**: {chain.outcome_delta:+.1f}",
                f"- **置信度**: {chain.confidence:.0%}",
                f"- **触发事件**: {chain.trigger_event}",
                f"- **决策变化**: {chain.decision_change}",
                f"- **状态变化**:",
            ])
            for key, label in [("score", "分数"), ("mood", "心情"), ("anxiety_level", "焦虑"), ("sleep_hours", "睡眠"), ("study_hours", "学习时长")]:
                before = chain.state_before.get(key)
                after = chain.state_after.get(key)
                if before is not None and after is not None:
                    delta = after - before
                    lines.append(f"  - {label}: {before:.2f} → {after:.2f} ({delta:+.2f})")
            lines.append(f"- **叙述**: {chain.narrative}")
            lines.append("")
    else:
        lines.append("暂无因果链数据。")
        lines.append("")

    lines.extend([
        "## 学科维度分析",
    ])
    if sorted_subjects:
        for subj, delta in sorted_subjects[:3]:
            lines.append(f"- {subj_map.get(subj, subj)}: {delta:+.2f}")
    else:
        lines.append("- 无学科数据")

    lines.extend([
        "",
        "## 数据摘要",
        f"- 总样本：{summary.get('total', len(agents))}",
        f"- 悖论样本：{summary.get('paradox_cases', len(paradox))}",
        "",
        "## 方法说明",
        "- 对比指标：score_delta、university_tier、mood、decision_change、paradox_case",
        "- Timeline A 与 Timeline B 采用同一批 Agent 静态画像，B 轮仅额外注入个人未来记忆",
        "- 因果链分析基于 A/B daily 数据对比，识别 score_delta 变化最大的决策转折点",
        "- 置信度采用 Z-score 方法计算",
    ])

    content = "\n".join(lines)

    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    return content


def export_json(
    comparison: dict,
    causal_chains: list[CausalChain],
    output_path: str | Path | None = None,
) -> dict:
    payload = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_agents": comparison.get("summary", {}).get("total", 0),
        },
        "summary": comparison.get("summary", {}),
        "agents": comparison.get("agents", []),
        "causal_chains": [c.to_dict() for c in causal_chains],
        "methodology": {
            "comparison_metrics": ["score_delta", "university_tier", "mood", "decision_change", "paradox_case"],
            "causal_chain_method": "A/B daily data comparison, Z-score confidence",
            "timeline_b_difference": "future memory injection only",
        },
    }

    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return payload
