---
name: ttdy-metadata
description: >-
  Write viral publishing metadata for a finished short — Title, Tags,
  Description, and a trending background-music pick. Use when the user has a
  rendered clip and wants "metadata", "a title and tags", "a YouTube
  description", "hashtags", "what should I caption this", or types "ttdy". Works
  for YouTube Shorts, TikTok, and Reels. Not for writing the script or editing
  video — this is the upload copy.
---

# ttdy-metadata

Produces the four things you paste into the upload form, in order: **Title**,
**Tags**, **Description**, **Music**. The craft below is platform-tested; the
*topic* is whatever the user's clip is about — ask if you don't know.

> The name nods to a creator shortcut ("ttdy" = title-tags-description-yt-music).
> When the user just types `ttdy` over a clip, run this.

## Before you write — get the context

You need three things. Ask only for what's missing:
1. **What's in the clip** — watch/read it or ask for a one-line summary. Never
   write metadata from a guessed topic.
2. **The platform** — YouTube Shorts, TikTok, or Reels (defaults differ slightly).
3. **The niche/audience** — e.g. "relationship comedy, US audience". This drives
   tag selection and tone.

## Output (exactly these four, labeled, no preamble)

### 1. Title

- One best pick. **Curiosity gap, pattern interrupt, or open loop** — the viewer
  must watch to close the loop.
- **Under 70 characters** (mobile truncation). Specific numbers beat vague words
  ("3 years" > "for years"). At most **one emoji, at the end**.
- Hard hook, not gentle. "She Trains With a Real Sword. At Midnight. Alone."
  beats "She trains every night."

### 2. Tags

- **3–5 hashtags only.** Tags barely move Shorts ranking; stop keyword-stuffing.
- Order: 1–2 broad discovery anchors first (e.g. `#shorts`), then 2–3 niche tags
  that match the clip and audience.
- **Match the audience's language** — for a Western audience, English tags only;
  drop CJK/foreign tags that cut reach.

### 3. Description

- 3–5 short paragraphs, **editorial / journalistic** tone (think a long-read
  outlet), not "you won't BELIEVE" TikTok-bro voice.
- Structure: lead with the stakes/context → humanize → land the emotional payoff
  in the last paragraph.
- End with a **soft, comment-driving CTA** ("Tag the one who…") — not
  "like and subscribe". One emoji max.

### 4. Music

- Pick a **currently-trending** track for the platform and match its emotional
  register to the clip. Give the main pick + 2–3 alternates.
- **Research this live** (web search) at the moment of the request — music trends
  rotate weekly, so never pull a track from memory.
- Reminder for the user: on Shorts/TikTok, add the trending sound *in the app
  after upload* (and keep any baked music low, ~5–10%), so the platform's
  algorithm credits the trending audio.

## Validate the constraints

```bash
python3 scripts/check_metadata.py --title "..." --tags "#shorts #relatable" \
  --description "para one...

para two..."
```

It flags an over-70-char title, >1 emoji, wrong tag count (want 3–5), and a
too-short description. Fix anything it flags before handing back.
