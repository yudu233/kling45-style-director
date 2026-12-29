import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import _yaml_lite  # noqa: E402
import validate_skill  # noqa: E402


class TestValidateSkill(unittest.TestCase):
    def test_full_repository_integrity(self) -> None:
        errors = validate_skill.validate_repo(REPO_ROOT)
        self.assertEqual(errors, [], msg="\n".join(errors))

    def test_yaml_lite_parses_openai_config(self) -> None:
        cfg = _yaml_lite.load_file(REPO_ROOT / "agents" / "openai.yaml")
        self.assertIn("interface", cfg)
        self.assertEqual(cfg["policy"]["allow_implicit_invocation"], True)
        self.assertIn("kling45-style-director", cfg["interface"]["default_prompt"])


if __name__ == "__main__":
    unittest.main()
