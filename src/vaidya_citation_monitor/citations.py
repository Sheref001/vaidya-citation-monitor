from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from .models import OwnedPaper


def normalize_text(value: str) -> str:
    value = value.lower().replace("–", "-").replace("—", "-")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def normalize_doi(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"^https?://(dx\.)?doi\.org/", "", value)
    return value.rstrip(".,;)")


def normalize_arxiv_id(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"^arxiv:\s*", "", value)
    value = value.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", value)


def load_owned_papers(path: Path) -> list[OwnedPaper]:
    if not path.exists():
        raise FileNotFoundError(
            f"Publication file not found: {path}. Copy my_papers.example.json "
            "to my_papers.json and fill in your publications."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        OwnedPaper(
            title=item["title"].strip(),
            authors=tuple(author.strip() for author in item.get("authors", [])),
            doi=normalize_doi(item.get("doi", "")),
            arxiv_id=normalize_arxiv_id(item.get("arxiv_id", "")),
        )
        for item in data
        if item.get("title", "").strip()
    ]


def _surname(author: str) -> str:
    normalized = normalize_text(author)
    return normalized.split()[-1] if normalized else ""


def _author_score(reference_text: str, authors: tuple[str, ...]) -> float:
    reference = normalize_text(reference_text)
    surnames = [_surname(author) for author in authors if _surname(author)]
    if not surnames:
        return 0.0
    return sum(surname in reference for surname in surnames) / len(surnames)


def _best_title_score(title: str, reference: str) -> float:
    title_tokens = normalize_text(title).split()
    reference_tokens = normalize_text(reference).split()
    if not title_tokens or not reference_tokens:
        return 0.0

    # Compare against similarly sized token windows rather than an entire
    # reference entry, which also contains authors, journal, pages, and IDs.
    minimum = max(3, len(title_tokens) - 3)
    maximum = min(len(reference_tokens), len(title_tokens) + 3)
    best = 0.0
    for size in range(minimum, maximum + 1):
        for start in range(0, len(reference_tokens) - size + 1):
            candidate = " ".join(reference_tokens[start : start + size])
            best = max(
                best,
                SequenceMatcher(None, " ".join(title_tokens), candidate).ratio(),
            )
    return best


def find_citations(
    references_text: str,
    papers: list[OwnedPaper],
    title_threshold: float,
    author_threshold: float,
) -> list[str]:
    if not references_text.strip():
        return []

    normalized_refs = normalize_text(references_text)
    references_lower = references_text.lower()
    cited: list[str] = []
    chunks = re.split(r"\n\s*(?:\[\d+\]|\d+[.)])\s*", references_text)

    for paper in papers:
        if paper.doi and normalize_doi(paper.doi) in references_lower:
            cited.append(paper.title)
            continue
        if paper.arxiv_id and re.search(
            rf"(?<![a-z0-9])(?:arxiv:\s*)?{re.escape(paper.arxiv_id)}"
            rf"(?:v\d+)?(?![a-z0-9])",
            references_lower,
        ):
            cited.append(paper.title)
            continue

        normalized_title = normalize_text(paper.title)
        if normalized_title and normalized_title in normalized_refs:
            cited.append(paper.title)
            continue

        for chunk in chunks:
            title_score = _best_title_score(paper.title, chunk)
            if (
                title_score >= title_threshold
                and _author_score(chunk, paper.authors) >= author_threshold
            ):
                cited.append(paper.title)
                break

    return cited
