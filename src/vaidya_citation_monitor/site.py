from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .config import Config
from .database import Database
from .reporting import summarize_abstract


def build_site(config: Config, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    assets = config.project_root / "web"
    for name in ("index.html", "styles.css", "app.js"):
        shutil.copy2(assets / name, output_dir / name)

    database = Database(config.database_path)
    try:
        papers = database.list_papers()
        latest_run = database.latest_run()
    finally:
        database.close()

    for paper in papers:
        paper["abstract_summary"] = summarize_abstract(paper["abstract"])
        paper.pop("abstract", None)

    report_files = []
    reports_output = output_dir / "reports"
    reports_output.mkdir(exist_ok=True)
    for report in sorted(config.report_dir.glob("*.md"), reverse=True):
        shutil.copy2(report, reports_output / report.name)
        report_files.append(
            {"name": report.stem, "url": f"reports/{report.name}"}
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "latest_run": latest_run,
        "papers": papers,
        "reports": report_files,
        "configuration": {
            "topics": config.topics,
            "relevance_threshold": config.relevance_threshold,
            "high_relevance_threshold": config.high_relevance_threshold,
            "lookback_days": config.lookback_days,
        },
    }
    data_path = output_dir / "data.json"
    data_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return data_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the static GitHub Pages site.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("site"))
    args = parser.parse_args()
    config = Config.from_env(args.project_root)
    output = args.output
    if not output.is_absolute():
        output = config.project_root / output
    path = build_site(config, output)
    print(f"Site data: {path}")


if __name__ == "__main__":
    main()

