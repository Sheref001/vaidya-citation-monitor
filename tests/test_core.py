from __future__ import annotations

import tempfile
import unittest
import json
from pathlib import Path

from vaidya_citation_monitor.citations import find_citations, load_owned_papers
from vaidya_citation_monitor.config import Config
from vaidya_citation_monitor.database import Database
from vaidya_citation_monitor.models import OwnedPaper, Paper
from vaidya_citation_monitor.relevance import score_paper
from vaidya_citation_monitor.reporting import draft_email
from vaidya_citation_monitor.site import build_site


class CoreTests(unittest.TestCase):
    def test_relevance_prefers_title_match(self) -> None:
        paper = Paper(
            arxiv_id="2601.00001",
            title="Photon spheres in Vaidya spacetime",
            authors=["A. Author"],
            abstract="We study a dynamical black hole and its trapping horizon.",
            published="2026-01-01T00:00:00Z",
            updated="2026-01-01T00:00:00Z",
            arxiv_url="https://arxiv.org/abs/2601.00001",
            pdf_url="https://arxiv.org/pdf/2601.00001",
        )
        score, reason = score_paper(paper)
        self.assertGreaterEqual(score, 8)
        self.assertIn("title mentions", reason)

    def test_exact_doi_citation(self) -> None:
        owned = [
            OwnedPaper(
                title="A maximal extension of Vaidya spacetime",
                authors=("S. Nasereldin",),
                doi="10.1234/example",
            )
        ]
        result = find_citations(
            "References\n[1] S. Nasereldin, doi:10.1234/example.",
            owned,
            0.84,
            0.75,
        )
        self.assertEqual(result, [owned[0].title])

    def test_versioned_arxiv_citation(self) -> None:
        owned = [
            OwnedPaper(
                title="A paper with an arXiv identifier",
                authors=("S. Nasereldin",),
                arxiv_id="2401.01234",
            )
        ]
        result = find_citations(
            "References\n[1] S. Nasereldin, arXiv:2401.01234v2.",
            owned,
            0.84,
            0.75,
        )
        self.assertEqual(result, [owned[0].title])

    def test_fuzzy_title_requires_author(self) -> None:
        owned = [
            OwnedPaper(
                title="Maximal extensions of the Vaidya spacetime",
                authors=("Sheref Nasereldin",),
            )
        ]
        result = find_citations(
            (
                "References\n[1] S. Nasereldin, Maximal extension of Vaidya "
                "space-time, Journal of Gravity (2025)."
            ),
            owned,
            0.75,
            0.75,
        )
        self.assertEqual(result, [owned[0].title])

    def test_email_contains_required_sentence(self) -> None:
        paper = Paper(
            arxiv_id="2601.00001",
            title="A relevant paper",
            authors=["A. Author"],
            abstract="Abstract.",
            published="",
            updated="",
            arxiv_url="",
            pdf_url="",
            relevance_reason="Vaidya spacetime",
        )
        self.assertIn(
            "Of course, please use your judgment as to whether this is relevant to cite.",
            draft_email(paper, "Researcher", ""),
        )

    def test_owned_paper_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "papers.json"
            path.write_text(
                '[{"title":"Paper","authors":["A. Person"],'
                '"doi":"https://doi.org/10.1/X","arxiv_id":"arXiv:2401.1v2"}]',
                encoding="utf-8",
            )
            papers = load_owned_papers(path)
            self.assertEqual(papers[0].doi, "10.1/x")
            self.assertEqual(papers[0].arxiv_id, "2401.1")

    def test_static_site_build(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "web").mkdir()
            for name in ("index.html", "styles.css", "app.js"):
                (root / "web" / name).write_text(name, encoding="utf-8")
            (root / "reports").mkdir()
            (root / "data").mkdir()
            (root / "my_papers.json").write_text("[]", encoding="utf-8")

            config = Config.from_env(root)
            database = Database(config.database_path)
            database.close()
            output = root / "site"
            data_path = build_site(config, output)
            payload = json.loads(data_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["papers"], [])
            self.assertTrue((output / "index.html").exists())


if __name__ == "__main__":
    unittest.main()
