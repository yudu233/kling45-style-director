import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import lint_prompt  # noqa: E402


class TestLintPrompt(unittest.TestCase):
    def test_catches_copyright_terms(self) -> None:
        issues = lint_prompt.lint_text("宫崎骏风格动画，一个少年奔跑，无水印定格", mode="video")
        rules = {i.rule for i in issues}
        self.assertIn("COPYRIGHT_TERM", rules)

    def test_catches_modern_venue_destruction_co_occurrence(self) -> None:
        issues = lint_prompt.lint_text("现代地铁站里突然发生猛烈爆炸，人群四散，无水印定格", mode="video")
        rules = {i.rule for i in issues}
        self.assertIn("CO_OCCURRENCE_RISK", rules)

    def test_catches_2d_manga_face_symbol_on_3d(self) -> None:
        issues = lint_prompt.lint_text("主角尴尬时额头三根黑线浮现，无水印定格", mode="video", style_id="S22")
        rules = {i.rule for i in issues}
        self.assertIn("FLAT_MANGA_FACE_SYMBOL", rules)

    def test_warns_negative_style_phrasing(self) -> None:
        issues = lint_prompt.lint_text("不要 3D，没有塑料感，纯粹平涂动画，无水印定格", mode="video")
        rules = {i.rule for i in issues}
        self.assertIn("NEGATIVE_STYLE_PHRASE", rules)

    def test_warns_abstract_emotion_and_stationary_combat(self) -> None:
        issues = lint_prompt.lint_text("两人原地站桩互相放波，主角非常愤怒，无水印定格", mode="video")
        rules = {i.rule for i in issues}
        self.assertIn("ABSTRACT_EMOTION", rules)
        self.assertIn("STATIONARY_COMBAT", rules)

    def test_clean_desensitized_prompt_passes_zero_issues(self) -> None:
        clean = (
            "16:9 24fps 现代二维赛璐璐动画。清晨阳光石桥上，一名穿深蓝风衣的少年压低重心迈步奔跑，"
            "发丝与衣摆随微风翻飞，最后 3 秒保持稳态定格收尾。无对白，无字幕，无画面文字，无水印。"
        )
        issues = lint_prompt.lint_text(clean, mode="video", style_id="S01")
        self.assertEqual(issues, [])

    def test_all_showcase_examples_pass_zero_errors(self) -> None:
        for md in sorted((REPO_ROOT / "examples").glob("*.md")):
            blocks = lint_prompt.extract_code_blocks(md.read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(blocks), 2, f"{md.name} missing code blocks")
            for idx, blk in enumerate(blocks):
                mode = "image" if idx == 0 else "video"
                errs = [i for i in lint_prompt.lint_text(blk, mode=mode) if i.severity == "ERROR"]
                self.assertEqual(errs, [], f"{md.name}#block{idx+1} failed: {errs}")


if __name__ == "__main__":
    unittest.main()
