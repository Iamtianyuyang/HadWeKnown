from __future__ import annotations

import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


class SessionService:
    """回放会话管理服务。

    职责：会话的创建、查询、保存、加载、删除。
    从 SimulationService 中提取，保持 API 不变。
    """

    def __init__(self, output_dir: Path, config_dir: Path) -> None:
        self.output_dir = output_dir
        self.config_dir = config_dir
        self._runtime_getter: Any = None
        self._replay_days_getter: Any = None

    def set_runtime_getter(self, getter) -> None:
        """注入获取 RuntimeConfig 的回调。"""
        self._runtime_getter = getter

    def set_replay_days_getter(self, getter) -> None:
        """注入获取 replay_days 的回调。"""
        self._replay_days_getter = getter

    def _get_sessions_dir(self) -> Path:
        sessions_dir = self.output_dir / "sessions"
        sessions_dir.mkdir(parents=True, exist_ok=True)
        return sessions_dir

    def _create_metadata(
        self,
        session_id: str,
        name: str,
        start_day: int,
        end_day: int,
        rewind_day: int,
        start_date: str,
        rng_seed: int | None,
    ) -> dict[str, Any]:
        now = datetime.utcnow().isoformat() + "Z"
        return {
            "id": session_id,
            "name": name,
            "created_at": now,
            "updated_at": now,
            "start_day": start_day,
            "end_day": end_day,
            "rewind_day": rewind_day,
            "start_date": start_date,
            "rng_seed": rng_seed,
            "has_timeline_a": False,
            "has_timeline_b": False,
            "timeline_a_days": [],
            "timeline_b_days": [],
            "description": "",
        }

    def _list_replay_days(self, timeline: str) -> list[int]:
        if self._replay_days_getter:
            return self._replay_days_getter(timeline)
        return []

    def create(self, name: str | None = None, description: str = "") -> dict[str, Any]:
        session_id = str(uuid.uuid4())[:8]
        session_name = name or f"session_{session_id}"

        runtime = self._runtime_getter() if self._runtime_getter else None
        if runtime is None:
            metadata = self._create_metadata(
                session_id=session_id, name=session_name,
                start_day=0, end_day=364, rewind_day=100,
                start_date="2024-08-01", rng_seed=42,
            )
        else:
            metadata = self._create_metadata(
                session_id=session_id, name=session_name,
                start_day=runtime.start_day, end_day=runtime.end_day,
                rewind_day=runtime.rewind_day, start_date=runtime.start_date,
                rng_seed=runtime.rng_seed,
            )

        metadata["description"] = description

        session_dir = self._get_sessions_dir() / session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        (session_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8",
        )

        return metadata

    def list_all(self) -> list[dict[str, Any]]:
        sessions_dir = self._get_sessions_dir()
        sessions = []
        if not sessions_dir.exists():
            return sessions
        for session_dir in sessions_dir.iterdir():
            if not session_dir.is_dir():
                continue
            metadata_path = session_dir / "metadata.json"
            if metadata_path.exists():
                try:
                    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                    sessions.append(metadata)
                except Exception:
                    pass
        sessions.sort(key=lambda s: s.get("created_at", ""), reverse=True)
        return sessions

    def get(self, session_id: str) -> dict[str, Any] | None:
        session_dir = self._get_sessions_dir() / session_id
        metadata_path = session_dir / "metadata.json"
        if not metadata_path.exists():
            return None
        try:
            return json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _update_metadata(self, session_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        metadata = self.get(session_id)
        if metadata is None:
            return None
        metadata.update(updates)
        metadata["updated_at"] = datetime.utcnow().isoformat() + "Z"
        session_dir = self._get_sessions_dir() / session_id
        (session_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        return metadata

    def save_current(
        self,
        session_id: str | None = None,
        name: str | None = None,
        timelines: list[str] | None = None,
    ) -> dict[str, Any]:
        """保存当前运行到会话。

        Args:
            timelines: 要保存的时间线（"a"/"b"）。None 时由调用方
                提供（service 默认传本次运行实际产生的时间线，
                避免旧残留目录被复制进新会话）。
        """
        if timelines is None:
            timelines = ["a", "b"]
        if session_id is None:
            metadata = self.create(name=name)
            session_id = metadata["id"]
        else:
            metadata = self.get(session_id)
            if metadata is None:
                metadata = self.create(name=name)
                session_id = metadata["id"]

        session_dir = self._get_sessions_dir() / session_id

        for timeline in timelines:
            src = self.output_dir / f"timeline_{timeline}"
            if src.exists():
                dst = session_dir / f"timeline_{timeline}"
                if dst.exists():
                    shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst)
                key = timeline.upper()
                metadata[f"has_timeline_{timeline}"] = True
                metadata[f"timeline_{timeline}_days"] = self._list_replay_days(key)

        for item_name in ("snapshots", "memory"):
            src = self.output_dir / item_name
            if src.exists():
                dst = session_dir / item_name
                if dst.exists():
                    shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst)

        for file_name in ("regrets.json", "comparison.json"):
            src = self.output_dir / file_name
            if src.exists():
                shutil.copy2(src, session_dir / file_name)

        config_src = self.config_dir / "simulation.yaml"
        if config_src.exists():
            shutil.copy2(config_src, session_dir / "simulation.yaml")

        metadata = self._update_metadata(session_id, {
            "has_timeline_a": metadata["has_timeline_a"],
            "has_timeline_b": metadata["has_timeline_b"],
            "timeline_a_days": metadata["timeline_a_days"],
            "timeline_b_days": metadata["timeline_b_days"],
        })

        return metadata if metadata else {}

    # 已知产物目录白名单：load 时只清理这些，避免误删未知目录
    KNOWN_OUTPUT_DIRS = frozenset({
        "timeline_a", "timeline_b", "snapshots", "replay", "sessions",
        "memory", "figures", "checkpoints",
    })

    def load(self, session_id: str) -> bool:
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return False

        for item in self.output_dir.iterdir():
            if item.is_file() and item.suffix in {".json", ".md", ".png", ".html"}:
                item.unlink()
            elif item.is_dir() and item.name in self.KNOWN_OUTPUT_DIRS and item.name != "sessions":
                shutil.rmtree(item, ignore_errors=True)

        for item in session_dir.iterdir():
            if item.name == "metadata.json":
                continue
            if item.is_dir():
                shutil.copytree(item, self.output_dir / item.name)
            else:
                shutil.copy2(item, self.output_dir / item.name)

        return True

    def delete(self, session_id: str) -> bool:
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return False
        shutil.rmtree(session_dir, ignore_errors=True)
        return True

    def get_replay_day(self, session_id: str, timeline: str, day: int) -> dict[str, Any] | None:
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return None
        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return None
        day_file = session_dir / f"timeline_{key.lower()}" / "replay" / f"day_{int(day):03d}.json"
        if not day_file.exists():
            return None
        return json.loads(day_file.read_text(encoding="utf-8"))

    def list_replay_days(self, session_id: str, timeline: str) -> list[int]:
        metadata = self.get(session_id)
        if metadata is None:
            return []
        key = str(timeline).upper()
        if key == "A":
            return metadata.get("timeline_a_days", [])
        elif key == "B":
            return metadata.get("timeline_b_days", [])
        return []
