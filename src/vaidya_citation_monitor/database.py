from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Paper

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    arxiv_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    authors_json TEXT NOT NULL,
    abstract TEXT NOT NULL,
    published TEXT,
    updated TEXT,
    arxiv_url TEXT NOT NULL,
    pdf_url TEXT NOT NULL,
    doi TEXT,
    categories_json TEXT NOT NULL,
    relevance_score REAL NOT NULL,
    relevance_reason TEXT NOT NULL,
    pdf_path TEXT,
    references_text TEXT,
    citation_status TEXT NOT NULL,
    cited_papers_json TEXT NOT NULL,
    suggested_action TEXT NOT NULL,
    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    papers_found INTEGER NOT NULL DEFAULT 0,
    papers_new INTEGER NOT NULL DEFAULT 0,
    error TEXT
);
"""


class Database:
    def __init__(self, path: Path) -> None:
        self.connection = sqlite3.connect(path)
        self.connection.executescript(SCHEMA)
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def start_run(self) -> int:
        cursor = self.connection.execute("INSERT INTO runs DEFAULT VALUES")
        self.connection.commit()
        return int(cursor.lastrowid)

    def finish_run(
        self,
        run_id: int,
        papers_found: int,
        papers_new: int,
        error: str | None = None,
    ) -> None:
        self.connection.execute(
            """
            UPDATE runs
            SET completed_at = CURRENT_TIMESTAMP,
                papers_found = ?,
                papers_new = ?,
                error = ?
            WHERE id = ?
            """,
            (papers_found, papers_new, error, run_id),
        )
        self.connection.commit()

    def contains(self, arxiv_id: str) -> bool:
        row = self.connection.execute(
            "SELECT 1 FROM papers WHERE arxiv_id = ?", (arxiv_id,)
        ).fetchone()
        return row is not None

    def list_papers(self) -> list[dict]:
        rows = self.connection.execute(
            """
            SELECT arxiv_id, title, authors_json, abstract, published, updated,
                   arxiv_url, pdf_url, doi, categories_json, relevance_score,
                   relevance_reason, citation_status, cited_papers_json,
                   suggested_action, first_seen_at, last_checked_at
            FROM papers
            ORDER BY published DESC, first_seen_at DESC
            """
        ).fetchall()
        columns = (
            "arxiv_id",
            "title",
            "authors",
            "abstract",
            "published",
            "updated",
            "arxiv_url",
            "pdf_url",
            "doi",
            "categories",
            "relevance_score",
            "relevance_reason",
            "citation_status",
            "cited_papers",
            "suggested_action",
            "first_seen_at",
            "last_checked_at",
        )
        papers = []
        for row in rows:
            paper = dict(zip(columns, row))
            for key in ("authors", "categories", "cited_papers"):
                paper[key] = json.loads(paper[key] or "[]")
            papers.append(paper)
        return papers

    def latest_run(self) -> dict | None:
        row = self.connection.execute(
            """
            SELECT started_at, completed_at, papers_found, papers_new, error
            FROM runs
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return None
        return dict(
            zip(
                ("started_at", "completed_at", "papers_found", "papers_new", "error"),
                row,
            )
        )

    def upsert(self, paper: Paper) -> None:
        self.connection.execute(
            """
            INSERT INTO papers (
                arxiv_id, title, authors_json, abstract, published, updated,
                arxiv_url, pdf_url, doi, categories_json, relevance_score,
                relevance_reason, pdf_path, references_text, citation_status,
                cited_papers_json, suggested_action
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(arxiv_id) DO UPDATE SET
                title = excluded.title,
                authors_json = excluded.authors_json,
                abstract = excluded.abstract,
                updated = excluded.updated,
                doi = excluded.doi,
                categories_json = excluded.categories_json,
                relevance_score = excluded.relevance_score,
                relevance_reason = excluded.relevance_reason,
                pdf_path = excluded.pdf_path,
                references_text = excluded.references_text,
                citation_status = excluded.citation_status,
                cited_papers_json = excluded.cited_papers_json,
                suggested_action = excluded.suggested_action,
                last_checked_at = CURRENT_TIMESTAMP
            """,
            (
                paper.arxiv_id,
                paper.title,
                json.dumps(paper.authors),
                paper.abstract,
                paper.published,
                paper.updated,
                paper.arxiv_url,
                paper.pdf_url,
                paper.doi,
                json.dumps(paper.categories),
                paper.relevance_score,
                paper.relevance_reason,
                paper.pdf_path,
                paper.references_text,
                paper.citation_status,
                json.dumps(paper.cited_papers),
                paper.suggested_action,
            ),
        )
        self.connection.commit()
