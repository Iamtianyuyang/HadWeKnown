from __future__ import annotations

import json
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """WebSocket 连接管理

    支持按时间线订阅过滤：客户端连接时可带 query 参数 ?timeline=A / B / all
    （默认 all）。广播时若消息携带 timeline 字段，仅投递给匹配的订阅者；
    无 timeline 字段的消息（如系统日志）广播给所有连接。
    """

    def __init__(self) -> None:
        self.active: list[WebSocket] = []
        self._subs: dict[WebSocket, str] = {}

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        params = getattr(ws, "query_params", None)
        timeline = (params.get("timeline") if params else None) or "all"
        timeline = timeline.upper()
        if timeline not in {"A", "B", "ALL"}:
            timeline = "ALL"
        self.active.append(ws)
        self._subs[ws] = timeline

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)
        self._subs.pop(ws, None)

    def _matches(self, ws: WebSocket, data: dict[str, Any]) -> bool:
        sub = self._subs.get(ws, "ALL")
        if sub == "ALL":
            return True
        msg_timeline = str(data.get("timeline", "")).upper()
        if not msg_timeline:
            return True
        return msg_timeline == sub

    async def broadcast(self, data: dict) -> None:
        message = json.dumps(data, ensure_ascii=False)
        stale: list[WebSocket] = []
        for ws in self.active:
            if not self._matches(ws, data):
                continue
            try:
                await ws.send_text(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


manager = ConnectionManager()
