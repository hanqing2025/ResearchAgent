from __future__ import annotations

import os
import time

from ..models import Paper
from .base import BaseFetcher


class SemanticScholarEnricher(BaseFetcher):
    api_url = "https://api.semanticscholar.org/graph/v1/paper/search"

    def fetch(self, _conf):
        raise NotImplementedError("SemanticScholarEnricher is only used through enrich().")

    def enrich(self, papers: list[Paper]) -> list[Paper]:
        headers = {}
        api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
        if api_key:
            headers["x-api-key"] = api_key

        enriched: list[Paper] = []
        for paper in papers:
            if paper.abstract and paper.pdf_url:
                enriched.append(paper)
                continue
            try:
                match = self._search_title(paper.title, headers)
            except Exception:
                enriched.append(paper)
                continue

            if match:
                paper.abstract = paper.abstract or match.get("abstract") or ""
                paper.source_url = paper.source_url or match.get("url") or ""
                paper.pdf_url = paper.pdf_url or _open_access_pdf(match)
                if not paper.authors:
                    paper.authors = [a.get("name", "") for a in match.get("authors", []) if a.get("name")]
            enriched.append(paper)
            time.sleep(0.2)
        return enriched

    def _search_title(self, title: str, headers: dict[str, str]) -> dict | None:
        data = self.get_json(
            self.api_url,
            params={
                "query": title,
                "limit": 1,
                "fields": "title,abstract,authors,url,openAccessPdf,year,externalIds",
            },
            headers=headers,
        )
        matches = data.get("data", [])
        if not matches:
            return None
        return matches[0]


def _open_access_pdf(match: dict) -> str:
    pdf = match.get("openAccessPdf") or {}
    if isinstance(pdf, dict):
        return pdf.get("url") or ""
    return ""
