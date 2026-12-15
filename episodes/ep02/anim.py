"""Hero poses and motions. Roots are pelvis frames in the building (y up, +z forward of the body)."""
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1
import models as md
P_ = md.P_; mixp = pose_mix = md.pose_mix; STAND = md.STAND
STAND_Y = .955
SEATED = P_(lean=-.08, handR=(.16, .05, .52), handL=(-.2, .05, .5), elbowR=(.4, -.2, .1), elbowL=(-.4, -.2, .1), palmR=(0, -1, 0), palmL=(0, -1, 0),
            footR=(.13, -.48, .55), footL=(-.13, -.48, .5), kneeR=(.12, .3, .6), kneeL=(-.12, .3, .6), gripR=.1, gripL=.2, head=(.1, .05))
SEAT_Y = .52
ALARM = P_(SEATED, lean=-.15, head=(0, -.12), eyes=1.3, brow=1.0, mouth=.5, handR=(.22, .02, .42), handL=(-.24, .02, .4), gripR=.0, gripL=.0)
def run(ph, k=1.0, scared=1.0):
    """running cycle, ph in cycles."""
    a = 2 * np.pi * ph; s = np.sin(a); c = np.cos(a)
    def leg(sg):
        sw = s * sg
        z = .42 * sw * k; y = -.84 + .2 * max(0, c * sg) * k
        return (sg * .1, y, z), (sg * .11, -.42, .5 + .1 * max(0, sw)), (0, -.25 * max(0, -c * sg), 1)
    fR, kR, tR = leg(1); fL, kL, tL = leg(-1)
    return P_(lean=.32 * k, head=(0, -.15), footR=(.11, fR[1], fR[2]), footL=(-.11, fL[1], fL[2]), kneeR=kR, kneeL=(-.11, -.42, .5),
              toeR=tR, toeL=tL, handR=(.26, -.05 - .1 * s, -.25 * s + .15), handL=(-.26, -.05 + .1 * s, .25 * s + .15),
              elbowR=(.45, -.1, -.4), elbowL=(-.45, -.1, -.4), gripR=.8, gripL=.8, eyes=1.25 * scared + (1 - scared), brow=scared, mouth=.6 * scared, palmR=(-1, 0, 0), palmL=(1, 0, 0))
def run_y(ph, k=1.0): return STAND_Y - .04 * k + .05 * k * abs(np.cos(2 * np.pi * ph))
ALL4 = P_(lean=1.25, head=(0, -.5), handR=(.21, -.55, .58), handL=(-.21, -.55, .58), elbowR=(.4, 0, .3), elbowL=(-.4, 0, .3),
          palmR=(0, -1, .2), palmL=(0, -1, .2), gripR=0, gripL=0, footR=(.13, -.52, -.45), footL=(-.13, -.52, -.45),
          kneeR=(.13, -.4, .45), kneeL=(-.13, -.4, .45), toeR=(0, -.6, -1), toeL=(0, -.6, -1), eyes=1.2, brow=.9, mouth=.4)
ALL4_Y = .58
BRACE = P_(lean=.05, head=(0, -.18), handR=(.47, .38, .05), handL=(-.47, .38, .05), elbowR=(.7, .1, -.1), elbowL=(-.7, .1, -.1),
           palmR=(1, 0, 0), palmL=(-1, 0, 0), gripR=.1, gripL=.1, footR=(.2, -.83, .05), footL=(-.2, -.83, .0),
           kneeR=(.3, -.4, .6), kneeL=(-.3, -.4, .6), toeR=(.25, 0, 1), toeL=(-.25, 0, 1), eyes=1.3, brow=1.0, mouth=.5)
BRACE_Y = .92
KNEEL = P_(lean=.25, head=(0, .1), handR=(.28, -.3, .25), handL=(-.28, -.3, .25), elbowR=(.45, 0, 0), elbowL=(-.45, 0, 0),
           palmR=(0, -1, 0), palmL=(0, -1, 0), footR=(.13, -.48, -.5), footL=(-.13, -.48, -.5), kneeR=(.13, -.4, .5), kneeL=(-.13, -.4, .5),
           toeR=(0, -.5, -1), toeL=(0, -.5, -1), eyes=1.1, brow=.6)
KNEEL_Y = .55
# Turtle: on knees, chest down, one hand on the back of the neck, the other holding the desk leg (set per shot)
TURTLE = P_(lean=1.15, head=(0, .55), handL=(-.02, .28, .2), elbowL=(-.45, .4, .25), palmL=(0, -1, 0), gripL=.4,
            handR=(.32, -.28, .55), elbowR=(.5, -.05, .3), palmR=(-1, 0, 0), gripR=.95,
            footR=(.13, -.32, -.42), footL=(-.13, -.32, -.42), kneeR=(.15, -.3, .45), kneeL=(-.15, -.3, .45),
            toeR=(0, -.4, -1), toeL=(0, -.4, -1), eyes=.15, brow=1.0, mouth=.2)
TURTLE_Y = .38
HUG = P_(lean=.95, head=(0, .55), handR=(.12, .05, .42), handL=(-.12, .05, .42), elbowR=(.3, -.05, .4), elbowL=(-.3, -.05, .4),
         palmR=(-1, 0, 0), palmL=(1, 0, 0), gripR=.6, gripL=.6, footR=(.14, -.25, .3), footL=(-.14, -.25, .3),
         kneeR=(.15, .25, .45), kneeL=(-.15, .25, .45), eyes=1.1, brow=.9)
HUG_Y = .2
def root(x, y, z, yaw=0.0, pitch=0.0, roll=0.0): return chain(T(x, y, z), Ry(yaw), Rx(pitch), Rz(roll))
def jitter(t, q_int, amt=.03, seed=0):
    return np.array([noise1(t * 6, seed + 1), noise1(t * 6, seed + 2) * .5, noise1(t * 6, seed + 3)]) * amt * q_int
def blink(p, t, period=3.1, off=0.0):
    ph = (t + off) % period
    if ph < .12 and p.get('eyes', 1) > .3: p = dict(p); p['eyes'] = .1
    return p
