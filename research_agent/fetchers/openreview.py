from __future__ import annotations

from collections.abc import Iterable

from ..models import Conference, Paper
from .base import BaseFetcher, content_value


class OpenReviewFetcher(BaseFetcher):
    api_url = "https://api2.openreview.net/notes"

    def fetch(self, conf: Conference) -> Iterable[Paper]:
        venue_id = conf.params["venue_id"]
        year = conf.params.get("year")
        offset = 0
        limit = 1000

        while True:
            data = self.get_json(
                self.api_url,
                params={
                    "content.venueid": venue_id,
                    "limit": limit,
                    "offset": offset,
                },
            )
            notes = data.get("notes", [])
            if not notes:
                break

            for note in notes:
                paper = self._note_to_paper(conf.key, note, year)
                if paper.title:
                    yield paper

            if len(notes) < limit:
                break
            offset += limit

    def _note_to_paper(self, conf_key: str, note: dict, year: int | None) -> Paper:
        content = note.get("content", {})
        source_id = note.get("id") or note.get("forum") or content_value(content, "paperhash") or ""
        title = content_value(content, "title", "") or ""
        authors = content_value(content, "authors", []) or []
        if isinstance(authors, str):
            authors = [authors]
        abstract = content_value(content, "abstract", "") or ""
        forum_id = note.get("forum") or note.get("id") or source_id
        pdf_url = f"https://openreview.net/pdf?id={forum_id}" if forum_id else ""
        source_url = f"https://openreview.net/forum?id={forum_id}" if forum_id else ""
        return Paper.from_source(
            conf=conf_key,
            source="openreview",
            source_id=source_id,
            title=title,
            authors=list(authors),
            abstract=abstract,
            pdf_url=pdf_url,
            source_url=source_url,
            year=year,
        )
