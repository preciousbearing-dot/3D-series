"""Deterministic quake physics in the building frame (precomputed, cached).
Floor motion: long-period sway + shorter jolts. Bodies feel gravity minus the floor acceleration.
- desks / chairs: planar stick-slip friction sliders
- pendant lights: damped 2-axis pendulums
- props (monitors, mugs, books, ceiling tiles): rigid boxes with corner penalty contacts on the floor
  and on desk tops (which move), Coulomb friction, tumbling."""
import numpy as np, os, json
G = 9.81
QS, QE = 0.0, 46.0   # quake time span simulated

def sstep(x):
    x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)

def envelope(q):
    pw = .25 * sstep(q / .5) * sstep((2.4 - q) / .6)            # first jolt (P wave)
    s = sstep((q - 1.8) / 2.4) * sstep((38.0 - q) / 7.0)        # strong shaking, fades out by 38 s
    return pw + s

COMP = [  # (axis weights x, y, z), freq Hz, accel amplitude (g), phase
    ((1, 0, .35), .48, .30, .3), ((.3, 0, 1), .61, .26, 1.7), ((1, 0, -.6), 1.35, .10, 2.4),
    ((.2, 0, 1), 2.1, .08, .9), ((1, .0, .5), 3.3, .05, 4.1), ((0, 1, 0), 4.7, .045, 1.1), ((0, 1, 0), 2.6, .03, 2.2)]

def floor_disp(q):
    """Floor displacement (m) at quake time q (scalar or array)."""
    q = np.asarray(q, float); e = envelope(q)[..., None]; d = 0
    for ax, f, a, ph in COMP:
        w = 2 * np.pi * f; amp = a * G / (w * w)
        d = d + np.asarray(ax, float) / np.linalg.norm(ax) * (amp * np.sin(w * q + ph))[..., None]
    return d * e

def floor_acc(q, h=1e-3):
    return (floor_disp(q + h) - 2 * floor_disp(q) + floor_disp(q - h)) / (h * h)

def intensity(q):
    return float(envelope(q))

# ---------------- rigid boxes
def qmul(a, b):
    w1, x1, y1, z1 = a[..., 0], a[..., 1], a[..., 2], a[..., 3]; w2, x2, y2, z2 = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)

def qrot(q):
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)

SIGNS = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)

def simulate(bodies, sliders, pend, dt=1 / 1000, fps=30, cache=None):
    """bodies: list of dict(name, half(3), pos(3), yaw, mass, mu, release (quake s), on=slider index or None)
    sliders: list of dict(name, pos(2) xz, mass, mus, muk, half(2) xz, top (y), yaw)
    pend: list of dict(name, L)"""
    if cache and os.path.exists(cache):
        z = np.load(cache, allow_pickle=True); return z['out'].item()
    nb = len(bodies); ns = len(sliders); npd = len(pend)
    half = np.array([b['half'] for b in bodies], float); m = np.array([b['mass'] for b in bodies], float)
    I = m[:, None] / 3 * (half[:, [1, 0, 0]] ** 2 + half[:, [2, 2, 1]] ** 2)
    pos = np.array([b['pos'] for b in bodies], float); vel = np.zeros((nb, 3)); om = np.zeros((nb, 3))
    qu = np.array([[np.cos(b.get('yaw', 0) / 2), 0, np.sin(b.get('yaw', 0) / 2), 0] for b in bodies], float)
    rel = np.array([b.get('release', 0.0) for b in bodies], float); mu = np.array([b.get('mu', .5) for b in bodies], float)
    sp = np.array([s['pos'] for s in sliders], float).reshape(ns, 2); sv = np.zeros((ns, 2))
    smus = np.array([s['mus'] for s in sliders]); smuk = np.array([s['muk'] for s in sliders])
    syaw = np.array([s.get('yaw', 0.0) for s in sliders], float); syv = np.zeros(ns)
    home = sp.copy(); tR = np.array([s.get('tether', .8) for s in sliders], float); spinK = np.array([s.get('spin', 0.0) for s in sliders], float)
    shalf = np.array([s['half'] for s in sliders], float).reshape(ns, 2); stop = np.array([s['top'] for s in sliders], float)
    th = np.zeros((npd, 2)); thv = np.zeros((npd, 2)); PL = np.array([p['L'] for p in pend], float)
    kn = 4.0e4; cn = 180.0
    frames = dict(t=[], pos=[], quat=[], spos=[], syaw=[], pend=[])
    n_steps = int((QE - QS) / dt); every = int(round(1 / (fps * dt)))
    for step in range(n_steps + 1):
        q = QS + step * dt
        if step % every == 0:
            frames['t'].append(q); frames['pos'].append(pos.copy()); frames['quat'].append(qu.copy())
            frames['spos'].append(sp.copy()); frames['syaw'].append(syaw.copy()); frames['pend'].append(th.copy())
        a_f = floor_acc(q); ap = -a_f + np.array([0, -G, 0])          # pseudo-gravity in building frame
        # sliders (stick-slip)
        if ns:
            f_drive = ap[[0, 2]]; Nn = -ap[1]
            spd = np.linalg.norm(sv, axis=1)
            dh = sp - home; dist = np.linalg.norm(dh, axis=1)
            teth = -np.maximum(dist - tR, 0)[:, None] * 400 * dh / np.maximum(dist, 1e-6)[:, None]
            for i in range(ns):
                fd = f_drive + teth[i]
                if spd[i] < 1e-3 and np.linalg.norm(fd) < smus[i] * Nn:
                    sv[i] = 0
                else:
                    dirv = sv[i] / spd[i] if spd[i] > 1e-3 else fd / max(np.linalg.norm(fd), 1e-9)
                    nv = sv[i] + (fd - smuk[i] * Nn * dirv) * dt
                    if spd[i] > 1e-3 and np.dot(nv, sv[i]) < 0: nv = 0 * nv
                    sv[i] = nv
            sp += sv * dt
            syv += (spinK * (sv[:, 0] * f_drive[1] - sv[:, 1] * f_drive[0]) - 1.5 * syv) * dt
            syaw += syv * dt
        # pendulums: small-angle about x (moves z) and about z (moves x)
        if npd:
            g_eff = -ap[1]
            thv[:, 0] += (-(g_eff / PL) * np.sin(th[:, 0]) + (ap[0] / PL) * np.cos(th[:, 0]) - .35 * thv[:, 0]) * dt
            thv[:, 1] += (-(g_eff / PL) * np.sin(th[:, 1]) + (ap[2] / PL) * np.cos(th[:, 1]) - .35 * thv[:, 1]) * dt
            th += thv * dt
        # rigid bodies
        if nb:
            active = q >= rel
            Rm = qrot(qu)                                           # (nb,3,3)
            r = np.einsum('bij,bkj->bki', Rm, SIGNS[None] * half[:, None, :])  # corner offsets world (nb,8,3)
            cp = pos[:, None, :] + r
            cv = vel[:, None, :] + np.cross(om[:, None, :], r)
            F = np.zeros_like(cp)
            # supports: floor + every slider top
            sup_y = np.zeros_like(cp[..., 0]); sup_v = np.zeros_like(cp); has = np.ones_like(sup_y, bool)
            best = np.full_like(sup_y, -1.0)
            # floor
            pen = -cp[..., 1]; ok = pen > -0.002
            best = np.where(ok, 0.0, best); sup_y = np.where(ok, 0.0, sup_y)
            for i in range(ns):
                c, s_ = np.cos(syaw[i]), np.sin(syaw[i])
                dx = cp[..., 0] - sp[i, 0]; dz = cp[..., 2] - sp[i, 1]
                lx = c * dx - s_ * dz; lz = s_ * dx + c * dz
                inside = (np.abs(lx) <= shalf[i, 0]) & (np.abs(lz) <= shalf[i, 1])
                p2 = stop[i] - cp[..., 1]
                ok = inside & (p2 > -0.002) & (p2 < .06) & (stop[i] > best)
                best = np.where(ok, stop[i], best); sup_y = np.where(ok, stop[i], sup_y)
                sup_v = np.where(ok[..., None], np.array([sv[i, 0], 0, sv[i, 1]]), sup_v)
            pen = sup_y - cp[..., 1]; touch = (pen > 0) & (best >= 0) & active[:, None]
            vrel = cv - sup_v
            fn = np.where(touch, np.maximum(kn * pen - cn * vrel[..., 1], 0), 0) * m[:, None] / 4
            vt = vrel.copy(); vt[..., 1] = 0; vts = np.linalg.norm(vt, axis=-1)
            ft_mag = np.minimum(mu[:, None] * fn, m[:, None] / 4 * 60 * vts)
            ft = -vt / np.maximum(vts, 1e-6)[..., None] * ft_mag[..., None]
            F[..., 1] += fn; F += ft
            Ftot = F.sum(1) + m[:, None] * ap
            tau = np.cross(r, F).sum(1)
            Iw = np.einsum('bij,bj,bkj->bik', Rm, I, Rm)
            Lw = np.einsum('bij,bj->bi', Iw, om)
            domg = np.linalg.solve(Iw, (tau - np.cross(om, Lw))[..., None])[..., 0]
            vel = np.where(active[:, None], vel + Ftot / m[:, None] * dt, 0)
            om = np.where(active[:, None], (om + domg * dt) * (1 - .3 * dt), 0)
            # bodies resting on a slider before release ride with it
            for bi, b in enumerate(bodies):
                if not active[bi] and b.get('on') is not None:
                    vel[bi] = [sv[b['on'], 0], 0, sv[b['on'], 1]]
            pos = pos + vel * dt
            dq = np.concatenate([np.zeros((nb, 1)), om], 1) * .5 * dt
            qu = qu + qmul(dq, qu); qu /= np.linalg.norm(qu, axis=1, keepdims=True)
    out = {k: np.array(v) for k, v in frames.items()}
    out['names'] = [b['name'] for b in bodies]; out['snames'] = [s['name'] for s in sliders]
    if cache: np.savez(cache, out=np.array(out, dtype=object))
    return out

class Track:
    def __init__(self, out): self.o = out; self.t = out['t']
    def _i(self, q):
        f = (np.clip(q, self.t[0], self.t[-1]) - self.t[0]) / (self.t[1] - self.t[0]); i = int(f); return min(i, len(self.t) - 2), f - int(f)
    def body(self, k, q):
        i, u = self._i(q); p = self.o['pos'][i, k] * (1 - u) + self.o['pos'][i + 1, k] * u
        qa, qb = self.o['quat'][i, k], self.o['quat'][i + 1, k]
        if np.dot(qa, qb) < 0: qb = -qb
        qq = qa * (1 - u) + qb * u; qq /= np.linalg.norm(qq)
        Mx = np.eye(4); Mx[:3, :3] = qrot(qq); Mx[:3, 3] = p; return Mx
    def slider(self, k, q):
        i, u = self._i(q); p = self.o['spos'][i, k] * (1 - u) + self.o['spos'][i + 1, k] * u
        y = self.o['syaw'][i, k] * (1 - u) + self.o['syaw'][i + 1, k] * u
        return p, y
    def pend(self, k, q):
        i, u = self._i(q); return self.o['pend'][i, k] * (1 - u) + self.o['pend'][i + 1, k] * u
