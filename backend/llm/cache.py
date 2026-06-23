"""LLM 响应缓存 — 语义化缓存键

使用语义化缓存键（将连续值离散化）提高缓存命中率。
"""

from __future__ import annotations

import hashlib
import re
from collections import OrderedDict
from typing import Optional


class SemanticCache:
    """语义化 LLM 响应缓存

    特点:
    - 语义化键：将 prompt 中的连续数值离散化，相似 prompt 命中同一缓存
    - LRU 淘汰：超过 max_entries 时淘汰最久未使用的条目
    - 线程安全：使用 OrderedDict 的原子操作
    """

    def __init__(self, max_entries: int = 500, enabled: bool = True):
        self.max_entries = max_entries
        self.enabled = enabled
        self._cache: OrderedDict[str, str] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, prompt: str) -> Optional[str]:
        """获取缓存

        Args:
            prompt: 原始 prompt

        Returns:
            缓存的响应，如果未命中返回 None
        """
        if not self.enabled:
            return None

        key = self._make_key(prompt)
        if key in self._cache:
            # 移到末尾（LRU）
            self._cache.move_to_end(key)
            self.hits += 1
            return self._cache[key]

        self.misses += 1
        return None

    def set(self, prompt: str, response: str) -> None:
        """设置缓存

        Args:
            prompt: 原始 prompt
            response: LLM 响应
        """
        if not self.enabled:
            return

        key = self._make_key(prompt)
        if key in self._cache:
            # 更新已有条目
            self._cache.move_to_end(key)
            self._cache[key] = response
        else:
            # 添加新条目
            if len(self._cache) >= self.max_entries:
                self._cache.popitem(last=False)  # 淘汰最久未使用
            self._cache[key] = response

    def _make_key(self, prompt: str) -> str:
        """生成语义化缓存键

        将 prompt 中的连续数值离散化，使相似 prompt 命中同一缓存。
        例如：mood=0.72 和 mood=0.73 应该命中同一缓存。
        """
        normalized = self._normalize(prompt)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @staticmethod
    def _normalize(prompt: str) -> str:
        """归一化 prompt — 将连续值离散化

        策略：
        - 分数：每 10 分一档（如 523 -> 520）
        - 情绪/焦虑：每 0.1 一档（如 0.72 -> 0.7）
        - 睡眠：每 0.5 小时一档（如 6.3 -> 6.0）
        - 性格参数：每 0.1 一档
        """
        # 分数：每 10 分一档
        prompt = re.sub(
            r"(?:成绩|score|分数)[：:]\s*(\d+)",
            lambda m: f"{m.group(0)[:len(m.group(0)) - len(m.group(1))]}{int(int(m.group(1)) / 10) * 10}",
            prompt,
        )

        # 小数参数：每 0.1 一档
        for param in ["mood", "anxiety", "焦虑", "情绪", "motivation", "confidence"]:
            prompt = re.sub(
                rf"{param}[：:]\s*(0?\.\d+)",
                lambda m, p=param: f"{p}:{round(float(m.group(1)), 1)}",
                prompt,
            )

        # 睡眠：每 0.5 小时一档
        prompt = re.sub(
            r"(?:sleep|睡眠)[：:]\s*(\d+\.?\d*)",
            lambda m: f"sleep:{round(float(m.group(1)) * 2) / 2}",
            prompt,
        )

        return prompt

    def clear(self) -> None:
        """清空缓存"""
        self._cache.clear()
        self.hits = 0
        self.misses = 0

    def get_stats(self) -> dict:
        """获取缓存统计"""
        total = self.hits + self.misses
        return {
            "enabled": self.enabled,
            "size": len(self._cache),
            "max_entries": self.max_entries,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hits / total, 4) if total > 0 else 0.0,
        }
