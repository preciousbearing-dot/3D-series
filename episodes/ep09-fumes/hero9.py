"""Ep09 hero: the series hero (Ep05/06/08 body with engine3d hands, Ep01 face) dressed for bed in a power cut:
red T-shirt (the one strong colour near the face, rule 16), grey-blue pyjama trousers, bare feet.
The younger brother is the same body at 0.84 scale in a yellow T-shirt. person(P, pose, kid=False) as hiker5.person."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(ROOT, 'episodes', 'ep05-forest'), os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, lerp
from engine3d.gl import Mat
import hero_rt as HR
import hiker5 as HK

TEE = Mat((.82, .1, .06), .85, wrap=.45); TEE_DK = Mat((.6, .06, .04), .85, wrap=.4)
TEE_K = Mat((.95, .72, .06), .85, wrap=.45); TEE_KDK = Mat((.75, .52, .03), .85, wrap=.4)
PJ = Mat((.2, .26, .36), .9, wrap=.4); PJ_DK = Mat((.14, .18, .26), .9, wrap=.35)
PJ_K = Mat((.12, .35, .3), .9, wrap=.4); PJ_KDK = Mat((.08, .25, .22), .9, wrap=.35)

def register(R): HK.register(R)

ZIP = Mat((.5, .5, .5), .5)
def person(P, pose, kid=False, screen=None):
    top, dk = (TEE_K, TEE_KDK) if kid else (TEE, TEE_DK)
    tr, trd = (PJ_K, PJ_KDK) if kid else (PJ, PJ_DK)
    HK.OM.update(shell=top, shellDk=top, shellHi=top, zip=ZIP, trou=tr, trouDk=trd)
    sk = HR.HM['skin']; old = (HK.OM['boot'], HK.OM['bootDk'], HK.OM['sole'], HK.OM['lace'], HK.GROUND)
    HK.OM['boot'] = HK.OM['bootDk'] = HK.OM['sole'] = HK.OM['lace'] = sk       # bare feet
    HK.GROUND = (lambda x, z: 0.0 * x) if not pose.get('freeFeet') else None
    try:
        it, info = HK.person(chain(P, S(.84)) if kid else P, pose, screen=screen, pack=None, whistle=None)
        it = [x for x in it if x[0] != 'torus' and x[2] is not ZIP and not (x[0] == 'rbox2' and x[2] is top and abs(np.linalg.det(x[1][:3, :3])) < 2e-4)]          # no rolled hood on a T-shirt
    finally:
        HK.OM['boot'], HK.OM['bootDk'], HK.OM['sole'], HK.OM['lace'], HK.GROUND = old
    return it, info

# ------------------------------------------------------------------ poses (P-local, pelvis root, +z forward)
LIE = dict(freeFeet=True, lean=0.0, footR=(.12, -.86, .05), footL=(-.12, -.86, .05), kneeR=(.13, -.43, .12), kneeL=(-.13, -.43, .12),
           handR=(.3, -.24, -.02), handL=(-.3, -.24, -.02), elbowR=(.45, 0, -.15), elbowL=(-.45, 0, -.15), palmR=(0, 0, -1), palmL=(0, 0, -1),
           curlR=.45, curlL=.45, head=(0, .05), look=(0, 0), eyes='shut', brow=.2, mouth=.05)
# sat up in bed, legs straight out under the duvet; one hand on the forehead
SITUP = dict(freeFeet=True, lean=-.12, footR=(.12, -.08, .86), footL=(-.12, -.08, .84), kneeR=(.13, -.02, .45), kneeL=(-.13, -.02, .45),
             handR=(.07, .86, .2), elbowR=(.4, .5, .25), palmR=(-.3, -.2, -1), curlR=.3,
             handL=(-.32, -.05, .3), elbowL=(-.5, .15, -.05), palmL=(0, -1, 0), curlL=.5,
             head=(.1, .12), look=(.1, -.05), eyes='squint', brow=.95, mouth=.25)
SITUP_LOOK = dict(SITUP, handR=(.3, -.05, .32), elbowR=(.5, .15, -.05), palmR=(0, -1, 0), curlR=.5, head=(-.2, 0), look=(-.4, .05), eyes='wide', brow=1.0, mouth=.3)
STAND = dict(HK.STAND)
WINDOW = dict(STAND, handR=(.25, .62, .5), elbowR=(.5, .2, .1), palmR=(0, 0, 1), curlR=.35, handL=(-.2, .55, .5), elbowL=(-.5, .2, .1), palmL=(0, 0, 1), curlL=.35,
              head=(0, -.05), eyes='open', brow=.7, mouth=.2)
SHAKE = dict(freeFeet=True, lean=.75, footR=(.13, -.55, .35), footL=(-.13, -.8, -.15), kneeR=(.15, -.15, .65), kneeL=(-.15, -.5, .35),
             handR=(.18, -.35, .62), elbowR=(.45, .05, .25), palmR=(0, -1, 0), curlR=.55, handL=(-.2, -.38, .6), elbowL=(-.45, .05, .25), palmL=(0, -1, 0), curlL=.55,
             head=(0, -.25), look=(0, -.2), eyes='wide', brow=1.0, mouth=.6)
PHONE = dict(HK.LOOK_PHONE, eyes='open', brow=.6, mouth=.35)
BREATHE = dict(STAND, lean=.08, handR=(.27, -.03, .06), elbowR=(.5, .2, -.3), curlR=.6,
               head=(0, .05), eyes='open', brow=.6, mouth=.5)
