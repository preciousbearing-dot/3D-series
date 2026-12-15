# Voice test: Episode 1 remake: mature female narrator takes (Gemini)

Gemini QA listened to each take (a second opinion: Claude cannot hear). Precious makes the call by ear.

Length, words per minute and silence are measured locally. Word match compares a blind transcript (Gemini was not given the script) with the script.

| Take | Model | Length | Words/min | Silence | Word match | QA verdict | Lines to retake | Emotion off on lines | QA summary |
|---|---|---|---|---|---|---|---|---|---|
| gemini-Gacrux.wav | gemini-3.8-flash-tts | 62.7 s | 179 | 14.8 s | 92% | pass | [] | [] | The narrator followed the script exactly and adhered to all emotional cues. The pacing and delivery were excellent for a survival-themed short. |
| gemini-Kore.wav | gemini-3.8-flash-tts | 63.0 s | 178 | 16.1 s | 93% | fail | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13] | [] | The narrator delivers a word-perfect performance that captures every emotional beat and direction with high precision. However, the narrator is female, which contradicts the director's note specifying a male narrator. |
| gemini-Sulafat.wav | gemini-3.8-flash-tts | 63.6 s | 176 | 15.8 s | 93% | pass | [] | [] | The narrator followed the script and emotional directions perfectly. The recording is clean with no technical issues. |
