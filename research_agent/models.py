from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha1


def make_uid(source: str, source_id: str) -> str:
    raw = f"{source}:{source_id}".encode("utf-8")
    return sha1(raw).hexdigest()


@dataclass(frozen=True)
class Conference:
    key: str
    name: str
    fetcher: str
    params: dict
    enrich_with: str | None = None


@dataclass
class Paper:
    uid: str
    conf: str
    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    pdf_url: str = ""
    source: str = ""
    source_id: str = ""
    source_url: str = ""
    year: int | None = None
    fetched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @classmethod
    def from_source(
        cls,
        *,
        conf: str,
        source: str,
        source_id: str,
        title: str,
        authors: list[str] | None = None,
        abstract: str = "",
        pdf_url: str = "",
        source_url: str = "",
        year: int | None = None,
    ) -> "Paper":
        return cls(
            uid=make_uid(source, source_id),
            conf=conf,
            title=clean_text(title),
            authors=authors or [],
            abstract=clean_text(abstract),
            pdf_url=pdf_url,
            source=source,
            source_id=source_id,
            source_url=source_url,
            year=year,
        )


@dataclass
class RankedPaper:
    paper: Paper
    score: float


@dataclass
class PaperSummary:
    ranked: RankedPaper
    summary: str
    error: str | None = None


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(str(value).split())
