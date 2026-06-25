from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


DEFAULT_TOPICS = (
    "Vaidya spacetime",
    "Vaidya metric",
    "radiating black holes",
    "null dust",
    "dynamical black holes",
    "trapping horizons",
    "black hole shadows in non-stationary spacetimes",
    "quasinormal modes in dynamical black-hole backgrounds",
    "Israel coordinates",
    "maximal extensions of Vaidya spacetime",
)


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


@dataclass(frozen=True)
class Config:
    project_root: Path
    database_path: Path
    pdf_dir: Path
    report_dir: Path
    my_papers_file: Path
    user_agent: str
    relevance_threshold: float
    high_relevance_threshold: float
    max_results_per_query: int
    lookback_days: int
    request_timeout_seconds: int
    arxiv_delay_seconds: float
    title_match_threshold: float
    author_match_threshold: float
    your_name: str
    your_affiliation: str
    topics: tuple[str, ...] = DEFAULT_TOPICS

    @classmethod
    def from_env(cls, project_root: Path | None = None) -> "Config":
        root = (project_root or Path.cwd()).resolve()
        load_dotenv(root / ".env")

        def resolve_path(name: str, default: str) -> Path:
            value = Path(os.getenv(name, default)).expanduser()
            return value if value.is_absolute() else root / value

        return cls(
            project_root=root,
            database_path=resolve_path("DATABASE_PATH", "data/citations.db"),
            pdf_dir=resolve_path("PDF_DIR", "data/pdfs"),
            report_dir=resolve_path("REPORT_DIR", "reports"),
            my_papers_file=resolve_path("MY_PAPERS_FILE", "my_papers.json"),
            user_agent=os.getenv(
                "ARXIV_USER_AGENT",
                "vaidya-citation-monitor/0.1 (contact: configure-in-.env)",
            ),
            relevance_threshold=_float("RELEVANCE_THRESHOLD", 5.0),
            high_relevance_threshold=_float("HIGH_RELEVANCE_THRESHOLD", 8.0),
            max_results_per_query=_int("MAX_RESULTS_PER_QUERY", 25),
            lookback_days=_int("LOOKBACK_DAYS", 3),
            request_timeout_seconds=_int("REQUEST_TIMEOUT_SECONDS", 45),
            arxiv_delay_seconds=_float("ARXIV_DELAY_SECONDS", 3.0),
            title_match_threshold=_float("TITLE_MATCH_THRESHOLD", 0.84),
            author_match_threshold=_float("AUTHOR_MATCH_THRESHOLD", 0.75),
            your_name=os.getenv("YOUR_NAME", "Your Name"),
            your_affiliation=os.getenv("YOUR_AFFILIATION", ""),
        )

    def ensure_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)

