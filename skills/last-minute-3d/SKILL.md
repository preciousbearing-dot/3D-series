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
- Precious decides creative choices and posting. Never post. Follow PRODUCTION.md standing rules 9-17 (16: bright, colourful opening; 17: text never on the face): self-review first,
  then the preview gate (stills with the cover frame, full mix, voice + effects only), then render only on his yes.
  Read the PRODUCTION.md lessons log before starting; every new lesson goes there with where its fix lives.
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
- Sound: plan a cue for every visible action from day one (steps on every heel strike, rustles, water, props). Real Freesound
  CC0 recordings (fetch with `audio.yml`; new files are screened by `sfx-screen.yml`; read each file's name in `assets/sfx/index.json`), each cue with a
  visible cause; no synth pops; voice about 15-21 dB over the rest; -15 LUFS, limiter at -1.5 dBFS. The background bed
  (ambience, drones, music or silence) is chosen per episode in PLAN.md. Template: `episodes/ep05-forest/audio5.py`.
- Length: fit the word count to the delivery before recording (calm Algieba about 2.3 words/s, so about 140 words for 60 s).
- Cover: frame 1 is the Short's thumbnail. Plan it; build a 0.3 s `T0` cover shot (pattern: ep05 `shots.py` `thumb()`),
  check it at 180 px wide, ship `thumbnail.jpg`.
- Claude cannot hear or feel motion: `listen.yml` (mix + checklist + script) and `watch.yml` (video, contact sheet, loudness,
  first frame) run Gemini on Actions. Send the findings with the preview and say what was not checked. When a limit blocks
  a check, find a way round it with the tools we have and note it in PRODUCTION.md.

## Steps
1. Claim the episode on the PRODUCTION.md board; push to main.
2. Research > `episodes/epNN-<slug>/PLAN.md`: facts and sources, DNA checklist, what flexes and why, script, shot list, sound list.
3. Voice: `voice-tests/<id>/script.json` (persona, base style, per-line style); 2-3 Gemini voices via `studio/tts.py`
   or `voice-test.yml` on Actions (free tier is about 10 TTS requests a day); `studio/qa.py voice`; Precious picks.
4. `voice_build.py` (copy from ep05-forest; runs on Actions via `voice-build.yml`, no local sherpa needed): align, trim pauses over ~0.55 s, insert the countdown gap. Nothing else.
5. Set, hero, `shots.py` (8-12 shots on `wt()`, plus the `T0` cover), `ui.py`. Stills and contact sheets every 1 s;
   self-review with close crops of hands, feet, faces and props; fix framing. Light the opening to pass rule 16
   (warm key on the face, one strong colour, little black). Copy `draw_captions` from ep05-forest `ui.py` (rule 17).
6. `audio.py`: cue list with causes (every cue names its file id in brackets), three exports (full, no bed, voice + effects),
   loudness. Sound rule (PRODUCTION.md rule 15): use only sounds marked verified or cleared in `assets/sfx/screen.json`;
   let Gemini pick between versions (`tools/sfx_screen.py pick`); `listen.yml` then checks the mix cue by cue.
7. Before the preview: `python3 tools/frame_check.py look` on the cover and first-3-s stills, and
   `python3 tools/frame_check.py captions episodes/<ep>`; both must pass.
   Preview gate: send Precious the stills (cover at phone size), the three mixes and the Gemini findings. Wait for his yes.
8. Full render on Actions: push `render/<id>.json` to main (16 chunks, about 40 min). Fix chunks with `"reuse"` + `"only"`.
9. QA: `watch.yml` (Gemini watch, contact sheet, loudness, first frame, opening look vs Ep01); safe area; captions within 0.12 s of the voice.
   `POST.md`, `CREDITS.md`; check every file name in them against `videos/`.
10. Update the board, the lessons log and `notes/working-notes.md`, commit, push, merge. Deliver with what was not checked.
