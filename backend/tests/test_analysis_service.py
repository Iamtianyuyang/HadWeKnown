"""AnalysisService（backend/services/analysis_service.py）测试。

使用 analysis_data_dir fixture（conftest）构造的 A/B 结果数据。
"""

from __future__ import annotations

import json

import pytest

from backend.services.analysis_service import AnalysisService


@pytest.fixture
def svc(analysis_data_dir):
    return AnalysisService(analysis_data_dir)


class TestAnalysisService:
    def test_generate_comparison(self, svc):
        result = svc.generate_comparison()
        assert "agents" in result
        assert "summary" in result
        # 两个 agent 都有对比
        agent_ids = {a["agent_id"] for a in result["agents"]}
        assert agent_ids == {"agent_001", "agent_002"}
        # agent_001 在 B 线提升了成绩
        a1 = next(a for a in result["agents"] if a["agent_id"] == "agent_001")
        assert a1["score_b"] > a1["score_a"]
        assert a1["score_delta"] > 0
        assert a1["paradox_case"] is False
        assert a1["university_tier_a"] != a1["university_tier_b"]
        assert "decision_change" in a1
        assert "improvement_label" in a1
        assert "mood_average_delta" in a1

    def test_generate_comparison_missing_files(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        result = empty.generate_comparison()
        assert result == {"summary": {}, "agents": []}

    def test_get_causal_chains(self, svc):
        result = svc.get_causal_chains(top_n=5)
        assert "summary" in result
        assert "chains" in result
        assert "methodology" in result
        assert result["summary"]["total_agents"] == 2
        assert len(result["chains"]) >= 1
        chain = result["chains"][0]
        assert set(chain.keys()) >= {
            "agent_id", "turning_point_day", "trigger_event", "decision_change",
            "state_before", "state_after", "outcome_delta", "confidence", "narrative",
        }
        assert "is_paradox" in chain

    def test_get_causal_chains_missing(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        result = empty.get_causal_chains()
        assert result["chains"] == []
        assert result["summary"]["total_agents"] == 0

    def test_export_markdown(self, svc):
        content = svc.export_report(format="markdown")
        assert isinstance(content, str)
        assert "agent_001" in content or "学生" in content or "对比" in content

    def test_export_json(self, svc):
        data = svc.export_report(format="json")
        assert isinstance(data, dict)
        assert set(data.keys()) == {"metadata", "summary", "agents", "causal_chains", "methodology"}
        assert len(data["agents"]) == 2
        assert len(data["causal_chains"]) >= 1

    def test_export_missing_files(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        data = empty.export_report(format="json")
        assert data["summary"] == {}
        assert data["agents"] == []
        assert data["causal_chains"] == []

    def test_get_group_comparison(self, svc):
        result = svc.get_group_comparison()
        assert set(result.keys()) == {"groups", "tier_a", "tier_b"}
        assert len(result["groups"]) >= 1
        assert len(result["tier_a"]) >= 1

    def test_get_group_comparison_missing(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        assert empty.get_group_comparison() == {"groups": [], "tier_a": [], "tier_b": []}

    def test_get_key_events(self, svc):
        result = svc.get_key_events(top_n=10)
        assert "events" in result
        assert "total_count" in result
        assert "event_type_counts" in result
        assert result["total_count"] >= 1
        event = result["events"][0]
        assert set(event.keys()) == {
            "agent_id", "agent_name", "day", "event_type", "severity",
            "description", "metric_before", "metric_after",
        }
        assert event["event_type"] == "score_drop"
        assert event["day"] == 3

    def test_get_key_events_missing(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        assert empty.get_key_events() == {"events": [], "total_count": 0, "event_type_counts": {}}

    def test_get_sankey_data(self, svc):
        result = svc.get_sankey_data()
        assert "flows" in result
        assert "tier_counts" in result
        assert len(result["flows"]) == 2
        flow = result["flows"][0]
        assert set(flow.keys()) == {
            "agent_id", "name", "tier_a", "tier_b", "score_a", "score_b",
            "direction", "is_paradox",
        }
        assert flow["direction"] in {"up", "down", "same"}

    def test_get_agent_timeline(self, svc):
        result = svc.get_agent_timeline("agent_001")
        assert set(result.keys()) == {"timeline_a", "timeline_b"}
        assert len(result["timeline_a"]) == 4
        assert len(result["timeline_b"]) == 2
        row = result["timeline_a"][0]
        assert set(row.keys()) >= {
            "day", "score", "exam_score", "mood", "score_delta", "anxiety_level",
            "sleep_hours", "study_hours", "decision", "future_memory",
            "had_future_memory", "entertainment_activity", "exam_label", "subject_scores",
        }

    def test_get_agent_timeline_unknown_agent(self, svc):
        result = svc.get_agent_timeline("nonexistent")
        assert result["timeline_a"] == []
        assert result["timeline_b"] == []

    def test_get_agent_timeline_missing(self, tmp_path):
        empty = AnalysisService(tmp_path / "no_output")
        result = empty.get_agent_timeline("a1")
        assert result["timeline_a"] == []
        assert result["timeline_b"] == []

    def test_export_writes_no_files(self, svc, analysis_data_dir):
        """导出不应修改输出目录中的原始结果文件。"""
        before_a = (analysis_data_dir / "timeline_a" / "results.json").read_bytes()
        svc.export_report(format="json")
        svc.export_report(format="markdown")
        after_a = (analysis_data_dir / "timeline_a" / "results.json").read_bytes()
        assert before_a == after_a
