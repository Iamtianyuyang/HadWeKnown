"""API 集成测试：/scenarios 路由 + WebSocket 端点 + ConnectionManager。"""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import WebSocket

from backend.ws.manager import ConnectionManager


class TestScenariosTemplates:
    def test_list_templates(self, api_client):
        client, _ = api_client
        resp = client.get("/scenarios/templates")
        assert resp.status_code == 200
        templates = resp.json()
        assert isinstance(templates, list)
        assert len(templates) >= 1
        template = templates[0]
        assert "id" in template
        assert "name" in template
        assert "description" in template

    def test_get_template_detail(self, api_client):
        client, _ = api_client
        templates = client.get("/scenarios/templates").json()
        template_id = templates[0]["id"]
        resp = client.get(f"/scenarios/templates/{template_id}")
        assert resp.status_code == 200
        detail = resp.json()
        assert detail["id"] == template_id
        assert "agent_profiles" in detail
        assert "environment" in detail
        assert "prompt_template" in detail
        assert "default_params" in detail

    def test_get_template_404(self, api_client):
        client, _ = api_client
        resp = client.get("/scenarios/templates/nonexistent")
        assert resp.status_code == 404
        assert "not found" in resp.json()["detail"]


class TestScenariosGenerate:
    def test_generate_requires_llm(self, api_client):
        client, _ = api_client
        resp = client.post("/scenarios/generate", json={"description": "测试场景"})
        assert resp.status_code == 400
        assert "LLM not configured" in resp.json()["detail"]

    def test_generate_agents_404(self, api_client):
        client, _ = api_client
        resp = client.post(
            "/scenarios/generate/agents",
            json={"template_id": "nonexistent", "count": 3},
        )
        assert resp.status_code == 404

    def test_generate_events_404(self, api_client):
        client, _ = api_client
        resp = client.post(
            "/scenarios/generate/events",
            json={"template_id": "nonexistent", "count": 5},
        )
        assert resp.status_code == 404

    def test_generate_agents_without_llm(self, api_client):
        client, _ = api_client
        templates = client.get("/scenarios/templates").json()
        template_id = templates[0]["id"]
        resp = client.post(
            "/scenarios/generate/agents",
            json={"template_id": template_id, "count": 2},
        )
        assert resp.status_code == 400
        assert "LLM not configured" in resp.json()["detail"]


class TestWebSocket:
    def test_ws_connect_and_receive(self, api_client):
        """WebSocket 连接、接收消息、断开。"""
        client, _ = api_client
        with client.websocket_connect("/ws/simulation") as ws:
            ws.send_text("ping")
            # 服务端循环 receive_text，客户端可继续交互
            ws.send_text("hello")

    def test_ws_disconnect_removes_from_manager(self, api_client):
        client, svc = api_client
        from backend.ws.manager import manager

        before = len(manager.active)
        with client.websocket_connect("/ws/simulation") as ws:
            ws.send_text("x")
            assert len(manager.active) == before + 1
        assert len(manager.active) == before


class TestConnectionManager:
    @pytest.mark.asyncio
    async def test_broadcast_to_connected(self):
        manager = ConnectionManager()

        received = []

        class FakeWS:
            def __init__(self):
                self.accepted = False
                self.messages = []

            async def accept(self):
                self.accepted = True

            async def send_text(self, message):
                received.append(json.loads(message))

        ws = FakeWS()
        await manager.connect(ws)
        assert ws.accepted is True
        assert manager.active == [ws]

        await manager.broadcast({"day": 1})
        assert received == [{"day": 1}]

    @pytest.mark.asyncio
    async def test_broadcast_removes_stale(self):
        manager = ConnectionManager()

        class BrokenWS:
            async def accept(self):
                pass

            async def send_text(self, message):
                raise RuntimeError("connection lost")

        ws = BrokenWS()
        await manager.connect(ws)
        assert len(manager.active) == 1
        await manager.broadcast({"x": 1})
        assert manager.active == []  # 已移除

    @pytest.mark.asyncio
    async def test_broadcast_empty(self):
        manager = ConnectionManager()
        await manager.broadcast({"x": 1})  # 不应抛错

    @pytest.mark.asyncio
    async def test_disconnect(self):
        manager = ConnectionManager()

        class FakeWS:
            async def accept(self):
                pass

            async def send_text(self, message):
                pass

        ws = FakeWS()
        await manager.connect(ws)
        manager.disconnect(ws)
        assert manager.active == []
        manager.disconnect(ws)  # 幂等

    @pytest.mark.asyncio
    async def test_multiple_clients(self):
        manager = ConnectionManager()

        class FakeWS:
            def __init__(self):
                self.messages = []

            async def accept(self):
                pass

            async def send_text(self, message):
                self.messages.append(json.loads(message))

        ws1, ws2 = FakeWS(), FakeWS()
        await manager.connect(ws1)
        await manager.connect(ws2)
        await manager.broadcast({"day": 2})
        assert ws1.messages == [{"day": 2}]
        assert ws2.messages == [{"day": 2}]
