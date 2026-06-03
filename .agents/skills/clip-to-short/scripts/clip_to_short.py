#!/usr/bin/env python3
"""
clip_to_short.py — turn a long video (URL or local file) into a 9:16 short.

Pipeline: fetch -> transcribe -> pick a highlight window -> crop to 1080x1920
-> burn word-aware captions -> optional title card -> faststart MP4.

External tools (must be on PATH): ffmpeg, ffprobe. Optional: yt-dlp (for URLs),
whisper (for auto-captions). All are checked up front with a clear message.

The ffmpeg filter graphs here are lifted from a production faceless-shorts
pipeline, so the crop/caption/encode settings are battle-tested defaults.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---- 9:16 + caption defaults (proven in production) ------------------------

TARGET_W, TARGET_H, FPS = 1080, 1920, 30

# ASS force_style pairs for the burned subtitles. White fill, black box,
# centered, lifted off the bottom — readable on any background.
SUB_STYLE_PAIRS = [
    "FontName=Arial",
    "FontSize=20",
    "PrimaryColour=&H00FFFFFF",
    "OutlineColour=&H00000000",
    "BackColour=&H80000000",
    "BorderStyle=4",
    "Outline=1",
    "Shadow=0",
    "MarginV=120",
    "Alignment=2",
    "Bold=1",
]


def die(msg: str, code: int = 1) -> "None":
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


_FILTERS_CACHE: set[str] | None = None


def ffmpeg_has_filter(name: str) -> bool:
    """True if this ffmpeg build ships the given filter. Some builds (e.g. a
    minimal Homebrew ffmpeg) lack drawtext (no libfreetype) or subtitles
    (no libass), so callers degrade gracefully instead of crashing."""
    global _FILTERS_CACHE
    if _FILTERS_CACHE is None:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                             capture_output=True, text=True)
        _FILTERS_CACHE = set(re.findall(r"^\s*\S+\s+(\w+)", out.stdout, re.M))
    return name in _FILTERS_CACHE


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        die(f"{cmd[0]} exited {proc.returncode}")


def ffprobe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        die(f"could not read duration of {path}")
        return 0.0


# ---- fetch -----------------------------------------------------------------

def fetch_source(src: str, workdir: Path) -> Path:
    """Return a local video path. `src` is a URL (yt-dlp) or an existing file."""
    p = Path(src)
    if p.exists():
        return p
    if not have("yt-dlp"):
        die("source is a URL but yt-dlp is not installed (brew install yt-dlp)")
    out = workdir / "source.%(ext)s"
    run([
        "yt-dlp",
        "-f", "bv*[height<=1920]+ba/b[height<=1920]/best",
        "--merge-output-format", "mp4",
        "-o", str(out),
        "--no-warnings",
        src,
    ])
    vids = [f for f in workdir.iterdir()
            if f.name.startswith("source.") and f.suffix in (".mp4", ".webm", ".mkv")]
    if not vids:
        die("yt-dlp produced no video")
    return vids[0]


# ---- highlight window ------------------------------------------------------

def pick_window(total: float, start: float | None, length: float) -> tuple[float, float]:
    """Choose [start, start+length]. If start is None, start a touch in from 0
    to skip cold intros, clamped to the clip."""
    length = min(length, total)
    if start is None:
        start = min(max(0.0, total * 0.08), max(0.0, total - length))
    start = max(0.0, min(start, max(0.0, total - length)))
    return start, length


# ---- transcribe (optional) -------------------------------------------------

def transcribe_srt(video: Path, workdir: Path, language: str | None) -> Path | None:
    if not have("whisper"):
        print("note: whisper not found — rendering without captions", file=sys.stderr)
        return None
    model = os.environ.get("WHISPER_MODEL", "small")
    cmd = [
        "whisper", str(video),
        "--model", model,
        "--output_format", "srt",
        "--output_dir", str(workdir),
        "--fp16", "False",
        "--verbose", "False",
    ]
    # translate-to-English when a non-English source language is given
    if language and language.lower() not in ("en", "english"):
        cmd += ["--task", "translate", "--language", language]
    run(cmd)
    srt = workdir / (video.stem + ".srt")
    return srt if srt.exists() else None


def shift_srt(srt_text: str, offset: float, max_len: float) -> str:
    """Re-base SRT timestamps so the picked window starts at 0; drop blocks
    outside [0, max_len]. Ported from the pipeline's mergeSrts()."""
    def to_sec(h, m, s, ms):
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    def fmt(t):
        h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
        ms = round((t - int(t)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    out, counter = [], 1
    for block in re.split(r"\n\n+", srt_text):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        m = re.match(
            r"(\d+):(\d+):(\d+)[.,](\d+)\s*-->\s*(\d+):(\d+):(\d+)[.,](\d+)", lines[1])
        if not m:
            continue
        start = to_sec(*m.group(1, 2, 3, 4)) - offset
        end = to_sec(*m.group(5, 6, 7, 8)) - offset
        if end <= 0 or start >= max_len:
            continue
        start = max(0.0, start); end = min(max_len, end)
        out.append(f"{counter}\n{fmt(start)} --> {fmt(end)}\n" + "\n".join(lines[2:]) + "\n")
        counter += 1
    return "\n".join(out)


# ---- ffmpeg escaping -------------------------------------------------------

def escape_filter_path(s: str) -> str:
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


# ---- render ----------------------------------------------------------------

def render(video: Path, start: float, length: float, srt: Path | None,
           title: str | None, out: Path, fit: str) -> dict:
    """Render the short. Returns which optional overlays were actually applied
    (some ffmpeg builds lack the needed filters)."""
    applied = {"captions": False, "title": False}
    if fit == "contain":
        scale = (f"scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=decrease,"
                 f"pad={TARGET_W}:{TARGET_H}:(ow-iw)/2:(oh-ih)/2:color=black")
    else:  # cover (default)
        scale = (f"scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=increase,"
                 f"crop={TARGET_W}:{TARGET_H}")
    vf_parts = [f"{scale},fps={FPS}"]

    if srt is not None:
        if ffmpeg_has_filter("subtitles"):
            style = "\\,".join(SUB_STYLE_PAIRS)
            vf_parts.append(f"subtitles={escape_filter_path(str(srt))}:force_style={style}")
            applied["captions"] = True
        else:
            print("note: this ffmpeg build lacks the 'subtitles' filter (libass) — "
                  "rendering without burned captions", file=sys.stderr)
    if title:
        if ffmpeg_has_filter("drawtext"):
            safe = re.sub(r"['\":\\]", "", title)
            vf_parts.append(
                f"drawtext=text={safe}:fontcolor=white:fontsize=72:bordercolor=black:"
                f"borderw=4:x=(w-text_w)/2:y=180:enable=lt(t\\,1.8)")
            applied["title"] = True
        else:
            print("note: this ffmpeg build lacks the 'drawtext' filter (libfreetype) — "
                  "skipping the title card", file=sys.stderr)

    run([
        "ffmpeg", "-y",
        "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", str(video),
        "-vf", ",".join(vf_parts),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart",
        "-t", f"{length:.3f}",
        str(out),
    ])
    return applied


def main() -> None:
    ap = argparse.ArgumentParser(description="Turn a long video into a 9:16 short.")
    ap.add_argument("source", help="video URL or local file path")
    ap.add_argument("-o", "--out", default="short.mp4", help="output mp4 path")
    ap.add_argument("--start", type=float, default=None,
                    help="highlight start (sec); default auto-skips the intro")
    ap.add_argument("--length", type=float, default=30.0,
                    help="short length in seconds (default 30)")
    ap.add_argument("--title", default=None, help="optional title-card text (first 1.8s)")
    ap.add_argument("--language", default=None,
                    help="source language for caption translate-to-English, e.g. Chinese")
    ap.add_argument("--fit", choices=["cover", "contain"], default="cover",
                    help="cover-crop (default) or pillarbox landscape sources")
    ap.add_argument("--no-captions", action="store_true", help="skip transcription/captions")
    ap.add_argument("--json", action="store_true", help="print a JSON result line")
    args = ap.parse_args()

    for t in ("ffmpeg", "ffprobe"):
        if not have(t):
            die(f"{t} is required (brew install ffmpeg)")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="shortsmith_") as td:
        work = Path(td)
        video = fetch_source(args.source, work)
        total = ffprobe_duration(video)
        start, length = pick_window(total, args.start, args.length)

        srt_path: Path | None = None
        if not args.no_captions:
            full_srt = transcribe_srt(video, work, args.language)
            if full_srt:
                shifted = shift_srt(full_srt.read_text(encoding="utf-8"), start, length)
                srt_path = work / "window.srt"
                srt_path.write_text(shifted, encoding="utf-8")

        applied = render(video, start, length, srt_path, args.title, out_path, args.fit)

    result = {
        "output": str(out_path),
        "start": round(start, 2),
        "length": round(length, 2),
        "captions": applied["captions"],
        "title": applied["title"],
        "source_duration": round(total, 2),
    }
    if args.json:
        print(json.dumps(result))
    else:
        print(f"\n✓ wrote {out_path}  ({result['length']}s, "
              f"captions={result['captions']}, title={result['title']})")


if __name__ == "__main__":
    main()
