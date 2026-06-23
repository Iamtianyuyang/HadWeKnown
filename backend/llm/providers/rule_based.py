"""规则引擎 Provider — 用于测试和离线模式

不调用任何 API，基于关键词匹配生成确定性响应。
用于：
- 单元测试（无需 API Key）
- 离线开发
- 快速原型验证
"""

from __future__ import annotations

import hashlib
import random
from typing import List

from backend.config.settings import LLMProviderConfig
from backend.llm.base import BaseLLM, LLMResponse
from backend.llm.registry import LLMRegistry


@LLMRegistry.register("rule_based")
class RuleBasedProvider(BaseLLM):
    """规则引擎 Provider

    根据 prompt 中的关键词匹配预定义的响应模板。
    不消耗 API 配额，响应确定性（相同 prompt 相同响应）。
    """

    provider = "rule_based"

    # 响应模板库
    RESPONSE_POOLS = {
        "future_memory": [
            "如果能重来，我一定会更珍惜和同学相处的时光，不会只埋头刷题。",
            "我后悔没有早点去找老师问问题，总觉得自己能搞定。",
            "高考没那么可怕，重要的是过程中不要放弃自己。",
            "我希望自己能多参加一些课外活动，不要把所有时间都花在学习上。",
        ],
        "exam_anxiety": [
            "明天要考试了，今晚怎么也睡不着。我决定起来再看一遍错题本。",
            "考试让我很紧张，但我告诉自己已经准备得很充分了。",
            "我深呼吸了几次，告诉自己尽力就好，不要太在意结果。",
        ],
        "social": [
            "今天和同学一起讨论了数学题，感觉收获很大。",
            "同桌今天心情不好，我陪她聊了一会儿天。",
            "和朋友约好周末一起去图书馆复习。",
        ],
        "study": [
            "我决定今天先复习数学错题，再做一套英语阅读理解。",
            "物理公式总是记混，我整理了一个对比表格。",
            "今天把生物笔记重新整理了一遍，感觉清晰多了。",
        ],
        "default": [
            "今天状态还不错，继续加油吧。",
            "有点累，但还是要坚持。",
            "希望明天能更好。",
        ],
    }

    def __init__(self, config: LLMProviderConfig = None, **kwargs):
        super().__init__()
        self._config = config or LLMProviderConfig()

    async def acompletion(self, prompt: str, **kwargs) -> LLMResponse:
        """基于关键词匹配生成响应"""
        # 根据 prompt 内容选择响应池
        pool_name = self._select_pool(prompt)
        pool = self.RESPONSE_POOLS.get(pool_name, self.RESPONSE_POOLS["default"])

        # 使用 prompt 的 hash 作为随机种子，确保相同 prompt 返回相同响应
        seed = int(hashlib.md5(prompt.encode()).hexdigest()[:8], 16)
        rng = random.Random(seed)
        content = rng.choice(pool)

        response = LLMResponse(
            content=content,
            model="rule-based",
            provider=self.provider,
            usage={"prompt_tokens": len(prompt), "completion_tokens": len(content), "total_tokens": len(prompt) + len(content)},
            latency=0.001,  # 模拟极快响应
        )

        self._record_success(response)
        return response

    def _select_pool(self, prompt: str) -> str:
        """根据关键词选择响应池"""
        prompt_lower = prompt.lower()

        if any(kw in prompt_lower for kw in ["未来", "记忆", "后悔", "重来"]):
            return "future_memory"
        elif any(kw in prompt_lower for kw in ["考试", "高考", "焦虑", "紧张"]):
            return "exam_anxiety"
        elif any(kw in prompt_lower for kw in ["同学", "朋友", "社交", "聊天"]):
            return "social"
        elif any(kw in prompt_lower for kw in ["学习", "复习", "做题", "笔记"]):
            return "study"
        else:
            return "default"

    async def acompletion_batch(self, prompts: List[str], **kwargs) -> List[LLMResponse]:
        """批量补全 — 规则引擎无需网络，直接串行处理"""
        return [await self.acompletion(prompt, **kwargs) for prompt in prompts]
