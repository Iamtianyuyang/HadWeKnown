"""检查点管理 — 支持断点续传

在每天仿真结束后自动保存检查点。
如果仿真崩溃，可以从最近的检查点恢复。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class CheckpointManager:
    """检查点管理器

    使用方法:
        manager = CheckpointManager(output_dir=Path("v1/results"))

        # 保存检查点
        await manager.save(day=5, agents=agents, env_state=env.to_dict())

        # 加载检查点
        checkpoint = await manager.load(day=5)
        if checkpoint:
            # 恢复状态
            ...

        # 查找最新检查点
        latest = await manager.find_latest()
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.checkpoint_dir = output_dir / "checkpoints"
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    async def save(
        self,
        day: int,
        timeline: str,
        agents: list,
        daily_history: List[Dict],
        env_state: Optional[Dict] = None,
    ) -> Path:
        """保存检查点

        Args:
            day: 当前天数
            timeline: 当前时间线 (A/B)
            agents: Agent 列表
            daily_history: 历史记录
            env_state: 环境状态（可选）

        Returns:
            检查点文件路径
        """
        checkpoint = {
            "version": 1,
            "timestamp": datetime.now().isoformat(),
            "day": day,
            "timeline": timeline,
            "agents": [
                {
                    "id": agent.id,
                    "name": agent.name,
                    "data_pool": dict(agent.custom_data_pool),
                    "profile": dict(agent.profile),
                }
                for agent in agents
            ],
            "daily_history": daily_history,
            "env_state": env_state,
        }

        path = self.checkpoint_dir / f"checkpoint_{timeline}_{day:04d}.json"
        path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")

        logger.info(f"Checkpoint saved: {path.name}")
        return path

    async def load(self, day: int, timeline: str) -> Optional[Dict[str, Any]]:
        """加载检查点

        Args:
            day: 天数
            timeline: 时间线 (A/B)

        Returns:
            检查点数据，如果不存在返回 None
        """
        path = self.checkpoint_dir / f"checkpoint_{timeline}_{day:04d}.json"
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            logger.info(f"Checkpoint loaded: {path.name}")
            return data
        except Exception as e:
            logger.error(f"Failed to load checkpoint {path}: {e}")
            return None

    async def find_latest(self, timeline: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """查找最新的检查点

        Args:
            timeline: 时间线过滤（可选）

        Returns:
            最新的检查点数据
        """
        pattern = f"checkpoint_{timeline}_*.json" if timeline else "checkpoint_*.json"
        checkpoints = sorted(self.checkpoint_dir.glob(pattern))

        if not checkpoints:
            return None

        latest = checkpoints[-1]
        try:
            return json.loads(latest.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error(f"Failed to load latest checkpoint {latest}: {e}")
            return None

    async def list_checkpoints(self, timeline: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出所有检查点

        Returns:
            检查点元数据列表
        """
        pattern = f"checkpoint_{timeline}_*.json" if timeline else "checkpoint_*.json"
        checkpoints = []

        for path in sorted(self.checkpoint_dir.glob(pattern)):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                checkpoints.append({
                    "path": str(path),
                    "day": data.get("day"),
                    "timeline": data.get("timeline"),
                    "timestamp": data.get("timestamp"),
                    "agent_count": len(data.get("agents", [])),
                })
            except Exception:
                continue

        return checkpoints

    async def cleanup(self, keep_last: int = 5) -> int:
        """清理旧检查点

        Args:
            keep_last: 保留最近的检查点数量

        Returns:
            删除的检查点数量
        """
        checkpoints = sorted(self.checkpoint_dir.glob("checkpoint_*.json"))
        if len(checkpoints) <= keep_last:
            return 0

        to_delete = checkpoints[:-keep_last]
        for path in to_delete:
            path.unlink()

        logger.info(f"Cleaned up {len(to_delete)} old checkpoints")
        return len(to_delete)
