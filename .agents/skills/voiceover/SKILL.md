---
name: voiceover
description: >-
  Generate a spoken voiceover / narration audio track from a script. Reads a
  shortsmith script.json and synthesizes narration.wav with per-line emotion and
  timing. Use when the user wants "text to speech", "a voiceover", "narration
  audio", "read this script aloud", or "TTS for my short". Free by default
  (edge-tts); supports a local Kokoro engine. Not for writing the script
  (use script-from-source) or burning captions (use burn-captions).
---

# voiceover

Synthesizes a narration WAV from a `script.json` (the format the
`script-from-source` skill produces). Each line is spoken with its `style`
mapped to delivery, fit to its time window, and silence-padded so the timing
lines up. It also writes **`script.aligned.json`** — the real start/end of every
line — which `burn-captions` uses to sync captions to the voice.

## Run

```bash
python3 scripts/voiceover.py path/to/script.json -o narration.wav
```

Options:

| Flag | Meaning | Default |
|------|---------|---------|
| `--engine edge` | edge-tts — free, online, supports rate/pitch/style | default |
| `--engine kokoro` | local Kokoro (offline); needs `--kokoro-python` + `--kokoro-script` | — |
| `--voice NAME` | edge voice (e.g. `en-US-AndrewMultilingualNeural`) or kokoro voice (`af_heart`) | Andrew / af_heart |
| `--rate +4%` / `--pitch +5Hz` | base edge-tts delivery | `+4%` / `+5Hz` |
| `--json` | machine-readable result line | human text |

### Examples

```bash
# Free default voice
python3 scripts/voiceover.py script.json -o vo.wav

# A different edge voice, faster base rate
python3 scripts/voiceover.py script.json --voice en-US-AvaMultilingualNeural --rate +8% -o vo.wav

# Local offline Kokoro
python3 scripts/voiceover.py script.json --engine kokoro \
  --kokoro-python /path/.venv/bin/python --kokoro-script /path/kokoro_tts.py -o vo.wav
```

## How styles affect delivery

Each line's `style` (excited, whispering, terrified, …) maps to an edge-tts rate
and light text decoration (e.g. `shouting` → uppercase + "!"). Kokoro ignores
style (no SSML), so use edge when emotion matters.

## Timing

- If the script has **no** `start_s` fields, lines are laid back-to-back.
- If it **does** (e.g. aligned to video scenes), each line starts at its
  `start_s`; overflowing speech is sped up (≤1.5×) to fit, gaps become silence.
- A line with `"kind": "dialog"` is rendered as a silent gap (caption-only),
  so you can leave room for on-screen source audio.

## Requirements

- **ffmpeg** + **ffprobe** — `brew install ffmpeg`
- **edge-tts** (default engine) — `pip install edge-tts`
- Kokoro (optional) — your own venv + `kokoro_tts.py`

## Hand-off

After it runs, point the user at the next step:
> "Narration is `narration.wav` (~54s). The aligned timing is in
> `script.aligned.json` — run **burn-captions** with your video + this file to
> render the captioned short."
