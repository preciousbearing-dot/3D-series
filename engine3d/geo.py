"""Procedural meshes. Every builder returns float32 array (N,8): pos3, normal3, uv2 (triangles)."""
import numpy as np

def _pack(P, N, UV, tris):
    P, N, UV = P[tris].reshape(-1, 3), N[tris].reshape(-1, 3), UV[tris].reshape(-1, 2)
    return np.hstack([P, N, UV]).astype('f4')

def grid_faces(nu, nv):
    idx = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]
    return np.stack([np.stack([a, c, b], -1), np.stack([b, c, d], -1)], 2).reshape(-1, 3)

def plane(w=1, d=1, nu=1, nv=1, uv_scale=1.0):
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    P = np.stack([(u - .5) * w, np.zeros_like(u), (v - .5) * d], -1).reshape(-1, 3)
    N = np.tile([0, 1, 0], (len(P), 1)).astype(float)
    UV = np.stack([u, v], -1).reshape(-1, 2) * uv_scale
    return _pack(P, N, UV, grid_faces(nu, nv))

def quad_xy(w=1, h=1):
    """Vertical quad facing +z (for cards, glass, decals)."""
    m = plane(w, h)
    p = m[:, :3].copy(); m[:, 0], m[:, 1], m[:, 2] = p[:, 0], -p[:, 2], 0
    m[:, 3:6] = (0, 0, 1)
    m[:, 7] = 1 - m[:, 7]
    return m

def rounded_box(sx, sy, sz, r, seg=6, shape=None):
    """Box of half-sizes sx,sy,sz with rounded edges of radius r.
    shape(p) -> p lets callers taper or bulge the surface (car bodies, torsos)."""
    r = min(r, sx, sy, sz) * 0.999
    faces = []
    n = seg * 2 + 2
    t = np.linspace(-1, 1, n)
    a, b = np.meshgrid(t, t)
    a, b = a.reshape(-1), b.reshape(-1)
    one = np.ones_like(a)
    for axis in range(3):
        for sgn in (1, -1):
            coords = [None, None, None]
            o = [i for i in range(3) if i != axis]
            coords[axis] = one * sgn
            coords[o[0]] = a if sgn > 0 else -a
            coords[o[1]] = b
            if axis == 1:  # keep winding consistent
                coords[o[0]], coords[o[1]] = coords[o[1]], coords[o[0]]
            faces.append(np.stack(coords, -1))
    allP, allN, allUV, tris = [], [], [], []
    half = np.array([sx, sy, sz]); inner = half - r
    base = 0
    for F in faces:
        p = F * half
        c = np.clip(p, -inner, inner)
        nrm = p - c
        ln = np.linalg.norm(nrm, axis=1, keepdims=True)
        nrm = nrm / np.maximum(ln, 1e-9)
        pos = c + nrm * r
        if shape is not None:
            pos = shape(pos)
        allP.append(pos); allN.append(nrm)
        allUV.append(np.stack([(a + 1) / 2, (b + 1) / 2], -1))
        g = grid_faces(n - 1, n - 1) + base
        tris.append(g); base += len(p)
    P, N, UV, TR = np.vstack(allP), np.vstack(allN), np.vstack(allUV), np.vstack(tris)
    # orient triangles outward
    v = P[TR]; fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    flip = (fn * N[TR].mean(1)).sum(1) < 0
    TR[flip] = TR[flip][:, [0, 2, 1]]
    if shape is not None:  # recompute smooth normals after deformation
        N = vertex_normals(P, TR, N)
    return _pack(P, N, UV, TR)

def vertex_normals(P, TR, fallback):
    v = P[TR]; fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, TR[:, k], fn)
    # merge normals of coincident vertices (seams between box faces)
    key = np.round(P * 2000).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, N)
    N = acc[inv]
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    bad = ln[:, 0] < 1e-9
    N = N / np.maximum(ln, 1e-9); N[bad] = fallback[bad]
    return N

def sphere(r=1, nu=32, nv=20, sx=1, sy=1, sz=1):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(0, np.pi, nv + 1))
    N = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1).reshape(-1, 3)
    P = N * r * np.array([sx, sy, sz])
    N2 = N / np.array([sx, sy, sz]); N2 /= np.linalg.norm(N2, axis=1, keepdims=True)
    UV = np.stack([u / (2 * np.pi), v / np.pi], -1).reshape(-1, 2)
    TR = grid_faces(nu, nv)[:, [0, 2, 1]]
    return _pack(P, N2, UV, TR)

def cylinder(r=1, h=1, n=32, caps=True, r2=None):
    """Along +y from 0 to h. r2 = top radius (cone / taper)."""
    r2 = r if r2 is None else r2
    a = np.linspace(0, 2 * np.pi, n + 1)
    ring0 = np.stack([np.cos(a) * r, np.zeros_like(a), np.sin(a) * r], -1)
    ring1 = np.stack([np.cos(a) * r2, np.full_like(a, h), np.sin(a) * r2], -1)
    slope = (r - r2) / h
    nr = np.stack([np.cos(a), np.full_like(a, slope), np.sin(a)], -1); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    P = np.vstack([ring0, ring1]); N = np.vstack([nr, nr])
    UV = np.vstack([np.stack([a / (2 * np.pi), np.zeros_like(a)], -1), np.stack([a / (2 * np.pi), np.ones_like(a)], -1)])
    TR = grid_faces(n, 1)[:, [0, 2, 1]]
    out = [_pack(P, N, UV, TR)]
    if caps:
        for y, rr, sg in ((0, r, -1), (h, r2, 1)):
            if rr <= 0: continue
            c = np.array([[0, y, 0]]); ring = np.stack([np.cos(a) * rr, np.full_like(a, y), np.sin(a) * rr], -1)
            Pc = np.vstack([c, ring]); Nc = np.tile([0, sg, 0], (len(Pc), 1)).astype(float)
            UVc = np.vstack([[.5, .5], np.stack([np.cos(a) * .5 + .5, np.sin(a) * .5 + .5], -1)])
            tr = np.array([[0, i + 1, i + 2] for i in range(n)])
            if sg < 0: tr = tr[:, [0, 2, 1]]
            out.append(_pack(Pc, Nc, UVc, tr))
    return np.vstack(out)

def capsule(r=1, h=1, nu=24, nv=16):
    """Capsule along +y, base sphere center at 0, top center at h."""
    s = sphere(r, nu, nv)
    p = s[:, :3]
    p[:, 1] = np.where(p[:, 1] > 0, p[:, 1] + h, p[:, 1])
    s[:, :3] = p
    return s

def torus(R=1, r=.2, nu=48, nv=16):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(0, 2 * np.pi, nv + 1))
    c = np.stack([np.cos(u), np.zeros_like(u), np.sin(u)], -1)
    N = c * np.cos(v)[..., None] + np.array([0, 1, 0]) * np.sin(v)[..., None]
    P = c * R + N * r
    UV = np.stack([u / (2 * np.pi), v / (2 * np.pi)], -1)
    return _pack(P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), grid_faces(nu, nv)[:, [0, 2, 1]])

def transform(mesh, M):
    m = mesh.copy()
    p = np.hstack([m[:, :3], np.ones((len(m), 1))]) @ M.T
    n = m[:, 3:6] @ np.linalg.inv(M[:3, :3])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    m[:, :3], m[:, 3:6] = p[:, :3], n
    return m

def merge(*meshes):
    return np.vstack(meshes).astype('f4')

def arrow(length=1, r=.06, head=.25, hr=.14, n=20):
    """Arrow along +y from 0 to length."""
    from .mathx import T
    shaft = cylinder(r, length - head, n)
    tip = transform(cylinder(hr, head, n, r2=0.0005), T(0, length - head, 0))
    return merge(shaft, tip)
