---
name: last-minute-3d
description: Make a "The Last Minute" 60-second survival Short with the code-only 3D engine (no Blender): script, voice, 3D shots keyed to word times, sound cues with visible causes, full render and QA gate.
---
# The Last Minute 3D studio
Code lives in the repo preciousbearing-dot/3D-series (read CLAUDE.md, README.md, HANDOFF.md there).

## Rules
- Second person, a real on-screen clock, a choice freeze (A/B/C, comment), the obvious move is a trap,
  the real answer shown in 3D, 3-word recap, share line. 55-60 s. Every fact from a reliable source.
- Voice: the engine Precious picks from the voice test (`studio/tts.py`, Gemini or Speechify). Gemini listens to every take (`studio/qa.py voice`) before anything is built. Never pitch-shift, add breath layers or saturate the narrator. Kokoro only as a labelled placeholder.
- Captions aligned to the real audio (Speechify speech marks, `studio/align.py`, or align_kokoro.py for Kokoro), never estimated times.
- Every sound has a visible cause written beside it in audio.py; voice about 15 dB over the rest.
- Story must read with the sound off: check contact sheets every 1 s and at every shot change.
- No channel end card; frame 0 is a designed cover; every overlay inside the safe area and off the captions.
- Never call it ready before qa.py passes on the final muxed file; list what was not checked (audio by ear, motion feel).

## Steps
1. script.json > voice > align. 2. models.py: build the one set. 3. shots.py: 8-12 shots against wt().
4. sheet.py contact sheets, fix, repeat. 5. audio.py. 6. render.py in two halves. 7. mux, compress to about 25 MB, qa.py.
