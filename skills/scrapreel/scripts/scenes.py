"""Scrapreel scenes. A scene is a function (b, t, u) -> picture.

b is one beat from cues.json (with start, end, until, words, clips ...), t is film time, u is seconds since the beat began.
Add your own: write scene_<name>(b, t, u) in a scenes.py inside the project folder. It is loaded on top of this one.
"""
import json
import os

import cv2
import numpy as np

from collage import *
import collage as c

CUES = json.load(open('cues.json'))
BEATS, EVENTS, TOTAL = CUES['beats'], CUES['events'], CUES['duration']
ARM_A, ARM_B = (1.6, .8, 1.0), (.5, 1.1, 1.55)
COLD = (hx('7fd4ff'))


# ---------------------------------------------------------------- helpers
def since(t, *kinds):
    v = [t - e[0] for e in EVENTS if e[1] in kinds and e[0] <= t + .02]
    return min(v) if v else 9


def count(t, kind, after=0):
    return sum(1 for e in EVENTS if e[1] == kind and after - .02 <= e[0] <= t + .02)


def entry(b, i):
    """clips can be 'name' or {'clip': name, 'at': seconds, 'palette': name, 'speed': 1}"""
    e = b['clips'][i % len(b['clips'])]
    return dict(clip=e) if isinstance(e, str) else e


def raw(b, i, u, floor=.25):
    """the i-th clip of the beat at u seconds: real colours, or printed in a palette"""
    e = entry(b, i)
    x = e.get('at', 0) + u * e.get('speed', 1)
    if e.get('palette'):
        return LUT[e['palette']][(gray(e['clip'], x) * 1023).astype(int)]
    return color(e['clip'], x, b.get('saturation', 1.4), floor)


def inks(b, i, u):
    e = entry(b, i)
    return gray(e['clip'], e.get('at', 0) + u * e.get('speed', 1))


def pal(b, i, default='fire'):
    return entry(b, i).get('palette') or default


def all_clips():
    seen = []
    for b in BEATS:
        for e in b.get('clips', []):
            if e not in seen:
                seen.append(e)
    return dict(clips=seen)


def caption(x, b, t, cy=None, **k):
    """the spoken words, as poster lettering, inside the area the apps leave free"""
    if not b['words']:
        return x
    if b.get('lines'):                                      # hand-set lines: ["YOU built", "A business"]; CAPS = heavy, lower = fancy
        lines = [[(w, HEAVY if w.isupper() and len(w) > 2 or k.get('heavy') else FANCY) for w in l.split()] for l in b['lines']]
    else:
        lines = auto_lines(b['say'])
    k.pop('heavy', None)
    o = layout(lines, k.pop('max_w', 950), k.pop('size', b.get('size', 250)), .9, cy or b.get('caption_y', 1150))
    if len(o) != len(b['words']):
        raise SystemExit(f"Beat '{b['say']}': lines must contain the same words as say")
    if b is BEATS[0]:
        k.setdefault('ghost', 1)                            # the first line is readable from the very first frame
    return say(x, t, o, b['words'], **k)


def shake(t, kinds=('cannon', 'hit'), amp=40):
    k, i = np.exp(-since(t, *kinds) * 8) * amp, int(t * 24)
    return (rnd(i, 1) - .5) * 2 * k, (rnd(i, 2) - .5) * 2 * k


def arms(x, t, n=14, R=430, w=150, cy=700, sp=1.2, grow=1.):
    for i in range(n):
        a = 2 * np.pi * i / n + t * sp
        paste(x, 'plaster_arm', CX + np.sin(a) * R * grow, cy - np.cos(a) * R * grow, w, a, sh=10, tint=ARM_B if i % 2 else ARM_A)
    return x


def butterflies(x, t, n=8, seed=0, al=1.):
    for i in range(n):
        p = (t * (.1 + .08 * rnd(i, seed)) + rnd(i, seed, 2)) % 1
        f = .35 + .65 * abs(np.sin(t * 17 + i * 2))
        paste(x, 'butterfly', W * (rnd(i, seed, 3) + .25 * np.sin(t * 2 + i)), H * (1.15 - 1.35 * p), (150 + 170 * rnd(i, seed, 5)) * f, np.sin(t * 2.3 + i) * .35, al=al, sh=10, sy=1 / f)
    return x


def corners(x, t, k=1.):
    """jellyfish and flowers grow in from the edges"""
    s = np.sin(t * 5) * .05
    pair(x, 'jellyfish_blue', 110 - (1 - k) * 500, 310, 540, .35 + s, sh=16)
    pair(x, 'jellyfish_amber', 60 - (1 - k) * 500, 1060, 420, .2 - s, sh=16)
    pair(x, 'flowers', 60 - (1 - k) * 500, 1680, 640, -.1, sh=16)
    return x


# ---------------------------------------------------------------- 1. hook: a huge cut-out face on a sunburst
FY = 700


def face(b, u, z, palette, bg):
    e = entry(b, 0)
    g = gray(e['clip'], e.get('at', 0) + u * e.get('speed', 1))
    x = tone(fit(g, z, e.get('cx', .5), e.get('cy', .5), FY), palette, .24)
    k = z / .62
    d = ((np.abs(XX - CX) / (455 * k)) ** 2.6 + (np.abs(YY - (FY - 40 * k)) / (590 * k)) ** 2.6) ** (1 / 2.6)
    m, rim = np.clip((1 - d) * 60, 0, 1)[..., None], np.clip((1.018 - d) * 60, 0, 1)[..., None]
    return (x * m + (1 - m) * (CREAM * rim + bg * (1 - rim))).astype(np.float32)


def burst(b, t):
    x = rays(22, -t * 1.5, RED, GOLD, FY)
    if len(b['clips']) > 1:
        x = x * .72 + kaleido(raw(b, 1, t * 2), 10, t * 1.8, 1.1, FY, .45, .62) * .4
    return np.clip(x, 0, 1).astype(np.float32)


def scene_face(b, t, u):
    d = b['until'] - b['start']
    n = count(t, 'stutter', b['start'])
    z = .62 + .9 * max(0, (u / d - .35) / .65) ** 1.6
    p = ('candy', 'fire', 'acid', 'royal', 'fire', 'jade')[n % 6] if since(t, 'stutter') < .1 else pal(b, 0, 'candy')
    x = burst(b, t)
    corners(x, t)
    for j, (dx, a, w, name) in enumerate(((330, .75, 430, 'flowers_tulips'), (190, .35, 520, 'flowers'))):
        pair(x, name, CX - dx * z / .62, FY - 270 * z / .62, w * z / .62, -a, ay=.9, sh=16)
    x = face(b, u, z, p, x)
    pair(x, 'flowers', 60, 1680, 640, -.1, sh=16)
    x = rush(x, .5 * max(0, (u - d + .25) / .25), 840)
    if since(t, 'stutter') < .09:
        x = tear(split(x, 34), int(t * 24), 12, 170)
    caption(x, b, t, 1180, ghost=1, jitter=14 if since(t, 'stutter') < .07 else 0)
    if t < .11:
        x = x * .9 + snow(int(t * 24)) * .14
    return x


# ---------------------------------------------------------------- 2. montage: a new mirrored world every fifth of a second
def scene_medallion(b, t, u):
    k, v = int(u / .205), u % .205
    p = ('fire', 'royal', 'jade', 'candy', 'sea')[k % 5]
    g = inks(b, k, v * 1.5)
    z = 1.35 - .25 * ease_out(v / .2)
    x = tone(mirror(fit(g, z * 1.25, .45, .5, 900)), p) if k % 2 == 0 else tone(kaleido(g, (8, 12, 6)[k % 3], k + v * 1.6, .75 / z, 760, .45, .5), p)
    s = .2 + .8 * ease_out((u + .1) / .35)
    paste(x, 'rosette_gold', CX, 690, 780 * s, u * 1.4, sh=24)
    paste(x, disc(LUT['ink'][(g * 1023).astype(int)], 420), CX, 683, 440 * s, v * .5)
    pair(x, 'jellyfish_blue', 130, 300, 470, .4 + .06 * np.sin(u * 9), sh=14)
    pair(x, 'flowers_tulips', 90, 1660 - 60 * ease_out(u / .5), 640, -.12, sh=18)
    if v < .045:
        x = split(x, 18)
    return caption(x, b, t, block=COBALT)


# ---------------------------------------------------------------- 3. hands: a wheel of plaster arms round a gilded frame
def scene_hands(b, t, u):
    x = tone(kaleido(inks(b, 0, u), 12, u * .7, .9, 700, .55, .35), 'blood', .1) * .8 + rays(28, u * .5, PLUM, RED, 700) * .35
    for ring, (n, R, w, s) in enumerate(((16, 590, 210, -.5), (12, 440, 190, .6))):
        for i in range(n):
            a = 2 * np.pi * i / n + u * s + ring
            r = R * ease_out((u - .02 * i + .1 * ring) / .35)
            paste(x, 'plaster_arm', CX + np.sin(a) * r, 700 - np.cos(a) * r, w * .8, a, tint=ARM_B if ring else ARM_A)
    paste(x, 'rosette_silver', CX, 700, 900 * ease_out(u / .4), -u * .8)
    k = int(u / .24)
    oval(x, raw(b, k, u), CX, 690, 505 * back(u / .3) * (1 + .1 * np.sin(u * 7) * np.exp(-u * 2)))
    up = ease_out((u - .05) / .4)
    pair(x, 'plaster_arm', 170, 1720 - 560 * up, 330, .16 + .03 * np.sin(u * 8), ay=.22, sh=26)
    pair(x, 'flowers', 20, 1780 - 100 * up, 620, -.15, sh=18)
    return caption(x, b, t) if not b.get('_bare') else x


# ---------------------------------------------------------------- 4. feed: the last picture becomes a post, and one thumb swipes it away
def scene_feed(b, t, u):
    i = BEATS.index(b)
    z = ease_out(u / .42, 4)
    hit = min([e[0] for e in EVENTS if e[1] == 'hit' and e[0] >= b['start']] or [b['until'] - .4])
    sl = t - hit
    x = rays(30, t * .5, COBALT, hx('401ac0'), 1000, .05)
    A = all_clips()
    for s in (-1, 1):
        for j in range(4):
            paste(x, card(raw(A, j + 4 * (s > 0), t), 420, 560), CX + s * (820 - 165 * z), -100 + j * 680 - (t * 520) % 680 - (900 * ease_out(sl / .34) if sl > 0 else 0), 448, s * .07, sh=12)
    if ('last', i) not in _keep:
        p = dict(BEATS[i - 1], _bare=True) if i else None
        base = call(p, p['until'] - .02) if p else raw(A, 0, 0)
        _keep[('last', i)] = card(base, 1020, 1860, 30)
    off = 1.25 * ease_out(sl / .34, 2.2) if sl > 0 else 0
    paste(x, _keep[('last', i)], CX, H / 2 + (1010 - H / 2) * z - off * 1750, 1140 * (1 - .52 * z), -.02 * z, sh=30)
    if off:
        paste(x, card(raw(A, 5, t), 820, 1180), CX, 2760 - off * 1400, 848, .02, sh=30)
    up = ease_out((sl + .4) / .26)
    ty = 2250 - 1130 * up - (330 * ease_out(sl / .26) if sl > 0 else 0) + (1500 * ease_in((sl - .28) / .2, 2) if sl > .28 else 0)
    paste(x, 'thumb', CX + 110 - 30 * up, ty, 1000, -.06 - (.16 * ease_out(sl / .3) if sl > 0 else 0), ay=.1, sh=40)
    caption(x, b, t, 330, size=230)
    if 0 <= sl < .5:
        jx, jy = shake(t, ('hit',), 46)
        x = camera(x, 1.03 + .1 * np.exp(-sl * 9), 0, jx, jy)
        x = split(x, 30) if sl < .06 else x
    return x


# ---------------------------------------------------------------- 5. rush: the column of posts runs away
def scene_rush(b, t, u):
    A, v, pos = all_clips(), 2.2 + 12 * u ** 1.3, 1 + 2.2 * u + 5.2 * u ** 2.3
    n = 1 if v < 5 else min(6, int(v / 1.8))
    back_ = rays(40, t * (2 + u * 3), ORANGE, RED, 960, .05)
    acc = 0
    for k in range(n):
        x, p = back_.copy(), pos + v / 24 * .75 * k / n
        for j in range(int(p) - 1, int(p) + 3):
            paste(x, card(raw(A, j, t), 820, 1040), CX, 900 + (j - p) * 1100, 848, (rnd(j) - .5) * .05, sh=20 if n == 1 else 0)
        acc = acc + x
    x = rush(acc / n, .1 + .25 * clamp(u - .5), 960, 4)
    rep = count(t, 'swipe', b['start'])
    if since(t, 'swipe') < .09:
        x = split(x, 26, 40)
    if not rep:
        return caption(x, b, t, 1120, block=COBALT)
    for j in range(5):                                      # the words repeat because the voice repeats
        y = (j - 2) * 330 + 960 - (u * 2600) % 330
        o = layout([[(w.upper().strip('.,'), HEAVY) for w in b['say'].split()[-3:]]], 1000, 210, 1, y)
        say(x, t, o, [0] * len(o), al=1 if j == 2 else .45, fill=CREAM if j % 2 else GOLD)
    return x


# ---------------------------------------------------------------- 6. melt: every row of the picture comes from a different moment
_keep = {}


def scene_melt(b, t, u):
    e = entry(b, 0)
    if 'slit' not in _keep:
        s = np.stack([cv2.resize(np.clip(grab(e['clip'], e.get('at', 0) + i / 24).astype(np.float32) * 1.45 / 255, 0, 1), (540, 405)) for i in range(150)])
        p = np.pad(s, ((3, 3), (0, 0), (0, 0), (0, 0)), mode='edge')
        _keep['slit'] = sum(k * p[j:j + 150] for j, k in enumerate(np.float32([.06, .12, .2, .24, .2, .12, .06])))
    S = _keep['slit']
    rows = np.arange(H)
    sy = np.clip((rows - 60) / (H - 120), 0, 1)
    fi = np.clip(24 * (u * 1.9 - u * u * .45) + 58 - (10 + 80 * ease_out(u / 1.2, 2)) * (1 - sy) ** 1.2, 0, 148)
    f0, ry = fi.astype(int), 40 + sy * 340 + np.sin(rows * .006 + u * 2) * 18 * ease_out(u)
    r0 = np.clip(ry.astype(int), 0, 403)
    q, fr = (ry - r0)[:, None, None], (fi - f0)[:, None, None]
    at = lambda f: S[f, r0] * (1 - q) + S[f, r0 + 1] * q
    row = (at(f0) * (1 - fr) + at(np.minimum(f0 + 1, 149)) * fr).astype(np.float32)
    sw = np.sin(YY * .0045 + u * 1.6) * 70 * ease_out(u / 1.3) + np.sin(YY * .013 - u * 3) * 18 * ease_out(u)
    x = cv2.remap(row, ((XX - CX + sw) / W * 304 + 270).astype(np.float32), YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    l = x.mean(-1, keepdims=True)
    x = np.clip(np.clip(l + (x - l) * 1.9, 0, 1) ** .85 * 1.15, 0, 1)
    drip = 230 * ease_in((u - .1) / 1.6, 1.4)
    my = (YY - drip * (.5 + .5 * np.sin(XX * .021 + 1.7)) * np.clip((YY - 820) / 420, 0, 1.4)).astype(np.float32)
    mx = (XX + np.sin(YY * .011 + u * 3) * 26 * ease_out(u)).astype(np.float32)
    return lettering(x, lambda d: caption(d, b, t, 1060, block=PLUM), lambda a: cv2.remap(a, mx, my, cv2.INTER_LINEAR))


def lettering(x, draw, bend):
    """draw the words on their own, bend them, then lay them over the picture"""
    d0, d1 = draw(np.zeros((H, W, 3), np.float32)), draw(np.ones((H, W, 3), np.float32))
    al = np.clip(1 - (d1 - d0), 0, 1)                       # the difference between black and white ground is the transparency
    return x * (1 - bend(al)) + bend(d0)


# ---------------------------------------------------------------- 7. slices: the picture is cut on every chop of the voice
def scene_slices(b, t, u):
    n = sum(1 for q in b['chops'] if q <= t + .02)
    x = fit(raw(b, 0, u), 1.25 + .04 * n, entry(b, 0).get('cx', .5), .45, 700)
    if n:
        other = [tone(kaleido(inks(b, 1, u), 8, n, .7, 900), 'candy'), 1 - x, tone(fit(inks(b, 2, u)), 'acid'), kaleido(raw(b, 3, u), 6, n)]
        x = slices([x, other[n % 4], other[(n + 2) % 4]], 900 + n, 2 + min(n, 9), 150, n % 3 == 2)

    def bend(a):
        a, r = a.copy(), np.random.default_rng(40 + n)
        for y in range(820, 1400, 62):
            a[y:y + 62] = np.roll(a[y:y + 62], int(r.normal(0, 14 + 6 * n)) if n else 0, 1)
        return a
    x = lettering(x, lambda d: caption(d, b, t, 1080, fill=GOLD if n % 2 else CREAM), bend)
    return split(x, 24) if since(t, 'chop') < .04 else x


# ---------------------------------------------------------------- 8. pile: pictures fall until the first one is gone
SPOTS = [(250, 1500), (830, 1560), (540, 1330), (170, 1130), (900, 1180), (520, 980), (220, 760), (860, 800), (560, 620), (300, 420), (800, 400), (540, 240)]


def scene_pile(b, t, u):
    x = fit(raw(b, 0, u * .5), 1.5, entry(b, 0).get('cx', .5), .42, 700)
    caption(x, b, t, 1060, block=COBALT)
    hits, A = [e[0] for e in EVENTS if e[1] == 'card' and e[0] >= b['start']], all_clips()
    for j, (px, py) in enumerate(SPOTS):
        v = (t - (hits[j] if j < len(hits) else hits[-1] + .06 * (j - 9)) + .16) / .16
        if v <= 0:
            continue
        w, a = (560, 640, 600)[j % 3], (rnd(j, 4) - .5) * .6 + (1 - min(1, v ** 2)) * .5
        y = py - (1 - v * v) * 1500 if v < 1 else py
        hh = int(w * (1.04, .68, .9)[j % 3])
        paste(x, card(raw(A, j + 2, t * .5), int(w * .9), hh, 16), px, y, w, a, sh=34)
        if j % 3 == 0:
            paste(x, 'frame_gold', px, y, w * 1.22, a, sh=20, sy=.9)
    k = ease_out(u / 1.45, 1.6)                             # and it sinks
    cool = LUT['deep'][(np.clip(x.mean(-1) * 1.25 + .06, 0, 1) * 1023).astype(int)]
    x = (x * (1 - k * .85) + cool * k * .85) * (1 - .12 * k)
    if k > .15:
        x = cv2.GaussianBlur(x, (0, 0), k * 3.2)
    light = (np.sin(XX * .012 + np.sin(YY * .009 + t * 3) * 2.2) + np.sin(YY * .014 - t * 2.4 + np.sin(XX * .008) * 2)) * .5
    return camera(np.clip(x * (1 + .22 * k * np.clip(light, -.6, 1)[..., None]), 0, 1), 1 + .05 * k, 0, 0, k * 70)


# ---------------------------------------------------------------- 9. signal: it breaks up, then the set switches off
def scene_signal(b, t, u):
    off = t - (b['end'] - b.get('hold', 0))
    if off >= 0:
        x, cy = np.zeros((H, W, 3), np.float32), 820
        hh, ww, a = max(3, 520 * np.exp(-off * 34)), W * .62 * (1 if off < .1 else np.exp(-(off - .1) * 13)), np.exp(-off * 3.4)
        g = np.exp(-((YY - cy) / hh) ** 2 - ((XX - CX) / max(ww, 4)) ** 4) * a + np.exp(-((YY - cy) / (hh * 5 + 14)) ** 2 - ((XX - CX) / max(ww * 1.1, 26)) ** 2) * a * .4
        return x + np.clip(g, 0, 1)[..., None]
    i, n = int(t * 24), count(t, 'drop', b['start'])
    x = tone(fit(inks(b, n, u * 2), 1, entry(b, n).get('cx', .5), .5, 800), ('blood', 'acid', 'royal', 'fire', 'ink')[n % 5])
    if n:
        x = blocks(x, i // 2, 8 + 26 * n, 70 + 18 * n)
    x = split(tear(x, i, 3 + 4 * n, 60 + 70 * n), 8 + 16 * n)
    caption(x, b, t, 1040, jitter=4 + 10 * n)
    if n > 1:
        x = tear(x, i + 50, 5 * n, 40 * n)
    return x * .45 + snow(i) * .25 if since(t, 'drop') < .035 else x


# ---------------------------------------------------------------- 10. reveal: one quiet, honest picture. Keep it calm.
def scene_reveal(b, t, u):
    x = fit(raw(b, 0, u, b.get('floor', .5)), 1.22 - .05 * u, entry(b, 0).get('cx', .5), entry(b, 0).get('cy', .46), 780) * clamp(u / .12 + .2)
    x = np.clip(x * .95 + cv2.GaussianBlur(x, (0, 0), 18) * .22, 0, 1)
    o = layout([[(w, FANCY) for w in b['say'].split()]], 780, 150, .9, 1230)
    return say(x, t, o, b['words'], block=None, stroke=.04)


# ---------------------------------------------------------------- 11. frame: your product, in gold
def scene_frame(b, t, u):
    """b['images']: one or more screenshots (any size; 1160 x 1370 fits exactly). They swap through the beat."""
    d = b['until'] - b['start']
    v = np.clip(1 - np.hypot((XX - CX) / 900, (YY - 760) / 1300), 0, 1)[..., None]
    x = (hx('290517') * (.35 + .9 * v)).astype(np.float32)
    g = ease_out((u - .1) / 1.2, 2)
    x = x * (1 - g) + rays(26, t * .35, hx('6b0a33'), hx('400519'), 760) * g
    paste(x, 'rosette_gold', CX, 760, 1500 * g, t * .35, al=.9)
    butterflies(x, t, 8, 2, g)
    ims = b.get('images') or []
    n = min(len(ims) - 1, int(u / d * len(ims))) if ims else 0
    if ims:
        if ims[n] not in _keep:
            f = cv2.imread(ims[n])
            if f is None:
                raise SystemExit(f'Cannot read {ims[n]}')
            _keep[ims[n]] = crop(f.astype(np.float32) / 255, 1160, 1370)
        f = _keep[ims[n]]
    else:
        f = crop(raw(b, 0, u), 1160, 1370)
    since_swap = (u - n * d / max(1, len(ims)))
    w = 690 * (.82 + .18 * ease_out(u / .3)) * (1 + .05 * np.exp(-since_swap * 14))
    paste(x, np.dstack([f, np.ones(f.shape[:2], np.float32)]).astype(np.float32), CX, 655, w, sh=30)
    paste(x, 'frame_gold', CX, 655, w * 1.41, sh=34, sy=.914)
    for j, (name, px, y, ww, a) in enumerate((('flowers', 70, 1180, 520, -.18), ('jellyfish_blue', 100, 330, 430, .4), ('plaster_arm', 140, 1800, 230, .22), ('jellyfish_amber', 70, 800, 330, .2))):
        k = back((u - .15 - .2 * j) / .3)
        if u > .15 + .2 * j:
            pair(x, name, px - (1 - k) * 450, y, ww, a, sh=20)
    return caption(x, b, t, 1290, size=230)


# ---------------------------------------------------------------- 12. sign: light bulbs spell the words
def scene_sign(b, t, u):
    x = np.clip(kaleido(raw(b, 0, u * 1.5), 10, u, .75, 680) * 1.3, 0, 1)
    corners(x, t)
    k = 'sign' + b['say']
    if k not in _keep:
        m = np.zeros((H, W, 3), np.float32)
        for w, f, z, px, py in layout([[(w.upper().strip('.,'), HEAVY)] for w in b['say'].split()], 900, 430, .95, 720):
            q = word(w, f, z, fill=np.ones(3), line=np.ones(3), block=None, stroke=.001)
            paste(m, q, px, py, q.shape[1])
        m = m[..., 0]
        _keep[k] = m, cv2.dilate(m, np.ones((19, 19))), cv2.erode(m, np.ones((7, 7)))
    m, o, e = _keep[k]
    dots = np.exp(-((np.mod(XX, 17) - 8.5) ** 2 + (np.mod(YY, 17) - 8.5) ** 2) / 24.5) * (.72 + .28 * np.sin(np.floor(XX / 17) * .9 + np.floor(YY / 17) * .7 - t * 26))
    lit = e * dots * (.35 if int(t * 24) % 5 == 0 and u < .4 else 1)
    x = x * (1 - .93 * o[..., None]) + m[..., None] * hx('800808') + np.clip(o - cv2.erode(o, np.ones((7, 7))), 0, 1)[..., None] * GOLD
    glow = cv2.GaussianBlur(lit, (0, 0), 16)[..., None] * 2.2 + cv2.GaussianBlur(cv2.resize(lit, (W // 4, H // 4)), (0, 0), 15).repeat(4, 0).repeat(4, 1)[..., None] * 1.6
    return np.clip(x + lit[..., None] * 2.6 * hx('fff2b8') + glow * hx('ff851f'), 0, 1)


# ---------------------------------------------------------------- 13. doors: two gilded doors swing open on a light
def scene_doors(b, t, u):
    d = b['until'] - b['start']
    op = ease_out((u - .3 * d) / (.5 * d), 2.4)
    x = np.clip(fit(raw(b, 0, u), 1.45 - .35 * op, .5, .46, 800) * 1.2 + rays(32, u * .6, ORANGE * .1, GOLD, 700, .1) * (.1 + .12 * op), 0, 1)
    r, _ = polar(700)
    x = np.clip(x + np.exp(-(r / (220 + 620 * op)) ** 2)[..., None] * op * .42 * hx('ffcc73'), 0, 1).astype(np.float32)
    butterflies(x, t, 9, 4, op)
    if 'door' not in _keep:
        g = np.zeros((H, 540, 4), np.float32)
        n = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (H, 540)).astype(np.float32), (0, 0), sigmaX=1.2, sigmaY=60)
        g[..., :3], g[..., 3] = hx('6b0d12') * (1 + .5 * (n / np.abs(n).max())[..., None]), 1
        for y, h in ((60, 560), (660, 560), (1260, 600)):
            for name, w2, h2, x2, y2 in (('frame_gold', 470, h, 35, y), ('rosette_gold', 270, 230, 135, y + h // 2 - 115)):
                f, q = cv2.resize(cut(name)[0], (w2, h2), interpolation=cv2.INTER_AREA), g[y2:y2 + h2, x2:x2 + w2]
                q[:] = q * (1 - f[..., 3:]) + f
        g[:, 525:] = np.r_[GOLD * .8, 1]
        _keep['door'] = np.clip(g, 0, 1)
    D, w, y = _keep['door'], 540 * (1 - op * .8), 170 * op
    for s in (0, 1):
        src = np.float32([[0, 0], [540, 0], [540, H], [0, H]]) if not s else np.float32([[540, 0], [0, 0], [0, H], [540, H]])
        dst = np.float32([[0, -y], [w, y * .35], [w, H - y * .35], [0, H + y]])
        if s:
            dst[:, 0] = W - dst[:, 0]
        z = cv2.warpPerspective(D, cv2.getPerspectiveTransform(src, dst), (W, H))
        x = x * (1 - z[..., 3:]) + z[..., :3] * (1 - .35 * op)
    return caption(x.astype(np.float32), b, t, 1030, size=290)


# ---------------------------------------------------------------- 14. dial: the volume goes past ten
def scene_dial(b, t, u):
    d, i = b['until'] - b['start'], int(round(t * 24))
    k, a = clamp(u / (d * .8)), ease_in(u / d, 2)
    p = ('fire', 'royal', 'candy', 'acid')[int(u / .34) % 4] if u > d * .6 else 'royal'
    x = np.clip(tone(kaleido(inks(b, 0, u * 2), 12, u * (1 + 3 * a), .8 - .3 * a, 690, .45, .5, 2.5 * a), p) * .9 + rays(36, u * (1 + 4 * a), RED, GOLD, 690, .05, 3 * a) * (.2 + .5 * a), 0, 1).astype(np.float32)
    if 'dial' not in _keep:
        z, yy, xx = 900, *np.mgrid[0:900, 0:900]
        r = np.hypot(xx - 450, yy - 450)
        o = np.zeros((z, z, 4), np.float32)
        o[..., 3] = np.clip(445 - r, 0, 1)
        o[..., :3] = np.where((r > 405)[..., None], hx('d98c1f') * (1 + .5 * np.sin(np.arctan2(yy - 450, xx - 450) * 60))[..., None], CREAM * (1 - .25 * (r / 450)[..., None] ** 3))
        im = Image.new('L', (z, z))
        g, f = ImageDraw.Draw(im), font(HEAVY, 84)
        for j in range(11):
            an, bb = np.radians(-135 + 27 * j), f.getbbox(str(j))
            g.text((450 + np.sin(an) * 290 - (bb[0] + bb[2]) / 2, 450 - np.cos(an) * 290 - (bb[1] + bb[3]) / 2), str(j), font=f, fill=255)
            g.line([(450 + np.sin(an) * 372, 450 - np.cos(an) * 372), (450 + np.sin(an) * 400, 450 - np.cos(an) * 400)], fill=255, width=9)
        m = np.array(im).astype(np.float32)[..., None] / 255
        o[..., :3] = np.clip(o[..., :3] * (1 - m) + INK * m, 0, 1) * o[..., 3:]
        _keep['dial'] = o
    wob = (rnd(i) - .5) * .1 * a
    paste(x, _keep['dial'], CX, 690, 800 * (1 + .05 * a * np.sin(t * 40)), wob * .3, sh=40)
    an = np.radians(-135 + 270 * k ** 1.5 + 14 * clamp((u / d - .8) / .2)) + wob * 2
    cv2.line(x, (int(CX - np.sin(an) * 70), int(690 + np.cos(an) * 70)), (int(CX + np.sin(an) * 325), int(690 - np.cos(an) * 325)), tuple(float(v) for v in RED), 17, cv2.LINE_AA)
    cv2.circle(x, (CX, 690), 40, tuple(float(v) for v in INK), -1, cv2.LINE_AA)
    pair(x, 'jellyfish_amber', 60, 1500, 420, .2)
    caption(x, b, t, 1230, size=300, jitter=18 * a)
    x = split(camera(x, 1 + .12 * a, 0, (rnd(i, 1) - .5) * 52 * a, (rnd(i, 2) - .5) * 52 * a, 690), 14 * a)
    left = b['until'] - t
    return x + (1 - x) * clamp((.14 - left) / .14) if left < .14 else x


# ---------------------------------------------------------------- 15. altar: the finale. Every cannon pulls back to something bigger.
def altar(b, t, u, centre, v=0):
    x = np.clip(kaleido(raw(b, 1, u), 8, u * .12, .95, 620) * .5 + rays(40, u * .5, *((RED, GOLD), (COBALT, PINK), (PLUM, ORANGE))[v % 3], 620) * .62, 0, 1).astype(np.float32)
    arms(x, u, 18, 600, 130, 620, .35)
    paste(x, 'rosette_gold', CX, 620, 1230, -u * .6, sh=20)
    paste(x, 'rosette_silver', CX, 620, 1020, u * .8)
    s = np.sin(t * 5) * .05
    pair(x, 'jellyfish_blue', 120, 200, 500, .5 + s, sh=18)
    pair(x, 'jellyfish_amber', 110, 1130, 380, .1 - s, sh=16)
    butterflies(x, t, 8, v)
    oval(x, centre, CX, 620, 500)
    pair(x, 'flowers', 110, 1560, 700, -.1, sh=22)
    pair(x, 'flowers_tulips', 330, 1700, 560, .05, sh=22)
    for i in range(5):                                      # the choir
        k = i - 2
        paste(x, disc(raw(b, 2 + i, u * 2.2), 270), CX + k * 232, 1660 + abs(k) * 26 - 18 * abs(np.sin(t * 9 + i)), 270, .06 * np.sin(t * 9 + i), sh=14)
    return x


def full_shot(b, j, v, t):
    """one full-screen picture, on the beat"""
    z, m = 1.22 - .22 * ease_out(v / .2), j % 4
    if m == 0:
        x = fit(raw(b, j, v * 2), 1.05 * z)
        pair(x, 'flowers', 60, 1700, 620, -.1, sh=16)
    elif m == 1:
        x = np.clip(kaleido(raw(b, j, v * 2), 8, t * 1.3, 1 / z) * 1.15, 0, 1)
        paste(x, 'rosette_gold', CX, 760, 640 * z, t * 2, sh=20)
        paste(x, 'flowers_tulips', CX, 900, 420 * z, sh=16)
    elif m == 2:
        x = tone(mirror(fit(inks(b, j, v * 2), 1.3 * z, .45)), ('fire', 'royal', 'acid')[j % 3])
        arms(x, t, 16, 470, 170)
    else:
        x = fit(raw(b, j, v * 2), 1.2 * z)
        pair(x, 'jellyfish_blue', 120, 330, 600, .35, sh=16)
        pair(x, 'jellyfish_amber', 110, 1500, 520, .2, sh=16)
    return x.astype(np.float32)


def scene_altar(b, t, u):
    hits = [0.] + [h for h in b.get('hits', []) if h < b['until'] - b['start']]
    n = max(i for i, h in enumerate(hits) if h <= u + .02)
    v, nxt = u - hits[n], hits[n + 1] if n + 1 < len(hits) else 99
    last = n == len(hits) - 1
    beat, montage = b.get('beat', .31), None
    if not last and v > (nxt - hits[n]) * .5:               # between cannons: fast full-screen cuts
        q = int((nxt - u) / beat)
        montage = full_shot(b, n * 5 + q, max(0, beat - (nxt - u) + q * beat), t)
    if montage is not None:
        x = confetti(rush(montage, .2 * np.exp(-v * 4)), t, 110)
    else:
        logo = b.get('logo')
        if last and logo:
            f = _keep.setdefault(logo, crop(cv2.imread(logo).astype(np.float32) / 255, 610, 744))
        else:
            f = raw(b, 0, u + n * 3)
        x = altar(b, t, u, f, n)
        z = (1 + 2.35 * (1 - ease_out(v / .45, 3.2))) * (1.06 - .06 * clamp(v / 2))
        if last:
            z *= 1 - .22 * ease_out((v - .9) / .4)
        jx, jy = (rnd(int(t * 24), 1) - .5) * 70 * np.exp(-v * 7), (rnd(int(t * 24), 2) - .5) * 70 * np.exp(-v * 7)
        x = rush(camera(x, z, .1 * (1 - ease_out(v / .5)) * (-1) ** n, jx, jy, 620), .3 * np.exp(-v * 9), 620, 4)
        x = confetti(x.copy(), t, 170)
    if last and b.get('title'):
        o = layout([[(w, HEAVY) for w in b['title'].upper().split()]], 1000, 230, .9, 1060)
        say(x, t, o, [b['start'] + hits[n] + .08] * len(o))
        if b.get('tagline'):
            o = layout([[(w, FANCY) for w in l.split()] for l in b['tagline'].split('|')], 930, 122, 1.02, 1235)
            say(x, t, o, [b['start'] + hits[n] + .5 + .09 * i for i in range(len(o))], block=None, stroke=.18)
    else:
        caption(x, b, t, 1190, size=300, fill=GOLD)
    if v < .05:
        x = x * .45 + CREAM * .55 if v < .03 else split(x, 40)
    return np.clip(x, 0, 1)


# ---------------------------------------------------------------- 16. outro: the face again, small, growing back into second 0
def scene_outro(b, t, u):
    d, f = b['until'] - b['start'], BEATS[0]
    k = clamp((u - d + .6) / .6)
    r, _ = polar(FY)
    x = hx('08050d') + np.exp(-(r / (330 + 500 * k)) ** 2)[..., None] * hx('290838')
    x = (x * (1 - k) + burst(f, (TOTAL - t)) * k).astype(np.float32)
    if k > .35:
        corners(x, t, ease_out((k - .35) / .65))
    x = face(f, .2 * np.sin(u * 5) * (1 - k) + .2, .27 + .02 * u + .31 * ease_in(k, 2.6), pal(f, 0, 'candy'), x)
    o = layout(auto_lines(b['say'], 16), 900, 170, 1., 1200)
    say(x, t, o, b['words'], block=RED if k else None, stroke=.05)
    return tear(split(x, 26), int(t * 24), 10, 120) if since(t, 'stutter') < .06 else x


# ---------------------------------------------------------------- project scenes win over these
if os.path.exists('scenes.py') and os.path.abspath('scenes.py') != os.path.abspath(__file__):
    exec(compile(open('scenes.py').read(), 'scenes.py', 'exec'))


def call(b, t):
    fn = globals().get('scene_' + b['scene'])
    if not fn:
        raise SystemExit(f"No scene called '{b['scene']}'. Choose one of: " + ', '.join(sorted(k[6:] for k in globals() if k.startswith('scene_'))))
    return fn(b, t, max(0., t - (b['start'] if b is not BEATS[0] else 0)))   # cuts land one frame before the word


def picture(t):
    t += 1e-4
    b = next((b for b in BEATS if t < b['until']), BEATS[-1])
    return finish(call(b, t), t, *((.03, 0) if b['scene'] == 'signal' and t > b['end'] - b.get('hold', 0) else (.055, .3)))
