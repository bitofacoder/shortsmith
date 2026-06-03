# shortsmith

**Codex Skills for turning long videos into post-ready short-form clips.**
Hand your coding agent a video URL and ask for a Short — it cuts, reframes to
9:16, captions, and stamps a hook. Built as [Codex Skills][skills] so the whole
faceless-video pipeline runs *inside* your agent.

> Skills are also compatible with Claude Code, Gemini CLI, and other agents that
> read the `.agents/skills` convention — but the metadata is tuned for Codex.

---

## Why

Every "AI shorts generator" is a monolith you have to adopt wholesale. shortsmith
is the opposite: **small, composable skills** your agent already knows how to
chain. Ask in plain language —

> "Take this YouTube link and make me a 25-second vertical short with captions."

— and Codex picks up `clip-to-short`, runs it, and hands you an MP4.

The ffmpeg graphs here aren't toy code: the crop, caption, and audio-ducking
settings are lifted from a faceless-shorts pipeline that ships clips daily.

## Skills

| Skill | What it does | Status |
|-------|--------------|--------|
| **clip-to-short** | URL/file → 9:16 highlight cut, burned captions, title card | ✅ ready |
| script-from-source | source/transcript → first-person POV narration script | 🚧 next |
| burn-captions | word-by-word center captions, locked readable style | 🚧 next |
| voiceover | script → TTS audio (Kokoro / edge-tts) with timing | 🚧 next |
| ttdy-metadata | finished clip → viral title + tags + description | 🚧 planned |
| publish-checklist | pre-upload QA: aspect, duration, safe-area, loudness | 🚧 planned |

The goal is a full chain — **URL → cut → script → VO → captions → metadata →
post-ready** — where each link is its own skill you can use on its own.

## Install

Clone into a place Codex scans for skills (repo `.agents/skills`, or your user
dir `~/.agents/skills`), then restart Codex:

```bash
git clone https://github.com/bitofacoder/shortsmith
cp -r shortsmith/.agents/skills/* ~/.agents/skills/
# restart Codex to load
```

Or, inside Codex, point the skill installer at the GitHub directory:

```
$skill-installer https://github.com/bitofacoder/shortsmith/tree/main/.agents/skills/clip-to-short
```

## Quick start (clip-to-short)

```bash
python3 .agents/skills/clip-to-short/scripts/clip_to_short.py \
  "https://youtu.be/XXXX" --length 25 --title "He was wrong" -o short.mp4
```

Output is a 1080×1920 H.264 MP4 with `+faststart`. Add `--json` for a
machine-readable result line your agent can parse.

### Requirements

| Tool | Needed for | Install |
|------|-----------|---------|
| `ffmpeg` + `ffprobe` | everything | `brew install ffmpeg` |
| `yt-dlp` | URL sources | `brew install yt-dlp` |
| `whisper` | auto-captions | `pip install openai-whisper` |

Captions and the title card need an ffmpeg built **with libass and
libfreetype** (most full builds have them; some minimal Homebrew bottles don't).
If yours lacks them, shortsmith still renders the cut and tells you what it
skipped — it never hard-fails on a missing filter.

## Roadmap

- [x] `clip-to-short` flagship
- [ ] script + voiceover + captions skills (the composing chain)
- [ ] `ttdy-metadata` and `publish-checklist`
- [ ] a demo GIF in [`examples/`](examples/)

Issues and PRs welcome — especially new source platforms and caption styles.

## License

MIT. Each skill also ships its own `LICENSE.txt`.

[skills]: https://developers.openai.com/codex/skills
