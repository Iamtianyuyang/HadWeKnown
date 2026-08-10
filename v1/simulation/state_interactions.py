"""状态联动系统 — 模拟真实的心理-生理联动

核心理念：学生的状态不是独立的，而是互相影响的。
- 焦虑 → 失眠 → 成绩下降 → 更焦虑（恶性循环）
- 好心情 → 学习动力 → 成绩提升 → 更开心（良性循环）
- 疲劳 → 情绪低落 → 学习效率下降 → 更疲劳

这个模块定义了状态之间的联动规则，让仿真更真实。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass
class StateInteraction:
    """状态联动规则"""
    name: str                    # 规则名称
    source: str                  # 源状态
    target: str                  # 目标状态
    condition: Callable[[Dict[str, Any]], bool]  # 触发条件
    effect: Callable[[Dict[str, Any]], float]    # 影响效果
    description: str             # 描述


class StateInteractionSystem:
    """状态联动系统

    管理所有状态之间的联动关系。
    每次状态更新时，遍历所有规则，计算联动影响。
    """

    def __init__(self):
        self.rules: List[StateInteraction] = []
        self._build_default_rules()

    def _build_default_rules(self):
        """构建默认的联动规则"""

        # === 恶性循环：焦虑 → 失眠 → 成绩 → 焦虑 ===
        self.rules.extend([
            StateInteraction(
                name="焦虑导致失眠",
                source="anxiety",
                target="sleep",
                condition=lambda s: s.get("anxiety", 0.5) > 0.6,
                effect=lambda s: -0.3 * (s["anxiety"] - 0.6),
                description="焦虑越高，越难入睡"
            ),
            StateInteraction(
                name="失眠影响成绩",
                source="sleep",
                target="score",
                condition=lambda s: s.get("sleep", 6.5) < 6.0,
                effect=lambda s: -0.6 * (6.0 - s["sleep"]),
                description="睡眠不足导致学习效率下降"
            ),
            StateInteraction(
                name="成绩下降加剧焦虑",
                source="score_trend",
                target="anxiety",
                condition=lambda s: s.get("score_trend", 0) < -5,
                effect=lambda s: 0.05 * abs(s["score_trend"]) / 10,
                description="成绩下滑让人更焦虑"
            ),
        ])

        # === 良性循环：好心情 → 动力 → 成绩 → 好心情 ===
        self.rules.extend([
            StateInteraction(
                name="好心情提升动力",
                source="mood",
                target="motivation",
                condition=lambda s: s.get("mood", 0.5) > 0.7,
                effect=lambda s: 0.02 * (s["mood"] - 0.7),
                description="心情好时更有学习动力"
            ),
            StateInteraction(
                name="动力提升成绩",
                source="motivation",
                target="score",
                condition=lambda s: s.get("motivation", 0.5) > 0.7,
                effect=lambda s: 0.6 * (s["motivation"] - 0.7),
                description="有动力时学习效率更高"
            ),
            StateInteraction(
                name="成绩提升心情",
                source="score_trend",
                target="mood",
                condition=lambda s: s.get("score_trend", 0) > 5,
                effect=lambda s: 0.03 * s["score_trend"] / 10,
                description="成绩进步让人开心"
            ),
        ])

        # === 疲劳循环：疲劳 → 情绪 → 效率 → 疲劳 ===
        self.rules.extend([
            StateInteraction(
                name="疲劳影响情绪",
                source="fatigue",
                target="mood",
                condition=lambda s: s.get("fatigue", 0.3) > 0.6,
                effect=lambda s: -0.03 * (s["fatigue"] - 0.6),
                description="太累了心情会变差"
            ),
            StateInteraction(
                name="情绪低落加剧疲劳",
                source="mood",
                target="fatigue",
                condition=lambda s: s.get("mood", 0.5) < 0.4,
                effect=lambda s: 0.02 * (0.4 - s["mood"]),
                description="心情不好时更容易累"
            ),
            StateInteraction(
                name="疲劳降低学习效率",
                source="fatigue",
                target="score",
                condition=lambda s: s.get("fatigue", 0.3) > 0.7,
                effect=lambda s: -0.5 * (s["fatigue"] - 0.7),
                description="过度疲劳学习效率下降"
            ),
        ])

        # === 社交缓冲 ===
        self.rules.extend([
            StateInteraction(
                name="社交缓解焦虑",
                source="social",
                target="anxiety",
                condition=lambda s: s.get("social", 0.5) > 0.6,
                effect=lambda s: -0.02 * (s["social"] - 0.6),
                description="社交能力强的人焦虑更低"
            ),
            StateInteraction(
                name="社交提升心情",
                source="social",
                target="mood",
                condition=lambda s: s.get("social", 0.5) > 0.6,
                effect=lambda s: 0.015 * (s["social"] - 0.6),
                description="有朋友支持心情更好"
            ),
        ])

        # === 考试压力 ===
        self.rules.extend([
            StateInteraction(
                name="考试临近加剧焦虑",
                source="exam_proximity",
                target="anxiety",
                condition=lambda s: s.get("exam_proximity", 0) > 0.5,
                effect=lambda s: 0.04 * s["exam_proximity"],
                description="考试越近越焦虑"
            ),
            StateInteraction(
                name="考试压力影响睡眠",
                source="exam_proximity",
                target="sleep",
                condition=lambda s: s.get("exam_proximity", 0) > 0.7,
                effect=lambda s: -0.2 * s["exam_proximity"],
                description="考前紧张影响睡眠"
            ),
        ])

        # === 韧性缓冲 ===
        self.rules.extend([
            StateInteraction(
                name="韧性缓解焦虑",
                source="resilience",
                target="anxiety",
                condition=lambda s: s.get("resilience", 0.5) > 0.6 and s.get("anxiety", 0.5) > 0.6,
                effect=lambda s: -0.03 * (s["resilience"] - 0.6),
                description="高韧性的人更能抗压"
            ),
            StateInteraction(
                name="韧性帮助情绪恢复",
                source="resilience",
                target="mood",
                condition=lambda s: s.get("resilience", 0.5) > 0.6 and s.get("mood", 0.5) < 0.4,
                effect=lambda s: 0.02 * (s["resilience"] - 0.6),
                description="高韧性的人情绪恢复更快"
            ),
        ])

        # === 自律影响 ===
        self.rules.extend([
            StateInteraction(
                name="自律减少疲劳",
                source="discipline",
                target="fatigue",
                condition=lambda s: s.get("discipline", 0.5) > 0.6,
                effect=lambda s: -0.015 * (s["discipline"] - 0.6),
                description="自律的人作息规律，不容易累"
            ),
            StateInteraction(
                name="自律提升成绩",
                source="discipline",
                target="score",
                condition=lambda s: s.get("discipline", 0.5) > 0.7,
                effect=lambda s: 0.5 * (s["discipline"] - 0.7),
                description="自律的人学习效率更高"
            ),
        ])

    def compute_interactions(self, state: Dict[str, Any]) -> Dict[str, float]:
        """计算所有联动影响

        Args:
            state: 当前状态快照

        Returns:
            每个目标状态的累积影响
        """
        effects: Dict[str, float] = {}

        for rule in self.rules:
            if rule.condition(state):
                delta = rule.effect(state)
                if rule.target not in effects:
                    effects[rule.target] = 0.0
                effects[rule.target] += delta

        return effects

    def get_active_rules(self, state: Dict[str, Any]) -> List[str]:
        """获取当前激活的规则描述

        用于 LLM prompt，让学生理解自己的状态联动。
        """
        active = []
        for rule in self.rules:
            if rule.condition(state):
                active.append(rule.description)
        return active

    def add_rule(self, rule: StateInteraction):
        """添加自定义规则"""
        self.rules.append(rule)
