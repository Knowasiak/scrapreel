#!/usr/bin/env python3
"""render.py: see the film, then make it.

    python render.py sheet  look.jpg [0 1.5 3 ...]   stills side by side (no times = one per half second)
    python render.py film   [out.mp4]                render in parallel, add audio/mix.wav
    python render.py check  out.mp4                  length, loudness, and fast-flash warnings
"""
import glob
import os
import re
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BT709 = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']


def spawn(jobs):
    """run several copies of this script, one per group of frames"""
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__)] + [str(a) for a in j]) for j in jobs]
    if any([p.wait() for p in ps]):
        raise SystemExit('A render worker failed. The message is above.')


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    cores = max(1, (os.cpu_count() or 4) - 1)
    if cmd == '_stills':
        import scenes
        for s in sys.argv[3:]:
            cv2.imwrite(f'{sys.argv[2]}/{float(s):07.2f}.jpg', (scenes.picture(round(float(s) * 24) / 24) * 255 + .5).astype(np.uint8), [1, 90])
    elif cmd == '_part':
        import scenes
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709',
                              '-c:v', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', *BT709, out], stdin=subprocess.PIPE)
        for i in range(a, b):
            p.stdin.write((scenes.picture(i / 24) * 255 + .5).astype(np.uint8).tobytes())
        p.stdin.close()
        raise SystemExit(p.wait())
    elif cmd == 'sheet':
        import json
        out, ts = sys.argv[2], sys.argv[3:]
        ts = ts or [str(x) for x in np.arange(0, json.load(open('cues.json'))['duration'], .5)]
        os.makedirs('.stills', exist_ok=True)
        for f in glob.glob('.stills/*.jpg'):
            os.remove(f)
        n = min(cores, len(ts))
        spawn([['_stills', '.stills'] + ts[i::n] for i in range(n)])
        fs = sorted(glob.glob('.stills/*.jpg'))
        c = min(8, len(fs))
        w, h = 250, 444
        o = np.zeros((h * ((len(fs) + c - 1) // c), w * c, 3), np.uint8)
        for i, f in enumerate(fs):
            a = cv2.resize(cv2.imread(f), (w - 4, h - 4), interpolation=cv2.INTER_AREA)
            cv2.putText(a, f'{float(f[8:-4]):.2f}', (8, h - 18), 0, .7, (255, 255, 255), 2)
            o[i // c * h:i // c * h + h - 4, i % c * w:i % c * w + w - 4] = a
        cv2.imwrite(out, o, [1, 88])
        print(out, len(fs), 'stills')
    elif cmd == 'film':
        import json
        out = sys.argv[2] if len(sys.argv) > 2 else 'film.mp4'
        n = int(round(json.load(open('cues.json'))['duration'] * 24))
        os.makedirs('.parts', exist_ok=True)
        spawn([['_part', n * i // cores, n * (i + 1) // cores, f'.parts/{i:02d}.mp4'] for i in range(cores)])
        open('.parts/list.txt', 'w').write(''.join(f"file '{i:02d}.mp4'\n" for i in range(cores)))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', '.parts/list.txt', '-i', 'audio/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow',
                        '-maxrate', '32M', '-bufsize', '50M', '-pix_fmt', 'yuv420p', *BT709, '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out], check=True)
        print(out)
    elif cmd == 'check':
        f = sys.argv[2]
        if not os.path.exists(f):
            raise SystemExit(f'No file called {f}')
        c = cv2.VideoCapture(f)
        prev, big, n = None, [], 0
        while True:
            ok, x = c.read()
            if not ok:
                break
            g = (cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (27, 48), interpolation=cv2.INTER_AREA) / 255.) ** 2.2
            if prev is not None and (np.abs(g - prev) > .1).mean() > .25:
                big.append(n / 24)
            prev, n = g, n + 1
        log = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
        print(f'{n} frames, {n / 24:.2f} s, loudness {re.findall(r"I: +(-?[0-9.]+) LUFS", log)[-1]} LUFS, peak {re.findall(r"Peak: +(-?[0-9.]+)", log)[-1]} dBFS')
        hot = sorted({int(t) for t in big if sum(t <= q < t + 1 for q in big) > 6})
        print('Fast light changes (put a flashing-images warning on the post) at seconds:', hot) if hot else print('No fast flashing found.')
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
