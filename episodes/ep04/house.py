"""Ep04 set: a two-storey family house at night. Upstairs bedroom (bed, nightstand + alarm clock, smoke alarm,
door to the hall, window over the street), the upstairs hall that fills with smoke from the stairwell (fire
downstairs), the street-side exterior, and a cut-away "fire test" pair of bedrooms.

Coordinates: metres, +y up. Bedroom floor y=0. Bedroom x -2..2, z -2..2.2, ceiling 2.5.
Door in the z=-2 wall (hinge at x=DOOR_X0, swings into the room). Hall beyond the door, z -2.12..-3.5.
Window in the x=-2 wall facing the street (-x). Ground floor (y -3..0) is where the fire is."""
import numpy as np
from engine3d import geo
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain

X0, X1, Z0, Z1, H = -2.0, 2.0, -2.0, 2.2, 2.5
WALL_T = .12
DOOR_X0, DOOR_W, DOOR_H = .62, .86, 2.05          # hinge x, width, height
DOOR_CX = DOOR_X0 + DOOR_W / 2
WIN_Z, WIN_W, WIN_Y0, WIN_H = .55, 1.15, .95, 1.2  # window in x=X0 wall
HALL_Z0, HALL_Z1, HALL_X0, HALL_X1 = Z0 - WALL_T, -3.55, -5.2, 3.2
STAIR_X = -4.3                                     # stair opening at the west end of the hall (fire glow from below)
GROUND_Y = -3.0

M = dict(
    wall=Mat((.58, .6, .63), .9, wrap=.3, pat=3, patP=(1.6, .04, 1, 1)),
    wallHall=Mat((.62, .58, .52), .9, wrap=.3, pat=3, patP=(1.6, .04, 1, 1)),
    ceil=Mat((.8, .8, .79), .95, wrap=.35),
    floor=Mat((.42, .28, .17), .45, wrap=.2, pat=2, patP=(1.6, .55, 1, 1), pat2=(.27, .17, .1)),
    rug=Mat((.30, .09, .08), .98, wrap=.35, pat=1, patP=(2.2, .3, 1, 1), pat2=(.2, .06, .06)),
    skirting=Mat((.86, .85, .82), .5), trim=Mat((.9, .89, .86), .45),
    doorW=Mat((.88, .87, .84), .45, wrap=.25), steel=Mat((.7, .7, .72), .22),
    duvet=Mat((.22, .32, .45), .95, wrap=.55), sheet=Mat((.85, .86, .88), .9, wrap=.5), pillow=Mat((.9, .9, .92), .9, wrap=.55),
    bedwood=Mat((.25, .16, .1), .5, pat=2, patP=(2.0, .5, 1, 1), pat2=(.17, .1, .06)),
    stand=Mat((.34, .22, .13), .45, pat=2, patP=(2.4, .5, 1, 1), pat2=(.22, .14, .08)),
    lampShade=Mat((.85, .8, .7), .9, wrap=.6), lampBase=Mat((.15, .15, .16), .4),
    clockBody=Mat((.04, .04, .045), .35), plasticW=Mat((.92, .92, .9), .5), led=Mat((1, .1, .08), .3, emis=(30, 2, 1), shadow=False),
    glass=Mat((.12, .16, .2), .03, alpha=.16, shadow=False), frame=Mat((.92, .92, .9), .4),
    curtain=Mat((.55, .5, .42), .95, wrap=.6), towel=Mat((.85, .78, .55), .98, wrap=.6),
    wardrobe=Mat((.75, .73, .7), .5, wrap=.25), book=Mat((.5, .12, .1), .7), picture=Mat((.2, .3, .35), .4),
    chair=Mat((.2, .2, .22), .6), phone=Mat((.02, .02, .025), .25),
    ext=Mat((.42, .45, .47), .85, wrap=.25, pat=10, patP=(5.5, .15, 1, 1)), extTrim=Mat((.86, .86, .84), .5),
    roof=Mat((.13, .12, .12), .8, pat=11, patP=(4.0, .25, 1, 1)), lawn=Mat((.06, .09, .05), .95, pat=7, patP=(1.0, .4, 1, 1), pat2=(.04, .05, .03)),
    road=Mat((.035, .035, .04), .85), kerb=Mat((.3, .3, .3), .8), bush=Mat((.04, .08, .04), .9, wrap=.5),
    glowWin=Mat((1, .5, .15), .5, emis=(6, 2.2, .5), shadow=False), darkWin=Mat((.02, .025, .035), .1),
    stairGlow=Mat((1, .45, .12), .5, emis=(9, 3.2, .7), shadow=False), black=Mat((.01, .01, .01), .9),
    truck=Mat((.55, .03, .02), .35), truckDark=Mat((.05, .05, .05), .5),
    sirenR=Mat((1, .1, .05), .3, emis=(40, 3, 1), shadow=False), sirenB=Mat((.1, .3, 1), .3, emis=(2, 6, 40), shadow=False),
    char=Mat((.05, .04, .035), .95), therm=Mat((.9, .9, .9), .3),
)

def register(R):
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1))
    R.mesh('rbox', lambda: geo.rounded_box(.5, .5, .5, .12, 4))
    R.mesh('rbox2', lambda: geo.rounded_box(.5, .5, .5, .04, 3))
    R.mesh('soft', lambda: geo.rounded_box(.5, .5, .5, .2, 6))
    R.mesh('sph', lambda: geo.sphere(1, 28, 18)); R.mesh('sphLo', lambda: geo.sphere(1, 10, 7))
    R.mesh('cyl', lambda: geo.cylinder(1, 1, 24)); R.mesh('cone', lambda: geo.cylinder(1, 1, 24, r2=.62))
    R.mesh('quad', lambda: geo.quad_xy(1, 1)); R.mesh('ground', lambda: geo.plane(1, 1, 8, 8))
    def duvet_shape(p):   # soft lumpy top
        p = p.copy(); top = p[:, 1] > 0
        p[top, 1] += .06 * np.sin(p[top, 0] * 9) * np.sin(p[top, 2] * 6) + .04 * np.cos(p[top, 2] * 11)
        return p
    R.mesh('duvet', lambda: geo.rounded_box(.5, .5, .5, .18, 8, shape=duvet_shape))

def box(cx, cy, cz, sx, sy, sz, mat, key='box'):
    return (key, chain(T(cx, cy, cz), S(sx, sy, sz)), mat)

def bx(x0, x1, y0, y1, z0, z1, mat, key='box'):
    return box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), mat, key)

# ------------------------------------------------------------------ bedroom shell
def wall_with_hole(axis, c, a0, a1, y0, y1, holes, mat, t=WALL_T):
    """Wall plane at x=c (axis 'x') or z=c (axis 'z'), spanning a0..a1 along the other axis and y0..y1,
    minus rectangular holes [(h0, h1, hy0, hy1)]."""
    out = []; cuts = sorted(holes)
    def piece(p0, p1, q0, q1):
        if p1 - p0 < 1e-3 or q1 - q0 < 1e-3: return
        if axis == 'x': out.append(bx(c - t / 2, c + t / 2, q0, q1, p0, p1, mat))
        else: out.append(bx(p0, p1, q0, q1, c - t / 2, c + t / 2, mat))
    p = a0
    for h0, h1, hy0, hy1 in cuts:
        piece(p, h0, y0, y1); piece(h0, h1, y0, hy0); piece(h0, h1, hy1, y1); p = h1
    piece(p, a1, y0, y1)
    return out

def bedroom_shell(ceiling=True, x_off=0.0, door_hole=True, hall_side=True):
    it = []
    it.append(bx(X0, X1, -.05, 0, Z0, Z1, M['floor']))
    if ceiling: it.append(bx(X0, X1, H, H + .05, Z0, Z1, M['ceil']))
    it += wall_with_hole('z', Z0, X0 - WALL_T / 2, X1 + WALL_T / 2, 0, H, [(DOOR_X0, DOOR_X0 + DOOR_W, 0, DOOR_H)] if door_hole else [], M['wall'])
    it += wall_with_hole('z', Z1 + WALL_T / 2, X0 - WALL_T, X1 + WALL_T, 0, H, [], M['wall'])
    it += wall_with_hole('x', X0 - WALL_T / 2, Z0, Z1, 0, H, [(WIN_Z - WIN_W / 2, WIN_Z + WIN_W / 2, WIN_Y0, WIN_Y0 + WIN_H)], M['wall'])
    it += wall_with_hole('x', X1 + WALL_T / 2, Z0, Z1, 0, H, [], M['wall'])
    # skirting + door frame
    for z0, z1 in ((Z0 + WALL_T / 2, Z0 + WALL_T / 2 + .02),):
        it.append(bx(X0, DOOR_X0 - .05, 0, .1, z0, z1, M['skirting'])); it.append(bx(DOOR_X0 + DOOR_W + .05, X1, 0, .1, z0, z1, M['skirting']))
    it.append(bx(X0 + .0, X0 + .02, 0, .1, Z0, Z1, M['skirting'])); it.append(bx(X1 - .02, X1, 0, .1, Z0, Z1, M['skirting']))
    fz = Z0 + WALL_T / 2 + .015
    it.append(bx(DOOR_X0 - .07, DOOR_X0, 0, DOOR_H + .07, Z0 - WALL_T / 2 - .01, fz, M['trim']))
    it.append(bx(DOOR_X0 + DOOR_W, DOOR_X0 + DOOR_W + .07, 0, DOOR_H + .07, Z0 - WALL_T / 2 - .01, fz, M['trim']))
    it.append(bx(DOOR_X0 - .07, DOOR_X0 + DOOR_W + .07, DOOR_H, DOOR_H + .07, Z0 - WALL_T / 2 - .01, fz, M['trim']))
    # window frame, glass, sill, curtains
    wz0, wz1 = WIN_Z - WIN_W / 2, WIN_Z + WIN_W / 2; wx = X0 - WALL_T / 2
    for a, b, c, d in ((wz0 - .05, wz0, WIN_Y0 - .05, WIN_Y0 + WIN_H + .05), (wz1, wz1 + .05, WIN_Y0 - .05, WIN_Y0 + WIN_H + .05),
                       (wz0, wz1, WIN_Y0 - .05, WIN_Y0), (wz0, wz1, WIN_Y0 + WIN_H, WIN_Y0 + WIN_H + .05), (WIN_Z - .025, WIN_Z + .025, WIN_Y0, WIN_Y0 + WIN_H)):
        it.append(bx(wx - .03, wx + .09, c, d, a, b, M['frame']))
    it.append(bx(wx - .01, wx + .01, WIN_Y0, WIN_Y0 + WIN_H, wz0, wz1, M['glass']))
    it.append(bx(X0, X0 + .2, WIN_Y0 - .07, WIN_Y0 - .03, wz0 - .1, wz1 + .1, M['frame']))
    for s in (-1, 1):
        cz = WIN_Z + s * (WIN_W / 2 + .22)
        it.append(('soft', chain(T(X0 + .12, 1.25, cz), S(.08, 2.45, .42)), M['curtain']))
    it.append(bx(X0 + .1, X0 + .13, 2.4, 2.43, wz0 - .5, wz1 + .5, M['steel']))
    return [(k, chain(T(x_off, 0, 0), m), mt) for k, m, mt in it] if x_off else it

def door_items(angle, x_off=0.0):
    """angle 0 = shut; positive swings into the room (towards +z)."""
    P = chain(T(DOOR_X0 + x_off, 0, Z0 + .01), Ry(-angle))
    it = [('rbox2', P @ chain(T(DOOR_W / 2, DOOR_H / 2, 0), S(DOOR_W - .01, DOOR_H - .01, .045)), M['doorW'])]
    for py in (.55, 1.45):   # raised panels both sides
        for sz in (.03, -.03):
            it.append(('rbox2', P @ chain(T(DOOR_W / 2, py, sz), S(DOOR_W - .24, .72, .012)), M['doorW']))
    for sz in (1, -1):
        it.append(('cyl', P @ chain(T(DOOR_W - .09, 1.0, sz * .045), Rx(1.5708), S(.028, .03, .028)), M['steel']))
        it.append(('rbox', P @ chain(T(DOOR_W - .14, 1.0, sz * .075), S(.12, .025, .025)), M['steel']))
    return it

def handle_world(angle=0.0, side=1):
    P = chain(T(DOOR_X0, 0, Z0 + .01), Ry(-angle))
    return (P @ np.array([DOOR_W - .14, 1.0, side * .075, 1.0]))[:3]

def door_face_point(u, v, angle=0.0, side=1):
    """point on the room-side door face, u 0..1 across (hinge->latch), v metres up"""
    P = chain(T(DOOR_X0, 0, Z0 + .01), Ry(-angle))
    return (P @ np.array([u * DOOR_W, v, side * .03, 1.0]))[:3]

BED = dict(x=-.55, z=1.15, w=1.5, l=2.05, top=.58)    # head at +z (against Z1)
def bed_items(duvet_back=0.0, x_off=0.0):
    b = BED; x, z = b['x'] + x_off, b['z']
    it = [bx(x - b['w'] / 2, x + b['w'] / 2, .08, .32, z - b['l'] / 2, z + b['l'] / 2, M['bedwood'], 'rbox2'),
          bx(x - b['w'] / 2 - .03, x + b['w'] / 2 + .03, 0, 1.15, Z1 - .08, Z1 - .02, M['bedwood'], 'rbox2'),   # headboard
          bx(x - b['w'] / 2 + .02, x + b['w'] / 2 - .02, .32, .5, z - b['l'] / 2 + .02, z + b['l'] / 2 - .02, M['sheet'], 'soft')]
    for s in (-1, 1):
        it.append(('soft', chain(T(x + s * .36, .56, Z1 - .32), Rx(-.25), S(.62, .16, .38)), M['pillow']))
    # duvet: folded back by duvet_back (0..1) from the head end
    dl = b['l'] * (.78 - .45 * duvet_back); dz = z - b['l'] / 2 + dl / 2 - .02
    it.append(('duvet', chain(T(x, .52, dz), S(b['w'] + .08, .14, dl)), M['duvet']))
    if duvet_back > .05:
        it.append(('duvet', chain(T(x, .62, dz + dl / 2 + .12), Rx(-.4 * duvet_back), S(b['w'] + .04, .1, .3)), M['duvet']))
    for sx in (-1, 1):
        for sz in (-1, 1):
            it.append(box(x + sx * (b['w'] / 2 - .06), .04, z + sz * (b['l'] / 2 - .06), .07, .08, .07, M['bedwood']))
    return it

NIGHT = np.array([.62, 0, 1.85])
CLOCK = NIGHT + np.array([-.08, .62, -.02])
CLOCK_YAW = 1.76 - np.pi    # face turned toward the S2 camera
def nightstand_items(clock_mat=None, phone_on_stand=True, lamp=True):
    n = NIGHT; it = [bx(n[0] - .25, n[0] + .25, 0, .55, n[2] - .2, n[2] + .2, M['stand'], 'rbox2'),
                     bx(n[0] - .22, n[0] + .22, .3, .31, n[2] - .21, n[2] - .2, M['steel'])]
    it.append(('rbox2', chain(T(*CLOCK), Ry(CLOCK_YAW), S(.16, .075, .07)), M['clockBody']))
    if clock_mat is not None:
        it.append(('quad', chain(T(*(CLOCK + .036 * np.array([np.sin(CLOCK_YAW + np.pi), 0, np.cos(CLOCK_YAW + np.pi)]))), Ry(CLOCK_YAW + np.pi), S(.13, .05, 1)), clock_mat))
    if lamp:
        it.append(('cyl', chain(T(n[0] + .1, .56, n[2] + .05), S(.07, .03, .07)), M['lampBase']))
        it.append(('cyl', chain(T(n[0] + .1, .7, n[2] + .05), S(.012, .28, .012)), M['lampBase']))
        it.append(('cone', chain(T(n[0] + .1, .9, n[2] + .05), S(.16, .2, .16)), M['lampShade']))
    if phone_on_stand:
        it.append(('rbox2', chain(T(n[0] - .12, .56, n[2] - .08), Ry(.2), S(.075, .009, .155)), M['phone']))
    return it

SMOKE_ALARM = np.array([.25, H - .03, -.2])
def smoke_alarm_items(blink):
    p = SMOKE_ALARM
    it = [('cyl', chain(T(p[0], p[1], p[2]), S(.075, .035, .075)), M['plasticW']),
          ('cyl', chain(T(p[0], p[1] - .025, p[2]), S(.05, .02, .05)), M['plasticW'])]
    if blink > 0: it.append(('sph', chain(T(p[0] + .045, p[1] - .03, p[2]), S(.008)), M['led'].but(emis=(30 * blink, 2 * blink, blink))))
    return it

CHAIR = np.array([-1.45, 0, -1.25])
def furniture_items(towel_on_chair=True):
    it = [bx(1.35, 1.98, 0, 2.1, .2, 1.4, M['wardrobe'], 'rbox2'), bx(1.34, 1.35, .1, 2.0, .79, .81, M['trim']),
          bx(X0 + .02, X0 + .04, 1.5, 2.0, -1.2, -.6, M['trim']), bx(X0 + .04, X0 + .045, 1.55, 1.95, -1.15, -.65, M['picture']),
          ('rbox2', chain(T(-.3, .005, .1), S(2.2, .012, 1.4)), M['rug'])]
    c = CHAIR
    it += [bx(c[0] - .22, c[0] + .22, .42, .47, c[2] - .22, c[2] + .22, M['chair'], 'rbox2'),
           bx(c[0] - .22, c[0] - .18, .47, .95, c[2] - .22, c[2] + .22, M['chair'], 'rbox2')]
    for sx in (-1, 1):
        for sz in (-1, 1): it.append(box(c[0] + sx * .18, .21, c[2] + sz * .18, .035, .42, .035, M['chair']))
    if towel_on_chair: it.append(('soft', chain(T(c[0] - .12, .75, c[2]), Rz(.1), S(.08, .5, .4)), M['towel']))
    return it

def towel_on_floor(u=1.0):
    """towel pushed into the door gap (u 0 crumpled near chair .. 1 rolled along the gap)"""
    x = DOOR_CX; z = Z0 + .09
    return [('soft', chain(T(x, .05, z), Rz(1.5708), S(.11, DOOR_W * .98, .12)), M['towel'])]

# ------------------------------------------------------------------ hallway
def hall_items(doors=True):
    it = [bx(HALL_X0, HALL_X1, -.05, 0, HALL_Z1, HALL_Z0, M['floor']), bx(HALL_X0, HALL_X1, H, H + .05, HALL_Z1, HALL_Z0, M['ceil'])]
    it += wall_with_hole('z', HALL_Z1 - WALL_T / 2, HALL_X0, HALL_X1, 0, H, [(-1.2, -.35, 0, DOOR_H), (1.4, 2.25, 0, DOOR_H)], M['wallHall'])
    it.append(bx(HALL_X1, HALL_X1 + .1, 0, H, HALL_Z1, HALL_Z0, M['wallHall']))
    # stairwell opening: a hole in the floor at the west end, glowing from below
    it.append(bx(STAIR_X - .9, STAIR_X + .9, -.03, -.02, HALL_Z1, HALL_Z0, M['stairGlow']))
    it.append(bx(STAIR_X + .9, STAIR_X + .95, 0, 1.0, HALL_Z1 + .05, HALL_Z0 - .05, M['trim']))   # banister post
    it.append(bx(STAIR_X - .9, STAIR_X + .95, .95, 1.0, HALL_Z0 - .08, HALL_Z0 - .03, M['bedwood']))
    for i in range(9): it.append(bx(STAIR_X - .85 + i * .21, STAIR_X - .83 + i * .21, 0, .95, HALL_Z0 - .07, HALL_Z0 - .04, M['trim']))
    it.append(bx(HALL_X0 - .1, HALL_X0, 0, H, HALL_Z1, HALL_Z0, M['wallHall']))
    if doors:
        for x0 in (-1.2, 1.4):
            it.append(bx(x0, x0 + .85, 0, DOOR_H, HALL_Z1 - .02, HALL_Z1 + .02, M['doorW'], 'rbox2'))
            it.append(('cyl', chain(T(x0 + .75, 1.0, HALL_Z1 + .05), Rx(1.5708), S(.028, .03, .028)), M['steel']))
    # pictures along the hall
    for x in (-2.6, .2, 2.6):
        it.append(bx(x - .3, x + .3, 1.35, 1.8, HALL_Z1 + .02, HALL_Z1 + .045, M['trim']))
        it.append(bx(x - .26, x + .26, 1.39, 1.76, HALL_Z1 + .045, HALL_Z1 + .05, M['picture']))
    # the far side of the bedroom wall (hall face) gets a skirting
    it.append(bx(HALL_X0, HALL_X1, 0, .1, Z0 - WALL_T / 2 - .02, Z0 - WALL_T / 2, M['skirting']))
    return it

# ------------------------------------------------------------------ exterior (street side, looking +x at the house)
EXT_X = X0 - WALL_T                  # outer face of the bedroom's window wall
def exterior_items(fire_k=1.0, truck_x=None):
    it = []; xf = EXT_X
    # facade with window holes: upstairs bedroom window + two others; downstairs three windows (glowing)
    holes_up = [(WIN_Z - WIN_W / 2, WIN_Z + WIN_W / 2, WIN_Y0, WIN_Y0 + WIN_H), (-3.6, -2.5, WIN_Y0, WIN_Y0 + WIN_H), (3.0, 4.1, WIN_Y0, WIN_Y0 + WIN_H)]
    it += wall_with_hole('x', xf - .06, -5.5, 5.5, 0, H + .3, holes_up, M['ext'], t=.12)
    holes_dn = [(-4.0, -2.6, -2.1, -.8), (-1.2, .2, -2.1, -.8), (1.6, 2.4, GROUND_Y, -.9), (3.0, 4.4, -2.1, -.8)]
    it += wall_with_hole('x', xf - .06, -5.5, 5.5, GROUND_Y, 0, holes_dn, M['ext'], t=.12)
    for (a, b, c, d) in holes_dn:
        it.append(bx(xf + .25, xf + .3, c, d, a, b, M['glowWin'].but(emis=(6 * fire_k, 2.2 * fire_k, .5 * fire_k)) if (a, b) != (1.6, 2.4) else M['doorW']))
    for (a, b, c, d) in holes_up[1:]:
        it.append(bx(xf + .25, xf + .3, c, d, a, b, M['darkWin']))
    it.append(bx(xf - .14, xf - .1, -.06, .06, -5.6, 5.6, M['extTrim']))        # floor band
    # roof: gable, ridge along z at the middle of the house depth
    ang = .44; half = 4.75; ln = half / np.cos(ang) + .35
    for s in (-1, 1):
        cx = xf + half + s * (half / 2 - .15)
        it.append(('box', chain(T(cx, H + .3 + half * np.tan(ang) / 2 + .02, 0), Rz(-s * ang), S(ln, .14, 11.6)), M['roof']))
    it.append(bx(xf - .2, xf + 8.8, H + .25, H + .32, -5.8, 5.8, M['extTrim']))
    # ground, path, road, kerb, bushes
    it.append(('ground', chain(T(xf - 9, GROUND_Y, 0), S(18, 1, 40)), M['lawn']))
    it.append(bx(xf - 30, xf - 11, GROUND_Y - .02, GROUND_Y + .005, -30, 30, M['road']))
    it.append(bx(xf - 11.2, xf - 10.8, GROUND_Y, GROUND_Y + .12, -30, 30, M['kerb']))
    it.append(bx(xf - 11, xf, GROUND_Y + .005, GROUND_Y + .02, 1.7, 2.3, M['kerb']))
    for z in (-4.5, -3.2, 3.5, 4.8):
        it.append(('sphLo', chain(T(xf - .7, GROUND_Y + .35, z), S(.75, .55, .6)), M['bush']))
    if truck_x is not None:
        tx = truck_x
        it.append(bx(xf - 15.5, xf - 13.0, GROUND_Y + .35, GROUND_Y + 3.1, tx - 4.0, tx + 4.0, M['truck'], 'rbox2'))
        it.append(bx(xf - 15.6, xf - 12.9, GROUND_Y + .1, GROUND_Y + .8, tx - 4.1, tx + 4.1, M['truckDark'], 'rbox2'))
        for k, dz in enumerate((-.6, -.2, .2, .6)):
            it.append(box(xf - 14.25, GROUND_Y + 3.2, tx + 3.2 + dz, .25, .14, .18, M['sirenR'] if k % 2 == 0 else M['sirenB']))
    return it

# ------------------------------------------------------------------ "fire test" cut-away: two bedrooms side by side
TEST_OFF = 5.2   # second room offset along x
def test_rooms(open_k=1.0):
    it = bedroom_shell(ceiling=False) + door_items(0.0) + bed_items() + nightstand_items(lamp=False) + furniture_items()
    it += bedroom_shell(ceiling=False, x_off=TEST_OFF) + door_items(1.35 * open_k, x_off=TEST_OFF)
    it += [(k, chain(T(TEST_OFF, 0, 0), m), mt) for k, m, mt in bed_items() + nightstand_items(lamp=False) + furniture_items()]
    # shared hallway strip behind both rooms
    it.append(bx(X0 - .3, X1 + TEST_OFF + .3, -.05, 0, HALL_Z1, HALL_Z0, M['floor']))
    return it
