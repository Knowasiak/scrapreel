#!/usr/bin/env python3
"""find_footage.py: public-domain film from the Internet Archive.

    python find_footage.py search "television" "circus parade" [--any]   titles, years, licences (Prelinger Archives; --any = whole archive)
    python find_footage.py files  <item>                                 what files an item has, and how big
    python find_footage.py sheet  <item> [...]                           a contact sheet per film in sheets/, with the second of every picture
    python find_footage.py grab                                          download every clip listed in film.json -> footage/
"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

UA = {'User-Agent': 'scrapreel/1.0'}
VIDEO = ('.mp4', '.mpeg', '.mpg', '.mov', '.mkv', '.webm', '.avi', '.ogv')


def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))


def meta(item):
    d = get('https://archive.org/metadata/' + item)
    fs = [dict(name=f['name'], mb=round(int(f.get('size', 0)) / 1e6), w=f.get('width'), h=int(f.get('height') or 0)) for f in d.get('files', []) if f['name'].lower().endswith(VIDEO)]
    return d.get('metadata', {}), sorted(fs, key=lambda f: f['mb'])


def url(item, name):
    return f'https://archive.org/download/{item}/' + urllib.parse.quote(name)


def seconds(u):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', u], capture_output=True, text=True, timeout=180).stdout.strip()
    return float(r or 0)


def sheet(item):
    try:
        _, fs = meta(item)
        u = url(item, next(f for f in fs if f['h'] >= 200)['name'])
        d = seconds(u)
        step = d / 60
        os.makedirs('sheets', exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', u, '-vf', f'fps=1/{step:.4f},scale=240:180,tile=10x6', '-frames:v', '1', '-q:v', '3', f'sheets/{item}.jpg'], check=True, timeout=900)
        return f'sheets/{item}.jpg  {d:.0f} s, one picture every {step:.1f} s, 10 per row: second = (row x 10 + column) x {step:.1f}, counting from 0'
    except Exception as e:
        return f'{item}: {str(e)[:160]}'


def grab(job):
    name, c = job
    out = f'footage/{name}.mp4'
    if os.path.exists(out) and os.path.getsize(out) > 5000:
        return f'{name}: have it'
    try:
        f = c.get('file')
        if not f:                                           # best file that is still quick to seek in
            fs = [x for x in meta(c['item'])[1] if x['mb'] < 900 and not x['name'].lower().endswith('.ogv')]
            f = max(fs, key=lambda x: (min(x['h'], 1080), x['mb']))['name']
        vf = "yadif=deint=interlaced,scale='trunc(iw*sar/2)*2':ih,setsar=1,scale=-2:'min(ih,1080)'"
        if c.get('size'):                                   # force a size if the file lies about its shape
            vf = f"yadif=deint=interlaced,scale={c['size']}"
        err = ''
        for _ in range(3):                                  # archive.org servers sometimes stall: give up after a while and ask again
            try:
                r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-rw_timeout', '30000000', '-ss', str(c.get('start', 0)), '-i', url(c['item'], f), '-t', str(c.get('seconds', 10)), '-vf', vf + ',fps=24,setsar=1', '-an',
                                    '-c:v', 'libx264', '-crf', '13', '-g', '6', '-preset', 'fast', '-pix_fmt', 'yuv420p', out + '.part.mp4'], capture_output=True, text=True, timeout=300)
                err = r.stderr[-200:]
                if r.returncode == 0 and os.path.getsize(out + '.part.mp4') > 5000:
                    os.replace(out + '.part.mp4', out)      # only whole clips get their real name
                    return f'{name}: ok ({f})'
            except subprocess.TimeoutExpired:
                err = 'timed out'
        return f'{name}: FAILED {err}'
    except Exception as e:
        return f'{name}: FAILED {str(e)[:200]}'


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('search', 'files', 'sheet', 'grab'):
        return print(__doc__)
    if a[0] == 'search':
        where = 'mediatype:movies' if '--any' in a else 'collection:prelinger'
        for q in [x for x in a[1:] if x != '--any']:
            p = urllib.parse.urlencode({'q': f'({q}) AND {where}', 'fl[]': 'identifier,title,year,licenseurl', 'rows': 12, 'output': 'json', 'sort[]': 'downloads desc'})
            print('##', q)
            for d in get('https://archive.org/advancedsearch.php?' + p)['response']['docs']:
                l = d.get('licenseurl') or ''
                print('  ', d['identifier'], '|', str(d.get('title'))[:70], '|', d.get('year', '?'), '|', 'public domain' if 'publicdomain' in l else l or 'NO LICENCE LINE: check the date and the source')
    elif a[0] == 'files':
        m, fs = meta(a[1])
        print(m.get('title'), '|', m.get('date'), '|', m.get('licenseurl') or 'no licence line')
        for f in fs:
            print('  ', f['name'], f['mb'], 'MB', f['w'], 'x', f['h'])
    elif a[0] == 'sheet':
        with cf.ThreadPoolExecutor(4) as ex:
            for r in ex.map(sheet, a[1:]):
                print(r, flush=True)
    else:
        os.makedirs('footage', exist_ok=True)
        with cf.ThreadPoolExecutor(5) as ex:
            rs = []
            for r in ex.map(grab, json.load(open('film.json')).get('footage', {}).items()):
                rs.append(r)
                print(r, flush=True)
        if any('FAILED' in r for r in rs):
            sys.exit(1)


if __name__ == '__main__':
    main()
