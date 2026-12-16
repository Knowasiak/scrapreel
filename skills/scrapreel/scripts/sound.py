#!/usr/bin/env python3
"""sound.py: one clean voice take + one piece of music -> the finished soundtrack and cues.json.

    python sound.py            reads film.json, writes audio/mix.wav and cues.json

Every glitch is made from the clean take, so the voice always belongs to one person.
Voice effects (the "fx" of a beat):
    clean, wide, stutter, drop, speed, slow, chop, bury, cut, choir, loop
"""
import difflib
import json
import re
import subprocess
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

SR = 48000
rng = np.random.default_rng(12)
db = lambda x: 10 ** (x / 20)


def filt(y, lo=None, hi=None, order=2):
    if lo:
        y = sosfilt(butter(order, lo, 'hp', fs=SR, output='sos'), y, axis=-1)
    if hi:
        y = sosfilt(butter(order, hi, 'lp', fs=SR, output='sos'), y, axis=-1)
    return y


def fade(y, i=.004, o=.01):
    y = y.copy()
    n = y.shape[-1]
    a, b = min(n, max(1, int(i * SR))), min(n, max(1, int(o * SR)))
    y[..., :a] *= np.sin(np.linspace(0, np.pi / 2, a))
    y[..., -b:] *= np.cos(np.linspace(0, np.pi / 2, b))
    return y


def room(seconds, lp, hp=180):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = np.stack([filt(rng.normal(0, 1, n) * 10 ** (-3 * t / seconds), hp, lp) for _ in 'LR'])
    return x / np.sqrt((x ** 2).sum(1, keepdims=True))


HALL, ROOM, CAVE = room(2.4, 6000), room(.3, 7000), room(1.5, 900, 60)
cut = lambda y, a, b: y[..., int(a * SR):int(b * SR)]


def tape(y, rate):
    """play y at a changing speed: rate is one speed per output sample"""
    p = np.cumsum(rate)
    p = p[p < y.shape[-1] - 2]
    x = np.arange(y.shape[-1])
    return np.interp(p, x, y) if y.ndim == 1 else np.stack([np.interp(p, x, c) for c in y])


def crush(y, hold, bits):
    """lower the sample rate and the number of steps: cheap digital damage"""
    return np.round(np.repeat(y[::hold], hold)[:len(y)] * 2 ** bits) / 2 ** bits


def static(d):
    y = filt(rng.normal(0, 1, int(d * SR)), 900, 9500)
    g = (rng.random(int(d * 200) + 2) > .35).repeat(SR // 200)[:len(y)]
    return y * g * .12


def thump(f0, f1, d):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 9)) / SR) * np.exp(-t * 3.2 / d) * .6


def whoosh(d, lo, hi):
    n, h = int(d * SR), 512
    y, o, w = rng.normal(0, 1, n), np.zeros(n), np.hanning(1024)
    for i in range(0, n - 2 * h, h):
        c = lo * (hi / lo) ** (i / n)
        o[i:i + 2 * h] += filt(y[i:i + 2 * h], c * .6, min(c * 1.7, 20000)) * w
    return o * np.linspace(0, 1, n) ** 2.2 * .35


class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.bus = {k: np.zeros((2, self.n)) for k in ('music', 'fx', 'voice')}

    def put(self, bus, y, t, gain=0., pan=0., wet=0., space=HALL):
        y = np.asarray(y) * db(gain)
        if y.ndim == 1:
            y = np.stack([y * np.cos((pan + 1) * np.pi / 4), y * np.sin((pan + 1) * np.pi / 4)]) * 1.414
        if wet:
            r = np.stack([fftconvolve(y[c], space[c]) * wet for c in (0, 1)])
            r[:, :y.shape[1]] += y
            y = r
        i = int(t * SR)
        if i < 0:
            y, i = y[:, -i:], 0
        n = min(y.shape[1], self.n - i)
        if n > 0:
            self.bus[bus][:, i:i + n] += y[:, :n]


# ---------------------------------------------------------------- words: script <-> recording
norm = lambda w: re.sub(r'[^a-z0-9]', '', w.lower())


def align(beats, heard):
    """give every script word a time from the transcript, even when a name was misheard"""
    script = [(i, w) for i, b in enumerate(beats) for w in b.get('say', '').split()]
    a, b = [norm(w) for _, w in script], [norm(w[0]) for w in heard]
    at = [None] * len(a)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i1 - i0 == j1 - j0):
            for k in range(i1 - i0):
                at[i0 + k] = (heard[j0 + k][1], heard[j0 + k][2])
        elif tag == 'replace':
            s, e = heard[j0][1], heard[j1 - 1][2]
            for k in range(i1 - i0):
                at[i0 + k] = (s + (e - s) * k / (i1 - i0), s + (e - s) * (k + 1) / (i1 - i0))
    known = [i for i, v in enumerate(at) if v]
    if len(known) < .6 * len(at):
        raise SystemExit('The recording does not match the script. Check audio/words.json against "say" in film.json.')
    for i, v in enumerate(at):
        if not v:
            p, q = max([k for k in known if k < i], default=known[0]), min([k for k in known if k > i], default=known[-1])
            at[i] = (at[p][1], at[q][0]) if p != q else at[p]
    out = [[] for _ in beats]
    for (i, _), v in zip(script, at):
        out[i].append(v)
    return out


def main():
    F = json.load(open('film.json'))
    beats = F['beats']
    v, r = sf.read(F.get('voice', 'audio/voice.wav'))
    v = v if v.ndim == 1 else v.mean(1)
    g = np.gcd(int(r), SR)
    v = filt(resample_poly(v, SR // g, int(r) // g), 80)
    W = align(beats, json.load(open('audio/words.json')))
    hop = int(.01 * SR)
    env = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, 'same'))
    quiet = np.percentile(env, 95) * .06

    def phrase(i):
        """one line out of the take: true start, true end, steady level, a little air"""
        a = W[i][0][0]
        b = W[i][-1][1]
        lo = next((W[k][-1][1] for k in range(i - 1, -1, -1) if W[k]), 0)
        hi = next((W[k][0][0] for k in range(i + 1, len(W)) if W[k]), len(v) / SR)
        s = int(max(lo - .02, a - .12, 0) * SR)
        while s < int(b * SR) and env[s] < quiet:
            s += 1
        e = int(min(hi + .02, b + .35, len(v) / SR) * SR) - 1
        while e > s and env[e] < quiet:
            e -= 1
        s, e = max(0, s - int(.015 * SR)), min(len(v), e + int(.05 * SR))
        y = fade(v[s:e], .005, .04)
        m = np.abs(y) > .03 * np.abs(y).max()
        y = y / np.sqrt((y[m] ** 2).mean()) * .12
        q = np.sqrt(np.maximum(filt(y ** 2, None, 12, 1), 0) + 1e-7)
        q /= np.percentile(q, 90)
        y = y * np.clip(q, .15, None) ** -.25
        return y + .28 * filt(y, 3200), [max(0., w[0] - s / SR) for w in W[i]], [max(.02, w[1] - s / SR) for w in W[i]]

    mix = Mix(180)
    events, cues, t = [], [], float(F.get('lead', .06))
    ev = lambda at, kind, k=1.: events.append([round(at, 3), kind, k])
    vo = lambda y, at, gain=0., pan=0., wet=.04, space=ROOM: mix.put('voice', y, at, gain, pan, wet, space)
    music_jobs = []
    for i, b in enumerate(beats):
        b.setdefault('say', '')
        if not W[i]:                                           # a beat without words: the music speaks
            t0 = b.get('at', t)
            end = t0 + b.get('seconds', 3)
            cues.append(dict(b, start=round(t0, 3), end=round(end, 3), words=[], chops=[]))
            t = end + b.get('gap', .12)
            continue
        y, ws, we = phrase(i)
        fx, t0, d = b.get('fx', 'clean'), b.get('at', t), len(y) / SR
        ws = list(ws)
        end = t0 + d
        chops = []
        if fx in ('clean', 'wide'):
            vo(y, t0)
            if fx == 'wide':
                vo(y, t0 + .012, -13, -.9)
                vo(y, t0 + .019, -13, .9)
        elif fx == 'stutter':                                  # the first syllable of one word sticks
            k = b.get('word', min(1, len(ws) - 1))
            s = max(ws[k] - .01, 0)
            vo(y[:int(s * SR)], t0)
            u = t0 + s
            for j, (n, h, bits) in enumerate(((.075, 9, 5), (.075, 5, 6), (.06, 14, 4), (.05, 3, 7), (.04, 7, 5))):
                vo(fade(crush(cut(y, s + .04, s + .04 + n), h, bits), .002, .004) * 1.05, u, 0, (-.6, .6, -.3, .3, 0)[j])
                ev(u, 'stutter')
                u += n + .012
            vo(y[int(s * SR):], u)
            ws = [w if j < k else w + u - t0 - s for j, w in enumerate(ws)]
            end = u + d - s
        elif fx == 'drop':                                     # the last word falls an octave
            a = int(min(ws[-1] + .34, d - .08) * SR)
            rate = np.linspace(1, .42, int(1.2 * SR))
            z = tape(y[a:], rate)
            vo(np.concatenate([y[:a], z * np.linspace(1, .5, len(z))]), t0)
            hit = t0 + ws[-1] + .02
            ev(hit, 'hit')
            mix.put('fx', thump(95, 30, .9), hit, -4)
            mix.put('fx', whoosh(.34, 300, 5000), hit - .34, -12)
            end = t0 + (a + len(z)) / SR
        elif fx == 'speed':                                    # accelerates, then repeats itself faster and higher
            rate = 1 + 1.15 * np.clip(np.arange(int(3 * SR)) / (d * .75 * SR), 0, 1) ** 1.6
            p = np.cumsum(rate) / SR
            z = tape(y, rate)
            vo(z, t0, 1.5)
            ws = [float(np.searchsorted(p, w) / SR) for w in ws]
            u = t0 + len(z) / SR - .02
            for j, s in enumerate((2.3, 3., 4., 5.)):
                q = y[int(min(.12, d * .2) * SR):int(d * .85 * SR)]
                q = fade(tape(q, np.full(int(len(q) / s), s)), .003, .01)
                vo(q, u, -1 - 1.6 * j, (-.5, .5)[j % 2], .08)
                ev(u, 'swipe', s)
                mix.put('fx', whoosh(.1, 900, 7000), u - .04, -9, (-.5, .5)[j % 2])
                u += len(q) / SR * .96
            end = u
        elif fx == 'slow':                                     # the tape runs down
            rate = 1 - .66 * np.clip((np.arange(int(5 * SR)) / SR - .12) / max(.9 * d, .6), 0, 1) ** .8
            p = np.cumsum(rate) / SR
            z = tape(y, rate)
            z = z[:int(min(len(z) / SR, d * 1.9) * SR)]
            vo(fade(z, .005, .25), t0, 4, 0, .14, HALL)
            ws = [float(np.searchsorted(p, w) / SR) for w in ws]
            end = t0 + len(z) / SR
        elif fx == 'chop':                                     # slices on a grid, some re-pitched
            k = b.get('word', min(1, len(ws) - 1))
            s = ws[k]
            first = min(s + .28, we[k], d)
            vo(fade(y[:int(first * SR)], .003, .004), t0)
            u, step = t0 + first + .012, .105
            w1, w2 = min(k + 1, len(ws) - 1), len(ws) - 1
            plan = [(s, .26, 1), (s, .07, 1), (s, .07, 1.26), (s, .07, 1), (s + .04, .07, .84), (ws[w1], .14, 1), (ws[w1], .07, 1.5), (ws[w1], .07, 1),
                    (ws[w2], .24, 1), (ws[w2], .07, 1.5), (ws[w2], .07, 1.26), (ws[w2] + .1, .12, .75), (ws[w2] + .1, .08, 1.9)]
            new = list(ws)
            for j, (a, n, rate) in enumerate(plan):
                q = cut(y, a, min(a + n, d))
                if len(q) < 400:
                    continue
                q = tape(q, np.full(int(len(q) / rate), rate))[:int(step * (1.6 if n > .2 else .82) * SR)]
                q = crush(q, 3, 7) if j % 3 == 2 else q
                vo(fade(q, .0015, .003), u, 0, (-.75, .75, 0, -.4, .4)[j % 5])
                click = filt(rng.normal(0, 1, 960), 2500) * np.exp(-np.arange(960) / 90)
                mix.put('fx', click * .5, u, -9, (-.6, .6)[j % 2])
                ev(u, 'chop')
                chops.append(u)
                if j == 5:
                    new[w1] = u - t0
                if j == 8:
                    new[w2] = u - t0
                u += step if n <= .2 else step * 1.7
            ws, end = new, u
        elif fx == 'bury':                                     # sinks under water
            z = np.concatenate([y, np.zeros(int(.4 * SR))])
            o, h = np.zeros(len(z)), 960
            w = np.hanning(2 * h)
            for q in range(0, len(z) - 2 * h, h):
                c = np.exp(np.interp(q / SR, [0, d * .25, d * .5, d], np.log([9000, 3600, 520, 210])))
                o[q:q + 2 * h] += filt(np.concatenate([np.zeros(200), z[q:q + 2 * h]]), None, c, 4)[200:] * w
            vo(o, t0, 5, 0, .1)
            vo(filt(o, None, 700), t0 + .09, -14, -.5, .5, CAVE)
            for j, q in enumerate(np.linspace(t0 + .12, t0 + d + .2, 10)):
                mix.put('fx', thump(120, 50, .12), q, -10 + .5 * j, (-.5, .5)[j % 2], .06, CAVE)
                ev(q, 'card')
            end = t0 + d + .3
        elif fx == 'cut':                                      # the signal breaks and the last word never ends
            stop = max(ws[-1] + .12, d * .72)
            z = y[:int(stop * SR)].copy()
            for j, q in enumerate(np.linspace(d * .28, stop - .06, 5)):
                z[int(q * SR):int((q + .026) * SR)] = 0
                ev(t0 + q, 'drop')
                mix.put('fx', fade(static(.035), .001, .002), t0 + q, -5)
            z = np.concatenate([z, np.tile(z[-int(.035 * SR):], 4)])
            vo(fade(z, .004, .001), t0)
            end = t0 + len(z) / SR
            x = np.arange(int(.5 * SR)) / SR
            mix.put('fx', np.sin(2 * np.pi * np.cumsum(9000 * np.exp(-x * 16) + 60) / SR) * np.exp(-x * 11) * .25, end, -6)
            ev(end, 'off')
        elif fx == 'choir':                                    # grows into a chord, and holds it
            vo(y, t0, 1)
            for st, pan, gain in ((-12, 0, -6), (12, 0, -13), (7, -.8, -8), (4, .8, -8), (-5, -.4, -9)):
                q = librosa.effects.pitch_shift(y, sr=SR, n_steps=st)
                vo(q * np.linspace(.25, 1.15, len(q)), t0 + .008, gain, pan, .3, HALL)
            q = cut(y, min(ws[-1] + .04, d - .25), min(ws[-1] + .28, d))
            hold = fade(librosa.effects.time_stretch(q, rate=.16), .05, .5)
            for st, pan in ((-12, 0), (0, 0), (4, .7), (7, -.7), (12, .3)):
                vo(librosa.effects.pitch_shift(hold, sr=SR, n_steps=st), t0 + ws[-1] + .1, -11, pan, .5, HALL)
        elif fx == 'loop':                                     # the last word breaks up, straight into second 0
            vo(y, t0)
            u, q = t0 + d - .02, cut(y, max(0, d - .28), d)
            for j in range(3):
                vo(fade(crush(q[:int(.06 * SR)], 5, 6), .002, .004), u, -5 - j, (-.6, .6, 0)[j])
                ev(u, 'stutter', .7)
                u += .072
            end = u
        else:
            raise SystemExit(f'Unknown fx: {fx}')
        end += b.get('hold', 0)
        cues.append(dict(b, start=round(t0, 3), end=round(end, 3), words=[round(t0 + w, 3) for w in ws], chops=[round(c, 3) for c in chops]))
        t = end + b.get('gap', .12)
    total = round(cues[-1]['end'] + F.get('tail', .05), 3)
    for c, n in zip(cues, cues[1:] + [None]):
        c['until'] = round(n['start'] - .04, 3) if n else total

    # ------------------------------------------------------------ music follows the voice
    M = F.get('music')
    if M:
        m, r = librosa.load(M['file'], sr=SR, mono=False)
        m = np.stack([m, m]) if m.ndim == 1 else m
        m = m / np.abs(m).max()

        def duck(y, at, depth):
            g, x = np.ones(y.shape[-1]), at + np.arange(y.shape[-1]) / SR
            for c in [c for c in cues if c['words']]:
                g = np.minimum(g, 1 - depth * np.clip((x - c['start'] + .1) * 9, 0, 1) * np.clip((c['end'] - c.get('hold', 0) + .12 - x) * 6, 0, 1))
            return y * g
        pos, silent = M.get('start', 0.), False
        fin = next((c for c in cues if c.get('finale')), None)
        lead = cues[fin_i(cues)]['start'] if fin else 1e9
        rise = next((c['start'] for c in cues if c.get('rise')), lead)
        for c in cues:
            a, z = c['start'] if c is not cues[0] else 0., c['until']
            n = int((z - a + .002) * SR)
            if silent and a >= rise - .01:
                break
            if silent:
                continue
            seg = m[:, int(pos * SR):int((pos + 14) * SR)]
            fx = c.get('fx')
            if fx == 'speed':
                rate = 1 + 1.9 * np.linspace(0, 1, n) ** 1.5
                q, gain = tape(seg, rate), -1.5
                pos += rate.sum() / SR
            elif fx == 'slow':
                rate = np.linspace(1.6, .16, n) ** 1.1
                q, gain = tape(seg, rate), -3
                pos += rate.sum() / SR
            elif fx == 'chop':
                q, gain = np.zeros((2, n)), 0
                for j, u in enumerate(c['chops']):
                    s = fade(cut(seg, .41 * (j % 4), .41 * (j % 4) + .075), .001, .004)
                    i = int((u - a) * SR)
                    w = min(s.shape[1], n - i)
                    if w > 0:
                        q[:, i:i + w] += s[:, :w] * (1.1 if j % 4 == 1 else .55)
                pos += n / SR
            elif fx == 'bury':
                q, gain = filt(seg[:, :n], None, 260, 4) * 1.6, -9
                pos += n / SR
            elif fx == 'cut':
                q, gain = np.zeros((2, n)), -3
                s = cut(seg, 0, .034)
                for j in range(int((c['end'] - c.get('hold', 0) - a) / .045)):
                    i = int(j * .045 * SR)
                    q[:, i:i + s.shape[1]] += fade(s, .001, .003)[:, :max(0, n - i)] * (.25 + .04 * j)
                silent = True
            else:
                q, gain = seg[:, :n], 1.5 if c is cues[0] else 2.6
                pos += n / SR
            mix.put('music', duck(fade(q, .002, .004), a, .55), a, gain)
        if fin:                                                # land the big hit of the music exactly on the finale
            a = rise if rise < lead else lead - .05
            stop = fin['until']
            src = M['finale'] - (lead - a)
            q = fade(cut(m, src, src + stop - a), .03, .02)
            ramp = np.interp(np.arange(q.shape[1]) / SR, [0, max(.01, lead - a - .01), max(.02, lead - a)], [1.1, 1.5, 1.25])
            mix.put('music', duck(q * ramp, a, .46), a)
            for h in [0.] + M.get('hits', []):
                if lead + h < stop:
                    ev(lead + h, 'cannon')
                    mix.put('fx', thump(110, 32, 1. if not h else .7), lead + h, 0 if not h else -4)
            mix.put('fx', whoosh(1.5, 200, 9000), lead - 1.5, -9)
    mix.put('fx', fade(static(.16), .001, .01), 0, -6)
    mix.put('fx', thump(120, 38, .7), 0, -3)
    ev(0, 'cannon')
    if cues[-1].get('fx') == 'loop':
        mix.put('fx', fade(static(.24), .06, .001), total - .24, -9)

    x = sum(mix.bus[k][:, :int(total * SR)] * db(g) for k, g in (('music', -4.5), ('fx', -2), ('voice', 2.5)))
    x = np.tanh(x * 1.2) / 1.2
    sf.write('audio/raw.wav', x.T, SR, subtype='PCM_24')
    json.dump(dict(duration=total, beats=cues, events=sorted(events)), open('cues.json', 'w'), indent=1)
    # loudness: -14 LUFS is where the apps play sound back
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'audio/raw.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    now = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', log)[-1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/raw.wav', '-af', f'volume={-13.6 - now}dB,aresample=192000,alimiter=limit=0.82:attack=3:release=60:level=false,aresample=48000', '-c:a', 'pcm_s24le', 'audio/mix.wav'], check=True)
    for c in cues:
        print(f"{c['start']:6.2f} - {c['end']:6.2f}  {c.get('fx', 'clean'):8} {c['scene']:10} {c['say']}")
    print(f'{total} s -> audio/mix.wav, cues.json')


def fin_i(cues):
    return next(i for i, c in enumerate(cues) if c.get('finale'))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help'):
        print(__doc__)
    else:
        main()
