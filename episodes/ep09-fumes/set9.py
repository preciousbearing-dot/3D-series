"""Ep09 set: a bedroom at night during a power cut (Ep04's bedroom shell, bed, nightstand and wardrobe re-dressed),
the next room (a parlour beyond the bedroom door) where a portable generator runs, the cable that carries its power
under the door to one warm bulb, and a bungalow yard outside for the escape.

Coordinates as Ep04 house.py: metres, +y up, bedroom floor y=0, bedroom x -2..2, z -2..2.2, door in the z=-2 wall.
Parlour beyond the door: z -2.12..-5.6, x -3.6..3.2 (bigger than Ep04's hall, no stairs, no fire).
Yard: a separate set at YARD_X (the house front at z=0 of the yard frame, ground y=0)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(ROOT, 'episodes', 'ep04'), ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d import geo
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain
import house as Hs
from house import X0, X1, Z0, Z1, H, WALL_T, DOOR_X0, DOOR_W, DOOR_H, DOOR_CX, bx, box, wall_with_hole

M = dict(Hs.M)
M.update(
    # warmer, more lived-in colours than Ep04 (rule 16: one strong colour, warm key, little black)
    wall=Mat((.72, .62, .46), .9, wrap=.3, pat=3, patP=(1.6, .04, 1, 1)),
    wallPar=Mat((.42, .6, .62), .9, wrap=.3, pat=3, patP=(1.6, .04, 1, 1)),
    duvet=Mat((.08, .42, .5), .95, wrap=.55), sheet=Mat((.92, .9, .84), .9, wrap=.5),
    rug=Mat((.62, .2, .06), .98, wrap=.35, pat=1, patP=(2.2, .3, 1, 1), pat2=(.42, .12, .04)),
    curtain=Mat((.85, .52, .1), .95, wrap=.6),
    tile=Mat((.55, .5, .44), .35, wrap=.2, pat=2, patP=(1.0, .5, 1, 1), pat2=(.45, .4, .35)),
    genRed=Mat((.75, .06, .03), .32, wrap=.3), genYel=Mat((.95, .72, .05), .35, wrap=.3), genFrame=Mat((.03, .03, .035), .4),
    genMetal=Mat((.42, .43, .45), .3), genMuff=Mat((.62, .6, .58), .22), genBlack=Mat((.05, .05, .055), .55),
    cable=Mat((.02, .02, .022), .5), bulb=Mat((1, .86, .6), .3, emis=(55, 40, 20), shadow=False),
    bulbOff=Mat((.85, .82, .75), .2, alpha=.6, shadow=False), socket=Mat((.9, .88, .84), .5),
    sofa=Mat((.5, .12, .14), .9, wrap=.5), sofaDk=Mat((.36, .08, .1), .9, wrap=.45), table=Mat((.3, .19, .11), .45),
    tv=Mat((.02, .02, .025), .2), fanBlade=Mat((.85, .85, .88), .4, alpha=.92), fanBody=Mat((.9, .9, .92), .45),
    tee2=Mat((.95, .7, .05), .9, wrap=.45),
    # outside
    soil=Mat((.32, .2, .12), .95, pat=7, patP=(1.0, .4, 1, 1), pat2=(.24, .15, .09)),
    extWall=Mat((.82, .74, .6), .85, wrap=.3), roofZ=Mat((.36, .2, .15), .55, pat=11, patP=(4.0, .25, 1, 1)),
    porch=Mat((1, .85, .55), .3, emis=(30, 22, 10), shadow=False), winGlow=Mat((1, .7, .35), .4, emis=(4, 2.6, 1.1), shadow=False),
    fence=Mat((.6, .58, .55), .85), leaf=Mat((.05, .2, .06), .9, wrap=.5), trunk=Mat((.2, .13, .08), .9),
)

def register(R):
    Hs.register(R)
    R.mesh('cyl', lambda: geo.cylinder(1, 1, 24)); R.mesh('tor', lambda: geo.torus(1, .12, 40, 10))

# ------------------------------------------------------------------ bedroom (Ep04 shell, re-dressed)
BULB = np.array([.15, 2.05, .25])
def bedroom(t, door=.42, duvet_back=0.0, bulb_k=1.0, window_open=0.0, clock_mat=None):
    Hs.M.update({k: M[k] for k in ('wall', 'duvet', 'sheet', 'rug', 'curtain')})
    it = Hs.bedroom_shell() + Hs.door_items(door) + Hs.bed_items(duvet_back) + Hs.nightstand_items(clock_mat, lamp=False)
    it += [x for x in Hs.furniture_items(False) if x[2] is not Hs.M['chair']]
    # window: the right-hand pane swings in when he opens it
    if window_open > 0:
        it = [x for x in it if x[2] is not Hs.M['glass']]
        wz0 = Hs.WIN_Z - Hs.WIN_W / 2; wx = X0 - WALL_T / 2
        it.append(bx(wx - .01, wx + .01, Hs.WIN_Y0, Hs.WIN_Y0 + Hs.WIN_H, wz0, Hs.WIN_Z, Hs.M['glass']))
        P = chain(T(wx + .02, 0, Hs.WIN_Z + Hs.WIN_W / 2), Ry(-1.25 * window_open))
        it.append(('box', P @ chain(T(.0, Hs.WIN_Y0 + Hs.WIN_H / 2, -Hs.WIN_W / 4), S(.02, Hs.WIN_H, Hs.WIN_W / 2)), Hs.M['glass']))
        it.append(('box', P @ chain(T(.0, Hs.WIN_Y0 + Hs.WIN_H / 2, -.01), S(.05, Hs.WIN_H, .04)), Hs.M['frame']))
    # pendant bulb on its flex (fed by the generator)
    it.append(('cyl', chain(T(BULB[0], (H + BULB[1] + .08) / 2, BULB[2]), S(.006, (H - BULB[1] - .08) / 2, .006)), M['cable']))
    it.append(('cyl', chain(T(BULB[0], BULB[1] + .085, BULB[2]), S(.022, .03, .022)), M['genBlack']))
    it.append(('sph', chain(T(*BULB), S(.045, .055, .045)), M['bulb'].but(emis=(55 * bulb_k, 40 * bulb_k, 20 * bulb_k)) if bulb_k > .02 else M['bulbOff']))
    # extension cable: from under the door across the floor, up the wall to the bulb's flex
    xs = DOOR_CX - .25
    it.append(bx(xs - .008, xs + .008, .0, .016, Z0 + .02, Z0 + .9, M['cable']))
    it.append(bx(xs - .008, X1 - .05, .0, .016, Z0 + .89, Z0 + .91, M['cable']))
    it.append(bx(X1 - .07, X1 - .05, 0, H, Z0 + .89, Z0 + .91, M['cable']))
    it.append(bx(X1 - .12, X1 - .02, .25, .36, Z0 + .84, Z0 + .96, M['socket']))
    # a pedestal fan by the wardrobe, blades turning while the power is on
    fp = np.array([1.2, 0, -.55])
    it.append(('cyl', chain(T(fp[0], .02, fp[2]), S(.2, .02, .2)), M['fanBody']))
    it.append(('cyl', chain(T(fp[0], .55, fp[2]), S(.018, .55, .018)), M['fanBody']))
    hP = chain(T(fp[0], 1.12, fp[2]), Ry(-2.3))
    it.append(('sph', hP @ S(.07, .07, .09), M['fanBody']))
    for k in range(3):
        a = t * 22 * bulb_k + k * 2.094
        it.append(('sph', hP @ chain(T(0, 0, .1), Rz(a), T(.11, 0, 0), S(.11, .045, .008)), M['fanBlade']))
    it.append(('tor', hP @ chain(T(0, 0, .1), Rx(np.pi / 2), S(.24, .24, .24)), M['fanBody']))
    # sibling's mattress on the floor (he sleeps beside the bed)
    it.append(bx(-1.85, -1.05, .0, .16, -1.6, .3, M['sheet'], 'soft'))
    it.append(('soft', chain(T(-1.45, .2, .12), S(.6, .12, .3)), M['pillow']))
    return it

# ------------------------------------------------------------------ the next room (parlour) and the generator
PZ0, PZ1, PX0, PX1 = Z0 - WALL_T / 2, -5.6, -3.6, 3.2
GEN = np.array([1.55, 0, -3.35])      # generator on the parlour tiles, beyond the door, a little to the right
GEN_YAW = .5
MUFFLER = None
def parlour():
    it = [bx(PX0, PX1, -.05, 0, PZ1, PZ0, M['tile']), bx(PX0, PX1, H, H + .05, PZ1, PZ0, M['ceil'])]
    it += wall_with_hole('z', PZ1 - WALL_T / 2, PX0, PX1, 0, H, [(-1.0, .2, .9, 2.0)], M['wallPar'])   # window (shut: harmattan nights)
    it.append(bx(-1.0, .2, .9, 2.0, PZ1 - .02, PZ1 + .0, Hs.M['darkWin']))
    it.append(bx(PX1, PX1 + .1, 0, H, PZ1, PZ0, M['wallPar'])); it.append(bx(PX0 - .1, PX0, 0, H, PZ1, PZ0, M['wallPar']))
    it.append(bx(PX0, PX1, 0, .1, Z0 - WALL_T / 2 - .02, Z0 - WALL_T / 2, Hs.M['skirting']))
    # sofa, low table, TV on a stand (all dark: the power is out)
    it += [bx(-3.4, -1.6, .2, .5, -5.4, -4.6, M['sofa'], 'soft'), bx(-3.4, -1.6, .45, 1.0, -5.55, -5.3, M['sofaDk'], 'soft'),
           bx(-3.45, -3.2, .2, .75, -5.4, -4.6, M['sofaDk'], 'soft'), bx(-1.85, -1.6, .2, .75, -5.4, -4.6, M['sofaDk'], 'soft'),
           bx(-2.9, -1.9, .3, .36, -4.3, -3.7, M['table'], 'rbox2')]
    for sx in (-2.85, -1.95):
        for sz in (-4.25, -3.75): it.append(box(sx, .15, sz, .04, .3, .04, M['table']))
    it += [bx(2.0, 3.1, 0, .5, -5.5, -5.1, M['table'], 'rbox2'), bx(2.05, 3.05, .55, 1.15, -5.38, -5.34, M['tv'])]
    return it

def generator(t, running=1.0):
    """open-frame portable petrol generator (red tank, yellow panel, black tube frame, silver muffler)"""
    P = chain(T(*GEN), Ry(GEN_YAW)); it = []
    jig = .004 * running * np.sin(t * 95) ; P = P @ T(jig, abs(jig) * .5, 0)        # it shakes while it runs
    it.append(('rbox', P @ chain(T(.285, .3, -.08), Rz(.5 if running > .5 else -.5), S(.012, .045, .02)), M['genRed'] if running > .5 else M['genBlack']))   # engine switch
    L, Wd, Hh = .62, .46, .5
    for sx in (-1, 1):                                   # tube cage: four posts, top and bottom rails both ways
        for sz in (-1, 1):
            it.append(('cyl', P @ chain(T(sx * L / 2, Hh / 2, sz * Wd / 2), S(.018, Hh / 2, .018)), M['genFrame']))
        for y in (.03, Hh):
            it.append(('cyl', P @ chain(T(sx * L / 2, y, 0), Rx(np.pi / 2), S(.018, Wd / 2, .018)), M['genFrame']))
            it.append(('cyl', P @ chain(T(0, y, sx * Wd / 2), Rz(np.pi / 2), S(.018, L / 2, .018)), M['genFrame']))
    it.append(('rbox', P @ chain(T(0, Hh + .075, 0), S(L * .9, .15, Wd * .82)), M['genRed']))           # fuel tank on the cage
    it.append(('cyl', P @ chain(T(.12, Hh + .16, .04), S(.045, .025, .045)), M['genBlack']))            # fuel cap
    it.append(('rbox', P @ chain(T(0, .05, 0), S(L * .92, .04, Wd * .88)), M['genBlack']))             # base plate
    it.append(('rbox', P @ chain(T(-.1, .24, 0), S(.3, .34, .34)), M['genMetal']))                     # engine block
    it.append(('rbox', P @ chain(T(-.1, .43, .02), S(.2, .06, .2)), M['genBlack']))                    # air filter cover
    it.append(('cyl', P @ chain(T(-.1, .24, .19), Rx(np.pi / 2), S(.1, .03, .1)), M['genBlack']))       # recoil starter
    it.append(('rbox', P @ chain(T(.17, .25, 0), S(.2, .36, .36)), M['genYel']))                        # alternator / panel
    it.append(('box', P @ chain(T(.275, .27, 0), S(.006, .2, .26)), M['genBlack']))                     # panel face
    for dz in (-.07, .07): it.append(('cyl', P @ chain(T(.28, .24, dz), Rz(np.pi / 2), S(.025, .01, .025)), M['genFrame']))
    it.append(('box', P @ chain(T(.28, .33, 0), S(.006, .03, .1)), M['socket']))                       # label strip
    mp = (P @ np.array([-.24, .33, -.16, 1.0]))[:3]
    it.append(('cyl', chain(T(*mp), Ry(GEN_YAW), Rz(np.pi / 2), S(.06, .11, .06)), M['genMuff']))        # muffler
    # plug and cable to the bedroom door
    sp = (P @ np.array([.3, .2, .06, 1.0]))[:3]; dp = np.array([DOOR_CX - .25, .008, Z0 - .02])
    d = dp - sp; n = np.linalg.norm(d[[0, 2]])
    mid = (sp + dp) / 2; mid[1] = .008
    it.append(('box', chain(T(*mid), Ry(np.arctan2(d[0], d[2])), S(.016, .016, n)), M['cable']))
    exhaust = mp + (P[:3, :3] @ np.array([-.12, 0, 0]))
    return it, exhaust

# ------------------------------------------------------------------ outside: a bungalow yard at night
YARD = np.array([40.0, 0, 0])
def yard(t, gen_out=True, porch_k=1.0):
    o = YARD; it = []
    it.append(('ground', chain(T(o[0], 0, o[2] + 8), S(40, 1, 40)), M['soil']))
    # house front along x, facing +z, door at x=0
    it += [bx(o[0] - 6, o[0] + 6, 0, 3.0, o[2] - 6, o[2] - .2, M['extWall'])]
    it.append(('box', chain(T(o[0], 3.35, o[2] - 3.0), S(12.6, .14, 7.0)), M['roofZ']))
    it.append(bx(o[0] - .5, o[0] + .5, 0, 2.1, o[2] - .22, o[2] - .19, Hs.M['doorW']))
    for wx in (-3.2, 3.2):
        it.append(bx(o[0] + wx - .7, o[0] + wx + .7, 1.0, 2.1, o[2] - .2, o[2] - .17, M['winGlow'].but(emis=(.6, .4, .2))))
    it.append(('sph', chain(T(o[0] + .8, 2.35, o[2] - .1), S(.06)), M['porch'].but(emis=(30 * porch_k, 22 * porch_k, 10 * porch_k))))
    it.append(bx(o[0] - 1.3, o[0] + 1.3, 0, .12, o[2] - .2, o[2] + 1.0, Hs.M['kerb']))     # front step
    # wall fence and a tree
    it.append(bx(o[0] - 10, o[0] + 10, 0, 1.6, o[2] + 12, o[2] + 12.25, M['fence']))
    it.append(('cyl', chain(T(o[0] - 6.5, 1.5, o[2] + 7), S(.18, 1.5, .18)), M['trunk']))
    it.append(('sph', chain(T(o[0] - 6.5, 3.6, o[2] + 7), S(1.8, 1.4, 1.8)), M['leaf']))
    return it

GEN_YARD = YARD + np.array([5.2, 0, 6.5])     # where the generator belongs: outside, ~6 m (20 ft) from the house
