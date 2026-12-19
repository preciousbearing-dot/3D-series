# Forest long video: look-dev and engine upgrades

First long video for The Last Minute: "Could You Survive 3 Days Lost in a Forest?" (outline in Claude Docs, 18 Dec 2026).
This folder holds the look-dev made on 18 Dec 2026 in Claude Duet. It reuses Ep05's forest, hero and engine and
upgrades them in place by patching the Ep05 modules at import time, so Ep05 itself is untouched.

## Run
```
python3 look.py OUT [dawn golden night storm x rescue] [--size W H]   # key stills, 1920x1080 by default
python3 clip.py OUT [--size W H] [--frames A B]                       # 10 s silent motion test, 24 fps PNG frames
ffmpeg -framerate 24 -i OUT/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 motion.mp4
python3 bodytest.py body.jpg      # body: front, 3/4, waving, back
python3 facetest.py faces.jpg     # face: hope, fear, cold, joy
```
Software GL in the cloud sandbox: about 16 s a 1080p still, about 15 s a 720p motion frame (a 10 s clip is about an hour).

## What was upgraded (all in look.py)
- **Forest:** pine trees (`pine_mesh`, needle-card texture) mixed into 60% of trees; a pine stripped of needles near a
  clearing is dropped so it never reads as a dead tree. Soft camera-facing fog sheets (`fog_sheets`), kept light.
- **Finish:** `paint()` Kuwahara filter plus light sharpening on every frame (painted look).
- **Face (`head2`):** eyelids, layered iris with two catchlights, lashes, smooth brows and lips (tubes, not capsule
  chains), teeth, tongue, cheeks. Pose keys: `eyes` (wide/open/soft/shut), `lid` (extra close, for blinks), `look`,
  `brow` (worry), `smile` (-1..1, a full smile widens the mouth into a D shape), `mouth`, `frown`, `raise`, `tilt`.
- **Body:** `hiker5.person` is rewritten from its own source (grips, IK and poses unchanged): lofted jacket with folds,
  hips, swept cloth sleeves and trousers with ring folds at elbows, knees and ankles, a neck, head scaled to 0.7,
  lofted boots with soles and laces, flat pack straps, matte fabric. New pose keys: `bend` (spine side bend) and
  `shR`/`shL` (shoulder lift offsets).
- **Props:** cloth pack cover (`cloth_mesh`, `cover_item`), helicopter windows, stripe, door seam, tail rotor blades.
- **Motion (clip.py):** breathing, weight shift, irregular blinks, eye darts with the head following a beat later,
  waves on a drifting rhythm, shoulder/spine/finger lag behind the hand, overshoot on raising the arms, a small bounce.

## Known limits
- Hands are Ep01's hands; fingers curl but don't spread. Chest pockets are plain shapes. No fabric texture yet.
- Motion is keyed by formula, not captured; judge it by watching, not by stills.
- Dynamic meshes (lips, sleeves) are rebuilt each frame; clip.py frees them after every frame.

## Bug to remember
A cloth mesh with a collapsed ring (the jacket's bottom cap) gave zero normals; the shader turned them into NaN and
the post blur spread that into a big black square. `_grid_mesh` now falls back to a radial normal.

`refs/` holds the before-and-after sheets (v2 vs v3 stills, and old vs new body).
