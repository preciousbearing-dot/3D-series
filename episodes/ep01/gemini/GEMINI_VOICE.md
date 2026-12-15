# Gemini voiceover for "Your car just went off a bridge"

One request, the whole script, so the take has one consistent voice.

- Voice: Leda (same as the Thesis pipeline), or Charon for a deeper, tenser read
- Model: the Gemini TTS model Vocara uses (gemini-3.8-flash-tts). Override with GEMINI_TTS_MODEL.
- Key: read from the GEMINI_API_KEY environment variable only. Never commit it.

## Director note (sent as the first line of the prompt)
Read this like a calm survival instructor talking straight to one person whose car has just gone into a river.
Urgent but never shouting. Short, clipped sentences. Land "Don't." hard. After "Pick one. Right now." leave
about one and a half seconds of silence. Speed up slightly from "Seatbelt off" to "swim". The recap
"Seatbelt. Window. Out." is slow and deliberate, one beat per word. End warm on "drives you home".

## Script (pauses in brackets)
Your car just went off a bridge. [short pause]
You've got about sixty seconds before it sinks. And your first move... is the one that kills you.
You grab your phone. Don't. No rescue reaches you in a minute.
So what's it gonna be? Open the door. Smash the windshield. Or wait for the car to fill up.
Pick one. Right now. [pause 1.5s]
The door? Open it, and the river pours in and you sink faster. Wait, and the water pins it shut with the weight of a small car.
The windshield? It's laminated. Glass glued to plastic. You can crack it, but you won't get through it.
And waiting? The car can take up to two minutes to fill. In the dark. Underwater.
All three are traps.
Your way out is the window right next to you. And it only works now, while the water is still below it.
Seatbelt off. Window down. Electric windows often keep working for a short time. No power? Hit the side glass with a window breaker. Then out, and swim.
Seatbelt. Window. Out.
Now send this to the person who drives you home.

## Swapping it in
1. `GEMINI_API_KEY=... python3 gemini_voice.py` writes `voice_gemini.wav` (24 kHz).
2. Get word times for it (Whisper alignment on the Actions render farm, as in the Thesis pipeline) and save as `words.json`
   in the same shape: {"words":[{"w","s","e","line"}], "lines":[{"id","s","e"}], "dur"}.
3. Every shot, caption and sound cue is keyed to word times, so `python3 audio.py` then `python3 render.py` rebuilds the
   whole video to the new voice. Shot start times in shots.TIMELINE sit on line starts; nudge them if a line moves more than 0.3 s.
