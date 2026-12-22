import importlib.machinery
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load_script(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / "scripts" / filename))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


update = load_script("publication_update", "update-astro-pubs")
render = load_script("publication_render", "render")


def ads_record(**changes):
    fields = {
        "author": ["Anand, Abhijeet", "Other, Author"],
        "title": ["Original title"],
        "year": "2026",
        "pubdate": "2026-09-01",
        "pub": "arXiv e-prints",
        "doi": ["10.48550/arXiv.2609.26794"],
        "volume": None,
        "page": ["arXiv:2609.26794"],
        "identifier": ["arXiv:2609.26794"],
        "doctype": "eprint",
        "citation_count": 0,
        "bibcode": "2026arXiv260926794A",
    }
    fields.update(changes)
    return types.SimpleNamespace(**fields)


class PublicationTransitionTests(unittest.TestCase):
    def test_manual_acceptance_survives_without_overwriting_ads_doi(self):
        accepted = {
            "arxiv": "2609.26794",
            "doctype": "article",
            "doi": None,
            "page": None,
            "pub": "The Astrophysical Journal",
            "status": "accepted in ApJ",
            "volume": None,
        }
        eprint = {
            "arxiv": "2609.26794",
            "doctype": "eprint",
            "doi": "10.48550/arXiv.2609.26794",
            "page": "arXiv:2609.26794",
            "pub": "arXiv e-prints",
            "volume": None,
        }

        updated = update.preserve_manual_status([eprint], [accepted])[0]

        self.assertEqual(updated["doctype"], "article")
        self.assertEqual(updated["pub"], "The Astrophysical Journal")
        self.assertEqual(updated["status"], "accepted in ApJ")
        self.assertEqual(updated["doi"], eprint["doi"])
        self.assertIsNone(updated["volume"])

        journal = {
            **eprint,
            "doctype": "article",
            "doi": "10.1234/journal",
            "page": "42",
            "volume": "1000",
        }
        updated_journal = update.preserve_manual_status([journal], [accepted])[0]
        self.assertEqual(updated_journal["doi"], "10.1234/journal")
        self.assertEqual(updated_journal["volume"], "1000")
        self.assertEqual(updated_journal["status"], "accepted in ApJ")

    def test_ads_journal_record_moves_first_author_and_updates_counts(self):
        preprint = ads_record()
        published = ads_record(
            title=["Revised journal title"],
            pubdate="2027-01-01",
            pub="The Astrophysical Journal",
            doi=["10.1234/journal"],
            volume="1000",
            page=["42"],
            doctype="article",
            bibcode="2027ApJ..1000...42A",
        )
        fake_ads = types.SimpleNamespace(SearchQuery=lambda **kwargs: iter(records))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "data").mkdir()
            shutil.copy(ROOT / "data" / "journal_impact_scopus.csv", path / "data")
            output = path / "tex"
            output.mkdir()
            summary = output / "pubs_summary.tex"
            summary.write_text((ROOT / "tex" / "pubs_summary.tex").read_text())
            original_summary = summary.read_text()
            self.assertIn(r"\firstreviewsummary", original_summary)
            self.assertIn(r"\nfirstrefereed", original_summary)
            self.assertIn(r"\nrefereed", original_summary)

            for records, expected_review, expected_refereed in (
                ([preprint], 1, 0),
                ([preprint, published], 0, 1),
                ([published, preprint], 0, 1),
            ):
                with self.subTest(records=len(records), first=records[0].doctype):
                    with patch.dict("sys.modules", {"ads": fake_ads}):
                        papers = update.remove_arxiv_duplicates(
                            update.fix_latex_typesetting(update.get_papers("Anand, Abhijeet"))
                        )
                    (path / "data" / "pubs.json").write_text(json.dumps(papers))
                    render.render(output, data_dir=path)

                    counts = (output / "pub_cites.tex").read_text()
                    self.assertIn(r"\def\nfirstreview{" + str(expected_review) + "}", counts)
                    if expected_review:
                        self.assertIn(r"\def\firstreviewsummary{, with \textbf{\nfirstreview}\ under review}", counts)
                        self.assertIn(r"\def\firstreviewsection#1{\subsection*", counts)
                    else:
                        self.assertIn(r"\def\firstreviewsummary{}", counts)
                        self.assertIn(r"\def\firstreviewsection#1{}", counts)
                    self.assertIn(r"\def\nfirstrefereed{" + str(expected_refereed) + "}", counts)
                    self.assertIn(r"\def\nrefereed{" + str(expected_refereed) + "}", counts)
                    self.assertIn(r"\def\npublications{1}", counts)
                    self.assertEqual(summary.read_text(), original_summary)
                    review = (output / "first_author_under_review.tex").read_text()
                    refereed = (output / "first_author_refereed.tex").read_text()
                    self.assertEqual(bool(review), bool(expected_review))
                    self.assertEqual(bool(refereed), bool(expected_refereed))
                    if expected_refereed:
                        self.assertIn(r"\doi{10.1234/journal}{Revised journal title}", refereed)
                        self.assertIn(r"\textbf{1000}, 42", refereed)
                        self.assertIn(r"\arxiv{2609.26794}", refereed)

    def test_journal_without_arxiv_identifier_matches_title_and_keeps_id(self):
        preprint = ads_record()
        published = ads_record(
            pub="The Astrophysical Journal",
            doi=["10.1234/journal"],
            volume="1000",
            page=["42"],
            identifier=["journal-bibcode"],
            doctype="article",
            bibcode="2027ApJ..1000...42A",
        )
        for records in ([preprint, published], [published, preprint]):
            with self.subTest(first=records[0].doctype):
                fake_ads = types.SimpleNamespace(SearchQuery=lambda **kwargs: iter(records))
                with patch.dict("sys.modules", {"ads": fake_ads}):
                    papers = update.remove_arxiv_duplicates(
                        update.get_papers("Anand, Abhijeet")
                    )
                self.assertEqual(len(papers), 1)
                self.assertEqual(papers[0]["doctype"], "article")
                self.assertEqual(papers[0]["arxiv"], "2609.26794")

    def test_arxiv_versions_identify_the_same_paper(self):
        preprint = ads_record(identifier=["arXiv:2609.26794v1"])
        published = ads_record(
            title=["Revised journal title"],
            identifier=["arXiv:2609.26794v2"],
            pub="The Astrophysical Journal",
            volume="1000",
            doctype="article",
        )
        fake_ads = types.SimpleNamespace(
            SearchQuery=lambda **kwargs: iter([preprint, published])
        )
        with patch.dict("sys.modules", {"ads": fake_ads}):
            papers = update.remove_arxiv_duplicates(update.get_papers("Anand, Abhijeet"))
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["doctype"], "article")


if __name__ == "__main__":
    unittest.main()
