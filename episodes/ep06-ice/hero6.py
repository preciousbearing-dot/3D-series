"""Ep06 hero: the Ep05 hiker body (engine3d hands, sleeve cuff) dressed for a winter lake: red parka with darker
cuffs and hem, mustard beanie over the hair, grey gloves. person(P, pose) as hiker5.person, plus breath()."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(ROOT, 'episodes', 'ep05-forest'), os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, lerp
from engine3d.gl import Mat
import hero_rt as HR
import hiker5 as HK

PARKA = dict(shell=Mat((.6, .035, .03), .55, wrap=.42), shellDk=Mat((.3, .02, .02), .6, wrap=.35), shellHi=Mat((.7, .06, .05), .5, wrap=.42),
             zip=Mat((.04, .04, .045), .35))
BEANIE = Mat((.66, .4, .05), .95, wrap=.5); BEANIE_DK = Mat((.5, .29, .035), .95, wrap=.45)
GLOVE = Mat((.2, .21, .23), .8, wrap=.35); GLOVE_DK = Mat((.12, .125, .135), .85, wrap=.3)
WET = Mat((.75, .6, .55), .25, wrap=.3, alpha=.0)
BREATH = Mat((.95, .97, 1.0), .9, alpha=.22, shadow=False, wrap=.6)

def register(R): HK.register(R)

def person(P, pose, wet=0.0):
    HK.OM.update(PARKA)
    old_hm, old_nails = HK.HM, HK.NAILS
    HK.HM = dict(HR.HM, skin=GLOVE); HK.NAILS = GLOVE_DK     # gloved hands and wrists (the face keeps hero_rt's skin)
    try:
        it, info = HK.person(P, pose, pack=None, whistle=None)
    finally:
        HK.HM, HK.NAILS = old_hm, old_nails
    hair = HR.HM['hair']
    it = [x for x in it if x[2] is not hair]
    H = info['H']
    it.append(('sphHi', H @ chain(T(0, .175, -.04), S(.212, .155, .208)), BEANIE))
    it.append(('torus', H @ chain(T(0, .145, -.03), Rx(-.1), S(.178, .15, .174)), BEANIE_DK))   # folded band
    it.append(('sph', H @ chain(T(0, .33, -.07), S(.05)), BEANIE_DK))                                       # small pompom
    return it, info

def breath(info, t, side=-1.0, k=1.0):
    """a soft cloud of breath beside the mouth (camera-left by default), never over it"""
    H = info['H']; it = []
    for i in range(5):
        u = (t * .8 + i / 5) % 1.0
        p = (H @ np.r_[side * (.2 + .3 * u), -.08 + .08 * u, .2 + .1 * u, 1.0])[:3]
        r = (.035 + .09 * u) * k
        it.append(('sph', chain(T(*p), S(r, r * .8, r)), BREATH.but(alpha=.13 * (1 - u) * k)))
    return it
