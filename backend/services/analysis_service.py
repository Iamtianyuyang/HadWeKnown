from __future__ import annotations

import json
from pathlib import Path

from v1.analysis.compare import compare_timelines


class AnalysisService:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def generate_comparison(self) -> dict:
        timeline_a = self.output_dir / "timeline_a" / "results.json"
        timeline_b = self.output_dir / "timeline_b" / "results.json"
        output = self.output_dir / "comparison.json"
        if not timeline_a.exists() or not timeline_b.exists():
            return {"summary": {}, "agents": []}
        return compare_timelines(timeline_a, timeline_b, output)

    def get_sankey_data(self) -> dict:
        comparison = self.generate_comparison()
        flows = []
        tier_counts = {"A": {}, "B": {}}
        for agent in comparison.get("agents", []):
            tier_a = agent.get("university_a", "未知")
            tier_b = agent.get("university_b", "未知")
            score_delta = float(agent.get("score_delta", 0.0) or 0.0)
            flows.append(
                {
                    "agent_id": agent.get("agent_id"),
                    "name": agent.get("name"),
                    "tier_a": tier_a,
                    "tier_b": tier_b,
                    "score_a": agent.get("score_a"),
                    "score_b": agent.get("score_b"),
                    "direction": "up" if score_delta > 0 else ("down" if score_delta < 0 else "same"),
                    "is_paradox": bool(agent.get("is_paradox")),
                }
            )
            tier_counts["A"][tier_a] = tier_counts["A"].get(tier_a, 0) + 1
            tier_counts["B"][tier_b] = tier_counts["B"].get(tier_b, 0) + 1
        return {"flows": flows, "tier_counts": tier_counts}

    def get_agent_timeline(self, agent_id: str) -> dict:
        def _extract(path: Path) -> list[dict]:
            if not path.exists():
                return []
            payload = json.loads(path.read_text(encoding="utf-8"))
            return [
                {
                    "day": row["day"],
                    "score": row.get("daily_score", row.get("score")),
                    "exam_score": row.get("exam_score"),
                    "mood": row.get("mood"),
                    "score_delta": row.get("score_delta"),
                    "anxiety_level": row.get("anxiety_level"),
                    "sleep_hours": row.get("sleep_hours"),
                    "study_hours": row.get("study_hours"),
                    "decision": row.get("decision"),
                    "future_memory": row.get("future_memory"),
                    "had_future_memory": row.get("had_future_memory"),
                    "entertainment_activity": row.get("entertainment_activity"),
                    "exam_label": row.get("exam_label"),
                    "subject_scores": row.get("subject_scores"),
                }
                for row in payload.get("daily", [])
                if row.get("agent_id") == agent_id
            ]

        return {
            "timeline_a": _extract(self.output_dir / "timeline_a" / "results.json"),
            "timeline_b": _extract(self.output_dir / "timeline_b" / "results.json"),
        }
