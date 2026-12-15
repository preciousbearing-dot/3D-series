"""Office state at any quake time q: sets up the physics once (cached), returns draw items."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import numpy as np, os
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
import models as md, physics as ph
DH = md.DESK_H
PROPS = [  # name, local pos on desk (x, z), half extents, mass, mu, kind
    ('mon', (0, -.2), (.30, .22, .07), 6.0, .32), ('mug', (.5, .08), (.042, .05, .042), .35, .22),
    ('kbd', (0, .14), (.22, .012, .07), .6, .3), ('books', (-.5, .12), (.11, .045, .15), 1.6, .26),
    ('plant', (-.55, -.22), (.07, .13, .07), 1.0, .28)]
TILES = [(-1.2, 1.6, 9.6), (-.3, -.6, 12.3), (-2.4, -.4, 14.1), (4.2, 5.4, 15.2), (3.6, 4.9, 16.4), (.8, 2.4, 18.8),
         (-3.6, 2.2, 21.0), (2.6, -1.8, 24.4), (-1.9, .2, 27.2), (4.7, 5.2, 11.0)]
def desk_frame(i, sp=None, yaw=0.0):
    x, z, a = md.DESKS[i]
    if sp is not None: x, z = sp
    return chain(T(x, 0, z), Ry(a + yaw))

def setup():
    bodies, sliders, pend = [], [], []
    for i, (x, z, a) in enumerate(md.DESKS):
        sliders.append(dict(name=f'desk{i}', pos=(x, z), mass=40, mus=(.36 if i == 0 else .40 + .017 * ((i * 5) % 7)), muk=(.22 if i == 0 else .27 + .012 * ((i * 3) % 5)), half=(md.DESK_W / 2, md.DESK_D / 2), top=DH, yaw=0.0, tether=.9, spin=.03))
    for i, (x, z, a) in enumerate(md.DESKS):
        D = desk_frame(i)
        for nm, (lx, lz), h, mass, mu in PROPS:
            if nm == 'plant' and i % 2: continue
            p = md.W(D, (lx, DH + h[1] + .001, lz))
            bodies.append(dict(name=f'{nm}{i}', half=h, pos=p, yaw=a + .05 * np.sin(i * 3 + len(nm)), mass=mass, mu=mu * (1 + .12 * np.sin(i * 7.1 + mass)), release=1.0 + .05 * i, on=i))
    for i, (x, z, a) in enumerate(md.DESKS):
        C = desk_frame(i) @ T(0, 0, .78)
        sliders.append(dict(name=f'chair{i}', pos=tuple(md.W(C, (0, 0, 0))[[0, 2]]), mass=12, mus=.05 + .013 * ((i * 3) % 5), muk=.035 + .01 * ((i * 2) % 3), half=(.24, .24), top=.0, yaw=0.0, tether=.9 + .15 * (i % 3), spin=.8 + .3 * (i % 4)))
    for j, (x, z, q0) in enumerate(TILES):
        bodies.append(dict(name=f'tile{j}', half=(.29, .008, .29), pos=(x, 2.83, z), yaw=0, mass=.9, mu=.7, release=q0, on=None))
    for lx, lz in md.LIGHTS: pend.append(dict(name='light', L=.46))
    return bodies, sliders, pend

BODIES, SLIDERS, PEND = setup()
CACHE = os.path.join(ROOT, 'episodes/ep02/sim.npz')
TR = None
def track():
    global TR
    if TR is None: TR = ph.Track(ph.simulate(BODIES, SLIDERS, PEND, cache=CACHE))
    return TR

SCREENS = []
def office_items(q, monitors_on=True, lights_on=1.0, skip_desk=(), skip_bodies=(), shift=None, light_flick=None):
    tr = track(); it = []; shift = shift or {}
    nd = len(md.DESKS)
    for i in range(nd):
        if i in skip_desk: continue
        p, y = tr.slider(i, q); it += md.desk_items(shift.get(i, np.eye(4)) @ desk_frame(i, p, y))
    for i in range(nd):
        p, y = tr.slider(nd + i, q); x, z, a = md.DESKS[i]
        it += md.chair_items(shift.get(nd + i, np.eye(4)) @ chain(T(p[0], 0, p[1]), Ry(a + np.pi + y + .2 * np.sin(i))))
    for k, b in enumerate(BODIES):
        if b['name'] in skip_bodies: continue
        Mb = tr.body(k, q); nm = b['name']
        if b.get('on') in shift: Mb = shift[b['on']] @ Mb
        if nm.startswith('mon'):
            it += md.monitor_items(Mb @ T(0, .04, .02), on=monitors_on, mat=SCREENS[int(nm[3:]) % len(SCREENS)] if SCREENS else None)
            it += [('box', Mb @ chain(T(0, -.2, -.01), S(.22, .012, .14)), md.M['black']), ('box', Mb @ chain(T(0, -.1, -.04), S(.05, .2, .025)), md.M['black'])]
        elif nm.startswith('mug'): it += md.mug_items(Mb @ T(0, -.05, 0), [md.M['mugW'], md.M['mugR'], md.M['mugY']][int(nm[3:]) % 3])
        elif nm.startswith('kbd'): it += md.keyboard_items(Mb)
        elif nm.startswith('books'):
            for j, mt in enumerate((md.M['book1'], md.M['book2'], md.M['book3'])):
                it.append(('rbox2', Mb @ chain(T(0, -.03 + .03 * j, .005 * j), Ry(.06 * j), S(.21, .028, .29)), mt))
        elif nm.startswith('plant'): it += md.plant_items(Mb @ T(0, -.13, 0))
        elif nm.startswith('tile'): it.append(('box', Mb @ S(.58, .016, .58), md.M['ceil']))
    # pendant lights
    for j, (lx, lz) in enumerate(md.LIGHTS):
        th = tr.pend(j, q)
        Pm = chain(T(lx, 2.85, lz), Rz(-th[0]), Rx(th[1]))
        it.append(('box', Pm @ chain(T(0, -.49, 0), S(1.4, .06, .14)), md.M['lightBody']))
        it.append(('box', Pm @ chain(T(0, -.523, 0), S(1.34, .01, .1)), md.M['lightBar'] if (lights_on if light_flick is None else light_flick[j]) > .5 else md.M['lightOff']))
        for sx in (-1, 1): it.append(('cyl', Pm @ chain(T(sx * .6, -.46, 0), S(.004, .46, .004)), md.M['cable']))
    return it

def pendant_lights(q, k=1.0, col=(1.1, 1.0, .9), flick=None):
    tr = track(); L = []
    for j, (lx, lz) in enumerate(md.LIGHTS):
        kk = k if flick is None else flick[j]
        if kk <= 0: continue
        th = tr.pend(j, q); Pm = chain(T(lx, 2.85, lz), Rz(-th[0]), Rx(th[1]))
        L.append(dict(pos=tuple(md.W(Pm, (0, -.65, 0))), col=tuple(np.array(col) * kk), radius=2.2))
    return L

if __name__ == '__main__':
    import time; t0 = time.time(); tr = track(); print('sim', round(time.time() - t0, 1), 's')
    o = tr.o; nd = len(md.DESKS)
    for i in range(len(SLIDERS)):
        d = np.linalg.norm(o['spos'][:, i] - o['spos'][0, i], axis=1); print(SLIDERS[i]['name'], 'max move', round(d.max(), 2), 'final', round(d[-1], 2))
    for k, b in enumerate(BODIES):
        p = o['pos'][:, k]; print(b['name'], 'final y', round(p[-1, 1], 3), 'moved', round(np.linalg.norm(p[-1] - p[0]), 2), 'minY', round(p[:, 1].min(), 3))
