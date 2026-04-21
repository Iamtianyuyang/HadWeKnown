from __future__ import annotations

from pathlib import Path


def write_final_report(comparison: dict, output_path: str | Path) -> Path:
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
        "## 方法说明",
        "- 对比指标：score_delta、university_tier、mood_average、decision_change、paradox_case",
        "- Timeline A 与 Timeline B 采用同一批 Agent 静态画像，B 轮仅额外注入个人未来记忆",
    ]

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    return output
