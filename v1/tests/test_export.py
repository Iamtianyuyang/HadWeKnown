"""导出模块测试"""

import json
import pytest
from pathlib import Path
from v1.analysis.causal_chain import CausalChain
from v1.analysis.export import export_markdown, export_json


def _sample_comparison() -> dict:
    return {
        "summary": {"better": 5, "worse": 12, "equal": 3, "paradox_cases": 8, "total": 20},
        "agents": [
            {
                "agent_id": "a1",
                "name": "Alice",
                "score_a": 580,
                "score_b": 610,
                "score_delta": 30,
                "university_a": "B",
                "university_b": "A",
                "paradox_case": False,
                "subject_deltas": {"chinese": 5.0, "math": 10.0, "english": 3.0},
            },
            {
                "agent_id": "a2",
                "name": "Bob",
                "score_a": 550,
                "score_b": 530,
                "score_delta": -20,
                "university_a": "B",
                "university_b": "C",
                "paradox_case": True,
                "subject_deltas": {"chinese": -2.0, "math": -8.0, "english": -1.0},
            },
        ],
    }


def _sample_chains() -> list[CausalChain]:
    return [
        CausalChain(
            agent_id="a1",
            agent_name="Alice",
            turning_point_day=45,
            trigger_event="期中考试",
            decision_change="增加数学复习时间",
            state_before={"score": 550, "mood": 0.5},
            state_after={"score": 580, "mood": 0.7},
            outcome_delta=30.0,
            confidence=0.85,
            narrative="Alice在第45天出现关键转折。",
        ),
    ]


class TestExportMarkdown:
    def test_generates_valid_markdown(self, tmp_path):
        md = export_markdown(_sample_comparison(), _sample_chains(), tmp_path / "report.md")
        assert "# Had We Known 分析报告" in md
        assert "Alice" in md
        assert "因果链分析" in md
        assert "Z-score" in md

    def test_writes_file(self, tmp_path):
        path = tmp_path / "out.md"
        export_markdown(_sample_comparison(), _sample_chains(), path)
        assert path.exists()
        assert path.read_text(encoding="utf-8") != ""

    def test_empty_chains(self, tmp_path):
        md = export_markdown(_sample_comparison(), [], tmp_path / "report.md")
        assert "暂无因果链数据" in md

    def test_returns_string_without_path(self):
        md = export_markdown(_sample_comparison(), _sample_chains())
        assert isinstance(md, str)
        assert len(md) > 100


class TestExportJson:
    def test_generates_valid_json(self, tmp_path):
        payload = export_json(_sample_comparison(), _sample_chains(), tmp_path / "data.json")
        assert "metadata" in payload
        assert "summary" in payload
        assert "agents" in payload
        assert "causal_chains" in payload
        assert "methodology" in payload
        assert len(payload["causal_chains"]) == 1

    def test_writes_file(self, tmp_path):
        path = tmp_path / "out.json"
        export_json(_sample_comparison(), _sample_chains(), path)
        assert path.exists()
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "summary" in data

    def test_empty_chains(self):
        payload = export_json(_sample_comparison(), [])
        assert payload["causal_chains"] == []

    def test_chain_to_dict(self):
        payload = export_json(_sample_comparison(), _sample_chains())
        chain = payload["causal_chains"][0]
        assert chain["agent_id"] == "a1"
        assert chain["outcome_delta"] == 30.0
