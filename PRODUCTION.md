# Production board and sync rules

Two Claude workspaces make this series: **Claude app** (the "3D series" project) and **Claude Duet**.
Precious can start or continue any episode in either one. This repo is the only thing they share, so it must
always say what is happening. If it is not in the repo, the other side does not know it.

## Board
| Ep | Title | Status | Owner (workspace) | Where the work is | Updated |
|---|---|---|---|---|---|
| 01 | Your car just went off a bridge (v3) | **Posted on YouTube 16 Dec 2026. The benchmark.** | Claude app | `episodes/ep01v2`, `BENCHMARK.md` | 2026-12-16 |
| 02 | Earthquake 40 floors up | Old version (Kokoro voice, old look). Not up to benchmark | - | `episodes/ep02` | 2026-12-14 |
| 03 | Lost in the forest at night (old) | Superseded by Ep05. Weak voice (processed Kokoro) | - | `episodes/ep03` | 2026-12-14 |
| 04 | House fire, smoke in the hall | v1 rejected by Precious (below Ep01). Not posted | - | `episodes/ep04` | 2026-12-15 |
| 05 | Lost in the forest at night (new) | **Posted 16 Dec. Final: v2 (76.6 s). 4 views overnight vs Ep01's 1,201: dark opening and caption on the face, fixed for Ep06 (rules 16-17)** | Claude Duet | `episodes/ep05-forest/` | 2026-12-17 |
| 06 | The ice just broke (fell through lake ice) | **Review with Precious**: v1 rendered 17 Dec (`videos/the-last-minute-ep06-the-ice-just-broke-v1.mp4`, 64.8 s, -15 LUFS, Gemini watch pass), posting pack in `episodes/ep06-ice/POST.md`. He posts it himself | Claude Duet | `episodes/ep06-ice/` | 2026-12-17 |
| 07 | Power line on your car | **Rendered v1** 2026-12-18 (storm version, 61.6 s), Gemini watch pass. File named as a hook (rule 21): `videos/a-power-line-just-fell-on-your-car-one-wrong-step-kills-you.mp4`; POST.md ready. Waits on Precious to upload | Claude Duet | `episodes/ep07-powerline/` | 2026-12-18 |
| 08 | A rip current has you (movie vs real life) | **Rendered v2** 2026-12-23 (59.5 s, -15 LUFS), Gemini watch pass (v1; v2 only fixes a foam patch over the REAL LIFE shot). File named as a hook: `videos/a-rip-current-has-you-swimming-back-to-the-beach-is-the-trap.mp4`; posting pack `episodes/ep08-rip/POST.md`. Engine upgrades merged into main. | Claude Duet | `episodes/ep08-rip/` | 2026-12-23 |
| 09 | You're breathing generator fumes (carbon monoxide) | **Rendered, ready to post** (Precious uploads, Private first, rule 19): `videos/youre-breathing-generator-fumes-and-cant-smell-them.mp4`, 64.8 s, take C + mix c, -15.1 LUFS. watch.yml pass (no issues), opening look pass. Posting pack in `episodes/ep09-fumes/POST.md` | Claude Duet | `episodes/ep09-fumes/` | 2026-12-28 |

Status words: Brief ready > Planning > Voice takes > Stills > Rendering > Review with Precious > Posted.

## Sync rules (both workspaces)
1. **Start of every session:** `git pull` on `main`, read `CLAUDE.md`, this board, the newest entry in `notes/working-notes.md`.
2. **Claim before you build.** Set Owner and Status on the board and get that change onto `main` straight away.
   An episode owned by the other workspace is not touched unless Precious says so here; if he moves it, change the Owner.
3. **One episode, one folder:** `episodes/epNN-<slug>/` holds BRIEF.md, PLAN.md, code, voice, POST.md.
   Shared engine changes (`engine3d/`, `studio/`, workflows) must stay backward compatible (opt-in flags), because the
   other side may be rendering with them.
4. **Land work on `main` often** (after the plan, after the voice, after stills, after the render). Use a branch and a PR
   if your environment requires it, and merge promptly; GitHub Actions only renders from `main`.
5. **End of every session:** update the board row, add a dated entry to `notes/working-notes.md`
   (what changed, what is next, which workspace), commit, push, merge.
6. **Decisions Precious makes in chat go into the repo the same session** (PLAN.md, the board, or working-notes),
   because the other workspace cannot read your chat.
7. **Keys only from environment variables or Actions secrets** (`GEMINI_API_KEY` / `GEMINI_API_KEY2`, `SPEECHIFY`,
   Freesound). Never commit a key. If a workspace has no key, run the job on Actions instead (voice-test.yml, render.yml).
8. **Never post to YouTube or call an episode final without Precious's OK.**

## Standing rules from Precious (16 Dec, after Ep05). Every episode, both workspaces.
9. **The engine must grow with every episode.** Every fix, mistake and lesson goes into the shared engine, tools, skill or
   this file the same day, so it never has to be fixed again in the next episode. Episode-only code that proved itself
   is promoted to the shared engine (opt-in) before the next episode starts. Log each lesson in the table below.
10. **Pre-render preview gate.** After Claude's own checks (rule 14), Precious gets three things before any full render:
    (a) the stills, including the cover frame at phone size; (b) the full mix: voice + effects + ambience + background bed;
    (c) voice + effects only. The audio script writes all three (`mix.wav`, `mix_nobed.wav`, `mix_voice_sfx.wav`).
    No full render until he says so.
11. **Audio QA by a listening model, with a written checklist.** After the measured sound check (rule 15), every mix goes to Gemini through
    `listen.yml` (`studio/qa.py mix`): the cue sheet, the script (`"script": "episodes/<ep>/words_new.json"`), a one-line
    scene and what each stem is. The checklist covers voice clarity, each cue's timing and sound, levels and ducking,
    clipping and clicks, the bed never drowning the voice, pacing and pauses, word match, fake loops; plus an open
    "anything else" field. Send its findings with the preview, including what it could not judge.
12. **Background bed is chosen per episode.** Forest ambience + suspense drones fitted Ep05; another story may need room tone,
    traffic, water, wind, a heartbeat, silence, or music. Decide it in PLAN.md with the reason, not by default.
13. **Limits are problems to solve, not stops.** When a limit blocks a check or a fix (can't hear, can't watch motion, no key,
    no ffmpeg), find a way with what we have (Gemini, other models, Actions, repo tools), note it here, and suggest
    tools worth adding.
14. **Self-review before he sees anything.** Look at every still and crop the hands, feet, faces and new props up close; fix what
    you would flag yourself. Only then build the preview.
15. **Every sound is checked three times before Precious hears it (Precious, 16 and 17 Dec).**
    (a) *Named truly:* library files are named from their real Freesound title plus id (`tools/audio.mjs`,
    `tools/sfx_rename.py`); the search word is only kept in `index.json` as `query`. (b) *Screened on arrival:*
    `sfx-screen.yml` runs by itself after every download: CLAP scores each file against its own title and Gemini hears it
    (20 clips per call, capped per run) and says what it is. Results in `assets/sfx/screen.json`: **verified** (title,
    Gemini and CLAP agree), **doubtful** (kept, not used until someone listens), **cleared** (Precious listened: never
    flagged again; `python3 tools/sfx_screen.py clear <id>`), **unscreened**. Only verified or cleared sounds go in a mix.
    (c) *Picked by ear:* choose from Gemini's `heard` description in `screen.json` (what the file really sounds like),
    then `python3 tools/sfx_screen.py pick picks.json` has Gemini rank the versions of each sound against the moment. (d) *Checked in the mix:* `listen.yml` runs `tools/sfx_match.py` first (screen status + CLAP fit to each
    cue), names anything not verified, then Gemini listens at every cue's time. Fix and re-run until it passes; Precious
    gets the mix plus a short list of anything still uncertain, with times. Every cue names its file id in brackets,
    e.g. `"bush rustle (bushmovement-106114)"`, so nothing goes unchecked. Gemini listening uses
    gemini-3-flash-preview, whose free limit is separate from the voice model's; on 17 Dec it allowed about 20 calls a day
    (resets 09:00 Lagos), shared by the library screen (at most 8 a run; runs only when Precious says go, or after a download) and episode mix and video checks.

16. **Stand out in a fast scroll (Precious, 17 Dec: "Fix it for Ep06").** The cover frame and the first 3 s must be at
    least as bright, contrasty and colourful as Ep01 v3's opening. Measured, not judged by eye:
    `python3 tools/frame_check.py look <cover and first-3-s stills>` against `studio/look_ref.json` (floor just under
    Ep01's weakest opening frame: brightness 0.18, highlights 0.50, contrast 0.16, colour 42, at most 40% near-black).
    Night or dark stories still pass it: light the hero warmly (torch, phone glow, fire, moon key), keep one strong colour
    (red, orange, yellow) near the face, and keep big black areas out of the opening. `watch.yml` re-measures the first 3 s
    of every render (`results/watch-<id>/look.json`). Later dark scenes are allowed; the opening is not.
17. **Text never covers the face (Precious, 17 Dec).** Captions sit on the .70 line unless the hero's head (hair to chin) is
    there; then `engine3d/frame_rules.py` (`face_box`, `caption_y`) moves them to the nearest clear line, also clear of
    other text and never over the clock. Each episode's `ui.py` registers the face box (`L.reg('face', ...)`; copy
    `draw_captions` from `episodes/ep05-forest/ui.py`). `python3 tools/frame_check.py captions episodes/<ep>` runs the
    whole episode in about 2 minutes without rendering and fails on any caption over the face; other text over the face is
    listed as a warning, and each warning is fixed or kept on purpose before the preview gate.

18. **Search line first in every description (Precious, 17 Dec).** The first line of each POST.md description is the plain
    question people type into search, written as an answer: "What to do if you fall through the ice: how to get out of
    freezing water and survive." Then the story line, then the rest. Write it from the script's danger and its one rule.
    Hashtags and the #shorts title stay as they are.
19. **Upload Private, publish after Checks (Precious, 17 Dec).** Upload every video as Private. Make it Public (or schedule
    it) only when YouTube Studio's Checks says no copyright or ad issues and HD processing has finished. A claim found
    after a video is public is harder to fix and can cost the video its reach. POST.md says this under **Upload**.
20. **Topic before polish (Precious, 17 Dec, from Danny Why's video).** Pick the next episode from the newest
    `results/radar/` list (weekly topic radar), the outlier scan and `notes/topic-backlog.md`, favouring a danger people
    are searching for this week (season, news). A topic that is rising now goes down the fast lane (`FASTLANE.md`).
    Never copy another channel's title or thumbnail; take the danger and tell it our way.
21. **The file name, the title and the description are each a hook (Precious, 18 Dec).** Name the video file as a hook in
    plain words, in the shape of the title (Ep07: a-power-line-just-fell-on-your-car-one-wrong-step-kills-you.mp4), never
    a series code like the-last-minute-ep07-v1. The title is a hook too, and so is the story line under the search line
    in the description (rule 18). Write the hook from the danger and the wrong move it tempts.

22. **Danger and "you" inside the first 1.5 seconds (R&D lab 21 Dec, applied 23 Dec).** The first spoken words name the
    danger and put the viewer in it. `python3 tools/hook_check.py episodes/<ep> [danger words]` reads "Hook words:" from
    PLAN.md and the real word times (words_new.json) and fails if "you" or the danger word starts after 1.5 s. Run it right
    after voice_build.py, before stills. Ep08: danger at 0.36 s, "you" at 1.28 s.
23. **Hear the take as a stranger would (Ep08, 23 Dec).** A Gemini QA that is given the script can "hear" the script. Before
    picking a take, compare the blind transcript (voice-tests/<id>/takes/*.transcript.json) and the local recogniser
    (studio/align.py) with the script on every fact line. If either hears a word that changes the meaning (Ep08 take A:
    "can outrun" heard as "cannot run"), reword the line and make a new take; don't hope the viewer hears it right.

24. **Phone-speaker check before any mix goes to Precious (R&D lab 23 Dec).** Most viewers hear Shorts on a phone speaker,
    which plays little below about 450 Hz. `python3 tools/phone_check.py episodes/<ep>/voice.wav <out>/cues.json` measures
    every effect through a phone-speaker model against the narration and fails any that loses more than 10 dB beyond the
    voice. Fix a flagged low sound with `phone_layer()` (audio8.py: a gently saturated copy above 500 Hz added on top).
    Ep08: the heartbeat under the 3-2-1 lost 44 dB more than the voice (gone on a phone); with the layer, 4 dB.

25. **Sonniss sounds never go to Gemini (Precious, 23 Dec).** The Sonniss #GameAudioGDC 2026 pack (licence v2.0) bans using
    its sounds with AI, and our Gemini key is the free tier, which lets Google learn from what we send. So no Sonniss file,
    and no mix that contains one, is ever sent to Gemini (listen.yml, watch.yml, sfx_screen.py) or CLAP. The pack lives only in
    Precious's Google Drive (private folder "Sonniss GDC 2026 sound pack"), never in this public repo, Actions artifacts or
    releases. Precious browses and uses those sounds himself; our own Gemini-checked mixes keep to Freesound CC0.

## Lessons log (newest first). Each row says where the fix now lives.
| From | Lesson | Fix / where it lives now |
|---|---|---|
| Ep09, 28 Dec (Precious) | The escape steps came from official pages but missed what saved him in real life: switch the source off on the way out, wake the neighbours, phone only when no one is near. | Check every action line against both the official order (NHS: appliance off if you can, go outside, get help) and how it plays out where our viewers live; PLAN.md section 1 lists both. |
| Ep09, 28 Dec (Precious) | A sound source must change with the space the camera is in: the generator is loud and clear in the same room or yard, muffled and quieter through walls. | `episodes/ep09-fumes/audio9.py`: shot zones (PARLOUR, BEDROOM, YARD_GEN, OUTSIDE) pick a full-range, through-the-wall (low-pass 320 Hz) or through-the-house (220 Hz) copy; report.json measures voice over the source in each zone (10 dB same space, 22 dB through walls). |
| Ep09, 28 Dec | Take A opened "Generator fumes are filling your room": "your" landed at 1.76 s, so rule 22 failed after the voice was made. | Put "you" in the first two words when writing line 1 ("You're breathing generator fumes"); run `tools/hook_check.py` on est_words times before spending a TTS request. |
| Ep09, 28 Dec | Alpha particles take HDR colour before the tone map: a red CO haze at colour .6 / alpha .045 was invisible; near the camera it painted the face red. | `episodes/ep09-fumes/shots.py` co_haze (colour 1.15, alpha .075) + `_near_fade()` (no particles within 1.6 m of the eye). |
| Ep09, 28 Dec | Check an every-1-s contact sheet before the full render, not only stills: it caught a broken opening (camera outside the room, an arm across frame) and an upside-down look up the nose that single stills missed. | `episodes/ep09-fumes/frames9.py --sheet`; S1 became a top-down face then a hard cut to the door. |
| Lab 23 Dec, applied same day | On a phone speaker the Ep08 heartbeat (and the opening low hit) all but vanished, while the voice stayed clear; Gemini and our level checks listen full-band, so neither caught it. | Rule 24, `tools/phone_check.py`; `audio8.phone_layer()`; each cue in cues.json now stores `phone_loss_db`. |
| Ep08 v1, 23 Dec | A drifting foam patch passed right under the camera at the water in the REAL LIFE shot and covered half the frame in white; the stills (sampled at other moments) missed it. | `beach8.surface_foam(cam=...)` and `waves(avoid=...)` fade foam near a low camera. Before a render, check a contact sheet of the RENDERED video every 3 s, not only the stills. |
| Ep08, 23 Dec | Gemini, given the full cue sheet for the voice + SFX file, "heard" the surf, drones and pads that were not in it (measured: -68 dB in the gaps) and said the file held them. | `audio8.py` writes `cues_voice_sfx.json` (sfx stem only); give that file to the gate (c) listen job. Trust the measured level over Gemini for what is absent. |
| Ep08, 23 Dec | Take A's Algieba read "It can outrun an Olympic swimmer" so both the blind Gemini transcript and the local recogniser heard "It cannot run"; Gemini QA (given the script) passed it. | Rule 23; Ep08 uses take C ("A rip can be faster than an Olympic swimmer"). |
| Ep08, 23 Dec | Water: a material with alpha 1 goes to the opaque pass and ignores its texture alpha (foam strips drew as solid white bars); water at alpha .93 still showed the body under it; the mirror pass reflected the hero at grazing angles. | `episodes/ep08-rip/beach8.py` keeps foam alpha under 1 and tapers instanced strip ends; `shots.scene(close=True)` sets water alpha 1.0 and reflect off for camera-at-the-water shots. |
| Ep08, 23 Dec | Dark leaf-shaped patches under the water in drone shots were the coarse outer ground mesh poking through the detailed beach mesh, not shadows. | `beach8.outer_mesh` sits 1.5 m lower inside the painted area. Check any two-mesh terrain from above before blaming lighting. |
| Ep08, 23 Dec | In 9:16 the horizontal view is only about 27 degrees at fov 50: side-on close shots kept losing the hero. | Frame close shots from the front or behind, offset under 1 m sideways; check the raw frame before adding the overlay. |
| Lab 22 Dec, applied 23 Dec | Skin rim light (back light on skin only) is barely visible on a bright frame (Ep07); it shows on daylight water shots. | `engine3d/gl.py` Mat(skin=True) + env 'skinRim' (default 0, so old episodes render the same); Ep08 uses 1.2. |
| Video study, 17 Dec | Two creator videos (Chiamaka Okoli on post-upload steps, Danny Why on topic speed) said topic interest beats polish, speed matters on a rising topic, and Shorts need a search line and a Checks wait. Our process had none of these. | Rules 18-20; `scan.yml` (weekly radar Monday 7 AM Lagos, outlier scan, channel lists); `notes/topic-backlog.md`; `FASTLANE.md` + `tools/new_episode.py --fast`; `tools/compile_long.py` for long compilations. Gemini web-search quota can run out on busy days: the radar then needs a hand pass. |
| Ep05 views, 17 Dec | Ep05 got 4 views overnight; Ep01 has 1,201. Measured: Ep05's opening is about a third darker than Ep01's (brightness 0.14 vs 0.19-0.24, highlights 0.40 vs 0.52-0.70) and 43-57% of each opening frame is near-black (Ep01: 20-38%). Early days for views, but the opening reads as a dark blur in a fast scroll. | Rule 16: `tools/frame_check.py look` + `studio/look_ref.json` at the stills gate; `watch.yml` measures every render's first 3 s. |
| Ep05 views, 17 Dec | "RIGHT NOW." sat across his chin. The caption line was fixed at .70, so it covered the face in 59 of 336 checked moments (opening "phone's at nine percent", the choice, the whistle). | Rule 17: `engine3d/frame_rules.py` moves captions off the face; `tools/frame_check.py captions` fails any caption over it (Ep05 now: 0 of 336). Ep05 itself is not re-rendered. |
| R&D 17 Dec | Precious listened to flagged sounds: most matched their Freesound title; the wrong part was our file name (the search word), and CLAP alone gives many false alarms. | Rule 15 rewritten: files named from the Freesound title, every sound screened once by CLAP + Gemini (`screen.json`), his ear marks a sound cleared for good. |
| R&D 16 Dec | A measured check of all 434 library sounds caught 15 of 16 known-wrong files (music box as "deer", hip-hop loops as "search party"). Ep05's red-line strike (0:38 to 0:39) uses a file named "Water Swish". | Rule 15: `tools/sfx_match.py` before every mix, inside `listen.yml`. |
| Ep05 | Hands showed the back of the hand, a whistle grip looked upside down, the deer's legs tangled, a wrist seam showed. Precious had to spot them. | Self-review first (rule 14). Next engine task: `tools/contact_check.py` that flags fingers inside a prop's SDF, soles below `GROUND`, and which side of each hand faces the shot camera, run on every shot before stills. Sleeve cuff (sleeve ends in a darker cuff, wrist comes out of it) is in ep05 `hiker5.py`: promote to the shared hero. |
| Ep05 | Sound was added late; he asked for leaf steps on every step, rustles, water, whistle. | PLAN.md carries a cue for every visible action from day one. `episodes/ep05-forest/audio5.py` is the template: three stems, a footstep on every heel strike of the walk cycle, voice ducking, -15 LUFS, limiter at -1.5 dBFS, three exports, `cues.json` with causes. |
| Ep05 | Free sound search returns wrong things (a "man calling" hit was a gunshot clip, "search party" hits were hip-hop loops). No CC0 recording of a deer snort or a real search party. | Use only sounds marked verified or cleared in `assets/sfx/screen.json` (rule 15); read the real name and description in `assets/sfx/index.json`. Build missing sounds from single recordings (filtered, echoed, placed) and say so in the report. |
| Ep05 | 176 words ran 76.6 s at the calmer Algieba delivery he asked for (Ep01 ran 59 s). | Fit the word count to the delivery before recording: about 2.3 words a second for calm Algieba, so about 140 words for 60 s. Ep01 Algieba is the voice reference. |
| Ep05 | The first frame is the Short's cover. Frame 1 had a blink and the title over the head. | Plan the cover in PLAN.md. Pattern: a 0.3 s `T0` cover shot in `shots.py` (`thumb()`, `THUMB_CAM`): clear face, the danger in the same frame, title plus one hook element (red 9 %). Check it at 180 px wide. Ship `thumbnail.jpg`; `watch.yml` saves the real `first-frame.jpg`. |
| Ep05 | Order that worked: plan > voice takes > stills + three audio mixes (rule 10) > render > QA. | Steps in `skills/last-minute-3d/SKILL.md`. |
| Ep05 | POST.md first named the v1 file after a v2 re-render. | Final check matches every file name and path in POST.md and the report against `videos/` and `results/`. |
| Ep05 | Gemini timed out on a 77 s video; no tool watched the finished MP4. | `studio/lib.py` retries timeouts (600 s read). New `watch.yml`: Gemini video QA, contact sheet, loudness, first frame. New `listen.yml`: mix QA with a checklist. New `voice-build.yml`: aligns and cuts the picked take on Actions. |
| Ep05 | Render times: 16 chunks about 40 min; one chunk plus mux about 25 min. | Fix late problems with `"reuse"` + `"only"` instead of a full render. |

## Tools to add next (Claude's recommendation, 16 Dec)
Gemini listening is a good second opinion but it can say "pass" too easily. Add measured checks next to it, all free and
able to run on Actions:
- **Gemini Pro for the final listen** (Flash for quick checks): stronger reasoning on long audio, same API key.
- **CLAP audio-text matching** (LAION CLAP, open weights): scores each cue's audio clip against its label ("whistle blast",
  "footsteps on dry leaves"), so a wrong or silent sound is caught by a number, not by ear.
  Built and tested 16 Dec: `tools/sfx_match.py` + `sfx-match.yml` (see `rnd/2026-12-16.md`). Required step since 16 Dec (rule 15); library screen `tools/sfx_screen.py` + `sfx-screen.yml` since 17 Dec.
- **faster-whisper word timing** (open source) on the final mix: confirms the voice is understood over the sound and that
  captions sit within 0.12 s of each word.
- **Level checks we already compute** (LUFS, peak, voice-over-stem dB per line) written to the preview report.
- **`tools/contact_check.py`** (see the lessons log) for hands, props and feet.
