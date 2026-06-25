# vaidya-citation-monitor

A local, once-per-day arXiv monitor for papers related to Vaidya spacetime,
radiating and dynamical black holes, trapping horizons, shadows, quasinormal
modes, Israel coordinates, and maximal extensions.

The program:

- queries the official arXiv API for the configured topics;
- deduplicates papers by version-independent arXiv ID;
- stores paper metadata and run history in SQLite;
- assigns a transparent keyword-based relevance score from title and abstract;
- downloads PDFs only above the configured relevance threshold;
- attempts to extract the References/Bibliography section;
- checks citations using DOI, arXiv ID, normalized title, and author surnames;
- writes a Markdown report for newly discovered papers;
- creates a collegial draft email only when a paper is highly relevant and no
  citation was detected.

It never sends email.

## GitHub web dashboard

The repository includes a GitHub Pages dashboard and a GitHub Actions web form:

- `.github/workflows/monitor.yml` runs every day at 05:15 UTC (08:15 Cairo
  during UTC+3) and can also be started manually from the Actions tab.
- The manual **Run workflow** form accepts the lookback period and both
  relevance thresholds.
- Each run tests the project, checks arXiv, preserves the SQLite database in
  the Actions cache, uploads a downloadable database/report artifact, and
  deploys the searchable dashboard to GitHub Pages.
- `web/` contains the dashboard source. The generated `site/` directory is not
  committed.

After pushing the repository:

1. Open **Settings → Pages** and choose **GitHub Actions** as the source.
2. Optionally open **Settings → Secrets and variables → Actions → Variables**
   and add `CONTACT_EMAIL` to override the configured institutional address.
3. Open **Actions → Run citation monitor → Run workflow** for the first run.

The Pages dashboard’s **Run a new search** button opens this secure GitHub
Actions form. A static Pages site cannot safely start privileged workflows
directly without exposing an access token.

## Requirements

- Python 3.10 or newer
- Network access to `export.arxiv.org` and `arxiv.org`

PDF reference extraction is best-effort. Scanned PDFs, unusual layouts, and
multi-column extraction can produce an `unknown` citation status. Treat
`no_citation_detected` as a prompt for human review, not definitive proof.

## Setup

```bash
cd "/Users/sheref/Downloads/Research/citations watcher/vaidya-citation-monitor"
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
cp .env.example .env
cp my_papers.example.json my_papers.json
```

Edit `.env` and set a real contact address in `ARXIV_USER_AGENT`. Then replace
the sample records in `my_papers.json` with your publication metadata:

```json
[
  {
    "title": "Exact paper title",
    "authors": ["Sheref Nasereldin", "Coauthor Name"],
    "doi": "10.1103/PhysRevD.xx.xxxxxx",
    "arxiv_id": "2401.01234"
  }
]
```

Include all identifiers you know. DOI and arXiv ID matches are more reliable
than fuzzy title/author matching.

## Run once

```bash
vaidya-citation-monitor --project-root "$PWD" --verbose
```

Outputs:

- SQLite database: `data/citations.db`
- downloaded PDFs: `data/pdfs/`
- daily Markdown report: `reports/YYYY-MM-DD_vaidya_citation_report.md`

The monitor searches a configurable recent window (three days by default), but
reports only arXiv IDs not already stored in SQLite. The overlap prevents papers
from being missed if one scheduled run fails.

## Run once per day

The application deliberately runs once and exits. Use the operating system's
scheduler so failures remain visible and controllable.

### cron (Linux/macOS)

This project includes `vaidya-citation-monitor.crontab`. Install it with:

```bash
crontab vaidya-citation-monitor.crontab
```

This runs daily at 08:15 in the machine's local timezone. Keep the machine
awake and connected at that time. Confirm the installed schedule with
`crontab -l`.

### systemd timer (Linux)

For servers, create a oneshot service calling:

```bash
/absolute/path/.venv/bin/vaidya-citation-monitor --project-root /absolute/path
```

and a timer with `OnCalendar=daily` plus `Persistent=true`.

## Configuration

All runtime settings are environment variables loaded from `.env`:

| Variable | Purpose | Default |
|---|---|---|
| `ARXIV_USER_AGENT` | Identifies the client and provides contact information | placeholder |
| `MY_PAPERS_FILE` | JSON publication list | `my_papers.json` |
| `DATABASE_PATH` | SQLite path | `data/citations.db` |
| `PDF_DIR` | PDF directory | `data/pdfs` |
| `REPORT_DIR` | report directory | `reports` |
| `RELEVANCE_THRESHOLD` | minimum score for PDF download | `5.0` |
| `HIGH_RELEVANCE_THRESHOLD` | minimum score for an email draft | `8.0` |
| `MAX_RESULTS_PER_QUERY` | arXiv results per topic | `25` |
| `LOOKBACK_DAYS` | overlapping search window | `3` |
| `REQUEST_TIMEOUT_SECONDS` | HTTP timeout | `45` |
| `ARXIV_DELAY_SECONDS` | pause between API topic queries | `3` |
| `TITLE_MATCH_THRESHOLD` | fuzzy title threshold | `0.84` |
| `AUTHOR_MATCH_THRESHOLD` | surname-match fraction | `0.75` |
| `YOUR_NAME` | draft signature | `Your Name` |
| `YOUR_AFFILIATION` | optional draft signature line | empty |

## Relevance scoring

The scorer uses explicit phrase weights. Title matches receive 1.6 times the
abstract weight. Strong terms such as `Vaidya spacetime`, `Vaidya metric`, and
`Israel coordinates` score most heavily; related context such as photon
spheres and apparent horizons adds a smaller bonus. The report records every
matched reason so the score is auditable.

## Citation matching limitations

The checker uses, in order:

1. exact normalized DOI;
2. exact version-independent arXiv ID;
3. exact normalized title;
4. fuzzy title plus author-surname matching.

Automatic bibliography extraction and matching can produce false negatives or
false positives. Always inspect the PDF before using a draft email. The draft
contains a placeholder for the most relevant citation because choosing which
of your papers to suggest is a scholarly judgment, not a safe automatic step.

## Tests

```bash
python -m unittest discover -s tests -v
```
