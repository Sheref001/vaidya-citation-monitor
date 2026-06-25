from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .models import Paper


def summarize_abstract(abstract: str, max_sentences: int = 2) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(abstract.split()))
    return " ".join(sentences[:max_sentences]).strip()


def draft_email(paper: Paper, your_name: str, affiliation: str) -> str:
    authors = paper.authors[0] if paper.authors else "Authors"
    affiliation_line = f"\n{affiliation}" if affiliation else ""
    return f"""Subject: Possible related work for “{paper.title}”

Dear {authors} and colleagues,

I enjoyed reading your recent preprint, “{paper.title}.” Its discussion of {paper.relevance_reason.lower()} appears closely connected to some work of mine in this area.

I wanted to share the reference in case it is useful for a future revision:

[Insert the full citation for the most relevant paper here.]

Of course, please use your judgment as to whether this is relevant to cite.

Best regards,
{your_name}{affiliation_line}
"""


def write_report(
    papers: list[Paper],
    report_dir: Path,
    your_name: str,
    affiliation: str,
) -> Path:
    timestamp = datetime.now().astimezone()
    path = report_dir / f"{timestamp:%Y-%m-%d}_vaidya_citation_report.md"
    lines = [
        f"# Vaidya citation monitor — {timestamp:%Y-%m-%d}",
        "",
        f"Generated: {timestamp.isoformat(timespec='seconds')}",
        "",
    ]

    if not papers:
        lines.extend(["No new matching arXiv papers were found.", ""])

    for paper in papers:
        lines.extend(
            [
                f"## {paper.title}",
                "",
                f"- **Authors:** {', '.join(paper.authors)}",
                f"- **arXiv:** [{paper.arxiv_id}]({paper.arxiv_url})",
                f"- **Published:** {paper.published}",
                f"- **Abstract summary:** {summarize_abstract(paper.abstract)}",
                f"- **Relevance score:** {paper.relevance_score:.2f}",
                f"- **Reason for relevance:** {paper.relevance_reason}",
                f"- **Citation status:** {paper.citation_status}",
                (
                    f"- **Detected citations:** {', '.join(paper.cited_papers)}"
                    if paper.cited_papers
                    else "- **Detected citations:** None"
                ),
                f"- **Suggested action:** {paper.suggested_action}",
                "",
            ]
        )
        if paper.suggested_action == "Review and consider sending the draft email.":
            lines.extend(
                [
                    "<details>",
                    "<summary>Draft collegial email (not sent)</summary>",
                    "",
                    "```text",
                    draft_email(paper, your_name, affiliation).rstrip(),
                    "```",
                    "",
                    "</details>",
                    "",
                ]
            )

    path.write_text("\n".join(lines), encoding="utf-8")
    return path

