"""Seamless tapered capsules for characters (arms, legs, fingers, straps).

The old way (cylinder + two spheres of the same radius) leaves a saw-tooth seam where the two meshes meet,
because two different tessellations sit on the same surface. Here one smooth surface of revolution is built:
a sphere of radius 1 at the bottom, a sphere of radius k at the top, joined by their tangent cone, with
analytic normals. Meshes are cached per (length/radius, k) bucket and placed with a near-uniform scale.

    from engine3d import limb
    limb.bind(R)                         # once, with the Renderer
    items += limb.limb(a, b, r1, r2, mat)
    items += limb.ball(p, r, mat)
"""
import numpy as np
from engine3d import geo

_R = None
_BUILT = set()


def bind(R):
    global _R
    _R = R
    R.mesh('limbBall', lambda: geo.sphere(1, 32, 22))
    R.mesh('limbPad', lambda: geo.rounded_box(.5, .5, .5, .235, 7))


def _mesh(h, k, nu=26, nv=22):
    """unit profile: sphere r=1 centred at y=0, sphere r=k centred at y=h, tangent cone between."""
    h = max(h, abs(1 - k) + 1e-3)
    phi = float(np.arcsin(np.clip((1 - k) / h, -1, 1)))
    n1 = max(4, int(nv * (phi + np.pi / 2) / np.pi)); n2 = max(4, nv - n1)
    a_bot = np.linspace(-np.pi / 2, phi, n1 + 1)
    a_top = np.linspace(phi, np.pi / 2, n2 + 1)
    rad = np.r_[np.cos(a_bot), k * np.cos(a_top)]
    yy = np.r_[np.sin(a_bot), h + k * np.sin(a_top)]
    ang = np.r_[a_bot, a_top]
    # top -> bottom, like geo.sphere, so the same winding applies
    rad, yy, ang = rad[::-1], yy[::-1], ang[::-1]
    u = np.linspace(0, 2 * np.pi, nu + 1)
    U, Rr = np.meshgrid(u, rad); _, Y = np.meshgrid(u, yy); _, A = np.meshgrid(u, ang)
    P = np.stack([Rr * np.cos(U), Y, Rr * np.sin(U)], -1).reshape(-1, 3)
    N = np.stack([np.cos(A) * np.cos(U), np.sin(A), np.cos(A) * np.sin(U)], -1).reshape(-1, 3)
    V = np.linspace(0, 1, len(rad))
    UVu, UVv = np.meshgrid(u / (2 * np.pi), V)
    UV = np.stack([UVu, UVv], -1).reshape(-1, 2)
    TR = geo.grid_faces(nu, len(rad) - 1)[:, [0, 2, 1]]
    return geo._pack(P, N, UV, TR)


def _qh(h):
    if h < 8: return round(h * 16) / 16
    if h < 30: return round(h * 4) / 4
    return float(round(h))


def _yalign(y):
    x = np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); z = np.cross(x, y)
    R = np.eye(3); R[:, 0], R[:, 1], R[:, 2] = x, y, z
    return R


def limb(a, b, r1, r2, mat):
    """smooth capsule from a (radius r1) to b (radius r2)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.linalg.norm(d))
    if L < 1e-6 or r1 <= 0: return ball(a, max(r1, r2), mat)
    k = float(np.clip(round(r2 / r1 / .02) * .02, .3, 1.6))
    h = L / r1; hq = max(_qh(h), abs(1 - k) + .07)
    key = f'limb_{hq:.4f}_{k:.2f}'
    if key not in _BUILT:
        _R.mesh(key, lambda hq=hq, k=k: _mesh(hq, k)); _BUILT.add(key)
    s = h / hq
    M = np.eye(4); M[:3, :3] = _yalign(d / L) @ np.diag([r1, r1 * s, r1]); M[:3, 3] = a
    return [(key, M, mat)]


def ball(p, r, mat, sx=1.0, sy=1.0, sz=1.0, R3=None):
    M = np.eye(4); M[:3, :3] = (np.eye(3) if R3 is None else R3) @ np.diag([r * sx, r * sy, r * sz]); M[:3, 3] = p
    return [('limbBall', M, mat)]


def chain_limb(pts, radii, mat):
    """smooth chain through points with a radius at each point (joints blend because neighbours share the end radius)."""
    out = []
    for i in range(len(pts) - 1):
        out += limb(pts[i], pts[i + 1], radii[i] * (1 if i == 0 else .965), radii[i + 1], mat)   # tuck inside the previous cap: no seam
    return out
