# Episode 1 revision: audit and correction report

Audited: `videos/the-last-minute-ep01-car-off-a-bridge-v2.mp4` (59.6 s), every 0.5 s, plus the code in `episodes/ep01v2/`.
Timecodes below are in that video. The revised video is longer (about 67 s) because of the new narrator and the 3-second countdown; every action stays locked to its word.

## Main problems found
1. The driver is cut off at the waist in every cabin shot. In the code, the car's lower body was one solid block with the cabin floor at seat height, so the legs disappeared inside the car.
2. The cabin is empty. There is no carpet, pedals, console, gear lever, door trim, vents or mirror, and no water ever enters the cabin before the escape.
3. The 3-second countdown at the A/B/C choice (your rule) is missing. The freeze lasts 1.6 s.
4. Text is stacked and sits over faces: timer subtitle, CALLING 911, NO ONE ARRIVES, red X on the face, the 1-TONNE pill, POWER WINDOWS and NO POWER pills, and the laminated card over the face.
5. Synthetic "pop" UI sounds and code-made effects (splash, glass, door) are used instead of real recordings.
6. The voice is a light, quick AI voice (Kokoro). It does not match the brief: mature, low, controlled suspense.
7. Logic and safety: the advice to "hit the side glass" says nothing about laminated side windows, which escape tools cannot break (AAA 2019 tests). The "1 tonne on the door" label overstates the number for the shown water depth.
8. Weak shots: the pressure shot (0:23-0:26) is an unreadable red smear, a black cone "tree line" hangs on the horizon, the underwater wheel fills the frame, and the swim ending keeps the hero tiny in a field of glitter while the car never sinks.

## Timecoded corrections
| Time | Problem | Why it hurts | Correction | Result |
|---|---|---|---|---|
| 0:02-0:03 | Splash drops read as white confetti high over the skyline | Looks like a particle bug, not water | Fewer, smaller and more transparent drops; real splash recordings layered with a low impact | A believable impact |
| 0:02-0:07 | "BEFORE THE CAR SINKS" label under the timer | Two texts compete at the hook | Removed; the narration says it | Clean hook |
| 0:05-0:07 | Hero has the same wide-eyed face through the whole shot | Static acting | Kept the brow, eyes and mouth progression; the new cabin shots add body acting | More life |
| 0:07-0:10 | Driver cut at the waist; giant straight sleeve; phone barely visible; two labels and a red X on his face | The key action is unreadable | Cabin rebuilt with a real floor and footwell, seats and the whole seated driver. New passenger-side cutaway: phone to his ear, elbow bent, feet on the pedals, first water on the carpet. One label at a time, at the top | You see him, the car and the phone |
| 0:11-0:18 | Black cone "trees" silhouetted on the horizon | Looks like a bug | Removed; the HDRI keeps the real tree line | Clean background |
| 0:16-0:18 | No countdown; freeze only 1.6 s | Breaks your A/B/C rule; no time to choose | 3-2-1 countdown with a tick per digit and a heartbeat; the narration leaves a 3.4 s gap | The viewer actually picks |
| 0:19-0:22 | Door opens but no water enters the cabin | The narration says "the river pours in" | Cabin water now rises fast when the door opens, with real rushing-water and gurgle sounds | Visual matches the words |
| 0:22-0:26 | Pressure shot is an unreadable top view of red metal under glittering water; "1 TONNE" pill stacked on "WATER PRESSURE" | Can't see the door or the idea | Camera goes under the waterline, side-on to the closed door; 2D arrows press on it; one label: WATER PRESSURE HOLDS IT SHUT | The idea reads in one look |
| 0:26-0:31 | Laminated card and red X cover the driver's face | Covers the action and the character | Card moved above the windshield; X replaced by one label: CRACKS, BUT WON'T BREAK THROUGH | Face and fist strike visible |
| 0:32-0:36 | Underwater: hubcap fills the lower frame | Hides the car and driver | Camera pulled back and higher | The sinking car reads as a whole |
| 0:36-0:38 | Card strikes use a synth "hit" | Cheap game feel | Real swish and low hit | Restrained, cinematic |
| 0:38-0:43 | Fine; outline drawn in 2D | | Kept | |
| 0:43-0:52 | Exterior through the window: legs hidden, seatbelt barely visible, stacked pills (POWER WINDOWS, NO POWER?) | Actions not readable; clutter | Passenger-side cutaway: whole body, visible belt and buckle, window lowering behind him, water at his shins. Pills removed. Footnote added: escape tools only break tempered glass; check your side windows | Every instruction is shown, and the safety point is honest |
| 0:52-0:53 | Climb-out pose odd | Reads as a doll flipping | Kept the head-first dive, then the swim | Cleaner exit |
| 0:53-0:59 | Swimmer tiny at frame edge; the car just floats; glittering water fills the frame | Weak payoff | Camera low in front of the swimmer, close; the car sinks out of sight behind him; real splash, gasp and swim sounds | A memorable final image |
| Whole video | Kokoro voice | Too light for the brief | Gemini takes, mature and low with controlled intensity (Gacrux recommended; 5 takes for you to choose). Pauses trimmed, no pitch or effects processing | Serious, immersive narration |
| Whole video | Synth pops, synth splash, door and glass | Sounds made-by-AI | 50+ real Freesound CC0 recordings: river and city ambience, splash, door, rushing water, underwater bed, glass, belt, window motor, gasp, swimming. The score stays quiet under the voice (voice 21 dB above everything else) | Real, restrained sound |

## Story and logic check (sources)
- Car floats roughly 30 seconds to 2 minutes; act in the first minute: Seatbelts, Windows, Out (Prof. Gordon Giesbrecht, University of Manitoba; Manitoba Public Insurance driver's handbook).
- Opening the door lets water in and, once water presses on it, it is very hard to open. Kept as drama plus fact.
- Windshields are laminated and escape tools cannot break them. AAA (2019) found tools also fail on laminated side windows, so a footnote now says so.
- Power windows often keep working for a short time after entering water. Kept.
- Dramatic, not instruction: the 60-second clock, the "weight of a small car" line, and "You made it out".

## Remaining limitations
- Claude cannot hear: voice and sound choices were measured (pitch, levels, timing) and checked by Gemini, but you have the final ear.
- Freesound files are the free preview quality (MP3); fine for Shorts.
- Water drops are spheres, not a fluid simulation; there is no real swim physics.
- The cabin cutaway removes the passenger side of the car. It is a deliberate cinema cheat, like a cutaway diagram.

## v3 (Dec 15 late)
Narrator Algieba (Gemini, male). Round-2 visual fixes in. 64.26 s, -15.0 LUFS integrated. Final QA: contact sheet every 2 s checked for captions, countdown, framing; audio checked by measures only (Claude cannot hear it).
