---
name: publish-checklist
description: >-
  Run a pre-upload QA check on a finished short before posting. Verifies vertical
  9:16 aspect, a sane duration, a real audio track at the right loudness, and a
  streamable MP4. Use when the user wants to "check this before I post", "QA the
  video", "is this ready to upload", "verify the short", or after rendering a
  clip. Read-only — it inspects, it doesn't modify the file.
---

# publish-checklist

The last gate before upload. Probes a rendered short and reports pass / warn /
fail on the things that get clips rejected, shadow-throttled, or sounding wrong:

- **Aspect** — vertical 9:16 (1080×1920). Fails if landscape; warns if vertical
  but off-ratio.
- **Resolution** — warns below 1280px tall.
- **Duration** — inside a band (default **15–60s**, configurable).
- **Audio** — an actual audio track is present, at a sane loudness (EBU R128;
  social platforms normalize to ~−14 LUFS, so it warns if far off).
- **Faststart** — the `moov` atom is up front so the clip streams immediately.

## Run

```bash
python3 scripts/publish_checklist.py final.mp4
```

| Flag | Meaning | Default |
|------|---------|---------|
| `--min N` / `--max N` | duration band in seconds | `15` / `60` |
| `--no-loudness` | skip the loudness pass (it decodes the whole audio) | off |
| `--json` | also print a machine-readable summary | off |

Exit code is **0** when there are no hard failures, **1** if any check fails — so
you can gate a pipeline on it:

```bash
python3 scripts/publish_checklist.py final.mp4 --max 35 && echo "posting…"
```

## Requirements

- **ffprobe** + **ffmpeg** — `brew install ffmpeg`. No libass/extra filters
  needed; this skill only reads.

## Notes for the agent

- Treat **fail** as a stop ("don't post this yet — it's landscape"), **warn** as
  a heads-up the user can accept ("it's 12s, a bit short").
- The duration band is opinion, not law — if the user's niche runs long, pass
  `--max`. Defaults are deliberately permissive.
