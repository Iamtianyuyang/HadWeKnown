"""SimulationService（backend/services/simulation_service.py）测试。

覆盖：日志、统计、摘要、热力图、关系、配置读写、运行参数解析、
辅助方法，以及 Timeline A/B 完整运行流程（使用 MockLLM，无网络依赖）。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
import yaml

from backend.services.simulation_service import RuntimeConfig, SimulationService


# === 日志 ===

class TestLogs:
    def test_push_and_get_logs(self, make_service):
        svc = make_service()
        svc._push_log("info", "hello world")
        result = svc.get_logs()
        assert len(result["logs"]) == 1
        entry = result["logs"][0]
        assert entry["message"] == "hello world"
        assert entry["level"] == "info"
        assert entry["seq"] == 1
        assert entry["timeline"] == "A"
        assert entry["day"] == 0
        assert result["latest_seq"] == 1

    def test_get_logs_since(self, make_service):
        svc = make_service()
        for i in range(5):
            svc._push_log("info", f"msg-{i}")
        result = svc.get_logs(since=2)
        assert [e["message"] for e in result["logs"]] == ["msg-2", "msg-3", "msg-4"]

    def test_get_logs_limit(self, make_service):
        svc = make_service()
        for i in range(10):
            svc._push_log("info", f"msg-{i}")
        result = svc.get_logs(limit=3)
        assert len(result["logs"]) == 3
        assert result["logs"][-1]["message"] == "msg-9"

    def test_get_logs_debug_filtered_by_default(self, make_service):
        svc = make_service()
        svc._push_log("debug", "debug msg")
        svc._push_log("info", "info msg")
        assert len(svc.get_logs()["logs"]) == 1
        assert len(svc.get_logs(include_debug=True)["logs"]) == 2

    def test_get_logs_since_reset_fallback(self, make_service):
        svc = make_service()
        svc._push_log("info", "first run")
        svc.log_seq = 0  # 模拟 reset
        svc.logs = []
        svc._push_log("info", "second run")
        result = svc.get_logs(since=50)  # 旧 since 大于新 seq
        assert len(result["logs"]) == 1
        assert result["logs"][0]["message"] == "second run"

    def test_logs_capped_at_1000(self, make_service):
        svc = make_service()
        for i in range(1100):
            svc._push_log("info", f"m-{i}")
        assert len(svc.logs) == 1000
        assert svc.logs[0]["message"] == "m-100"

    def test_compact_debug_log(self, make_service):
        svc = make_service()
        long_msg = "x" * 1000
        svc._push_log("debug", long_msg)
        entry = svc.logs[-1]
        assert len(entry["message"]) <= 360 + 20
        assert "截断" in entry["message"]

    def test_log_llm_counters(self, make_service):
        """llm_calls_total 来自 provider 的 call_count（替代旧日志解析统计）。"""
        svc = make_service()
        svc._push_log("info", "first log")
        assert svc.logs[-1]["llm_calls_total"] == 0
        assert svc.logs[-1]["llm_calls_delta"] == 0
        # 模拟 provider 产生调用后，后续日志应反映真实计数与增量
        class _FakeLLM:
            call_count = 5
        svc.llm = _FakeLLM()
        svc._push_log("info", "second log")
        assert svc.logs[-1]["llm_calls_total"] == 5
        assert svc.logs[-1]["llm_calls_delta"] == 5


class TestLLMStats:
    def test_llm_stats_basic(self, make_service):
        svc = make_service()
        stats = svc.get_llm_stats()
        assert stats["calls_total"] == 0
        assert stats["errors_total"] == 0
        assert stats["cache_hits_total"] == 0
        assert stats["avg_latency"] == 0.0

    def test_llm_stats_with_llm(self, make_service):
        svc = make_service()

        class FakeLLM:
            provider = "fake"
            call_count = 3

            def stats(self):
                return {"provider": "fake", "call_count": 3, "cache_hits": 1, "batch_count": 0, "avg_latency_seconds": 0.5, "circuit_breaker": {"state": "closed"}}

        svc.llm = FakeLLM()
        stats = svc.get_llm_stats()
        assert stats["provider"] == "fake"
        assert stats["call_count"] == 3
        assert stats["circuit_breaker"]["state"] == "closed"

    def test_llm_stats_with_rate_limiter(self, make_service):
        svc = make_service()

        class FakeLLM:
            provider = "fake"
            call_count = 1

            class rate_limiter:
                max_tokens = 20
                refill_rate = 5.0
                _tokens = 10.0

            def stats(self):
                return {}

        svc.llm = FakeLLM()
        stats = svc.get_llm_stats()
        assert stats["rate_limiter"]["max_tokens"] == 20
        assert stats["rate_limiter"]["current_tokens"] == 10.0


# === 辅助方法 ===

class TestHelpers:
    def test_filter_fields(self, make_service):
        svc = make_service()
        rows = [{"id": "a", "name": "n", "score": 1.0, "mood": 0.5}]
        assert svc._filter_fields(rows, None) == rows
        assert svc._filter_fields(rows, "") == rows
        assert svc._filter_fields(rows, "id, score") == [{"id": "a", "score": 1.0}]

    def test_entertainment_activity(self, make_service):
        svc = make_service()
        assert svc._entertainment_activity("") == "未记录"
        assert svc._entertainment_activity(None) == "未记录"
        assert svc._entertainment_activity("   ") == "未记录"
        assert svc._entertainment_activity("上课玩手机被老师发现") == "课堂玩手机"
        assert svc._entertainment_activity("周末和朋友一起去爬山") == "旅游出行"
        assert svc._entertainment_activity("晚上打游戏到很晚") == "游戏娱乐"
        assert svc._entertainment_activity("刷短视频放松") == "视频娱乐"
        assert svc._entertainment_activity("去操场跑步") == "体育运动"
        assert svc._entertainment_activity("早点睡觉休息") == "休息恢复"
        assert svc._entertainment_activity("认真听老师讲课") == "课堂学习"
        assert svc._entertainment_activity("自习刷数学错题") == "自习复习"
        assert svc._entertainment_activity("专心背单词") == "学习复盘"

    def test_gather_with_limit(self, make_service):
        svc = make_service()

        async def _make(v):
            return v

        coros = [_make(i) for i in range(10)]
        results = asyncio.run(svc._gather_with_limit(coros, 3))
        assert results == list(range(10))

    def test_gather_with_limit_one(self, make_service):
        svc = make_service()

        async def _make(v):
            return v * 2

        results = asyncio.run(svc._gather_with_limit([_make(1), _make(2)], 1))
        assert results == [2, 4]

    def test_resolve_llm_concurrency(self, make_service):
        svc = make_service()
        assert svc._resolve_llm_concurrency({"llm_request": {"max_concurrency": 8}}) == 8
        assert svc._resolve_llm_concurrency({}) == 1
        assert svc._resolve_llm_concurrency({"llm_request": {"max_concurrency": "bad"}}) == 1

    def test_resolve_llm_batch_config(self, make_service):
        svc = make_service()
        enable, size = svc._resolve_llm_batch_config({"llm_request": {"enable_batch_requests": True, "batch_size": 6}})
        assert enable is True
        assert size == 6
        enable, size = svc._resolve_llm_batch_config({})
        assert enable is False
        assert size == 4

    def test_snapshot_restore_agent_runtime(self, make_service):
        svc = make_service()
        agent = type("A", (), {"custom_data_pool": {"score": 1.0}, "subject_manager": {"x": 1}, "memory": {"m": 1}})()
        svc._restore_agent_runtime(agent, {"custom_data_pool": {"score": 99.0}, "subject_manager": {"y": 2}, "memory": {"z": 3}})
        snap = svc._snapshot_agent_runtime(agent)
        assert snap["custom_data_pool"]["score"] == 99.0
        assert snap["subject_manager"]["y"] == 2

    def test_resolve_runtime_defaults(self, make_service):
        svc = make_service()
        runtime = svc._resolve_runtime(None, None, None)
        assert isinstance(runtime, RuntimeConfig)
        assert runtime.start_day == 0
        assert runtime.end_day == 10
        assert runtime.rewind_day == 3
        assert runtime.start_date == "2024-08-01"
        assert runtime.request_interval_seconds == 0.0
        assert runtime.rng_seed == 42

    def test_resolve_runtime_overrides(self, make_service):
        svc = make_service()
        runtime = svc._resolve_runtime(2, 20, 5, start_date="2025-01-01", rng_seed=7)
        assert runtime.start_day == 2
        assert runtime.end_day == 20
        assert runtime.rewind_day == 5
        assert runtime.start_date == "2025-01-01"
        assert runtime.rng_seed == 7

    def test_load_agents(self, make_service, minimal_agent):
        svc = make_service()
        agents = svc.load_agents(svc.config_dir / "agents")
        assert len(agents) == 1
        assert agents[0]["id"] == minimal_agent["id"]
        assert agents[0]["data_pool"]["score"] == 500.0

    def test_load_agents_sorted_by_filename(self, make_service):
        svc = make_service(agents=[
            {"id": "b", "name": "B", "profile": {}, "data_pool": {"score": 1.0}},
            {"id": "a", "name": "A", "profile": {}, "data_pool": {"score": 1.0}},
        ])
        agents = svc.load_agents(svc.config_dir / "agents")
        # load_agents 按文件名排序（agent_000_b.yaml < agent_001_a.yaml）
        assert [a["id"] for a in agents] == ["b", "a"]


# === 数据读取与计算 ===

class TestDataAccess:
    def test_list_agent_roster(self, make_service):
        svc = make_service()
        rows = svc.list_agent_roster()
        assert len(rows) == 1
        row = rows[0]
        assert row["id"] == "agent_001"
        assert row["score"] == 500.0
        assert row["day"] == 0
        assert row["last_decision"] == "尚未开始模拟"
        assert row["entertainment_activity"] == "未开始"
        assert row["subject_scores"]["数学"]["max_score"] is not None
        assert row["subject_scores"]["数学"]["is_weak"] is False

    def test_list_agent_states_fallback_roster(self, make_service):
        svc = make_service()
        states = svc.list_agent_states()
        assert len(states) == 1
        assert states[0]["id"] == "agent_001"

    def test_list_agent_states_prefers_latest_update(self, make_service):
        svc = make_service()
        svc.latest_day_update = {"agents": [{"id": "updated", "name": "新状态"}]}
        assert svc.list_agent_states()[0]["id"] == "updated"

    def test_list_agent_states_prefers_in_progress(self, make_service):
        svc = make_service()
        svc.latest_day_update = {"agents": [{"id": "latest"}]}
        svc.in_progress_day_update = {"agents": [{"id": "in_progress"}]}
        assert svc.list_agent_states()[0]["id"] == "in_progress"

    def test_get_agent_history_rows(self, make_service):
        svc = make_service()
        svc.results_store["A"]["agent_001"] = [
            {"day": 1, "agent_id": "agent_001", "name": "n", "score": 500.0, "mood": 0.6},
            {"day": 2, "agent_id": "agent_001", "name": "n", "score": 502.0, "mood": 0.7},
            {"day": 3, "agent_id": "agent_001", "name": "n", "score": 501.0, "mood": 0.5},
        ]
        rows = svc.get_agent_history_rows("agent_001", "A")
        assert len(rows) == 3

        rows = svc.get_agent_history_rows("agent_001", "A", metrics="score,mood")
        assert rows[0] == {"day": 1, "agent_id": "agent_001", "name": "n", "score": 500.0, "mood": 0.6}

        rows = svc.get_agent_history_rows("agent_001", "A", limit=2)
        assert [r["day"] for r in rows] == [2, 3]

        assert svc.get_agent_history_rows("nonexistent", "A") == []
        assert svc.get_agent_history_rows("agent_001", "B") == []

    def test_get_relationships_empty(self, make_service):
        svc = make_service(agents=[])
        assert svc.get_relationships() == {"students": [], "relationships": []}

    def test_get_relationships_from_roster(self, make_service):
        svc = make_service(agents=[
            {"id": "a1", "name": "甲", "profile": {}, "data_pool": {"score": 500.0, "mood": 0.6}},
            {"id": "a2", "name": "乙", "profile": {}, "data_pool": {"score": 560.0, "mood": 0.6}},
            {"id": "a3", "name": "丙", "profile": {}, "data_pool": {"score": 650.0, "mood": 0.6}},
        ])
        result = svc.get_relationships()
        assert len(result["students"]) == 3
        pairs = {(r["source_id"], r["target_id"]): r["type"] for r in result["relationships"]}
        assert len(pairs) == 3
        # 实现规则：score_diff < 50 → help，> 100 → compete，其余 → social
        assert pairs[("a1", "a2")] == "social"   # 差 60
        assert pairs[("a1", "a3")] == "compete"  # 差 150
        assert pairs[("a2", "a3")] == "social"   # 差 90

    def test_compute_day_summary_empty(self, make_service):
        svc = make_service()
        result = svc.compute_day_summary([], timeline="A", day=3)
        assert result["day"] == 3
        assert result["timeline"] == "A"
        assert result["avg_score"] == 0.0

    def test_compute_day_summary(self, make_service):
        svc = make_service()
        svc.day_events_index["A"] = [{"day": 5, "name": "月考"}]
        agents_data = [
            {"score": 500.0, "mood": 0.8, "anxiety_level": 0.3, "sleep_hours": 7.0, "study_hours": 8.0},
            {"score": 550.0, "mood": 0.4, "anxiety_level": 0.7, "sleep_hours": 5.5, "study_hours": 10.0},
            {"score": 480.0, "mood": 0.1, "anxiety_level": 0.9, "sleep_hours": 4.0, "study_hours": 6.0},
        ]
        result = svc.compute_day_summary(agents_data, timeline="A", day=5)
        assert result["day"] == 5
        assert result["avg_score"] == 510.0
        assert result["min_score"] == 480.0
        assert result["max_score"] == 550.0
        assert result["score_spread"] == 70.0
        assert result["anomaly_count"] == 1  # mood 0.1 < 0.3
        assert result["events"] == ["月考"]

    def test_compute_day_summary_cheating_anomaly(self, make_service):
        svc = make_service()
        agents_data = [
            {"score": 500.0, "mood": 0.9, "cheating_result": {"detected": True}},
        ]
        result = svc.compute_day_summary(agents_data, timeline="A", day=1)
        assert result["anomaly_count"] == 1

    def test_get_heatmap_data(self, make_service):
        svc = make_service()
        svc.results_store["A"]["agent_001"] = [
            {"day": 1, "name": "甲", "mood": 0.5, "score": 500.0},
            {"day": 2, "name": "甲", "mood": 0.6, "score": 502.0},
            {"day": 3, "name": "甲", "mood": 0.7, "score": 504.0},
        ]
        result = svc.get_heatmap_data(metric="mood", timeline="A", start_day=2)
        assert result["metric"] == "mood"
        assert result["start_day"] == 2
        assert result["end_day"] == 3
        assert len(result["agents"]) == 1
        agent = result["agents"][0]
        assert agent["days"] == [2, 3]
        assert agent["values"] == [0.6, 0.7]

        result = svc.get_heatmap_data(metric="mood", timeline="A", start_day=1, end_day=2)
        assert result["agents"][0]["days"] == [1, 2]

        empty = svc.get_heatmap_data(timeline="B")
        assert empty["agents"] == []

    def test_list_events(self, make_service):
        svc = make_service()
        svc.day_events_index = {"A": [{"day": 1, "name": "月考"}], "B": [{"day": 2, "name": "一模"}]}
        events = svc.list_events()
        assert len(events) == 2
        assert {e["name"] for e in events} == {"月考", "一模"}

    def test_teacher_interactions(self, make_service):
        svc = make_service()
        svc.teacher_interactions["A"] = [
            {"day": 1, "scope": "class", "target_agent_ids": [], "message": "大家加油"},
        ]
        assert len(svc.list_teacher_interactions("A")) == 1
        assert svc.list_teacher_interactions("B") == []
        assert svc.list_teacher_interactions("C") == []

    def test_create_teacher_interaction(self, make_service):
        svc = make_service()
        event = svc.create_teacher_interaction({
            "scope": "individual",
            "teacher_role": "班主任",
            "target_agent_ids": ["agent_001"],
            "message": "最近怎么样",
        })
        assert event["scope"] == "individual"
        assert event["teacher_role"] == "班主任"
        assert event["timeline"] == "A"
        assert event["day"] == 0
        assert event["source"] == "user_teacher"
        assert event["id"].startswith("ti_")
        assert svc.teacher_interactions["A"][0] == event


# === 配置读写 ===

class TestConfigIO:
    def test_get_public_config(self, make_service):
        svc = make_service()
        cfg = svc.get_public_config()
        assert set(cfg.keys()) == {"run", "llm_request", "score_model", "environment_tuning", "runtime"}
        assert cfg["run"]["start_day"] == 0
        assert cfg["run"]["end_day"] == 10
        assert cfg["run"]["rewind_day"] == 3
        assert cfg["llm_request"]["request_type"] == "mock"
        assert cfg["runtime"] is None

    def test_get_public_config_runtime(self, make_service):
        svc = make_service()
        svc.runtime = RuntimeConfig(0, 5, 2, "2024-08-01", 0.0, 1)
        cfg = svc.get_public_config()
        assert cfg["runtime"]["end_day"] == 5

    def test_save_run_config(self, make_service):
        svc = make_service()
        result = svc.save_run_config({"start_day": 1, "end_day": 20, "rewind_day": 5, "rng_seed": 9})
        assert result["message"].startswith("参数已保存")
        assert result["run"]["end_day"] == 20
        assert result["run"]["rng_seed"] == 9
        # 文件已写入
        raw = yaml.safe_load((svc.config_dir / "simulation.yaml").read_text(encoding="utf-8"))
        assert raw["run"]["end_day"] == 20

    def test_save_run_config_clamps(self, make_service):
        svc = make_service()
        result = svc.save_run_config({"start_day": 10, "end_day": 5, "rewind_day": 99})
        assert result["run"]["end_day"] == 10  # end >= start
        assert result["run"]["rewind_day"] == 10  # rewind >= start
        result2 = svc.save_run_config({"request_interval_seconds": -5})
        assert result2["run"]["request_interval_seconds"] == 0.0

    def test_save_run_config_llm_updates(self, make_service):
        svc = make_service()
        result = svc.save_run_config({"llm_request": {"temperature": 0.3, "model": "new-model"}})
        assert result["llm_request"]["temperature"] == 0.3
        assert result["llm_request"]["model"] == "new-model"
        # 未提供的字段保留
        assert result["llm_request"]["request_type"] == "mock"


# === 运行流程（MockLLM 全流程） ===

class TestRunFlow:
    @pytest.mark.asyncio
    async def test_launch_timeline_a_full_flow(self, make_service):
        svc = make_service()
        result = svc.launch_timeline_a(end_day=2, rewind_day=1, rng_seed=42)
        assert result["message"].startswith("Timeline A 已启动")
        assert svc.sim_state["status"] == "running"
        assert svc.task is not None
        await svc.task
        assert svc.sim_state["status"] == "done_a"
        # results_store 有 3 天数据
        assert len(svc.results_store["A"]["agent_001"]) == 3
        row = svc.results_store["A"]["agent_001"][0]
        assert row["day"] == 0
        assert row["name"] == "测试学生甲"
        assert "decision" in row
        assert row["score"] > 0
        # 回放数据
        assert svc.replay_days["A"] == [0, 1, 2]
        # 最新更新
        assert svc.latest_day_update is not None
        assert svc.latest_day_update["day"] == 2
        assert len(svc.latest_day_update["agents"]) == 1
        # 结果文件
        results_file = svc.output_dir / "timeline_a" / "results.json"
        assert results_file.exists()
        payload = json.loads(results_file.read_text(encoding="utf-8"))
        assert payload["timeline"] == "A"
        assert len(payload["final"]) == 1
        assert payload["final"][0]["agent_id"] == "agent_001"
        # 快照（rewind_day=1 时保存）
        assert svc.rewind_snapshot_path is not None
        assert svc.rewind_snapshot_path.exists()
        # 会话自动保存
        assert len(svc.list_sessions()) == 1

    @pytest.mark.asyncio
    async def test_full_ab_flow(self, make_service):
        svc = make_service()
        svc.launch_timeline_a(end_day=2, rewind_day=1, rng_seed=42)
        await svc.task
        assert svc.sim_state["status"] == "done_a"

        result_b = svc.launch_timeline_b()
        assert result_b["message"] == "记忆注入完成，Timeline B 已启动"
        assert svc.sim_state["timeline"] == "B"
        await svc.task
        assert svc.sim_state["status"] == "done"
        # regrets 文件
        assert (svc.output_dir / "regrets.json").exists()
        # B 线结果
        assert svc.replay_days["B"] == [1, 2]
        assert (svc.output_dir / "timeline_b" / "results.json").exists()
        # B 线 agent 获得未来记忆
        payload = json.loads((svc.output_dir / "timeline_b" / "results.json").read_text(encoding="utf-8"))
        assert payload["timeline"] == "B"
        # 会话（A 自动保存 + 完整流程自动保存）
        assert len(svc.list_sessions()) >= 2

    @pytest.mark.asyncio
    async def test_launch_b_without_a(self, make_service):
        svc = make_service()
        result = svc.launch_timeline_b()
        assert result["message"] == "请先运行 Timeline A"

    @pytest.mark.asyncio
    async def test_launch_timeline_a_rejects_running(self, make_service):
        svc = make_service()
        svc.launch_timeline_a(end_day=1)
        result = svc.launch_timeline_a(end_day=1)
        assert result["message"] == "已有模拟在运行"
        # 清理
        svc.controller.stop()
        try:
            await svc.task
        except asyncio.CancelledError:
            pass
        assert svc.sim_state["status"] == "stopped"

    @pytest.mark.asyncio
    async def test_stop_flow(self, make_service):
        svc = make_service()
        # 无任务时 stop
        assert svc.stop()["message"] == "当前没有运行中的模拟"
        # 启动后停止
        svc.launch_timeline_a(end_day=5)
        result = svc.stop()
        assert result["message"] == "已停止当前模拟"
        try:
            await svc.task
        except asyncio.CancelledError:
            pass
        assert svc.sim_state["status"] == "stopped"

    @pytest.mark.asyncio
    async def test_stop_twice(self, make_service):
        svc = make_service()
        svc.launch_timeline_a(end_day=2)
        assert svc.stop()["message"] == "已停止当前模拟"
        # 等待取消处理完成
        try:
            await svc.task
        except asyncio.CancelledError:
            pass
        # 任务结束后再次 stop
        assert svc.stop()["message"] == "当前没有运行中的模拟"

    def test_reset(self, make_service):
        svc = make_service()
        svc.latest_day_update = {"day": 1}
        svc.day_events_index = {"A": [{"day": 1}]}
        svc.teacher_interactions = {"A": [{"x": 1}]}
        result = svc.reset()
        assert result["message"] == "已重置"
        assert svc.sim_state["status"] == "idle"
        assert svc.sim_state["timeline"] == "A"
        assert svc.sim_state["current_day"] == 0
        assert svc.latest_day_update is None
        assert svc.day_events_index == {"A": [], "B": []}
        assert svc.teacher_interactions == {"A": [], "B": []}

    def test_pause_resume(self, make_service):
        svc = make_service()
        assert svc.pause()["message"] == "已暂停"
        assert svc.sim_state["status"] == "paused"
        assert svc.resume()["message"] == "已恢复"
        assert svc.sim_state["status"] == "running"

    def test_set_speed(self, make_service):
        svc = make_service()
        assert svc.set_speed("fast")["message"] == "速度已切换为 fast"
        assert svc.current_speed == "fast"
        assert "非法" in svc.set_speed("turbo")["message"]

    @pytest.mark.asyncio
    async def test_save_manual_snapshot_no_agents(self, make_service):
        svc = make_service(agents=[])
        result = await svc.save_manual_snapshot("tag1")
        assert result["message"] == "当前没有可保存的 Agent 状态"

    @pytest.mark.asyncio
    async def test_save_manual_snapshot_with_agents(self, make_service):
        svc = make_service()
        svc.launch_timeline_a(end_day=1, rng_seed=1)
        await svc.task
        result = await svc.save_manual_snapshot("manual_tag")
        assert result["message"].startswith("快照已保存")
        assert (svc.output_dir / "snapshots").exists()

    def test_get_replay_day_and_list(self, make_service):
        svc = make_service()
        assert svc.list_replay_days("A") == []
        assert svc.get_replay_day("A", 1) is None

    @pytest.mark.asyncio
    async def test_replay_day_payload(self, make_service):
        svc = make_service()
        svc.launch_timeline_a(end_day=1, rng_seed=3)
        await svc.task
        days = svc.list_replay_days("A")
        assert days == [0, 1]
        payload = svc.get_replay_day("A", 1)
        assert payload is not None
        assert payload["day"] == 1
        assert payload["timeline"] == "A"
        assert "agents" in payload
        assert "summary" in payload
        assert payload["summary"]["agents_count"] == 1
        assert payload["agents"][0]["id"] == "agent_001"
