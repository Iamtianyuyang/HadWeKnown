import json
from pathlib import Path

from v1.analysis.compare import compare_timelines


def test_compare_uses_six_tiers_and_labels(tmp_path: Path):
    a = {
        "final": [
            {
                "agent_id": "agent_001",
                "name": "陈明",
                "score": 580,
                "avg_mood": 0.6,
                "decision_day_180": "A",
                "had_future_memory": False,
            }
        ]
    }
    b = {
        "final": [
            {
                "agent_id": "agent_001",
                "name": "陈明",
                "score": 615,
                "avg_mood": 0.7,
                "decision_day_180": "B",
                "had_future_memory": True,
            }
        ]
    }

    pa = tmp_path / "a.json"
    pb = tmp_path / "b.json"
    po = tmp_path / "o.json"
    pa.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    pb.write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")

    out = compare_timelines(pa, pb, po)
    row = out["agents"][0]

    assert row["university_tier_a"] == "B"
    assert row["university_tier_b"] == "A"
    assert row["improvement_label"] in {"明显改善", "严重改善"}
