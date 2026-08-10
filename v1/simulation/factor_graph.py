"""因子关系图：定义学生心理-行为维度之间的联动关系。

每个关系是一条有向边 (source → target)，带有触发条件和影响强度。
compute_influences() 遍历所有边，计算每个因子的累积影响增量。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class FactorEdge:
    source: str
    target: str
    strength: float  # 影响强度 (0~1)
    condition: Callable[[dict[str, Any]], bool]
    description: str


class FactorGraph:
    """学生因子关系图。"""

    def __init__(self) -> None:
        self.edges: list[FactorEdge] = []
        self._build_default_edges()

    def _build_default_edges(self) -> None:
        self.edges = [
            # === 核心恶性循环 ===
            # 1. 焦虑 → 睡眠（焦虑高→失眠）
            FactorEdge(
                source="anxiety", target="sleep",
                strength=0.35,
                condition=lambda s: s.get("anxiety", 0.5) > 0.6,
                description="焦虑影响睡眠：焦虑越高，越难入睡",
            ),
            # 2. 睡眠 → 成绩（睡眠差→效率低）
            FactorEdge(
                source="sleep", target="score",
                strength=0.15,
                condition=lambda s: s.get("sleep", 6.5) < 6.0,
                description="睡眠不足影响学习效率：昨晚没睡好，今天脑子转不动",
            ),
            # 3. 成绩 → 焦虑（成绩降→更焦虑）
            FactorEdge(
                source="score_trend", target="anxiety",
                strength=0.30,
                condition=lambda s: s.get("score_trend", 0) < -5,
                description="成绩下滑加剧焦虑：最近退步了，心里很慌",
            ),
            # === 情绪-动力联动 ===
            # 4. 情绪 → 学习动力
            FactorEdge(
                source="mood", target="motivation",
                strength=0.20,
                condition=lambda s: True,  # 始终生效
                description="情绪影响动力：心情好时更有干劲",
            ),
            # 5. 疲劳 → 情绪
            FactorEdge(
                source="fatigue", target="mood",
                strength=0.25,
                condition=lambda s: s.get("fatigue", 0.35) > 0.6,
                description="疲劳拖垮情绪：太累了什么都不想做",
            ),
            # 6. 焦虑 → 情绪
            FactorEdge(
                source="anxiety", target="mood",
                strength=0.30,
                condition=lambda s: s.get("anxiety", 0.5) > 0.7,
                description="高焦虑侵蚀情绪：一直担心，开心不起来",
            ),
            # === 睡眠-焦虑双向 ===
            # 7. 睡眠 → 焦虑（睡眠差→焦虑升）
            FactorEdge(
                source="sleep", target="anxiety",
                strength=0.20,
                condition=lambda s: s.get("sleep", 6.5) < 5.5,
                description="睡眠不足加剧焦虑：睡不好更焦虑，形成恶性循环",
            ),
            # === 社交缓冲 ===
            # 8. 社交 → 情绪（社交高→情绪缓冲）
            FactorEdge(
                source="social", target="mood",
                strength=0.15,
                condition=lambda s: s.get("social", 0.5) > 0.6,
                description="社交能力强的人情绪更稳定：有朋友倾诉，压力小一些",
            ),
            # 9. 社交 → 焦虑（社交高→焦虑缓冲）
            FactorEdge(
                source="social", target="anxiety",
                strength=0.10,
                condition=lambda s: s.get("social", 0.5) > 0.6,
                description="社交支持缓解焦虑：有人帮忙分担，没那么慌",
            ),
            # === 成绩-情绪正向 ===
            # 10. 成绩趋势 → 情绪（成绩升→情绪好）
            FactorEdge(
                source="score_trend", target="mood",
                strength=0.20,
                condition=lambda s: s.get("score_trend", 0) > 5,
                description="进步提振情绪：最近有进步，心情不错",
            ),
            # === 考试压力 ===
            # 11. 考试临近 → 焦虑
            FactorEdge(
                source="exam_proximity", target="anxiety",
                strength=0.25,
                condition=lambda s: s.get("exam_proximity", 0) > 0.5,
                description="考试临近加剧焦虑：大考快到了，压力越来越大",
            ),
            # 12. 考试临近 → 睡眠
            FactorEdge(
                source="exam_proximity", target="sleep",
                strength=0.15,
                condition=lambda s: s.get("exam_proximity", 0) > 0.7,
                description="考前紧张影响睡眠：一想到考试就睡不着",
            ),
            # === 韧性缓冲 ===
            # 13. 韧性 → 焦虑（高韧性缓冲焦虑上升）
            FactorEdge(
                source="resilience", target="anxiety",
                strength=0.15,
                condition=lambda s: s.get("resilience", 0.5) > 0.6,
                description="高韧性抗压：心态好的人不容易被压力击垮",
            ),
            # 14. 韧性 → 情绪（高韧性缓冲情绪下降）
            FactorEdge(
                source="resilience", target="mood",
                strength=0.10,
                condition=lambda s: s.get("resilience", 0.5) > 0.6 and s.get("mood", 0.5) < 0.4,
                description="高韧性帮助情绪恢复：跌倒了能爬起来",
            ),
            # === 自律-疲劳 ===
            # 15. 自律 → 疲劳（高自律→更少透支）
            FactorEdge(
                source="discipline", target="fatigue",
                strength=0.15,
                condition=lambda s: s.get("discipline", 0.5) > 0.6,
                description="自律的人作息规律，不容易过度疲劳",
            ),
            # 16. 疲劳 → 成绩（高疲劳→成绩下降）
            FactorEdge(
                source="fatigue", target="score",
                strength=0.20,
                condition=lambda s: s.get("fatigue", 0.35) > 0.7,
                description="过度疲劳拖垮成绩：太累了学不进去",
            ),
            # === 新增：信心-成绩联动 ===
            # 17. 信心 → 成绩（有信心→发挥更好）
            FactorEdge(
                source="confidence", target="score",
                strength=0.15,
                condition=lambda s: s.get("confidence", 0.5) > 0.7,
                description="信心提升发挥：相信自己能行，考试更从容",
            ),
            # 18. 成绩 → 信心（成绩好→信心增）
            FactorEdge(
                source="score_trend", target="confidence",
                strength=0.20,
                condition=lambda s: s.get("score_trend", 0) > 10,
                description="成绩进步增强信心：最近考得不错，更有自信了",
            ),
            # 19. 成绩下降 → 信心下降
            FactorEdge(
                source="score_trend", target="confidence",
                strength=0.25,
                condition=lambda s: s.get("score_trend", 0) < -10,
                description="成绩下滑打击信心：最近退步了，开始怀疑自己",
            ),
            # === 新增：社交-学习联动 ===
            # 20. 社交 → 学习动力（有学习伙伴→更有动力）
            FactorEdge(
                source="social", target="motivation",
                strength=0.10,
                condition=lambda s: s.get("social", 0.5) > 0.6,
                description="社交带动学习：和同学一起学，更有氛围",
            ),
            # 21. 疲劳 → 社交（太累→不想社交）
            FactorEdge(
                source="fatigue", target="social",
                strength=0.10,
                condition=lambda s: s.get("fatigue", 0.3) > 0.7,
                description="疲劳影响社交：太累了不想和人说话",
            ),
            # === 新增：情绪-睡眠联动 ===
            # 22. 情绪低落 → 睡眠（心情差→失眠）
            FactorEdge(
                source="mood", target="sleep",
                strength=0.15,
                condition=lambda s: s.get("mood", 0.5) < 0.4,
                description="情绪低落影响睡眠：心情不好，翻来覆去睡不着",
            ),
            # 23. 睡眠好 → 情绪好
            FactorEdge(
                source="sleep", target="mood",
                strength=0.10,
                condition=lambda s: s.get("sleep", 6.5) > 7.5,
                description="睡得好心情好：昨晚睡得充足，精神焕发",
            ),
            # === 新增：考试-疲劳联动 ===
            # 24. 考试临近 → 疲劳（备考消耗精力）
            FactorEdge(
                source="exam_proximity", target="fatigue",
                strength=0.15,
                condition=lambda s: s.get("exam_proximity", 0) > 0.6,
                description="备考消耗精力：考试越近，越觉得累",
            ),
            # === 新增：自律-焦虑联动 ===
            # 25. 自律 → 焦虑（高自律→焦虑更低）
            FactorEdge(
                source="discipline", target="anxiety",
                strength=0.10,
                condition=lambda s: s.get("discipline", 0.5) > 0.7,
                description="自律带来掌控感：按计划做事，心里更踏实",
            ),
            # === 新增：动力-疲劳联动 ===
            # 26. 动力高 → 疲劳（有动力→学得更久→更累）
            FactorEdge(
                source="motivation", target="fatigue",
                strength=0.08,
                condition=lambda s: s.get("motivation", 0.5) > 0.8,
                description="学习动力高：学得停不下来，但也更累了",
            ),
        ]

    def compute_influences(self, state: dict[str, Any]) -> dict[str, float]:
        """计算每个因子的累积影响增量。

        Args:
            state: 当前状态快照，包含 anxiety, sleep, mood, fatigue,
                   score_trend, exam_proximity, social, resilience, discipline 等

        Returns:
            每个目标因子的累积增量（正=升高，负=降低）
        """
        deltas: dict[str, float] = {}
        for edge in self.edges:
            if not edge.condition(state):
                continue
            source_val = state.get(edge.source, 0.5)
            # 影响方向：源因子越高，目标因子受正向影响
            # 对于 "sleep" 这种越高越好的因子，strength 为负时效果是"降低"
            if edge.source in ("sleep",):
                # sleep 越低 → target 越受影响（正向 delta = 升高目标因子如 anxiety）
                influence = edge.strength * (1.0 - source_val / 8.5)  # sleep 范围 4.5~8.5
                if edge.target == "score":
                    # 睡眠差 → 成绩负影响（此前方向反了：睡眠越差分数越高）
                    influence = -influence
            elif edge.source in ("score_trend",):
                # score_trend 可正可负，直接用
                influence = edge.strength * source_val / 50.0  # 归一化
            elif edge.source in ("exam_proximity",):
                # 0~1 范围
                influence = edge.strength * source_val
            elif edge.source in ("resilience", "social", "discipline"):
                # 这些是缓冲因子：值越高，对 target 的影响是负向（降低焦虑/疲劳）
                if edge.target in ("anxiety", "fatigue"):
                    influence = -edge.strength * (source_val - 0.5)
                else:
                    influence = edge.strength * (source_val - 0.5)
            else:
                # 通用：源因子偏离 0.5 的程度
                influence = edge.strength * (source_val - 0.5)

            deltas[edge.target] = deltas.get(edge.target, 0.0) + influence

        return deltas

    def get_active_relationships(self, state: dict[str, Any]) -> list[str]:
        """返回当前激活的关系描述列表（用于 LLM prompt）。"""
        active = []
        for edge in self.edges:
            if edge.condition(state):
                source_val = state.get(edge.source, 0.5)
                if edge.source in ("sleep",):
                    severity = "严重" if source_val < 5.5 else "轻微"
                elif edge.source in ("score_trend",):
                    severity = "明显" if abs(source_val) > 15 else "轻微"
                elif edge.source in ("exam_proximity",):
                    severity = "强" if source_val > 0.7 else "中等"
                else:
                    severity = "高" if source_val > 0.7 else ("低" if source_val < 0.3 else "中等")
                active.append(f"[{severity}] {edge.description}")
        return active

    def add_edge(self, edge: FactorEdge) -> None:
        """动态添加关系边。"""
        self.edges.append(edge)
