"""Ep09 2D overlay: cover, story clock (2:07 AM) and a CO-in-the-room meter, the "shown in red" honesty note, the brain-trap
card, A/B/C choice cards with the 3-2-1 count, debunk headers and facts, the drawn 20 ft / 6 m distance in the yard,
recap, safety footnote, captions. Built on the Ep08 kit (ui8.py: fonts, pills, chips, pop, face-box caption rule 17)."""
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
    V = look_at(c['eye'], c['target'], roll=c.get('roll', 0.0)); Pm = perspective(c['fov'], Wd / Ht, .05, 200)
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
def no_cap(t): return t < 1.0 or lt(11) - .05 <= t < lt(12) - .05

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

# ------------------------------------------------------------------ cover, clock, CO meter, red note
def cover(L, t, info):
    k = 1.0 if info.get('shot') == 'T0' else 1 - seg(t, .7, 1.0)
    if k <= 0: return
    L.sprite(outlined('GENERATOR FUMES', 98, sw=9), Wd / 2, .1 * Ht, 1.0, alpha=k, name='cov1')
    L.sprite(outlined('IN YOUR ROOM', 110, fill=YEL, sw=10), Wd / 2, .165 * Ht, 1.0 + .02 * t, alpha=k, name='cov2')

def clock(L, t, info):
    sh = info['shot']
    if sh in ('T0', 'S2', 'S7b', 'S9', 'S10', 'S11') or t < 1.0: return
    if sh == 'S8':
        sp = pill('FRESH AIR', 34, fg=WHT, bg=(8, 10, 16, 200), pad=(20, 9), border=GRN + (220,))
        L.sprite(sp, SAFE[2] * Wd - sp.size[0] / 2, .085 * Ht + sp.size[1] / 2, 1.0, name='clock'); return
    mins = 7 + int(max(0, t - lt(3)) / 7)
    sp = pill(f'2:{mins:02d} AM', 34, fg=WHT, bg=(8, 10, 16, 200), pad=(20, 9), border=RED + (220,))
    x = SAFE[2] * Wd - sp.size[0] / 2; y = .085 * Ht + sp.size[1] / 2
    L.sprite(sp, x, y, 1.0, name='clock')
    # CO meter under the clock: rises as the room fills
    lv = shots.co_level(t); w, h = int(250 * S), int(20 * S)
    im = Image.new('RGBA', (w + 4, h + int(50 * S)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((2, 0), 'CO IN THE ROOM', font=F(30), fill=WHT, stroke_width=int(3 * S), stroke_fill=INK)
    y0 = int(36 * S); d.rounded_rectangle([2, y0, w + 1, y0 + h], radius=h // 2, fill=(8, 10, 16, 200), outline=(255, 255, 255, 90), width=max(1, int(2 * S)))
    d.rounded_rectangle([4, y0 + 2, 4 + int((w - 4) * lv), y0 + h - 2], radius=h // 2 - 2, fill=RED + (255,))
    L.sprite(im, SAFE[2] * Wd - im.size[0] / 2, y + sp.size[1] / 2 + 14 * S + im.size[1] / 2, 1.0, name='clock')

def red_note(L, t, t0, t1):
    if t0 <= t < t1:
        a = smooth(seg(t, t0, t0 + .3)) * (1 - smooth(seg(t, t1 - .3, t1)))
        L.sprite(note('CO is shown in red.\nIn real life you can\'t see it or smell it.', 28), Wd / 2, .33 * Ht, 1.0, alpha=a, name='rednote')

# ------------------------------------------------------------------ choice cards
CARDS = [('A', 'OPEN THE\nWINDOW'), ('B', 'PAINKILLER\n& BED'), ('C', 'WAKE ALL,\nGET OUT')]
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
    if info['shot'] not in ('S4', 'S4F') or t < wl('open', 4) - .05: return
    y = .62 * Ht
    apps = [wl('open', 4), wl('take', 4), wl('wake', 4)]
    hl_i = 0 if t < apps[1] else 1 if t < apps[2] else 2
    frz = info.get('frozen', 0)
    for i in range(3):
        if t < apps[i] - .05: continue
        sc = pop(t, apps[i] - .05)
        if frz > 0: sc *= 1 + .03 * np.sin(t * 7 + i)
        L.sprite(card(i, hl=(i == hl_i and t < lt(5)) or frz > 0), Wd / 2 + (i - 1) * 318 * S, y, sc, name=f'card{i}', clamp=False)
    if t > wt('Pick') - .05:
        L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, .73 * Ht, pop(t, wt('Pick') - .05), name='comment', clamp=False)
    c0, c1 = shots.FREEZE
    if c0 <= t < c1:
        u = (t - c0) / (c1 - c0); n = 3 - min(2, int(u * 3)); fu = (u * 3) % 1.0
        L.sprite(outlined(str(n), 220, fill=WHT, sw=12), Wd * .84, .46 * Ht, 1.15 - .15 * ease_out(min(1, fu * 4)),
                 alpha=1 - smooth(seg(fu, .8, 1.0)) * (n == 1), name='count')

def recap(L, t):
    words = [('WAKE UP.', wl('wake', 11)), ('GET OUT.', wl('get', 11)), ('BREATHE.', wl('breathe', 11))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        L.sprite(outlined(w, 124, fill=GRN if i == 1 else WHT, sw=10), Wd / 2, .2 * Ht + i * 150 * S, pop(t, t0, .22), name=f'recap{i}')

FOOT_END = "Fit a carbon monoxide alarm.\nHeadache, dizzy or sick at night with a generator on?\nGet everyone out, then get medical help."
def note(text, size=30):
    f = F(size, False); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.multiline_textbbox((0, 0), text, font=f, spacing=int(6 * S), align='center')
    px, py = int(24 * S), int(12 * S); w, h = int(r - l + 2 * px), int(b - tp + 2 * py)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(20 * S), fill=(8, 10, 16, 200))
    dd.multiline_text((px - l, py - tp), text, font=f, fill=WHT, spacing=int(6 * S), align='center')
    return im

def distance(L, c, t, t0):
    """the 20 ft / 6 m from the house wall to the generator, drawn on the ground"""
    import set9 as St
    a = St.YARD + np.array([St.GEN_YARD[0] - St.YARD[0], .05, -.15]); b = St.GEN_YARD + np.array([0, .05, -.4])
    k = smooth(seg(t, t0, t0 + .7))
    path_arrow(L, c, [a + (b - a) * u for u in np.linspace(0, 1, 6)], k, col=GRN, w=11)
    path_arrow(L, c, [b + (a - b) * u for u in np.linspace(0, 1, 6)], k, col=GRN, w=11)
    m = project(c, (a + b) / 2 + np.array([0, .6, 0]))
    if m is not None and k > .6:
        L.sprite(chip('20 FT · 6 M', 44, GRN), m[0], m[1], pop(t, t0 + .5), name='dist')

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    c = sc['cam']; sh = info['shot']; FACE[0] = None
    hi = info.get('info', {})
    L = Layer(t)
    if hi.get('face') is not None and sh != 'T0' and not info.get('top') and not info.get('wide'):
        fb = FR.face_box(project, c, [hi['face']], W=Wd, H=Ht)
        if fb is not None:
            h = fb[3] - fb[1]; FACE[0] = (fb[0] - .1 * h, fb[1] - .2 * h, fb[2] + .1 * h, fb[3] + .1 * h)
    cover(L, t, info); clock(L, t, info)
    face = hi.get('face')
    if sh == 'T0':
        L.sprite(chip("YOU CAN'T SMELL IT", 50, RED), Wd / 2, .8 * Ht, 1.0, name='hook')
    elif sh == 'S1':
        red_note(L, t, wt('smell') - .2, le(1) + .3)
    elif sh == 'S2':
        fact(L, t, 'GENERATOR IN THE NEXT ROOM', wl("generator's", 2) - .1, col=YEL, name='nextroom', y=.2)
    elif sh == 'S3':
        fact(L, t, 'HEADACHE · DIZZY · WEAK', wl('pounding', 3) - .05, col=RED, name='symptoms', y=.24)
    elif sh == 'S4':
        if t < wl('open', 4) - .1:
            L.sprite(CD.brain_card('BRAIN TRAP', 'Your brain says:\n"I\'m just tired. Sleep more."', S, 820), Wd / 2, .3 * Ht, pop(t, lt(4) - .05), name='brain')
        ring(L, c, face, t, lt(4) + .1)
    elif sh == 'S5':
        header(L, t, 'A  ·  OPEN THE WINDOW', lt(6) - .05, col=RED, y=.2)
        fact(L, t, 'NOT ENOUGH TO CLEAR IT', wl('enough', 6) - .1, col=RED, name='notenough', y=.68)
    elif sh == 'S6':
        header(L, t, 'B  ·  PAINKILLER & BED', lt(7) - .05, col=RED)
        fact(L, t, 'NO SMELL. NO COLOUR.', wl('smell', 7) - .1, col=YEL, name='nosmell')
    elif sh == 'S7':
        header(L, t, 'C  ·  GET OUT', lt(8) - .05, col=GRN)
        fact(L, t, 'WAKE EVERYONE', wl('wake', 8) - .1, col=GRN, name='wakeall')
    elif sh == 'S7b':
        header(L, t, 'ON YOUR WAY OUT?', wl('if', 8) - .05, col=GRN, y=.13)
        fact(L, t, 'SWITCH IT OFF', wl('switch', 8) - .1, col=GRN, name='switchoff', y=.68)
    elif sh == 'S8':
        fact(L, t, 'SHOUT FOR NEIGHBOURS', wl('shout', 9) - .1, col=GRN, name='neighbours', y=.2)
        fact(L, t, 'OR CALL FOR HELP', wl('call', 9) - .1, col=GRN, name='callhelp', y=.27)
        fact(L, t, "DON'T GO BACK IN", wl("don't", 9) - .1, col=YEL, name='dontgoback', y=.34)
    elif sh == 'S9':
        distance(L, c, t, wl('twenty', 10) - .1)
        fact(L, t, 'NEVER INDOORS. NEVER IN A GARAGE.', wl('never', 10) - .1, col=RED, name='never', y=.2)
    elif sh == 'S10':
        recap(L, t)
    elif sh == 'S11':
        L.sprite(note(FOOT_END), Wd / 2, .14 * Ht, 1.0, alpha=seg(t, lt(12), lt(12) + .3), name='foot')
    draw_cards(L, t, info)
    draw_captions(L, t, c)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
