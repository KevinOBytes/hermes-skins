#!/usr/bin/env python3
"""Validate every skin in skins/.

Checks structure, hex values, the full key set, and WCAG contrast for the text
and semantic pairs that decide whether a skin is readable. Exits non-zero on any
failure, so CI can gate a pull request.

Usage: python scripts/validate.py [--skins DIR] [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

HEX_CHARS = "0123456789abcdefABCDEF"

# Keys every skin in this pack is expected to define, so that no surface
# silently falls back to another skin's colours.
REQUIRED = [
    "background", "status_bar_bg", "voice_status_bg", "selection_bg",
    "completion_menu_bg", "completion_menu_current_bg",
    "completion_menu_meta_bg", "completion_menu_meta_current_bg",
    "banner_title", "ui_primary", "banner_text", "ui_text", "prompt",
    "banner_dim", "status_bar_dim",
    "banner_border", "ui_border", "session_border", "input_rule",
    "response_border",
    "ui_accent", "banner_accent", "ui_tool", "ui_thinking", "ui_label",
    "session_label", "shell_dollar",
    "ui_ok", "ui_warn", "ui_error",
    "status_bar_text", "status_bar_strong", "status_bar_good",
    "status_bar_warn", "status_bar_bad", "status_bar_critical",
    "diff_added", "diff_added_word", "diff_removed", "diff_removed_word",
    "syntax_string", "syntax_number", "syntax_keyword", "syntax_comment",
]

# (label, foreground, background, minimum ratio)
PAIRS = [
    ("headings", "banner_title", "background", 7.0),
    ("body", "banner_text", "background", 7.0),
    ("prompt", "prompt", "background", 7.0),
    ("accent", "ui_accent", "background", 4.5),
    ("tool markers", "ui_tool", "background", 4.5),
    ("thinking", "ui_thinking", "background", 4.5),
    ("labels", "ui_label", "background", 4.5),
    ("success", "ui_ok", "background", 4.5),
    ("warning", "ui_warn", "background", 4.5),
    ("error", "ui_error", "background", 4.5),
    ("muted", "banner_dim", "background", 3.0),
    ("status text", "status_bar_text", "status_bar_bg", 4.5),
    ("menu current", "banner_text", "completion_menu_current_bg", 4.5),
    ("diff added text", "diff_added_word", "background", 3.0),
    ("diff removed text", "diff_removed_word", "background", 3.0),
]


def _channel(value: int) -> float:
    c = value / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def distance(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b))) ** 0.5


def valid_hex(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 7
        and value.startswith("#")
        and all(ch in HEX_CHARS for ch in value[1:])
    )


def check_skin(path: Path) -> dict:
    problems: list[str] = []
    rows: list[tuple[str, float, float]] = []

    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        return {"skin": path.stem, "ok": False, "problems": [f"YAML error: {exc}"],
                "ratios": []}

    if not isinstance(data, dict):
        return {"skin": path.stem, "ok": False, "problems": ["not a mapping"],
                "ratios": []}

    name = data.get("name")
    if name != path.stem:
        problems.append(f"name {name!r} does not match file {path.stem!r}")
    if not str(data.get("description", "")).strip():
        problems.append("missing description")

    colors = data.get("colors")
    if not isinstance(colors, dict):
        return {"skin": path.stem, "ok": False, "problems": ["no colors mapping"],
                "ratios": []}

    missing = [k for k in REQUIRED if k not in colors]
    if missing:
        problems.append(f"missing keys: {', '.join(missing)}")

    bad = [k for k, v in colors.items() if not valid_hex(v)]
    if bad:
        problems.append(f"invalid hex: {', '.join(bad)}")

    for label, fg_key, bg_key, minimum in PAIRS:
        if fg_key not in colors or bg_key not in colors:
            continue
        if not (valid_hex(colors[fg_key]) and valid_hex(colors[bg_key])):
            continue
        ratio = contrast(colors[fg_key], colors[bg_key])
        rows.append((label, ratio, minimum))
        if ratio < minimum:
            problems.append(
                f"{label}: {ratio:.2f}:1 below {minimum}:1 "
                f"({fg_key} on {bg_key})")

    # An accent that sits near the error colour turns ordinary highlights into
    # false alarms, so require visible separation.
    if valid_hex(colors.get("ui_accent")) and valid_hex(colors.get("ui_error")):
        gap = distance(colors["ui_accent"], colors["ui_error"])
        if gap < 60:
            problems.append(
                f"accent and error are too close ({gap:.0f} RGB distance)")

    return {"skin": path.stem, "ok": not problems, "problems": problems,
            "ratios": rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skins", default="skins", help="directory of skin YAMLs")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()

    root = Path(args.skins)
    paths = sorted(root.glob("*.yaml"))
    if not paths:
        print(f"no skins found in {root}", file=sys.stderr)
        return 2

    results = [check_skin(p) for p in paths]
    failed = [r for r in results if not r["ok"]]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            status = "PASS" if result["ok"] else "FAIL"
            print(f"\n{status}  {result['skin']}")
            for label, ratio, minimum in result["ratios"]:
                print(f"      {label:18} {ratio:5.2f}:1 (min {minimum})")
            for problem in result["problems"]:
                print(f"      ! {problem}")
        print(f"\n{len(results) - len(failed)}/{len(results)} skins valid")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
