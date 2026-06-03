# Launch kit

Ready-to-post copy for shortsmith. **You** post these (they're outward-facing) —
this file just gives you the words. Order matters: land the awesome-list PRs
first (they send durable traffic), then do the social push on the same day so
the repo has momentum when people arrive.

Repo: https://github.com/bitofacoder/shortsmith

> Before launching: add a real demo GIF to `examples/` (a clip you own, run
> through the chain) and reference it at the top of the README. A visual demo is
> the single biggest conversion lever — do this first.

---

## 1. Awesome-list PRs (highest leverage)

These lists send steady, qualified traffic. Fork, add one line in the right
category, open a PR.

**Target A — ComposioHQ/awesome-codex-skills** (~12.8k ⭐)
https://github.com/ComposioHQ/awesome-codex-skills

**Target B — VoltAgent/awesome-agent-skills** (~24k ⭐)
https://github.com/VoltAgent/awesome-agent-skills

Suggested entry (drop into a "Media / Video" or "Content" section; match the
list's existing format):

```markdown
- [shortsmith](https://github.com/bitofacoder/shortsmith) — Six composable
  skills that turn a long video into a post-ready 9:16 short: cut, script,
  voiceover, word-by-word captions, metadata, and a pre-upload QA gate.
```

PR title: `Add shortsmith (short-form video pipeline skills)`
PR body: one sentence on what it does + that each skill works standalone and
they compose over a shared `script.json` schema. Link the README chain section.

---

## 2. Show HN

**Title:** `Show HN: shortsmith – Codex skills that turn a long video into a short`

**Body:**

> I run a couple of faceless-video pipelines, and the same ffmpeg/whisper/TTS
> logic kept getting copy-pasted into every project. I pulled the proven parts
> into six small [Codex skills](https://developers.openai.com/codex/skills) that
> compose: hand the agent a video URL and it cuts a 9:16 highlight, writes a
> first-person script, voices it (free, edge-tts), burns word-by-word captions,
> writes the title/tags/description, and QA-checks the file before you post.
>
> Each skill is just a SKILL.md + a small Python script that shells out to
> ffmpeg, and they share one `script.json` schema so they chain. They also work
> in Claude Code / Gemini CLI since they follow the `.agents/skills` convention.
>
> The ffmpeg graphs (9:16 crop, caption ASS styling, narration ducking) are
> lifted from a pipeline that ships clips daily, so they're not toy code.
>
> Repo: https://github.com/bitofacoder/shortsmith — feedback welcome, especially
> on new source platforms and caption styles.

Post Tue–Thu morning US time. Reply to every comment in the first few hours.

---

## 3. X / Twitter thread

**Tweet 1:**
> I turned my faceless-video pipeline into 6 Codex skills.
>
> Give the agent a YouTube link → it cuts a 9:16 short, writes the script,
> voices it, burns word-by-word captions, writes the metadata, and QA-checks it.
>
> Open source, MIT 👇
> github.com/bitofacoder/shortsmith

**Tweet 2:**
> Each skill is tiny — a SKILL.md + a Python script that calls ffmpeg — and they
> compose over one shared script.json schema. Use one, or chain all six.
>
> Free voiceover via edge-tts. No API keys to start.

**Tweet 3:**
> Works in Codex, and in Claude Code / Gemini CLI too (standard .agents/skills
> layout). [attach the demo GIF here]

---

## 4. Reddit

Subreddits: r/SideProject, r/youtubers, r/NewTubers, r/opensource. **Read each
sub's self-promo rules first** — lead with the problem and the build story, link
last. Don't cross-post the same text; rewrite per sub.

Angle for r/NewTubers / r/youtubers: "I open-sourced the tooling behind my
faceless shorts — agent turns a clip into a captioned, QA'd short." Focus on
what it does for a creator, not the agent plumbing.

---

## After launch

- Reply to every issue/PR within a day — visible maintenance is the point.
- Keep a steady commit cadence (a fix or a small skill each week beats a big
  quiet gap).
- Once there's real traction, apply to **Codex for Open Source**:
  https://openai.com/form/codex-for-oss/ — describe the ecosystem role honestly.
