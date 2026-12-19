"""10 s silent motion test of the new body and face. python3 clip.py OUTDIR [--size W H] [--frames a b]"""
import sys, os, numpy as np
_a = sys.argv[1:]; sys.argv = ['x']
import look as LK
from look import *

out = _a[0]; Wd, Hd = 1280, 720; f0, f1 = 0, 240
if '--size' in _a: i = _a.index('--size'); Wd, Hd = int(_a[i + 1]), int(_a[i + 2])
if '--frames' in _a: i = _a.index('--frames'); f0, f1 = int(_a[i + 1]), int(_a[i + 2])
os.makedirs(out, exist_ok=True)
FPS = 24

def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ss((t - a) / (b - a))
def L(a, b, k): return tuple(np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k)

# eye darts: (time, look target); eyes jump in ~80 ms and then hold, as real eyes do
DARTS = [(0, (0, -.05)), (.7, (.45, .0)), (1.5, (.35, .1)), (2.1, (-.5, .05)), (2.8, (-.2, .15)), (3.3, (.05, .55)),
         (5.0, (.1, .7)), (6.4, (0, .55)), (7.6, (.1, .65)), (8.8, (0, .6))]
def look_at(t):
    cur = DARTS[0][1]
    for tt, v in DARTS[1:]:
        cur = L(cur, v, ramp(t, tt, tt + .08))
    return cur
BLINKS = [1.2, 3.25, 5.9, 8.3]
def blink(t):
    b = 0.0
    for tb in BLINKS:
        d = t - tb
        if 0 <= d < .06: b = max(b, d / .06)
        elif .06 <= d < .18: b = max(b, 1 - (d - .06) / .12)
    return b

_TG = np.linspace(-1, 11, 12001)
def _phase(f, p0=0.0):
    fr = f(_TG); ph = np.cumsum(fr) * (_TG[1] - _TG[0]) * 2 * np.pi + p0
    return lambda t: float(np.interp(t, _TG, ph))
PH_R = _phase(lambda t: 1.5 + .35 * np.sin(1.7 * t) + .22 * np.sin(3.1 * t + 1.0))
PH_L = _phase(lambda t: 1.35 + .3 * np.sin(1.3 * t + 2.0) + .25 * np.sin(2.7 * t), 1.9)
SHOUT = _phase(lambda t: 1.1 + .4 * np.sin(2.3 * t))

def pose_at(t):
    br = np.sin(2 * np.pi * t / 3.6)                                   # breathing
    notice = ramp(t, 3.2, 3.9); joy = ramp(t, 5.2, 6.6)
    up1 = ramp(t, 4.4, 5.3) + .07 * np.sin(np.pi * np.clip((t - 5.0) / .5, 0, 1))   # a little overshoot, then settles
    up2 = ramp(t, 7.3, 8.1) + .07 * np.sin(np.pi * np.clip((t - 7.85) / .5, 0, 1))
    pr, pl = PH_R(t), PH_L(t)
    Ar = ramp(t, 5.0, 5.6) * (.8 + .2 * np.sin(.9 * t)); Al = ramp(t, 7.8, 8.4) * (.85 + .15 * np.sin(1.4 * t + 1))
    wr, wl = np.sin(pr) * Ar, np.sin(pl) * Al
    lag_r, lag_l = np.sin(pr - .8) * Ar, np.sin(pl - .8) * Al         # what trails the hand: shoulder, spine, fingers
    # head: eyes lead, the head follows a beat later; then it lifts to the sound
    lk = look_at(t); lk_late = look_at(t - .22)
    hy = (.55 * lk_late[0] + .08 * np.sin(2 * np.pi * t / 4.2)) * (1 - notice) + .05 * notice + .04 * lag_r
    hp = -.06 + .015 * br + .45 * notice + .05 * joy * np.sin(SHOUT(t) * 2) - .03 * lag_r
    # arms: wide arc up, then waves from elbow AND shoulder, with the spine answering
    hr = L((.27, -.03, .1), (.36 + .12 * wr, 1.2 + .035 * np.cos(2 * pr) * Ar, .12 + .03 * wr), min(up1, 1.05))
    hr = (hr[0] + .22 * np.sin(np.pi * min(up1, 1)), hr[1], hr[2] + .1 * np.sin(np.pi * min(up1, 1)))
    er = L((.5, .15, -.25), (.62 + .05 * lag_r, .6, -.1), min(up1, 1))
    hl = L((-.27, -.03, .1), (-.36 + .12 * wl, 1.16 + .035 * np.cos(2 * pl) * Al, .14 + .03 * wl), min(up2, 1.05))
    hl = (hl[0] - .22 * np.sin(np.pi * min(up2, 1)), hl[1], hl[2] + .1 * np.sin(np.pi * min(up2, 1)))
    el = L((-.5, .15, -.25), (-.62 + .05 * lag_l, .6, -.1), min(up2, 1))
    shR = (0, .006 * br + .035 * min(up1, 1) + .012 * lag_r, -.01 * min(up1, 1))
    shL = (0, .006 * br + .035 * min(up2, 1) + .012 * lag_l, -.01 * min(up2, 1))
    eyes = 'wide' if notice > .5 else 'open'
    lid = (1.13 if eyes == 'wide' else .73) * blink(t) - .25 * joy * (eyes == 'wide')
    sh_open = abs(np.sin(SHOUT(t))) ** .7                              # "hey! hey!": the mouth opens in uneven beats
    p = HK.P_(HK.STAND, phone=None, handR=hr, elbowR=er, handL=hl, elbowL=el, shR=shR, shL=shL,
              palmR=L((-1, 0, 0), (.3 * lag_r, 0, 1), min(up1, 1)), palmL=L((1, 0, 0), (-.3 * lag_l, 0, 1), min(up2, 1)),
              curlR=.45 - .3 * min(up1, 1) + .12 * (1 + lag_r) / 2 * min(up1, 1), curlL=.45 - .3 * min(up2, 1) + .12 * (1 + lag_l) / 2 * min(up2, 1),
              head=(hy, hp), look=lk, eyes=eyes, lid=lid,
              brow=.15 + .65 * ramp(t, 3.2, 3.5) - .25 * notice - .3 * joy,
              smile=-.05 + .3 * notice * (1 - joy) + 1.0 * joy,
              mouth=.04 + .25 * notice * (1 - joy) + joy * (.35 + .6 * sh_open),
              tilt=.05 * np.sin(2 * np.pi * t / 5) + .05 * joy + .03 * lag_l,
              lean=.012 * br - .04 * notice - .02 * joy, turn=.04 * np.sin(2 * np.pi * t / 5.5) * (1 - joy) + .05 * lag_r - .04 * lag_l,
              bend=-.04 * min(up1, 1) + .025 * lag_r + .04 * min(up2, 1) - .02 * lag_l, **{'raise': .4 * joy})
    bounce = .022 * joy * (1 - np.cos(2 * pr)) / 2
    return p, br, bounce

def frame(t):
    p, br, bounce = pose_at(t)
    x, z = CLR[0] - 1.2 + .014 * np.sin(2 * np.pi * t / 5.5), CLR[1] - .6
    P = HK.root(x, gy(x, z) + HK.STAND_Y + .004 * br - bounce, z, 1.11)
    it, info = HK.person(P, p)
    fw = np.array([np.sin(1.11), 0, np.cos(1.11)]); sd = np.array([fw[2], 0, -fw[0]])
    base = P[:3, 3]; k = t / 10
    ce = base + fw * (1.9 - .2 * k) + sd * (.55 - .1 * k) + np.array([0, .78, 0])
    c = cam(ce, base + np.array([0, .86 + .03 * k, 0]) - sd * .08, fov=40, ap=.008, focus=float(np.linalg.norm(base - ce)))
    Lt = sun_fill(info, c, (.95, .85, .75), .9)
    parts = mist_col(t, (CLR[0], 0, CLR[1]), 14, (.7, .72, .76), k=.2, hmax=2)
    return scene(t, c, it, Lt, 'morning', parts=parts, noleaf=(CLR[0], CLR[1], CLR[2] + 1),
                 keep=((c['eye'][0], c['eye'][2]), (x, z)))

R = Renderer(Wd, Hd, shadow_res=4096); SH.init_textures(R); LK._RR[0] = R
R.mesh('boomM', lambda: geo.cylinder(1, 1, 24, r2=.42)); R.mesh('grassM', grass_mesh)
for k_, f_ in [('clothM', cloth_mesh), ('jacket3', jacket_mesh), ('boot3', boot_mesh), ('sole3', sole_mesh), ('hips3', hips_mesh),
               ('lidU', lambda: LK._hemi(True)), ('lidL', lambda: LK._hemi(False))]: R.mesh(k_, f_)
LK.NEEDLE_MAT[0] = Mat((1, 1, 1), .75, wrap=.6, tex=R.texture('needle', TX.to_lin(needle_tex())), atest=.5)
LK.FOG_TEX[0] = R.texture('fogsheet', fog_tex())
LK.GRASS_MAT[0] = Mat((1, 1, 1), .8, wrap=.7, tex=R.texture('grass', TX.to_lin(grass_tex())), atest=.5)
for f in range(f0, f1):
    t = f / FPS
    img = paint(Image.fromarray(R.render(frame(t))), r=max(2, int(round(3 * Hd / 1080))))
    img.save(f'{out}/f{f:04d}.png')
    for key in [k_ for k_ in R.cache if k_.startswith(('dyn', 'body'))]:   # per-frame meshes: free them
        R.cache[key][0].release(); del R.cache[key]
    print(f, flush=True)
