"""Ep04 character: the ep02 person (face, hands, IK) dressed for bed: grey T-shirt, plaid pyjama trousers,
bare feet; no lanyard or shoes. Poses for every beat of the episode."""
import numpy as np
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain
import models as md

TEE = Mat((.30, .33, .36), .9, wrap=.5)
PJ = Mat((.16, .22, .36), .9, wrap=.4, pat=1, patP=(9.0, .35, 1, 1), pat2=(.1, .13, .22))
P_ = md.P_; mix = pose_mix = md.pose_mix
_DROP = {id(md.M['lanyard']), id(md.M['badge']), id(md.M['sole']), id(md.M['belt'])}

def person(P, pose, phone_light=None):
    out = []
    for it in md.person(P, pose, shirt=TEE, trousers=PJ):
        if id(it[2]) in _DROP: continue
        if it[2] is md.M['shoe']:   # bare foot: a smaller skin-coloured foot in place of the shoe
            out.append((it[0], it[1] @ S(.82, .62, .88), md.M['skin'])); continue
        out.append(it)
    return out

def root(x, y, z, yaw=0.0, pitch=0.0, roll=0.0): return chain(T(x, y, z), Ry(yaw), Rx(pitch), Rz(roll))
def W(P, p): return (P @ np.r_[np.asarray(p, float), 1.0])[:3]
def blink(p, t, period=3.3, off=0.0):
    a = (t + off) % period
    if a < .12: p = dict(p); p['eyes'] = p.get('eyes', 1.0) * (1 - np.sin(a / .12 * np.pi))
    return p

STAND_Y = .955
# lying on the back in bed: root pitched so the body runs along -z from a head at +z
LIE = P_(head=(0, .15), handR=(.25, -.3, .02), handL=(-.25, -.3, .05), elbowR=(.5, .0, -.2), elbowL=(-.5, .0, -.2),
         footR=(.1, -.88, .05), footL=(-.1, -.88, .05), kneeR=(.11, -.42, .3), kneeL=(-.11, -.42, .3), eyes=0.0, toeR=(0, -.3, 1), toeL=(0, -.3, 1))
# sitting bolt upright in bed, legs straight out under the duvet
SITUP = P_(lean=-.05, head=(0, -.05), handR=(.3, -.25, .2), handL=(-.3, -.25, .2), elbowR=(.5, 0, -.1), elbowL=(-.5, 0, -.1),
           footR=(.1, -.05, .88), footL=(-.1, -.05, .88), kneeR=(.11, .1, .45), kneeL=(-.11, .1, .45), toeR=(0, 1, .2), toeL=(0, 1, .2),
           eyes=1.3, brow=1.0, mouth=.35)
SIT_Y = .6
# standing, looking at the door, hands half up
TENSE = P_(lean=.05, head=(0, -.05), handR=(.24, -.12, .22), handL=(-.24, -.12, .22), elbowR=(.45, -.1, -.2), elbowL=(-.45, -.1, -.2),
           eyes=1.25, brow=.9, mouth=.2, gripR=.4, gripL=.4)
# reaching for the handle (right hand forward at handle height)
REACH = P_(TENSE, handR=(.12, .05, .62), elbowR=(.4, -.2, .2), palmR=(-1, 0, 0), gripR=.7)
# back of the hand flat on the door
BACKHAND = P_(TENSE, lean=.05, handR=(.02, .38, .5), elbowR=(.35, -.25, .1), palmR=(0, 0, -1), gripR=.05, head=(0, .08), eyes=1.2, brow=.7)
# kneeling, pushing a towel along the floor
KNEEL_PUSH = P_(lean=.7, head=(0, .35), handR=(.2, -.72, .45), handL=(-.2, -.72, .45), elbowR=(.4, -.3, .2), elbowL=(-.4, -.3, .2),
                palmR=(0, -1, 0), palmL=(0, -1, 0), footR=(.12, -.5, -.6), footL=(-.12, -.5, -.6), kneeR=(.13, -.55, .1), kneeL=(-.13, -.55, .1),
                toeR=(0, -1, -.3), toeL=(0, -1, -.3), eyes=1.1, brow=.8)
KNEEL_Y = .5
# crawling on hands and knees, head up
def crawl(ph, k=1.0):
    """hands-and-knees crawl (root pelvis ~.5 m up, facing +z); ph = gait phase"""
    s = np.sin(2 * np.pi * ph); c = np.cos(2 * np.pi * ph)
    return P_(KNEEL_PUSH, lean=.95, head=(0, .55), handR=(.19, -.5 + .05 * max(s, 0) * k, .62 + .12 * s * k), handL=(-.19, -.5 + .05 * max(-s, 0) * k, .62 - .12 * s * k),
              elbowR=(.4, -.2, .3), elbowL=(-.4, -.2, .3), gripR=.1, gripL=.1,
              kneeR=(.13, -.47 + .04 * max(-s, 0) * k, .05 - .1 * s * k), kneeL=(-.13, -.47 + .04 * max(s, 0) * k, .05 + .1 * s * k),
              footR=(.12, -.47, -.5 - .1 * s * k), footL=(-.12, -.47, -.5 + .1 * s * k), eyes=1.1, brow=.6, mouth=.15)
CRAWL_Y = .5
# at the window: left hand on the sill, right arm up waving the phone
def wave(t, k=1.0):
    s = np.sin(t * 7.0) * k
    return P_(head=(0, .2), handR=(.3 + .18 * s, .62, .22), elbowR=(.55, .15, .1), palmR=(0, 0, 1), gripR=.8,
              handL=(-.25, -.05, .45), elbowL=(-.5, -.1, 0), palmL=(0, -1, 0), eyes=1.15, brow=.8, mouth=.35)
# phone held up at the ear
CALL = P_(head=(.25, .05), handR=(.14, .58, .08), elbowR=(.45, .05, .25), palmR=(-1, 0, 0), gripR=.8,
          handL=(-.25, -.05, .45), elbowL=(-.5, -.1, 0), palmL=(0, -1, 0), eyes=1.1, brow=.6, mouth=.3)
# recoil from the door (A goes wrong): arms over the face
RECOIL = P_(lean=-.25, head=(.2, -.15), handR=(.08, .55, .25), handL=(-.1, .5, .28), elbowR=(.45, .2, .35), elbowL=(-.45, .2, .35),
            palmR=(0, 0, -1), palmL=(0, 0, -1), eyes=.4, brow=1.0, mouth=.6, footR=(.13, -.85, -.15), footL=(-.11, -.87, .12))

def hand_world(P, p, k='R'):
    return W(P, p['hand' + k])

def phone_items(P, p, light=False, k='R'):
    """phone in the hand; returns items and (pos, dir) of its flashlight"""
    wr = W(P, p['hand' + k]); fwd = P[:3, :3] @ np.array([0, .2, 1.0]); fwd /= np.linalg.norm(fwd)
    up = P[:3, :3] @ np.array([0, 1.0, 0])
    F = np.eye(4); F[:3, 3] = wr + up * .05
    it = [('rbox2', F @ chain(S(.075, .155, .01)), Mat((.02, .02, .025), .25))]
    if light:
        it.append(('sph', chain(T(*(wr + up * .1 - fwd * .01)), S(.012)), Mat((1, 1, 1), .2, emis=(60, 60, 55), shadow=False)))
    return it, (wr + up * .1, fwd)
