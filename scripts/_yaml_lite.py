"""Zero-dependency lightweight YAML subset parser for kling45-style-director.

Supports the structured YAML subset used across styles/, viral-cases/, and agents/:
- nested mappings (key: value / key:)
- block sequences (- item / - key: val)
- inline bracket sequences ([a, b, c])
- quoted and unquoted scalars, integers, booleans, and `#` full-line comments
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (
        val.startswith("'") and val.endswith("'")
    ):
        inner = val[1:-1]
        if val.startswith('"'):
            inner = inner.replace('\\"', '"').replace("\\n", "\n")
        return inner
    if val.startswith("[") and val.endswith("]"):
        body = val[1:-1].strip()
        if not body:
            return []
        items = []
        buf = []
        in_s = False
        in_d = False
        for ch in body:
            if ch == "'" and not in_d:
                in_s = not in_s
                buf.append(ch)
            elif ch == '"' and not in_s:
                in_d = not in_d
                buf.append(ch)
            elif ch == "," and not in_s and not in_d:
                items.append(_parse_scalar("".join(buf)))
                buf = []
            else:
                buf.append(ch)
        if buf:
            items.append(_parse_scalar("".join(buf)))
        return items
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if val.isdigit() or (val.startswith("-") and val[1:].isdigit()):
        return int(val)
    return val


def _split_kv(text: str) -> tuple[str, str] | None:
    in_s = False
    in_d = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_d:
            escaped = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == ":" and not in_s and not in_d:
            if idx + 1 == len(text) or text[idx + 1].isspace():
                return text[:idx].strip(), text[idx + 1 :].strip()
    return None


def loads(content: str) -> Any:
    """Parse a YAML string into standard Python dicts/lists/scalars."""
    lines: list[tuple[int, str]] = []
    for raw_line in content.splitlines():
        cleaned = _strip_comment(raw_line)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((indent, cleaned.lstrip(" ")))

    if not lines:
        return None

    def parse_block(index: int, base_indent: int) -> tuple[Any, int]:
        if index >= len(lines):
            return None, index
        indent, text = lines[index]
        if text.startswith("- ") or text == "-":
            return parse_list(index, indent)
        return parse_dict(index, indent)

    def parse_list(index: int, list_indent: int) -> tuple[list[Any], int]:
        result: list[Any] = []
        while index < len(lines):
            indent, text = lines[index]
            if indent < list_indent or not (text.startswith("- ") or text == "-"):
                break
            if indent > list_indent:
                break
            item_text = text[2:].strip() if text.startswith("- ") else ""
            index += 1
            if not item_text:
                if index < len(lines) and lines[index][0] > list_indent:
                    child, index = parse_block(index, lines[index][0])
                    result.append(child)
                else:
                    result.append(None)
                continue

            kv = _split_kv(item_text)
            if kv is not None:
                k, v_raw = kv
                obj: dict[str, Any] = {}
                if v_raw == "":
                    if index < len(lines) and lines[index][0] > list_indent + 2:
                        child, index = parse_block(index, lines[index][0])
                        obj[k] = child
                    elif index < len(lines) and lines[index][0] > list_indent:
                        # Handle list indented directly under mapping key inside list item
                        child, index = parse_block(index, lines[index][0])
                        obj[k] = child
                    else:
                        obj[k] = None
                else:
                    obj[k] = _parse_scalar(v_raw)

                # Parse remaining sibling keys of this list-item mapping
                item_map_indent = list_indent + 2
                if index < len(lines) and lines[index][0] >= item_map_indent:
                    actual_indent = lines[index][0]
                    while index < len(lines):
                        c_indent, c_text = lines[index]
                        if c_indent < actual_indent:
                            break
                        if c_indent == actual_indent and (
                            c_text.startswith("- ") or c_text == "-"
                        ):
                            break
                        ckv = _split_kv(c_text)
                        if ckv is None:
                            break
                        ck, cv_raw = ckv
                        index += 1
                        if cv_raw == "":
                            if index < len(lines) and lines[index][0] > actual_indent:
                                child, index = parse_block(index, lines[index][0])
                                obj[ck] = child
                            else:
                                obj[ck] = None
                        else:
                            obj[ck] = _parse_scalar(cv_raw)
                result.append(obj)
            else:
                result.append(_parse_scalar(item_text))
        return result, index

    def parse_dict(index: int, map_indent: int) -> tuple[dict[str, Any], int]:
        result: dict[str, Any] = {}
        while index < len(lines):
            indent, text = lines[index]
            if indent < map_indent:
                break
            if indent > map_indent:
                break
            if text.startswith("- ") or text == "-":
                break
            kv = _split_kv(text)
            if kv is None:
                raise ValueError(f"Invalid YAML mapping line: {text!r}")
            k, v_raw = kv
            index += 1
            if v_raw == "":
                if index < len(lines) and lines[index][0] > map_indent:
                    child, index = parse_block(index, lines[index][0])
                    result[k] = child
                else:
                    result[k] = None
            else:
                result[k] = _parse_scalar(v_raw)
        return result, index

    parsed, _ = parse_block(0, lines[0][0])
    return parsed


def load_file(path: str | Path) -> Any:
    return loads(Path(path).read_text(encoding="utf-8"))
