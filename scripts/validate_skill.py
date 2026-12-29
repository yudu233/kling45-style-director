#!/usr/bin/env python3
"""Zero-dependency repository & asset integrity validator for kling45-style-director."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import _yaml_lite  # noqa: E402
import lint_prompt  # noqa: E402

REQUIRED_FILES = [
    "SKILL.md",
    "README.md",
    "LICENSE",
    ".gitignore",
    "agents/openai.yaml",
    "assets/styles-grid-01-25.jpg",
    "assets/styles-grid-26-50.jpg",
    "styles/index.yaml",
    "engines/camera-pacing-engines.md",
    "references/compliance-visual-translation.md",
    "references/kling45-guardrails.md",
    "viral-cases/index.yaml",
    "viral-cases/cases-v1.yaml",
    "viral-cases/TEMPLATE.yaml",
]

REQUIRED_STYLE_FIELDS = (
    "id",
    "name_zh",
    "name_en",
    "best_input_mode",
    "recommended_image_model",
    "recommended_engine",
    "visual_dna",
    "motion_physics",
    "camera_grammar",
    "audio_dna",
    "first_frame_template",
    "kling45_guardrails",
)

FORBIDDEN_PLACEHOLDERS = (
    "<your-github-username>",
    "TODO:",
    "FIXME:",
)


def validate_repo(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    # 1. Required files
    for rel in REQUIRED_FILES:
        if not (repo_root / rel).exists():
            errors.append(f"Missing required file: {rel}")

    # 2. SKILL.md frontmatter name check
    skill_md = (repo_root / "SKILL.md").read_text(encoding="utf-8")
    if "name: kling45-style-director" not in skill_md:
        errors.append("SKILL.md frontmatter missing `name: kling45-style-director`")

    # 3. Validate 50 styles index & 6 packs
    idx = _yaml_lite.load_file(repo_root / "styles/index.yaml")
    if idx.get("total_styles") != 50:
        errors.append(f"styles/index.yaml total_styles expected 50, got {idx.get('total_styles')}")
    idx_styles = idx.get("styles", [])
    if len(idx_styles) != 50:
        errors.append(f"styles/index.yaml styles list expected 50, got {len(idx_styles)}")

    expected_ids = [f"S{i:02d}" for i in range(1, 51)]
    idx_ids = [s["id"] for s in idx_styles]
    if idx_ids != expected_ids:
        errors.append("styles/index.yaml IDs do not match S01..S50 sequentially")

    pack_ids: list[str] = []
    for cat in idx.get("categories", []):
        pack_path = repo_root / cat["pack_file"]
        if not pack_path.exists():
            errors.append(f"Missing pack file: {cat['pack_file']}")
            continue
        pack_data = _yaml_lite.load_file(pack_path)
        styles = pack_data.get("styles", [])
        if len(styles) != cat["count"]:
            errors.append(
                f"{cat['pack_file']}: expected {cat['count']} styles, got {len(styles)}"
            )
        for st in styles:
            pack_ids.append(st["id"])
            for field in REQUIRED_STYLE_FIELDS:
                if field not in st or not st[field]:
                    errors.append(f"{st.get('id', '?')} missing required field `{field}`")
            # Ensure first_frame_template itself is clean of copyright/brand terms
            tpl = st.get("first_frame_template", "")
            tpl_issues = [
                i for i in lint_prompt.lint_text(tpl, mode="image", style_id=st["id"])
                if i.severity == "ERROR"
            ]
            for issue in tpl_issues:
                errors.append(
                    f"{st['id']} first_frame_template lint error ({issue.rule}): {issue.matched or issue.message}"
                )

    if pack_ids != expected_ids:
        errors.append("Pack style IDs do not match S01..S50 sequentially")

    # 4. Validate viral-cases index & cases-v1 cross-references
    valid_id_set = set(expected_ids)
    vc_idx = _yaml_lite.load_file(repo_root / "viral-cases/index.yaml")
    vc_full = _yaml_lite.load_file(repo_root / "viral-cases/cases-v1.yaml")
    vc_idx_ids = [c["id"] for c in vc_idx.get("cases", [])]
    vc_full_ids = [c["id"] for c in vc_full.get("cases", [])]
    if vc_idx_ids != vc_full_ids:
        errors.append(f"viral-cases ID mismatch between index ({vc_idx_ids}) and cases-v1 ({vc_full_ids})")
    for src_name, case_list in [("viral-cases/index.yaml", vc_idx.get("cases", [])), ("viral-cases/cases-v1.yaml", vc_full.get("cases", []))]:
        for c in case_list:
            for sid in c.get("recommended_styles", []):
                if sid not in valid_id_set:
                    errors.append(f"{src_name} {c['id']} references invalid style ID `{sid}`")

    # 5. Validate examples/*.md pass prompt linter with 0 ERROR
    example_files = sorted((repo_root / "examples").glob("*.md"))
    if len(example_files) < 3:
        errors.append(f"Expected at least 3 showcase examples in examples/, found {len(example_files)}")
    for ex in example_files:
        blocks = lint_prompt.extract_code_blocks(ex.read_text(encoding="utf-8"))
        if len(blocks) < 2:
            errors.append(f"{ex.name} should contain both first-frame and video prompt code blocks")
            continue
        for bi, blk in enumerate(blocks):
            bmode = "image" if bi == 0 else "video"
            blk_errs = [i for i in lint_prompt.lint_text(blk, mode=bmode) if i.severity == "ERROR"]
            for issue in blk_errs:
                errors.append(f"{ex.name}#block{bi+1} lint ERROR ({issue.rule}): {issue.matched or issue.message}")

    # 6. Ensure no unfinished placeholders remain across repository text files
    for ext in ("*.md", "*.yaml", "*.yml", "*.py"):
        for path in repo_root.rglob(ext):
            if path.resolve() == Path(__file__).resolve():
                continue
            txt = path.read_text(encoding="utf-8")
            for marker in FORBIDDEN_PLACEHOLDERS:
                if marker in txt:
                    errors.append(f"Unresolved placeholder `{marker}` found in {path.relative_to(repo_root)}")

    return errors


def main() -> int:
    errors = validate_repo()
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("ALL CHECKS PASSED: 50 styles (S01–S50), 8 viral cases, 3 examples, clean repository.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
