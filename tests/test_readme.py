import json
import importlib.machinery
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest


root = Path(__file__).resolve().parents[1]

script = root / "scripts" / "format-markdown"
loader = importlib.machinery.SourceFileLoader("format_markdown", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
format_markdown = importlib.util.module_from_spec(spec)
loader.exec_module(format_markdown)


class LatexMarkdownFormattingTests(unittest.TestCase):
    def test_common_latex_math_is_converted_with_long_commands_first(self):
        line = (
            r"$z\simeq4.5$ $z\sim1.5$ $z\approx2$ $z\leq0.1$ "
            r"${\ensuremath{\alpha}}$ \alpha $\beta$ $1\lt z\lt2$"
        )
        result = format_markdown.clean_pandoc_math(format_markdown.fix_latex_inline(line))
        self.assertIn("z ≃ 4.5", result)
        self.assertIn("z ∼ 1.5", result)
        self.assertIn("z ≈ 2", result)
        self.assertIn("z ≤ 0.1", result)
        self.assertIn("α", result)
        self.assertIn("β", result)
        self.assertIn("1 < z < 2", result)

    def test_html_subscripts_superscripts_and_ionization_states_are_normalized(self):
        line = (
            r"H \&lt;SUB\&gt;0\&lt;/SUB\&gt; "
            r"<SUB>0</SUB> "
            r'<span class="smallcaps">mg ii</span> '
            r'C\,<span class="smallcaps">iv</span>'
        )
        result = format_markdown.clean_pandoc_math(line)
        self.assertIn("H_0", result)
        self.assertNotIn("<SUB>", result)
        self.assertNotIn("</SUB>", result)
        self.assertIn("MG II", result)
        self.assertIn("C IV", result)


class ReadmeGenerationTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("pandoc"), "pandoc is required")
    def test_readme_uses_cv_headings_without_publication_contributions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copy(root / "Makefile", path / "Makefile")
            shutil.copytree(root / "data", path / "data")
            (path / "scripts").mkdir()
            (path / "tex").mkdir()
            for name in ("render", "role_utils.py", "format-markdown"):
                shutil.copy2(root / "scripts" / name, path / "scripts" / name)
            for name in (
                "cv.tex", "academic_cvstyle.tex", "pubs_summary.tex",
                "first_author_roles.tex", "significant_roles.tex", "template.markdown",
            ):
                shutil.copy2(root / "tex" / name, path / "tex" / name)

            subprocess.run(["make", "readme"], cwd=path, check=True)
            readme = (path / "README.md").read_text()

            self.assertIn("## Abhijeet Anand, PhD", readme)
            self.assertIn("## Research Summary", readme)
            self.assertIn("## Publications", readme)
            self.assertRegex(readme, r"(?m)^### First-author refereed publications")
            self.assertIn("**Independent Postdoctoral Fellow**, IUCAA", readme)
            self.assertIn("India Dec 2025–present", readme)
            self.assertNotRegex(readme, r"(?m)^## Independent Postdoctoral Fellow")
            self.assertNotIn("*Contribution:*", readme)
            self.assertNotIn("Independently conceived and led the study", readme)
            self.assertIn("arXiv:2504.20299", readme)
            self.assertIn("https://ui.adsabs.harvard.edu/abs/2025ApJ...990..151A", readme)
            self.assertIn("z ≃ 4.5", readme)
            self.assertIn("z ≃ 0.25", readme)
            self.assertIn("H_0", readme)
            self.assertIn("z ∼ 1.5", readme)
            self.assertIn("Mg II", readme)
            self.assertIn("C IV", readme)
            self.assertIn("Na I", readme)
            self.assertIn("Lyα", readme)
            self.assertIn("z ≤ 0.1", readme)
            self.assertNotRegex(readme, re.compile(r"∼eq|\\(?:simeq|sim|approx|leq|alpha|ensuremath)|</?(?:SUB|SUP)>"))
            self.assertNotRegex(readme, re.compile(r"impact factor:|scopus quartile:", re.I))

    @unittest.skipUnless(shutil.which("pandoc"), "pandoc is required")
    def test_under_review_section_and_summary_follow_paper_status(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copy(root / "Makefile", path / "Makefile")
            shutil.copytree(root / "data", path / "data")
            (path / "scripts").mkdir()
            (path / "tex").mkdir()
            for name in ("render", "role_utils.py", "format-markdown"):
                shutil.copy2(root / "scripts" / name, path / "scripts" / name)
            for name in (
                "cv.tex", "academic_cvstyle.tex", "pubs_summary.tex",
                "first_author_roles.tex", "significant_roles.tex", "template.markdown",
            ):
                shutil.copy2(root / "tex" / name, path / "tex" / name)

            data_file = path / "data" / "pubs.json"
            papers = [
                paper for paper in json.loads(data_file.read_text())
                if paper.get("arxiv") != "2612.29562"
            ]
            paper = next(p for p in papers if p.get("arxiv") == "2609.26794")
            for status in ("article", "eprint"):
                with self.subTest(status=status):
                    paper["doctype"] = status
                    data_file.write_text(json.dumps(papers))
                    subprocess.run(["make", "readme"], cwd=path, check=True)
                    readme = (path / "README.md").read_text()
                    if status == "eprint":
                        self.assertIn("First-author manuscript under review (1)", readme)
                        self.assertRegex(readme, r"\*\*1\*\*\s+under review")
                        self.assertIn("The First Blind Survey of", readme)
                        self.assertNotIn("*Contribution:*", readme)
                    else:
                        self.assertNotIn("First-author manuscript under review", readme)
                        self.assertNotRegex(readme, r"\*\*1\*\*\s+under review")

    @unittest.skipUnless(shutil.which("tectonic"), "tectonic is required")
    def test_cv_and_publications_build_with_a_paper_under_review(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            shutil.copytree(root / "data", path / "data")
            shutil.copytree(root / "scripts", path / "scripts")
            shutil.copytree(root / "tex", path / "tex", ignore=shutil.ignore_patterns("*.pdf"))
            data_file = path / "data" / "pubs.json"
            papers = json.loads(data_file.read_text())
            next(p for p in papers if p.get("arxiv") == "2609.26794")["doctype"] = "eprint"
            data_file.write_text(json.dumps(papers))

            subprocess.run([sys.executable, "scripts/render"], cwd=path, check=True)
            for name, roles in (
                ("first_author_under_review", "first_author"),
                ("first_author_refereed", "first_author"),
                ("significant_author", "significant"),
            ):
                subprocess.run([
                    sys.executable, "scripts/merge-sig-roles",
                    "--papers", f"tex/{name}.tex",
                    "--roles", f"tex/{roles}_roles.tex",
                    "--output", f"tex/{name}_full.tex",
                    "--allow-extra-roles",
                ], cwd=path, check=True)
            for document in ("cv.tex", "pubs.tex"):
                subprocess.run(["tectonic", document], cwd=path / "tex", check=True)

    @unittest.skipUnless(shutil.which("tectonic"), "tectonic is required")
    def test_publications_include_in_prep_only_when_file_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for name in ("pubs.tex", "academic_cvstyle.tex"):
                shutil.copy2(root / "tex" / name, path / name)
            (path / "pub_cites.tex").write_text(
                "\\def\\firstreviewsection#1{}\n"
                "\\def\\npublications{1}\n"
                "\\def\\nrefereed{1}\n"
                "\\def\\nfirstrefereed{1}\n"
                "\\def\\nsignificant{1}\n"
                "\\def\\ncollaboration{1}\n"
                "\\def\\firstreviewsummary{}\n"
                "\\def\\citationsummary{}\n"
                "\\def\\lastupdatedate{}\n"
            )
            (path / "pubs_summary.tex").write_text("")
            for name in (
                "first_author_refereed_full.tex",
                "significant_author_full.tex",
                "collaboration_author.tex",
            ):
                (path / name).write_text("\\item Example paper\n")

            for present in (False, True):
                with self.subTest(present=present):
                    if present:
                        (path / "in_prep.tex").write_text(
                            "\\typeout{INPREP-TEST-MARKER}\n\\item Example manuscript\n"
                        )
                    result = subprocess.run(
                        ["tectonic", "--print", "pubs.tex"],
                        cwd=path, check=True, capture_output=True, text=True,
                    )
                    self.assertEqual(
                        "INPREP-TEST-MARKER" in (result.stdout + result.stderr),
                        present,
                    )


if __name__ == "__main__":
    unittest.main()
