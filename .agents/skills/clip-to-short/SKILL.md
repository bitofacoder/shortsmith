---
name: clip-to-short
description: >-
  Turn a long video into a vertical 9:16 short for YouTube Shorts, TikTok, or
  Reels. Use when the user gives a video URL or local file and wants a short
  clip, vertical crop, highlight cut, or auto-captioned short. Triggers on
  "make a short", "clip this video", "turn into a Short/Reel/TikTok",
  "vertical video", "add captions to this clip". Not for full multi-scene edits
  or generating video from text — this cuts and reframes an existing video.
---

# clip-to-short

Turns one long video (a URL or a local file) into a single ready-to-post 9:16
short: it fetches the video, picks a highlight window, crops to 1080×1920, burns
readable captions, and optionally stamps a title card on the opening.

## When to use

Reach for this when the user has **an existing video** and wants a vertical
short out of it. If they only have a topic or a script and no footage, this is
the wrong skill (that's a generation step, not a cut).

## How to run

The script is self-contained. From the skill directory:

```bash
python3 scripts/clip_to_short.py <URL-or-file> -o short.mp4
```

Common options:

| Flag | Meaning | Default |
|------|---------|---------|
| `--length N` | short duration in seconds | `30` |
| `--start N` | highlight start in seconds | auto (skips cold intro) |
| `--title "..."` | title card shown for the first 1.8s | none |
| `--language Chinese` | transcribe **and translate to English** | off |
| `--fit contain` | pillarbox a landscape source instead of cropping | `cover` |
| `--no-captions` | skip transcription entirely (fastest) | captions on |
| `--json` | print a machine-readable result line | human text |

### Examples

```bash
# YouTube URL -> 25s captioned short
python3 scripts/clip_to_short.py "https://youtu.be/XXXX" --length 25 -o out.mp4

# Local landscape file, pillarboxed, with a hook title
python3 scripts/clip_to_short.py talk.mp4 --fit contain --title "He was wrong" -o short.mp4

# Non-English source, auto-translated captions
python3 scripts/clip_to_short.py clip.mp4 --language Chinese -o short.mp4
```

## Requirements

- **ffmpeg** + **ffprobe** (required) — `brew install ffmpeg`
- **yt-dlp** (only for URLs) — `brew install yt-dlp`
- **whisper** (only for captions) — `pip install openai-whisper`; set
  `WHISPER_MODEL` to pick a model size (default `small`).

The script checks for these up front and tells the user exactly what's missing,
so it degrades gracefully (e.g. renders without captions if whisper is absent).

## Notes for the agent

- After it runs, the output path is printed (or returned as JSON with `--json`).
  Offer to open it or hand it to a captions/metadata skill next.
- The crop, caption style, and encode settings are production defaults — don't
  rewrite the ffmpeg graph unless the user asks for a specific style change.
- For very long sources, suggest `--start` so the highlight isn't the intro.
