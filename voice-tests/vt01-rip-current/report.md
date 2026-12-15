# Voice test: Caught in a rip current (voice test, also the draft for a future episode)

Gemini QA listened to each take (a second opinion: Claude cannot hear). Precious makes the call by ear.

Length, words per minute and silence are measured locally. Word match compares a blind transcript (Gemini was not given the script) with the script.

| Take | Model | Length | Words/min | Silence | Word match | QA verdict | Lines to retake | Emotion off on lines | QA summary |
|---|---|---|---|---|---|---|---|---|---|
| gemini-Algenib.wav | gemini-3.8-flash-tts | 84.6 s | 111 | 29.6 s | n/a | pass | [] | [] | The narrator delivered a perfect performance that adhered strictly to the script and emotional directions. The audio quality is clean with no technical issues. |
| gemini-Charon.wav | gemini-3.8-flash-tts | 79.0 s | 118 | 31.6 s | n/a | pass | [] | [] | The narrator followed the script perfectly and captured the cinematic, intense tone required for the thriller-style short. All emotional directions were executed accurately with no technical glitches. |
| gemini-Orus.wav | gemini-3.8-flash-tts | 82.9 s | 113 | 26.2 s | n/a | pass | [] | [] | The narrator provided a flawless reading that perfectly captured the cinematic thriller tone requested. Every line matched the script verbatim with excellent emotional adherence. |
| speechify-alec.wav | simba-3.5 | 38.7 s | 242 | 11.0 s | n/a | pass | [] | [] | The narrator delivered a perfect performance that matched the script and emotional directions exactly. The pacing and cinematic thriller tone were consistent throughout the recording. |
| speechify-alejandro.wav | simba-3.5 | 36.2 s | 258 | 11.0 s | n/a | pass | [] | [] | The narrator delivered a perfect performance that matches the script and the cinematic thriller tone requested. All lines are accurate and the pacing is excellent. |
| speechify-alessio-agent.wav | simba-3.5 | 35.4 s | 265 | 12.7 s | n/a | pass | [] | [] | The narrator provided a flawless performance that adhered strictly to the script and emotional cues. The cinematic intensity and pacing were perfectly executed for the thriller-style format. |

Round 1 notes (Claude): Speechify takes play at about 1.9x speed because Speechify reads "90%" as +90% (fixed in round 2). Gemini takes run 79-85 s, too slow for a 60 s Short (pace tightened in round 2). Gemini's "perfect" verdicts here are not trustworthy: it echoed script text (such as "<breath>") it cannot have heard; round 2 adds a blind transcript.
