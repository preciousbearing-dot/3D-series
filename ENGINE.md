# The Last Minute: 3D vertical video engine (no Blender)

A code-only 3D renderer for 1080x1920 Shorts. Python + moderngl, headless: EGL on Linux (sandbox, Actions), the system OpenGL on Windows/macOS (`make_context()` in gl.py).
On this 4-core CPU box (software GL) a finished frame takes about 0.4 s for the 3D pass and about
1 s with captions and graphics, so a 60 s video renders in about 20 minutes. On any machine with a
real GPU the 3D pass drops to a few milliseconds per frame.

## What it does that the 2D engine could not
- Real camera: position, target, lens (fov), roll, focus distance and aperture (depth of field), shake.
- Lighting: moon/sun with soft shadow map, up to 16 point or spot lights, sky and ground fill, fog.
- Animated water with ripples, underwater fog, a dry cabin inside a floating car.
- Bloom, filmic tone map, colour grade, vignette and grain.
- Instancing for crowds of objects (city windows, splash drops, bubbles).
- Characters built from simple parts with IK arms and legs and expressive faces.
- Graphics layer (Inter font): captions aligned to the voice, countdown clock, choice cards,
  labels pinned to 3D points, all clamped to a safe area and logged for an every-frame check.

## Layout
- engine3d/  renderer (gl.py), maths, meshes, Kokoro voice + word alignment
- episodes/ep01/  episode 1: script.json, models.py (car, person, city, bridge), shots.py (11 shots keyed to
             word times), ui.py (graphics), audio.py (49 sound cues, each tied to something on screen),
             render.py, qa.py, sheet.py (contact sheets), gemini/ (one-request Gemini voice spec)

## Make an episode
1. Write script.json (lines). Voice: `python3 engine3d/voice_kokoro.py episodes/ep01/script.json episodes/ep01`, then
   `python3 engine3d/align_kokoro.py episodes/ep01/script.json episodes/ep01`. For Gemini see episodes/ep01/gemini/GEMINI_VOICE.md.
2. Stage shots in shots.py against wt('word'); check with `python3 episodes/ep01/sheet.py work/s.png 1,5,9 ui`.
3. `python3 episodes/ep01/audio.py`, then `python3 episodes/ep01/render.py work/v.mp4` (or two halves by frame range).
4. Mux, then `python3 episodes/ep01/qa.py final.mp4 work/*.boxes.json`.

Setup on a fresh Linux box: apt install libegl1 libegl-mesa0 libgbm1; pip install moderngl pillow numpy
soundfile kokoro-onnx (Kokoro model files in /root/kokoro).

## Paths
Scripts find the repo root from their own location. Rebuildable output goes to `work/` (override with `E3D_WORK`); Kokoro model files are read from `models/kokoro/` (override with `KOKORO_DIR`). Both folders are git-ignored.
