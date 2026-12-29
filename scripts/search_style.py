#!/usr/bin/env python3
"""Zero-dependency CLI style search utility for kling45-style-director (S01–S50)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import _yaml_lite  # noqa: E402


def load_index(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    return _yaml_lite.load_file(repo_root / "styles" / "index.yaml")


def load_style_detail(style_id: str, repo_root: Path = REPO_ROOT) -> dict[str, Any] | None:
    index = load_index(repo_root)
    target = style_id.upper()
    entry = next((s for s in index["styles"] if s["id"].upper() == target), None)
    if not entry:
        return None
    pack = _yaml_lite.load_file(repo_root / entry["pack_file"])
    for style in pack["styles"]:
        if style["id"].upper() == target:
            return style
    return None


def search_styles(
    query: str | None = None,
    category: str | None = None,
    energy: str | None = None,
    repo_root: Path = REPO_ROOT,
) -> list[dict[str, Any]]:
    index = load_index(repo_root)
    results = []
    q = query.strip().lower() if query else None
    cat = category.strip().upper() if category else None
    eng = energy.strip().lower() if energy else None

    for item in index["styles"]:
        if cat and item["category"].upper() != cat:
            continue
        if eng and eng not in str(item["energy"]).lower():
            continue
        if q:
            haystack = " ".join(
                [
                    str(item["id"]),
                    str(item["name_zh"]),
                    str(item["name_en"]),
                    " ".join(str(g) for g in item.get("best_genres", [])),
                ]
            ).lower()
            if q not in haystack:
                continue
        results.append(item)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Search the 50 curated animation styles in kling45-style-director."
    )
    parser.add_argument("--id", type=str, help="Exact style ID (e.g. S22) to print full card details")
    parser.add_argument("--query", type=str, help="Keyword to search name, English name, or genres")
    parser.add_argument("--category", type=str, choices=["A", "B", "C", "D", "E", "F"])
    parser.add_argument("--energy", type=str, help="Filter by energy (low, mid, high)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    if args.id:
        detail = load_style_detail(args.id)
        if not detail:
            print(f"Style ID not found: {args.id}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(detail, ensure_ascii=False, indent=2))
        else:
            print(f"{detail['id']} | {detail['name_zh']} ({detail['name_en']})")
            print(f"  输入模式：{detail['best_input_mode']}  推荐生图：{detail['recommended_image_model']}")
            print(f"  推荐引擎：{detail['recommended_engine']}")
            print(f"  色彩比例：{detail['visual_dna']['palette_ratio']}")
            print(f"  材质肌理：{detail['visual_dna']['surface_material']}")
            print(f"  脱敏首帧模板：\n  {detail['first_frame_template']}")
        return 0

    matches = search_styles(query=args.query, category=args.category, energy=args.energy)
    if args.json:
        print(json.dumps(matches, ensure_ascii=False, indent=2))
    else:
        print(f"命中 {len(matches)} 种风格：")
        for m in matches:
            genres = " / ".join(m.get("best_genres", []))
            print(f"  - {m['id']} [{m['category']}] {m['name_zh']} | 能量:{m['energy']} | 适配:{genres}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
