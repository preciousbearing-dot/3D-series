# 3D-series: The Last Minute

60-second second-person survival Shorts for YouTube, rendered in 3D from code (no Blender).
This repo is the whole workspace: research, engine, episodes, sounds, voice tools, finished videos.

Start with `CLAUDE.md` (rules), `PRODUCTION.md` (board), `BENCHMARK.md` (the standard), then `HANDOFF.md` (how an episode is made), then the newest entry in `notes/working-notes.md`.

| Folder | What |
|---|---|
| `PRODUCTION.md` | Episode board and the sync rules between Claude app and Claude Duet |
| `BENCHMARK.md` | Episode 1 v3 (posted): the DNA to keep and what flexes per episode |
| `NICHE.md` | Niche research and the 30-episode idea list |
| `engine3d/` | The renderer (moderngl) and Kokoro voice helpers |
| `episodes/ep01..ep03` | Built episodes: script, voice, word times, shots, graphics, sound, render, QA |
| `videos/` | Finished MP4s (1080x1920) |
| `assets/` | The sound effects and music the series uses, with `CREDITS.md` |
| `studio/` | Voice and QA workers: `tts.py` (Gemini / Speechify voiceover), `qa.py` (Gemini listens and watches), `voice_test.py` (engine shoot-out), `align.py` (word times) |
| `voice-tests/` | Voice engine tests and their reports |
| `skills/` | `last-minute-3d` episode recipe, `thesis-video-studio` QA gate it follows |
| `fonts/` | Inter (SIL OFL 1.1) |

## Setup
Linux: `./setup.sh`. Windows/macOS: Python 3.11+, ffmpeg, `pip install -r requirements.txt`.
Keys come from environment variables only, never the repo: `GEMINI_API_KEY2` (Claude's sandbox) or `GEMINI_API_KEY` (Actions, laptop), and `SPEECHIFY`.

Quick check that the engine works: `python3 episodes/ep03/render.py work/test.mp4 300 302`.
