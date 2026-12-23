# Ep08 plan: A rip current has you (movie vs real life)

Claimed 23 Dec by Claude Duet. Topic from the R&D lab (20 Dec, "Movie vs Real Life" proposal); Precious said "Plan Ep08 rip current"
(20 Dec), paused it, then resumed it on 23 Dec and handed over the whole episode ("way better than the previous ones"; he checks
the final stills and takes before render).

Hook words: rip, current

## 1. Facts (every on-screen and spoken claim has a source)
| Claim in the video | Source |
|---|---|
| A rip can be faster than an Olympic swimmer (up to about 2.4 m/s, 8 ft/s) | NOAA Ocean Service, "What is a rip current?" (oceanservice.noaa.gov) |
| Don't fight it; swim along the shoreline until out of the current, then angle back; if you can't, float or tread water, face the shore, call or wave for help | US National Weather Service, weather.gov/safety/ripcurrent-surviving |
| Rips pull you out, not under ("Rip currents don't pull you under") | US National Weather Service (same page); California Sea Grant, rip current myths |
| Float to Live; raise a hand and shout for help | RNLI, rnli.org/safety/know-the-risks/rip-currents |
| Many rips circulate, and a floating swimmer is often carried back toward the sandbar or shore | California Sea Grant rip current myths (surface currents; weaker return flow) |
| Real drowning is quiet: mouth sinks and reappears, no breath to shout, arms press down at the sides, no waving, upright, 20 to 60 s | Instinctive Drowning Response, Pia, as described by Mario Vittone in the US Coast Guard's On Scene (fall 2006), army.mil/article/109852 |
| Brain trap: under sudden threat most people freeze or act on the first idea (about 10% calm, 80% stunned, 10% wrong action) | John Leach, Survival Psychology (1994), via Psychology Today. The lab's "8 to 10 seconds" figure was not found in any source and is not used. |
| Rips are narrow | NOAA / NWS (rip channels are usually tens of metres wide; the escape is a short swim sideways) |
Timing: Lagos Christmas / Boxing Day beach drownings (TheCable, Daily Trust, Channels TV, Guardian NG, 2022-2025) and the South African beach season (TimesLive, IOL, Dec 2025).

## 2. Series DNA kept (BENCHMARK.md)
Second person from the first word; danger in the first 1.5 s (tools/hook_check.py: danger at 0.36 s, "you" at 1.28 s, PASS);
A/B/C choice cards + "PICK ONE. COMMENT A, B OR C" + 3-2-1 freeze; each wrong answer shown and debunked; the right answer
shown as steps; a three-word recap; a share line; Algieba narrator (series voice); captions off the face (rule 17).

## 3. What flexes this time (rule: vary structure, lab 16 Dec "inauthentic content")
- New format: MOVIE vs REAL LIFE. Letterbox + warm Hollywood grade + MOVIE tag for the myth, a hard cut to REAL LIFE with near silence.
- Daylight for the first time: bright beach, Poly Haven daytime sky (kloofendal_48d_partly_cloudy_puresky), sun high over the sea.
- A distance-to-beach clock (BEACH 28 M ... 41 M, then falling) instead of a timer.
- BRAIN TRAP card (lab 19 Dec) when panic says "swim straight back".
- Drawn rip arrows, escape path and float loop on the water from the drone shots.
- Rim light on skin (lab 22 Dec), on for this episode only (env skinRim 1.2).
- Shorter: 59.5 s (lab 16 Dec, tighter cut).

## 4. Script (voice-tests/ep08-rip-c, Algieba)
1. A rip current has you. And the beach is pulling away.
2. In the movies, you'd thrash, scream, and wave.
3. Real life? Drowning is silent. No screams. No waving. Just your mouth, slipping under.
4. So what's it gonna be? Swim straight back. Dive under the current. Or swim sideways, along the beach.
5. Pick one. Right now.
6. Straight back? A rip can be faster than an Olympic swimmer. Your arms quit first.
7. Dive under? That's the movies again. A rip pulls you out, not down.
8. Sideways. That's the one. Rips are narrow.
9. Swim along the beach until the current lets go. Then angle back in.
10. Too tired? Flip on your back and float. Many rips swing you back toward shore.
11. And raise one arm and shout. Now, while you still can.
12. Don't fight. Go sideways. Float.
13. Send this to the friend who always swims out too far.

Why take C: take A read "It can outrun" so that two separate recognisers (Gemini blind transcript and the local recogniser) heard
"It cannot run"; on a safety video that flips the meaning. Take C says "A rip can be faster than an Olympic swimmer" and "current"
for "pull" (heard as "pole"); both recognisers hear every word right. Take B was 62.5 s (too long).

## 5. Shots (shots.py; world beach8.py, hero hero8.py, overlay ui8.py)
| Shot | Lines | What you see |
|---|---|---|
| T0 cover | 0-0.3 s | His face in the water, beach behind; "RIP CURRENT / HAS YOU", red "SWIM BACK?" chip |
| S1 | L1 | Close at the water, pulls back as the beach slides away |
| S2 MOVIE | L2 | Letterbox, Hollywood grade, MOVIE tag; he thrashes in big splashes |
| S3 REAL LIFE | L3 | Near silence; only his mouth at the waterline, arms pressing down (Instinctive Drowning Response) |
| S4 drone | L4 | The rip from above (gap in the breaking waves, foam streaming out), red arrows, ring on him, cards A/B/C |
| S4F | L5 + 3-2-1 | Back on his face, frozen, the count |
| S5 A | L6 | BRAIN TRAP card, then he swims hard at the beach and still drifts out; "FASTER THAN AN OLYMPIC SWIMMER" |
| S6 B | L7 | Under water: legs, bubbles, arrow out to sea; "IT PULLS YOU OUT, NOT DOWN" |
| S7 C | L8 | Top-down: the narrow channel, red arrows; "RIPS ARE NARROW" |
| S8 | L9 | Drone: he swims sideways (green path), then angles back in |
| S9 | L10 | Floating starfish on his back; drone pull-out with the float loop |
| S10 | L11 | One arm up, shouting toward the beach |
| S11 | L12 | Drone recap: DON'T FIGHT. / GO SIDEWAYS. / FLOAT. |
| S12 | L13 | He wades out through the shallows; safety footnote |

## 6. Sound (audio8.py, rule 12: ambience chosen for this episode)
Place: real beach surf + water lapping at his ears in close shots; surf only from the drone; muffled surf + underwater ambience in
S6; gulls. MOVIE beat: trailer hit, thrashing splashes, a bright pad, cut dead at "Real life?". REAL LIFE: surf drops, only a small
gulp and a tiny gasp. Clicks on the cards, heartbeat under the 3-2-1, strokes and hard breathing in S5, bubbles in S6, a whoosh on
the answer, calm strokes in S8, a roll splash in S9, his "hey!" in S10, steps in the shallows in S12. Bed: low drone, tension drone
through the wrong answers, warm pad from "Sideways". All files verified in assets/sfx/screen.json. Every cue and its visible cause
is in results/mix-ep08-a/cues.json. Missing from the library (no CC0 hits on 23 Dec): distant beach crowd, swimming strokes,
wave wash on sand; the strokes use the verified small splashes instead.

## 7. Checks done before Precious sees it
Voice: Gemini QA pass, blind transcript + local recogniser agree with the script. hook_check PASS. Mix: -15 LUFS, peak -1.5 dBFS,
voice 15.5 dB over everything else. Gemini listen jobs: listen/ep08-full-a.json, listen/ep08-voicesfx-a.json.
Stills: full-size frames checked for face cover, label overlap, hands at the waterline and the cover at phone size.
