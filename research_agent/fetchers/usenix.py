from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..models import Conference, Paper
from .base import BaseFetcher


class USENIXFetcher(BaseFetcher):
    base_url = "https://www.usenix.org"

    def fetch(self, conf: Conference) -> Iterable[Paper]:
        slug = conf.params["slug"]
        year = conf.params.get("year")
        url = f"{self.base_url}/conference/{slug}/technical-sessions"
        html = self.get_text(url, headers={"User-Agent": "research-agent/0.1"})
        soup = BeautifulSoup(html, "html.parser")

        seen: set[str] = set()
        for link in soup.select("a[href*='/conference/'][href*='/presentation/']"):
            href = link.get("href") or ""
            title = " ".join(link.get_text(" ", strip=True).split())
            if not title or href in seen:
                continue
            seen.add(href)
            page_url = urljoin(self.base_url, href)
            yield self._fetch_paper_page(conf.key, page_url, title, year)

    def _fetch_paper_page(self, conf_key: str, page_url: str, title: str, year: int | None) -> Paper:
        html = self.get_text(page_url, headers={"User-Agent": "research-agent/0.1"})
        soup = BeautifulSoup(html, "html.parser")
        h1 = soup.select_one("h1")
        if h1:
            title = " ".join(h1.get_text(" ", strip=True).split()) or title

        authors = []
        author_node = soup.select_one(".field-name-field-paper-people-text, .field-name-field-paper-people")
        if author_node:
            raw = author_node.get_text(" ", strip=True)
            authors = [part.strip() for part in raw.split(";") if part.strip()]

        abstract = ""
        abstract_node = soup.find(id="abstract") or soup.select_one(".field-name-field-paper-description")
        if abstract_node:
            abstract = " ".join(abstract_node.get_text(" ", strip=True).split())

        pdf_url = ""
        pdf_link = soup.select_one("a[href$='.pdf']")
        if pdf_link and pdf_link.get("href"):
            pdf_url = urljoin(self.base_url, pdf_link["href"])

        source_id = page_url.rstrip("/").split("/")[-1]
        return Paper.from_source(
            conf=conf_key,
            source="usenix",
            source_id=source_id,
            title=title,
            authors=authors,
            abstract=abstract,
            pdf_url=pdf_url,
            source_url=page_url,
            year=year,
        )
