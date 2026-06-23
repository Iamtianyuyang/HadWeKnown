"""事件总线 — 解耦服务间通信

用于：
- 仿真引擎 -> WebSocket 广播
- 仿真引擎 -> 日志记录
- 仿真引擎 -> 检查点保存
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Coroutine, Dict, List

logger = logging.getLogger(__name__)

# 事件处理器类型
EventHandler = Callable[[Any], Coroutine[Any, Any, None]]


class EventBus:
    """简单的异步事件总线

    使用方法:
        bus = EventBus()

        # 注册处理器
        async def on_day_complete(data):
            print(f"Day {data['day']} complete")
        bus.on("day_complete", on_day_complete)

        # 触发事件
        await bus.emit("day_complete", {"day": 1, "data": ...})
    """

    def __init__(self):
        self._handlers: Dict[str, List[EventHandler]] = {}

    def on(self, event: str, handler: EventHandler) -> None:
        """注册事件处理器

        Args:
            event: 事件名称
            handler: 异步处理函数
        """
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(handler)
        logger.debug(f"Registered handler for event '{event}': {handler.__name__}")

    def off(self, event: str, handler: EventHandler) -> None:
        """取消注册事件处理器"""
        if event in self._handlers:
            self._handlers[event] = [h for h in self._handlers[event] if h != handler]

    async def emit(self, event: str, data: Any = None) -> None:
        """触发事件

        所有注册的处理器会被依次调用。
        单个处理器失败不会阻止其他处理器执行。

        Args:
            event: 事件名称
            data: 事件数据
        """
        handlers = self._handlers.get(event, [])
        if not handlers:
            return

        for handler in handlers:
            try:
                await handler(data)
            except Exception as e:
                logger.error(f"Error in event handler '{handler.__name__}' for '{event}': {e}")

    def has_handlers(self, event: str) -> bool:
        """检查事件是否有处理器"""
        return len(self._handlers.get(event, [])) > 0

    def clear(self) -> None:
        """清除所有处理器"""
        self._handlers.clear()
