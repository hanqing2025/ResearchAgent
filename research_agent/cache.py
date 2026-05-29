from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from .models import Paper

if TYPE_CHECKING:
    import numpy as np


class PaperCache:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "PaperCache":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def add_papers(self, papers: list[Paper]) -> int:
        if not papers:
            return 0
        before = self.conn.total_changes
        self.conn.executemany(
            """
            INSERT OR IGNORE INTO papers (
                uid, conf, title, authors_json, abstract, pdf_url,
                source, source_id, source_url, year, fetched_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    paper.uid,
                    paper.conf,
                    paper.title,
                    json.dumps(paper.authors, ensure_ascii=False),
                    paper.abstract,
                    paper.pdf_url,
                    paper.source,
                    paper.source_id,
                    paper.source_url,
                    paper.year,
                    paper.fetched_at,
                )
                for paper in papers
            ],
        )
        self.conn.commit()
        return self.conn.total_changes - before

    def list_papers(self, conf: str) -> list[Paper]:
        rows = self.conn.execute(
            "SELECT * FROM papers WHERE conf = ? ORDER BY title COLLATE NOCASE",
            (conf,),
        ).fetchall()
        return [self._row_to_paper(row) for row in rows]

    def count_papers(self, conf: str | None = None) -> int:
        if conf:
            row = self.conn.execute("SELECT count(*) AS n FROM papers WHERE conf = ?", (conf,)).fetchone()
        else:
            row = self.conn.execute("SELECT count(*) AS n FROM papers").fetchone()
        return int(row["n"])

    def get_embedding(self, uid: str, model: str) -> "np.ndarray | None":
        import numpy as np

        row = self.conn.execute(
            "SELECT dim, vec FROM embeddings WHERE uid = ? AND model = ?",
            (uid, model),
        ).fetchone()
        if not row:
            return None
        return np.frombuffer(row["vec"], dtype=np.float32, count=row["dim"])

    def set_embedding(self, uid: str, model: str, vector: "np.ndarray") -> None:
        import numpy as np

        vec = np.asarray(vector, dtype=np.float32)
        self.conn.execute(
            """
            INSERT OR REPLACE INTO embeddings (uid, model, dim, vec)
            VALUES (?, ?, ?, ?)
            """,
            (uid, model, int(vec.shape[0]), vec.tobytes()),
        )
        self.conn.commit()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS papers (
                uid TEXT PRIMARY KEY,
                conf TEXT NOT NULL,
                title TEXT NOT NULL,
                authors_json TEXT NOT NULL,
                abstract TEXT,
                pdf_url TEXT,
                source TEXT NOT NULL,
                source_id TEXT NOT NULL,
                source_url TEXT,
                year INTEGER,
                fetched_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_papers_conf ON papers(conf);

            CREATE TABLE IF NOT EXISTS embeddings (
                uid TEXT NOT NULL,
                model TEXT NOT NULL,
                dim INTEGER NOT NULL,
                vec BLOB NOT NULL,
                PRIMARY KEY (uid, model)
            );
            """
        )
        self.conn.commit()

    @staticmethod
    def _row_to_paper(row: sqlite3.Row) -> Paper:
        return Paper(
            uid=row["uid"],
            conf=row["conf"],
            title=row["title"],
            authors=json.loads(row["authors_json"]),
            abstract=row["abstract"] or "",
            pdf_url=row["pdf_url"] or "",
            source=row["source"],
            source_id=row["source_id"],
            source_url=row["source_url"] or "",
            year=row["year"],
            fetched_at=row["fetched_at"],
        )
