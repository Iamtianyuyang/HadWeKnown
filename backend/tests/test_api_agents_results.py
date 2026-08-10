"""API 集成测试：/agents 与 /results 路由。"""

from __future__ import annotations

import pytest


class TestAgentsAPI:
    def test_list_agents_empty(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/")
        assert resp.status_code == 200
        assert len(resp.json()) == 1  # roster 兜底，1 个 agent

    def test_list_agents_fields_filter(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/", params={"fields": "id,name"})
        assert resp.status_code == 200
        for agent in resp.json():
            assert set(agent.keys()) == {"id", "name"}

    def test_roster(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/roster")
        assert resp.status_code == 200
        agents = resp.json()
        assert len(agents) == 1
        assert agents[0]["id"] == "agent_001"
        assert agents[0]["score"] == 500.0
        assert agents[0]["last_decision"] == "尚未开始模拟"

    def test_relationships(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/relationships")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["students"]) == 1
        assert data["relationships"] == []

    def test_get_agent_not_found(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/nonexistent")
        assert resp.status_code == 404

    def test_list_agents_timeline_param(self, api_client):
        """list_agents 支持 ?timeline=A|B（从 replay 恢复真实状态）。"""
        import json as _json

        client, svc = api_client
        svc.replay_days = {"A": [1], "B": []}
        replay_dir = svc.output_dir / "timeline_a" / "replay"
        replay_dir.mkdir(parents=True, exist_ok=True)
        (replay_dir / "day_001.json").write_text(
            _json.dumps({
                "timeline": "A", "day": 1,
                "live_update": {"day": 1, "timeline": "A", "agents": [
                    {"id": "agent_001", "name": "学生甲", "score": 500.0, "mood": 0.6},
                    {"id": "agent_002", "name": "学生乙", "score": 480.0, "mood": 0.5},
                ]},
            }, ensure_ascii=False), encoding="utf-8"
        )
        resp = client.get("/agents", params={"timeline": "A"})
        assert resp.status_code == 200
        assert len(resp.json()) == 2
        assert resp.json()[0]["name"] == "学生甲"
        # 无数据的线 -> 空列表
        resp = client.get("/agents", params={"timeline": "B"})
        assert resp.status_code == 200
        assert resp.json() == []
        # current 回退 roster
        resp = client.get("/agents")
        assert resp.status_code == 200

    def test_get_agent_timeline_param(self, api_client):
        """指定时间线读取 agent（从该线最后一天 replay live_update）。"""
        client, svc = api_client
        # 构造 A 线 replay 数据
        svc.results_store["A"]["agent_001"] = [{"day": 1, "agent_id": "agent_001", "name": "n", "score": 500.0}]
        svc.replay_days = {"A": [1], "B": []}
        import json as _json
        from pathlib import Path
        replay_dir = svc.output_dir / "timeline_a" / "replay"
        replay_dir.mkdir(parents=True, exist_ok=True)
        (replay_dir / "day_001.json").write_text(
            _json.dumps({
                "timeline": "A", "day": 1,
                "live_update": {"day": 1, "timeline": "A", "agents": [
                    {"id": "agent_001", "name": "学生甲", "score": 500.0, "mood": 0.6},
                ]},
            }, ensure_ascii=False), encoding="utf-8"
        )
        resp = client.get("/agents/agent_001", params={"timeline": "A"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "学生甲"
        # 无效时间线 -> 404
        resp = client.get("/agents/agent_001", params={"timeline": "Z"})
        assert resp.status_code == 404

    def test_get_agent_after_update(self, api_client):
        client, svc = api_client
        svc.latest_day_update = {
            "agents": [{"id": "a1", "name": "小明", "score": 500.0}],
        }
        resp = client.get("/agents/a1")
        assert resp.status_code == 200
        assert resp.json()["name"] == "小明"
        assert client.get("/agents/other").status_code == 404

    def test_get_agent_history(self, api_client):
        client, svc = api_client
        svc.results_store["A"]["agent_001"] = [
            {"day": 1, "agent_id": "agent_001", "name": "n", "score": 500.0, "mood": 0.6},
            {"day": 2, "agent_id": "agent_001", "name": "n", "score": 502.0, "mood": 0.7},
        ]
        resp = client.get("/agents/agent_001/history")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

        resp = client.get("/agents/agent_001/history", params={"metrics": "score"})
        assert resp.json()[0] == {"day": 1, "agent_id": "agent_001", "name": "n", "score": 500.0}

        resp = client.get("/agents/agent_001/history", params={"limit": 1})
        assert len(resp.json()) == 1

    def test_get_agent_history_invalid_timeline(self, api_client):
        client, _ = api_client
        resp = client.get("/agents/a1/history", params={"timeline": "C"})
        assert resp.status_code == 400


class TestResultsAPI:
    def test_compare_missing_data(self, api_client):
        client, _ = api_client
        resp = client.get("/results/compare")
        assert resp.status_code == 200
        assert resp.json() == {"summary": {}, "agents": []}

    def test_compare_with_data(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/compare")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["agents"]) == 2

    def test_sankey(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/compare/sankey")
        data = resp.json()
        assert "flows" in data
        assert "tier_counts" in data
        assert len(data["flows"]) == 2
        assert {f["direction"] for f in data["flows"]} <= {"up", "down", "same"}

    def test_causal_chains(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/causal-chains", params={"top_n": 5})
        assert resp.status_code == 200
        data = resp.json()
        assert data["summary"]["total_agents"] == 2
        assert len(data["chains"]) >= 1

    def test_export_markdown(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/export/markdown")
        assert resp.status_code == 200
        assert "text/markdown" in resp.headers["content-type"]
        assert "attachment" in resp.headers["content-disposition"]
        assert len(resp.text) > 0

    def test_export_json(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/export/json")
        assert resp.status_code == 200
        data = resp.json()
        assert "agents" in data
        assert "causal_chains" in data
        assert len(data["agents"]) == 2

    def test_group_stats(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/group-stats")
        assert resp.status_code == 200
        data = resp.json()
        assert set(data.keys()) == {"groups", "tier_a", "tier_b"}

    def test_key_events(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/key-events")
        assert resp.status_code == 200
        data = resp.json()
        assert "events" in data
        assert data["total_count"] >= 1

    def test_agent_timeline(self, api_client, analysis_data_dir, monkeypatch):
        from backend.routers import results as results_router
        from backend.services.analysis_service import AnalysisService

        client, _ = api_client
        monkeypatch.setattr(results_router, "analysis_service", AnalysisService(analysis_data_dir))
        resp = client.get("/results/agents/agent_001/timeline")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["timeline_a"]) == 4
        assert len(data["timeline_b"]) == 2

    def test_replay_days_endpoint(self, api_client):
        client, svc = api_client
        resp = client.get("/results/replay/A/days")
        assert resp.status_code == 200
        assert resp.json() == {"timeline": "A", "days": []}

    def test_replay_day_404(self, api_client):
        client, _ = api_client
        resp = client.get("/results/replay/A/day/1")
        assert resp.status_code == 404

    def test_replay_invalid_timeline(self, api_client):
        client, _ = api_client
        assert client.get("/results/replay/C/days").status_code == 400
        assert client.get("/results/replay/C/day/1").status_code == 400
