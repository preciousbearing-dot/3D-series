# Ep05 plan: Lost in the Forest at Night

Owner: Claude Duet. Benchmark: Episode 1 v3 (`BENCHMARK.md`). Brief: `BRIEF.md`. Status on the board: Planning.
Precious's direction (16 Dec): the whole night forest must feel immersive and realistic, in sound and in the look;
real recorded Freesound effects (his key is the repo secret), code-made effects only where no recording fits.

## 1. Facts, re-checked (16 Dec 2026)
| Claim used | Where in the script | Source (read 16 Dec) | Note |
|---|---|---|---|
| When lost: stop, stay calm, stay put; "if it's nightfall... stay in place" (S.T.O.P.) | Twist and answer | US Forest Service, "If you get lost", fs.usda.gov/visit/know-before-you-go/if-you-get-lost | Direct quotes in the source |
| "Changing location will make it difficult for authorities to find you"; move only if life is under immediate threat | "Stay put, and you stay findable" | NPS Outdoor Emergency Plan (nps.gov/subjects/healthandsafety, PDF) | |
| Searchers start from the person's last known position and draw rings outward | "Search teams start from your last known spot" | Undark, "The burgeoning science of search and rescue" (2024), on Robert Koester's *Lost Person Behavior* (ISRID, 50,000+ cases) | |
| Lost hikers drift downhill and follow linear features; streams are the most common find location for hikers | Choice B is the one people really pick | Same Undark article, quoting Koester | Makes choice B honest: it is the real instinct |
| Off-trail descents end on ledges, cliffs and waterfall lips; rescuers can't reach people in the dark | Debunk B ("ledges, waterfalls") | NPS Yosemite SAR blog, "Multiple search and rescue missions due to hikers leaving trails" | |
| Wandering makes it harder for SAR to find you | Debunk A and C | Idaho Fish and Game, hunter survival tips; Texas Parks & Wildlife hunter education "When you are lost" ("Stay put!") | |
| Three whistle blasts = distress; "blow three times, take a break, and blow three times again" | Whistle step | NPS Outdoor Emergency Plan; TPWD "When you are lost" (three blasts of a whistle) | |
| With minimal bars, a basic text may still get through; many 911 lines are voice-only and can't take texts | Text step + footnote | Colorado Mountain Club, "911 smartphone guide" (rev. 10/2022) | So: call first, text if the call fails; no claim that text-to-911 works everywhere |
| Sitting on cold ground loses heat by conduction; insulate yourself from it | Shelter step | NOLS, "4 ways you can get cold"; REI Expert Advice, "How do I stay warm without a fire?" | Pack and leaves = insulation between you and the ground |

**Changed from the brief:** the "eyes adjust in 20-30 minutes" claim is dropped. Sources disagree (Wikipedia: rods need
30-45 min for near-maximum sensitivity; others say hours), so the 20-minute meter would be a shaky number on screen.
"Light off" is justified by the battery alone, which is true and is already the episode's clock.

Drama, not guidance (kept apart, as Ep01 did): the 9 % battery, the rustle in the trees (paid off as a deer),
the searchers arriving at the end.

## 2. DNA checklist (BENCHMARK.md section 1)
| # | DNA | How Ep05 does it |
|---|---|---|
| 1 | You are in it | Second person, present tense from word one |
| 2 | Danger in the first line, frame 0 | A twig snaps before the first word; frame 0 = hero's face lit by the phone, black trees, two eye-shine dots behind him (the cover) |
| 3 | A clock you can feel | Battery 9 % ticking down (drama). New: it drains faster with every step he takes and nearly stops when he kills the light. The clock itself teaches the lesson |
| 4 | Instinct is the trap | "What your legs want to do right now... is what gets people killed out here" |
| 5 | Viewer commits | A/B/C freeze, 3-2-1 on screen, 3.4 s narration gap |
| 6 | Each choice debunked in 3D | Roots and a hidden hole in the dark; the stream running to a ledge and a waterfall drop, revealed by the moon; climbing away while the search ring on a 2D map grows away from him |
| 7 | Twist | Not "all three are traps" again: "Every one of those keeps you moving. The way out... is to stop." |
| 8 | Answer shown on the body | He stops and sits against a tree, calls, texts (one bar), light off, pack under him, scoops leaves, whistles three times |
| 9 | Three-word recap | "Stop. Stay. Signal." |
| 10 | Share line to a specific person | "Send this to the friend who always says, 'I know a shortcut.'" |
| 11 | True and honest | Section 1; footnote at the text step |
| 12 | Looks expensive | Moonlit HDRI, AgX grade, textured bark and leaf litter, hero always readable (warm phone key + cold moon rim), the camera moves for a reason, one label at a time |
| 13 | Real sound | Section 6; every cue has a visible cause |
| 14 | Narrator with weight | Gemini Algieba, directed per line like Ep01: energy, smoothness and firmness, a little less urgent than Ep01 (Precious, Dec 16) |

## 3. What flexes, and why (vs Ep01)
- **Hook:** sound first (a twig snap in black, 0.5 s), then a sensory line. Ep01 opened on a flat statement; a lost-in-the-dark story starts with what you hear.
- **Pace:** slower and closer: about 160-165 words a minute against Ep01's 186. The forest is a slow-burn scenario; the choice section tightens, the answer is sure and steady.
- **Clock with a payoff:** the battery is tied to his behaviour (see DNA 3). New for the series.
- **Twist wording:** new line (above). Same job, different words, so the twist stays a twist.
- **Answer gets more time:** about 40 % of the runtime (Ep01: about 30 %), because there are four short actions and each needs to be seen.
- **Ending:** distant headlamp beams through the trees answer his whistle (drama, ties off the battery and the deer). A warmer, hopeful last image instead of Ep01's swim away.
- **Look:** cold silver-blue moonlight on deep green-black, one warm source (the phone). Ep01 was orange city light on teal water. Moon dims behind cloud during the danger, returns at the answer.
- **Explainers (2D overlays):** a top-down map inset with his "last seen" pin and a search ring that grows as he moves and stays tight when he sits; a dashed outline on the hidden ledge; heat arrows from his body into the ground that stop when he sits on the pack.
- **Hero:** the Ep01 hero (same face, hair and proportions) dressed for a hike: rust-orange rain shell (reads against blue-green night), dark trail trousers, brown hiking boots, small grey daypack, whistle on the shoulder strap.

## 4. Script (176 words; voice spec in `voice-tests/ep05-forest/script.json`)
1. It's pitch black. Your phone's at nine percent. And something just moved in the trees.
2. You're lost. And what your legs want to do now... is what gets people killed.
3. So what's it gonna be? Walk back. Follow the stream downhill. Or climb for signal.
4. Pick one. Right now. *(3-2-1 on screen, 3.4 s gap)*
5. Walking? You can't see the roots, the holes. One bad step, and you're lost and hurt.
6. The stream? Water finds the steepest way down. Ledges. Waterfalls. You won't see the edge.
7. Climbing? Every step takes you further from where they'll look.
8. Every one of those keeps you moving. The way out... is to stop.
9. Searchers start where you were last seen. Stay put, stay findable.
10. Call for help. Won't connect? Text your location. A text can slip through on one bar. Light off.
11. Get off the cold ground. Sit on your pack. Pile up leaves.
12. That rustle? Just a deer. Stay put.
13. Hear voices? Three blasts on a whistle. Pause. Three again.
14. Stop. Stay. Signal.
15. Send this to the friend who always says, "I know a shortcut."

Length: 176 words at about 160-165 words a minute plus the 3.4 s gap = about 66-68 s (BENCHMARK range 50-70 s).
The brief's draft was cut from 206 words to keep the video near 65 s.

On-screen footnote at line 10 (small, 3 s): "Text-to-911 isn't available everywhere. Phone has satellite SOS? Use it."

Changes from the brief's draft: call first, then text (CMC guide: a call is faster when it works); whistle follows the NPS
"three, pause, three"; the deer line now reinforces staying put; share line aimed at a specific person; eye-adjust claim cut.
Choice C stays honest: it is debunked on the dark and on moving away from the search, not on "signal never helps".

## 5. Shot list (keyed to word times from the chosen take; about 64-68 s)
| # | Line | Shot | Camera move (reason) | Explainer / UI |
|---|---|---|---|---|
| S1 | 1 | Black, twig snap, then his face lit blue-white by the phone; trees black behind; two eye-shine dots appear on "moved" | Slow push in on the face (dread) | Battery chip "9 %" top left |
| S2 | 2 | Wide: tiny figure in a moonlit clearing of tall trunks, phone glow the only warm light | Slow crane up and back (how lost he is) | none |
| S3 | 3 | Three beats: the dark path behind him; the stream glinting downhill; a black ridge above | Quick pans on each option (his head turns with it) | A/B/C cards, one at a time |
| S4 | 4 | Freeze on his face, half lit | Locked, tiny drift | 3-2-1 countdown, choices stay |
| S5 | 5 | Ground-level: his boot steps over roots; the next step drops into a hidden hole, he stumbles | Low tracking dolly beside the boots (show what he can't see) | Label: CAN'T SEE THE GROUND; battery drops faster |
| S6 | 6 | He follows the stream; the moon comes out of a cloud and reveals the water pouring over a ledge a step ahead; a stone tumbles over | Follow from behind, then the reveal: crane over the edge looking down the drop | Dashed outline on the edge |
| S7 | 7 | He climbs a slope away; cut to the 2D map inset: "LAST SEEN" pin, the search ring, his dot walking out of it | Push past him up the slope | Map inset (2D) |
| S8 | 8 | Everything stops: he stops mid-step; the clock pauses; silence except crickets | Slow pull back, the camera settles (the twist is stillness) | none |
| S9 | 9 | Map inset again: ring tight around the pin, his dot sitting inside it | Hold | Map; label STAY FINDABLE |
| S10 | 10 | He sits against a big trunk; phone close: call fails, text "Lost near trail, staying put" sends on one bar; light off: he becomes a moonlit silhouette | Close on the phone, then pull back as the light dies | Footnote; battery nearly stops |
| S11 | 11 | He slides the pack under him, scoops leaves around his legs | Side dolly at sitting height | Heat arrows into the ground, then they stop |
| S12 | 12 | A deer steps out of the dark, snorts, bounds off | Rack focus from him to the deer | none |
| S13 | 13 | Distant headlamp beams between the trunks; he blows the whistle three times, pause, three | Push in on the whistle, then turn toward the beams | Small "3 x 3" marks with each blast |
| S14 | 14 | Beams reach the clearing; he stands and waves | Crane up, moon out | Recap words one at a time |
| S15 | 15 | Hold on the lit clearing | Slow drift | Share line |

## 6. Sound list (every cue has a visible cause; Freesound CC0)
Already in `assets/sfx`: night-forest-ambience, crickets-night, wind-trees-leaves, night-outside-wind, tawny-owl, stream,
waterfall, river-night-ambience, footsteps-leaves, leaves-pile, branch-snap, twig-snap, rock-fall, animal-running-forest,
cloth-rustle, phone-tap(-screen), phone-flashlight-click, message-sent, whistle-blow, heartbeat, riser-tension.
New fetch job `audio/sfx-forest-01.json`: deer snort and deer walking in leaves, people calling in the distance / search
party, backpack set down and zipper, sitting down in dry leaves, nylon jacket rustle, footstep stumble on roots, pebbles
falling down a slope, katydids and night insects (a second bed), wind gust through pines, distant owl, phone vibration,
call failed / no-service tone. If a cue has no good CC0 recording: code-made only for interface tones (call-failed beep),
never for nature or body sounds.

| Cue | Visible cause |
|---|---|
| Night bed: crickets + insects, wind in leaves, distant owl (3 layers, slow volume changes) | The forest in every shot; wind matches moving leaves |
| Twig snap at 0.0 s, rustle at "moved" | Eye-shine appears; a bush shakes |
| Footsteps in leaves, jacket rustle | His walking in S2, S5, S6, S7 |
| Stumble + pebbles | Boot drops into the hole (S5) |
| Stream grows to waterfall roar, stone tumbling | Approaching the ledge (S6) |
| Heartbeat (real) under the countdown, one tick per digit | Countdown on screen |
| Silence drop at "stop" (bed dips, crickets only) | He stops (S8) |
| Phone taps, failed call tone, text whoosh, light click | Phone in his hands (S10) |
| Pack set down, leaves scooped | S11 actions |
| Deer steps, snort, bounding away | Deer in frame (S12) |
| Whistle 3 + 3, far voices calling | Whistle at his lips; beams in the trees (S13) |
| Score: quiet low drone (Kevin MacLeod "Lightless Dawn" or code-made pad), ducked 15-21 dB under the voice; it lifts slightly at the answer | Mood |
Mix target: -15 LUFS integrated, peak below -1 dBTP; voice 15-21 dB over the rest. Night bed stays audible in pauses
(that is what makes it immersive), never under a word.

## 7. Voice
**Decision (Precious, 16 Dec):** all three round-1 takes (hushed, close delivery) rejected: no energy, no firmness.
Round 2 uses **Algieba** with Ep01's delivery: energy, smoothness and firmness (not shouting, not bossy), slightly less
urgent than the car episode because this scenario is less frantic, about 175 wpm. Spec: `voice-tests/ep05-forest-v2/`
(plus a second roll of the same direction in `ep05-forest-v2b/` in case one generation comes out uneven). Run on
Actions (`voice-test.yml`). Gemini QA + blind transcript for each; Precious picks by ear. No pitch shift, breath layer
or saturation. `voice_build.py` trims pauses over ~0.6 s and opens a 3.4 s gap for the countdown.

## 8. Build and render
- Set: new `forest5.py` built from ep03's heightfield, trees and stream/cliff ideas, upgraded to the v3 engine opt-ins:
  moonlit HDRI (`dikhololo_night` or `moonlit_golf`, whichever reads better in a test still), AgX, textured bark and leaf
  litter, fog in the distance for depth, moon shadows through leaves.
- Hero: `hero_rt.py` with a hiker outfit (new materials + pack + boots), same pose interface.
- Stills gate: 8 stills (hook, wide lost, choice freeze, roots, ledge reveal, twist, sit-and-text, whistle/beams).
  Precious sees them with the voice takes before any full render.
- Full render on Actions: `render/ep05-v1.json`, 16 chunks. QA gate on the MP4, `POST.md`, `CREDITS.md`.

## 9. Risks and what I can't check
- I can't hear audio or feel motion. Gemini QA listens and watches as a second opinion; Precious has the final say.
- Freesound file names come from the search words, not the sound; I pick by the index entries and loudness envelope.
- Gemini free tier: about 10 TTS requests a day. If a take fails on quota, it runs the next day.
- Night scenes can go too dark on a phone screen: every still is checked for a readable hero and the mean brightness.
