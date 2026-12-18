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

## 5. Shot list (times approximate until the voice take)
| # | Time | Line | Shot | In scene7.py |
|---|---|---|---|---|
| T0 | 0.0-0.3 | (cover) | outside the open window: his face, line sparking on the door | T0 |
| 1 | 0-3 | storm snaps a pole | wide crane: pole leans, line drops on the car | S1 |
| 2 | 3-6 | sparks, hand to the door | inside from passenger seat, hand reaches for the handle | S2 |
| 3 | 6-14 | choices A/B/C + count | freeze on S2 with choice cards | S2 + overlay |
| 4 | 14-22 | B, car safer than ground, rings | low ground shot, rings pulse out under the car | S3 |
| 5 | 22-30 | stay in, call, wave people back | inside, phone up; bystander held back (to build) | new |
| 6 | 30-36 | if it catches fire | flames at the hood | S4 framing on fire |
| 7 | 36-44 | open, cross arms, jump feet together | door opens, jump (to build) | new |
| 8 | 44-54 | shuffle away | shuffle through the rings | S4 |
| 9 | 54-60 | never go back | wide, he is clear, line still sparking | S1 variant |

## 6. Sound list (ids from assets/sfx/screen.json)
367454 HV arcing (sparks, loop under shots 1-4); 164472 branch crack (pole snap); 718317 storm wind bed; 216134 interior rain (inside shots); 335748 door handle (shot 2, shot 7); 676385 / 520912 fire crackle (shots 6-8); 346695 / 504626 landing thud (jump); 93110 distant siren (tail); 164648 heartbeat (choice freeze). Bed chosen per episode: wind + light rain. **Built (audio7.py, mix pass B, Gemini pass on both mixes):** results/mix-ep07-b; storm 18 dB, bed 19 dB, sfx 19 dB under the voice; cue sheet results/mix-ep07-b/cues.json.

## 7. Cover frame plan (rule 16)
T0: face from outside the open window, eyes wide, sparks on the door below. Title "POWER LINE / ON YOUR CAR" top, "LIVE WIRE" chip lower third. Checked at 180 px (cover_180.png passes look).
