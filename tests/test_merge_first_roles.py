import contextlib
import importlib.machinery
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


root = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader(
    "merge_sig_roles", str(root / "scripts" / "merge-sig-roles")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
merge_sig_roles = importlib.util.module_from_spec(spec)
loader.exec_module(merge_sig_roles)


class FirstAuthorRolesTests(unittest.TestCase):
    def test_roles_follow_papers_when_order_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "first_author.tex").write_text(
                "\\item[{2}] New paper \\arxiv{2501.12345}\n\n"
                "\\item[{1}] Old paper \\arxiv{2401.12345}\n"
            )
            (path / "first_author_roles.tex").write_text(
                "% arXiv: 2401.12345\nOld role\n\n"
                "% arXiv: 2501.12345\nNew role\n"
            )
            self.assertTrue(merge_sig_roles.merge_files(
                path / "first_author.tex", path / "first_author_roles.tex",
                path / "first_author_full.tex",
            ))
            output = (path / "first_author_full.tex").read_text()
            self.assertLess(output.index("New paper"), output.index("New role"))
            self.assertLess(output.index("New role"), output.index("Old paper"))
            self.assertLess(output.index("Old paper"), output.index("Old role"))
            self.assertIn(r"\par{\small\textit{Contribution:} New role\par}", output)
            self.assertNotIn(r"\pubnote", output)

    def test_missing_role_is_reported_without_interrupting_build(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "first_author.tex").write_text(
                "\\item[{1}] Paper \\arxiv{2501.12345}\n"
            )
            (path / "first_author_roles.tex").write_text(
                "% arXiv: 2401.12345\nRole\n"
            )
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                self.assertTrue(merge_sig_roles.merge_files(
                    path / "first_author.tex", path / "first_author_roles.tex",
                    path / "first_author_full.tex",
                ))
            self.assertIn("no contribution description for arXiv ID(s): 2501.12345", error.getvalue())
            self.assertIn("no matching publication for arXiv ID(s): 2401.12345", error.getvalue())
            output = (path / "first_author_full.tex").read_text()
            self.assertIn("Paper", output)
            self.assertNotIn("Role", output)

    def test_existing_roles_match_current_papers(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(
                [sys.executable, str(root / "scripts" / "render"), "--output-dir", directory],
                cwd=root, check=True, capture_output=True, text=True,
            )
            path = Path(directory)
            papers = (
                merge_sig_roles.load_papers(path / "first_author_under_review.tex")
                + merge_sig_roles.load_papers(path / "first_author_refereed.tex")
            )
            roles = merge_sig_roles.load_roles(root / "tex" / "first_author_roles.tex")
            self.assertEqual(
                len(merge_sig_roles.pair_papers_with_roles(papers, roles)), len(papers)
            )


if __name__ == "__main__":
    unittest.main()
