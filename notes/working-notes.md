# 3D engine + first viral video (14 Dec)
- Done: code-only 3D engine (moderngl/EGL, CPU), niche "The Last Minute" (60-s survival, second person),
  ep01 "Your car just went off a bridge" rendered, 59.6 s, 1080x1920, 25.8 MB, in /mnt/project-files/engine3d-survival/.
- Voice is Kokoro (free) because no Gemini key was reachable in this session. ep01/gemini/ has the one-request spec.
- QA passed on the final file: 1,788 frames, safe area 0 fails, no overlay on captions, 21/22 pause onsets within
  0.12 s of caption starts (the one miss fixed), -15 LUFS, peak -1.5 dB, voice about 14 dB over sound and music.
- Not checked: audio by ear, motion feel. Facts from NPR 2024 and IFLScience car-submersion pieces.
- Render: about 21 min for 60 s on 4 CPU cores (2 halves in parallel).
- Next if asked: Gemini voice swap, then re-align (Whisper on Actions), audio.py, render.py.

## 2026-12-14 ep02 progress (earthquake)
- Code lives in /root/e3d/ep02 (shots.py, ui.py, audio.py, render.py, qa.py); container disk, not durable. Copy the code folder to /mnt/project-files/engine3d-survival/ep02-code at delivery.
- Framing passes done; lobby redone (over-shoulder follow), S4b reverse is a side view, S7 from -x side, S8a pulled back, S10b high follow down the stairs.
- Overlays: shaking counter (story clock, slow in S3), A/B/C cards, MYTH stamp, tick, checklist, recap, share line; no end card.
- Mix: 49 cues, 42 Freesound CC0 sounds + Interloper and Lightless Dawn (Kevin MacLeod CC BY 4.0). Voice ~20 dB over the rest while speaking; -15 LUFS.
- Render: two halves in parallel, ~2.4 s/frame each.
- Voice: Kokoro am_fenrir (Gemini key not in this environment).

## 2026-12-14 11:10 ep02 delivered
- Final: /mnt/project-files/engine3d-survival/the-last-minute-ep02-earthquake-40-floors-up.mp4 (47.9 s, 1080x1920, 1437 frames, -15 LUFS). Video and audio streams match the checked file (container bytes differ after upload; streams md5 identical).
- QA passed: 0 safe-area fails, no overlay over captions, caption onsets within 0.035 s of the voice, contact sheets from the final file read fine.
- Not verified: how it sounds (I can't hear) and how the camera shake feels.
- Extras in engine3d-survival/ep02/: CREDITS.md (music credit must go in the description), sound-cues.json, contact sheets, code/.
- Next if he asks: Gemini voice redo needs the key in this environment's settings.

## 2026-12-14 20:25 ep03 progress (lost in the forest at night)
- Asked 19:23 (relayed): best sounds (animals, crickets), most real atmosphere, best character, see how far voice direction goes.
- Code in /root/e3d/ep03 (forest.py, hiker.py, shots.py, ui3.py, audio3.py, render.py, qa.py, voice.py); copy to engine3d-survival/ep03/code at delivery.
- Freesound job sfx-forest-01 pushed to animation-studio (98 CC0 sounds added, library 357).
- Mix: 60 cues, voice ~21 dB over the bed, -15 LUFS; music Unseen Horrors + Lightless Dawn (CC BY). CREDITS drafted at /root/e3d/ep03/deliver/CREDITS.md.
- Render running in 2 halves (slow: ~13 s/frame A, ~6.6 s/frame B). Next: concat, mux, qa.py, sheets, deliver, report.
- Voice direction: per-line speed and pauses, pitch by resampling, hush lines with breath layer, punch saturation. Kokoro has no true whisper or emotion control.

## 2026-12-14 21:45 ep03 delivered
- Final: engine3d-survival/the-last-minute-ep03-lost-in-the-forest-at-night.mp4 (56.25 s, 1080x1920, 28.1 MB, -15.1 LUFS, peak -1.2). Streams md5 match the checked file.
- QA: 0 safe-area fails, no overlay on captions, caption onsets median 0.015 s, max 0.10 s. Search circle re-rendered (26.3-29.45 s) so it stays inside the frame; seams checked.
- Extras: ep03/CREDITS.md (2 Kevin MacLeod CC BY credits for the description), sound-cues.json, sheets/, code/.
- Not verified: sound by ear, motion feel.

## 2026-12-14 22:10 ep03 ElevenLabs redo (he said "Redo with ElevenLabs")
- Generated 1 take: eleven_v4, voice David - Deep, Cinematic, Documentary (rSLmFOTRq9g87aTxSUr6), 1,207 credits of 10,000 (free plan). 64.8 s (old Kokoro 55.8 s). Script with tags: /root/e3d/ep03/el_script.txt. ElevenLabs flow Pg3YG0KDpONbvd1Udsoi, node AbofL5lu5vy4p48fYOpM, generation iMt648mlhzL523kh6BP6.
- BLOCKED: elevenlabsusercontent.com is refused by this environment's network (403), so I can't download the mp3. Asked him to attach the mp3 in the chat (lands in uploads/hearth) or allow that host. Do NOT generate again (spends credits).
- Plan once the file is here: Scribe word times on the flow (generation id above), trim long pauses, warp the video timeline word-by-word (new word onset -> old word onset) so captions stay exact, remap audio cues, rerender, QA, save as ...-v2.mp4, add ElevenLabs line to CREDITS.md.

## 2026-12-15 moved to 3D-series + voice engine test
- Repo preciousbearing-dot/3D-series (public) is now the workspace. Copied from animation-studio branch series-3d (f316660) plus the 63 sounds and 3 music tracks the episodes use. Paths made relative (work/, models/kokoro/); gl.py picks EGL on Linux, the system GL on Windows/macOS. Checked: all 3 episodes render frames 300-302 and ep02/ep03 sound mixes rebuild from the new layout.
- studio/ brought from animation-studio (branch claude/project-thread-7ej6vy): qa.py (Gemini listens/watches), lib.py, align.py; adapted to one narrator. New: tts.py (Gemini 3.8 Flash TTS with per-line style, Speechify Simba 3.5 with SSML rate/pitch/pauses: Simba 3.x has no emotion control), voice_test.py, Actions workflow voice-test.yml (secrets GEMINI_API_KEY, SPEECHIFY).
- Voice test vt01 (rip current script, 11 directed lines). Gemini voices Algenib, Charon, Orus; Speechify top 3 male voices by description.
- Next: Precious listens and picks the engine/voice; then a new episode from NICHE.md. Old series-3d branch in animation-studio to be deleted only after he confirms.

## 2026-12-15 ep04 house fire (smoke in the hall)
- Picked by Precious from 3 ideas. Script: 12 lines, ~161 words, facts from Ready.gov, USFA, UL FSRI (closed room under 100°F vs open over 1000°F). Voice: Gemini 3.8 Flash TTS, Charon (widest pitch range of 3 takes), aligned with sherpa (160/161 words), 3.0 s silent gap after "Pick one. Now." for the 3-2-1 countdown.
- Code: episodes/ep04 (house.py set, char.py wraps ep02 person in pyjamas, fx4.py smoke/fire, shots.py 12 shots keyed to word times, ui4.py overlay with 2:00 story clock frozen during the 3-2-1, audio4.py 50 cues).
- Engine: gl.py got pat 10 (lap siding, world-y boards) and pat 11 (roof shingles).
- Lessons: point lights leak through walls (place them locally); check cameras with probe.py (prints items the eye is inside) because a camera inside the wardrobe or lampshade renders flat colour; wt() matches case-insensitively so "Get"/"get", "door" counts need care.
- Freesound job sfx-fire-01 worked once the key was added (117 CC0 sounds; some are wrong by name, e.g. "fire alarm chirp" is a police siren; picked by name and loudness envelope since I can't hear).
- New Actions workflow render.yml: push render/<id>.json -> 16 parallel chunk jobs -> concat, mix, mux crf 22 -> commits the video to videos/ and cues/boxes to results/render-<id>/.
- Full-res frames cost ~2-7 s each on 4 CPU cores (~1.5 h in the sandbox; ~15 min on Actions in parallel).
- Posting pack: episodes/ep04/POST.md; credits: episodes/ep04/CREDITS.md.

## 2026-12-15 round-2 visual upgrade in real Blender
- Precious rejected the round-1 own-engine upgrade (no glow on characters/car; wants a "rendered in Blender by top artists" look,
  real water physics and swimming, studio-style characters). He approved (cards) real Blender driven by code and fetching CC0 art.
- Blender: pip `bpy` 5.3.1 in a venv (`python -m venv /opt/bpyenv && /opt/bpyenv/bin/pip install bpy`), Cycles CPU + OIDN, AgX Punchy.
  apt Blender 4.0 lacks OIDN. Helpers in blender/bl.py; hero.py (Kunle-style hero), car.py (lofted sedan), river.py (night river set),
  ep01_stills.py <shot> renders the 7 Episode 1 moments (bridge, floating, phone, door, window, underwater, swim).
- CC0 assets: fetch.yml (push fetch/<id>.json) -> assets/3d/polyhaven (shanghai_bund HDRI = the skyline, concrete, asphalt).
  Kenney kits failed (download link is JS-only); not needed, the hand-built car is better than low-poly kits.
- Water tricks: water is a box (top face z=0) with bumped glass surface + absorption/scatter volume; shadow rays pass the surface
  (Light Path mix) so moon/lamps light the underwater set without caustics. Use Geometry Position, not Object coords, on scaled cubes.
  Fill lights: visible_glossy/transmission off, or they show as white squares in the glass.
- Cost: 432x768 @40 spp about 40-70 s; 720x1280 @96 spp a few minutes per still on 4 cores. Full episodes need Actions chunks.
- Next: Precious's verdict on the round-2 stills; then animate (camera moves, swim cycle, splash) and rebuild the episode pipeline on Blender.

## 2026-12-15 evening: Blender look in our own engine
- Precious loved the Blender look but it is far too slow (2-5 min/frame on the sandbox CPU). He wants the look without Blender;
  explainer arrows must be drawn 2D overlays, not 3D objects.
- Engine (engine3d/gl.py, all opt-in, old episodes render identically): HDRI sky + image lighting (env hdri=npz from
  tools/hdri_prep.py, hdriRot/hdriK/hdriBg/hdriGround), planar water reflections (water reflect=True, rDist, micro ripples,
  streak, reflK), underwater view refracts the HDRI, AgX tone map (post tone='agx', punch), pat 12 triplanar texture, pat 13 city windows.
- Blender (bpy) is used only to BUILD shapes: blender/ep01_stills.py <shot> out.npz exports via blender/export.py;
  engine3d/bscene.py loads it. Episode 1 test: episodes/ep01/rt_still.py floating|underwater -> ~0.5-0.7 s per 720x1280 frame.
- Comparisons: /mnt/project-files/visual-upgrade-test/round3-own-engine/.
- Next: his verdict; then interior light (seat back reads black), denser windows, animation (pose per frame needs fast export or
  engine-side rig), 2D arrow overlays in ui.

## Dec 15 late: Episode 1 remake (v2) rendered
- episodes/ep01v2: same script, shots, camera moves and timing as ep01; new look (Shanghai Bund HDRI city, reflective water, pat-13 lit buildings, textured bridge, AgX grade), new hero (hero_rt.py, built from engine primitives, no glow), explainers drawn in 2D (ui.py outline/arrow2d).
- Audio: audio_orig.py reuses the original ep01 mix (Kokoro af_heart voice + code-made music/sfx) so every word lands where it did. 59.6 s, -15.1 LUFS, -1.5 dBTP.
- Rendered on Actions via render/ep01-v2.json (16 chunks, ~17 min). Output videos/the-last-minute-ep01-car-off-a-bridge-v2.mp4 (66 MB, crf 22); a 27 MB copy went to Precious. Posting pack: episodes/ep01v2/POST.md.
- Fixes this round: inflow water droplets smaller and more transparent (were white blobs), water micro-ripple .5 -> .32.
- Next: Precious reviews; talk before posting (do not post). Known weak spot: S3 phone shot head partly hidden by roof (same framing as original).

## Dec 15 night: Episode 1 revision brief (cinematic Short) — in progress
- Brief from Precious: audit, cinematic fixes, full seated body in the cabin + interior + rising cabin water, restrained UI, mature female narrator (Gemini), real Freesound SFX (no synth pops), verified safety facts, stills + voice before the full render. Report: episodes/ep01v2/REVISION.md.
- Built: hollow cabin (floor .36, seats/pedals/console/gear lever/trim/mirror), driver scaled .8 and lowered, cutaway passenger-side cameras (S3 phone, S10 escape), cabin_level(t) water, underwater pressure shot, 3-2-1 countdown (shots.FREEZE), chips/fact slot UI, glass footnote, new ending framing.
- Time warp: shots authored on original word times; words_new.json (voice_build.py) maps output time -> animation time (shots.anim_time); render.py uses it; audio_v3.py maps cues back (nt()).
- Voice: voice-tests/ep01-female (Gacrux 143 Hz, Kore 161, Sulafat 189) and ep01-male (Algieba; Alnilam failed: Gemini TTS free tier = 10 requests/day). voice.wav currently Gacrux (recommended). Awaiting his voice pick, then: voice_build.py <Voice>, audio_v3.py, push render/<id>.json with audio audio_v3.py.
- Freesound pack: audio/sfx-car-water-01.json (107 CC0 sounds). QA prompt in voice_test still assumes male in one place (Kore "fail" was that bug).

## Dec 15 late: Episode 1 v3 rendered (Algieba)
- Round 2 fixes landed (driver door only, tapered arms/legs, glass cracks + shards, front-crawl swim, spikes removed, facades, bubbles).
- Precious picked the male Gemini voice Algieba. voice_build.py now finds the take in ep01-female or ep01-male. Voice 64.26 s, 186/187 words aligned.
- Rendered on Actions: videos/the-last-minute-ep01-car-off-a-bridge-v3.mp4 (64.26 s, -15.0 LUFS).
- render.yml now keeps the 16 raw parts as release parts-<id>. Partial re-render: new render/<id>.json with "reuse": "ep01-v3", "only": [chunk numbers] (each chunk ~4 s of output; "only": [] = audio remix only).
- Not posted. Next: Precious's review notes, then partial fixes; Alnilam take still unrecorded (quota).

## 2026-12-16 Ep01 posted: benchmark, sync with Claude Duet, Ep05 brief (Claude app)
- Precious posted Ep01 v3 ("Your car just went off a bridge") on YouTube on 16 Dec. It is now the benchmark: keep its DNA, adapt per episode, raise quality.
- New: `BENCHMARK.md` (the DNA, what flexes, the v3 recipe, weak spots), `PRODUCTION.md` (episode board + sync rules for the two workspaces: Claude app project and Claude Duet), `episodes/ep05-forest/BRIEF.md` (facts with sources, DNA adaptation, draft script, assets).
- `skills/last-minute-3d/SKILL.md` rewritten for the v3 pipeline (Gemini voice, Actions render, stills gate). CLAUDE.md and README point to the new files.
- Draft message for Claude Duet: `notes/claude-duet-message.md` (Precious sends it himself).
- Next: Claude Duet produces Ep05 "Lost in the forest at night" (owner on the board). The changes must be on main before Duet starts.

## 2026-12-16 12:05 ep05 forest: voice takes + 8 stills, waiting on Precious's pick (Claude Duet)
- PLAN.md on main (facts re-checked, 176-word script, S1-S15). Voice takes on main: voice-tests/ep05-forest/takes (Algieba 83.8 s, Charon 89.4 s, Enceladus 89.6 s raw, all 96-97% word match; all say "going to" for "gonna"). Gemini QA only parsed for Charon (pass); the other two QA replies were malformed JSON.
- Code: episodes/ep05-forest (forest5 set: ridge, leaf litter, roots, hole, searchers, headlamps; hiker5 outfit; tex5 phone screens; shots.py; ui.py battery-chip clock; stills.py; render.py). sys.path: ep05 dir, then ep01v2 (hero_rt, models), then repo root.
- Look: moonlit_golf HDRI (tools/hdr_npz.py converts .hdr to the engine's npz without Blender), hdriRot .3818 puts the moon behind-left of the hero; AgX, expo 1.55; soft cool moon fill on the hero; static_items(clear=...) pulls trees/undergrowth off the camera's sight line.
- Stills: episodes/ep05-forest/stills (1080x1920). Word times are provisional (words.json from est_words.py) until voice_build.py makes words_new.json from the picked take.
- Sound: sfx-forest-01 left gaps (deer, search voices, falls, wind, whistle); sfx-forest-02 pushed with wider queries.
- Render tools installed in Claude's sandbox on Precious's yes (16 Dec): moderngl, scipy, soundfile, libegl1, libegl-mesa0, libgbm1.
- Next: his pick -> voice_build -> audio mix -> render on Actions -> QA -> POST.md.

## 2026-12-16 13:00 ep05 forest round 2: hands, feet, voice (Claude Duet)
- Precious's decisions (16 Dec, round 1 review): loved the stills. All three hushed takes rejected; use male Algieba with Ep01's delivery (energy, smoothness, firmness, not bossy), a little less urgent than Ep01. Hand grip must be fixed for every object and every episode (a finger went through the phone). Feet must stand on the ground. Polish the stills, then show him the new take and stills before any full render.
- Engine: new `engine3d/limb.py` (seamless tapered limbs) and `engine3d/hands.py` (grip solver: fingers close onto an SDF of the held object; phone grip, fist with wrapped thumb, palm resting on a knee, relaxed hand with the thumb along the index). `tools/handlab.py` renders a grip from six angles. Rule added to the skill.
- ep05: hiker5 uses both; feet snap to `HK.GROUND` (forest height + leaf litter), pelvis drops if a foot can't reach. Deer and searchers rebuilt with smooth limbs; searchers now wear rescue jackets with reflective tape and end up flanking him in the last shot. S6 no longer tilts into the abstract cliff face; S13 whistle seen from the side.
- Voice round 2: voice-tests/ep05-forest-v2 (A: 71.3 s, 96%, QA flagged line 12 with a nonsense reason) and -v2b (B: 72.1 s, 97%, QA pass). About 18 s of that is pauses; voice_build trims them, so the cut lands near 60 s.
- Next: his pick of take A or B and his yes on the stills -> voice_build -> audio mix (sfx-forest-02 is in main) -> render on Actions -> QA -> POST.md.

## 2026-12-16 13:25 ep05 forest round 3: take B cut, whistle hand, audio preview (Claude Duet)
- Precious's decisions (16 Dec): Take B. Fix the deer. Sound must sell the video: bush rustle when something moves, leaf footsteps on every step, stream, waterfall, whistle, everything. Background is an ambient or cinematic suspense bed, not music, only if it suits. Whistle hand must show the inner palm with the fingers curled round the whistle (camera on his right). He wants to listen to the full mix (voice, effects, suspense bed) before the full render; whether the bed stays is his call.
- New `voice-build.yml` (Actions runs episodes/<ep>/voice_build.py with sherpa). Take B cut: 176/176 words matched, 76.56 s (calmer delivery, so longer than Ep01's 59 s).
- hiker5: whistle hand frame turned so palm and curled fingers face the shot camera, forearm straight under the fist, pursed lips, mouthpiece between them. forest5: deer hind legs re-jointed (stifle inside the flank). Stills 07-deer and 08-whistle re-rendered.
- New `audio5.py`: sfx / forest / bed stems from Freesound CC0 (list in cues.json), footsteps placed on every heel strike, voice ducking, -15 LUFS, -1.5 dBFS limiter. Writes mix.wav and mix_nobed.wav. Previews in episodes/ep05-forest/audio-preview.
- New `listen.yml` + `studio/qa.py mix`: Gemini listens to a mix against its cue list. v1 verdict: pass, voice clear everywhere, bed helps the mood. v2 adds two far-off "Hey!" calls from the searchers (63.3 s, 66.2 s).
- Not found on Freesound CC0: a real distant search party or deer snort; the whistle is a referee-style blast with tree echoes added.
- Next: his listen and choice (with or without bed), then the full render on Actions with that mix, QA, POST.md, CREDITS.md. No render before his yes.

## 2026-12-16 15:05 ep05 forest rendered (Claude Duet)
- Precious's decisions (16 Dec): full mix with the suspense bed ("Full mix, render it"). The first frame is the Short's cover, so it must stop a scroller.
- Fixes before the render: sleeve ends in a cuff at the wrist (no seam), all shots. New T0 cover shot in shots.py (0 to 0.3 s): scared face lit by the phone, glowing eyes in the trees behind him, title and a red 9 % chip, then a cut into the hook. `thumbnail.jpg` is that frame.
- Render: ep05-v1 (all 16 chunks), then ep05-v2 = chunk 0 re-rendered with the cover, other parts reused. Output videos/the-last-minute-ep05-lost-in-the-forest-v2.mp4, 1080x1920, 30 fps, 76.56 s, -15.0 LUFS, peak -1.4 dBFS.
- New `watch.yml` (Gemini video QA, contact sheet, loudness, first frame). studio/lib.py now retries Gemini timeouts. QA v2: pass; one minor note (thumb close to the phone edge at 0:50, looks fine in the still).
- POST.md and CREDITS.md written (Freesound CC0, Poly Haven CC0 HDRI, Gemini TTS Algieba). Not posted: Precious posts after he watches.

## 2026-12-16 16:20 Ep05 approved; lessons and new rules written down (Claude Duet)
- Precious watched Ep05 v2: "okay for now", he posts it tonight. Board updated.
- His new standing rules (16 Dec) are PRODUCTION.md rules 9-14: the engine grows every episode, three-part preview gate
  (stills, full mix, voice + effects only) before any render, Gemini audio QA with a written checklist plus "anything else",
  background bed chosen per episode, work round every limit with the tools we have, self-review first.
- PRODUCTION.md now has a lessons log (each lesson with where its fix lives) and a "tools to add next" list
  (Gemini Pro final listen, CLAP cue matching, faster-whisper word timing, contact_check.py).
- Code: audio5.py writes mix_voice_sfx.wav too; `studio/qa.py mix` takes --scene, --stems, --script and returns a checklist
  plus "anything_else"; listen.yml passes those keys. Skill steps updated (preview gate, cover frame, watch.yml).
- Next episode starts with `tools/contact_check.py` and promoting the sleeve cuff and the T0 cover pattern to shared code.

## 2026-12-16 17:00 R&D lab run 1 (Claude Duet)
- Precious asked for a daily research lab (growth, engine, workflow, money) that tests one idea a day and shows a sample.
- New: `rnd/IDEAS.md` (log of every finding with source and status), `rnd/2026-12-16.md` (today's run), `rnd/ROUTINE.md`.
- New tool: `tools/sfx_match.py` + `sfx-match.yml` (LAION CLAP sound-vs-label check on Actions). Library result in
  `results/sfx-match/library.json`: 15 of 16 known-wrong files caught, 66 likely wrong. Engine itself untouched.
- Key money fact: Partner Program bar doubles 1 Feb 2027 (8,000 watch hours or 20M Shorts views in 90 days).
- Next: his yes or no on making sfx-match a required step; Stable Audio Open Small needs his Hugging Face licence OK.

## 2026-12-16 17:40 Sound check is now a required step (Claude Duet)
- Precious (16 Dec): "Make it a step". PRODUCTION.md rule 15: `tools/sfx_match.py` runs before every mix. `listen.yml` now runs it
  first on the episode's cues (results/listen-<id>/sfx-match.json) and names flagged sounds in Gemini's notes.
- `sfx_match.py` reads episode cues.json (file id in brackets), adds tiers (PASS / CHECK / LIKELY_WRONG), marks quarantined
  files, lists cues with no file id, has --dry and --write-quarantine.
- 66 likely-wrong library files set aside in `assets/sfx/quarantine.json` (not deleted). Listen, then remove an entry if it fits.
- Correction: Ep05's "Water Swish" is the red-line strike at 0:38 to 0:39, not the choice cards at 0:11 to 0:14 (those pass).
- Next: tomorrow's R&D run; Ep05's footstep cues ("leaf step") carry no file id, so the next audio script should add it.

## 2026-12-17 10:15 New sound check: true names + CLAP and Gemini screen (Claude Duet)
- Precious listened to some of the 66 flagged sounds: most matched their Freesound title. The wrong part was our file name
  (the search word), and CLAP alone over-flags. He approved the new process (17 Dec, "Yes"). Rule 15 rewritten.
- 424 of 434 library files renamed from the Freesound title + id (`tools/sfx_rename.py`, map in
  `assets/sfx/renames-2026-12-17.json`); ep05 audio5.py, ep01v2 audio_v3.py, Ep05 cues, CREDITS, index updated and checked:
  every file they name exists. Dated results/ and rnd/ records keep old names. New downloads use the title (`audio.mjs`).
- `tools/sfx_screen.py` + `sfx-screen.yml`: CLAP vs own title, Gemini hears 20 clips per call and writes `heard`;
  `assets/sfx/screen.json` holds verified / doubtful / cleared (Precious) / unscreened. `quarantine.json` removed.
- Screen so far: 280 verified, 154 unscreened, 0 doubtful. Gemini said "yes" to almost every title, which matches what
  Precious heard. Its `heard` description is the useful part when picking.
- Gemini free tier for gemini-3-flash-preview hit 429 after about 20 calls today (shared with listen/watch). Screen now
  capped at 8 calls a day, scheduled 09:30 Lagos; the rest of the library finishes within a day or two by itself.
  `studio/lib.py` now spots "PerDay" anywhere in the error.
- Not yet tested for real: `sfx_screen.py pick` (mock-tested only; quota used up today). Next: run pick on the next
  episode's cues; a short Gemini mix check on Ep05 if quota allows.
- 17 Dec 10:45: Precious: "You'll continue tomorrow. But ask me first." Daily schedule removed from sfx-screen.yml.
  154 sounds still unscreened; ask him before dispatching sfx-screen (max_calls 8, after 09:00 Lagos).

## 2026-12-17 09:50 Lagos (Claude Duet): Ep05 slow start, fixes for Ep06
- Ep05: 4 views overnight vs Ep01's 1,201. Precious: "Fix it for Ep06". Ep05 is not re-rendered.
- Measured (watch.yml look step): Ep05's opening is about a third darker than Ep01 v3's and 43-57% near-black. New rule 16 + `tools/frame_check.py look` + `studio/look_ref.json`.
- Captions were fixed at the .70 line and covered the face in 59 of 336 checked moments. New rule 17 + `engine3d/frame_rules.py` + `tools/frame_check.py captions`; ep05 `ui.py` (the template) now places captions off the face (0 fails).

## 2026-12-17 10:55 Lagos (Claude Duet): Ep06 claimed, shortlist sent
- Precious handed over "Plan Episode 6". Board row 06 claimed by Claude Duet (Planning).
- Shortlist sent for his pick: (1) choking, home alone (bright kitchen, one cheap set), (2) caught in a rip current
  (sunny beach; water is a known engine weak spot), (3) fell through lake ice (snow glare; 1-10-1 rule as the clock).
  Recommended: choking alone. All three are daytime/bright so rule 16 passes without fighting the scene.
- Next: his pick > PLAN.md with sound cues (bed chosen per rule 12, ~140 words for 60 s Algieba) > cover frame (rule 16/17).

## 2026-12-17 11:40 Lagos (Claude Duet): Ep06 plan written
- Precious picked "Fell through ice" (17 Dec). `episodes/ep06-ice/PLAN.md`: facts (MN + WI DNR, CSBC 1-10-1, US Army;
  1-10-1 critique noted, so "ten minutes, maybe less"), DNA checklist, 153-word script (~58-62 s at ~175 wpm),
  shot list with T0 cover, cover design (section 6, rules 16-17), sound bed + cue list with library file ids.
- `audio/sfx-ice-01.json` written, NOT run (a download triggers sfx-screen on the Gemini quota; Precious asked to be asked).
- No daylight snow HDRI in assets yet: pick a CC0 Poly Haven winter sky by test still.
- Next, on his OK: voice spec `voice-tests/ep06-ice/script.json` + Algieba takes (TTS quota), fetch ice sounds, build lake6.py + cover still.

## 2026-12-17 13:00 Lagos (Claude Duet): Ep06 Take A built, stills + two mixes ready for Precious
- Precious picked voice Take A (Algieba). `voice-build/ep06-ice-a.json` on Actions: 153/153 words, voice 64.85 s,
  `episodes/ep06-ice/voice.wav` + `words_new.json`. Shots stay on animation time; `shots.anim_time` warps to the voice.
- Overlay `ui6.py` (renamed from ui.py: ep01v2/ui.py shadowed it on sys.path; `tools/frame_check.py captions` now loads
  ui*.py from the episode dir). Labels and captions avoid the face box (beanie included). Caption check: PASS.
- Framing fixes after self-review: S5 wider, S7 behind-hero pull-back keeps him centred, S8 holds wide while the crossed
  cards show and the cards fade before "First... breathe", S9 close-up pulled back (strength bar no longer on the
  beanie), S11 side camera, S13 recap camera higher. Bug fixed: S8 calm used the first "breathe" (line 1), now the 2nd.
- `audio6.py --mp3`: full mix, voice+SFX, no-bed; -15 LUFS, peak -1.5 dB, voice 19.1 dB over the rest, 85 cues.
  Previews in `episodes/ep06-ice/audio-preview/`. Gemini listen (listen/ep06-mix-v1, ep06-voicesfx-v1): both PASS,
  voice clear everywhere, no problems. CLAP flags splash/water-swish/fabric only as near neighbours (plunge vs splash).
- Stills v1 (16 frames, 1080x1920 + sheet) in `episodes/ep06-ice/stills/v1/`.
- Next: Precious checks (1) stills, (2) full mix, (3) voice+SFX. Then full render on Actions on his OK.

## 2026-12-17 13:00 Lagos (Claude Duet): Ep06 full mix v3 (Precious's sound notes)
- Precious listened: going with Take A in the FULL mix. Asked for (1) a cold wind blowing through every outdoor moment,
  quieter/out under water; (2) a slide-out that sounds like sliding on ice.
- `audio6.py`: new `wind` stem (wind-phonelines-135779 low howl + wind-arctic-storm-breeze-003-407011 whistle, slow
  gusts, louder on wide shots), ducked 5 dB under the voice, low-passed 300 Hz and -10 dB under water (plunge + S6).
  Voice 18 dB over wind in speech, 15.8 dB over everything. WIND_DB env var (default -6) trims it.
- `audio/sfx-ice-03.json` fetched 18 candidates (screened, all verified). Slide v2 (glide + console jacket + floor drag)
  failed Gemini (indoor). v3 = skating-379329 low-passed 3.2 kHz (-8) + nylon-jacket-or-raincoat-658410 (-19) + water.
  Gemini listen v3: PASS ("sounds like a body sliding on ice", wind "howling arctic", muffled under water).
- Lesson: listen notes must carry exact output times (my v2 note said 23.5 s; the real muffle starts 21.9 s, Gemini
  then flagged a false delay). Compute times with nt() before writing the note.
- Next: Precious listens to v3 full mix; on his OK, full render on Actions.

## 2026-12-17 (Claude Duet): Ep06 rendered
- Precious approved full mix v3 (Take A) and said start the render. Added `episodes/ep06-ice/render.py` (ep05's, with ui6), pushed `render/ep06-v1.json`.
- Render on Actions took about 10 min (16 chunks). Output `videos/the-last-minute-ep06-the-ice-just-broke-v1.mp4`: 1080x1920, 30 fps, 64.8 s, -15.0 LUFS, peak -1.6 dB.
- `watch/ep06-v1.json`: Gemini pass, no issues (praised the muffled underwater sound, the cover frame, hands and slide with no clipping). Opening look check passes the Ep01 floor by a wide margin (mean 0.66 vs 0.18).
- Own check of a contact sheet: matches the approved stills. At about 45 s the open water catches the sky at a low angle and glints silver for a second; reads as water glare, left as is.
- Posting pack: `episodes/ep06-ice/POST.md`. Next: Precious watches v1 and posts it himself; never call it final without his OK.

## 2026-12-17 14:00 Lagos (Claude Duet): 7 picks from the two YouTube videos built
- Precious picked 7 ideas (all but the community poll) from the two videos he sent. Study tool `tools/study_video.py` + `study.yml` (Gemini watches a URL).
- Rules 18-20 in PRODUCTION.md. Search lines added to Ep01, Ep05, Ep06 POST.md (Ep01 and Ep05 are live: he pastes the line into YouTube Studio).
- `scan.yml`: weekly Monday 7 AM Lagos plus `scan/*.json` pushes. Outlier scan measures views against the channel's usual video (median of last 30); full video pages are blocked on Actions. Radar needs Gemini web search; both keys were out of quota today, so 17 Dec radar was written by hand.
- `notes/channels/sketchocalypse-top.md` (77 long videos, no Shorts) and `notes/topic-backlog.md`. Suggested next: snowstorm car (fast lane).
- `compilations/vol1.json` + `videos/the-last-minute-compilation-vol1.mp4` (3:34, 16:9) + `compilations/vol1-POST.md`. Not watched by Gemini yet. Post only after Ep06 is live.

## 2026-12-18 Ep07 proposal (power line on your car)
- Fresh 15-topic study (none from NICHE.md 30 or topic-backlog 12); pick = power line falls on your car, runner-up sneaker wave. Shortlist: power line, sneaker wave, car on train tracks, firework/banger that doesn't go off, wildfire around the car.
- New: .github/workflows/stills.yml renders stills on Actions from stills/<id>.json. "args" MUST be a JSON list (a string gets split into letters).
- Ep07 scene7.py: rings device (step potential) via thin torus 'ring7'. Lessons: puddles near camera read as grey discs (removed); camera too close to glass gives a haze and fails contrast; S2 inside shot still needs a better hand-to-door pose and face angle.
- Niche study (if starting fresh): long-form realistic "could you survive" + Shorts as trailers, because of 2027 YPP rules (8,000 h or 20M Shorts/90d). Doc made in Claude Docs.

- 2026-12-18 Ep07: Precious picked power line. Lessons: (1) inside-car shots work from OUTSIDE the open window (camera inside the cabin clips the roof or shows the back of the head); (2) first mix had storm 31 dB and bed 28 dB under the voice, inaudible; aim about 18 dB under for place and bed; (3) new mix.yml workflow runs any episode's audio script on Actions; (4) Gemini on the voice+SFX file claimed it heard the bed: false, the file measured 11 dB quieter in a pause; cue sheets list bed cues, so tell it which cues are absent.

## 2026-12-18 Ep07 storm version (his ask 10:41 UTC: stormy, cars passing, people coming to help, doors open, drone view, police siren, realistic and immersive)
- New: storm7.py (rain streaks, swaying trees, bolts, traffic, crowd, police), shots.py (timeline), ui7.py, frames7.py; audio7.py mix C adds thunder per bolt, passing/braking cars, doors, panic crowd, shouts, police siren from 44 s.
- Lessons: (1) trees block wide and drone cameras: check every camera against tree positions before rendering; (2) the face box pushes step lists off screen: start lists at y .11; (3) a wide shot can pass the look numbers and still show the wrong thing (S2W pass D showed only our car); judge the frame, not just look.json; (4) Gemini returned broken JSON on the voice+SFX listen three times in a row at temperature 0. studio/qa.py now retries with temperature .4 and a "keep it valid" note, and that worked; (5) Gemini again said the voice+SFX file had ambience: the stems are separate in code; thunder, crowd and crackle recordings carry their own rain and rumble.
- 2026-12-18 12:59 Lagos: Ep07 v1 rendered (61.6 s, 1080x1920, peak -1.0 dB), file named as a hook per his new rule 21: videos/a-power-line-just-fell-on-your-car-one-wrong-step-kills-you.mp4. Gemini watch: pass, no issues. look.json: two of the first-3-s frames are about 1 point under the colour floor (40.8 and 41.2 vs 42); fine to post, but next episode's opening grade can go a little more saturated. POST.md written. Waiting on Precious to upload (Private first, rule 19).

## 23 Dec (Claude Duet): Ep08 rip current + lab upgrades
- Lab reports 16-22 Dec reviewed; upgrades on branch engine-lab-upgrades (see rnd/2026-12-23.md). Main unchanged except Ep08 voice/audio files.
- Ep08: take C (Algieba) picked; take A said "can outrun" and two recognisers heard "cannot run" (rule 23 on the branch).
- Stills, takes and mixes for Precious in /mnt/project-files/ep08/. Next: his yes, merge the branch, run render (episodes/ep08-rip needs render.py from ep07 pattern with ui8), watch.yml, POST.md.

## 26 Dec (Claude Code, StudyFolio): sounds for the StudyFolio film
- Not an episode. On his word, audio job sfx-studyfolio-film-01 added 55 CC0 sounds (coin, mechanical keys, boat engine, foghorn, whooshes, braams, risers, pencil). Not screened by sfx-screen yet: treat them as unscreened for episodes. Nothing else was changed.

## 28 Dec (Claude Duet): Ep09 generator fumes, stills v1
- Precious asked what to post today. Pick: generator fumes / carbon monoxide (US Winter Storm Arabella outages over Christmas,
  harmattan nights in Nigeria, Rivers family of six Jan 2026). Runner-up: a firework that doesn't go off (NYE).
- New: episodes/ep09-fumes (set9.py re-dresses Ep04's bedroom + parlour with a generator + a yard; hero9.py red tee, brother at
  0.84 scale; shots.py; ui9.py with 2:07 AM clock + CO meter + "shown in red" note; frames9.py). Stills render in about 2 s a
  frame at 1080x1920 in the sandbox (after apt install libegl1 libegl-mesa0).
- Lessons: (1) alpha particles are HDR colour before the tone map: CO haze at .6 colour/.045 alpha was invisible, at 1.15/.075 it
  reads; (2) haze near the camera paints the face: _near_fade() drops particles within 1.6 m of the eye; (3) a camera within
  0.3 m of a curtain or wall shows flat colour, check each new indoor camera in a raw still; (4) hiker5 body: zip and pocket
  flaps read as a jacket, hero9 filters them out for a T-shirt.
- No voice take yet (no Gemini key in this sandbox; voice-test.yml on Actions on his OK to the script). Next: his check of the
  script and stills > take > voice_build > re-render stills on real times > three mixes > listen.yml > his yes > render.

## 28 Dec evening (Claude Duet): Ep09 voice + mixes for the preview gate
- Precious said "Record the voice". Take A (voice-tests/ep09-fumes-a) failed rule 22 ("your" at 1.76 s); line 1 rewritten to
  "You're breathing generator fumes. And you can't smell a thing." Take B (ep09-fumes-b): 54.5 s raw, Gemini pass, 142/142 words
  matched, built to 58.8 s (voice-build-ep09-fumes-b). hook_check PASS (you 0.25 s, generator 1.0 s).
- Precious (28 Dec, his words, summarised): generator loud when the camera is outside/with it, reduced inside because the room
  blocks the sound; mix everything carefully. audio9.py does this by shot zone (see lessons log).
- Mixes in results/mix-ep09-b (b = a + bare footsteps to the front door, which Gemini said were missing). Gemini listen: full
  pass ("filtering correctly simulates walls"), voice+SFX pass. CLAP doubted the window latch and cloth thump; Gemini heard both
  right. No verified CC0 generator recording in the library: the engine is small-boat-engine-179362 at idle.
- Stills v2 (real times) in /mnt/project-files/ep09-fumes/stills; mixes in /mnt/project-files/ep09-fumes/mixes.
- Next: his ear on the full mix and voice+SFX; on his yes, render.py (copy ep08 with ui9) on Actions, watch.yml, POST.md.

## 28 Dec night (Claude Duet): Ep09 take C after Precious's own story
- He survived generator CO poisoning (five in a room, woke weak at 3 AM thinking it was overwork; neighbours switched the
  generator off first) and asked for switching off and neighbours before a call. Take C (voice-tests/ep09-fumes-c): brain trap
  "you're just tired", line 8 "If the generator is on your way out, switch it off.", new line 9 "Then shout for your neighbours,
  or call for help. Don't go back in." 64.8 s, hook PASS, 158/159 words matched.
- New shot S7b (parlour, he switches it off; exhaust stops), S8 shout pose; audio9 stops the engine at the switch (click +
  0.45 s die-out) and keeps it running only in the S9 'where it belongs' shot. Mix c: Gemini full pass ("engine stop sounds
  natural", "muffled vs clear perfectly executed"), voice+SFX pass. Stills v3 (16) in /mnt/project-files/ep09-fumes/stills.
- Next: his ear on mix c; on yes, render.py (ep08 pattern, ui9) on Actions, watch.yml, POST.md.

## 28 Dec late (Claude Duet): Ep09 rendered
- Precious said "Render it with the full mix", asked that the visuals sell it too. Fixed before the render: S1 opening (top-down
  face, hard cut to the door), S4 framed on the face, S5 window reframed, every-1-s sheet checked.
- render/ep09-v1 on Actions: videos/youre-breathing-generator-fumes-and-cant-smell-them.mp4, 1080x1920, 30 fps, 64.8 s,
  -15.1 LUFS, 20.5 MB. watch.yml (watch/ep09-v1): Gemini pass, no issues; opening look pass on all 6 frames.
- Posting pack: episodes/ep09-fumes/POST.md (title, description with search line first, sources, pinned comment, Private first).
- Known limits: engine sound is a boat-engine stand-in; motion feel and the final ear are Precious's.
- Next: he uploads Private, checks, then Public. Then Ep10 topic.
