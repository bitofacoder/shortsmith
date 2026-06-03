---
name: script-from-source
description: >-
  Write a short-form narration script from a source (a Reddit post, a video
  transcript, an article, or a raw idea). Produces a tight first-person POV
  script as structured JSON ready for text-to-speech. Use when the user wants a
  "script for a short/Reel/TikTok", a "voiceover script", "narration", a "POV
  read", or to "turn this post/transcript into a script". Not for rendering
  video or generating audio — this only writes the words + timing.
---

# script-from-source

Turns source material into a **post-ready narration script** for a short. The
output is a strict JSON file (`script.json`) that the `voiceover` and
`burn-captions` skills consume directly — so the three compose into a pipeline.

You (the agent) write the script yourself following the rules below. There is no
model to call; your job is the craft. After writing, validate the file with the
bundled checker.

## The schema (write exactly this)

```json
{
  "title_suggestion": "≤60 char curiosity-gap title, no emoji, no ALL-CAPS clickbait",
  "hook": "the first 6-10 words of the read",
  "lines": [
    {"text": "One sentence per line.", "style": "excited"},
    {"text": "Four to twelve words each.", "style": "friendly"}
  ],
  "total_seconds": 55
}
```

- `style` is optional per line; pick from: `excited`, `friendly`, `whispering`,
  `terrified`, `angry`, `shouting`, `sad`, `cheerful`, `hopeful`. The
  `voiceover` skill maps these to delivery (rate/emphasis). Default is `excited`.
- Do **not** add `start_s`/`end_s` — the `voiceover` skill computes timing when
  it synthesizes, then writes a `script.aligned.json`.

## Writing rules (these make or break the short)

1. **Length:** target 50–60s read time at ~2.7 words/sec → **135–160 words**.
   For a 30s short, aim ~80 words. Set `total_seconds` accordingly.
2. **First-person POV.** Always "I / me / my" — never "OP", "this guy",
   "Reddit user", or third-person narration.
3. **Hook in the first 6–10 words.** Lead with the shocking line, the outrageous
   premise, or an unanswerable question. No throat-clearing.
4. **One sentence per line, 4–12 words.** 12–20 lines total. Short lines read
   better and caption cleanly.
5. **Strip jargon.** Cut AITA / WIBTA / "EDIT:" / "UPDATE:" / subreddit names
   and any platform-specific noise.
6. **Concrete and conversational.** Contractions, specific details, real stakes.
   No filler adjectives.
7. **End on the kicker** — a twist, a resolution, or a deliberately unresolved
   beat. Never end on "AITA?" or "what would you do?".
8. **Vary the style field for drama** — `excited` on the hook, `friendly` on
   observations, `whispering` on the punchline, `terrified`/`angry` on the
   awkward beats.

## Validate before you finish

```bash
python3 scripts/validate_script.py path/to/script.json
```

The validator checks the JSON shape, word count vs. `total_seconds`, line
lengths, and style values, and prints warnings (e.g. "line 7 is 15 words — split
it"). Fix anything it flags, then hand the file to the `voiceover` skill.

## Hand-off

Tell the user the script is ready and offer the next step:
> "Script saved to `script.json` (~145 words, ~54s). Run **voiceover** to
> synthesize it, then **burn-captions** to render."
