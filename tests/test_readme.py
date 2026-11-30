import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest


root = Path(__file__).resolve().parents[1]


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
            self.assertIn("India Dec 2025–present\n\n- Developing", readme)
            self.assertNotRegex(readme, r"(?m)^## Independent Postdoctoral Fellow")
            self.assertNotIn("*Contribution:*", readme)
            self.assertNotIn("Independently conceived and led the study", readme)
            self.assertIn("arXiv:2504.20299", readme)
            self.assertIn("https://ui.adsabs.harvard.edu/abs/2025ApJ...990..151A", readme)
            self.assertNotRegex(readme, re.compile(r"impact factor:|scopus quartile:", re.I))


if __name__ == "__main__":
    unittest.main()
