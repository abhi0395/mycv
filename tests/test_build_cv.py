import importlib.machinery
import importlib.util
from pathlib import Path
import unittest


root = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader(
    "build_cv", str(root / "scripts" / "build-cv")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
build_cv = importlib.util.module_from_spec(spec)
loader.exec_module(build_cv)


class LocalManuscriptPreparationTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
