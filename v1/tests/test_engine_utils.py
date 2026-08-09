"""引擎工具函数测试（_entertainment_activity / 快照回滚）。

从 backend/services/simulation_service.py 迁移：这些工具随统一引擎移至 v1。
"""

from __future__ import annotations

from v1.simulation.engine import (
    _entertainment_activity,
    _restore_agent_runtime,
    _snapshot_agent_runtime,
)


class TestEntertainmentActivity:
    def test_empty_inputs(self):
        assert _entertainment_activity("") == "未记录"
        assert _entertainment_activity(None) == "未记录"
        assert _entertainment_activity("   ") == "未记录"

    def test_categories(self):
        assert _entertainment_activity("上课玩手机被老师发现") == "课堂玩手机"
        assert _entertainment_activity("周末和朋友一起去爬山") == "旅游出行"
        assert _entertainment_activity("晚上打游戏到很晚") == "游戏娱乐"
        assert _entertainment_activity("刷短视频放松") == "视频娱乐"
        assert _entertainment_activity("去操场跑步") == "体育运动"
        assert _entertainment_activity("早点睡觉休息") == "休息恢复"
        assert _entertainment_activity("认真听老师讲课") == "课堂学习"
        assert _entertainment_activity("自习刷数学错题") == "自习复习"
        assert _entertainment_activity("专心背单词") == "学习复盘"


class TestSnapshotRestore:
    def test_snapshot_and_restore(self):
        class _FakeAgent:
            pass

        agent = _FakeAgent()
        agent.custom_data_pool = {"score": 1.0}
        agent.subject_manager = {"x": 1}
        agent.memory = {"m": 1}

        _restore_agent_runtime(
            agent,
            {"custom_data_pool": {"score": 99.0}, "subject_manager": {"y": 2}, "memory": {"z": 3}},
        )
        snap = _snapshot_agent_runtime(agent)
        assert snap["custom_data_pool"]["score"] == 99.0
        assert snap["subject_manager"]["y"] == 2
        assert snap["memory"]["z"] == 3

    def test_snapshot_is_deep_copy(self):
        class _FakeAgent:
            pass

        agent = _FakeAgent()
        agent.custom_data_pool = {"score": 1.0, "nested": {"a": 1}}
        agent.subject_manager = None
        agent.memory = None

        snap = _snapshot_agent_runtime(agent)
        snap["custom_data_pool"]["nested"]["a"] = 999
        assert agent.custom_data_pool["nested"]["a"] == 1  # 深拷贝隔离
