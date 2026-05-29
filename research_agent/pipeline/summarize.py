from __future__ import annotations

import asyncio

from ..models import PaperSummary, RankedPaper
from ..providers.llm import LLMClient


SYSTEM_PROMPT = """你是论文阅读助手。给定一篇论文的标题、作者、摘要，以及用户研究主题，产出结构化中文摘要：
1. 一句话定位：它在做什么。
2. 核心方法：2-3 句。
3. 与用户主题的相关性：1-2 句具体说明，不要套话。
4. 值得 follow-up 的点：可选，1 句。

严禁臆造未在摘要中出现的实验结果、数字或结论。"""


def summarize_ranked_papers(
    ranked: list[RankedPaper],
    *,
    topic: str,
    llm_client: LLMClient,
    max_tokens: int,
    concurrency: int = 8,
) -> list[PaperSummary]:
    return asyncio.run(
        _summarize_ranked_papers(
            ranked,
            topic=topic,
            llm_client=llm_client,
            max_tokens=max_tokens,
            concurrency=concurrency,
        )
    )


async def _summarize_ranked_papers(
    ranked: list[RankedPaper],
    *,
    topic: str,
    llm_client: LLMClient,
    max_tokens: int,
    concurrency: int,
) -> list[PaperSummary]:
    semaphore = asyncio.Semaphore(max(1, concurrency))

    async def one(item: RankedPaper) -> PaperSummary:
        async with semaphore:
            try:
                summary = await asyncio.to_thread(
                    llm_client.complete,
                    SYSTEM_PROMPT.format(topic=topic),
                    _user_prompt(item, topic),
                    max_tokens=max_tokens,
                )
                return PaperSummary(ranked=item, summary=summary.strip())
            except Exception as exc:
                return PaperSummary(ranked=item, summary="", error=str(exc))

    return await asyncio.gather(*(one(item) for item in ranked))


def _user_prompt(item: RankedPaper, topic: str) -> str:
    paper = item.paper
    authors = ", ".join(paper.authors) if paper.authors else "Unknown"
    abstract = paper.abstract or "No abstract available. Please only summarize from title and metadata."
    return f"""用户研究主题：{topic}

论文标题：{paper.title}
作者：{authors}
相关性分数：{item.score:.4f}
摘要：
{abstract}
"""
