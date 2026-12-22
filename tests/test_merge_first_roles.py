import contextlib
import importlib.machinery
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


root = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader(
    "merge_first_roles", str(root / "scripts" / "merge-first-roles")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
merge_first_roles = importlib.util.module_from_spec(spec)
loader.exec_module(merge_first_roles)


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
            with patch.object(merge_first_roles, "tex_dir", directory):
                merge_first_roles.main()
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
            with patch.object(merge_first_roles, "tex_dir", directory):
                with contextlib.redirect_stderr(error):
                    merge_first_roles.main()
            self.assertIn("no contribution description for arXiv ID(s): 2501.12345", error.getvalue())
            self.assertIn("no matching publication for arXiv ID(s): 2401.12345", error.getvalue())
            output = (path / "first_author_full.tex").read_text()
            self.assertIn("Paper", output)
            self.assertNotIn("Role", output)

    def test_existing_roles_match_current_papers(self):
        helper = merge_first_roles.merge_sig_roles
        papers = helper.load_papers(root / "tex" / "first_author.tex")
        roles = helper.load_roles(root / "tex" / "first_author_roles.tex")
        self.assertEqual(len(helper.pair_papers_with_roles(papers, roles)), len(papers))


if __name__ == "__main__":
    unittest.main()
