#!/usr/bin/env python3
"""
publish_checklist.py — pre-upload QA gate for a short-form video.

Probes a finished MP4 and checks it's safe to post: vertical 9:16 aspect, a
sane duration band, a real audio track at a reasonable loudness, and a
fast-start (streamable) MP4. Prints a pass/warn/fail report. Exit 0 if no hard
failures, 1 otherwise.

Loudness uses ffmpeg's loudnorm analysis (EBU R128). Social platforms normalize
to roughly -14 LUFS; we warn if the clip is far from that.

Usage: publish_checklist.py final.mp4 [--min 15 --max 60 --json]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGET_LUFS = -14.0
LUFS_TOLERANCE = 3.0


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True)
    if out.returncode != 0:
        print(f"error: ffprobe could not read {path}", file=sys.stderr)
        sys.exit(1)
    return json.loads(out.stdout)


def measure_lufs(path: Path) -> float | None:
    """Run loudnorm in analysis mode and parse measured integrated loudness."""
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af",
         "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    m = re.search(r'"input_i"\s*:\s*"(-?\d+(?:\.\d+)?)"', out.stderr)
    return float(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description="Pre-upload QA for a short.")
    ap.add_argument("video")
    ap.add_argument("--min", type=float, default=15.0, help="min duration (s)")
    ap.add_argument("--max", type=float, default=60.0, help="max duration (s)")
    ap.add_argument("--no-loudness", action="store_true", help="skip the loudness check (slow)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    for t in ("ffprobe", "ffmpeg"):
        if not have(t):
            print(f"error: {t} is required (brew install ffmpeg)", file=sys.stderr)
            return 1

    path = Path(args.video)
    if not path.exists():
        print(f"error: {path} not found", file=sys.stderr)
        return 1

    info = probe(path)
    vstreams = [s for s in info["streams"] if s.get("codec_type") == "video"]
    astreams = [s for s in info["streams"] if s.get("codec_type") == "audio"]

    checks: list[tuple[str, str, str]] = []  # (level, label, detail)  level in pass/warn/fail

    # --- aspect ratio ---
    if not vstreams:
        checks.append(("fail", "video", "no video stream"))
        w = h = 0
    else:
        w = int(vstreams[0].get("width", 0)); h = int(vstreams[0].get("height", 0))
        ratio = w / h if h else 0
        target = 9 / 16
        if abs(ratio - target) < 0.02:
            checks.append(("pass", "aspect", f"{w}x{h} (9:16)"))
        elif ratio < 1:
            checks.append(("warn", "aspect", f"{w}x{h} is vertical but not 9:16 (ratio {ratio:.3f})"))
        else:
            checks.append(("fail", "aspect", f"{w}x{h} is not vertical — Shorts/Reels want 9:16"))
        if h < 1280:
            checks.append(("warn", "resolution", f"height {h}px is low — prefer 1920 (1080x1920)"))

    # --- duration ---
    dur = float(info["format"].get("duration", 0))
    if args.min <= dur <= args.max:
        checks.append(("pass", "duration", f"{dur:.1f}s (in {args.min:.0f}-{args.max:.0f}s)"))
    elif dur < args.min:
        checks.append(("warn", "duration", f"{dur:.1f}s is under {args.min:.0f}s — very short"))
    else:
        checks.append(("fail", "duration", f"{dur:.1f}s exceeds {args.max:.0f}s for this band"))

    # --- audio presence + loudness ---
    if not astreams:
        checks.append(("fail", "audio", "no audio track"))
    else:
        checks.append(("pass", "audio", f"{astreams[0].get('codec_name','?')} track present"))
        if not args.no_loudness:
            lufs = measure_lufs(path)
            if lufs is None:
                checks.append(("warn", "loudness", "could not measure loudness"))
            elif abs(lufs - TARGET_LUFS) <= LUFS_TOLERANCE:
                checks.append(("pass", "loudness", f"{lufs:.1f} LUFS (~{TARGET_LUFS:.0f} target)"))
            else:
                checks.append(("warn", "loudness",
                               f"{lufs:.1f} LUFS — platforms target ~{TARGET_LUFS:.0f}; "
                               f"{'too quiet' if lufs < TARGET_LUFS else 'too loud'}"))

    # --- faststart (streamable) ---
    # moov before mdat lets the clip start playing before it's fully downloaded.
    head = path.open("rb").read(1_000_000)
    moov = head.find(b"moov"); mdat = head.find(b"mdat")
    if moov != -1 and (mdat == -1 or moov < mdat):
        checks.append(("pass", "faststart", "moov atom up front"))
    else:
        checks.append(("warn", "faststart", "not faststart — re-export with -movflags +faststart"))

    # --- report ---
    icon = {"pass": "✓", "warn": "!", "fail": "✗"}
    for level, label, detail in checks:
        print(f"  {icon[level]} {label:<11} {detail}")

    fails = sum(1 for c in checks if c[0] == "fail")
    warns = sum(1 for c in checks if c[0] == "warn")
    verdict = "FAIL" if fails else ("OK with warnings" if warns else "READY")
    print(f"\n{verdict} — {fails} fail(s), {warns} warning(s)")

    if args.json:
        print(json.dumps({
            "verdict": verdict, "fails": fails, "warns": warns,
            "checks": [{"level": l, "label": lb, "detail": d} for l, lb, d in checks],
        }))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
