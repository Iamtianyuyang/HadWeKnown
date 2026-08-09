from __future__ import annotations

import json
from pathlib import Path


def _tier(score: float) -> str:
    if score >= 650:
        return "S"
    if score >= 600:
        return "A"
    if score >= 550:
        return "B"
    if score >= 480:
        return "C"
    if score >= 400:
        return "D"
    return "F"


def _tier_change_label(tier_a: str, tier_b: str, score_delta: float) -> str:
    rank = {"S": 5, "A": 4, "B": 3, "C": 2, "D": 1, "F": 0}
    diff = rank[tier_b] - rank[tier_a]
    if diff >= 2:
        return "严重改善"
    if diff == 1:
        return "明显改善"
    if diff == 0 and score_delta >= 30:
        return "同档小幅改善"
    if diff == 0 and score_delta <= -30:
        return "同档显著下滑"
    if diff == 0:
        return "无显著变化"
    if diff == -1:
        return "变差"
    return "严重变差"


def compare_timelines(timeline_a_path: str | Path, timeline_b_path: str | Path, output_path: str | Path) -> dict:
    a = json.loads(Path(timeline_a_path).read_text(encoding="utf-8"))
    b = json.loads(Path(timeline_b_path).read_text(encoding="utf-8"))

    by_id_a = {item["agent_id"]: item for item in a["final"]}
    by_id_b = {item["agent_id"]: item for item in b["final"]}

    rows = []
    better = worse = equal = 0
    paradox = 0

    for aid, row_a in by_id_a.items():
        row_b = by_id_b[aid]
        daily_a = float(row_a.get("daily_score", row_a.get("score", 0.0)))
        daily_b = float(row_b.get("daily_score", row_b.get("score", 0.0)))
        exam_a = row_a.get("final_exam_score")
        exam_b = row_b.get("final_exam_score")
        exam_a_num = float(exam_a) if exam_a is not None else None
        exam_b_num = float(exam_b) if exam_b is not None else None
        # 主比较维度优先考试分，若缺失则回落到平时分
        score_a = exam_a_num if exam_a_num is not None else daily_a
        score_b = exam_b_num if exam_b_num is not None else daily_b
        delta = score_b - score_a
        tier_a = _tier(score_a)
        tier_b = _tier(score_b)
        if delta > 0:
            better += 1
        elif delta < 0:
            worse += 1
        else:
            equal += 1

        paradox_case = row_a.get("had_future_memory", False) is False and row_b.get("had_future_memory", True) and delta < 0
        if paradox_case:
            paradox += 1

        subject_deltas = {}
        if row_a.get("subject_scores") and row_b.get("subject_scores"):
            for subj in row_a["subject_scores"]:
                s_a = row_a["subject_scores"][subj].get("score", 0)
                s_b = row_b["subject_scores"][subj].get("score", 0)
                subject_deltas[subj] = round(s_b - s_a, 2)

        rows.append(
            {
                "agent_id": aid,
                "name": row_a["name"],
                "score_a": round(score_a, 2),
                "score_b": round(score_b, 2),
                "score_delta": round(delta, 2),
                "daily_score_delta": round(daily_b - daily_a, 2),
                "exam_score_delta": None if exam_a_num is None or exam_b_num is None else round(exam_b_num - exam_a_num, 2),
                "score_basis": "exam_score" if exam_a_num is not None and exam_b_num is not None else "daily_score",
                "university_tier_a": tier_a,
                "university_tier_b": tier_b,
                "improvement_label": _tier_change_label(tier_a, tier_b, delta),
                "mood_average_delta": round(row_b["avg_mood"] - row_a["avg_mood"], 4),
                "decision_change": (row_a.get("decision_day_rewind") or row_a.get("decision_day_180"))
                != (row_b.get("decision_day_rewind") or row_b.get("decision_day_180")),
                "paradox_case": paradox_case,
                "subject_deltas": subject_deltas,
                "subject_scores_a": row_a.get("subject_scores"),
                "subject_scores_b": row_b.get("subject_scores"),
                "cheating_result_a": row_a.get("cheating_result"),
                "cheating_result_b": row_b.get("cheating_result"),
            }
        )

    summary = {
        "better": better,
        "worse": worse,
        "equal": equal,
        "paradox_cases": paradox,
        "total": len(rows),
    }
    payload = {"summary": summary, "agents": rows}

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
