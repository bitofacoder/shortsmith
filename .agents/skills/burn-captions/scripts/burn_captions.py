#!/usr/bin/env python3
"""
burn_captions.py — burn word-by-word center captions into a video.

Input timing comes from either:
  --script script.aligned.json   (shortsmith lines with start_s/end_s), or
  --srt    captions.srt          (standard SRT blocks)

Each line is split into its words and spread evenly across the line's time
window, producing the "one word pops at a time, centered" look. Captions are
rendered as an ASS file (Alignment=5 = middle-center) and burned with ffmpeg's
subtitles filter (libass).

Style is ported from a production faceless-shorts pipeline: bold white, black
outline, uppercase, centered — readable on any background.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

W, H = 1080, 1920
FONT = "Arial"
FONT_SIZE = 96
OUTLINE = 4
MARGIN_LR = 80
WORDS_PER_CHUNK = 1  # 1 = pure word-by-word; bump to 2-3 for phrase pops


def die(msg: str, code: int = 1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def run(cmd: list[str]):
    if subprocess.run(cmd).returncode != 0:
        die(f"{cmd[0]} failed")


def ffmpeg_has_filter(name: str) -> bool:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                         capture_output=True, text=True)
    return name in set(re.findall(r"^\s*\S+\s+(\w+)", out.stdout, re.M))


# ---- load timing -----------------------------------------------------------

def lines_from_script(path: Path) -> list[tuple[float, float, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for ln in data.get("lines", []):
        if "start_s" not in ln or "end_s" not in ln:
            die("script needs start_s/end_s per line — run voiceover first "
                "to produce script.aligned.json")
        out.append((float(ln["start_s"]), float(ln["end_s"]), str(ln["text"]).strip()))
    return out


def lines_from_srt(path: Path) -> list[tuple[float, float, str]]:
    def sec(h, m, s, ms):
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    out = []
    for block in re.split(r"\n\n+", path.read_text(encoding="utf-8")):
        rows = block.strip().split("\n")
        if len(rows) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[.,](\d+)\s*-->\s*(\d+):(\d+):(\d+)[.,](\d+)", rows[1])
        if not m:
            continue
        out.append((sec(*m.group(1, 2, 3, 4)), sec(*m.group(5, 6, 7, 8)),
                    " ".join(rows[2:]).strip()))
    return out


# ---- word-level chunking ---------------------------------------------------

def chunk_words(lines: list[tuple[float, float, str]],
                per_chunk: int = WORDS_PER_CHUNK) -> list[tuple[float, float, str]]:
    """Spread each line's words evenly across its [start, end] window."""
    per_chunk = max(1, per_chunk)
    chunks = []
    for start, end, text in lines:
        words = re.findall(r"\S+", text)
        if not words:
            continue
        groups = [" ".join(words[i:i + per_chunk])
                  for i in range(0, len(words), per_chunk)]
        span = max(0.001, end - start)
        per = span / len(groups)
        for i, g in enumerate(groups):
            chunks.append((start + i * per, start + (i + 1) * per, g))
    return chunks


# ---- ASS build (ported from the pipeline's buildASS) -----------------------

def tc(t: float) -> str:
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    cs = int(round((t - int(t)) * 100))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def esc_ass(s: str) -> str:
    return s.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def build_ass(chunks: list[tuple[float, float, str]]) -> str:
    style = (f"Style: Default,{FONT},{FONT_SIZE},&H00FFFFFF,&H000000FF,&H00000000,"
             f"&H00000000,-1,0,0,0,100,100,0,0,1,{OUTLINE},0,5,{MARGIN_LR},{MARGIN_LR},0,1")
    events = "\n".join(
        f"Dialogue: 0,{tc(a)},{tc(b)},Default,,0,0,0,,{esc_ass(t.upper())}"
        for a, b, t in chunks)
    return (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n"
            f"WrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
            "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding\n"
            f"{style}\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
            "MarginV, Effect, Text\n"
            f"{events}\n")


def esc_filter_path(s: str) -> str:
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def main():
    ap = argparse.ArgumentParser(description="Burn word-by-word center captions into a video.")
    ap.add_argument("video", help="input video (any aspect; not re-cropped here)")
    ap.add_argument("-o", "--out", default="captioned.mp4", help="output mp4")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--script", help="script.aligned.json (from voiceover)")
    src.add_argument("--srt", help="an SRT file")
    ap.add_argument("--audio", default=None,
                    help="optional narration audio to mux in (replaces source audio)")
    ap.add_argument("--words-per-chunk", type=int, default=WORDS_PER_CHUNK,
                    help="words shown at once (1 = word-by-word)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not have("ffmpeg"):
        die("ffmpeg is required (brew install ffmpeg)")
    if not ffmpeg_has_filter("subtitles"):
        die("this ffmpeg build lacks the 'subtitles' filter (libass). Install an "
            "ffmpeg built with libass, e.g. `brew install ffmpeg` from a full bottle.")

    lines = (lines_from_script(Path(args.script)) if args.script
             else lines_from_srt(Path(args.srt)))
    if not lines:
        die("no caption lines found in the input")
    chunks = chunk_words(lines, args.words_per_chunk)

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="sm_cap_") as td:
        ass = Path(td) / "captions.ass"
        ass.write_text(build_ass(chunks), encoding="utf-8")
        vf = f"subtitles={esc_filter_path(str(ass))}"

        cmd = ["ffmpeg", "-y", "-i", str(args.video)]
        if args.audio:
            cmd += ["-i", str(args.audio)]
        cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "20"]
        if args.audio:
            cmd += ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k",
                    "-shortest"]
        else:
            cmd += ["-c:a", "copy"]
        cmd += ["-movflags", "+faststart", str(out_path)]
        run(cmd)

    result = {"output": str(out_path), "lines": len(lines), "word_chunks": len(chunks)}
    if args.json:
        print(json.dumps(result))
    else:
        print(f"\n✓ wrote {out_path}  ({len(chunks)} caption pops from {len(lines)} lines)")


if __name__ == "__main__":
    main()
