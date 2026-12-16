"""Scrapreel collage engine: every frame is a pure function of time, built from old footage and cut-out pictures.

Pictures are float32 BGR arrays, 0..1, shape (H, W, 3). Cut-outs are premultiplied BGRA.
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 24
CX = W // 2
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def hx(s):
    """'ff2a1f' -> BGR floats"""
    s = s.lstrip('#')
    return np.array([int(s[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255


INK, CREAM, RED, GOLD, COBALT, PINK, MINT, ORANGE, PLUM = [hx(c) for c in (
    '150a2b', 'fff1d2', 'ff2a1f', 'ffc21a', '1a3cff', 'ff4f9a', '27d6a4', 'ff7a12', '3b0d5c')]
PALETTES = dict(
    fire=('14041f', '7a0f2e', 'ff3b14', 'ffc21a', 'fff6d8'), candy=('1b0b4a', '7b1fa2', 'ff3f8e', 'ff9d6b', 'fff3c9'),
    sea=('06122e', '0f3d8f', '13a6c8', '7ff0c8', 'fffbe0'), royal=('0b0630', '2a1aa8', 'ff2a5c', 'ffb000', 'fff4cf'),
    jade=('06251f', '0b6b5a', '22c58b', 'ffe14d', 'fffbe6'), acid=('1a0033', '5b00d6', '00b8ff', 'd8ff3a', 'ffffff'),
    blood=('0a0210', '4a0520', 'c4122a', 'ff6a3a', 'ffe9c9'), ink=('0b0716', '2a2140', '7a6f8f', 'd9cdbb', 'fff6e0'),
    deep=('01040f', '041233', '0b2c66', '2f6aa8', 'a9d2e8'))
LUT = {}


def add_palette(name, colours):
    x = np.linspace(0, 1, 1024)
    c = np.array([hx(v) for v in colours])
    LUT[name] = np.stack([np.interp(x, np.linspace(0, 1, len(colours)), c[:, j]) for j in range(3)], -1).astype(np.float32)


for _n, _c in PALETTES.items():
    add_palette(_n, _c)

# ---------------------------------------------------------------- small maths
clamp = lambda x, a=0., b=1.: min(max(x, a), b)
ease_out = lambda x, p=3: 1 - (1 - clamp(x)) ** p          # arrive: fast, then settle
ease_in = lambda x, p=3: clamp(x) ** p                     # leave: slow, then go


def back(x, s=1.9):
    """arrive with one small overshoot"""
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def rnd(*a):
    """repeatable random number 0..1 from any numbers"""
    return (np.sin(np.dot(a, [12.9898, 78.233, 37.719, 4.581][:len(a)])) * 43758.5453) % 1


# ---------------------------------------------------------------- footage
_caps, _levels = {}, {}
FOOTAGE = 'footage'


def grab(name, t):
    """one frame of footage/<name>.mp4 at t seconds (loops), with the scan edge trimmed. A picture path (pictures/sky.jpg) is a still."""
    if name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
        if name not in _caps:
            f = cv2.imread(name)
            if f is None:
                raise SystemExit(f'Cannot read {name}')
            s = min(1, 2048 / max(f.shape[:2]))
            _caps[name] = [None, 0, cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), 240]
        return _caps[name][2]
    c = _caps.setdefault(name, [cv2.VideoCapture(f'{FOOTAGE}/{name}.mp4'), -9, None, 0])
    if not c[3]:
        c[3] = int(c[0].get(cv2.CAP_PROP_FRAME_COUNT))
        if not c[3]:
            raise SystemExit(f'Cannot read {FOOTAGE}/{name}.mp4. Run find_footage.py grab first.')
    i = int(round(max(0, t) * 24)) % max(1, c[3] - 2)
    if i != c[1]:
        if c[1] < i <= c[1] + 8:
            for _ in range(i - c[1] - 1):
                c[0].grab()
        else:
            c[0].set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = c[0].read()
        if ok:
            c[2] = f
        elif c[2] is None:
            raise SystemExit(f'{FOOTAGE}/{name}.mp4 has no picture at {t:.1f} s. Delete it and run find_footage.py grab again.')
        c[1] = i
    f = c[2]
    m = int(f.shape[0] * .022)
    return f[m:-m, m:-m]


def gray(name, t):
    """black-and-white frame, levels stretched so faded film still prints hard"""
    g = cv2.cvtColor(grab(name, t), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    if name not in _levels:
        k = _caps[name][3] / 24
        v = np.concatenate([cv2.cvtColor(grab(name, x), cv2.COLOR_BGR2GRAY)[::8, ::8].ravel() for x in np.linspace(.2, max(.3, k - .3), 7)]) / 255.
        a = np.percentile(v, 3)
        _levels[name] = (a, max(np.percentile(v, 99.2), a + .12))
    a, b = _levels[name]
    b = max(b * .6, np.percentile(g[::6, ::6], 99.4))
    a = min(a, np.percentile(g[::6, ::6], 4) + .01)
    return np.clip((g - a) / (b - a), 0, 1)


def color(name, t, sat=1.4, floor=.25):
    """colour frame, brightened and saturated. Raise floor (to .8) for shots that start in the dark."""
    f = grab(name, t).astype(np.float32) / 255
    b = np.percentile(f[::6, ::6], 99.3)
    f = np.clip((f - .03) / max(b - .03, floor), 0, 1) ** .82
    l = f @ np.array([.114, .587, .299], np.float32)
    return np.clip(l[..., None] + (f - l[..., None]) * sat, 0, 1)


_a, _b = (XX + YY) * .7071, (XX - YY) * .7071
DOTS = np.cos(_a * 2 * np.pi / 11) * np.cos(_b * 2 * np.pi / 11)


def tone(g, palette, dot=.2):
    """print a grey picture in five inks, with halftone dots. The dots make soft 480-line film look crisp."""
    if g.shape == (H, W) and dot:
        g = g + DOTS * dot * (1 - .55 * np.abs(2 * g - 1))
    return LUT[palette][(np.clip(g, 0, 1) * 1023).astype(np.int32)]


# ---------------------------------------------------------------- whole-frame pictures
def fit(f, z=1., cx=.5, cy=.5, oy=H / 2):
    """cover the frame; (cx, cy) of the source lands at the middle, at height oy"""
    fh, fw = f.shape[:2]
    s = max(W / fw, H / fh) * z
    m = np.float32([[s, 0, CX - s * cx * fw], [0, s, oy - s * cy * fh]])
    return cv2.warpAffine(f, m, (W, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT_101)


def mirror(x):
    """left half copied to the right: instant cathedral"""
    x = x.copy()
    x[:, W // 2:] = x[:, :W // 2][:, ::-1]
    return x


_polar = {}


def polar(cy):
    if cy not in _polar:
        dx, dy = XX - CX, YY - cy
        _polar[cy] = (np.hypot(dx, dy), np.arctan2(dy, dx))
    return _polar[cy]


def kaleido(f, n=8, rot=0., zoom=1., cy=760, sx=.5, sy=.5, twist=0.):
    """n-way kaleidoscope around (middle, cy), looking at point (sx, sy) of the source"""
    r, a = polar(cy)
    seg = 2 * np.pi / n
    b = np.abs(np.mod(a + rot + twist * r / 900, seg) - seg / 2)
    fh, fw = f.shape[:2]
    rr = r * zoom * fh / H
    return cv2.remap(f, (sx * fw + rr * np.cos(b)).astype(np.float32), (sy * fh + rr * np.sin(b)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def rays(n, rot, c1, c2, cy=760, soft=.03, curl=0.):
    """sunburst"""
    r, a = polar(cy)
    v = np.mod((a + rot + curl * r / 1000) * n / (2 * np.pi), 1)
    k = np.clip((np.abs(v - .5) - .25) / soft * .5 + .5, 0, 1)[..., None]
    return (c1 * (1 - k) + c2 * k).astype(np.float32)


# ---------------------------------------------------------------- cut-outs
_cuts = {}


def cut(name):
    """a cut-out with transparency: project cutouts/ first, then the ones that ship with the skill"""
    if name not in _cuts:
        for base in ('cutouts', f'{SKILL}/assets/cutouts'):
            for ext in ('png', 'webp'):
                p = f'{base}/{name}.{ext}'
                if os.path.exists(p):
                    a = cv2.imread(p, -1).astype(np.float32) / 255
                    a[..., :3] *= a[..., 3:]
                    mips = [a]
                    while max(mips[-1].shape[:2]) > 160:
                        mips.append(cv2.resize(mips[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
                    _cuts[name] = mips
                    return mips
        raise SystemExit(f'No cut-out called {name} in cutouts/ or the skill.')
    return _cuts[name]


def paste(d, a, x, y, w, ang=0., al=1., flip=False, ax=.5, ay=.5, sh=0, sy=1., tint=None):
    """Paste cut-out a (name or BGRA) onto d. Its (ax, ay) point lands on (x, y); w is its width on screen; sh is a soft shadow."""
    if al <= 0 or w < 2:
        return d
    mips = cut(a) if isinstance(a, str) else [a]
    i = 0
    while i + 1 < len(mips) and mips[i + 1].shape[1] >= w:
        i += 1
    a = mips[i]
    h0, w0 = a.shape[:2]
    s, c, q, fx = w / w0, np.cos(ang), np.sin(ang), -1 if flip else 1
    m = np.float32([[s * c * fx, -s * sy * q, 0], [s * q * fx, s * sy * c, 0]])
    m[:, 2] = [x - m[0, 0] * ax * w0 - m[0, 1] * ay * h0, y - m[1, 0] * ax * w0 - m[1, 1] * ay * h0]
    p = m @ np.float32([[0, w0, 0, w0], [0, 0, h0, h0], [1, 1, 1, 1]])
    g = sh * 2 + 3
    x0, x1 = int(max(0, p[0].min() - g)), int(min(W, p[0].max() + g))
    y0, y1 = int(max(0, p[1].min() - g)), int(min(H, p[1].max() + g + sh))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return d
    m[:, 2] -= [x0, y0]
    z = np.clip(cv2.warpAffine(a, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR if s < 1.2 else cv2.INTER_CUBIC, borderValue=(0, 0, 0, 0)), 0, 1)
    if tint is not None:
        z[..., :3] *= np.asarray(tint, np.float32)
    r = d[y0:y1, x0:x1]
    if sh and min(z.shape[:2]) > sh + 2:
        k = np.zeros_like(z[..., 3])
        k[sh:] = z[:-sh, :, 3]
        r *= 1 - cv2.GaussianBlur(k, (0, 0), sh * .6, borderType=cv2.BORDER_REPLICATE)[..., None] * .6 * al * (1 - z[..., 3:])
    r *= 1 - z[..., 3:] * al
    r += z[..., :3] * al
    return d


def pair(d, a, x, y, w, ang=0., **k):
    """the same cut-out on the left and mirrored on the right"""
    paste(d, a, x, y, w, ang, **k)
    return paste(d, a, W - x, y, w, -ang, flip=True, **k)


def crop(f, w, h):
    fh, fw = f.shape[:2]
    s = max(w / fw, h / fh)
    g = cv2.resize(f, (int(fw * s + 1), int(fh * s + 1)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y, x = (g.shape[0] - h) // 2, (g.shape[1] - w) // 2
    return np.clip(g[y:y + h, x:x + w], 0, 1)


def card(f, w, h, pad=14):
    """a picture as a print with a cream border"""
    o = np.ones((h + 2 * pad, w + 2 * pad, 4), np.float32)
    o[..., :3] = CREAM
    o[pad:pad + h, pad:pad + w, :3] = crop(f, w, h)
    return o


def oval(d, f, x, y, w, frame='frame_oval', ang=0.):
    """a picture inside the gilded oval frame"""
    w2, h2 = int(w), int(w * 1.22)
    yy, xx = np.mgrid[0:h2, 0:w2]
    m = np.clip((1 - np.hypot((xx - w2 / 2) / (w2 / 2 - 3), (yy - h2 / 2) / (h2 / 2 - 3))) * 70, 0, 1).astype(np.float32)[..., None]
    paste(d, np.dstack([crop(f, w2, h2) * m, m]), x, y, w, ang)
    return paste(d, frame, x, y - w * .065, w * 1.56, ang, sh=26)


def disc(f, size):
    """a round picture with a gold rim"""
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - size / 2, yy - size / 2)
    m = np.clip(size / 2 - 2 - r, 0, 1).astype(np.float32)[..., None]
    e = np.clip(r - (size / 2 - size * .035), 0, 1).astype(np.float32)[..., None]
    return np.dstack([(crop(f, size, size) * (1 - e) + GOLD * e) * m, m]).astype(np.float32)


# ---------------------------------------------------------------- type
HEAVY, FANCY = 'GasoekOne-Regular', 'Shrikhand-Regular'
_fonts, _words = {}, {}


def font(name, size):
    if (name, size) not in _fonts:
        p = next((q for q in (f'fonts/{name}.ttf', f'{SKILL}/assets/fonts/{name}.ttf', name) if os.path.exists(q)), None)
        _fonts[(name, size)] = ImageFont.truetype(p, size)
    return _fonts[(name, size)]


def word(s, fn, size, fill=CREAM, line=INK, block=RED, stroke=.075):
    """one word as poster lettering: fill, outline, and a solid block shadow"""
    k = (s, fn, size, tuple(fill), tuple(line), None if block is None else tuple(block), stroke)
    if k not in _words:
        f = font(fn, size)
        b = f.getbbox(s)
        p = int(size * .22) + 4
        w, h = int(b[2] - b[0] + 2 * p), int(b[3] - b[1] + 2 * p)

        def mask(sw):
            im = Image.new('L', (w, h))
            ImageDraw.Draw(im).text((p - b[0], p - b[1]), s, font=f, fill=255, stroke_width=sw, stroke_fill=255)
            return np.array(im).astype(np.float32) / 255
        a0, a1 = mask(0), mask(max(1, int(size * stroke)))
        o = np.zeros((h, w, 4), np.float32)
        if block is not None:
            e = a1.copy()
            for q in range(1, max(2, int(size * .085)) + 1):
                e = np.maximum(e, np.roll(a1, (q, q), (0, 1)))
            o[..., :3], o[..., 3] = block * e[..., None], e
        o[..., :3] = o[..., :3] * (1 - a1[..., None]) + line * a1[..., None]
        o[..., 3] = np.maximum(o[..., 3], a1)
        o[..., :3] = o[..., :3] * (1 - a0[..., None]) + fill * a0[..., None]
        _words[k] = o
    return _words[k]


def layout(lines, max_w=950, max_size=260, gap=.9, cy=1150):
    """[[(text, font), ...], ...] -> one (text, font, size, x, y) per word; every line grows to fill max_w"""
    sizes = []
    for ln in lines:
        s = max_size
        while sum(font(f, s).getlength(w) for w, f in ln) + font(HEAVY, s).getlength(' ') * .8 * (len(ln) - 1) > max_w and s > 30:
            s -= 4
        sizes.append(s)
    y = max(140, cy - sum(s * gap for s in sizes) / 2)       # never under the app's top bar
    out = []
    for ln, s in zip(lines, sizes):
        sp = font(HEAVY, s).getlength(' ') * .8
        x = CX - (sum(font(f, s).getlength(w) for w, f in ln) + sp * (len(ln) - 1)) / 2
        for w, f in ln:
            l = font(f, s).getlength(w)
            out.append((w, f, s, x + l / 2, y + s * gap / 2))
            x += l + sp
        y += s * gap
    return out


SMALL = set('a an the and or of to in on it is i you your we our this that with for at by as be my me so but from'.split())


def auto_lines(text, per_line=11, most=3):
    """split a spoken line into at most three poster lines: small words in the fancy face, the rest heavy capitals"""
    while True:
        lines, cur, n = [], [], 0
        for w in text.split():
            bare = w.strip('.,!?;:').lower()
            if cur and n + len(w) > per_line:
                lines.append(cur)
                cur, n = [], 0
            cur.append((w.strip(',;:').upper().rstrip('.'), FANCY if bare in SMALL else HEAVY))
            n += len(w) + 1
        lines.append(cur)
        if len(lines) <= most:
            return lines
        per_line += 1


def say(d, t, places, times, ghost=0., jitter=0., al=1., **style):
    """draw words as they are spoken. ghost > 0 shows the words that are still to come, in ink."""
    i24 = int(round(t * 24))
    for i, ((w, fn, s, x, y), tw) in enumerate(zip(places, times)):
        u = (t - tw) * 24 + 1.2
        if u < 0:
            if ghost:
                im = word(w, fn, s, fill=INK, line=CREAM, block=None, stroke=.03)
                paste(d, im, x, y, im.shape[1], al=ghost)
            continue
        im = word(w, fn, s, **style)
        paste(d, im, x + (rnd(i, i24) - .5) * 2 * jitter, y + (rnd(i, i24, 3) - .5) * 2 * jitter, im.shape[1] * (1 + .2 * np.exp(-u / 1.4)), al=al)
    return d


# ---------------------------------------------------------------- damage
def split(x, p, q=0):
    """pull the red and blue inks apart"""
    y = x.copy()
    y[..., 2] = np.roll(x[..., 2], (int(q), int(p)), (0, 1))
    y[..., 0] = np.roll(x[..., 0], (int(-q), int(-p)), (0, 1))
    return y


def tear(x, seed, n=9, amp=200):
    """horizontal strips slip sideways, like a bad tape"""
    r, y = np.random.default_rng(seed), x.copy()
    for _ in range(n):
        a = r.integers(0, H - 40)
        b = a + r.integers(8, 150)
        y[a:b] = np.roll(x[a:b], int(r.normal(0, amp)), 1)
    return y


def blocks(x, seed, n=40, s=90):
    """digital blocks land in the wrong place"""
    r, y = np.random.default_rng(seed), x.copy()
    for _ in range(n):
        w, h = s * r.integers(1, 5), s // 2 * r.integers(1, 3)
        a, b, c, e = r.integers(0, H - h), r.integers(0, W - w), r.integers(0, H - h), r.integers(0, W - w)
        y[a:a + h, b:b + w] = x[c:c + h, e:e + w]
    return y


def slices(layers, seed, n=8, amp=150, vertical=False):
    """cut the picture into strips, slide them, and fill some strips from the other layers"""
    r = np.random.default_rng(seed)
    L = W if vertical else H
    e = np.sort(np.r_[0, r.integers(60, L - 60, n), L])
    y = np.zeros_like(layers[0])
    for j, (a, b) in enumerate(zip(e[:-1], e[1:])):
        s = layers[(0, 1, 0, 2, 0)[(j + seed) % 5] % len(layers)]
        o, c = int(r.normal(0, amp)), INK if j % 2 else CREAM
        if vertical:
            y[:, a:b] = np.roll(s[:, a:b], o, 0)
            y[:, a:a + 7] = c
        else:
            y[a:b] = np.roll(s[a:b], o, 1)
            y[a:a + 7] = c
    return y


def snow(seed):
    n = cv2.resize(np.random.default_rng(seed).random((H // 4, W // 4)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    return np.repeat((n * (.55 + .45 * np.sin(YY * .012 + seed)))[..., None], 3, -1)


def rush(x, k, cy=760, n=5):
    """zoom blur"""
    if k < .004:
        return x
    o = x.copy()
    for i in range(1, n):
        z = 1 + k * i / n
        o += cv2.warpAffine(x, np.float32([[z, 0, CX * (1 - z)], [0, z, cy * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return o / n


def camera(x, z=1., ang=0., dx=0., dy=0., cy=760):
    """move the whole picture. z < 1 shows mirrored copies around the edge: a wall of pictures."""
    c, q = z * np.cos(ang), z * np.sin(ang)
    return cv2.warpAffine(x, np.float32([[c, -q, CX - c * CX + q * cy + dx], [q, c, cy - q * CX - c * cy + dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def confetti(x, t, n=150):
    for i in range(n):
        p = (t * (.35 + .4 * rnd(i, 1)) + rnd(i, 2)) % 1
        c = (RED, GOLD, CREAM, PINK, COBALT, MINT)[i % 6]
        w, an = 12 + 20 * rnd(i, 4), t * (4 + 6 * rnd(i, 5)) + i
        hh = w * .6 * abs(np.cos(t * 9 + i))
        r = np.float32([[np.cos(an), -np.sin(an)], [np.sin(an), np.cos(an)]])
        q = (np.float32([[-w, -hh], [w, -hh], [w, hh], [-w, hh]]) @ r.T + [W * rnd(i, 3) + 60 * np.sin(t * 4 + i), -60 + (H + 120) * p]).astype(np.int32)
        cv2.fillConvexPoly(x, q, tuple(float(v) for v in c), cv2.LINE_AA)
    return x


def finish(x, t, grain=.055, vignette=.3):
    """film grain and a soft dark edge on every frame"""
    g = np.random.default_rng(int(round(t * 24)) + 5).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    l = x.mean(-1)
    x = x + (g * grain * (.35 + .65 * (1 - np.abs(2 * l - 1))))[..., None]
    e = ((XX - CX) / 900) ** 2 + ((YY - H / 2) / 1500) ** 2
    return np.clip(x * (1 - vignette * np.clip(e - .12, 0, 1))[..., None], 0, 1)
