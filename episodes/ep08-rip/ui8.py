"""Ep08 2D overlay: cover, distance-to-shore clock, MOVIE / REAL LIFE tags and letterbox (engine3d/cards.py, lab 20 Dec),
the brain-trap card (lab 19 Dec), A/B/C choice cards with the 3-2-1 count, debunk headers and facts, drawn rip and escape
arrows, recap, safety footnote, captions. Built on the Ep07 kit (ui7.py: fonts, pills, chips, pop, face-box caption rule 17)."""
import os, numpy as np
from PIL import Image, ImageDraw
from engine3d.mathx import *
from engine3d import frame_rules as FR
from engine3d import cards as CD
import shots
from shots import wt, lt, le

_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf'); FD = os.path.join(_FONTS, 'InterDisplay-Bold.otf')
YEL = (255, 210, 63); RED = (240, 60, 50); GRN = (60, 220, 120); WHT = (250, 248, 240); INK = (12, 14, 20); SEA = (120, 225, 255); ORG = (255, 140, 40)
S = 1.0; Wd = 1080; Ht = 1920
BOXES = []
FACE = [None]
NOFACE = ('caption', 'cov1', 'cov2', 'face', 'count', 'ring', 'clock')
SAFE = (0.06, 0.08, 0.94, 0.80)
_f = {}

def init(W, H):
    global S, Wd, Ht; Wd, Ht = W, H; S = W / 1080; _f.clear(); _card_cache.clear()

def F(sz, bold=True):
    from PIL import ImageFont
    k = (sz, bold, S)
    if k not in _f: _f[k] = ImageFont.truetype(FB if bold else FD, max(8, int(sz * S)))
    return _f[k]

def pop(t, t0, d=.28):
    u = clamp01((t - t0) / d)
    if u <= 0: return 0.0
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

def project(c, p):
    V = look_at(c['eye'], c['target'], roll=c.get('roll', 0.0)); Pm = perspective(c['fov'], Wd / Ht, .05, 900)
    q = Pm @ V @ np.r_[p, 1.0]
    if q[3] <= 0: return None
    q = q[:3] / q[3]
    return np.array([(q[0] * .5 + .5) * Wd, (1 - (q[1] * .5 + .5)) * Ht])

class Layer:
    def __init__(s, t):
        s.im = Image.new('RGBA', (Wd, Ht), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.t = t
    def reg(s, name, box): BOXES.append((s.t, name, tuple(float(v) for v in box)))
    def sprite(s, spr, cx, cy, scale=1.0, alpha=1.0, name='ui', clamp=True):
        if scale <= .01 or alpha <= .01: return
        w, h = spr.size; nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        sp = spr.resize((nw, nh), Image.LANCZOS) if (nw, nh) != (w, h) else spr
        if alpha < 1:
            a = sp.getchannel('A').point(lambda v: int(v * alpha)); sp = sp.copy(); sp.putalpha(a)
        x, y = cx - nw / 2, cy - nh / 2
        fb = FACE[0]
        if fb is not None and name not in NOFACE and x < fb[2] and x + nw > fb[0] and y < fb[3] and y + nh > fb[1]:
            m = 14 * S; above = fb[1] - m - nh
            y = above if above >= SAFE[1] * Ht else fb[3] + m
        if clamp:
            x = min(max(x, SAFE[0] * Wd), SAFE[2] * Wd - nw); y = min(max(y, SAFE[1] * Ht), SAFE[3] * Ht - nh)
        s.im.alpha_composite(sp, (int(x), int(y)))
        if scale > .9: s.reg(name, (x, y, x + nw, y + nh))

def _tb(text, f, sw=0):
    return ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), text, font=f, stroke_width=sw)

def pill(text, size, fg=WHT, bg=(10, 12, 18, 200), pad=(26, 14), border=None):
    f = F(size); l, tp, r, b = _tb(text, f)
    w, h = r - l + 2 * pad[0] * S, b - tp + 2 * pad[1] * S
    im = Image.new('RGBA', (int(w) + 4, int(h) + 4), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([2, 2, w + 1, h + 1], radius=int(h / 2), fill=bg, outline=border, width=int(4 * S) if border else 0)
    dd.text((2 + pad[0] * S - l, 2 + pad[1] * S - tp), text, font=f, fill=fg)
    return im

def outlined(text, size, fill=WHT, stroke=INK, sw=7):
    f = F(size); l, tp, r, b = _tb(text, f, int(sw * S))
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=fill, stroke_width=int(sw * S), stroke_fill=stroke)
    return im

def chip(text, size, col=YEL):
    return pill(text, size, fg=col, bg=(8, 10, 16, 205), pad=(24, 11), border=col + (200,))

FACT_Y = .27
def fact(L, t, text, t0, col=YEL, t1=None, name='fact', y=FACT_Y):
    if t < t0 or (t1 is not None and t > t1): return
    L.sprite(chip(text, 40, col), Wd / 2, y * Ht, pop(t, t0), name=name)

def header(L, t, text, t0, col=YEL, y=.205):
    if t < t0: return
    L.sprite(pill(text, 40, fg=INK, bg=col + (255,), pad=(24, 12)), Wd / 2, y * Ht, pop(t, t0), name='header')

def wl(word, line, n=1):
    k = 0
    for w in shots.WORDS['words']:
        if w['s'] >= lt(line) - .01 and w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError((word, line))

# ------------------------------------------------------------------ drawn explainers
def arrow2d(L, a, b, k, col=RED, w=14):
    if k <= 0 or a is None or b is None: return
    a, b = np.array(a, float), np.array(b, float); b = a + (b - a) * min(k, 1.0)
    d = b - a; n = np.linalg.norm(d)
    if n < 4: return
    d /= n; p = np.array([-d[1], d[0]]); hw = 2.3 * w * S; hl = 2.6 * w * S; base = b - d * hl
    for col_, extra in (((0, 0, 0, 150), 6 * S), (col + (255,), 0)):
        L.d.line([tuple(a), tuple(base)], fill=col_, width=int(w * S + extra))
        L.d.polygon([tuple(b + d * extra * .5), tuple(base + p * (hw + extra * .5)), tuple(base - p * (hw + extra * .5))], fill=col_)

def path_arrow(L, c, pts, k, col=GRN, w=12, head=True):
    """a 3D path drawn on screen up to fraction k, with an arrowhead at its moving end"""
    q = [project(c, np.asarray(p, float)) for p in pts]
    q = [v for v in q if v is not None]
    if k <= 0 or len(q) < 2: return
    seglen = [np.linalg.norm(q[i + 1] - q[i]) for i in range(len(q) - 1)]
    tot = sum(seglen) * min(k, 1.0); path = [q[0]]
    for i, l in enumerate(seglen):
        if tot <= 0: break
        u = min(1.0, tot / max(l, 1e-6)); path.append(q[i] + (q[i + 1] - q[i]) * u); tot -= l
    if len(path) < 2: return
    tail, tip = path[:-1], path[-1]
    d = tip - path[-2]; n = np.linalg.norm(d)
    if n < 1e-3: return
    d /= n; base = tip - d * 2.4 * w * S
    body = [tuple(v) for v in tail] + [tuple(base)]
    for col_, extra in (((0, 0, 0, 150), 6 * S), (col + (255,), 0)):
        L.d.line(body, fill=col_, width=int(w * S + extra), joint='curve')
        if head:
            p = np.array([-d[1], d[0]]); hw = 2.2 * w * S + extra * .5
            L.d.polygon([tuple(tip + d * extra * .5), tuple(base + p * hw), tuple(base - p * hw)], fill=col_)

def ring(L, c, p, t, t0, col=YEL, r=46):
    if p is None or t < t0: return
    q = project(c, np.asarray(p, float))
    if q is None: return
    k = pop(t, t0, .22); rr = r * S * k
    L.reg('ring', (q[0] - r * S * 1.6, q[1] - r * S * 1.6, q[0] + r * S * 1.6, q[1] + r * S * 1.6))
    for col_, w in (((0, 0, 0, 140), 11), (col + (255,), 6)):
        L.d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], outline=col_, width=int(w * S))

# ------------------------------------------------------------------ captions
def chunks():
    W_ = shots.WORDS['words']; out = []; cur = []
    FUNC = {'a', 'the', 'to', 'in', 'of', 'for', 'and', 'with', 'your', 'is', 'it', 'at', 'up', 'on', 'from', 'until', 'than', 'an', 'be'}
    for i, w in enumerate(W_):
        cur.append(w); nxt = W_[i + 1] if i + 1 < len(W_) else None
        chars = sum(len(x['w']) + 1 for x in cur)
        if w['w'][-1] in '.,?!':
            out.append(cur); cur = []; continue
        if nxt is not None and nxt['w'][-1] in '.,?!' and chars + len(nxt['w']) <= 21 and len(cur) < 4: continue
        if len(cur) >= 3 or chars > 15:
            if cur[-1]['w'].lower() in FUNC and len(cur) > 1: out.append(cur[:-1]); cur = [cur[-1]]
            else: out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CH = None
def no_cap(t): return t < 1.0 or lt(12) - .05 <= t < lt(13) - .05

def draw_captions(L, t, c=None):
    global CH
    if CH is None: CH = chunks()
    fb = FACE[0]
    if fb is not None: L.reg('face', fb)
    if no_cap(t): return
    cur = None
    for i, ch in enumerate(CH):
        s0 = ch[0]['s']; e = CH[i + 1][0]['s'] if i + 1 < len(CH) else ch[-1]['e'] + .8
        e = min(e, ch[-1]['e'] + .5)
        if s0 - .04 <= t < e: cur = ch; break
    if cur is None: return
    words = [w['w'].upper() for w in cur]
    f = F(80); sw = int(8 * S); gap = int(22 * S)
    ws = [_tb(w, f, sw) for w in words]; widths = [b[2] - b[0] for b in ws]
    tot = sum(widths) + gap * (len(words) - 1); hgt = max(b[3] - b[1] for b in ws)
    scale = min(1.0, .80 * Wd / tot)
    im = Image.new('RGBA', (int(tot) + 8, int(hgt * 1.4) + 8), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = 4
    for w, b, wd, wobj in zip(words, ws, widths, cur):
        on = wobj['s'] - .03 <= t
        dd.text((x - b[0], 4 - b[1]), w, font=f, fill=YEL if (on and t < wobj['e'] + .05) else WHT, stroke_width=sw, stroke_fill=INK)
        x += wd + gap
    others = [(b, 1.0) for tt, n, b in BOXES if tt == t and n not in ('face', 'caption')]
    cy = FR.caption_y(fb, im.size[0] * scale, im.size[1] * scale, Wd, Ht, avoid=others, safe=(SAFE[1], SAFE[3]))
    L.sprite(im, Wd / 2, cy, scale * (.92 + .08 * pop(t, cur[0]['s'] - .04, .18)), name='caption')

# ------------------------------------------------------------------ cover, clock, tags
def cover(L, t, info):
    k = 1.0 if info.get('shot') == 'T0' else 1 - seg(t, .7, 1.0)
    if k <= 0: return
    L.sprite(outlined('RIP CURRENT', 132, sw=10), Wd / 2, .1 * Ht, 1.0, alpha=k, name='cov1')
    L.sprite(outlined('HAS YOU', 124, fill=YEL, sw=10), Wd / 2, .17 * Ht, 1.0 + .02 * t, alpha=k, name='cov2')

def clock(L, t, info):
    """distance to the beach: the episode's clock. It grows while he drifts and falls once he gets out"""
    sh = info['shot']
    if sh in ('T0', 'S2', 'S6', 'S11', 'S12') or t < 1.0: return
    m = shots.shore_m(t)
    col = RED if t < lt(9) else GRN
    sp = pill(f'BEACH  {m:.0f} M', 34, fg=WHT, bg=(8, 10, 16, 200), pad=(20, 9), border=col + (220,))
    L.sprite(sp, SAFE[2] * Wd - sp.size[0] / 2, .085 * Ht + sp.size[1] / 2, 1.0, name='clock')

def movie_real(L, t, info):
    if info.get('movie'):
        L.sprite(CD.tag_movie(S), Wd / 2, .16 * Ht, pop(t, lt(2) - .05), name='tag', clamp=False)
    if info.get('real'):
        L.sprite(CD.tag_real(S), Wd / 2, .16 * Ht, pop(t, lt(3) - .05), name='tag', clamp=False)

# ------------------------------------------------------------------ choice cards
CARDS = [('A', 'SWIM\nSTRAIGHT BACK'), ('B', 'DIVE\nUNDER'), ('C', 'SWIM\nSIDEWAYS')]
_card_cache = {}
def card(i, hl=False):
    key = (i, hl, S)
    if key in _card_cache: return _card_cache[key]
    w, h = int(300 * S), int(250 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    edge = YEL if hl else (255, 255, 255, 70)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(28 * S), fill=(12, 14, 22, 225), outline=edge, width=int(5 * S))
    r = int(38 * S); cx = w // 2
    d.ellipse([cx - r, int(26 * S), cx + r, int(26 * S) + 2 * r], fill=YEL)
    d.text((cx, int(26 * S) + r), CARDS[i][0], font=F(50), fill=INK, anchor='mm')
    d.multiline_text((cx, int(178 * S)), CARDS[i][1], font=F(34), fill=WHT, anchor='mm', align='center', spacing=int(4 * S))
    _card_cache[key] = im
    return im

def draw_cards(L, t, info):
    if info['shot'] not in ('S4', 'S4F') or t < lt(4): return
    y = .6 * Ht
    apps = [wl('swim', 4), wl('dive', 4), wl('sideways', 4)]
    hl_i = 0 if t < apps[1] else 1 if t < apps[2] else 2
    frz = info.get('frozen', 0)
    for i in range(3):
        if t < apps[i] - .05: continue
        sc = pop(t, apps[i] - .05)
        if frz > 0: sc *= 1 + .03 * np.sin(t * 7 + i)
        L.sprite(card(i, hl=(i == hl_i and t < lt(5)) or frz > 0), Wd / 2 + (i - 1) * 318 * S, y, sc, name=f'card{i}', clamp=False)
    if t > wt('Pick') - .05:
        L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, .71 * Ht, pop(t, wt('Pick') - .05), name='comment', clamp=False)
    c0, c1 = shots.FREEZE
    if c0 <= t < c1:
        u = (t - c0) / (c1 - c0); n = 3 - min(2, int(u * 3)); fu = (u * 3) % 1.0
        L.sprite(outlined(str(n), 220, fill=WHT, sw=12), Wd * .84, .46 * Ht, 1.15 - .15 * ease_out(min(1, fu * 4)),
                 alpha=1 - smooth(seg(fu, .8, 1.0)) * (n == 1), name='count')

def recap(L, t):
    words = [("DON'T FIGHT.", wl("don't", 12)), ('GO SIDEWAYS.', wl('go', 12)), ('FLOAT.', wl('float', 12))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        L.sprite(outlined(w, 124, fill=GRN if i == 1 else WHT, sw=10), Wd / 2, .2 * Ht + i * 150 * S, pop(t, t0, .22), name=f'recap{i}')

FOOT_END = "Swim near a lifeguard.\nSomeone in trouble? Call for help,\ndon't swim out after them."
def note(text, size=30):
    f = F(size, False); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.multiline_textbbox((0, 0), text, font=f, spacing=int(6 * S), align='center')
    px, py = int(24 * S), int(12 * S); w, h = int(r - l + 2 * px), int(b - tp + 2 * py)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(20 * S), fill=(8, 10, 16, 200))
    dd.multiline_text((px - l, py - tp), text, font=f, fill=WHT, spacing=int(6 * S), align='center')
    return im

# ------------------------------------------------------------------ the rip drawn on the world
def rip_arrows(L, c, t, t0, z0=None, z1=None, xs=(-2.2, 0.0, 2.2), col=RED):
    """seaward arrows up the channel, drawn in over .6 s"""
    hz = shots.hero_xz(t)[1]; z0 = hz - 9 if z0 is None else z0; z1 = hz + 7 if z1 is None else z1
    k = smooth(seg(t, t0, t0 + .6))
    for i, x in enumerate(xs):
        zz = np.linspace(z0 + 1.5 * abs(i - 1), z1 - 2 * abs(i - 1), 8)
        path_arrow(L, c, [(x, .15, z) for z in zz], k, col=col, w=10)

def escape_path(L, c, t, t0, t1):
    """the way out: along the beach until clear of the channel, then angled in"""
    x0, z0 = shots.hero_xz(t0)
    pts = [(x0 + 11 * u, .2, z0 - 1.5 * u) for u in np.linspace(0, 1, 8)] + [(x0 + 11 + 3 * u, .2, z0 - 1.5 - 14 * u) for u in np.linspace(.15, 1, 7)]
    path_arrow(L, c, pts, smooth(seg(t, t0, t1)), col=GRN, w=12)

def float_loop(L, c, t, t0):
    """most rips circulate: a float can be carried round and back toward the sandbar"""
    x, z = shots.hero_xz(t)
    th = np.linspace(-.3, 1.55 * np.pi, 22)
    pts = [(x + 3.6 * np.sin(a), .2, z + 2.6 - 4.2 * np.cos(a)) for a in th]
    path_arrow(L, c, pts, smooth(seg(t, t0, t0 + 1.4)), col=GRN, w=10)

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    c = sc['cam']; sh = info['shot']; FACE[0] = None
    hi = info.get('info', {})
    if info.get('movie'): img = CD.letterbox(img.convert('RGBA'), smooth(seg(t, lt(2) - .05, lt(2) + .2)))
    L = Layer(t)
    if hi.get('face') is not None and sh != 'T0' and not info.get('drone') and not info.get('under'):
        fb = FR.face_box(project, c, [hi['face']], W=Wd, H=Ht)
        if fb is not None:
            h = fb[3] - fb[1]; FACE[0] = (fb[0] - .1 * h, fb[1] - .2 * h, fb[2] + .1 * h, fb[3] + .1 * h)
    cover(L, t, info); clock(L, t, info); movie_real(L, t, info)
    face = hi.get('face')
    if sh == 'T0':
        L.sprite(chip('SWIM BACK?', 54, RED), Wd / 2, .8 * Ht, 1.0, name='hook')
    elif sh == 'S3':
        fact(L, t, 'DROWNING IS SILENT', wl('drowning', 3) - .05, col=RED, name='silent', y=.24)
    elif sh == 'S4':
        rip_arrows(L, c, t, lt(4) + .2, z0=shots.hero_xz(t)[1] - 16, z1=shots.hero_xz(t)[1] + 1)
        ring(L, c, face, t, lt(4) + .1)
    elif sh == 'S5':
        t_fact = wl('faster', 6) - .1
        if t < t_fact:
            L.sprite(CD.brain_card('BRAIN TRAP', 'Panic says: swim\nstraight for the beach.', S, 820), Wd / 2, .3 * Ht, pop(t, lt(6) - .05), name='brain')
        else:
            header(L, t, 'A  ·  SWIM STRAIGHT BACK', t_fact, col=RED)
            fact(L, t, 'FASTER THAN AN OLYMPIC SWIMMER', t_fact, col=RED, name='faster')
    elif sh == 'S6':
        header(L, t, 'B  ·  DIVE UNDER', lt(7) - .05, col=RED)
        fact(L, t, 'IT PULLS YOU OUT, NOT DOWN', wl('out', 7) - .05, col=YEL, name='outnotdown')
        x, z = shots.hero_xz(t)
        p0 = project(c, np.array([x, -.9, z])); p1 = project(c, np.array([x, -.9, z + 1.0]))
        if p0 is not None and p1 is not None:
            d = (p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-6); m = np.array([Wd / 2, .36 * Ht])
            arrow2d(L, m - d * 230 * S, m + d * 230 * S, smooth(seg(t, wl('out', 7) - .05, wl('out', 7) + .5)), col=RED, w=14)
    elif sh == 'S7':
        header(L, t, 'C  ·  SWIM SIDEWAYS', lt(8) - .05, col=GRN)
        fact(L, t, 'RIPS ARE NARROW', wl('narrow', 8) - .1, col=GRN, name='narrow')
        rip_arrows(L, c, t, lt(8) + .1)
        ring(L, c, face, t, lt(8) + .1, col=GRN)
    elif sh == 'S8':
        rip_arrows(L, c, t, lt(9) - .05, xs=(-2.2, 0.0))
        escape_path(L, c, t, lt(9), le(9))
        ring(L, c, face, t, lt(9), col=GRN)
    elif sh == 'S9':
        fact(L, t, 'TOO TIRED? FLOAT', wl('float', 10) - .1, col=GRN, name='float', y=.22)
        if info.get('drone'):
            float_loop(L, c, t, wt('Many') + .05)
            ring(L, c, face, t, wt('Many'), col=GRN)
    elif sh == 'S10':
        fact(L, t, 'ONE ARM UP. SHOUT.', lt(11) - .05, col=YEL, name='shout', y=.22)
    elif sh == 'S11':
        recap(L, t)
    elif sh == 'S12':
        L.sprite(note(FOOT_END), Wd / 2, .14 * Ht, 1.0, alpha=seg(t, lt(13), lt(13) + .3), name='foot')
    draw_cards(L, t, info)
    draw_captions(L, t, c)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
