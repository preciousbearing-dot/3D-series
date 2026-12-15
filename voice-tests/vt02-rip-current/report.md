# Voice test: Caught in a rip current, round 2 (Speechify speed fixed, Gemini pace tightened)

Gemini QA listened to each take (a second opinion: Claude cannot hear). Precious makes the call by ear.

Length, words per minute and silence are measured locally. Word match compares a blind transcript (Gemini was not given the script) with the script.

| Take | Model | Length | Words/min | Silence | Word match | QA verdict | Lines to retake | Emotion off on lines | QA summary |
|---|---|---|---|---|---|---|---|---|---|
| gemini-Algenib.wav | gemini-3.8-flash-tts | 67.8 s | 138 | 24.8 s | 99% | pass | [] | [] | The narrator delivered a perfect performance that adhered strictly to the script and stage directions. The cinematic intensity was maintained throughout without any technical glitches. |
| gemini-Charon.wav | gemini-3.8-flash-tts | 62.2 s | 150 | 19.1 s | 99% | pass | [] | [] | The narrator provided a flawless, cinematic performance that adhered strictly to the script and emotional directions. The audio quality is excellent with no audible glitches. |
| gemini-Orus.wav | gemini-3.8-flash-tts | 62.6 s | 149 | 17.0 s | 99% | fail | [6] | [] | The narrator delivers a powerful, cinematic performance that perfectly captures the thriller tone. However, there is a word error in line 6 where 'Take' was spoken instead of 'Pick'. |
| speechify-dominic.wav | simba-3.5 | 70.2 s | 133 | 21.3 s | 99% | pass | [] | [] | The narrator followed the script and stage directions perfectly. The performance is cinematic and maintains the thriller-trailer tone throughout. |
| speechify-dorian.wav | simba-3.5 | 63.9 s | 146 | 20.1 s | 99% | pass | [] | [] | The narrator delivered a flawless performance that perfectly captured the cinematic and intense tone required. All lines were read accurately with the correct emotional beats and no technical issues. |
| speechify-hugh_32.wav | simba-3.5 | 68.0 s | 138 | 19.7 s | 99% | pass | [] | [] | The narrator delivered a perfect performance that matched the script and all stage directions. The cinematic, thriller-like tone was maintained throughout with no technical glitches. |
