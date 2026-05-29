from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from ..models import Conference, PaperSummary


def write_report(
    *,
    output_dir: Path,
    conf: Conference,
    topic: str,
    total_papers: int,
    summaries: list[PaperSummary],
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"{conf.key}__{slugify(topic)}__{today}.md"
    path = output_dir / filename
    path.write_text(
        render_report(conf=conf, topic=topic, total_papers=total_papers, summaries=summaries),
        encoding="utf-8",
    )
    return path


def render_report(
    *,
    conf: Conference,
    topic: str,
    total_papers: int,
    summaries: list[PaperSummary],
) -> str:
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"# {conf.name} × 主题: {topic}",
        "",
        f"生成时间: {generated_at}  |  筛选自 {total_papers} 篇，展示 Top {len(summaries)}",
        "",
    ]

    for idx, summary in enumerate(summaries, start=1):
        ranked = summary.ranked
        paper = ranked.paper
        authors = ", ".join(paper.authors) if paper.authors else "Unknown"
        links = _links(paper.pdf_url, paper.source_url)
        lines.extend(
            [
                f"## {idx}. {paper.title}  (相关度 {ranked.score:.2f})",
                "",
                f"**作者**: {authors}",
                "",
                f"**链接**: {links}",
                "",
            ]
        )
        if summary.error:
            lines.extend(["### 总结失败", "", summary.error, ""])
        else:
            lines.extend([summary.summary, ""])
        lines.extend(["---", ""])

    return "\n".join(lines).rstrip() + "\n"


def slugify(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", value)
    value = value.strip("-")
    return value[:80] or "topic"


def _links(pdf_url: str, source_url: str) -> str:
    parts = []
    if pdf_url:
        parts.append(f"[PDF]({pdf_url})")
    if source_url:
        parts.append(f"[Source]({source_url})")
    return "  |  ".join(parts) if parts else "N/A"
