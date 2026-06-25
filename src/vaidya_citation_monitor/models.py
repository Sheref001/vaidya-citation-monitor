from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Paper:
    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    published: str
    updated: str
    arxiv_url: str
    pdf_url: str
    doi: str = ""
    categories: list[str] = field(default_factory=list)
    relevance_score: float = 0.0
    relevance_reason: str = ""
    pdf_path: str = ""
    references_text: str = ""
    citation_status: str = "not_checked"
    cited_papers: list[str] = field(default_factory=list)
    suggested_action: str = ""


@dataclass(frozen=True)
class OwnedPaper:
    title: str
    authors: tuple[str, ...]
    doi: str = ""
    arxiv_id: str = ""

