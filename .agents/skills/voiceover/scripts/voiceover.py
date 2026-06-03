#!/usr/bin/env python3
"""
voiceover.py — synthesize a narration WAV from a shortsmith script.json.

Reads {lines:[{text, style?, start_s?, end_s?, kind?}], total_seconds}, speaks
each line, fits it to its time window, pads gaps with silence, and concatenates
to one narration.wav. Also writes script.aligned.json with the REAL start/end of
every line so burn-captions can align word timing exactly.

Engines (pick with --engine, default edge):
  edge    -> edge-tts (free, supports rate/pitch + per-line style)
  kokoro  -> a local kokoro_tts.py you point to with --kokoro-script

Ported from a production faceless-shorts TTS stage (style->rate map, silence
trim, overflow speed-up are all battle-tested).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "+4%"
DEFAULT_PITCH = "+5Hz"

# per-line delivery: map an emotion style to an edge-tts rate
STYLE_TO_RATE = {
    "excited": "+6%", "shouting": "+8%", "cheerful": "+4%", "friendly": "+2%",
    "hopeful": "+3%", "whispering": "-6%", "sad": "-8%", "terrified": "+5%",
    "angry": "+5%",
}


def die(msg: str, code: int = 1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def run(cmd: list[str]):
    if subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode != 0:
        die(f"{cmd[0]} failed")


def duration_of(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        die(f"could not read duration of {path}")
        return 0.0


def decorate_for_style(text: str, style: str | None) -> str:
    if style == "shouting":
        return text.upper().rstrip(".") + "!"
    if style == "excited":
        return text.rstrip(".") + "!" if text.endswith(".") else text
    if style == "whispering":
        return text[:-1] + "..." if text.endswith(".") else text
    if style == "terrified":
        return text[:-1] + "?!" if text.endswith(".") else text
    if style == "angry":
        return text[:-1] + "!!" if text.endswith(".") else text
    return text


def make_silence(seconds: float, out: Path):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
         "-t", f"{max(0.0, seconds):.3f}", "-q:a", "9", "-acodec", "libmp3lame", str(out)])


def trim_silence(src: Path, dst: Path):
    """Trim leading/trailing silence so timing isn't padded by dead air."""
    f = ("silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:"
         "detection=peak,areverse,silenceremove=start_periods=1:start_silence=0.05:"
         "start_threshold=-45dB:detection=peak,areverse")
    run(["ffmpeg", "-y", "-i", str(src), "-af", f,
         "-acodec", "libmp3lame", "-q:a", "2", str(dst)])


def speed_to_fit(src: Path, dst: Path, max_sec: float, cur_sec: float):
    ratio = min(max(1.0, cur_sec / max_sec), 1.5)  # never slow down, cap at 1.5x
    run(["ffmpeg", "-y", "-i", str(src), "-filter:a", f"atempo={ratio:.3f}",
         "-acodec", "libmp3lame", "-q:a", "2", str(dst)])


def tts_edge(text: str, out: Path, voice: str, rate: str, pitch: str):
    if not have("edge-tts"):
        die("edge-tts not installed (pip install edge-tts) — or use --engine kokoro")
    raw = out.with_suffix(".raw.mp3")
    run(["edge-tts", "--voice", voice, "--rate", rate, "--pitch", pitch,
         "--text", text, "--write-media", str(raw)])
    trim_silence(raw, out)
    raw.unlink(missing_ok=True)


def tts_kokoro(text: str, out: Path, kokoro_py: str, kokoro_script: str, voice: str):
    raw_wav = out.with_suffix(".raw.wav")
    run([kokoro_py, kokoro_script, voice, str(raw_wav), text])
    raw_mp3 = out.with_suffix(".raw.mp3")
    run(["ffmpeg", "-y", "-i", str(raw_wav), "-acodec", "libmp3lame", "-q:a", "2", str(raw_mp3)])
    trim_silence(raw_mp3, out)
    raw_wav.unlink(missing_ok=True)
    raw_mp3.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description="Synthesize narration from a script.json.")
    ap.add_argument("script", help="path to script.json")
    ap.add_argument("-o", "--out", default="narration.wav", help="output wav")
    ap.add_argument("--engine", choices=["edge", "kokoro"], default="edge")
    ap.add_argument("--voice", default=None,
                    help="edge-tts voice (default Andrew) or kokoro voice (e.g. af_heart)")
    ap.add_argument("--rate", default=None, help="base edge-tts rate, e.g. +4%%")
    ap.add_argument("--pitch", default=None, help="edge-tts pitch, e.g. +5Hz")
    ap.add_argument("--kokoro-python", default=None, help="python interpreter for kokoro")
    ap.add_argument("--kokoro-script", default=None, help="path to kokoro_tts.py")
    ap.add_argument("--json", action="store_true", help="print a JSON result line")
    args = ap.parse_args()

    for t in ("ffmpeg", "ffprobe"):
        if not have(t):
            die(f"{t} is required (brew install ffmpeg)")

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    lines = script.get("lines")
    if not lines:
        die("script has no 'lines'")

    voice = args.voice or (os.environ.get("EDGE_TTS_VOICE", DEFAULT_VOICE)
                           if args.engine == "edge" else "af_heart")
    base_rate = args.rate or os.environ.get("EDGE_TTS_RATE", DEFAULT_RATE)
    pitch = args.pitch or os.environ.get("EDGE_TTS_PITCH", DEFAULT_PITCH)

    if args.engine == "kokoro":
        kpy = args.kokoro_python or os.environ.get("KOKORO_PYTHON")
        kscript = args.kokoro_script or os.environ.get("KOKORO_SCRIPT")
        if not (kpy and kscript and Path(kpy).exists() and Path(kscript).exists()):
            die("kokoro engine needs --kokoro-python and --kokoro-script (or env "
                "KOKORO_PYTHON / KOKORO_SCRIPT) pointing at a valid interpreter + script")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    aligned: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="sm_vo_") as td:
        work = Path(td)
        segments: list[Path] = []
        cursor = 0.0
        has_timing = any("start_s" in l for l in lines)

        for i, line in enumerate(lines):
            text = str(line.get("text", "")).strip()
            if not text:
                continue
            style = line.get("style")

            # if the script carries explicit start_s, honor it; else lay lines
            # back-to-back. A `kind: dialog` line is a caption-only silent gap.
            if has_timing and "start_s" in line:
                start_s = float(line["start_s"])
                if start_s > cursor + 0.02:
                    sil = work / f"pre_{i:03d}.mp3"
                    make_silence(start_s - cursor, sil)
                    segments.append(sil)
                    cursor = start_s
                nxt = lines[i + 1].get("start_s") if i + 1 < len(lines) else None
                window = max(0.5, (float(nxt) - start_s - 0.05) if nxt is not None
                            else float(line.get("end_s", start_s + 4)) - start_s)
            else:
                start_s = cursor
                window = 1e9  # no constraint when laying back-to-back

            if line.get("kind") == "dialog":
                dur = max(0.5, float(line.get("end_s", start_s + 1)) - start_s)
                sil = work / f"dlg_{i:03d}.mp3"
                make_silence(dur, sil)
                segments.append(sil)
            else:
                seg = work / f"{i:03d}.mp3"
                rate = STYLE_TO_RATE.get(style, base_rate)
                spoken = decorate_for_style(text, style)
                if args.engine == "kokoro":
                    tts_kokoro(spoken, seg, kpy, kscript, voice)
                else:
                    tts_edge(spoken, seg, voice, rate, pitch)
                dur = duration_of(seg)
                if dur > window:
                    fit = work / f"{i:03d}_fit.mp3"
                    speed_to_fit(seg, fit, window, dur)
                    seg = fit
                    dur = duration_of(seg)
                segments.append(seg)

            aligned.append({"start_s": round(start_s, 3),
                            "end_s": round(start_s + dur, 3),
                            "text": text, "style": style})
            cursor = start_s + dur

        if not segments:
            die("no speakable lines produced audio")

        listfile = work / "list.txt"
        listfile.write_text("\n".join(f"file '{p}'" for p in segments), encoding="utf-8")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
             "-ar", "44100", "-ac", "2", str(out_path)])

    aligned_path = out_path.with_name("script.aligned.json")
    aligned_path.write_text(json.dumps(
        {"lines": aligned, "total_seconds": round(cursor, 2)}, indent=2), encoding="utf-8")

    result = {"output": str(out_path), "aligned": str(aligned_path),
              "duration": round(cursor, 2), "lines": len(aligned), "engine": args.engine}
    if args.json:
        print(json.dumps(result))
    else:
        print(f"\n✓ wrote {out_path}  ({result['duration']}s, {result['lines']} lines, "
              f"{args.engine}) + {aligned_path.name}")


if __name__ == "__main__":
    main()
