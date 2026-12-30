import importlib.machinery
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


root = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader(
    "build_cv", str(root / "scripts" / "build-cv")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
build_cv = importlib.util.module_from_spec(spec)
loader.exec_module(build_cv)


class LocalManuscriptPreparationTests(unittest.TestCase):
    def test_removes_per_item_page_break_directives(self):
        source = (
            "\\needspace{5\\baselineskip}\n"
            "\\item First manuscript\n\n"
            "\\needspace{5\\baselineskip}\n"
            "\\item Second manuscript\n"
        )

        count, prepared = build_cv.prepare_in_prep(source)

        self.assertEqual(count, 2)
        self.assertNotIn(r"\needspace", prepared)
        self.assertIn(r"\item First manuscript", prepared)
        self.assertIn(r"\item Second manuscript", prepared)

    def test_removes_heading_and_resume_only_number_labels(self):
        source = (
            r"\textbf{Manuscripts in preparation.} \\"
            "\n\n"
            r"\item[{\color{numcolor}\scriptsize1}] First title"
            "\n"
            r"\item[{\color{numcolor}\scriptsize2}] Second title"
            "\n"
        )

        count, prepared = build_cv.prepare_in_prep(source)

        self.assertEqual(count, 2)
        self.assertNotIn("Manuscripts in preparation.", prepared)
        self.assertNotIn("numcolor", prepared)
        self.assertEqual(prepared.count(r"\item "), 2)
        self.assertIn("First title", prepared)
        self.assertIn("Second title", prepared)


@unittest.skipUnless(
    all(shutil.which(command) for command in ("make", "pdflatex", "gs")),
    "make, pdflatex, and Ghostscript are required",
)
class PdfBuildTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        shutil.copy2(root / "Makefile", self.path / "Makefile")
        for name in ("data", "scripts", "tex"):
            shutil.copytree(
                root / name,
                self.path / name,
                ignore=shutil.ignore_patterns(
                    "*.pdf", "*.aux", "*.log", "*.out", "__pycache__",
                    "in_prep.tex", "references.tex", "references_only.tex",
                ),
            )

    def make(self, *args):
        subprocess.run(
            ["make", *args], cwd=self.path, check=True, capture_output=True, text=True
        )

    def pdf_text(self, name):
        result = subprocess.run(
            [
                "gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=txtwrite",
                "-sOutputFile=-", str(self.path / "tex" / name),
            ],
            check=True, capture_output=True, text=True,
        )
        return result.stdout

    def test_publications_refresh_contributions_on_rebuild(self):
        roles = self.path / "tex" / "significant_roles.tex"
        original = roles.read_text()
        marker = "A unique contribution marker."
        roles.write_text(original.replace(
            "% arXiv: 2611.23636\n", f"% arXiv: 2611.23636\n{marker} ", 1
        ))

        self.make("-j", "2", "-C", "tex", "pubs.pdf", "cv_with_pubs.pdf")
        self.assertIn(marker, self.pdf_text("pubs.pdf"))
        self.assertIn(marker, self.pdf_text("cv_with_pubs.pdf"))

        new_marker = "An updated contribution marker."
        roles.write_text(roles.read_text().replace(marker, new_marker))
        self.make("-C", "tex", "pubs.pdf")
        text = self.pdf_text("pubs.pdf")
        self.assertIn(new_marker, text)
        self.assertNotIn(marker, text)

    def test_cv_without_publications_retains_summary(self):
        self.make("cv_without_pubs")
        text = self.pdf_text("cv_without_pubs.pdf")
        self.assertIn("Publication record:", text)
        self.assertIn("Research Summary", text)
        self.assertIn("Last updated:", text)
        self.assertNotIn("First-author refereed publications", text)
        self.assertNotIn("Other co-authored publications", text)

    @unittest.skipUnless(shutil.which("tectonic"), "tectonic is required")
    def test_default_build_excludes_local_references(self):
        (self.path / "tex" / "references.tex").write_text(
            "\\item PRIVATE REFERENCE MARKER\n"
        )
        subprocess.run(
            ["scripts/compile"], cwd=self.path, check=True, capture_output=True, text=True
        )
        for name in (
            "cv_without_pubs.pdf", "cv_with_pubs.pdf", "pubs.pdf",
            "best_pubs.pdf", "resume.pdf",
        ):
            self.assertTrue((self.path / "tex" / name).is_file(), name)
            self.assertNotIn("PRIVATE REFERENCE MARKER", self.pdf_text(name))
        self.assertFalse((self.path / "tex" / "cv_full.pdf").exists())

    @unittest.skipUnless(shutil.which("tectonic"), "tectonic is required")
    def test_local_references_require_explicit_option(self):
        references = self.path / "tex" / "references.tex"
        result = subprocess.run(
            ["make", "cv", "REFERENCES=1"], cwd=self.path, capture_output=True, text=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires the local file tex/references.tex", result.stderr)

        references.write_text("\\item PRIVATE REFERENCE MARKER\n")
        self.make("cv", "REFERENCES=1")
        output = (
            self.path / ".local-build" / "metrics-0-inprep-0-refs-1"
            / "pdf" / "cv_with_pubs.pdf"
        )
        self.assertIn("PRIVATE REFERENCE MARKER", self.pdf_text(output))


if __name__ == "__main__":
    unittest.main()
