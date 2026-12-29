#!/usr/bin/env python3
"""Zero-dependency prompt linter for kling45-style-director.

Checks prompts against the Skill's visual-translation compliance protocol and
16 empirical Kling 4.5 Preview guardrails.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent

# Known studio / director / IP / trademark terms that must be translated into
# pure optical/material features inside actual prompts sent to generation models.
COPYRIGHT_TERMS: tuple[str, ...] = (
    "吉卜力",
    "宫崎骏",
    "新海诚",
    "京阿尼",
    "飞碟社",
    "扳机社",
    "小池健",
    "汤浅政明",
    "新房昭之",
    "荒木飞吕彦",
    "鸟山明",
    "雾山五行",
    "镖人",
    "上美影",
    "罗小黑",
    "怪化猫",
    "蜘蛛侠",
    "平行宇宙",
    "双城之战",
    "梦工厂",
    "荒野机器人",
    "皮克斯",
    "迪士尼",
    "泡泡玛特",
    "原神",
    "茶杯头",
    "弗莱舍",
    "莫比乌斯",
    "蝙蝠侠",
    "武士杰克",
    "瑞克和莫蒂",
    "海绵宝宝",
    "辉夜姬物语",
    "海洋之歌",
    "狼行者",
    "韦斯·安德森",
    "阿德曼",
    "小羊肖恩",
    "鬼妈妈",
    "乐高",
    "八方旅人",
    "鬼灭之刃",
    "海贼王",
    "火影忍者",
    "路飞",
    "阿基拉",
    "攻壳机动队",
    "龙珠",
    "JoJo",
    "Ghibli",
    "Miyazaki",
    "Shinkai",
    "Ufotable",
    "Studio Trigger",
    "Pixar",
    "Disney",
    "Spider-Verse",
    "Arcane",
    "DreamWorks",
    "Pop Mart",
    "Genshin",
    "Moebius",
    "Batman",
    "Samurai Jack",
    "Rick and Morty",
    "Wes Anderson",
    "Aardman",
    "Laika",
    "Lego",
    "LEGO",
    "One Piece",
    "Naruto",
)

NEGATIVE_STYLE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"不要\s*3D|拒绝\s*3D|禁止\s*3D", "改用正向平面材质描写（如“纯平面手绘赛璐璐色块、干净手工墨线、二阶硬边阴影”）"),
    (r"没有塑料感|拒绝塑料感|不要塑料|无塑料反光", "改用正向哑光肌理描写（如“哑光粗糙微尘肌理、自然织物/纸面漫反射”）"),
    (r"不要渐变|无软渐变|拒绝渐变", "改用正向平涂描写（如“干净均匀平涂色块与干脆硬边阴影边界”）"),
    (r"没有轮廓线|无清晰线条", "改用正向色块切分描写（如“纯靠高对比色块边缘与光影过渡自然切分层次”）"),
    (r"不要写实|拒绝写实", "改用正向风格化比例与笔触描写"),
)

MANGA_2D_FACE_SYMBOLS: tuple[str, ...] = (
    "额头黑线",
    "额头三根黑线",
    "三根黑线",
    "尴尬竖线",
    "漫画汗滴",
    "大汗滴",
    "十字青筋",
    "爆青筋符号",
)

MODERN_PUBLIC_VENUES: tuple[str, ...] = (
    "地铁",
    "车站",
    "机场",
    "校园",
    "教室",
    "商场",
    "医院",
    "银行",
    "公交车",
    "商业中心",
    "人群密集",
)

HIGH_RISK_DESTRUCTION: tuple[str, ...] = (
    "爆炸",
    "爆破",
    "轰炸",
    "引爆",
    "血腥",
    "鲜血",
    "斩杀",
    "刺穿",
    "砍断",
    "屠戮",
    "恐袭",
)

ABSTRACT_EMOTION_WORDS: tuple[str, ...] = (
    "非常愤怒",
    "十分愤怒",
    "极其愤怒",
    "很淡定",
    "非常淡定",
    "十分尴尬",
    "非常尴尬",
    "紧张极了",
    "非常紧张",
    "非常害怕",
    "开心极了",
)

STATIONARY_CLICHES: tuple[str, ...] = (
    "原地站桩",
    "站桩对波",
    "互相放波",
    "站着放技能",
)

STYLIZED_3D_IDS = {"S22", "S23", "S24", "S25", "S26", "S27", "S44", "S45", "S46", "S47", "S49"}


@dataclass
class Issue:
    severity: str  # ERROR | WARNING | INFO
    rule: str
    message: str
    matched: str = ""
    suggestion: str = ""


def extract_code_blocks(markdown_text: str) -> list[str]:
    """Extract fenced code blocks (```...```) from a markdown document."""
    pattern = re.compile(r"```[a-zA-Z0-9_-]*\n(.*?)```", re.DOTALL)
    return [m.group(1).strip() for m in pattern.finditer(markdown_text) if m.group(1).strip()]


def lint_text(text: str, mode: str = "video", style_id: str | None = None) -> list[Issue]:
    issues: list[Issue] = []
    normalized = text.strip()
    if not normalized:
        issues.append(
            Issue(
                severity="ERROR",
                rule="EMPTY_PROMPT",
                message="提示词内容为空。",
            )
        )
        return issues

    # 1. Copyright / studio / director / trademark check
    matched_terms: list[str] = []
    for term in COPYRIGHT_TERMS:
        if term.isascii():
            if re.search(rf"(?<![A-Za-z]){re.escape(term)}(?![A-Za-z])", normalized, re.IGNORECASE):
                matched_terms.append(term)
        else:
            if term in normalized:
                matched_terms.append(term)
    if matched_terms:
        issues.append(
            Issue(
                severity="ERROR",
                rule="COPYRIGHT_TERM",
                message=f"提示词中检测到 {len(matched_terms)} 个专有名词/品牌词，易触发版权审核或侵权风险。",
                matched=", ".join(matched_terms),
                suggestion="请按 references/compliance-visual-translation.md 全部降维为“形·色·质·动”纯光学视觉描写。",
            )
        )

    # 2. Modern public venue x high-risk destruction co-occurrence
    venues = [v for v in MODERN_PUBLIC_VENUES if v in normalized]
    risks = [r for r in HIGH_RISK_DESTRUCTION if r in normalized]
    if venues and risks:
        issues.append(
            Issue(
                severity="ERROR",
                rule="CO_OCCURRENCE_RISK",
                message="检测到“现代公共场所 × 高危破坏/伤害词”共现，极易触发平台风控拒审。",
                matched=f"场所({', '.join(venues)}) × 动作({', '.join(risks)})",
                suggestion="现代公共场所仅做跑酷闪避/水花/喜剧交互，或将强对抗转移至架空遗迹/古代擂台并改用安全力学词（震退、盛放、化作光尘）。",
            )
        )

    # 3. 2D flat manga face symbols on 2.5D/3D characters
    face_hits = [s for s in MANGA_2D_FACE_SYMBOLS if s in normalized]
    if face_hits:
        sev = "ERROR" if (style_id in STYLIZED_3D_IDS or mode == "video") else "WARNING"
        issues.append(
            Issue(
                severity=sev,
                rule="FLAT_MANGA_FACE_SYMBOL",
                message="检测到平面漫画情绪符号，在 2.5D/3D 立体人脸上容易被渲染成贴在皮肤上的黑墨渍。",
                matched=", ".join(face_hits),
                suggestion="改写为可见物理微演技（如眼镜下滑半寸、眼神左右偷瞄、手指扣紧、喉结滚动）。",
            )
        )

    # 4. Negative style phrasing that backfires in Kling 4.5
    for pat, advice in NEGATIVE_STYLE_PATTERNS:
        m = re.search(pat, normalized)
        if m:
            issues.append(
                Issue(
                    severity="WARNING",
                    rule="NEGATIVE_STYLE_PHRASE",
                    message="画风材质描述含否定词，容易反向激活被否定的塑料/3D 特征。",
                    matched=m.group(0),
                    suggestion=advice,
                )
            )

    # 5. Abstract non-visual emotion adjectives
    emo_hits = [e for e in ABSTRACT_EMOTION_WORDS if e in normalized]
    if emo_hits:
        issues.append(
            Issue(
                severity="WARNING",
                rule="ABSTRACT_EMOTION",
                message="检测到抽象心理形容词，视频模型难以直接演出来。",
                matched=", ".join(emo_hits),
                suggestion="改写为摄影机能直接拍到的肢体动作、微表情与物体物理反馈。",
            )
        )

    # 6. Stationary battle cliches
    stat_hits = [c for c in STATIONARY_CLICHES if c in normalized]
    if stat_hits:
        issues.append(
            Issue(
                severity="WARNING",
                rule="STATIONARY_COMBAT",
                message="检测到站桩放波类弱动作描述，容易导致画面呆板拖沓。",
                matched=", ".join(stat_hits),
                suggestion="参考引擎 E1，改为第 0 秒贴脸交锋或蓄力后超音速近身破防与持续地形战损。",
            )
        )

    # 7. Clean closure & ending stability checks
    has_clean_closure = any(
        kw in normalized.lower()
        for kw in ("无水印", "无画面文字", "无文字", "zero text", "no text", "zero watermark")
    )
    if not has_clean_closure:
        issues.append(
            Issue(
                severity="WARNING",
                rule="MISSING_CLEAN_CLOSURE",
                message="缺少防乱码/无水印收口声明。",
                suggestion="建议在文末补充“无字幕，无画面文字，无水印”（英文生图词补“zero text, zero watermark”）。",
            )
        )

    if mode == "video":
        has_end_hold = any(kw in normalized for kw in ("定格", "稳态", "收尾", "保持", "渐隐", "hold"))
        if not has_end_hold:
            issues.append(
                Issue(
                    severity="INFO",
                    rule="MISSING_ENDING_HOLD",
                    message="未检测到结尾 2–3 秒稳态定格提示，长视频临门一脚可能出现画面漂移。",
                    suggestion="建议在最后 2–3 秒显式写明人物姿态与构图保持稳态定格收口。",
                )
            )

    return issues


def format_report(issues: Iterable[Issue], label: str = "prompt") -> str:
    issue_list = list(issues)
    errs = sum(1 for i in issue_list if i.severity == "ERROR")
    warns = sum(1 for i in issue_list if i.severity == "WARNING")
    infos = sum(1 for i in issue_list if i.severity == "INFO")
    lines = [f"[{label}] 体检结果：ERROR={errs}  WARNING={warns}  INFO={infos}"]
    if not issue_list:
        lines.append("  PASS: 未发现红线冲突或脱敏问题。")
        return "\n".join(lines)
    for item in issue_list:
        detail = f"（命中：{item.matched}）" if item.matched else ""
        lines.append(f"  - [{item.severity}] {item.rule}: {item.message}{detail}")
        if item.suggestion:
            lines.append(f"    建议：{item.suggestion}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lint Kling 4.5 prompts against kling45-style-director guardrails."
    )
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--file", type=Path, help="Path to a prompt .txt or example .md file")
    src_group.add_argument("--text", type=str, help="Inline prompt text to lint")
    parser.add_argument("--mode", choices=["video", "image"], default="video")
    parser.add_argument("--style", type=str, default=None, help="Optional style ID like S22")
    parser.add_argument(
        "--extract-blocks",
        action="store_true",
        help="When reading a Markdown file, lint only fenced code blocks instead of prose headings",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    if args.text is not None:
        blocks = [("inline", args.text)]
    else:
        raw = args.file.read_text(encoding="utf-8")
        if args.extract_blocks or args.file.suffix.lower() == ".md":
            extracted = extract_code_blocks(raw)
            blocks = [(f"{args.file.name}#block{i+1}", b) for i, b in enumerate(extracted)]
            if not blocks:
                blocks = [(args.file.name, raw)]
        else:
            blocks = [(args.file.name, raw)]

    all_reports = []
    has_error = False
    for idx, (label, content) in enumerate(blocks):
        # Auto-infer image vs video mode for multi-block markdown examples if default
        block_mode = args.mode
        if len(blocks) >= 2 and args.file and args.file.suffix.lower() == ".md":
            block_mode = "image" if idx == 0 else "video"
        issues = lint_text(content, mode=block_mode, style_id=args.style)
        if any(i.severity == "ERROR" for i in issues):
            has_error = True
        all_reports.append({"label": label, "mode": block_mode, "issues": [asdict(i) for i in issues]})
        if not args.json:
            print(format_report(issues, label=f"{label} ({block_mode})"))

    if args.json:
        print(json.dumps(all_reports, ensure_ascii=False, indent=2))

    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
