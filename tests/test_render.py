import importlib.machinery
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


root = Path(__file__).resolve().parents[1]
script = root / "scripts" / "render"
loader = importlib.machinery.SourceFileLoader("render", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
render = importlib.util.module_from_spec(spec)
loader.exec_module(render)


class ArxivOrderingTests(unittest.TestCase):
    def test_orders_by_numeric_identifier_not_publication_date(self):
        papers = [
            {"arxiv": "2405.9999", "pubdate": "2026-01-01", "title": "Older"},
            {"arxiv": "2405.10000v2", "pubdate": "2024-01-01", "title": "Newer"},
            {"arxiv": "2406.00001", "pubdate": "2023-01-01", "title": "Newest"},
        ]
        ordered = sorted(papers, key=render.arxiv_sort_key, reverse=True)
        self.assertEqual([paper["title"] for paper in ordered], ["Newest", "Newer", "Older"])

    def test_missing_arxiv_id_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Missing or unsupported arXiv ID for: Paper"):
            render.arxiv_sort_key({"arxiv": None, "title": "Paper"})

    def test_all_generated_publication_lists_are_in_arxiv_order(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copytree(root / "data", path / "data")
            (path / "tex").mkdir()
            subprocess.run([sys.executable, "-B", str(script)], cwd=path, check=True)
            for name in ("first_author.tex", "pubs_ref.tex", "pubs_unref.tex"):
                self.assertFalse((path / "tex" / name).exists())
            for name in (
                "first_author_under_review.tex", "first_author_refereed.tex",
                "significant_author.tex", "collaboration_author.tex",
            ):
                with self.subTest(name=name):
                    contents = (path / "tex" / name).read_text()
                    ids = re.findall(r"\\arxiv\{([^}]+)\}", contents)
                    keys = [tuple(map(int, arxiv_id.split("."))) for arxiv_id in ids]
                    self.assertEqual(keys, sorted(keys, reverse=True))

    def test_collaboration_entries_show_only_first_author_and_et_al(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copytree(root / "data", path / "data")
            (path / "tex").mkdir()
            subprocess.run([sys.executable, "-B", str(script)], cwd=path, check=True)
            papers = {
                paper["arxiv"]: paper
                for paper in json.loads((path / "data" / "pubs.json").read_text())
                if paper.get("arxiv")
            }
            entries = render.role_utils.load_papers(path / "tex" / "collaboration_author.tex")
            self.assertTrue(entries)
            for entry in entries:
                paper = papers[render.role_utils.paper_arxiv_id(entry)]
                with self.subTest(arxiv=paper["arxiv"]):
                    self.assertTrue(entry.startswith(
                        r"\item " + paper["authors"][0] + r"; \etal, "
                    ))
                    self.assertNotIn(r"incl.\ \textbf{A. Anand}", entry)


class PublicationFormattingTests(unittest.TestCase):
    def setUp(self):
        self.paper = {
            "authors": ["Anand, A.", "Other, Author"],
            "year": "2025",
            "title": "A $C\\,IV$ study",
            "doi": "10.1234/example",
            "pub": "The Astrophysical Journal",
            "volume": "990",
            "page": "151",
            "arxiv": "2501.12345",
            "citations": 2,
            "url": "https://ui.adsabs.harvard.edu/abs/example",
            "doctype": "article",
        }

    def test_formatting_is_repeatable_and_does_not_mutate_authors(self):
        authors_before = list(self.paper["authors"])
        first = render.format_pub(self.paper)
        second = render.format_pub(self.paper)
        self.assertEqual(first, second)
        self.assertEqual(self.paper["authors"], authors_before)
        self.assertIn(r"\textbf{Anand, Abhijeet}", first)

    def test_citation_counts_are_pandoc_supported_and_pluralized(self):
        formatted = render.format_pub(self.paper)
        self.assertIn(
            r"\href{https://ui.adsabs.harvard.edu/abs/example}{2 citations}",
            formatted,
        )
        self.assertNotIn(r"\citecount", formatted)

        self.paper["citations"] = 1
        formatted = render.format_pub(self.paper)
        self.assertIn(
            r"\href{https://ui.adsabs.harvard.edu/abs/example}{1 citation}",
            formatted,
        )

    def test_publication_status_is_appended_without_inventing_journal_doi(self):
        self.paper.update(
            doi=None,
            volume=None,
            page=None,
            status="accepted in ApJ",
        )
        formatted = render.format_pub(self.paper)
        self.assertIn("The Astrophysical Journal", formatted)
        self.assertIn(r"\arxiv{2501.12345}", formatted)
        self.assertNotIn(r"\doi{", formatted)
        self.assertTrue(formatted.endswith(r"\textit{(accepted in ApJ)}"))

    def test_under_review_csv_displays_only_abbreviated_journal(self):
        self.paper.update(doctype="eprint", pub="arXiv e-prints",
                          volume=None, page="arXiv:2501.12345")
        for journal in ("MNRAS", "ApJ", "AJ"):
            with self.subTest(journal=journal):
                overlaid = render.apply_under_review_metadata(
                    [self.paper], {"2501.12345": journal}
                )[0]
                formatted = render.format_pub(overlaid)
                self.assertTrue(formatted.endswith(r"\textit{(under review " + journal + ")}"))
                self.assertNotIn("(preprint)", formatted)
                self.assertNotIn("arXiv:2501.12345", formatted)
                self.assertIn(r"\arxiv{2501.12345}", formatted)
        self.assertEqual(self.paper["pub"], "arXiv e-prints")

    def test_under_review_csv_does_not_override_published_record(self):
        overlaid = render.apply_under_review_metadata(
            [self.paper], {"2501.12345": "MNRAS"}
        )[0]
        self.assertEqual(overlaid, self.paper)
        self.assertIn("The Astrophysical Journal", render.format_pub(overlaid))

    def test_under_review_csv_rejects_invalid_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "under_review_papers.csv"
            for content in (
                "arxiv,journal\n2501.12345,\n",
                "arxiv,journal\n2501.12345,MNRAS\n2501.12345,AJ\n",
                "arxiv,name\n2501.12345,MNRAS\n",
            ):
                with self.subTest(content=content):
                    path.write_text(content)
                    with self.assertRaises(ValueError):
                        render.load_under_review_papers(path)

    def test_journal_metrics_are_opt_in_and_missing_values_are_omitted(self):
        metrics = render.load_journal_details(
            root / "data" / "journal_impact_scopus.csv"
        )
        without_metrics = render.format_pub(self.paper, metrics)
        with_metrics = render.format_pub(self.paper, metrics, True)
        self.assertNotIn("Impact factor:", without_metrics)
        self.assertIn("Impact factor: 5.7", with_metrics)
        self.assertIn("Scopus quartile: Q1", with_metrics)

        self.paper["pub"] = "Unlisted Journal"
        missing = render.format_pub(self.paper, metrics, True)
        self.assertNotIn("Impact factor:", missing)
        self.assertNotIn("Quartile:", missing)

    def test_h_index_uses_one_based_ranks_and_handles_zero_citations(self):
        self.assertEqual(render.calculate_h_index([0, 0, 0]), 0)
        self.assertEqual(render.calculate_h_index([100, 4, 3, 1, 0]), 3)

    def test_render_preserves_editable_summary_and_refreshes_summary_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copytree(root / "data", path / "data")
            papers_path = path / "data" / "pubs.json"
            papers = json.loads(papers_path.read_text())
            role_ids = {
                key for filename in ("first_author_roles.tex", "significant_roles.tex")
                for key, _ in render.role_utils.load_roles(root / "tex" / filename)
            }
            remove_index = next(
                index for index, paper in enumerate(papers)
                if paper["doctype"] == "article"
                and paper.get("arxiv") not in role_ids
                and not render.is_self_author(paper["authors"][0])
            )
            papers.pop(remove_index)
            papers_path.write_text(json.dumps(papers))
            output = path / "tex"
            output.mkdir()
            summary_path = output / "pubs_summary.tex"
            summary_path.write_text("Custom publication summary\n")

            render.render(output, data_dir=path)

            self.assertEqual(summary_path.read_text(), "Custom publication summary\n")
            relevant = [
                paper for paper in papers
                if paper["doctype"] in ("article", "eprint")
                and paper["pub"] != "Zenodo Software Release"
            ]
            counts = (output / "pub_cites.tex").read_text()
            self.assertIn(r"\def\npublications{" + str(len(relevant)) + "}", counts)
            refereed = sum(paper["doctype"] == "article" for paper in relevant)
            self.assertIn(r"\def\nrefereed{" + str(refereed) + "}", counts)
            citation_summary = (
                r"\def\citationsummary{\textbf{Citations:} first-author papers: "
                r"\firstcites; significant-contribution papers: \sigcites; "
                r"DESI collaboration papers: \collabcites; total: \totalcites; "
                r"$h$-index: \hindex\ (all papers).}"
            )
            self.assertTrue(counts.rstrip().endswith(citation_summary))


if __name__ == "__main__":
    unittest.main()
