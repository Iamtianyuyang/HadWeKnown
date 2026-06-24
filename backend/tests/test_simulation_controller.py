"""SimulationController 测试"""

import pytest
from backend.services.simulation_controller import SimulationController


class TestSimulationController:
    def test_initial_state(self):
        ctrl = SimulationController()
        assert ctrl.current_speed == "normal"
        assert ctrl.pause_flag is False
        assert ctrl.step_once_budget == 0

    def test_pause(self):
        ctrl = SimulationController()
        state = {"status": "running"}
        ctrl.set_state_ref(state)
        result = ctrl.pause()
        assert result["message"] == "已暂停"
        assert state["status"] == "paused"
        assert ctrl.pause_flag is True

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

    def test_delay_property(self):
        ctrl = SimulationController()
        assert ctrl.delay == 2.0
        ctrl.set_speed("fast")
        assert ctrl.delay == 0.5
        ctrl.set_speed("max")
        assert ctrl.delay == 0.0

    def test_step_once_no_task(self):
        ctrl = SimulationController()
        result = ctrl.step_once()
        assert "没有运行中" in result["message"]

    def test_stop_no_task(self):
        ctrl = SimulationController()
        state = {"status": "idle"}
        ctrl.set_state_ref(state)
        result = ctrl.stop()
        assert "没有运行中" in result["message"]

    def test_reset(self):
        ctrl = SimulationController()
        state = {"status": "running", "timeline": "B", "current_day": 50}
        ctrl.set_state_ref(state)
        result = ctrl.reset()
        assert result["message"] == "已重置"
        assert state["status"] == "idle"
        assert state["timeline"] == "A"
        assert state["current_day"] == 0
