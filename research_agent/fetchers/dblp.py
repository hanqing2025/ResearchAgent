from __future__ import annotations

from collections.abc import Iterable

from ..models import Conference, Paper
from .base import BaseFetcher


class DBLPFetcher(BaseFetcher):
    api_url = "https://dblp.org/search/publ/api"

    def fetch(self, conf: Conference) -> Iterable[Paper]:
        stream = conf.params["dblp_stream"]
        year = conf.params["year"]
        query = f"stream:{stream}: year:{year}:"
        data = self.get_json(
            self.api_url,
            params={"q": query, "format": "json", "h": 1000},
            headers={"User-Agent": "research-agent/0.1"},
        )
        hits = data.get("result", {}).get("hits", {}).get("hit", [])
        if isinstance(hits, dict):
            hits = [hits]

        for hit in hits:
            info = hit.get("info", {})
            title = _strip_trailing_period(info.get("title", ""))
            source_id = info.get("key") or info.get("url") or title
            authors = _parse_authors(info.get("authors", {}))
            ee = info.get("ee", "")
            pdf_url = ee if isinstance(ee, str) and ee.endswith(".pdf") else ""
            source_url = info.get("url") or (ee if isinstance(ee, str) else "")
            if title:
                yield Paper.from_source(
                    conf=conf.key,
                    source="dblp",
                    source_id=source_id,
                    title=title,
                    authors=authors,
                    abstract="",
                    pdf_url=pdf_url,
                    source_url=source_url,
                    year=int(info.get("year") or year),
                )


def _parse_authors(raw: dict) -> list[str]:
    author = raw.get("author") if isinstance(raw, dict) else raw
    if not author:
        return []
    if isinstance(author, str):
        return [author]
    if isinstance(author, dict):
        return [str(author.get("text") or author.get("$") or "").strip()]
    authors = []
    for item in author:
        if isinstance(item, str):
            authors.append(item)
        elif isinstance(item, dict):
            authors.append(str(item.get("text") or item.get("$") or "").strip())
    return [name for name in authors if name]


def _strip_trailing_period(title: str) -> str:
    title = " ".join(title.split())
    return title[:-1] if title.endswith(".") else title
