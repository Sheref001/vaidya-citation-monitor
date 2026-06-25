from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .config import Config
from .monitor import run_monitor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check arXiv for Vaidya-related papers and generate a report."
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Directory containing .env (default: current directory).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable informational logging.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    config = Config.from_env(args.project_root)
    report_path, papers = run_monitor(config)
    print(f"Report: {report_path}")
    print(f"New papers: {len(papers)}")


if __name__ == "__main__":
    main()

