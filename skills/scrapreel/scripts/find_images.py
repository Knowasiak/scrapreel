#!/usr/bin/env python3
"""find_images.py: pictures and music you may use freely, from Wikimedia Commons and Openverse.

    python find_images.py search "gilded frame MET" "Haeckel Actiniae"   only public domain / CC0 results
    python find_images.py music  "overture Marine Band"                  recordings, with their licence
    python find_images.py get "File title.jpg" pictures/name.jpg         download from Commons and add it to CREDITS.txt
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

UA = {'User-Agent': 'scrapreel/1.0 (https://github.com/Knowasiak/scrapreel)'}
COMMONS = 'https://commons.wikimedia.org/w/api.php?'
FREE = ('public domain', 'cc0', 'pdm', 'no restrictions')


def get(u, raw=False):
    for i in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
            return r if raw else json.loads(r)
        except Exception as e:
            if i == 4:
                raise
            time.sleep(6 * (i + 1))                        # Commons answers "too many requests" quickly: wait, then ask again


def commons(q, kind):
    d = get(COMMONS + urllib.parse.urlencode(dict(action='query', format='json', generator='search', gsrsearch=f'{q} filetype:{kind}', gsrnamespace=6, gsrlimit=12, prop='imageinfo', iiprop='url|size|extmetadata')))
    for p in d.get('query', {}).get('pages', {}).values():
        i = p['imageinfo'][0]
        yield p['title'][5:], i, i.get('extmetadata', {}).get('LicenseShortName', {}).get('value', '?')


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('search', 'music', 'get'):
        return print(__doc__)
    if a[0] in ('search', 'music'):
        for q in a[1:]:
            print('##', q)
            for t, i, l in commons(q, 'bitmap' if a[0] == 'search' else 'audio'):
                if any(f in l.lower() for f in FREE):
                    print('  ', t, '|', f"{i.get('width')}x{i.get('height')}" if a[0] == 'search' else f"{i.get('duration', 0):.0f} s", '|', l)
            if a[0] == 'search':
                try:
                    for x in get('https://api.openverse.org/v1/images/?' + urllib.parse.urlencode(dict(q=q, license='cc0,pdm', page_size=8)))['results']:
                        print('   openverse:', (x['title'] or '')[:50], '|', x['width'], 'x', x['height'], '|', x['license'], '|', x['url'])
                except Exception as e:
                    print('   openverse did not answer:', str(e)[:60])
            time.sleep(3)
    else:
        title, out = a[1], a[2]
        i = list(get(COMMONS + urllib.parse.urlencode(dict(action='query', format='json', titles='File:' + title, prop='imageinfo', iiprop='url|extmetadata|mime', iiurlwidth=1920)))['query']['pages'].values())[0]
        if 'imageinfo' not in i:
            sys.exit(f'Commons has no file called {title}')
        i = i['imageinfo'][0]
        l = i['extmetadata'].get('LicenseShortName', {}).get('value', '?')
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        u = i['url'] if i.get('mime', '').startswith(('audio', 'application')) else i.get('thumburl') or i['url']
        open(out, 'wb').write(get(u, True))
        open('CREDITS.txt', 'a').write(f"{out}: {title} | {l} | {i['descriptionurl']}\n")
        print(out, '|', l, '| noted in CREDITS.txt')


if __name__ == '__main__':
    main()
