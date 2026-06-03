#!/usr/bin/env python3
"""
check_metadata.py — lint short-form upload metadata against the ttdy rules.

Checks: title length (<70), emoji count (<=1, at the end), tag count (3-5) and
'#' prefixes, and a description that's substantial enough. Warnings are
non-fatal; hard rule violations exit 1.

Usage:
  check_metadata.py --title "..." --tags "#a #b #c" --description "..."
Read the description from stdin with --description -.
"""
from __future__ import annotations

import argparse
import re
import sys

# rough emoji detection (covers the common pictographic ranges)
EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF←-⇿⬀-⯿]"
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--tags", default="", help="space- or comma-separated hashtags")
    ap.add_argument("--description", default="", help="text, or '-' to read stdin")
    args = ap.parse_args()

    desc = sys.stdin.read() if args.description == "-" else args.description

    errors: list[str] = []
    warnings: list[str] = []

    # title
    t = args.title.strip()
    if len(t) > 70:
        errors.append(f"title is {len(t)} chars (>70) — it will truncate on mobile")
    if len(t) < 15:
        warnings.append(f"title is only {len(t)} chars — likely too thin to hook")
    emojis = EMOJI.findall(t)
    if len(emojis) > 1:
        errors.append(f"title has {len(emojis)} emoji — use at most 1, at the end")
    elif emojis and not EMOJI.search(t.strip()[-2:]):
        warnings.append("title emoji isn't at the end")

    # tags
    raw = [x for x in re.split(r"[,\s]+", args.tags.strip()) if x]
    if raw:
        n = len(raw)
        if not (3 <= n <= 5):
            errors.append(f"{n} tags — use 3-5 (tags barely affect Shorts ranking)")
        missing_hash = [x for x in raw if not x.startswith("#")]
        if missing_hash:
            warnings.append(f"tags missing '#': {', '.join(missing_hash)}")
    else:
        warnings.append("no tags provided")

    # description
    d = desc.strip()
    if d:
        paras = [p for p in re.split(r"\n\s*\n", d) if p.strip()]
        wc = len(re.findall(r"\S+", d))
        if wc < 25:
            warnings.append(f"description is {wc} words — aim for 3-5 short paragraphs")
        if len(paras) < 2:
            warnings.append("description is one block — break into 3-5 short paragraphs")
        if not re.search(r"(tag|comment|who|drop a|let me know|↓|👇)", d, re.I):
            warnings.append("no comment-driving CTA detected in the description")
        if len(EMOJI.findall(d)) > 2:
            warnings.append("description has several emoji — keep it to ~1, editorial tone")
    else:
        warnings.append("no description provided")

    for w in warnings:
        print(f"warn:  {w}")
    for e in errors:
        print(f"error: {e}", file=sys.stderr)

    if errors:
        print(f"\n✗ {len(errors)} hard issue(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"\n✓ metadata passes ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
