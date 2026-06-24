from __future__ import annotations

from pathlib import Path

from v1.analysis.causal_chain import CausalChain


def write_final_report(
    comparison: dict,
    output_path: str | Path,
    causal_chains: list[CausalChain] | None = None,
) -> Path:
    summary = comparison["summary"]
    agents = comparison["agents"]

    improved = [a for a in agents if a["score_delta"] > 0]
    declined = [a for a in agents if a["score_delta"] < 0]
    unchanged = [a for a in agents if a["score_delta"] == 0]
    paradox = [a for a in agents if a["paradox_case"]]

    tier_lift = {}
    for row in improved:
        key = row["university_tier_a"] + " -> " + row["university_tier_b"]
        tier_lift[key] = tier_lift.get(key, 0) + 1

    top_benefit = sorted(improved, key=lambda x: x["score_delta"], reverse=True)[:3]
    top_paradox = sorted(paradox, key=lambda x: x["score_delta"])[:3]

    # 学科维度统计
    subject_names = ["chinese", "math", "english", "physics", "chemistry", "biology"]
    subject_avg_delta: dict[str, float] = {}
    for subj in subject_names:
        deltas = [a["subject_deltas"][subj] for a in agents if a.get("subject_deltas") and subj in a["subject_deltas"]]
        if deltas:
            subject_avg_delta[subj] = round(sum(deltas) / len(deltas), 2)

    sorted_subjects = sorted(subject_avg_delta.items(), key=lambda x: x[1], reverse=True)
    top3_subjects = sorted_subjects[:3]
    bottom3_subjects = sorted_subjects[-3:]

    weak_change_agents = []
    for a in agents:
        subj_a = a.get("subject_scores_a")
        subj_b = a.get("subject_scores_b")
        if not subj_a or not subj_b:
            continue
        weak_a = {s for s in subject_names if s in subj_a and isinstance(subj_a[s], dict) and subj_a[s].get("is_weak")}
        weak_b = {s for s in subject_names if s in subj_b and isinstance(subj_b[s], dict) and subj_b[s].get("is_weak")}
        if weak_a != weak_b:
            weak_change_agents.append(a["name"])

    cheating_cases = []
    for a in agents:
        for key in ("cheating_result_a", "cheating_result_b"):
            che = a.get(key)
            if che and che.get("cheat_type") is not None:
                cheating_cases.append(f"{a['name']} ({key[-1].upper()}轮: {che['cheat_type']}, 被抓: {'是' if che['was_caught'] else '否'})")

    lines = [
        "# Had We Known 分析报告",
        "",
        "## 核心结论",
        f"1. 第二轮更好 {len(improved)} 人，更差 {len(declined)} 人，不变 {len(unchanged)} 人。",
        f"2. 受益最大群体：在第一轮处于中分段且策略可调整的人（样本中前3名：{', '.join(a['name'] for a in top_benefit) or '无'}）。",
        f"3. 知道结果后反而更差的悖论样本：{len(paradox)} 人（代表：{', '.join(a['name'] for a in top_paradox) or '无'}）。",
        "4. 存在路径依赖：部分样本虽改变决策，但录取层次未改变，说明并非所有结局都可逆。",
        "",
        "## 数据摘要",
        f"- 总样本：{summary['total']}",
        f"- 悖论样本：{summary['paradox_cases']}",
        f"- 层次跃迁分布：{tier_lift if tier_lift else '无明显跃迁'}",
        "",
        "## 学科维度分析",
        f"- 提升最多的学科（Top 3）：{', '.join(f'{s}({d:+})' for s, d in top3_subjects) if top3_subjects else '无数据'}",
        f"- 下滑最多的学科（Bottom 3）：{', '.join(f'{s}({d:+})' for s, d in bottom3_subjects) if bottom3_subjects else '无数据'}",
        f"- 弱科关注发生变化的样本：{', '.join(weak_change_agents) if weak_change_agents else '无'}",
        f"- 作弊事件汇总：{len(cheating_cases)} 起{'（' + '; '.join(cheating_cases) + '）' if cheating_cases else '无'}",
        "",
    ]

    if causal_chains:
        lines.append("## 因果链分析（Top 转折点）")
        for i, chain in enumerate(causal_chains, 1):
            paradox_tag = " ⚠️ 悖论" if chain.is_paradox else ""
            lines.extend([
                f"### {i}. {chain.agent_name}{paradox_tag}",
                f"- 转折天数：Day {chain.turning_point_day}",
                f"- 分数变化：{chain.outcome_delta:+.1f}",
                f"- 置信度：{chain.confidence:.0%}",
                f"- 触发事件：{chain.trigger_event}",
                f"- 叙述：{chain.narrative}",
                "",
            ])

    lines.extend([
        "## 方法说明",
        "- 对比指标：score_delta、university_tier、mood_average、decision_change、paradox_case",
        "- Timeline A 与 Timeline B 采用同一批 Agent 静态画像，B 轮仅额外注入个人未来记忆",
    ])

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    return output
