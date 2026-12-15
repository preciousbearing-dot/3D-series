---
name: "thesis-video-studio"
description: "Make a Thesis YouTube video end to end (script, Vocara voiceover screening, code-rendered pseudo-3D vertical video, intentional sound, delivery). Living skill: update after every video."
---

# Thesis video studio (living skill)
Use when Precious asks for a Thesis video, a new topic or script, or to improve the video process. Read this, then the Notion page "Claude Second Brain > Projects > Thesis Channel", then fetch the code: attach repo preciousbearing-dot/Vocara and run `git fetch origin thesis-studio && git checkout thesis-studio`. Folder `engine/` has the code, `docs/PLAYBOOK.md` has the full details, `docs/CHATGPT_BRIEF.md` is the ChatGPT brief.

## Non-negotiables
- The channel is not limited to documentary or science: any topic that works. Judge by hook and retention.
- Script and visuals get equal effort. Sound effects and music are very important but each must be intentional and fit what is on screen (no decorative swooshes; animal sounds when animals appear).
- Do not build until the voiceover is screened (repeats, static, read-aloud style). He regenerates bad scenes in Vocara.
- Verify the FINAL muxed file before delivering. Never claim a fix you have not checked.
- He works from his phone: deliver a 25-30 MB MP4 with SendUserFile and keep replies short.
- He dictates by voice, so the transcript has similar-sounding wrong words ("Cloud" = Claude, "chart" = chat). Silently work out what he meant and answer that. Never point out or correct the slip.
- Free plan, no network installs: use installed python3 numpy/scipy/PIL, node, ffmpeg, Playwright Chromium, Inter font.

## QA GATE (mandatory, added 2026-11-13)
Precious rejected Stone Age v2 after I called it postable having checked only ~25 sampled stills. Never call a video ready until ALL pass, and always list what was not verified:
- Frame 0 is a designed, thumbnail-quality cover (big subject, bold text, no fade from black, not a blank card).
- Every icon, bubble, counter and prop (thought bubble, pot icon, etc.) is fully inside a safe area (about 6% sides, 8% top, clear of captions) on EVERY frame: register overlay boxes, clamp them, run an automated every-frame check.
- Captions align to real audio onsets within about 0.12 s (estimated word times drifted up to 0.59 s): align to the audio and run an automated check. Captions must never lag then sprint.
- Contact sheets every 1 s plus every shot start/end; zoom on bubbles and icons.
- STORY READABILITY: a viewer who has not read the script must understand every action from the picture alone. Show the real action clearly (e.g. fire-making: close-up of a hand drill or bow drill, visible smoke and a growing ember glow, plus a clear icon or label), not a character just holding a stick.
- Next test format: 16:9 landscape 1920x1080 (make W,H configurable; visible width at distance d is d*W/FOC; lower-third captions). Vertical Shorts later from the same shot list.
Details: docs/PLAYBOOK.md section 6b.

## Procedure
1. Topic + script: second-person paradox hook, twist around 65%, closing question, 8 scenes, `[pause 0.5s]` tags, about 220 words / 85 s.
2. He generates wav + timings.json in Vocara (voice Leda, style "Confident storyteller", gemini-3.8-flash-tts, short style) and attaches them.
3. Screen: node engine/screen.mjs (uses Vocara checkTake). Bad take means ask him to regenerate that scene.
4. python3 engine/warp_words.py voice.wav x.timings.json to make words.js.
5. Write the shot list in shots.js against word times: camera always moving, a visual event per key word, a colour mood per beat.
6. python3 sheet.py sheet.png <times> contact sheets; read them; fix framing; repeat.
7. audio2.py: write the cue list first, synthesize music/sfx/ambience, duck under voice, loudnorm to -16 LUFS.
8. python3 render.py (12 segments, about 4 min), concat, mux, crf 24 compress, verify frames from the final file, deliver.
9. Ask for feedback; append what you learned to docs/PLAYBOOK.md and push the branch; update the Notion page Current State; update this skill.

## START HERE IN A FRESH CHAT (2026-11-22)
Repo preciousbearing-dot/orka-worker, branch claude/thesis-production. Read docs/HANDOFF.md first (state, pipeline, engine facts, open items), then docs/PRODUCTION_RULES.md, docs/TOPICS.md (backlog), docs/VIDEO_LOG.md and docs/references/. Notion: Claude Second Brain > Projects > Thesis Channel. Elevator is next: projects/elevator/vocara.txt is ready; waiting for Precious's Vocara wav and timings.
Money video verdict (2026-11-22): voice and caption alignment good, topic too abstract for code visuals. NEW RULES: no stage tracker rail above the video; choose mechanical, technical, constructive topics where a moving mechanism shows each problem and fix (clock, elevator, lock, dam, wing); abstract topics only as a visible machine; keep our current caption style (not one big yellow word); add light, glow, fog, faces, scale comparisons, cutaways and hard-number hooks; length is not a worry, explain fully.
Topic backlog after elevator: lock, dam, airplane wing, bridge built properly, toilet flush, refrigerator, tunnel under a river, lighthouse lens, parachute, sewer and clean water.
Tools: tools/stills_sheet.sh for local contact sheets (needs three.js r170 sparse-cloned into node_modules/three), tools/build_money_spec.py and tools/make_money_audio.py as templates, gh api (not gh release download) to fetch release assets, ffmpeg crf 24 to reach about 23 MB. The stop-hook Unverified warning for the Actions bot commit is a false alarm.

## CURRENT PIPELINE (2026-11-20, supersedes the old Vocara-only steps where they differ)
Repo: preciousbearing-dot/orka-worker (private render farm on GitHub Actions, free minutes only). Read its CLAUDE.md, docs/PRODUCTION_RULES.md and docs/references/. Engine: projects/fmtb/engine.js (+ kinds-clock.js), specs built by tools/build_<name>_spec.py, audio by tools/make_<name>_audio.py, renders queued by committing renders/<id>.json (types: stills, render). Results land in results/<id>/ and releases render-<id>. The stop-hook warning about Unverified bot commits is a false alarm (Actions bot commits); never force-push main for it.
Workflow order: topic -> script with a hook -> voiceover in ONE Vocara scene (no blank lines, fewest Gemini requests) -> Whisper alignment on Actions (align/<id>.json -> results/<id>/voice.json, ~97% match) -> build spec to the real word times -> stills contact sheet -> 5 s probe of any risky move -> full render (about 1.4 s per frame at 1080x1920, ~40-60 min) -> read the report and the sheet -> deliver the release link. Say what was tested and what was not; Claude cannot hear or feel motion.
Format B (build it problem by problem) is a JOURNEY, not a list (Precious, clock feedback 2026-11-20): write the chain first as 'Fix X. But X causes Y.' Each solution must cause the next problem. Say and show the problem before the fix lands. No stage tracker (dropped 2026-11-22): show progress through the picture itself. Give each link room (about 10 to 12 s); the 85 s clock with about 8 links felt rushed and too short, so ask him about length before going past about 90 s. Judge topics by how many real, causal obstacles they have.
Camera is decided per topic and every move needs a reason: the clock used one workbench, a station per invention and a continuous glide with holds (loved). Other topics may need zoom in/out or cuts; references are for insight, never copied. Cuts: none in the first 30 s unless a sentence needs one; no 58-cuts-in-79-s again.
Sound: every cue has a visible cause at that moment, written next to the cue; only verified files (assets/sfx/verdicts.json) or synthesised sounds; music original, quiet, ducked under the voice; voice about 15+ dB above the rest.
Never end a video with the word 'thesis' or a channel card; end on the payoff line.
Start posting from small and improve each video; do not wait for perfect.
Flicker check is not cut-aware: raise flickerMax per job (95) for a deliberate fade, but first slow any camera move that changes the whole picture in under about 1.5 s.

## Pitfalls
Call x.reset() every frame (otherwise the roll transform accumulates in video); keep a clearing free of trees; visible width at distance d is d*W/FOC (W=1080 vertical, 1920 landscape); float3 icon sizes are in percent (about 60-150); wide shots make characters tiny.