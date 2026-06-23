"""会话服务 — 管理仿真会话的保存、加载、删除

从 simulation_service.py 拆分出来的会话管理逻辑。
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class SessionService:
    """会话管理服务

    会话目录结构:
        sessions/
        ├── {session_id}/
        │   ├── metadata.json
        │   ├── timeline_a/
        │   ├── timeline_b/
        │   └── snapshots/
        └── ...
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.sessions_dir = output_dir / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """列出所有会话"""
        sessions = []
        for path in sorted(self.sessions_dir.iterdir()):
            if path.is_dir():
                meta_path = path / "metadata.json"
                if meta_path.exists():
                    try:
                        meta = json.loads(meta_path.read_text(encoding="utf-8"))
                        meta["id"] = path.name
                        sessions.append(meta)
                    except Exception as e:
                        logger.error(f"Failed to read session metadata {path}: {e}")
        return sessions

    def save_session(self, name: str, description: str = "") -> Dict[str, Any]:
        """保存当前运行结果为会话

        Args:
            name: 会话名称
            description: 会话描述

        Returns:
            会话元数据
        """
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_dir = self.sessions_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        # 复制结果文件
        for item in ["timeline_a", "timeline_b", "snapshots", "regrets.json", "comparison.json"]:
            src = self.output_dir / item
            dst = session_dir / item
            if src.exists():
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    shutil.copy2(src, dst)

        # 保存元数据
        metadata = {
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "source_dir": str(self.output_dir),
        }
        meta_path = session_dir / "metadata.json"
        meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

        logger.info(f"Session saved: {session_id} ({name})")
        return {"id": session_id, **metadata}

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """加载会话元数据"""
        session_dir = self.sessions_dir / session_id
        meta_path = session_dir / "metadata.json"

        if not meta_path.exists():
            return None

        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["id"] = session_id
            return meta
        except Exception as e:
            logger.error(f"Failed to load session {session_id}: {e}")
            return None

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        session_dir = self.sessions_dir / session_id
        if not session_dir.exists():
            return False

        try:
            shutil.rmtree(session_dir)
            logger.info(f"Session deleted: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {e}")
            return False

    def get_session_results(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话的结果数据"""
        session_dir = self.sessions_dir / session_id
        if not session_dir.exists():
            return None

        results = {}

        # 加载 comparison.json
        comp_path = session_dir / "comparison.json"
        if comp_path.exists():
            try:
                results["comparison"] = json.loads(comp_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        # 加载 regrets.json
        regrets_path = session_dir / "regrets.json"
        if regrets_path.exists():
            try:
                results["regrets"] = json.loads(regrets_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        # 加载 timeline 结果
        for timeline in ["timeline_a", "timeline_b"]:
            results_path = session_dir / timeline / "results.json"
            if results_path.exists():
                try:
                    results[timeline] = json.loads(results_path.read_text(encoding="utf-8"))
                except Exception:
                    pass

        return results if results else None
