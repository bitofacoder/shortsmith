---
name: burn-captions
description: >-
  Burn word-by-word center captions into a video — the bold, one-word-at-a-time
  caption style used on viral Shorts/Reels/TikToks. Use when the user wants to
  "add captions", "burn subtitles", "caption this video", "word by word
  captions", or "hardcode subtitles". Takes timing from a shortsmith aligned
  script or an SRT. Not for transcribing audio (that's whisper) — it needs
  timed text already.
---

# burn-captions

Burns animated **word-by-word, centered** captions onto a video and (optionally)
muxes in a narration track. This is the caption look that drives retention on
short-form: big bold uppercase words popping one at a time, white with a black
outline so they read on any footage.

## Run

Timing comes from one of two sources:

```bash
# From a shortsmith aligned script (produced by the voiceover skill)
python3 scripts/burn_captions.py short.mp4 --script script.aligned.json \
  --audio narration.wav -o final.mp4

# Or from a plain SRT
python3 scripts/burn_captions.py talk.mp4 --srt captions.srt -o final.mp4
```

| Flag | Meaning | Default |
|------|---------|---------|
| `--script FILE` | `script.aligned.json` (lines with start_s/end_s) | one of script/srt required |
| `--srt FILE` | a standard SRT file | one of script/srt required |
| `--audio FILE` | narration to mux in (replaces source audio) | keep source audio |
| `--words-per-chunk N` | words shown at once; `1` = pure word-by-word | `1` |
| `--json` | machine-readable result line | human text |

## How it works

Each caption line is split into its words, and the words are spread evenly across
that line's time window — so for a line from 2.0s→4.0s with 4 words, each word
shows for ~0.5s. Bump `--words-per-chunk` to 2–3 if you want short phrases to pop
instead of single words.

The captions are written as an ASS file (centered, `Alignment=5`) and burned with
ffmpeg's `subtitles` filter.

## Requirements

- **ffmpeg built with libass** — the script checks and exits with a clear message
  if the `subtitles` filter is missing. A full `brew install ffmpeg` bottle has
  it; some minimal builds don't.

## Pipeline note

This is the **last** step of the shortsmith chain:

```
clip-to-short → script-from-source → voiceover → burn-captions
```

`voiceover` writes `script.aligned.json` with the real per-line timing; pass that
plus the `narration.wav` here and you get a finished, captioned, voiced short.
The video you pass in should already be 9:16 (use `clip-to-short` first) — this
skill captions and muxes; it does not re-crop.
