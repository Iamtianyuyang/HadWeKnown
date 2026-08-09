from __future__ import annotations

import asyncio
from typing import Any


class SimulationController:
    """仿真控制器。

    职责：管理仿真运行状态（pause/resume/stop/reset/speed）。
    从 SimulationService 中提取。
    """

    SPEED_DELAY = {"normal": 2.0, "fast": 0.5, "max": 0.05}

    def __init__(self) -> None:
        self.current_speed = "normal"
        self.pause_flag = False
        self.step_once_budget = 0
        self.stop_requested = False
        self.task: asyncio.Task | None = None
        self._state: dict[str, Any] = {}
        self._log_callback: Any = None

    def set_state_ref(self, state: dict[str, Any]) -> None:
        self._state = state

    def set_log_callback(self, callback) -> None:
        self._log_callback = callback

    def _log(self, level: str, message: str, **kwargs) -> None:
        if self._log_callback:
            self._log_callback(level, message, **kwargs)

    def pause(self) -> dict[str, str]:
        self.pause_flag = True
        self.step_once_budget = 0
        self._state["status"] = "paused"
        self._log("warn", "模拟已暂停")
        return {"message": "已暂停"}

    def resume(self) -> dict[str, str]:
        if self.task and self.task.done():
            self._log("info", "模拟已完成，无需恢复")
            return {"message": "模拟已完成，无需恢复"}
        self.pause_flag = False
        self.step_once_budget = 0
        self._state["status"] = "running"
        self._log("info", "模拟已恢复")
        return {"message": "已恢复"}

    def step_once(self) -> dict[str, str]:
        if not self.task or self.task.done():
            return {"message": "当前没有运行中的模拟，无法单步"}
        if self._state.get("status") != "paused":
            return {"message": "请先暂停后再单步"}
        self.pause_flag = True
        self.step_once_budget = 1
        self._state["status"] = "running"
        self._log("info", "收到单步请求，准备推进一天")
        return {"message": "单步执行已触发"}

    def stop(self) -> dict[str, str]:
        from v1.simulation.llm import clear_log_context
        if self.task and not self.task.done():
            self.pause_flag = False
            self.step_once_budget = 0
            self.stop_requested = True
            self.task.cancel()
            self._state["status"] = "stopped"
            self._log("warn", "模拟已停止", day=self._state.get("current_day"))
            clear_log_context()
            return {"message": "已停止当前模拟"}
        if self._state.get("status") == "paused":
            self.pause_flag = False
            self.step_once_budget = 0
            self._state["status"] = "stopped"
            self._log("warn", "模拟已停止", day=self._state.get("current_day"))
            clear_log_context()
            return {"message": "已停止当前模拟"}
        clear_log_context()
        return {"message": "当前没有运行中的模拟"}

    def reset(self, extra_reset=None) -> dict[str, str]:
        from v1.simulation.llm import clear_log_context
        self.pause_flag = False
        self.step_once_budget = 0
        self.stop_requested = False
        self._state.update({"status": "idle", "timeline": "A", "current_day": 0})
        if extra_reset:
            extra_reset()
        clear_log_context()
        self._log("info", "状态已重置")
        return {"message": "已重置"}

    def set_speed(self, speed: str) -> dict[str, str]:
        if speed not in self.SPEED_DELAY:
            return {"message": f"非法速度: {speed}"}
        self.current_speed = speed
        return {"message": f"速度已切换为 {speed}"}

    @property
    def delay(self) -> float:
        return self.SPEED_DELAY.get(self.current_speed, 2.0)
