# Ep05 brief: Lost in the forest at night (new production)

Status: brief ready, production not started. Owner: Claude Duet (see `PRODUCTION.md`).
Benchmark to beat: Episode 1 v3 (`BENCHMARK.md`). Read that first.

## Why this is a new production, not a fix
`episodes/ep03` already tells this story, but it was made before the benchmark: processed Kokoro voice that Precious said
"is killing the vibe", older look, older script shape. Reuse what helps (`ep03/forest.py` trees and ground, `ep03/hiker.py`
ideas, the sound list in `ep03/sound-cues.json`), but build it to the Ep01 v3 standard: HDRI moonlight, AgX grade,
Ep01-style hero (`episodes/ep01v2/hero_rt.py`) dressed as a hiker, Gemini narrator, real Freesound sound, Actions render.

## Facts to build on (check each again and cite it in PLAN.md)
| Claim | Use in the script | Source to cite |
|---|---|---|
| When lost, stop and stay where you are; S.T.O.P. = Stop, Think, Observe, Plan | The answer | US Forest Service "If you get lost" (fs.usda.gov/visit/know-before-you-go/if-you-get-lost); Texas Parks & Wildlife hunter education "When you are lost" |
| Searchers start from your last known point; moving makes the search area bigger and you harder to find | Why stopping works (show the circle growing) | USFS page above; Robert Koester, *Lost Person Behavior* (dbS Productions) |
| Walking at night means falls and injuries you can't see coming | Debunk "keep walking" | NPS Outdoor Emergency Plan (nps.gov/subjects/healthandsafety) |
| Lost people often follow drainages; streams lead to steep ground, cliffs, waterfalls and thick brush | Debunk "follow the stream" (at night especially). Be honest: it's the night and the drops that make it a trap | Koester; NPS Yosemite SAR blog posts on hikers leaving trails |
| Three blasts on a whistle = distress signal | Signal step | NPS Outdoor Emergency Plan; AMC "How to get found if you're lost in the woods" (outdoors.org) |
| Eyes take about 20-30 minutes to fully adapt to the dark | "Kill the light" step, and save the battery | Any physiology reference on dark adaptation (rods) |
| A text needs less signal than a call and keeps retrying; text-to-911 is NOT available everywhere | "Text someone your location." Footnote: text-to-911 isn't everywhere; satellite SOS if your phone has it | Colorado Mountain Club 911 smartphone guide (cmc.org); carrier pages. Don't claim text-to-911 works everywhere |
| The ground pulls heat from your body fast (conduction); sit on your pack, pile leaves | Shelter step | NPS / hunter-education survival pages |

Drama, not guidance (keep separate, as Ep01 did): the 9 % battery clock, "something moved in the trees" (pay it off as a deer).

## How the DNA adapts here (proposal; the owner may improve it in PLAN.md)
- **Hook:** sensory, not a flat statement: "It's pitch black. Your phone's at nine percent. And something just moved in the trees." Frame 0: hero's face lit by the phone, black trees, two eyes in the dark.
- **Clock:** the phone battery, ticking down on screen (and moonlight fading behind clouds). Same job as Ep01's timer, different object.
- **Choices (all are ways of moving):** A) keep walking back the way you think you came, B) follow the stream downhill, C) climb higher to find signal.
- **Twist:** not "all three are traps" again (it would stop being a twist). Here: *"Every one of those has you moving. The way out... is to stop."* Same reset, new words.
- **Answer shown on the hero:** stop and sit, light off, text location, off the cold ground (pack and leaves), whistle three times.
- **Recap:** "Stop. Stay. Signal."
- **Share:** "Send this to someone who hikes." (or to the friend who always says "I know a shortcut").
- **Pace and voice:** slower and closer than Ep01. Hushed and intimate in the dark, tightening at the choice, warm and certain at the answer. Not a horror trailer. Test Algieba (continuity with Ep01) and 1-2 other Gemini voices (e.g. Charon, Enceladus) on the real script; Precious picks.
- **Explainers (2D overlays, not 3D objects):** search circle growing with every step; a hidden cliff edge revealed by a moon flash; heat arrows from the body into the ground; a 20-minute eye-adjust meter.

## Starting script draft (about 165 words; rewrite freely, keep it true)
1. It's pitch black. Your phone's at nine percent. And something just moved in the trees.
2. You're lost. And the thing your legs want to do right now... is the thing that gets people killed out here.
3. So what's it gonna be? Keep walking back the way you came. Follow the stream downhill. Or climb higher for signal.
4. Pick one. Right now.  *(3-2-1 countdown, 3.4 s gap)*
5. Walking? You can't see the roots, the holes, the drop. One bad step and you're lost and hurt.
6. The stream? Water takes the steepest way down. Cliffs. Waterfalls. And you won't see the edge.
7. Climbing? Every step takes you further from where anyone will look.
8. Every one of those has you moving. The way out... is to stop.
9. Searchers start where you were last seen. Stay put, and you stay findable.
10. Kill the light. Save the battery. Text someone your location: a text can slip through where a call won't.
11. Get off the cold ground. Sit on your pack. Pile up leaves.
12. That sound? A deer. More scared of you than you are of it.
13. Hear voices? Three blasts on a whistle. Three means help.
14. Stop. Stay. Signal.
15. Send this to someone who hikes.

## Assets already in the repo
- HDRI: `assets/3d/polyhaven/dikhololo_night`, `moonlit_golf` (prep with `tools/hdri_prep.py`).
- Sound: `night-forest-ambience`, `crickets-night`, `night-outside-wind` x3, `footsteps-leaves`, `leaves-pile` x2, `branch-snap` x2,
  `animal-running-forest`, `phone-flashlight-click`, `phone-tap`, `message-sent`, `heartbeat` x4, `heavy-breathing-scared`,
  `river-night-ambience`, `riser-tension` x2. Missing, fetch with `audio.yml`: owl, distant stream/waterfall, whistle blasts,
  deer snort/steps, distant searchers calling, rocks falling over an edge.
- Music: `assets/music/unseen-horrors.mp3`, `lightless-dawn.mp3` (Kevin MacLeod, CC BY 4.0: credit in the description), or code-made score (no credit).

## Gate before the full render
Precious hears the voice takes and sees 6-8 stills (hook, choice freeze, stream/cliff, twist, stop-and-sit, whistle) before
anything is rendered in full.
