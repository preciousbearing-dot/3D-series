"""Ep08 hero: the series hero (Ep05/06 body with engine3d hands, Ep01 face) as a swimmer: bright orange rash vest
(the one strong colour near the face, rule 16), dark blue board shorts, bare feet, wet skin with a little more shine.
person(P, pose) as hiker5.person; the pose library for the water is below."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(ROOT, 'episodes', 'ep05-forest'), os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, lerp
from engine3d.gl import Mat
import hero_rt as HR
import hiker5 as HK

VEST = Mat((.92, .22, .02), .55, wrap=.45); VEST_DK = Mat((.62, .12, .01), .6, wrap=.4)
SHORTS = Mat((.03, .09, .3), .7, wrap=.35); SHORTS_DK = Mat((.02, .05, .18), .75, wrap=.3)
SUIT = dict(shell=VEST, shellDk=VEST, shellHi=VEST, zip=VEST, trou=SHORTS, trouDk=SHORTS_DK)
WET_SKIN = dict(rough=.32)

def register(R): HK.register(R)

def person(P, pose):
    HK.OM.update(SUIT)
    sk = HR.HM['skin']; old = (sk.rough, HK.OM['boot'], HK.OM['bootDk'], HK.OM['sole'], HK.OM['lace'])
    sk.rough = WET_SKIN['rough']
    HK.OM['boot'] = HK.OM['bootDk'] = HK.OM['sole'] = HK.OM['lace'] = HR.HM['skin']      # bare feet
    try:
        it, info = HK.person(P, pose, pack=None, whistle=None)
        it = [x for x in it if x[0] != 'torus']          # no rolled hood on a rash vest
    finally:
        sk.rough = old[0]; HK.OM['boot'], HK.OM['bootDk'], HK.OM['sole'], HK.OM['lace'] = old[1:]
    return it, info

# ------------------------------------------------------------------ poses in the water (P-local, hiker5 keys)
_LEGS = dict(freeFeet=True, footR=(.14, -.85, -.05), footL=(-.14, -.82, .08), kneeR=(.18, -.42, .2), kneeL=(-.18, -.4, .3))
TREAD = dict(_LEGS, lean=.05, handR=(.42, .3, .25), handL=(-.42, .3, .25), elbowR=(.55, .35, -.1), elbowL=(-.55, .35, -.1),
             palmR=(0, -1, 0), palmL=(0, -1, 0), curlR=.25, curlL=.25, head=(0, -.05), look=(0, .1), eyes='wide', brow=.8, mouth=.35)

def tread(ph, k=1.0):
    """treading water: hands scull in and out at the surface, legs cycle"""
    a = 2 * np.pi * ph; s, c = np.sin(a), np.cos(a)
    p = dict(TREAD)
    p['handR'] = (.38 + .1 * s * k, .3 + .03 * c, .22 + .08 * c * k); p['handL'] = (-.38 - .1 * s * k, .3 - .03 * c, .22 - .08 * c * k)
    p['footR'] = (.14, -.82 + .06 * s, -.05 + .15 * c); p['footL'] = (-.14, -.82 - .06 * s, .05 - .15 * c)
    return p

def movie_flail(ph):
    """the Hollywood drowning: arms high and waving, head up, mouth wide (screaming)"""
    a = 2 * np.pi * ph; s, c = np.sin(a), np.cos(a)
    return dict(_LEGS, lean=-.05, handR=(.42 + .12 * s, .95 + .2 * c, .1), handL=(-.42 + .12 * c, .9 - .2 * s, .12),
                elbowR=(.6, .55, -.1), elbowL=(-.6, .55, -.1), palmR=(0, 0, 1), palmL=(0, 0, 1), curlR=.1, curlL=.1,
                head=(.15 * s, -.2), look=(.3 * s, .2), eyes='wide', brow=1.0, mouth=1.0)

def real_idr(ph):
    """Pia's instinctive drowning response: upright, no kick, head tilted back, mouth at the waterline,
    arms out to the sides pressing down on the water (they can't wave or call out)"""
    a = 2 * np.pi * ph; s = np.sin(a)
    return dict(freeFeet=True, lean=-.02, footR=(.12, -.86, .02), footL=(-.12, -.86, -.02), kneeR=(.14, -.43, .05), kneeL=(-.14, -.43, .05),
                handR=(.6, .62 + .05 * s, .14), handL=(-.6, .62 - .05 * s, .14), elbowR=(.5, .5, -.15), elbowL=(-.5, .5, -.15),
                palmR=(0, -1, 0), palmL=(0, -1, 0), curlR=.2, curlL=.2, head=(0, -.42), look=(0, .35), eyes='wide', brow=.9, mouth=.25)

def swim_front(ph, k=1.0):
    """front crawl, seen from the side: one arm over the water, the other pulling under"""
    a = 2 * np.pi * ph; s, c = np.sin(a), np.cos(a)
    return dict(freeFeet=True, lean=1.25, footR=(.12, -.84, -.05 + .14 * s * k), footL=(-.12, -.84, -.05 - .14 * s * k),
                kneeR=(.14, -.42, -.2), kneeL=(-.14, -.42, -.2),
                handR=(.2, .55 + .4 * c, .35 + .3 * s), handL=(-.2, .55 - .4 * c, .35 - .3 * s), elbowR=(.45, .4, .5), elbowL=(-.45, .4, .5),
                palmR=(0, -.6, -.8), palmL=(0, -.6, -.8), curlR=.2, curlL=.2, head=(.35 * max(s, 0), -.9), look=(0, .5), eyes='wide', brow=.7, mouth=.5)

def float_back(t):
    """Float to Live (RNLI): on your back, arms and legs spread like a starfish, face to the sky. Pose in body space;
    shots.py lays the root on its back (Rx(-pi/2)) so 'up' in the pose points along the water."""
    b = .04 * np.sin(t * 1.4)
    return dict(freeFeet=True, lean=0.0, footR=(.32, -.78, .0), footL=(-.32, -.78, .0), kneeR=(.24, -.4, .05), kneeL=(-.24, -.4, .05),
                handR=(.78, .5 + b, -.05), handL=(-.78, .5 - b, -.05), elbowR=(.55, .6, -.2), elbowL=(-.55, .6, -.2),
                palmR=(0, 0, 1), palmL=(0, 0, 1), curlR=.3, curlL=.3, head=(0, -.15), look=(0, .1), eyes='open', brow=.35, mouth=.15)

def raise_arm(ph, shout=1.0):
    """one arm straight up, waving a little, shouting to the beach"""
    a = 2 * np.pi * ph; s = np.sin(a)
    p = dict(TREAD); p['handR'] = (.25 + .1 * s, 1.15, .05); p['elbowR'] = (.5, .5, -.1); p['palmR'] = (0, 0, 1); p['curlR'] = .1
    p['handL'] = (-.42, .3, .25); p['mouth'] = .8 * shout; p['brow'] = .7; p['eyes'] = 'wide'; p['head'] = (0, -.12)
    return p
