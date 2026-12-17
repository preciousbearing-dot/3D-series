"""Frame rules every episode follows (added 17 Dec after Ep05's slow start: 4 views overnight vs Ep01's 1,201).

1. Captions never cover the face. face_box() projects the hero's head (eyes to chin) to the screen;
   caption_y() picks the first caption line that stays clear of it. Each episode's ui.py registers
   the face box as 'face' so tools/frame_check.py captions can prove no caption touched it.
2. The picture must stand out in a fast scroll. look_metrics() measures brightness, contrast and
   colour; tools/frame_check.py look compares stills or video frames with Ep01 v3's opening
   (studio/look_ref.json) and fails anything darker or greyer than the floor.
"""
import numpy as np

# ------------------------------------------------------------------ 1. captions off the face
HEAD_R = .12      # metres around the face point (covers ears, hair, brow)
CHIN = .17        # metres below the face point (mouth and chin must stay clear)
# caption centre lines, as a share of frame height, in order of preference. .70 is the series default
# (above the Shorts title and buttons); the others are used only when the face is in the way.
CAPTION_LINES = (.70, .76, .63, .30, .24)


def face_box(project, cam, face, head_r=HEAD_R, chin=CHIN):
    """Screen box (x0, y0, x1, y1) of the head from brow to chin, or None if it's behind the camera.
    project(cam, point) -> screen xy is the episode's own ui.project."""
    face = np.asarray(face, float); pts = []
    for dx in (-head_r, 0, head_r):
        for dy in (head_r, 0, -chin):
            for dz in (-head_r, 0, head_r):
                p = project(cam, face + np.array([dx, dy, dz]))
                if p is not None: pts.append(p)
    if len(pts) < 6: return None
    a = np.array(pts); return (float(a[:, 0].min()), float(a[:, 1].min()), float(a[:, 0].max()), float(a[:, 1].max()))


def overlap(a, b, pad=0.0):
    return a[0] - pad < b[2] and b[0] - pad < a[2] and a[1] - pad < b[3] and b[1] - pad < a[3]


def caption_y(face, cap_w, cap_h, Wd, Ht, lines=CAPTION_LINES, pad=None):
    """Centre y for a caption cap_w x cap_h (centred across the frame) that stays clear of face box."""
    if face is None: return lines[0] * Ht
    pad = .012 * Ht if pad is None else pad
    for ly in lines:
        cy = ly * Ht; box = (Wd / 2 - cap_w / 2, cy - cap_h / 2, Wd / 2 + cap_w / 2, cy + cap_h / 2)
        if not overlap(box, face, pad): return cy
    # face fills the frame: go above or below it, whichever has more room
    above, below = face[1], Ht * .80 - face[3]
    return max(cap_h, face[1] - pad - cap_h / 2) if above >= below else min(Ht * .80 - cap_h / 2, face[3] + pad + cap_h / 2)


TEXT_NAMES_IGNORED = {'face', 'battery', 'ui'}


def check_boxes(boxes, fps_step=None):
    """boxes: [(t, name, (x0,y0,x1,y1))]. Returns (fails, warns): a caption over the face fails;
    any other text over the face is a warning (a deliberate tag on the face is fine, but look at it)."""
    by_t = {}
    for t, n, b in boxes: by_t.setdefault(round(t, 3), []).append((n, b))
    fails, warns = [], []
    for t in sorted(by_t):
        faces = [b for n, b in by_t[t] if n == 'face']
        for f in faces:
            for n, b in by_t[t]:
                if n in TEXT_NAMES_IGNORED or not overlap(b, f): continue
                (fails if n == 'caption' else warns).append((t, n))
    return fails, warns


# ------------------------------------------------------------------ 2. stands out in a fast scroll
def look_metrics(img):
    """img: PIL image or HxWx3 uint8. Brightness, contrast and colourfulness on a 0-1 / 0-100 scale."""
    a = np.asarray(img.convert('RGB') if hasattr(img, 'convert') else img, np.float32) / 255.
    a = a[::4, ::4]
    lum = .2126 * a[..., 0] + .7152 * a[..., 1] + .0722 * a[..., 2]
    rg = (a[..., 0] - a[..., 1]) * 255; yb = (.5 * (a[..., 0] + a[..., 1]) - a[..., 2]) * 255
    colourful = float(np.hypot(rg.std(), yb.std()) + .3 * np.hypot(rg.mean(), yb.mean()))   # Hasler & Suesstrunk
    # the subject usually sits in the middle third; a black frame with one bright dot is still dark
    h, w = lum.shape; mid = lum[h // 4: 3 * h // 4, w // 6: 5 * w // 6]
    return dict(mean=round(float(lum.mean()), 4), mid_mean=round(float(mid.mean()), 4),
                p95=round(float(np.percentile(lum, 95)), 4), contrast=round(float(lum.std()), 4),
                colourful=round(colourful, 2), dark_share=round(float((lum < .08).mean()), 4))


def look_verdict(m, ref):
    """ref: studio/look_ref.json 'floor' block. Returns list of human-readable problems (empty = pass)."""
    out = []
    names = dict(mean='overall brightness', mid_mean='brightness where the hero is', p95='brightest highlights',
                 contrast='contrast', colourful='colour')
    for k, lab in names.items():
        if k in ref and m[k] < ref[k]: out.append(f'{lab} {m[k]} is under the floor {ref[k]}')
    if 'dark_share_max' in ref and m['dark_share'] > ref['dark_share_max']:
        out.append(f"{int(m['dark_share'] * 100)}% of the frame is near-black (limit {int(ref['dark_share_max'] * 100)}%)")
    return out
