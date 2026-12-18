# ep07-powerline plan: A power line just fell on your car

Owner: Claude Duet (thread for task "Research and plan Episode 7"). Lane: fast lane. Benchmark: Episode 1 v3 (`BENCHMARK.md`). Started 2026-12-18.
Topic source (rule 20): fresh 15-topic study 2026-12-18 (YouTube search view counts). Why now: Christmas-week wind storm, US holiday travel, proven Shorts demand.

## 1. Facts, checked 2026-12-18
| Claim used | Where in the script | Source (read today) | Note |
|---|---|---|---|
| Stay in the vehicle | answer B | PG&E "what to do if a power line falls on your car"; ESA Ontario powerline safety, vehicles | both say stay inside |
| Call emergency services, then the utility | "Call emergency services" | PG&E | |
| Keep others back about 10 m | "wave people back at least ten metres" | ESA (10 m); PG&E (10 yards, a school bus length) | |
| Ground carries current in rings (step potential) | "Electricity spreads through the earth in rings" | ESA; ESFI downed power lines sheet | rings are the visual idea |
| Exit only for fire or smoke | "if the car catches fire" | PG&E; ESA | |
| Cross arms / hands close, jump clear, feet together, don't touch car and ground together | exit steps | PG&E (cross arms, feet together); ESA (elbows tucked, hands clasped) | |
| Shuffle with feet touching, heels not past toes | "shuffle away, feet touching" | PG&E; ESA | PG&E: at least 30 ft dry, 60 ft wet |
| Never go back | last line | PG&E | |

## 2. DNA checklist (BENCHMARK.md section 1)
Same hero as Ep01, bright opening frame, choice freeze A/B/C with 3-2-1 count, answer then reasons, captions off face (rule 17), cover in first 0.3 s (rule 16).

## 3. What flexes and why
New "invisible danger made visible" device: red-to-yellow rings pulsing out from the contact point. Daylight after the storm (not night) so the opening passes the brightness floor.

## 4. Script (about 140 words for 60 s with Algieba)
**Voiced (take A, Algieba, 155/156 words matched, 60.4 s):** A storm just snapped a power pole. The live line drops onto your car. Sparks. Your hand goes to the door. Stop. So what's it gonna be? Jump out and run. Stay inside and call for help. Or push the wire off. Pick one. Right now. Jump out? The ground around the car is live. Push the wire? The current goes straight through you. Stay inside. That's the one. The car is safer than the ground. Electricity spreads through the ground in rings. One step can bridge two voltages. So stay in. Don't touch metal. Call for help, and wave people back at least ten metres. But if the car catches fire, you have to go. Cross your arms. Jump clear, feet together. Don't touch the car and the ground together. Then shuffle away. Feet touching. Tiny steps. And never go back. Stay in. Call. Shuffle. Send this to the friend who drives through every storm.

## 5. Shot list (cut to take A; shots.py, overlay ui7.py, storm world storm7.py)
Precious, 18 Dec: the storm must look and sound like a real storm, with a few cars on the road, people who stop and want to help (car doors open, panicking, held back), a drone-height view and a police car with siren. Everything realistic and immersive.

| Shot | Time (s) | Line | What we see |
|---|---|---|---|
| T0 | 0-0.3 | cover | outside the open window: his face, line sparking on the door, title + LIVE WIRE chip |
| S1 | 0.3-4.9 | L1 | wide crane in the rain: a silver car hisses past, lightning, the pole goes over, the line drops on the car, the blue car behind brakes |
| S2 | 4.9-7.4 | L2 | outside his open window: hand goes to the door, pulls back on "Stop" |
| S2W | 7.4-13.6 | L3 | cards A/B/C over a wide from across the road: blue car driver jumps out and shouts, the white car ahead stops, neighbours run out |
| S2 | 13.6-18.8 | L4 | back on his face, cards + PICK ONE pill, 3-2-1 count |
| S3 | 18.8-21.3 | L5 | A. low on the road: red rings, the ground is live; people behind |
| S4 | 21.3-25.1 | L6 | C. close on the line at the door, arc flares on "through" |
| S5 | 25.1-29.2 | L7 | B. back on him, he settles, hands off the metal; CAR IS SAFER THAN THE GROUND |
| S6 | 29.2-34.1 | L8 | rings from above, two footprints bridge two rings |
| S7 | 34.1-37.3 | L9 | inside: phone up; STAY IN / DON'T TOUCH METAL / CALL FOR HELP steps |
| S7D | 37.3-39.7 | L9 | drone height: stopped cars, doors open, the crowd; a helper is waved back behind the 10 m ring |
| S8 | 39.7-42.6 | L10 | fire at the hood |
| S9 | 42.6-48.5 | L11 | arms crossed, door opens, he jumps clear, lands feet together |
| S10 | 48.5-53.7 | L12 | shuffle away, feet touching, tiny steps |
| S11-S12 | 53.7-61.6 | L13-14 | drone recap STAY IN. CALL. SHUFFLE.; police car arrives with its lights flashing; end note |
Lightning flashes at 0.84, 9.6, 25.0, 33.9, 40.85, 53.6 s (storm7.BOLTS), thunder follows each in the mix.

## 6. Sound list (ids from assets/sfx/screen.json)
367454 HV arcing (sparks, loop under shots 1-4); 164472 branch crack (pole snap); 718317 storm wind bed; 216134 interior rain (inside shots); 335748 door handle (shot 2, shot 7); 676385 / 520912 fire crackle (shots 6-8); 346695 / 504626 landing thud (jump); 93110 distant siren (tail); 164648 heartbeat (choice freeze). Bed chosen per episode: wind + light rain. **Built (audio7.py, mix pass B, Gemini pass on both mixes):** results/mix-ep07-b; storm 18 dB, bed 19 dB, sfx 19 dB under the voice; cue sheet results/mix-ep07-b/cues.json.

## 7. Cover frame plan (rule 16)
T0: face from outside the open window, eyes wide, sparks on the door below. Title "POWER LINE / ON YOUR CAR" top, "LIVE WIRE" chip lower third. Checked at 180 px (cover_180.png passes look).
