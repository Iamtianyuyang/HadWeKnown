"""API 集成测试：/simulation 路由 + 健康检查。"""

from __future__ import annotations

import pytest


class TestHealth:
    def test_health(self, api_client):
        client, _ = api_client
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["service"] == "had-we-known-backend"

    def test_ws_hint(self, api_client):
        client, _ = api_client
        resp = client.get("/ws/simulation")
        assert resp.status_code == 200
        assert resp.json()["ok"] is False


class TestSimulationStatus:
    def test_initial_status(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "idle"
        assert data["timeline"] == "A"
        assert data["current_day"] == 0
        assert data["total_days"] == 365
        assert data["total_agents"] == 0

    def test_logs_endpoint(self, api_client):
        client, svc = api_client
        svc._push_log("info", "test log")
        resp = client.get("/simulation/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["logs"]) == 1
        assert data["logs"][0]["message"] == "test log"
        assert data["latest_seq"] == 1

    def test_logs_with_params(self, api_client):
        client, svc = api_client
        for i in range(5):
            svc._push_log("info", f"m{i}")
        resp = client.get("/simulation/logs", params={"since": 2, "limit": 2})
        data = resp.json()
        # 实现语义：since 过滤后保留尾部 limit 条
        assert [e["message"] for e in data["logs"]] == ["m3", "m4"]

    def test_llm_stats(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/llm-stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["calls_total"] == 0

    def test_day_summary_empty(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/day-summary")
        assert resp.status_code == 200
        data = resp.json()
        assert data["day"] == 0
        assert data["timeline"] == "A"

    def test_day_summary_with_update(self, api_client):
        client, svc = api_client
        svc.latest_day_update = {
            "day": 5,
            "timeline": "A",
            "day_summary": {"day": 5, "timeline": "A", "avg_score": 520.0},
            "agents": [],
        }
        resp = client.get("/simulation/day-summary")
        assert resp.json()["avg_score"] == 520.0

    def test_day_summary_computed(self, api_client):
        client, svc = api_client
        svc.latest_day_update = {
            "day": 3,
            "timeline": "A",
            "agents": [
                {"score": 500.0, "mood": 0.6, "anxiety_level": 0.4, "sleep_hours": 7.0, "study_hours": 8.0},
            ],
        }
        resp = client.get("/simulation/day-summary")
        data = resp.json()
        assert data["day"] == 3
        assert data["avg_score"] == 500.0

    def test_heatmap_data(self, api_client):
        client, svc = api_client
        svc.results_store["A"]["agent_001"] = [
            {"day": 1, "name": "甲", "mood": 0.5},
            {"day": 2, "name": "甲", "mood": 0.6},
        ]
        resp = client.get("/simulation/heatmap-data", params={"metric": "mood"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["metric"] == "mood"
        assert len(data["agents"]) == 1

    def test_heatmap_data_invalid_timeline(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/heatmap-data", params={"timeline": "C"})
        assert resp.status_code == 400
        assert "timeline must be A or B" in resp.json()["detail"]

    def test_events_endpoint(self, api_client):
        client, svc = api_client
        svc.day_events_index = {"A": [{"day": 1, "name": "月考"}], "B": []}
        resp = client.get("/simulation/events")
        assert resp.status_code == 200
        assert len(resp.json()["events"]) == 1

    def test_get_config(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/config")
        assert resp.status_code == 200
        data = resp.json()
        assert data["llm_request"]["request_type"] == "mock"
        assert data["run"]["end_day"] == 10

    def test_save_config(self, api_client):
        client, _ = api_client
        resp = client.post("/simulation/config", json={"start_day": 2, "end_day": 30})
        assert resp.status_code == 200
        data = resp.json()
        assert data["run"]["start_day"] == 2
        assert data["run"]["end_day"] == 30
        # 验证已写入
        resp2 = client.get("/simulation/config")
        assert resp2.json()["run"]["end_day"] == 30

    def test_pause_resume_stop_reset(self, api_client):
        client, svc = api_client
        assert client.post("/simulation/pause").json()["message"] == "已暂停"
        assert svc.sim_state["status"] == "paused"
        assert client.post("/simulation/resume").json()["message"] == "已恢复"
        assert svc.sim_state["status"] == "running"
        assert client.post("/simulation/stop").json()["message"] == "当前没有运行中的模拟"
        assert client.post("/simulation/reset").json()["message"] == "已重置"
        assert svc.sim_state["status"] == "idle"

    def test_step_once(self, api_client):
        """暂停状态下单步推进一天。"""
        client, svc = api_client
        # 未运行时报错提示
        resp = client.post("/simulation/step-once")
        assert "没有运行中" in resp.json()["message"]
        # 启动后暂停，再单步
        client.post("/simulation/start", json={"end_day": 5})
        client.post("/simulation/pause")
        assert svc.sim_state["status"] == "paused"
        resp = client.post("/simulation/step-once")
        assert resp.status_code == 200
        assert resp.json()["message"] == "单步执行已触发"
        # 清理：停止模拟
        client.post("/simulation/resume")
        client.post("/simulation/stop")

    def test_set_speed(self, api_client):
        client, _ = api_client
        assert client.post("/simulation/speed", json={"speed": "fast"}).json()["message"] == "速度已切换为 fast"
        resp = client.post("/simulation/speed", json={"speed": "turbo"})
        assert "非法" in resp.json()["message"]

    def test_start_simulation(self, api_client):
        """真实启动最小仿真（MockLLM，end_day=1）。"""
        import time

        client, svc = api_client
        resp = client.post(
            "/simulation/start",
            json={"start_day": 0, "end_day": 1, "rewind_day": 1, "rng_seed": 42},
        )
        assert resp.status_code == 200
        assert resp.json()["message"].startswith("Timeline A 已启动")
        # 轮询等待完成（task 运行在 TestClient 的 portal loop 中）
        for _ in range(200):
            if svc.sim_state["status"] != "running":
                break
            time.sleep(0.1)
        assert svc.sim_state["status"] == "done_a"
        status = client.get("/simulation/status").json()
        assert status["status"] == "done_a"
        assert status["total_agents"] == 1

    def test_start_while_running(self, api_client):
        client, svc = api_client
        client.post("/simulation/start", json={"end_day": 5})
        resp = client.post("/simulation/start", json={})
        assert resp.json()["message"] == "已有模拟在运行"
        client.post("/simulation/stop")
        assert svc.sim_state["status"] == "stopped"

    def test_rollback_before_a(self, api_client):
        client, _ = api_client
        resp = client.post("/simulation/rollback")
        assert resp.status_code == 200
        assert resp.json()["message"] == "请先运行 Timeline A"

    def test_snapshot_no_agents(self, api_client):
        client, _ = api_client
        resp = client.post("/simulation/snapshot", params={"tag": "manual"})
        assert resp.json()["message"] == "当前没有可保存的 Agent 状态"


class TestSessionsAPI:
    def test_sessions_crud(self, api_client):
        client, _ = api_client
        # 初始为空
        resp = client.get("/simulation/sessions")
        assert resp.status_code == 200
        assert resp.json()["sessions"] == []

        # 创建
        resp = client.post("/simulation/sessions", json={"name": "会话1", "description": "描述"})
        assert resp.status_code == 200
        session = resp.json()
        session_id = session["id"]
        assert session["name"] == "会话1"
        assert session["description"] == "描述"
        assert session["has_timeline_a"] is False

        # 列表
        sessions = client.get("/simulation/sessions").json()["sessions"]
        assert len(sessions) == 1

        # 详情
        resp = client.get(f"/simulation/sessions/{session_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == session_id

        # 404
        assert client.get("/simulation/sessions/nonexistent").status_code == 404

        # 删除
        resp = client.delete(f"/simulation/sessions/{session_id}")
        assert resp.status_code == 200
        assert resp.json()["message"] == "session deleted"
        assert client.get(f"/simulation/sessions/{session_id}").status_code == 404
        assert client.delete("/simulation/sessions/nonexistent").status_code == 404

    def test_save_current_and_load(self, api_client):
        import time

        client, svc = api_client
        # 跑完 A
        client.post("/simulation/start", json={"end_day": 1, "rng_seed": 1})
        for _ in range(200):
            if svc.sim_state["status"] != "running":
                break
            time.sleep(0.1)
        assert svc.sim_state["status"] == "done_a"
        # 保存到新会话
        resp = client.post("/simulation/sessions/save-current", json={"name": "存档"})
        assert resp.status_code == 200
        session = resp.json()
        assert session["has_timeline_a"] is True
        assert session["timeline_a_days"] == [0, 1]
        # 只复制本次运行产生的时间线：旧残留 timeline_b 不得进入会话
        assert session["has_timeline_b"] is False

        # 会话回放天数
        resp = client.get(f"/simulation/sessions/{session['id']}/replay/A/days")
        assert resp.json()["days"] == [0, 1]

        # 会话回放某天
        resp = client.get(f"/simulation/sessions/{session['id']}/replay/A/day/1")
        assert resp.status_code == 200
        assert resp.json()["day"] == 1

        # 非法 timeline
        resp = client.get(f"/simulation/sessions/{session['id']}/replay/C/days")
        assert resp.status_code == 400

        # 不存在的天 → 404
        resp = client.get(f"/simulation/sessions/{session['id']}/replay/A/day/99")
        assert resp.status_code == 404

        # 加载会话
        resp = client.post(f"/simulation/sessions/{session['id']}/load")
        assert resp.status_code == 200
        assert resp.json()["message"] == "session loaded"
        assert client.post("/simulation/sessions/nonexistent/load").status_code == 404

    def test_teacher_interactions(self, api_client):
        client, _ = api_client
        resp = client.get("/simulation/teacher-interactions")
        assert resp.status_code == 200
        assert resp.json()["events"] == []

        resp = client.post(
            "/simulation/teacher-interactions",
            json={
                "scope": "individual",
                "teacher_role": "班主任",
                "target_agent_ids": ["agent_001"],
                "message": "加油",
            },
        )
        assert resp.status_code == 200
        event = resp.json()["event"]
        assert event["teacher_role"] == "班主任"

        resp = client.get("/simulation/teacher-interactions", params={"timeline": "A"})
        assert len(resp.json()["events"]) == 1
