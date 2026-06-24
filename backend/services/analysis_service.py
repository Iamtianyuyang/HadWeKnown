from __future__ import annotations

import json
from pathlib import Path

from v1.analysis.causal_chain import CausalChain, extract_causal_chains
from v1.analysis.compare import compare_timelines
from v1.analysis.event_detector import detect_key_events
from v1.analysis.export import export_json, export_markdown
from v1.analysis.group_stats import get_group_comparison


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

    def get_causal_chains(self, top_n: int = 3) -> dict:
        timeline_a = self.output_dir / "timeline_a" / "results.json"
        timeline_b = self.output_dir / "timeline_b" / "results.json"
        regrets_path = self.output_dir / "regrets.json"

        if not timeline_a.exists() or not timeline_b.exists():
            return {"summary": {"total_agents": 0, "agents_with_chains": 0, "avg_impact": 0, "paradox_count": 0}, "chains": [], "methodology": ""}

        a_data = json.loads(timeline_a.read_text(encoding="utf-8"))
        b_data = json.loads(timeline_b.read_text(encoding="utf-8"))
        regrets = json.loads(regrets_path.read_text(encoding="utf-8")) if regrets_path.exists() else {}

        chains = extract_causal_chains(a_data.get("daily", []), b_data.get("daily", []), regrets, top_n=top_n)

        paradox_count = sum(1 for c in chains if c.is_paradox)
        total_delta = sum(abs(c.outcome_delta) for c in chains)
        avg_impact = round(total_delta / len(chains), 2) if chains else 0

        return {
            "summary": {
                "total_agents": len(set(r["agent_id"] for r in a_data.get("daily", []))),
                "agents_with_chains": len(chains),
                "avg_impact": avg_impact,
                "paradox_count": paradox_count,
            },
            "chains": [c.to_dict() for c in chains],
            "methodology": "基于 A/B daily 数据对比，识别 score_delta 变化最大的决策转折点，Z-score 置信度",
        }

    def export_report(self, format: str = "markdown") -> str | dict:
        comparison = self.generate_comparison()
        chains = self._load_chains()

        if format == "json":
            return export_json(comparison, chains)
        return export_markdown(comparison, chains)

    def _load_chains(self) -> list[CausalChain]:
        timeline_a = self.output_dir / "timeline_a" / "results.json"
        timeline_b = self.output_dir / "timeline_b" / "results.json"
        regrets_path = self.output_dir / "regrets.json"

        if not timeline_a.exists() or not timeline_b.exists():
            return []

        a_data = json.loads(timeline_a.read_text(encoding="utf-8"))
        b_data = json.loads(timeline_b.read_text(encoding="utf-8"))
        regrets = json.loads(regrets_path.read_text(encoding="utf-8")) if regrets_path.exists() else {}

        return extract_causal_chains(a_data.get("daily", []), b_data.get("daily", []), regrets, top_n=3)

    def get_group_comparison(self) -> dict:
        timeline_a = self.output_dir / "timeline_a" / "results.json"
        timeline_b = self.output_dir / "timeline_b" / "results.json"

        if not timeline_a.exists() or not timeline_b.exists():
            return {"groups": [], "tier_a": [], "tier_b": []}

        a_data = json.loads(timeline_a.read_text(encoding="utf-8"))
        b_data = json.loads(timeline_b.read_text(encoding="utf-8"))

        return get_group_comparison(
            a_data.get("final", []),
            b_data.get("final", []),
            a_data.get("daily", []),
            b_data.get("daily", []),
        )

    def get_key_events(self, top_n: int = 20) -> dict:
        timeline_a = self.output_dir / "timeline_a" / "results.json"

        if not timeline_a.exists():
            return {"events": [], "total_count": 0, "event_type_counts": {}}

        a_data = json.loads(timeline_a.read_text(encoding="utf-8"))
        events = detect_key_events(a_data.get("daily", []))

        type_counts = {}
        for e in events:
            type_counts[e.event_type] = type_counts.get(e.event_type, 0) + 1

        return {
            "events": [e.to_dict() for e in events[:top_n]],
            "total_count": len(events),
            "event_type_counts": type_counts,
        }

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
