from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests

from .models import Paper

API_URL = "https://export.arxiv.org/api/query"
ATOM = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def _text(node: ET.Element, path: str) -> str:
    child = node.find(path, ATOM)
    return " ".join((child.text or "").split()) if child is not None else ""


def normalize_arxiv_id(value: str) -> str:
    value = value.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", value, flags=re.IGNORECASE)


class ArxivClient:
    def __init__(
        self,
        user_agent: str,
        timeout: int = 45,
        delay_seconds: float = 3.0,
    ) -> None:
        self.timeout = timeout
        self.delay_seconds = delay_seconds
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def search_topics(
        self,
        topics: tuple[str, ...],
        max_results: int,
        lookback_days: int,
    ) -> list[Paper]:
        papers: dict[str, Paper] = {}
        cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)

        for index, topic in enumerate(topics):
            query = f'all:"{topic}"'
            params = urlencode(
                {
                    "search_query": query,
                    "start": 0,
                    "max_results": max_results,
                    "sortBy": "submittedDate",
                    "sortOrder": "descending",
                }
            )
            response = self.session.get(
                f"{API_URL}?{params}",
                timeout=self.timeout,
            )
            response.raise_for_status()
            for paper in self._parse_feed(response.content):
                try:
                    published = datetime.fromisoformat(
                        paper.published.replace("Z", "+00:00")
                    )
                except ValueError:
                    published = cutoff
                if published >= cutoff:
                    papers[paper.arxiv_id] = paper
            if index < len(topics) - 1:
                time.sleep(self.delay_seconds)

        return sorted(papers.values(), key=lambda item: item.published, reverse=True)

    @staticmethod
    def _parse_feed(content: bytes) -> list[Paper]:
        root = ET.fromstring(content)
        papers: list[Paper] = []
        for entry in root.findall("atom:entry", ATOM):
            entry_url = _text(entry, "atom:id")
            links = {
                link.attrib.get("title", link.attrib.get("rel", "")): link.attrib.get(
                    "href", ""
                )
                for link in entry.findall("atom:link", ATOM)
            }
            doi = _text(entry, "arxiv:doi")
            papers.append(
                Paper(
                    arxiv_id=normalize_arxiv_id(entry_url),
                    title=_text(entry, "atom:title"),
                    authors=[
                        _text(author, "atom:name")
                        for author in entry.findall("atom:author", ATOM)
                    ],
                    abstract=_text(entry, "atom:summary"),
                    published=_text(entry, "atom:published"),
                    updated=_text(entry, "atom:updated"),
                    arxiv_url=links.get("alternate", entry_url),
                    pdf_url=links.get("pdf", f"https://arxiv.org/pdf/{normalize_arxiv_id(entry_url)}"),
                    doi=doi,
                    categories=[
                        category.attrib.get("term", "")
                        for category in entry.findall("atom:category", ATOM)
                    ],
                )
            )
        return papers

