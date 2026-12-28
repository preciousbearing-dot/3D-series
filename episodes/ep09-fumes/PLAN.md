# Ep09 plan: Generator fumes are filling your room (carbon monoxide)

Claimed 28 Dec 2026 by Claude Duet. Precious asked (28 Dec): "What do we post today? ... do your research ... tell me the
script ... show me some stills." Stop before the full render; he checks stills, then the voice and mixes (rule 10).

Hook words: generator, fumes

## 0. Why this topic today (rule 20: topic before polish)
- US: Winter Storm Arabella left 200,000+ homes without power over Christmas (weather.com live blog, 24 Dec 2026); BC and
  Washington outages 27 Dec. Generators come out in every outage, and CPSC counts nearly 100 US generator CO deaths a year.
- Nigeria: harmattan nights (windows shut against cold dust) and nightly generators. Six of one family died in Eleme,
  Rivers State (police: generator running in the parlour while they slept; Daily Trust / AllAfrica, 13 Jan 2026).
- The trap is a strong one: people think they'd smell it or wake up. CO has no smell, and people asleep can die first.
- Evergreen after the news fades: every outage, every winter, every harmattan.
- Runner-up: a firework that doesn't go off (New Year's Eve). Not picked: a new night set with fire FX in one day is a
  bigger build, and the window closes on 1 Jan.

## 1. Facts (every on-screen and spoken claim has a source)
| Claim in the video | Source |
|---|---|
| CO has no smell and no colour; kills without warning | CDC, Carbon Monoxide Poisoning Basics (cdc.gov/carbon-monoxide/about) |
| Symptoms: headache, dizziness, weakness, feeling sick, confusion; "flu-like" | CDC (same page); NHS, Carbon monoxide poisoning |
| People asleep (or drunk) can die before they feel symptoms | CDC (same page) |
| An open window or door is not enough ventilation | CPSC release 26-237, 30 Jan 2026 ("Opening doors or windows will not provide enough ventilation") |
| Get everyone out to fresh air first; switch the appliance off only if you can (on your way out); then get help; don't go back in | NHS ("stop using appliances you think might be making carbon monoxide... if you can", "go outside", "get medical advice... do not go back into the affected building"); CPSC 26-237 ("Get outside immediately, then call 911"); CDC |
| Shout for neighbours first, phone when no one is near | Precious's own experience (28 Dec): neighbours woke and switched the generator off; a call is the fallback. Nigeria's 112 is not yet live nationwide (Federal Ministry of Information, 8 Sep 2026), so the video says "call for help" with no number |
| Generators outside only, at least 20 feet (6 m) from the house; never indoors, never in a garage, even with the door open | CPSC 26-237; CDC (same page) |
| "Whole families die asleep" | Rivers State case above; CPSC/CDC on sleeping victims |
Footnote on screen at the end: fit a CO alarm; headache, dizzy or sick at night with a generator on: get everyone out, then medical help.
Honesty note on screen the first time the haze shows: "CO is shown in red. In real life you can't see it or smell it."

## 2. Series DNA kept (BENCHMARK.md)
Second person from the first word (hook_check: "Generator" at 0.35 s, "your" at about 1.3 s on estimated times; re-run on the take);
A/B/C cards + "PICK ONE. COMMENT A, B OR C" + 3-2-1 freeze; each wrong answer shown and debunked; the right answer as steps;
three-word recap; share line; Algieba narrator; captions off the face (rule 17, frame_check captions PASS, 506 moments).

## 3. What flexes this time
- First indoor, home-at-night story since Ep04, built with today's hero and look (Ep04's set re-dressed: warm walls, teal duvet,
  orange rug and curtains, pedestal fan, a mattress on the floor for the younger brother).
- The invisible danger is made visible: a red haze that pours in through the door gap and fills the room from the door to the
  bed, with the honesty note.
- New clock: "2:07 AM" pill plus a "CO IN THE ROOM" meter that rises through the story (dips a little when the window opens).
- A second character (younger brother, 0.84 scale, yellow T-shirt) so "wake everyone" is shown, not told.
- Outside set: a bungalow yard at night with a porch light; the generator's right place drawn as a 20 FT / 6 M arrow.
- Opening passes rule 16 by a wide margin (cover: mean .46, colour 102; first 3 s: mean .49, colour 79).

## 4. Script (episodes/ep09-fumes/script.json, take C, 159 words, Algieba, 64.8 s with the 3.4 s count)
Take C (28 Dec, Precious): his own survival story (five in a room, woke weak at 3 AM, thought it was overwork and wanted to sleep more; neighbours switched the generator off first). Brain trap is now "you're just tired"; line 8 adds switching it off on the way out; new line 9 is neighbours, then a call.
1. You're breathing generator fumes. And you can't smell a thing. (take B; take A's "Generator fumes are filling your room" put "your" at 1.76 s, rule 22)
2. Power's out, so the generator's running in the next room.
3. Two A.M. You wake up. Pounding headache. Dizzy. So weak.
4. Your brain says you're just tired. So: open the window and sleep it off. Take a painkiller and lie down. Or wake everyone and get out.
5. Pick one. Right now.
6. Open window? Not enough to clear a running generator's fumes.
7. Painkiller and bed? That's how whole families die asleep. Carbon monoxide has no smell, no colour. Asleep, you may never feel it.
8. Get out. That's the one. Wake everyone and get into fresh air. If the generator is on your way out, switch it off.
9. Then shout for your neighbours, or call for help. Don't go back in.
10. Generators go outside, at least twenty feet from the house. Never indoors. Never in a garage.
11. Wake up. Get out. Breathe.
12. Send this to someone who runs a generator at night.

## 5. Shots (shots.py; set set9.py, hero hero9.py, overlay ui9.py; stills v1 in /mnt/project-files/ep09-fumes/stills)
| Shot | Lines | What you see |
|---|---|---|
| T0 cover | 0-0.3 s | Sat up in bed, hand on his head, red haze behind; "GENERATOR FUMES / IN YOUR ROOM", red "YOU CAN'T SMELL IT" chip |
| S1 | L1 | From his sleeping face over the bed to the door, red haze pouring through the gap; honesty note |
| S2 | L2 | The next room: open-frame generator running on the tiles, exhaust drifting to the bedroom door, cable under the door |
| S3 | L3 | He wakes and sits up, hand to his head; "HEADACHE · DIZZY · SICK" |
| S4 | L4 | The room from above (ceiling off), brother on his mattress, haze from the door; BRAIN TRAP card, then cards A/B/C |
| S4F | L5 + 3-2-1 | His face, frozen, the count |
| S5 A | L6 | He opens the window; the haze barely thins; "NOT ENOUGH TO CLEAR IT" |
| S6 B | L7 | He lies back, eyes close, the haze thickens and the picture fades; "NO SMELL. NO COLOUR." |
| S7 C | L8 | He shakes his brother awake; "WAKE EVERYONE" |
| S7b | L8 end | The parlour on the way out: he switches the generator off (switch click, engine dies); "ON YOUR WAY OUT? / SWITCH IT OFF" |
| S8 | L9 | Both outside; he shouts for the neighbours, hand at his mouth; "SHOUT FOR NEIGHBOURS", "OR CALL FOR HELP", "DON'T GO BACK IN" |
| S9 | L9 | High wide of the yard: generator 6 m from the house, drawn arrow "20 FT · 6 M"; "NEVER INDOORS. NEVER IN A GARAGE." |
| S10 | L10 | Recap: WAKE UP. / GET OUT. / BREATHE. |
| S11 | L11 | Pull-out on the two of them; footnote |

## 6. Sound (audio9.py, mixes b; rule 12, bed chosen for this story)
Precious, 28 Dec: the generator is loud when the camera is outside or with it, and reduced inside because the walls block it.
Place: the generator's engine through the wall (muffled, louder in S2 and when the door is in shot), the pedestal fan, night
insects outside the window, cooler and wider outside (crickets, a dog far off). Bed: low drone that thickens with the CO meter,
cut thin in S6 as the picture fades; warm pad from "Get out". Cues: door creak, his groan on waking, cards clicks, heartbeat under
the 3-2-1 (with phone_layer, rule 24), window latch and swing, bed creak, brother's sleepy "hm?", feet on tiles, front door,
outside air (the drone drops out on the cut to the yard), phone dial tone in S8. Every file verified or cleared in screen.json.

## 7. Known weak spots in stills v1 (self-review, rule 14)
- S4 top-down: from above the sat-up hero reads oddly (legs under the duvet); a lower three-quarter angle may be better.
- S5: the open window pane is hard to read through the haze; needs a wider frame or less haze at the window.
- S2: the generator is a simple open-frame model (tank, cage, engine, panel, muffler); fine at phone size, plain up close.
- S1: the door gap is on the hinge side from this angle; the haze stream reads, the gap itself does not.
- The phone is not visible in S8 ("call for help" is carried by the chip).
- Stills are on estimated word times; after the take, re-check hook_check and re-render the stills on real times.
