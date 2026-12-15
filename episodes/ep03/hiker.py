"""Ep03 hiker: the ep02 person with a padded hiking jacket (hood, zip, pockets), backpack with straps,
knit beanie, cargo trousers and boots, plus a phone with a working torch and a whistle."""
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, noise1
from engine3d.gl import Mat
import models as md
P_ = md.P_; mix = md.pose_mix
JK = Mat((.42, .11, .045), .7, wrap=.45)          # rust-red jacket, reads in torchlight
JKd = Mat((.3, .08, .035), .7, wrap=.4)
TR = Mat((.11, .11, .1), .85, wrap=.3); BOOT = Mat((.13, .085, .05), .55); KNIT = Mat((.08, .1, .12), .95, wrap=.4)
PACK = Mat((.1, .14, .11), .75, wrap=.35); STRAP = Mat((.04, .045, .045), .6); ZIP = Mat((.55, .55, .55), .3)
PHONE = Mat((.02, .02, .025), .25); LENS = Mat((1, 1, 1), .2, emis=(30, 28, 24), shadow=False)
WHISTLE = Mat((.95, .55, .05), .35)
SKIN = Mat((.36, .21, .14), .5, wrap=.55)
def body_frame(P, p):
    return P @ chain(Ry(p['turn']), Rz(p['side']), Rx(p['lean']))
def head_frame(P, p):
    B = body_frame(P, p); hy, hp = p['head']
    return B @ chain(T(0, .6, .005), Ry(hy), Rx(hp), T(0, .112, .012))
def wrist(P, p, k):
    B = body_frame(P, p); side = 1 if k == 'R' else -1
    sh = md.W(B, (side * .2, .455, -.01)); el, wr = md.ik(sh, md.W(P, p['hand' + k]), md.L_UP, md.L_FORE, md.W(P, p['elbow' + k]))
    return wr, norm(wr - el), P[:3, :3] @ np.asarray(p['palm' + k], float)
def phone_frame(P, p, k='R'):
    wr, fd, palm = wrist(P, p, k); Fm = md.frame_y(fd, palm); Fm[:3, 3] = wr
    return Fm @ chain(T(0, .085, .028), Rx(-.15))     # y up the phone, z = screen normal (out of the palm)
def hiker(P, pose, phone=None, screen_mat=None, torch=False, whistle=False, pack=True):
    p = dict(md.STAND); p.update(pose)
    it = md.person(P, p, shirt=JK, trousers=TR, hair=KNIT, skin=SKIN)
    it = [x for x in it if x[2] is not md.M['lanyard'] and x[2] is not md.M['badge'] and x[2] is not md.M['belt']]
    it = [(k, m, BOOT if mt is md.M['shoe'] else mt) for k, m, mt in it]
    B = body_frame(P, p); H = head_frame(P, p)
    # jacket details: zip, chest pockets, hem band, hood rolled at the collar
    it.append(('box', B @ chain(T(0, .3, .128), Rx(-.03), S(.012, .44, .006)), ZIP))
    for sx in (1, -1):
        it.append(('rbox2', B @ chain(T(sx * .1, .36, .12), Rx(-.12), S(.09, .085, .016)), JKd))
        it.append(('box', B @ chain(T(sx * .1, .40, .13), Rx(-.12), S(.07, .005, .004)), ZIP))
        it.append(('rbox2', B @ chain(T(sx * .11, .06, .11), S(.12, .09, .02)), JKd))
    it.append(('rbox', B @ chain(T(0, .05, 0), S(.4, .05, .26)), JK))
    it.append(('torus', B @ chain(T(0, .52, -.04), Rx(.35), S(.13, .2, .12)), JK))
    # beanie over the hair, with a folded brim
    it.append(('sph', H @ chain(T(0, .082, -.012), Rx(-.12), S(.1, .066, .112)), KNIT))
    it.append(('torus', H @ chain(T(0, .058, -.008), Rx(-.14), S(.086, .1, .097)), KNIT))
    it.append(('sph', H @ chain(T(0, .15, -.03), S(.018)), KNIT))
    # raised jacket collar round the neck
    it.append(('cyl', B @ chain(T(0, .54, -.01), Rx(-.1), S(.078, .06, .084)), JK))
    if pack:
        it.append(('rbox', B @ chain(T(0, .3, -.24), S(.36, .48, .2)), PACK))
        it.append(('rbox', B @ chain(T(0, .2, -.35), S(.26, .22, .07)), PACK))
        it.append(('rbox2', B @ chain(T(0, .58, -.22), S(.3, .07, .16)), STRAP))
        for sx in (1, -1):
            it.append(('box', B @ chain(T(sx * .11, .38, .125), Rz(sx * .08), S(.045, .3, .012)), STRAP))
            it.append(('box', B @ chain(T(sx * .12, .53, .0), Rx(1.4), S(.045, .26, .012)), STRAP))
    # cargo pocket on each thigh: follow the thigh direction
    for side, k in ((1, 'R'), (-1, 'L')):
        hip = md.W(P, (side * .095, -.05, 0)); kn, an = md.ik(hip, md.W(P, p['foot' + k]), md.L_THIGH, md.L_SHIN, md.W(P, p['knee' + k]))
        mid = hip + (kn - hip) * .55; F = md.frame_y(kn - hip, P[:3, :3] @ np.array([side, 0, 0])); F[:3, 3] = mid
        it.append(('rbox2', F @ chain(T(0, 0, .07), S(.1, .14, .03)), TR))
    if phone is not None:
        Fp = phone_frame(P, p, phone)
        it.append(('rbox2', Fp @ S(.074, .152, .009), PHONE))
        if screen_mat is not None: it.append(('quad', Fp @ chain(T(0, 0, .0048), S(.066, .142, 1)), screen_mat))
        if torch: it.append(('sph', Fp @ chain(T(-.02, .062, -.006), S(.006, .006, .002)), LENS))
    if whistle:
        it.append(('cyl', H @ chain(T(0, -.075, .1), Rx(1.5708), S(.011, .06, .011)), WHISTLE))
    return it
def torch_light(P, p, k='R', power=1.0, cone=24, rng=6.0):
    Fp = phone_frame(P, p, k); pos = (Fp @ np.array([-.02, .062, -.03, 1]))[:3]; d = -Fp[:3, 2]   # lens on the back
    return dict(pos=tuple(pos), col=(2.6 * power, 2.4 * power, 2.05 * power), radius=rng, dir=tuple(d), cone=cone), pos, d
def screen_light(P, p, k='R', col=(.35, .5, .9), power=1.0):
    Fp = phone_frame(P, p, k); pos = (Fp @ np.array([0, 0, .08, 1]))[:3]
    return dict(pos=tuple(pos), col=tuple(c * power for c in col), radius=.45)
# ------------------------------------------------------------------ poses (pelvis root; y up; +z forward)
STAND_Y = .955
TORCH = P_(handR=(.16, .2, .42), elbowR=(.5, -.1, -.1), palmR=(-.2, 0, 1), gripR=.75, handL=(-.2, -.28, .1), head=(0, -.05))   # phone held out, torch forward
def walk(ph, k=.55, torch=True, look=(0, -.08)):
    a = 2 * np.pi * ph; s = np.sin(a); c = np.cos(a)
    def leg(sg):
        sw = s * sg; z = .3 * sw * k; y = -.86 + .12 * max(0, c * sg) * k
        return (sg * .11, y, z), (sg * .11, -.42, .5 + .1 * max(0, sw)), (0, -.15 * max(0, -c * sg), 1)
    fR, kR, tR = leg(1); fL, kL, tL = leg(-1)
    p = P_(lean=.08, head=look, footR=fR, footL=fL, kneeR=kR, kneeL=(-.11, -.42, .5), toeR=tR, toeL=tL,
           handL=(-.22, -.27, .18 * s + .05), elbowL=(-.5, 0, -.3), gripL=.4, eyes=1.15, brow=.6)
    if torch: p.update(handR=(.16, .18 + .015 * s, .42), elbowR=(.5, -.1, -.1), palmR=(-.2, 0, 1), gripR=.75)
    return p
def walk_y(ph, k=.55): return STAND_Y - .01 + .025 * k * abs(np.cos(2 * np.pi * ph))
SIT = P_(lean=-.32, head=(0, .02), footR=(.16, -.42, .62), footL=(-.16, -.42, .6), kneeR=(.17, .3, .55), kneeL=(-.17, .3, .55),
         toeR=(.1, 0, 1), toeL=(-.1, 0, 1), handR=(.12, .06, .52), handL=(-.14, .04, .5), elbowR=(.4, -.2, .2), elbowL=(-.4, -.2, .2),
         palmR=(-.6, -.6, 0), palmL=(.6, -.6, 0), gripR=.5, gripL=.5, eyes=1.0)
SIT_Y = .17
SIT_PHONE = P_(SIT, head=(0, .42), handR=(.05, .2, .38), elbowR=(.32, -.15, .05), palmR=(0, .35, 1), gripR=.6,
               handL=(-.05, .17, .36), elbowL=(-.32, -.15, .05), palmL=(0, .35, 1), gripL=.5)
SIT_WHISTLE = P_(SIT, lean=-.2, head=(0, -.1), handR=(.03, .52, .22), elbowR=(.35, .2, .05), palmR=(-1, 0, .2), gripR=.9,
                 handL=(-.2, .05, .45), eyes=1.25, brow=.5)
CROUCH = P_(lean=.55, head=(0, .25), footR=(.16, -.45, -.1), footL=(-.16, -.45, .15), kneeR=(.18, -.2, .6), kneeL=(-.18, -.2, .6),
            toeR=(.1, -.3, 1), toeL=(-.1, -.3, 1), handR=(.25, -.55, .45), handL=(-.25, -.55, .5), elbowR=(.5, 0, .1), elbowL=(-.5, 0, .1),
            palmR=(0, -1, 0), palmL=(0, -1, 0), gripR=.3, gripL=.3)
CROUCH_Y = .5
FALLEN = P_(lean=1.35, head=(.3, -.45), handR=(.3, -.45, .6), handL=(-.3, -.5, .55), elbowR=(.45, 0, .3), elbowL=(-.45, 0, .3),
            palmR=(0, -1, .2), palmL=(0, -1, .2), gripR=0, gripL=0, footR=(.13, -.15, -.7), footL=(-.1, -.25, -.65),
            kneeR=(.13, -.4, .3), kneeL=(-.13, -.4, .3), toeR=(0, -.2, -1), toeL=(0, -.2, -1), eyes=.6, brow=1, mouth=.45)
FALLEN_Y = .32
def root(x, y, z, yaw=0.0, pitch=0.0, roll=0.0): return chain(T(x, y, z), Ry(yaw), Rx(pitch), Rz(roll))
def blink(p, t, period=3.3, off=0.0):
    if (t + off) % period < .12 and p.get('eyes', 1) > .3: p = dict(p); p['eyes'] = .1
    return p

def bounce_light(P, p, power=1.0):
    """Torch spill bouncing off the ground and leaves back onto the hiker (keeps faces readable)."""
    B = body_frame(P, p); pos = md.W(B, (.15, .55, .7))
    return dict(pos=tuple(pos), col=(.5 * power, .42 * power, .32 * power), radius=1.8)
def moon_rim(P, p, side=-1, power=1.0):
    B = body_frame(P, p); pos = md.W(B, (side * .7, 1.2, -1.0))
    return dict(pos=tuple(pos), col=(.25 * power, .35 * power, .65 * power), radius=2.6)
pose_mix = md.pose_mix
