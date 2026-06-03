# Contributing to shortsmith

Thanks for helping! shortsmith is a pack of small, composable
[Codex Skills][skills] for short-form video. New skills, source platforms,
caption styles, and TTS engines are all welcome.

## Anatomy of a skill

Every skill is a folder under `.agents/skills/<name>/`:

```
<name>/
├── SKILL.md            # required — frontmatter + agent instructions
├── scripts/            # the actual logic (Python preferred)
├── agents/openai.yaml  # display name, icon, brand color
└── LICENSE.txt         # MIT (copy the root LICENSE)
```

### SKILL.md frontmatter

```yaml
---
name: my-skill
description: >-
  One or two sentences. FRONT-LOAD the trigger words and use cases — the
  description may be truncated, and it's what the agent uses to decide when to
  fire. State clearly what the skill does NOT do, to avoid over-triggering.
---
```

Keep the body practical: when to use it, how to run the script (with a flag
table and examples), requirements, and a hand-off line pointing at the next
skill in the chain.

## House rules

1. **Compose on `script.json`.** Skills that touch a script use the shared
   schema: `{lines: [{text, style?, start_s?, end_s?, kind?}], total_seconds}`.
   The `voiceover` skill emits `script.aligned.json` (real per-line timing) that
   `burn-captions` consumes — keep that contract.
2. **Degrade gracefully.** Check for external tools (`ffmpeg`, `yt-dlp`,
   `whisper`, `edge-tts`, libass) up front and print a clear, actionable message
   if one is missing. Never hard-crash on an absent optional dependency — see how
   `clip_to_short.py` guards `drawtext`/`subtitles`.
3. **Offer `--json`.** Long-running scripts should support a machine-readable
   result line so an agent can chain them.
4. **No bundled third-party media.** Don't commit scraped clips, fonts you can't
   redistribute, or copyrighted audio.
5. **Standard library first.** Avoid adding pip dependencies to a skill's
   scripts unless there's no reasonable alternative; shell out to `ffmpeg` for
   media work.

## Before you open a PR

- Run `python3 -m compileall .agents/skills` — everything must compile.
- Dogfood your script on a real file end-to-end and paste the output in the PR.
- Update the skill table and the chain walkthrough in `README.md` if your skill
  is part of the pipeline.

## Testing without a full ffmpeg

Caption/title features need an ffmpeg built with **libass** and **libfreetype**.
If your build lacks them, the skills still run the parts they can and tell you
what they skipped — but to verify a caption burn visually, install a full
`ffmpeg` (most Homebrew/apt bottles include both).

[skills]: https://developers.openai.com/codex/skills
