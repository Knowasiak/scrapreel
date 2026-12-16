#!/usr/bin/env python3
"""cutout.py: cut a picture out of its background -> cutouts/<name>.png

    python cutout.py object picture.jpg name     anything on a photo background (pip install rembg onnxruntime)
    python cutout.py paper  picture.jpg name     prints and plates on plain paper (no model needed)
    python cutout.py dark   picture.jpg name     a bright object on a dark background (no model needed)
    python cutout.py frame  picture.jpg name     a picture frame: clears the hole and the wall
Options: --box x0,y0,x1,y1 (0..1, crop first)   --gold (repaint a grey photo in gold)   --all (keep every piece, not only the biggest)
"""
import argparse
import os

import cv2
import numpy as np


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('how', choices=['object', 'paper', 'dark', 'frame'])
    a.add_argument('picture')
    a.add_argument('name')
    a.add_argument('--box')
    a.add_argument('--gold', action='store_true')
    a.add_argument('--all', action='store_true')
    o = a.parse_args()
    f = cv2.imread(o.picture)
    if f is None:
        raise SystemExit(f'Cannot read {o.picture}')
    h, w = f.shape[:2]
    if o.box:
        x0, y0, x1, y1 = [float(v) for v in o.box.split(',')]
        f = f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    s = min(1, 1600 / max(f.shape[:2]))
    f = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = f.shape[:2]
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    if o.how == 'object':
        from rembg import new_session, remove
        al = np.array(remove(f, session=new_session('isnet-general-use')))[..., 3] / 255.
    elif o.how == 'paper':
        lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
        px = lab.reshape(-1, 3)
        paper = np.median(px[px[:, 0] >= np.percentile(px[:, 0], 85)], 0)      # the paper is the colour of the lightest part
        al = np.clip((np.abs(lab - paper).max(2) - 10) / 22, 0, 1)
    elif o.how == 'dark':
        b = f.max(2)
        m = np.where(b > 95, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
        m[b < 45], m[b > 150] = cv2.GC_BGD, cv2.GC_FGD
        cv2.grabCut(f, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
        al = ((m == 1) | (m == 3)).astype(np.float32)
    else:
        q = cv2.GaussianBlur(g, (0, 0), 1.2)

        def flood(points, t):                               # everything you can reach from here without crossing an edge
            m = np.zeros((h + 2, w + 2), np.uint8)
            for p in points:
                if not m[p[1] + 1, p[0] + 1]:
                    cv2.floodFill(q.copy(), m, p, 0, t, t, 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
            return m[1:-1, 1:-1]

        def solid(m, hull=False):
            c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
            return cv2.drawContours(np.zeros_like(m), [cv2.convexHull(c) if hull else c], -1, 255, -1)
        wall = flood([(3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)], 4)
        k = int(max(h, w) * .03) | 1
        body = cv2.copyMakeBorder(cv2.morphologyEx(255 - wall, cv2.MORPH_OPEN, np.ones((5, 5))), k, k, k, k, cv2.BORDER_CONSTANT)
        body = solid(cv2.morphologyEx(body, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))))[k:-k, k:-k]
        hole = solid(cv2.morphologyEx(flood([(w // 2, h // 2)], 4), cv2.MORPH_OPEN, np.ones((k, k))), hull=True)
        al = cv2.subtract(body, hole) / 255.
    if not o.all:                                           # keep the biggest piece: drops labels, dust and neighbours
        k = cv2.erode((al > .35).astype(np.uint8), np.ones((3, 3)))
        _, l, st, _ = cv2.connectedComponentsWithStats(k)
        al = al * cv2.dilate((l == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((7, 7)))
    al = cv2.GaussianBlur(al.astype(np.float32), (0, 0), 1)
    if o.gold:
        x = np.clip((g / 255. - .12) / .8, 0, 1) ** 1.15
        f = np.stack([np.interp(x, [0, .35, .7, 1], c) for c in ([8, 12, 60, 190], [18, 96, 190, 245], [40, 170, 245, 255])], -1).astype(np.uint8)
    ys, xs = np.where(al > .06)
    os.makedirs('cutouts', exist_ok=True)
    out = np.dstack([f, (al * 255).astype(np.uint8)])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cv2.imwrite(f'cutouts/{o.name}.png', out)
    k = out[..., 3:] / 255.                                  # a proof on a loud colour shows bad edges at once
    cv2.imwrite(f'cutouts/{o.name}_proof.jpg', (out[..., :3] * k + np.array([180, 60, 160]) * (1 - k)).astype(np.uint8))
    print(f'cutouts/{o.name}.png {out.shape[1]}x{out.shape[0]}. Look at cutouts/{o.name}_proof.jpg before using it.')


if __name__ == '__main__':
    main()
