from __future__ import annotations

import gzip
import re
from collections.abc import Iterable

from ..models import Conference, Paper
from .base import BaseFetcher


class ACLAnthologyFetcher(BaseFetcher):
    bib_url = "https://aclanthology.org/anthology+abstracts.bib.gz"

    def fetch(self, conf: Conference) -> Iterable[Paper]:
        venue = conf.params["venue"]
        year = int(conf.params["year"])
        raw = self.get_bytes(self.bib_url)
        text = gzip.decompress(raw).decode("utf-8", errors="replace")

        for key, fields in _parse_bib_entries(text):
            if not key.startswith(f"{year}.{venue}-"):
                continue
            title = _clean_bib_value(fields.get("title", ""))
            if not title:
                continue
            authors = [
                _clean_bib_value(part)
                for part in fields.get("author", "").split(" and ")
                if _clean_bib_value(part)
            ]
            url = _clean_bib_value(fields.get("url", ""))
            pdf_url = url.replace("/abs/", "/pdf/") + ".pdf" if "/abs/" in url else ""
            yield Paper.from_source(
                conf=conf.key,
                source="acl_anthology",
                source_id=key,
                title=title,
                authors=authors,
                abstract=_clean_bib_value(fields.get("abstract", "")),
                pdf_url=pdf_url,
                source_url=url,
                year=year,
            )


def _parse_bib_entries(text: str) -> Iterable[tuple[str, dict[str, str]]]:
    for match in re.finditer(r"@\w+\{([^,\s]+),(.*?)\n\}", text, re.DOTALL):
        key = match.group(1)
        body = match.group(2)
        fields = {}
        for field in re.finditer(r"\n\s*([\w-]+)\s*=\s*\{(.*?)\},?", body, re.DOTALL):
            fields[field.group(1).lower()] = field.group(2)
        yield key, fields


def _clean_bib_value(value: str) -> str:
    value = re.sub(r"\s+", " ", value or "").strip()
    value = value.replace("{", "").replace("}", "")
    return value
