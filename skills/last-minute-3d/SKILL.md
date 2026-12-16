---
name: last-minute-3d
description: Make a "The Last Minute" 3D survival Short for YouTube end to end (research, adaptive script, Gemini narrator, code-rendered 3D in the Ep01 v3 look, real sound, Actions render, QA, posting pack). Use for any new or revised episode.
---
# The Last Minute 3D studio

Repo: github.com/preciousbearing-dot/3D-series (public). Read in this order: `CLAUDE.md`, `PRODUCTION.md` (board and
sync rules), `BENCHMARK.md` (Episode 1 v3, the posted benchmark), the newest entry of `notes/working-notes.md`, then the
episode's `BRIEF.md`. Engine details: `ENGINE.md`, `HANDOFF.md`.

## Principle
Episode 1 v3 is the floor, not a mould. Keep its DNA (BENCHMARK.md section 1), adapt the shape to each scenario
(section 2), and raise the quality every episode. Decide and write down what flexes before building.

## Rules
- Precious decides creative choices and posting. Show him the voice takes and 6-8 stills before a full render. Never post.
- Every survival claim from a reliable source, cited in PLAN.md. Drama is kept apart from guidance; add a footnote where advice has a catch.
- Narrator: Gemini TTS (`studio/tts.py`), directed per line, mature and suspenseful, never calm or cheerful, never a horror trailer.
  No pitch shift, breath layer or saturation on any voice. Kokoro only as a labelled placeholder.
- A/B/C choice freeze with an on-screen 3-2-1 countdown and a ~3.4 s narration gap.
- Captions and shots keyed to real word times from the take (`studio/align.py`), never estimates.
- Look: HDRI light, AgX grade, textures, reflections (engine3d/gl.py opt-ins); Ep01-style hero, always readable; camera moves
  for a reason; explainers drawn as 2D overlays; restrained UI, one label at a time, never over a face, inside the safe area.
- Hands and feet (Precious, 16 Dec: "pay close attention to the hand grip and the feet"): build arms, legs and hands with
  `engine3d/limb.py` (smooth tapered capsules, no seams) and `engine3d/hands.py` (3-joint fingers that close onto the held
  object's shape; thumb by target, by closing, or wrapped over the index for a fist). Never let a finger pass through an object:
  give every held prop an SDF (`sdf_box`, `sdf_capsule`, ...) and use a grip (`phone_grip`, fist with `thumb_wrap`, `rest_on`).
  Plant feet with a ground function (`HK.GROUND` in ep05 `hiker5.py`): soles sit on the surface, never in it. Check grips from
  six angles with `tools/handlab.py OUT.png phone|whistle|relaxed` before stills.
- Sound: real Freesound CC0 recordings (fetch with `audio.yml`), each cue with a visible cause; no synth pops; voice about
  15-21 dB over the rest; -15 LUFS.
- Claude cannot hear or feel motion: use `studio/qa.py` (Gemini) as a second opinion and say what was not checked.

## Steps
1. Claim the episode on the PRODUCTION.md board; push to main.
2. Research > `episodes/epNN-<slug>/PLAN.md`: facts and sources, DNA checklist, what flexes and why, script, shot list, sound list.
3. Voice: `voice-tests/<id>/script.json` (persona, base style, per-line style); 2-3 Gemini voices via `studio/tts.py`
   or `voice-test.yml` on Actions (free tier is about 10 TTS requests a day); `studio/qa.py voice`; Precious picks.
4. `voice_build.py` (copy from ep01v2): align, trim pauses over ~0.55 s, insert the countdown gap. Nothing else.
5. Set, hero, `shots.py` (8-12 shots on `wt()`), `ui.py`. Stills and contact sheets every 1 s; fix framing; show Precious.
6. `audio.py`: cue list with causes, mix, measure loudness.
7. Full render on Actions: push `render/<id>.json` to main (16 chunks, ~15-25 min). Fix chunks with `"reuse"` + `"only"`.
8. QA on the final MP4 (safe area, captions within 0.12 s of the voice, contact sheet every 2 s), `POST.md`, `CREDITS.md`.
9. Update the board and `notes/working-notes.md`, commit, push, merge. Deliver with what was not checked.
