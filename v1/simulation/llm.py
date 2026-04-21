from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass


class BaseLLM:
    provider: str = "base"

    def __init__(self) -> None:
        self.call_count = 0

    async def acompletion(self, prompt: str) -> str:
        raise NotImplementedError


class RuleBasedLLM(BaseLLM):
    """无外部依赖的本地占位 LLM。"""

    provider = "rule_based"

    def __init__(self) -> None:
        super().__init__()

    @staticmethod
    def _pick(prompt: str, options: list[str]) -> str:
        if not options:
            return ""
        idx = int(hashlib.md5(prompt.encode("utf-8")).hexdigest(), 16) % len(options)
        return options[idx]

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        p = prompt
        name = "我"
        if "你是" in p:
            try:
                name = p.split("你是", 1)[1].split("，", 1)[0]
            except Exception:
                name = "我"

        exam_ctx = any(k in p for k in ["月考", "期中", "一模", "二模", "高考"])
        has_future = "来自未来的记忆" in p
        high_anxiety = "anxiety=0.7" in p or "anxiety=0.8" in p or "anxiety=0.9" in p
        high_social = "social=0.7" in p or "social=0.8" in p or "social=0.9" in p
        low_discipline = "discipline=0.2" in p or "discipline=0.3" in p or "discipline=0.4" in p

        if has_future:
            options = [
                f"我是{name}，我先用25分钟重做昨天最错的数学题组，再写3条复盘，避免重蹈覆辙。",
                f"我是{name}，我今晚把英语错题按语法分类，只做两类薄弱点，防止再次失分。",
                f"我是{name}，我会先稳住情绪，按番茄钟完成物理专题，再记录一次卡点原因。",
            ]
            return self._pick(p, options)
        if exam_ctx and high_anxiety:
            options = [
                f"我是{name}，考前先做10分钟呼吸和公式默写，再做一套中等题，先把手感找回来。",
                f"我是{name}，我先把焦虑写成清单，只解最关键3题，避免被难题拖垮。",
            ]
            return self._pick(p, options)
        if high_social:
            options = [
                f"我是{name}，我先和同桌互讲一题化学大题，再独立完成同类题检验是否真懂。",
                f"我是{name}，我会先答疑30分钟，再锁定自己语文阅读错因，避免只顾别人。",
            ]
            return self._pick(p, options)
        if low_discipline:
            options = [
                f"我是{name}，我先关掉手机45分钟，只做数学填空12题，完成后再休息10分钟。",
                f"我是{name}，我把今天拆成三段任务，每段只做一科，先把最容易拖延的英语完成。",
            ]
            return self._pick(p, options)

        options = [
            f"我是{name}，我先完成今天最弱科目的错题复盘，再用30分钟做同类迁移题巩固。",
            f"我是{name}，我会先做一套限时训练，再按失分点回补知识，确保今天有可见进步。",
            f"我是{name}，我先把学习计划压缩为三件事，逐项打勾执行，避免低效熬时长。",
        ]
        return self._pick(p, options)


@dataclass
class OpenAICompatConfig:
    api_key: str
    base_url: str
    model: str
    temperature: float = 0.7
    max_tokens: int = 512
    timeout_seconds: int = 30


class OpenAICompatibleLLM(BaseLLM):
    provider = "openai"

    def __init__(self, cfg: OpenAICompatConfig) -> None:
        super().__init__()
        try:
            from openai import OpenAI
        except Exception as e:  # pragma: no cover
            raise RuntimeError("openai package is required for request_type=openai") from e
        self._cfg = cfg
        self._client = OpenAI(api_key=cfg.api_key, base_url=cfg.base_url)

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1

        def _call() -> str:
            resp = self._client.chat.completions.create(
                model=self._cfg.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self._cfg.temperature,
                max_tokens=self._cfg.max_tokens,
                timeout=self._cfg.timeout_seconds,
            )
            return (resp.choices[0].message.content or "").strip()

        return await asyncio.to_thread(_call)
