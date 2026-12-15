# The Last Minute (3D series): handoff

Read this first in a new session. It covers how an episode is made from start to finish, what Precious said about episode 1, and what went wrong with the voice in episodes 2 and 3.

## What is in this folder
- `NICHE.md`: the niche research (why 60-second second-person survival Shorts, platform order YouTube > TikTok > Facebook/Instagram, hook psychology) and "Next 30 episodes", the full list of 30 ideas.
- `ENGINE.md`: what the code-only 3D engine does and its basic commands.
- `studio/`: Gemini and Speechify voiceover (`tts.py`), Gemini listener/watcher (`qa.py`), voice engine shoot-out (`voice_test.py`).
- `engine3d/`: the renderer. `gl.py` is current (moderngl over EGL, shadows, point/spot lights, fog, depth of field, motion blur, bloom, grade, grain, instancing). `gl_v1.py` is the renderer as it stood after episode 1 and `gl_v2_backup.py` as it stood after episode 2, kept in case an older episode needs them. `geo.py` meshes, `mathx.py` maths, `voice_kokoro.py` and `align_kokoro.py` voice and word times.
- `episodes/ep01` car off a bridge, `ep02` earthquake 40 floors up, `ep03` lost in the forest at night. Each has the script (`script.json`), the voice (`voice.wav`), word times (`words.json`), shots, graphics, sound mix, render and QA code, sound cue list and contact sheets. `ep02/voice-tests/` holds the 12 Kokoro male voices compared before choosing Fenrir. `ep01/gemini/` holds the Gemini voice script (key read from the `GEMINI_API_KEY` environment variable only). `ep03/el_script.txt` is the tagged script sent to ElevenLabs.
- `videos/`: the three finished MP4s (1080x1920).
- `fonts/`: the Inter fonts the graphics use, with their licence (SIL Open Font License 1.1, free to redistribute).
- `skills/`: `last-minute-3d` (the episode recipe) and `thesis-video-studio` (the earlier channel skill whose QA gate this series follows).
- `notes/working-notes.md`: the session notes, episode by episode.
- `tools/`: a speed benchmark and the voice test script.

Sound effects (Freesound CC0) and music (Kevin MacLeod, CC BY 4.0) are in `assets/`, listed in `assets/CREDITS.md`. Each episode's `CREDITS.md` names exactly which ones it used. The two music credits must go in the video description.

## Setup
Moved from animation-studio (branch series-3d) into this repo on 15 Dec 2026. Paths are now relative:
scripts find the repo root themselves, rebuildable output goes to `work/`, Kokoro files to `models/kokoro/`.
- Linux (sandbox, Actions): `./setup.sh`. Windows/macOS: Python 3.11+, ffmpeg, `pip install -r requirements.txt`.
- Kokoro model files (only for Kokoro voices): `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx GitHub releases (thewh1teagle/kokoro-onnx, model-files-v1.0) into `models/kokoro/`.
- Episode 3 imports ep02's `models.py`; its scripts already put both folders on the path.
- Sound effects and music now live in this repo under `assets/` (only the files the series uses; `assets/sfx/index.json` maps Freesound ids to files).

## How to build an episode, start to finish
1. **Pick the idea** from `NICHE.md` "Next 30 episodes". Check every survival fact against a reliable source and note it.
2. **Script** (`script.json`): second person, 55-60 s. Hook in the first line, a real on-screen clock, a choice freeze (A, B or C, comment your answer), the obvious move is the trap, the real answer shown in 3D, a three-word recap, a share line. No channel end card.
3. **Voice**: make `voice.wav` (Kokoro: `engine3d/voice_kokoro.py`, or ep03's `voice.py` for per-line direction; Gemini: `ep01/gemini/`; ElevenLabs: see the voice section). Listen before building anything else.
4. **Word times**: align captions to the real audio (`align_kokoro.py`, or speech-to-text word times for any other voice). Never use estimated times.
5. **Set and character**: models in `models.py` (ep02's office and people; ep03 adds `forest.py` and `hiker.py`), textures in `tex.py`.
6. **Shots** (`shots.py`): 8 to 12 shots keyed to word times with `wt('word')`. The camera always moves for a reason; a visual event on each key word; a colour mood for each part.
7. **Graphics** (`ui.py` / `ui3.py`): captions, clock, choice cards, labels. Every box is clamped to the safe area and logged.
8. **Contact sheets** (`sheet.py`): every second and every shot start and end. Read them, fix framing, repeat. The story must read with the sound off.
9. **Sound** (`audio.py` / `audio3.py`): write the cue list first; every sound has a visible cause written beside it. Music quiet and ducked, voice about 15-20 dB over everything else, loudness -15 LUFS.
10. **Render** (`render.py`): two halves by frame range in parallel (about 1.5 hours for ep03 on 4 CPU cores; minutes on a real GPU).
11. **Join and mux**: concat the halves, add the mix, encode at crf 22 (no tune) to land near 25-28 MB.
12. **QA** (`qa.py` on the final muxed file): 0 safe-area fails, nothing over captions, caption starts within 0.12 s of the voice. Then `fsheet.py` contact sheets straight from the final MP4.
13. **Deliver** with the credits, and say plainly what was not checked (the sound by ear and how the motion feels).

## What Precious said about episode 1
His words after watching it: "Wow, this is very impressive. You did well, you did well, but it can be way more interesting."
In the same message he asked for better visuals, camera moves, 3D characters, environment, physics and water, textures, shading and colour grading, and real sound effects and music. Before episode 2 he asked for a male narrator instead of the female one, one that pushes the experience further "like the Zach D films".

## What went wrong with the voice in episodes 2 and 3
- **Episode 1**: Kokoro female voice (`af_heart`), because the Gemini key was not reachable in the build environment.
- **Episode 2**: Kokoro male voice Fenrir (`am_fenrir`, speed 1.14), chosen from 12 male voices in `ep02/voice-tests/`. No pitch or breath processing.
- **Episode 3**: Kokoro Fenrir again, but directed line by line in `ep03/voice.py`: per-segment speed and pauses, pitch lowered by synthesising faster then resampling, a "hush" style that mixes in a breath layer, and a "punch" style with saturation. Kokoro has no real whisper or emotion control, so this was faked in processing.
- **His report** on episode 3: "The voiceovers still sound very very bad... the voiceover started like a broken speaker, a damaged phone speaker... the voiceover is really really killing the vibe of this video."
- **Likely cause** (not confirmed by ear, since Claude cannot listen): the pitch lowering by resampling and the breath layer, which smear the audio and add a buzzy, band-limited quality, plus the saturation on punch lines. Episode 2's flatness is Kokoro's own limit.
- **Fix in progress**: he chose to redo episode 3's voice with ElevenLabs. One take was made with the voice "David - Deep, Cinematic, Documentary", model eleven_v4, using `ep03/el_script.txt` (same words as the Kokoro script, with direction tags such as whisper, nervous, urgent and warmly). It cost 1,207 of the 10,000 free monthly characters and runs 64.8 s (Kokoro was 55.8 s). The build environment could not download it (the ElevenLabs file host is blocked there), so it is not in this repo. It is in his ElevenLabs history (Text to Speech > History, the take starting "It's pitch black").
- **Plan once the file is here**: get word times by speech-to-text, trim pauses over 0.5 s, warp the video timeline word by word (new word start to old word start) so captions stay exact, move the sound cues with it, re-render, run QA, save as a v2 MP4, add an ElevenLabs line to the credits. Use no pitch or breath processing on any voice. Note: the ElevenLabs free plan does not cover monetised use and asks for a credit; a paid plan fixes that once the channel earns.

## Not in this repo, and why
- Kokoro model weights: large and third-party; download link above.
- The ElevenLabs episode 3 voice take: could not be downloaded in the build environment.
- Render intermediates (half renders, per-frame logs) and debug images: rebuildable and large.
- API keys of any kind: Gemini is read from `GEMINI_API_KEY`; the Freesound key stays a GitHub Actions secret used only by this repo's workflow.
