"""Small matrix helpers (column vectors, OpenGL conventions)."""
import numpy as np

def v3(*a):
    return np.array(a if len(a) == 3 else a[0], dtype=np.float64)

def norm(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v

def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def S(x, y=None, z=None):
    if y is None: y = z = x
    return np.diag([x, y, z, 1.0])

def Rx(a):
    c, s = np.cos(a), np.sin(a); m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m

def Ry(a):
    c, s = np.cos(a), np.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m

def Rz(a):
    c, s = np.cos(a), np.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m

def chain(*ms):
    out = np.eye(4)
    for m in ms: out = out @ m
    return out

def look_at(eye, target, up=(0, 1, 0), roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    f = norm(target - eye)
    r = norm(np.cross(f, np.asarray(up, float)))
    u = np.cross(r, f)
    if roll:
        c, s = np.cos(roll), np.sin(roll)
        r, u = r * c + u * s, -r * s + u * c
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = r, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def perspective(fov_deg, aspect, near, far):
    f = 1.0 / np.tan(np.radians(fov_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far); m[2, 3] = 2 * far * near / (near - far); m[3, 2] = -1
    return m

def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b); m[2, 3] = -(f + n) / (f - n)
    return m

def gl(m):
    """numpy (row-major math) -> bytes for a GLSL mat4 (column-major)."""
    return np.ascontiguousarray(m.T, dtype='f4').tobytes()

# easing
def clamp01(x): return min(1.0, max(0.0, x))
def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = clamp01(t); return t * t * (3 - 2 * t)
def ease_io(t): t = clamp01(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def ease_out(t): t = clamp01(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp01(t); return t ** 3
def seg(t, a, b): return clamp01((t - a) / (b - a)) if b > a else float(t >= a)
def mix3(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t

def noise1(x, seed=0):
    """Smooth value noise in [-1,1] for camera shake and wobble."""
    i = np.floor(x); f = x - i
    def h(n): return (np.sin((n + seed * 57.0) * 127.1) * 43758.5453) % 1.0 * 2 - 1
    u = f * f * (3 - 2 * f)
    return h(i) * (1 - u) + h(i + 1) * u
