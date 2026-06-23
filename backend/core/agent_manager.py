"""Agent 管理器 — 管理 StudentAgent 的生命周期

职责：
- 从配置文件加载 Agent
- 创建 Agent 实例
- 管理 Agent 状态
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from backend.llm.base import BaseLLM

logger = logging.getLogger(__name__)


class AgentManager:
    """Agent 管理器

    使用方法:
        manager = AgentManager(config_dir=Path("v1/config/agents"))
        agents = manager.create_agents(llm, rng_seed=42)
    """

    def __init__(self, config_dir: Path):
        self.config_dir = config_dir
        self._agents: list = []

    def load_configs(self) -> List[Dict[str, Any]]:
        """加载所有 Agent 配置文件"""
        configs = []
        if not self.config_dir.exists():
            logger.warning(f"Agent config directory not found: {self.config_dir}")
            return configs

        for path in sorted(self.config_dir.glob("agent_*.yaml")):
            try:
                cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
                if cfg and "id" in cfg:
                    configs.append(cfg)
            except Exception as e:
                logger.error(f"Failed to load agent config {path}: {e}")

        logger.info(f"Loaded {len(configs)} agent configs")
        return configs

    def create_agents(
        self,
        llm: BaseLLM,
        rng_seed: Optional[int] = None,
        score_model: Optional[Dict] = None,
        factor_graph: Any = None,
        memory_dir: Optional[Path] = None,
    ) -> list:
        """创建所有 Agent 实例

        Args:
            llm: LLM 实例
            rng_seed: 随机种子
            score_model: 评分模型配置
            factor_graph: 因子关系图
            memory_dir: 记忆文件目录

        Returns:
            StudentAgent 列表
        """
        from v1.agents.student_agent import StudentAgent

        configs = self.load_configs()
        agents = []

        for idx, cfg in enumerate(configs):
            try:
                agent = StudentAgent(
                    agent_id=cfg["id"],
                    name=cfg["name"],
                    profile=cfg.get("profile", {}),
                    data_pool=cfg.get("data_pool", {}),
                    llm=llm,
                    rng_seed=None if rng_seed is None else rng_seed + idx,
                    score_model=score_model,
                    factor_graph=factor_graph,
                    memory_dir=memory_dir,
                )
                agents.append(agent)
                logger.debug(f"Created agent: {agent.id} ({agent.name})")
            except Exception as e:
                logger.error(f"Failed to create agent {cfg.get('id')}: {e}")

        self._agents = agents
        logger.info(f"Created {len(agents)} agents")
        return agents

    def get_agents(self) -> list:
        """获取当前 Agent 列表"""
        return self._agents

    def get_agent(self, agent_id: str) -> Optional[Any]:
        """根据 ID 获取 Agent"""
        for agent in self._agents:
            if agent.id == agent_id:
                return agent
        return None
