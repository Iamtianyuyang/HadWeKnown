"""SimulationController 测试"""

import asyncio

import pytest
from backend.services.simulation_controller import SimulationController


class TestSimulationController:
    def test_initial_state(self):
        ctrl = SimulationController()
        assert ctrl.current_speed == "normal"
        assert ctrl.pause_flag is False
        assert ctrl.step_once_budget == 0
        assert ctrl.stop_requested is False
        assert ctrl.task is None

    def test_pause(self):
        ctrl = SimulationController()
        state = {"status": "running"}
        ctrl.set_state_ref(state)
        result = ctrl.pause()
        assert result["message"] == "已暂停"
        assert state["status"] == "paused"
        assert ctrl.pause_flag is True
        assert ctrl.step_once_budget == 0

    def test_resume(self):
        ctrl = SimulationController()
        state = {"status": "paused"}
        ctrl.set_state_ref(state)
        result = ctrl.resume()
        assert result["message"] == "已恢复"
        assert state["status"] == "running"
        assert ctrl.pause_flag is False

    def test_set_speed(self):
        ctrl = SimulationController()
        result = ctrl.set_speed("fast")
        assert "fast" in result["message"]
        assert ctrl.current_speed == "fast"

    def test_set_speed_invalid(self):
        ctrl = SimulationController()
        result = ctrl.set_speed("turbo")
        assert "非法" in result["message"]
        assert ctrl.current_speed == "normal"

    def test_delay_property(self):
        """速度档位对应真实的帧间延迟（normal 最慢，max 最快）。"""
        ctrl = SimulationController()
        assert ctrl.delay == 2.0
        ctrl.set_speed("fast")
        assert ctrl.delay == 0.5
        ctrl.set_speed("max")
        assert ctrl.delay == 0.05
        # 非法速度不改变 delay
        ctrl.set_speed("turbo")
        assert ctrl.delay == 0.05

    def test_step_once_no_task(self):
        ctrl = SimulationController()
        state = {"status": "idle"}
        ctrl.set_state_ref(state)
        result = ctrl.step_once()
        assert "没有运行中的模拟" in result["message"]

    @pytest.mark.asyncio
    async def test_step_once_not_paused(self):
        ctrl = SimulationController()
        state = {"status": "running"}
        ctrl.set_state_ref(state)

        async def _never():
            await asyncio.sleep(10)

        ctrl.task = asyncio.create_task(_never())
        result = ctrl.step_once()
        assert "请先暂停" in result["message"]
        ctrl.task.cancel()

    @pytest.mark.asyncio
    async def test_step_once_paused(self):
        ctrl = SimulationController()
        state = {"status": "paused"}
        ctrl.set_state_ref(state)

        async def _never():
            await asyncio.sleep(10)

        ctrl.task = asyncio.create_task(_never())
        result = ctrl.step_once()
        assert result["message"] == "单步执行已触发"
        assert ctrl.pause_flag is True
        assert ctrl.step_once_budget == 1
        assert state["status"] == "running"
        ctrl.task.cancel()

    def test_stop_no_task(self):
        ctrl = SimulationController()
        state = {"status": "idle"}
        ctrl.set_state_ref(state)
        result = ctrl.stop()
        assert "没有运行中的模拟" in result["message"]

    def test_stop_paused(self):
        ctrl = SimulationController()
        state = {"status": "paused", "current_day": 3}
        ctrl.set_state_ref(state)
        ctrl.pause()
        result = ctrl.stop()
        assert result["message"] == "已停止当前模拟"
        assert state["status"] == "stopped"
        assert ctrl.pause_flag is False

    def test_reset(self):
        ctrl = SimulationController()
        state = {"status": "running", "timeline": "B", "current_day": 50}
        ctrl.set_state_ref(state)
        result = ctrl.reset()
        assert result["message"] == "已重置"
        assert state["status"] == "idle"
        assert state["timeline"] == "A"
        assert state["current_day"] == 0
        assert ctrl.stop_requested is False
        assert ctrl.pause_flag is False

    def test_reset_with_extra_callback(self):
        ctrl = SimulationController()
        state = {"status": "running"}
        ctrl.set_state_ref(state)
        called = []

        def _extra():
            called.append(True)

        ctrl.reset(extra_reset=_extra)
        assert called == [True]

    def test_log_callback(self):
        ctrl = SimulationController()
        logs = []
        ctrl.set_log_callback(lambda level, message, **kw: logs.append((level, message)))
        state = {"status": "running"}
        ctrl.set_state_ref(state)
        ctrl.pause()
        assert logs == [("warn", "模拟已暂停")]
