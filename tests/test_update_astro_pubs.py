import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


script = Path(__file__).resolve().parents[1] / "scripts" / "update-astro-pubs"
loader = importlib.machinery.SourceFileLoader("update_astro_pubs", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
update_astro_pubs = importlib.util.module_from_spec(spec)
loader.exec_module(update_astro_pubs)


def paper(title="A paper", author="First, Author", pub="arXiv e-prints",
          doi="10.48550/arXiv.1234.56789", pubdate="2024-01-01", arxiv=None,
          doctype="article", url="", volume=None):
    return {
        "title": title,
        "authors": [author],
        "pub": pub,
        "doi": doi,
        "pubdate": pubdate,
        "arxiv": arxiv,
        "doctype": doctype,
        "url": url,
        "volume": volume,
    }


class RemoveArxivDuplicatesTests(unittest.TestCase):
    def deduplicate(self, *papers):
        return update_astro_pubs.remove_arxiv_duplicates(list(papers))

    def test_fix_latex_typesetting_normalizes_html_subscripts_and_redshift_tilde(self):
        papers = [
            paper(title="H <SUB>0</SUB> without the sound horizon"),
            paper(title="Galaxies at z ~ 1.5"),
        ]
        result = update_astro_pubs.fix_latex_typesetting(papers)
        self.assertEqual(result[0]["title"], "H$_0$ without the sound horizon")
        self.assertEqual(result[1]["title"], "Galaxies at z$\\sim$1.5")

    def test_previous_under_review_override_does_not_replace_published_metadata(self):
        old = paper(arxiv="2612.29562", doctype="eprint")
        old["status"] = "under review"
        published = paper(arxiv="2612.29562", doctype="article",
                          pub="Journal", volume="123")
        updated = update_astro_pubs.preserve_manual_status([published], [old])[0]
        self.assertEqual(updated, published)
        self.assertNotIn("status", updated)

    def test_prefers_published_record_in_both_orders_and_keeps_arxiv_id(self):
        for published_first in (True, False):
            with self.subTest(published_first=published_first):
                published = paper(pub="The Astronomical Journal", doi="10.1234/journal",
                                  volume="1012")
                preprint = paper(arxiv="1234.56789", pubdate="2025-01-01")
                items = (published, preprint) if published_first else (preprint, published)
                self.assertEqual(self.deduplicate(*items), [published])
                self.assertEqual(published["arxiv"], "1234.56789")

    def test_keeps_latest_preprint_in_both_orders(self):
        for newest_first in (True, False):
            with self.subTest(newest_first=newest_first):
                older = paper(pubdate="2023-01-01")
                newer = paper(pubdate="2024-01-01")
                items = (newer, older) if newest_first else (older, newer)
                self.assertIs(self.deduplicate(*items)[0], newer)

    def test_same_title_different_first_author_is_not_duplicate(self):
        first = paper(author="First, Author")
        second = paper(author="Second, Author")
        self.assertEqual(self.deduplicate(first, second), [first, second])

    def test_distinct_titles_are_not_merged_by_removing_word_spaces(self):
        first = paper(title="A paper")
        second = paper(title="Apaper")
        self.assertEqual(self.deduplicate(first, second), [first, second])

    def test_normalizes_title_and_first_author(self):
        first = paper(title="A $paper$", author="FIRST,  AUTHOR")
        second = paper(title="a paper", author="First, Author", pubdate="2025-01-01")
        self.assertEqual(self.deduplicate(first, second), [second])

    def test_actual_title_variation_and_volume_determine_preference(self):
        published = paper(
            title="The Multiphase Circumgalactic Medium of DESI Emission-line Galaxies at z ~ 1.5",
            author="Lan, Ting-Wen", pubdate="2026-11-00", volume="1012",
            pub="arXiv e-prints", doi=None,
        )
        preprint = paper(
            title="The Multiphase Circumgalactic Medium of DESI Emission-Line Galaxies at z~1.5",
            author="Lan, Ting-Wen", pubdate="2025-11-00", arxiv="2511.03195",
            pub="Journal", doi="10.1234/journal",
        )
        self.assertEqual(self.deduplicate(preprint, published), [published])
        self.assertEqual(published["arxiv"], "2511.03195")

    def test_excluded_document_type_cannot_hide_article(self):
        proceedings = paper(pub="Conference", doi=None, doctype="inproceedings")
        article = paper(pub="Journal", doi="10.1234/journal", volume="1")
        self.assertEqual(self.deduplicate(proceedings, article), [article])

    def test_missing_first_author_is_reported(self):
        item = paper()
        item["authors"] = []
        with self.assertRaisesRegex(ValueError, "title and first author"):
            self.deduplicate(item)

    def test_selected_records_are_sorted_by_their_own_dates(self):
        preprint = paper(title="First", pubdate="2025-01-01")
        published = paper(title="First", volume="5", pubdate="2023-01-01")
        other = paper(title="Other", pubdate="2024-01-01")
        self.assertEqual(self.deduplicate(preprint, other, published), [other, published])

    def test_deduplicate_existing_file_without_ads(self):
        published = paper(title="Example z ~ 1", volume="10", pubdate="2023-01-01")
        preprint = paper(title="Example z~1", pubdate="2024-01-01", arxiv="1234.56789")
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            data_dir.mkdir()
            data_file = data_dir / "pubs.json"
            data_file.write_text(json.dumps([preprint, published]))
            subprocess.run(
                [sys.executable, "-B", str(script), "--deduplicate-existing"],
                cwd=directory, check=True,
            )
            result = json.loads(data_file.read_text())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["volume"], "10")
        self.assertEqual(result[0]["arxiv"], "1234.56789")

    def test_fetched_publications_are_deduplicated_before_writing(self):
        fake_ads = """\
from types import SimpleNamespace

def SearchQuery(**kwargs):
    common = dict(author=["Lan, Ting-Wen"], year="2025", page=["1"],
                  identifier=["arXiv:2511.03195"], doctype="article",
                  citation_count=0)
    return iter([
        SimpleNamespace(**common, title=["Example z~1"], doi=None,
                        pubdate="2025-11-00", pub="arXiv e-prints",
                        volume=None, bibcode="2025arXiv251103195L"),
        SimpleNamespace(**common, title=["Example z ~ 1"], doi=["10.1234/test"],
                        pubdate="2026-11-00", pub="Journal",
                        volume="1012", bibcode="2026ApJ..1012...55L"),
    ])
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "data").mkdir()
            (path / "ads.py").write_text(fake_ads)
            env = dict(os.environ, PYTHONPATH=directory)
            subprocess.run([sys.executable, "-B", str(script)], cwd=directory,
                           env=env, check=True)
            result = json.loads((path / "data" / "pubs.json").read_text())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["volume"], "1012")
        self.assertEqual(result[0]["arxiv"], "2511.03195")

    def test_existing_publication_data_can_be_processed(self):
        data_file = script.parent.parent / "data" / "pubs.json"
        with data_file.open() as file:
            items = json.load(file)
        result = self.deduplicate(*items)
        self.assertTrue(result)
        self.assertEqual(self.deduplicate(*result), result)


if __name__ == "__main__":
    unittest.main()
