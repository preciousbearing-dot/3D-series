"""Ep05 2D overlay: battery chip (the episode's clock), choice cards, drawn explainers, captions.
Built on the Ep01 v3 overlay kit (same fonts, pills, chips, pop, safe-area log) so the series reads as one."""
import os, numpy as np
from PIL import Image, ImageDraw
from engine3d.mathx import *
from engine3d import frame_rules as FR
import shots
from shots import wt, lt, le

_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf'); FD = os.path.join(_FONTS, 'InterDisplay-Bold.otf')
YEL = (255, 210, 63); RED = (240, 60, 50); GRN = (60, 220, 120); WHT = (250, 248, 240); INK = (12, 14, 20); ICE = (130, 205, 255); ORG = (255, 140, 40)
S = 1.0; Wd = 1080; Ht = 1920
BOXES = []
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

def fade(t, t0, t1, d=.25): return smooth(seg(t, t0, t0 + d)) * (1 - smooth(seg(t, t1 - d, t1)))

def project(c, p):
    V = look_at(c['eye'], c['target'], roll=c.get('roll', 0.0)); Pm = perspective(c['fov'], Wd / Ht, .05, 600)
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

FACT_Y = .262
def fact(L, t, text, t0, col=YEL, t1=None, name='fact', y=FACT_Y):
    if t < t0 or (t1 is not None and t > t1): return
    L.sprite(chip(text, 40, col), Wd / 2, y * Ht, pop(t, t0), name=name)

def header(L, t, text, t0, col=YEL):
    L.sprite(pill(text, 40, fg=INK, bg=col + (255,), pad=(24, 12)), Wd / 2, .205 * Ht, pop(t, t0), name='header')

def tag_at(L, c, p, text, t, t0, dy=-90, col=YEL, size=40, name='tag', t1=None):
    if p is None or t < t0 or (t1 is not None and t > t1): return
    q = project(c, p)
    if q is None: return
    sp = chip(text, size, col); cy = q[1] + dy * S; hh = sp.size[1] / 2
    if cy + hh > .655 * Ht and cy - hh < .745 * Ht: cy = .655 * Ht - hh
    L.sprite(sp, q[0], cy, pop(t, t0), name=name)

# ------------------------------------------------------------------ the battery chip: this episode's clock
def battery_icon(pct, col):
    w, h = int(64 * S), int(32 * S); im = Image.new('RGBA', (w + int(8 * S), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lw = max(1, int(4 * S)); ip = lw + max(1, int(3 * S))
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(7 * S), outline=col, width=lw)
    d.rounded_rectangle([w + int(1 * S), int(10 * S), w + int(7 * S), h - int(10 * S)], radius=int(2 * S), fill=col)
    fw = max(2, int((w - 2 * ip) * max(pct, 3) / 100.0))
    d.rectangle([ip, ip, ip + fw, h - 1 - ip], fill=col)
    return im

def draw_battery(L, t, info):
    th = info.get('shot') == 'T0'   # thumbnail frame: the 9 % chip is on from frame 1, in red
    if t < 1.9 and not th: return
    pct = shots.battery(t); saved = t >= wt('Light') + .3
    col = GRN if saved else (RED if pct <= 5 or th else WHT)
    f = F(76); txt = f'{pct}%'; l, tp, r, b = _tb(txt, f)
    ic = battery_icon(pct, col); pad = int(30 * S); gap = int(18 * S)
    w = ic.size[0] + gap + (r - l) + 2 * pad; h = max(ic.size[1], b - tp) + int(30 * S)
    im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w + 1, h + 1], radius=h // 2, fill=(8, 10, 16, 215), outline=col if col != WHT else None, width=int(4 * S))
    im.alpha_composite(ic, (2 + pad, 2 + (h - ic.size[1]) // 2))
    d.text((2 + pad + ic.size[0] + gap - l, 2 + (h - (b - tp)) // 2 - tp), txt, font=f, fill=col)
    # a short beat on every percent lost, so the drain is felt
    tick = 0.0
    for dt in (.02, .2):
        if shots.battery(t - dt) != pct: tick = 1.0 - dt * 4
    L.sprite(im, Wd / 2, .135 * Ht, (1.0 if info.get('shot') == 'T0' else pop(t, 1.9)) * (1 + .07 * max(0.0, tick)), name='battery')
    if saved:
        L.sprite(pill('BATTERY SAVED', 38, fg=INK, bg=GRN + (255,), pad=(24, 10)), Wd / 2, .205 * Ht, pop(t, wt('Light') + .35), name='saved',
                 alpha=1 - seg(t, lt(11) - .2, lt(11)))

# ------------------------------------------------------------------ cover
def cover(L, t):
    k = 1 - seg(t, 1.6, 1.9)
    if k <= 0: return
    L.sprite(outlined("YOU'RE LOST IN THE", 74, sw=8), Wd / 2, .21 * Ht, 1.0, alpha=k, name='cov1')
    L.sprite(outlined('FOREST AT NIGHT', 112, fill=YEL, sw=10), Wd / 2, .275 * Ht, 1.0 + .02 * t, alpha=k, name='cov2')

# ------------------------------------------------------------------ cards
CARDS = [('A', 'WALK\nBACK'), ('B', 'FOLLOW THE\nSTREAM'), ('C', 'CLIMB FOR\nSIGNAL')]
_card_cache = {}
def card(i, crossed=0.0, hl=False):
    key = (i, round(crossed, 2), hl, S)
    if key in _card_cache: return _card_cache[key]
    w, h = int(300 * S), int(250 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(28 * S), fill=(12, 14, 22, 225), outline=YEL if hl else (255, 255, 255, 70), width=int(5 * S))
    r = int(38 * S); cx = w // 2
    d.ellipse([cx - r, int(26 * S), cx + r, int(26 * S) + 2 * r], fill=YEL)
    d.text((cx, int(26 * S) + r), CARDS[i][0], font=F(50), fill=INK, anchor='mm')
    d.multiline_text((cx, int(178 * S)), CARDS[i][1], font=F(36), fill=WHT, anchor='mm', align='center', spacing=int(4 * S))
    if crossed > 0:
        k = crossed; pad = int(30 * S)
        d.line([pad, pad, pad + (w - 2 * pad) * min(1, k * 2), pad + (h - 2 * pad) * min(1, k * 2)], fill=RED, width=int(16 * S))
        if k > .5:
            k2 = (k - .5) * 2
            d.line([w - pad, pad, w - pad - (w - 2 * pad) * k2, pad + (h - 2 * pad) * k2], fill=RED, width=int(16 * S))
    _card_cache[key] = im
    return im

def draw_cards(L, t, info):
    sh = info['shot']; y = .33 * Ht
    if sh in ('S3', 'S4'):
        apps = [wt('Walk'), wt('Follow'), wt('climb')]
        hl_i = 0 if t < apps[1] else 1 if t < apps[2] else 2
        frz = info.get('frozen', 0)
        for i in range(3):
            sc = pop(t, apps[i] - .05)
            if frz > 0: sc *= 1 + .03 * np.sin(t * 7 + i)
            L.sprite(card(i, hl=(sh == 'S3' and i == hl_i) or frz > 0), Wd / 2 + (i - 1) * 318 * S, y, sc, name=f'card{i}')
        if t > wt('Pick') - .05:
            L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, .43 * Ht, pop(t, wt('Pick') - .05), name='comment')
        c0, c1 = shots.FREEZE
        if c0 <= t < c1:
            u = (t - c0) / (c1 - c0); n = 3 - min(2, int(u * 3)); fu = (u * 3) % 1.0
            L.sprite(outlined(str(n), 260, fill=WHT, sw=12), Wd / 2, .54 * Ht, 1.15 - .15 * ease_out(min(1, fu * 4)),
                     alpha=1 - smooth(seg(fu, .8, 1.0)) * (n == 1), name='count')
    elif sh == 'S8' and t < wt('stop') - .1:
        ts = [wt('Every', 2) + .05, wt('those'), wt('keeps')]
        for i in range(3):
            L.sprite(card(i, crossed=ease_out(seg(t, ts[i], ts[i] + .3))), Wd / 2 + (i - 1) * 318 * S, y, pop(t, lt(8) - .1 + i * .06), name=f'xcard{i}')
        if t > wt('moving'):
            L.sprite(pill('ALL 3 KEEP YOU MOVING', 48, fg=WHT, bg=RED + (240,), pad=(28, 14)), Wd / 2, .45 * Ht, pop(t, wt('moving')), name='moving')

# ------------------------------------------------------------------ drawn explainers
def polyline(L, pts2, k, col=YEL, w=9, closed=False):
    if k <= 0 or not pts2 or any(p is None for p in pts2): return
    q = [tuple(p) for p in pts2] + ([tuple(pts2[0])] if closed else [])
    seglen = [np.hypot(q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1]) for i in range(len(q) - 1)]
    tot = sum(seglen) * min(k, 1.0); path = [q[0]]
    for i, l in enumerate(seglen):
        if tot <= 0: break
        u = min(1.0, tot / max(l, 1e-6)); a, b = np.array(q[i]), np.array(q[i + 1]); path.append(tuple(a + (b - a) * u)); tot -= l
    ww = int(w * S)
    L.d.line(path, fill=(0, 0, 0, 150), width=ww + int(6 * S), joint='curve')
    L.d.line(path, fill=col + (255,), width=ww, joint='curve')

def dashed3d(L, c, pts, k, col=RED, w=8, every=2):
    q = [project(c, p) for p in pts]
    if any(v is None for v in q) or k <= 0: return
    n = len(q) - 1; m = int(n * min(k, 1.0) + .999)
    for i in range(0, m, every):
        a, b = np.array(q[i]), np.array(q[i + 1])
        for col_, ww in (((0, 0, 0, 150), w + 6), (col + (255,), w)):
            L.d.line([tuple(a), tuple(b)], fill=col_, width=int(ww * S))

def arrow2d(L, a, b, k, col=ORG, w=14):
    if k <= 0 or a is None or b is None: return
    a, b = np.array(a, float), np.array(b, float); b = a + (b - a) * min(k, 1.0)
    d = b - a; n = np.linalg.norm(d)
    if n < 4: return
    d /= n; p = np.array([-d[1], d[0]]); hw = 2.3 * w * S; hl = 2.6 * w * S; base = b - d * hl
    for col_, extra in (((0, 0, 0, 150), 6 * S), (col + (255,), 0)):
        L.d.line([tuple(a), tuple(base)], fill=col_, width=int(w * S + extra))
        L.d.polygon([tuple(b + d * extra * .5), tuple(base + p * (hw + extra * .5)), tuple(base - p * (hw + extra * .5))], fill=col_)

def pin(L, q, t, t0, col=YEL):
    if q is None or t < t0: return
    k = pop(t, t0); r = 26 * S * k
    x, y = q
    L.d.polygon([(x, y), (x - r * .75, y - r * 1.5), (x + r * .75, y - r * 1.5)], fill=col + (255,))
    L.d.ellipse([x - r, y - r * 2.6, x + r, y - r * .6], fill=col + (255,), outline=INK, width=int(4 * S))
    L.d.ellipse([x - r * .38, y - r * 1.98, x + r * .38, y - r * 1.22], fill=INK)

def steps(L, t, items):
    for i, (txt, t0, tdone) in enumerate(items):
        if t < t0: continue
        done = tdone is not None and t >= tdone
        im = pill(f'{i + 1}  {txt}', 36, fg=INK if done else WHT, bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        L.sprite(im, SAFE[0] * Wd + im.size[0] / 2 + 6, .25 * Ht + i * 78 * S, pop(t, t0), name=f'step{i}')

def whistle_marks(L, t, bl):
    """●●●  ●●● lighting up blast by blast."""
    r = int(26 * S); gap = int(26 * S); grp = int(70 * S)
    w = 6 * 2 * r + 4 * gap + grp + int(60 * S); h = 2 * r + int(40 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(8, 10, 16, 210))
    x = int(30 * S)
    for i, tb in enumerate(bl):
        on = t >= tb; hot = tb <= t < tb + .3
        col = YEL if on else (255, 255, 255, 60)
        rr = r + (int(5 * S) if hot else 0)
        d.ellipse([x + r - rr, h // 2 - rr, x + r + rr, h // 2 + rr], fill=col)
        x += 2 * r + (grp if i == 2 else gap)
    L.sprite(im, Wd / 2, .33 * Ht, pop(t, bl[0] - .1), name='whistle')

def recap(L, t):
    words = [('STOP.', wt('Stop', 2)), ('STAY.', wt('Stay', 4)), ('SIGNAL.', wt('Signal', 2))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        L.sprite(outlined(w, 130, fill=YEL if i == 2 else WHT, sw=10), Wd / 2, .26 * Ht + i * 150 * S, pop(t, t0, .22), name=f'recap{i}')

# ------------------------------------------------------------------ captions
def chunks():
    W_ = shots.WORDS['words']; out = []; cur = []
    FUNC = {'a', 'the', 'to', 'in', 'of', 'for', 'and', 'with', 'your', 'is', 'it', 'at', 'up', 'on', 'from', 'where'}
    for i, w in enumerate(W_):
        cur.append(w); nxt = W_[i + 1] if i + 1 < len(W_) else None
        chars = sum(len(x['w']) + 1 for x in cur)
        if w['w'][-1] in '.,?!' or w['w'].endswith('...'):
            out.append(cur); cur = []; continue
        if nxt is not None and nxt['w'][-1] in '.,?!' and chars + len(nxt['w']) <= 21 and len(cur) < 4: continue
        if len(cur) >= 3 or chars > 15:
            if cur[-1]['w'].lower() in FUNC and len(cur) > 1: out.append(cur[:-1]); cur = [cur[-1]]
            else: out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CH = None
def no_cap(t): return t < 1.9 or wt('Stop', 2) - .05 <= t < lt(15) - .05

def draw_captions(L, t, c=None, info=None):
    """Captions sit on the .70 line unless the face is there (engine3d/frame_rules.py, rule from 17 Dec)."""
    global CH
    if CH is None: CH = chunks()
    hi = (info or {}).get('info', info or {})   # the hiker rig's points live in info['info']
    fb = FR.face_box(project, c, [hi.get('eyes'), hi.get('face'), hi.get('mouthPos')], W=Wd, H=Ht) if (c is not None and hi.get('face') is not None) else None
    if fb is not None: L.reg('face', fb)
    if no_cap(t): return
    cur = None
    for i, c in enumerate(CH):
        s0 = c[0]['s']; e = CH[i + 1][0]['s'] if i + 1 < len(CH) else c[-1]['e'] + .8
        e = min(e, c[-1]['e'] + .5)
        if s0 - .04 <= t < e: cur = c; break
    if cur is None: return
    words = [w['w'].upper().replace('...', '…') for w in cur]
    f = F(80); sw = int(8 * S); gap = int(22 * S)
    ws = [_tb(w, f, sw) for w in words]; widths = [b[2] - b[0] for b in ws]
    tot = sum(widths) + gap * (len(words) - 1); hgt = max(b[3] - b[1] for b in ws)
    scale = min(1.0, .80 * Wd / tot)
    im = Image.new('RGBA', (int(tot) + 8, int(hgt * 1.4) + 8), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = 4
    for w, b, wd, wobj in zip(words, ws, widths, cur):
        on = wobj['s'] - .03 <= t
        dd.text((x - b[0], 4 - b[1]), w, font=f, fill=YEL if (on and t < wobj['e'] + .05) else WHT, stroke_width=sw, stroke_fill=INK)
        x += wd + gap
    others = [(b, 20.0 if n == 'battery' else 1.0) for tt, n, b in BOXES if tt == t and n not in ('face', 'caption')]   # cards, chips, facts drawn this frame; never cover the clock
    cy = FR.caption_y(fb, im.size[0] * scale, im.size[1] * scale, Wd, Ht, avoid=others, safe=(SAFE[1], SAFE[3]))
    L.sprite(im, Wd / 2, cy, scale * (.92 + .08 * pop(t, cur[0]['s'] - .04, .18)), name='caption')

FOOT = "Text-to-911 isn't available everywhere.\nPhone has satellite SOS? Use it."
def note(text, size=30):
    f = F(size, False); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.multiline_textbbox((0, 0), text, font=f, spacing=int(6 * S), align='center')
    px, py = int(24 * S), int(12 * S); w, h = int(r - l + 2 * px), int(b - tp + 2 * py)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(20 * S), fill=(8, 10, 16, 200))
    dd.multiline_text((px - l, py - tp), text, font=f, fill=WHT, spacing=int(6 * S), align='center')
    return im

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']
    cover(L, t); draw_battery(L, t, info); draw_cards(L, t, info)
    if sh == 'S5':
        header(L, t, 'A  ·  WALK BACK', lt(5) - .1)
        fact(L, t, 'LOST AND HURT', wt('hurt') - .1, col=RED, name='hurt')
    elif sh == 'S6':
        header(L, t, 'B  ·  FOLLOW THE STREAM', lt(6) - .1)
        fact(L, t, 'WATER FINDS THE STEEPEST WAY', wt('Water'), col=ICE, t1=wt('Ledges') - .05, name='steep')
        if t > wt('Ledges'): dashed3d(L, c, info['edge'], seg(t, wt('Ledges'), wt('edge')), col=RED)
        fact(L, t, "YOU WON'T SEE THE EDGE", wt('edge') - .1, col=RED, name='edge')
    elif sh == 'S7':
        header(L, t, 'C  ·  CLIMB FOR SIGNAL', lt(7) - .1)
        fact(L, t, "AWAY FROM WHERE THEY'LL LOOK", wt('further'), col=RED, name='further')
    elif sh == 'S8' and t > wt('stop') - .1:
        L.sprite(outlined('STOP', 170, fill=GRN, sw=12), Wd / 2, .3 * Ht, pop(t, wt('stop') - .05, .22), name='stop')
    elif sh == 'S9':
        ring = [project(c, p) for p in info['ring']]
        polyline(L, ring, seg(t, wt('Searchers'), wt('seen')), col=YEL, w=9)
        pin(L, project(c, info['P'][:3, 3] * [1, 0, 1] + [0, info['ring'][0][1], 0]), t, wt('last') - .05)
        tag_at(L, c, info['pin'], 'LAST SEEN', t, wt('last'), dy=-40)
        fact(L, t, 'STAY FINDABLE', wt('findable') - .05, col=GRN, name='findable', y=.205)
    elif sh == 'S10':
        steps(L, t, [('CALL FOR HELP', wt('Call'), None),
                     ('TEXT YOUR LOCATION', wt('Text') - .05, wt('slip')), ('LIGHT OFF', wt('Light') - .05, wt('Light') + .3)])
        if wt("Won't") < t < wt('Text'):
            fact(L, t, 'NO CONNECTION', wt("Won't"), col=RED, name='nocall', y=.62)
        if t > wt('Text'):
            L.sprite(note(FOOT), Wd / 2, .615 * Ht, 1.0,
                     alpha=seg(t, wt('Text'), wt('Text') + .3), name='foot')
    elif sh == 'S11':
        header(L, t, 'OFF THE COLD GROUND', wt('Get') - .05, col=ICE)
        k = seg(t, wt('cold'), wt('cold') + .4) * (1 - seg(t, wt('Sit') + .2, wt('Sit') + .5))
        for i, g in enumerate(info['ground']):
            a = project(c, g + np.array([0, .1, 0])); b = project(c, g - np.array([0, .12, 0]))
            arrow2d(L, a, b, k * 1.3 - i * .05, col=ORG, w=11)
        fact(L, t, 'PACK UNDER YOU', wt('Sit'), col=GRN, t1=wt('Pile') - .05, name='pack')
        fact(L, t, 'LEAVES ON TOP', wt('Pile'), col=GRN, name='leaves')
    elif sh == 'S12':
        tag_at(L, c, info['deer'], 'JUST A DEER', t, wt('deer') - .05, dy=-110, col=GRN)
    elif sh == 'S13':
        if t > info['blasts'][0] - .1: whistle_marks(L, t, info['blasts'])
        fact(L, t, '3 BLASTS = HELP', wt('Three') + .2, col=YEL, name='help', y=.205)
    elif sh in ('S14', 'S15'):
        recap(L, t)
    draw_captions(L, t, c, info)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
