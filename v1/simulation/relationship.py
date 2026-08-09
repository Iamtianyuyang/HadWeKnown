"""关系系统 — 管理学生之间的关系动态

核心概念：
- 每个学生有一个关系网（3-5 个核心关系）
- 关系值范围：-1.0（敌对）到 1.0（挚友）
- 事件会改变关系值
- 关系值影响互动质量和状态联动

关系类型：
- 朋友 (friend): 关系值 > 0.3
- 对手 (rival): 关系值 < -0.3
- 暗恋 (crush): 关系值 > 0.5 且有特殊标记
- 同桌 (deskmate): 物理 proximity，关系值会自然增长
- 普通同学 (neutral): 关系值在 -0.3 到 0.3 之间
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class RelationType(str, Enum):
    """关系类型"""
    FRIEND = "friend"          # 朋友
    RIVAL = "rival"            # 对手
    CRUSH = "crush"            # 暗恋
    DESKMATE = "deskmate"      # 同桌
    NEUTRAL = "neutral"        # 普通同学


@dataclass
class Relationship:
    """关系实例"""
    agent_id: str              # 对方 ID
    agent_name: str            # 对方名字
    value: float = 0.0         # 关系值 (-1.0 ~ 1.0)
    relation_type: RelationType = RelationType.NEUTRAL
    history: List[Dict[str, Any]] = field(default_factory=list)  # 关系变化历史
    shared_experiences: List[str] = field(default_factory=list)  # 共同经历

    @property
    def is_friend(self) -> bool:
        return self.value > 0.3

    @property
    def is_rival(self) -> bool:
        return self.value < -0.3

    @property
    def is_close_friend(self) -> bool:
        return self.value > 0.6

    @property
    def is_enemy(self) -> bool:
        return self.value < -0.6

    def get_relation_desc(self) -> str:
        """获取关系描述"""
        if self.value > 0.7:
            return f"挚友{self.agent_name}"
        elif self.value > 0.5:
            return f"好朋友{self.agent_name}"
        elif self.value > 0.3:
            return f"朋友{self.agent_name}"
        elif self.value > 0.1:
            return f"同学{self.agent_name}"
        elif self.value > -0.1:
            return f"普通同学{self.agent_name}"
        elif self.value > -0.3:
            return f"不太熟的{self.agent_name}"
        elif self.value > -0.5:
            return f"关系不好的{self.agent_name}"
        else:
            return f"对手{self.agent_name}"

    def get_interaction_quality(self) -> float:
        """获取互动质量系数 (0.0 ~ 1.0)"""
        # 关系值越高，互动质量越好
        return max(0.0, min(1.0, (self.value + 1.0) / 2.0))


class RelationshipManager:
    """关系管理器

    每个 StudentAgent 持有一个 RelationshipManager 实例。
    管理该学生与其他学生的关系。
    """

    def __init__(self, agent_id: str, agent_name: str, rng_seed: Optional[int] = None):
        self.agent_id = agent_id
        self.agent_name = agent_name
        self._rng = random.Random(rng_seed)
        self.relationships: Dict[str, Relationship] = {}

    def add_relationship(self, other_id: str, other_name: str, initial_value: float = 0.0) -> Relationship:
        """添加关系"""
        if other_id in self.relationships:
            return self.relationships[other_id]

        rel = Relationship(
            agent_id=other_id,
            agent_name=other_name,
            value=initial_value,
        )
        self.relationships[other_id] = rel
        return rel

    def get_relationship(self, other_id: str) -> Optional[Relationship]:
        """获取关系"""
        return self.relationships.get(other_id)

    def get_closest_friends(self, n: int = 3) -> List[Relationship]:
        """获取最亲密的 N 个朋友"""
        friends = [r for r in self.relationships.values() if r.is_friend]
        friends.sort(key=lambda r: r.value, reverse=True)
        return friends[:n]

    def get_rivals(self, n: int = 2) -> List[Relationship]:
        """获取最大的 N 个对手"""
        rivals = [r for r in self.relationships.values() if r.is_rival]
        rivals.sort(key=lambda r: r.value)
        return rivals[:n]

    def get_crush(self) -> Optional[Relationship]:
        """获取暗恋对象"""
        for rel in self.relationships.values():
            if rel.relation_type == RelationType.CRUSH:
                return rel
        return None

    def update_relationship(
        self,
        other_id: str,
        delta: float,
        reason: str,
        max_value: float = 1.0,
        min_value: float = -1.0,
    ) -> None:
        """更新关系值

        Args:
            other_id: 对方 ID
            delta: 变化量
            reason: 变化原因
            max_value: 最大值
            min_value: 最小值
        """
        if other_id not in self.relationships:
            return

        rel = self.relationships[other_id]
        old_value = rel.value
        rel.value = max(min_value, min(max_value, rel.value + delta))

        # 记录历史
        rel.history.append({
            "delta": delta,
            "old_value": old_value,
            "new_value": rel.value,
            "reason": reason,
        })

        # 更新关系类型
        self._update_relation_type(rel)

    def _update_relation_type(self, rel: Relationship) -> None:
        """根据关系值更新关系类型"""
        if rel.relation_type == RelationType.CRUSH:
            return  # 暗恋类型不变

        if rel.value > 0.3:
            rel.relation_type = RelationType.FRIEND
        elif rel.value < -0.3:
            rel.relation_type = RelationType.RIVAL
        else:
            rel.relation_type = RelationType.NEUTRAL

    def add_shared_experience(self, other_id: str, experience: str) -> None:
        """添加共同经历"""
        if other_id in self.relationships:
            rel = self.relationships[other_id]
            rel.shared_experiences.append(experience)
            # 只保留最近 10 个共同经历
            if len(rel.shared_experiences) > 10:
                rel.shared_experiences = rel.shared_experiences[-10:]

    def natural_decay(self, decay_rate: float = 0.01) -> None:
        """关系自然衰减 — 没有互动的关系会慢慢淡化"""
        for rel in self.relationships.values():
            # 关系值向 0 衰减
            if rel.value > 0:
                rel.value = max(0.0, rel.value - decay_rate)
            elif rel.value < 0:
                rel.value = min(0.0, rel.value + decay_rate)

            # 更新关系类型
            self._update_relation_type(rel)

    def get_relationship_context(self) -> str:
        """获取关系上下文（用于 LLM prompt）"""
        if not self.relationships:
            return ""

        lines = []
        for rel in self.relationships.values():
            desc = rel.get_relation_desc()
            quality = rel.get_interaction_quality()

            # 添加共同经历
            if rel.shared_experiences:
                recent = rel.shared_experiences[-1]
                lines.append(f"- {desc}（最近一起：{recent}）")
            else:
                lines.append(f"- {desc}")

        if lines:
            return "你的人际关系：\n" + "\n".join(lines)
        return ""

    def get_relationship_effects(self) -> Dict[str, float]:
        """获取关系对状态的影响

        返回每个状态的影响系数。
        """
        effects = {
            "mood": 0.0,
            "anxiety": 0.0,
            "motivation": 0.0,
            "social": 0.0,
        }

        for rel in self.relationships.values():
            quality = rel.get_interaction_quality()

            if rel.is_friend:
                # 朋友提升心情和社交
                effects["mood"] += 0.02 * quality
                effects["social"] += 0.01 * quality
                effects["anxiety"] -= 0.01 * quality
            elif rel.is_rival:
                # 对手增加焦虑
                effects["anxiety"] += 0.02 * abs(rel.value)
                effects["motivation"] += 0.01 * abs(rel.value)  # 竞争也带来动力

        # 限制影响范围
        for key in effects:
            effects[key] = max(-0.1, min(0.1, effects[key]))

        return effects

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "relationships": {
                other_id: {
                    "agent_id": rel.agent_id,
                    "agent_name": rel.agent_name,
                    "value": rel.value,
                    "relation_type": rel.relation_type.value,
                    "shared_experiences": rel.shared_experiences[-5:],  # 只保留最近5个
                }
                for other_id, rel in self.relationships.items()
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], rng_seed: Optional[int] = None) -> "RelationshipManager":
        """从字典反序列化"""
        manager = cls(
            agent_id=data["agent_id"],
            agent_name=data.get("agent_name", ""),
            rng_seed=rng_seed,
        )
        for other_id, rel_data in data.get("relationships", {}).items():
            rel = Relationship(
                agent_id=rel_data["agent_id"],
                agent_name=rel_data["agent_name"],
                value=rel_data["value"],
                relation_type=RelationType(rel_data["relation_type"]),
                shared_experiences=rel_data.get("shared_experiences", []),
            )
            manager.relationships[other_id] = rel
        return manager


def initialize_relationships(
    agents: List[Any],
    rng_seed: Optional[int] = None,
) -> Dict[str, RelationshipManager]:
    """为所有 Agent 初始化关系网

    每个 Agent 随机选择 3-5 个核心关系。
    关系类型和初始值基于性格匹配。

    Args:
        agents: StudentAgent 列表
        rng_seed: 随机种子

    Returns:
        每个 Agent 的 RelationshipManager
    """
    rng = random.Random(rng_seed)
    managers: Dict[str, RelationshipManager] = {}

    # 为每个 Agent 创建关系管理器
    for agent in agents:
        managers[agent.id] = RelationshipManager(
            agent_id=agent.id,
            agent_name=agent.name,
            rng_seed=rng_seed,
        )

    # 为每个 Agent 随机选择核心关系
    for agent in agents:
        manager = managers[agent.id]
        other_agents = [a for a in agents if a.id != agent.id]
        if not other_agents:
            continue

        # 选择 3-5 个核心关系
        n_relationships = rng.randint(3, min(5, len(other_agents)))
        selected = rng.sample(other_agents, n_relationships)

        for other in selected:
            # 根据性格匹配计算初始关系值
            initial_value = _calculate_initial_affinity(agent, other, rng)

            # 确定关系类型
            if initial_value > 0.5 and rng.random() < 0.1:
                relation_type = RelationType.CRUSH
            elif initial_value > 0.3:
                relation_type = RelationType.FRIEND
            elif initial_value < -0.3:
                relation_type = RelationType.RIVAL
            else:
                relation_type = RelationType.NEUTRAL

            rel = manager.add_relationship(other.id, other.name, initial_value)
            rel.relation_type = relation_type

            # 双向关系（对方也认识我）
            other_manager = managers[other.id]
            if agent.id not in other_manager.relationships:
                other_rel = other_manager.add_relationship(agent.id, agent.name, initial_value * 0.8)  # 对方的关系值稍低
                other_rel.relation_type = relation_type

    return managers


def _calculate_initial_affinity(agent1: Any, agent2: Any, rng: random.Random) -> float:
    """计算两个 Agent 之间的初始好感度

    基于性格匹配：
    - 相似性格 → 更高好感度
    - 互补性格 → 中等好感度
    - 冲突性格 → 更低好感度
    """
    p1 = agent1.profile.get("personality", {})
    p2 = agent2.profile.get("personality", {})

    # 基础好感度（随机）
    base = rng.uniform(-0.2, 0.3)

    # 社交属性影响
    social1 = float(p1.get("social", 0.5))
    social2 = float(p2.get("social", 0.5))
    social_bonus = (social1 + social2) / 2 * 0.2  # 社交越高，越容易交朋友

    # 性格相似度
    similarity = 0.0
    for trait in ["anxiety", "discipline", "social"]:
        v1 = float(p1.get(trait, 0.5))
        v2 = float(p2.get(trait, 0.5))
        similarity += 1.0 - abs(v1 - v2)
    similarity_bonus = (similarity / 3 - 0.5) * 0.3  # 相似度越高，好感度越高

    # 焦虑匹配：两个焦虑的人更容易互相理解
    anxiety1 = float(p1.get("anxiety", 0.5))
    anxiety2 = float(p2.get("anxiety", 0.5))
    if anxiety1 > 0.6 and anxiety2 > 0.6:
        similarity_bonus += 0.1

    return max(-0.5, min(0.7, base + social_bonus + similarity_bonus))
