from __future__ import annotations

import logging
from pathlib import Path

from .arxiv_client import ArxivClient
from .citations import find_citations, load_owned_papers
from .config import Config
from .database import Database
from .models import Paper
from .pdf_tools import download_pdf, extract_references
from .relevance import score_paper
from .reporting import write_report

LOGGER = logging.getLogger(__name__)


def _process_paper(paper: Paper, config: Config, owned_papers: list) -> Paper:
    paper.relevance_score, paper.relevance_reason = score_paper(paper)

    if paper.relevance_score < config.relevance_threshold:
        paper.citation_status = "not_checked_low_relevance"
        paper.suggested_action = "No action; retained as metadata only."
        return paper

    pdf_path = config.pdf_dir / f"{paper.arxiv_id.replace('/', '_')}.pdf"
    try:
        download_pdf(
            paper.pdf_url,
            pdf_path,
            config.user_agent,
            config.request_timeout_seconds,
        )
        paper.pdf_path = str(pdf_path)
        paper.references_text = extract_references(pdf_path)
    except Exception as exc:  # Continue the daily run if one PDF is malformed/unavailable.
        LOGGER.warning("PDF processing failed for %s: %s", paper.arxiv_id, exc)
        paper.citation_status = "unknown_pdf_or_extraction_failed"
        paper.suggested_action = "Manually inspect the paper and its references."
        return paper

    if not paper.references_text:
        paper.citation_status = "unknown_references_not_found"
        paper.suggested_action = "Manually inspect the paper's bibliography."
        return paper

    paper.cited_papers = find_citations(
        paper.references_text,
        owned_papers,
        config.title_match_threshold,
        config.author_match_threshold,
    )
    paper.citation_status = "cites_your_work" if paper.cited_papers else "no_citation_detected"

    if paper.cited_papers:
        paper.suggested_action = "No outreach needed; citation detected."
    elif paper.relevance_score >= config.high_relevance_threshold:
        paper.suggested_action = "Review and consider sending the draft email."
    else:
        paper.suggested_action = "Review if the topic is strategically important."
    return paper


def run_monitor(config: Config) -> tuple[Path, list[Paper]]:
    config.ensure_directories()
    owned_papers = load_owned_papers(config.my_papers_file)
    database = Database(config.database_path)
    run_id = database.start_run()
    found = 0
    new_count = 0

    try:
        client = ArxivClient(
            config.user_agent,
            config.request_timeout_seconds,
            config.arxiv_delay_seconds,
        )
        fetched = client.search_topics(
            config.topics,
            config.max_results_per_query,
            config.lookback_days,
        )
        found = len(fetched)
        processed: list[Paper] = []

        for paper in fetched:
            is_new = not database.contains(paper.arxiv_id)
            if is_new:
                new_count += 1
            processed_paper = _process_paper(paper, config, owned_papers)
            database.upsert(processed_paper)
            if is_new:
                processed.append(processed_paper)

        report_path = write_report(
            processed,
            config.report_dir,
            config.your_name,
            config.your_affiliation,
        )
        database.finish_run(run_id, found, new_count)
        return report_path, processed
    except Exception as exc:
        database.finish_run(run_id, found, new_count, str(exc))
        raise
    finally:
        database.close()

