# studio/: voice and QA workers

Claude directs; these workers do narrow jobs and report. Keys from environment variables only (never committed):
`GEMINI_API_KEY2` in Claude's sandbox, `GEMINI_API_KEY` on Actions or a laptop, `SPEECHIFY` for Speechify.

- `tts.py gemini|speechify SPEC OUTDIR [--voice V]`: one directed narrator take per voice. Gemini 3.8 Flash TTS gets a delivery style per line (`speech_metadata.style`), falling back to the 3.1 one-prompt format. Speechify (Simba 3.5) gets SSML rate, pitch and pauses per line: its current models ignore emotion tags. `tts.py speechify-voices OUT.json` lists voices ranked for a cinematic male narrator.
- `qa.py voice SPEC AUDIO`: Gemini listens: words heard per line, direction read aloud, emotion vs direction, glitches, lines to retake. `qa.py video VIDEO`: Gemini watches a 480p preview. `qa.py transcribe FILE`.
- `voice_test.py SPEC`: the engine shoot-out (all voices, QA on each, `report.md`). Runs on Actions when `voice-tests/<id>/script.json` is pushed (`.github/workflows/voice-test.yml`).
- `align.py`: word times from a local CPU recogniser (`setup_tools.sh` downloads it).

Measured limits (13 Dec 2026, from animation-studio): voice QA caught wrong words and read-aloud directions but missed a wrong emotion once; video QA missed a 0.5 s audio offset. Emotion verdicts are a second opinion; Precious has the final ear.
