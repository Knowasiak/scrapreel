#!/usr/bin/env python3
"""music_map.py: where the music is loud, and where its biggest hits land (so cuts can land on them).

    python music_map.py music/overture.opus
"""
import sys

import librosa
import numpy as np


def main():
    if len(sys.argv) < 2:
        return print(__doc__)
    y, sr = librosa.load(sys.argv[1], sr=22050)
    r = librosa.feature.rms(y=y, frame_length=4096, hop_length=sr)[0]
    print('Loudness, 15 seconds per row (0 = loudest):')
    d = 20 * np.log10(r / r.max() + 1e-6)
    for i in range(0, len(d), 15):
        print(f'{i:5d}s ', ' '.join(f'{int(v):4d}' for v in d[i:i + 15]))
    S, f = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)), librosa.fft_frequencies(sr=sr, n_fft=2048)
    p = np.maximum(0, np.diff(S[f < 70].sum(0)))             # drums and cannons live under 70 Hz
    k = librosa.util.peak_pick(p / p.max(), pre_max=10, post_max=10, pre_avg=20, post_avg=20, delta=.18, wait=12)
    hits = [(q * 512 / sr, p[q] / p.max()) for q in k]
    print('\nBig low hits (second, strength):')
    print('  ' + '  '.join(f'{t:.2f} ({s:.2f})' for t, s in hits))
    if hits:
        best = max(hits, key=lambda h: sum(s for t, s in hits if h[0] <= t < h[0] + 7))[0]
        print(f'\nTry: "finale": {best:.2f}, "hits": {[round(float(t - best), 2) for t, s in hits if best < t < best + 7]}')


if __name__ == '__main__':
    main()
