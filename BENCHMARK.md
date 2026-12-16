# The benchmark: Episode 1, "Your car just went off a bridge" (v3)

Posted on YouTube on 16 Dec 2026. Video: `videos/the-last-minute-ep01-car-off-a-bridge-v3.mp4` (64.3 s).
Code: `episodes/ep01v2/` (script, shots, models, UI, voice build, audio mix). Revision audit: `episodes/ep01v2/REVISION.md`.
Posting pack: `episodes/ep01v2/POST.md`. Voice take and its direction: `voice-tests/ep01-male/` (Gemini, Algieba).

Every new episode starts from this file. **It is a floor, not a mould.** Keep the DNA, adapt the shape to the
scenario, and push quality above it. Precious's words: he likes the script format and the visuals, and wants the DNA
to adapt to each kind of episode, script, visuals and voice delivery included, with room for creativity.

## 1. The DNA (keep in every episode)
These are why Episode 1 works. Drop one only with a written reason in the episode's PLAN.md.
1. **You are in it.** Second person, present tense, from the first word. The viewer is the character.
2. **Danger in the first line, no intro.** "Your car just went off a bridge." Frame 0 already shows the danger (it is the cover).
3. **A clock the viewer can feel.** A real on-screen timer tied to a true fact (the car floats about 30-120 s).
4. **The instinct is the trap.** The obvious move is wrong, and the script says so early ("your first move... is the one that kills you").
5. **The viewer commits.** A choice freeze with a 3-2-1 countdown on screen and a gap in the narration, so people pick and then comment.
6. **Every choice gets debunked, shown in 3D, with a reason.** No hand-waving: water pressure arrows, laminated glass layers.
7. **A twist that resets the viewer.** "All three are traps." Then the real answer, which nobody offered.
8. **The answer is shown, step by step, on the hero's body.** Seatbelt, window, out: each word has a visible action.
9. **A three-word recap** the viewer can repeat ("Seatbelt. Window. Out.").
10. **A share line aimed at a specific person** ("send this to the person who drives you home"). No channel end card.
11. **True and honest.** Every survival claim from a reliable source, written in PLAN.md; drama is kept separate from guidance; add a footnote where the advice has a catch (laminated side windows).
12. **Looks expensive.** HDRI light, AgX grade, reflections and texture; a clear hero who is always readable in frame; the camera moves for a reason on every shot; UI restrained and never over a face; one label at a time.
13. **Real sound.** Recorded Freesound CC0 effects with a visible cause for each; ambience bed; quiet score ducked under the voice (voice about 15-21 dB above everything else); -15 LUFS. No synth "pop" UI sounds.
14. **A narrator with weight.** Mature, controlled suspense, never calm, never cheerful, never a horror trailer. Gemini TTS, directed line by line. No pitch shift, breath layer or saturation, ever.

## 2. What flexes per episode (decide it in PLAN.md)
| Part | Episode 1 did | How it can change |
|---|---|---|
| Hook | One flat statement of fact | A sound first, a question, a sensory line ("It's pitch black..."), a countdown already running |
| Clock | 60 s until the car sinks | Battery percent, smoke height, air left, light left, distance to an edge. Must be true to the scenario |
| Choices | 3 options, all traps | 2-4 options; one right answer hidden among them; or "all wrong" again only when it is honest. Don't repeat the same twist every time or it stops being a twist |
| Structure | Hook > choices > debunk x3 > twist > steps > recap > share | Some episodes need the answer earlier and more time on the steps; slow-burn scenarios (lost, cold) can breathe more than fast ones (fire, water) |
| Length | 64 s | 50-70 s. Shorter is better if nothing is lost |
| Voice | Algieba, brisk (~185 wpm), controlled | Pick the voice and pace for the scenario: hushed and close for the forest, sharp and fast for fire. Test 2-3 Gemini voices on the real script; Precious picks |
| Look | Night city, river, bold colour, cartoon hero with big eyes | Keep the hero style and the premium grade; change the palette and light to the place (moonlight, firelight, snow glare) |
| Explainers | Pressure arrows, glass layers, glowing exit | Whatever makes the idea read in one look: a search circle growing, heat leaving the body, a cliff edge hidden by dark |
| Sound | River, city, splash, glass, window motor | The place's real soundscape; music mood to match |

## 3. The production recipe that made v3
1. Research and PLAN.md: facts with sources, the DNA checklist, what flexes and why, the shot list, the sound list.
2. Voice spec in `voice-tests/<id>/script.json` (persona, base style, a style direction per line). Run 2-3 Gemini voices
   (`studio/tts.py`, or push to Actions with `voice-test.yml`). Gemini QA (`studio/qa.py voice`) plus Precious's ear decide.
   Free tier is about 10 TTS requests a day: plan takes, don't spray them.
3. `voice_build.py`: word times from the real take (`studio/align.py`), long pauses trimmed, 3.4 s gap for the countdown.
   No other processing.
4. Build the set and hero, shots keyed to word times. If shots were authored on older times, use the time warp
   (`words_new.json` + `shots.anim_time`, see ep01v2).
5. Stills and contact sheets first. Show Precious stills and the voice take before any full render.
6. Sound: real Freesound files (fetch with `audio.yml`), cue list with a visible cause per cue, mix at -15 LUFS.
7. Full render on GitHub Actions (`render/<id>.json`, 16 chunks, about 15-25 min). Fix single chunks with `"reuse"` + `"only"`.
8. QA gate on the final MP4 (safe area, captions on the voice, contact sheet every 2 s), then POST.md (title, description,
   pinned comment, "altered or synthetic content: yes"). Say plainly what was not checked (sound by ear, motion feel).
9. Talk to Precious before posting. Never post or call it final without his OK.

## 4. Known weak spots to beat next time
- Water was spheres, not a fluid; swimming was a simple stroke. Fine, but the next water episode should look better.
- The cabin cutaway is a cinema cheat. Good, but say so in planning when you use one.
- Episode 3 (forest, Kokoro voice) and Episode 4 (house fire, darker realistic look, blocky character) were weaker than
  Episode 1. Don't go back to the dark, flat realism of Ep04 or the processed Kokoro voice of Ep03.
