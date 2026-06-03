#!/usr/bin/env python3
"""
validate_script.py — sanity-check a shortsmith script.json before TTS.

Checks the schema shape, per-line word counts, total word count vs.
total_seconds (read speed), and style values. Prints warnings (non-fatal) and
errors (fatal). Exit code 0 = usable, 1 = has errors.

Usage: validate_script.py path/to/script.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

VALID_STYLES = {
    "excited", "friendly", "whispering", "terrified",
    "angry", "shouting", "sad", "cheerful", "hopeful",
}
WORDS_PER_SEC = 2.7  # the read-speed target the script rules assume


def words(text: str) -> int:
    return len(re.findall(r"\S+", text))


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_script.py path/to/script.json", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"error: {path} not found", file=sys.stderr)
        return 1

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"error: invalid JSON — {e}", file=sys.stderr)
        return 1

    errors: list[str] = []
    warnings: list[str] = []

    lines = data.get("lines")
    if not isinstance(lines, list) or not lines:
        errors.append("'lines' must be a non-empty array")
        lines = []

    total_words = 0
    for i, ln in enumerate(lines, 1):
        if not isinstance(ln, dict) or not str(ln.get("text", "")).strip():
            errors.append(f"line {i}: missing non-empty 'text'")
            continue
        w = words(ln["text"])
        total_words += w
        if w > 12:
            warnings.append(f"line {i} is {w} words (>12) — split it for cleaner captions")
        if w < 3:
            warnings.append(f"line {i} is only {w} words — very short")
        style = ln.get("style")
        if style is not None and style not in VALID_STYLES:
            warnings.append(f"line {i}: unknown style '{style}' (will default)")

    if not data.get("hook"):
        warnings.append("no 'hook' field — make sure line 1 lands in the first 6-10 words")
    if not data.get("title_suggestion"):
        warnings.append("no 'title_suggestion' — the metadata skill will want one")

    target = data.get("total_seconds")
    if isinstance(target, (int, float)) and total_words:
        est = total_words / WORDS_PER_SEC
        drift = abs(est - target)
        if drift > max(6, 0.2 * target):
            warnings.append(
                f"{total_words} words ≈ {est:.0f}s read, but total_seconds={target} "
                f"(off by {drift:.0f}s) — adjust word count or the target")
    elif not isinstance(target, (int, float)):
        warnings.append("no numeric 'total_seconds'")

    n_lines = len([l for l in lines if isinstance(l, dict) and l.get("text")])
    if n_lines and not (8 <= n_lines <= 22):
        warnings.append(f"{n_lines} lines — aim for ~12-20")

    for w in warnings:
        print(f"warn:  {w}")
    for e in errors:
        print(f"error: {e}", file=sys.stderr)

    if errors:
        print(f"\n✗ {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"\n✓ valid — {n_lines} lines, {total_words} words"
          + (f", target {target}s" if isinstance(target, (int, float)) else "")
          + (f", {len(warnings)} warning(s)" if warnings else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
