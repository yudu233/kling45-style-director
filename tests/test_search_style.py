import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import search_style  # noqa: E402


class TestSearchStyle(unittest.TestCase):
    def test_load_index_has_50_styles(self) -> None:
        idx = search_style.load_index(REPO_ROOT)
        self.assertEqual(len(idx["styles"]), 50)

    def test_query_by_original_name(self) -> None:
        hits = search_style.search_styles(query="吉卜力", repo_root=REPO_ROOT)
        self.assertEqual([h["id"] for h in hits], ["S02"])

    def test_filter_by_category(self) -> None:
        f_styles = search_style.search_styles(category="F", repo_root=REPO_ROOT)
        self.assertEqual(len(f_styles), 7)
        self.assertEqual(f_styles[0]["id"], "S44")
        self.assertEqual(f_styles[-1]["id"], "S50")

    def test_load_style_detail(self) -> None:
        detail = search_style.load_style_detail("S22", repo_root=REPO_ROOT)
        self.assertIsNotNone(detail)
        assert detail is not None
        self.assertIn("美漫网点", detail["name_zh"])
        self.assertIn("first_frame_template", detail)
        self.assertTrue(len(detail["kling45_guardrails"]) >= 1)

    def test_missing_style_returns_none(self) -> None:
        self.assertIsNone(search_style.load_style_detail("S99", repo_root=REPO_ROOT))


if __name__ == "__main__":
    unittest.main()
