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
HEAD_R = .08      # metres above/below/in front of each face point
HEAD_RX = .13     # metres to each side (cheeks, ears)
CHIN = .03        # extra below the mouth point (chin)
HAIR = .06        # extra above the eyes point (forehead, hair)
NEAR = .6         # a face closer than this to the lens is the camera itself (first-person shots): no box
# caption centre lines, as a share of frame height, in order of preference. .70 is the series default
# (above the Shorts title and buttons); the others are used only when the face or other text is in the way.
CAPTION_LINES = (.70, .76, .63, .57, .30, .24)


def face_box(project, cam, pts, r=HEAD_R, rx=HEAD_RX, chin=CHIN, hair=HAIR, W=None, H=None):
    """Screen box (x0, y0, x1, y1) of the head from hair to chin, clipped to the frame, or None when
    the face is off screen or is the camera (first-person). pts: the rig's face points (hiker rigs
    give info['eyes'], info['face'], info['mouthPos']). project(cam, point) is the episode's ui.project."""
    P = [np.asarray(p, float) for p in pts if p is not None]
    if not P: return None
    fwd = np.asarray(cam['target'], float) - np.asarray(cam['eye'], float); fwd /= np.linalg.norm(fwd) + 1e-9
    if min(float(np.dot(p - cam['eye'], fwd)) for p in P) < NEAR: return None
    top = max(P, key=lambda p: p[1]); low = min(P, key=lambda p: p[1]); out = []
    ax = [np.zeros(3)] + [np.array(v) for v in ((rx, 0, 0), (-rx, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, rx), (0, 0, -rx))]   # rx on both ground axes: the head turns
    for c in P + [top + np.array([0, hair, 0]), low - np.array([0, chin, 0])]:
        for o in ax:
            q = project(cam, c + np.asarray(o))
            if q is not None: out.append(q)
    if len(out) < 8: return None
    a = np.array(out); x0, y0, x1, y1 = a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()
    if W is not None:
        x0, x1 = max(x0, 0), min(x1, W); y0, y1 = max(y0, 0), min(y1, H)
        if x1 <= x0 or y1 <= y0: return None
    return (float(x0), float(y0), float(x1), float(y1))


def overlap(a, b, pad=0.0):
    return a[0] - pad < b[2] and b[0] - pad < a[2] and a[1] - pad < b[3] and b[1] - pad < a[3]


def caption_y(face, cap_w, cap_h, Wd, Ht, lines=CAPTION_LINES, pad=None, avoid=(), safe=(.08, .80)):
    """Centre y for a caption cap_w x cap_h (centred across the frame) that stays clear of the face box
    and of every other text box drawn this frame (avoid: boxes, or (box, weight) pairs; give the episode's
    clock a high weight so it is never covered). The face always wins over other text."""
    avoid = [a if len(a) == 2 and len(a[0]) == 4 else (a, 1.0) for a in avoid]
    pad = .012 * Ht if pad is None else pad

    def box(cy): return (Wd / 2 - cap_w / 2, cy - cap_h / 2, Wd / 2 + cap_w / 2, cy + cap_h / 2)
    lo, hi = safe[0] * Ht + cap_h / 2, safe[1] * Ht - cap_h / 2
    grid = [y / 100 for y in range(int(safe[0] * 100), int(safe[1] * 100) + 1)]
    cand = [ly * Ht for ly in list(lines) + sorted((g for g in grid if g not in lines), key=lambda g: abs(g - lines[0]))]
    cand = [cy for cy in cand if lo <= cy <= hi]
    ok_face = [cy for cy in cand if face is None or not overlap(box(cy), face, pad)]
    for cy in ok_face:
        if not any(overlap(box(cy), b, pad * .5) for b, _ in avoid): return cy
    if ok_face:   # every face-clear line touches other text: take the one that covers least of it
        def hit(cy):
            a = box(cy); return sum(w * max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])) for b, w in avoid)
        return min(ok_face, key=hit)
    # the face fills the frame: go above or below it, whichever has more room
    above, below = face[1] - safe[0] * Ht, safe[1] * Ht - face[3]
    return max(lo, face[1] - pad - cap_h / 2) if above >= below else min(hi, face[3] + pad + cap_h / 2)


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
