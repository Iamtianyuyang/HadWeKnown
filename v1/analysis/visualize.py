from __future__ import annotations

import json
from math import pi
from pathlib import Path

import matplotlib.pyplot as plt


def _group_daily_by_agent(daily: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in daily:
        grouped.setdefault(row["agent_id"], []).append(row)
    return grouped


def render_subject_radar_chart(by_a_final: dict, by_b_final: dict, output_dir: str | Path) -> Path | None:
    subjects = ["chinese", "math", "english", "physics", "chemistry", "biology"]

    scores_a: dict[str, list[float]] = {s: [] for s in subjects}
    scores_b: dict[str, list[float]] = {s: [] for s in subjects}

    for aid in by_a_final:
        if aid not in by_b_final:
            continue
        subj_a = by_a_final[aid].get("subject_scores")
        subj_b = by_b_final[aid].get("subject_scores")
        if not subj_a or not subj_b:
            continue
        for s in subjects:
            if s in subj_a and isinstance(subj_a[s], dict) and "score" in subj_a[s]:
                scores_a[s].append(float(subj_a[s]["score"]))
            if s in subj_b and isinstance(subj_b[s], dict) and "score" in subj_b[s]:
                scores_b[s].append(float(subj_b[s]["score"]))

    if not any(scores_a[s] for s in subjects):
        return None

    avg_a = [sum(scores_a[s]) / len(scores_a[s]) if scores_a[s] else 0 for s in subjects]
    avg_b = [sum(scores_b[s]) / len(scores_b[s]) if scores_b[s] else 0 for s in subjects]

    angles = [n / float(len(subjects)) * 2 * pi for n in range(len(subjects))]
    angles += angles[:1]
    avg_a += avg_a[:1]
    avg_b += avg_b[:1]

    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
    ax.plot(angles, avg_a, "o-", linewidth=2, label="Timeline A", color="#4e79a7")
    ax.fill(angles, avg_a, alpha=0.15, color="#4e79a7")
    ax.plot(angles, avg_b, "o-", linewidth=2, label="Timeline B", color="#f28e2b")
    ax.fill(angles, avg_b, alpha=0.15, color="#f28e2b")

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(subjects)
    ax.set_title("Subject Radar: A vs B")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))

    path = Path(output_dir) / "subject_radar.png"
    plt.tight_layout()
    plt.savefig(path, dpi=140)
    plt.close()
    return path


def render_figures(timeline_a_path: str | Path, timeline_b_path: str | Path, comparison_path: str | Path, output_dir: str | Path) -> list[Path]:
    a = json.loads(Path(timeline_a_path).read_text(encoding="utf-8"))
    b = json.loads(Path(timeline_b_path).read_text(encoding="utf-8"))
    c = json.loads(Path(comparison_path).read_text(encoding="utf-8"))

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1) 每人分数折线图（A vs B）
    by_a = _group_daily_by_agent(a["daily"])
    by_b = _group_daily_by_agent(b["daily"])
    plt.figure(figsize=(10, 6))
    for aid, rows_a in by_a.items():
        rows_b = by_b.get(aid, [])
        xa = [r["day"] for r in rows_a]
        ya = [r["score"] for r in rows_a]
        xb = [r["day"] for r in rows_b]
        yb = [r["score"] for r in rows_b]
        plt.plot(xa, ya, color="#4e79a7", alpha=0.18)
        plt.plot(xb, yb, color="#f28e2b", alpha=0.18)
    plt.title("Score Trend: Timeline A(blue) vs Timeline B(orange)")
    plt.xlabel("Day")
    plt.ylabel("Score")
    score_path = out / "score_lines.png"
    plt.tight_layout()
    plt.savefig(score_path, dpi=140)
    plt.close()

    # 2) 改善汇总柱状图
    s = c["summary"]
    plt.figure(figsize=(6, 4))
    labels = ["Better", "Worse", "Equal"]
    values = [s["better"], s["worse"], s["equal"]]
    colors = ["#59a14f", "#e15759", "#9c9c9c"]
    plt.bar(labels, values, color=colors)
    plt.title("How Many Changed")
    plt.ylabel("Agents")
    bar_path = out / "improvement_bar.png"
    plt.tight_layout()
    plt.savefig(bar_path, dpi=140)
    plt.close()

    # 3) 情绪走势热力图（A/B均值）
    by_a_final = {row["agent_id"]: row for row in a["final"]}
    by_b_final = {row["agent_id"]: row for row in b["final"]}
    pairs = sorted(by_a_final)
    heat_data = [[by_a_final[aid]["avg_mood"], by_b_final[aid]["avg_mood"]] for aid in pairs]

    plt.figure(figsize=(4, max(4, len(pairs) * 0.2)))
    plt.imshow(heat_data, aspect="auto", cmap="YlOrRd", vmin=0, vmax=1)
    plt.colorbar(label="Average mood")
    plt.xticks([0, 1], ["A", "B"])
    plt.yticks(range(len(pairs)), pairs, fontsize=6)
    plt.title("Mood Heatmap")
    heat_path = out / "mood_heatmap.png"
    plt.tight_layout()
    plt.savefig(heat_path, dpi=140)
    plt.close()

    # 4) 学科雷达图
    radar_path = render_subject_radar_chart(by_a_final, by_b_final, out)

    paths = [score_path, bar_path, heat_path]
    if radar_path is not None:
        paths.append(radar_path)
    return paths
