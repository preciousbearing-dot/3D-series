"""Download CC0 art assets (Poly Haven, Kenney) into assets/3d/. Runs in GitHub Actions.
Usage: python tools/fetch.py fetch/<id>.json"""
import json, os, re, sys, io, zipfile, urllib.request, urllib.parse

UA = {'User-Agent': 'last-minute-studio/1.0'}
OUT = 'assets/3d'

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()

def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data); print('  saved', path, len(data))

def polyhaven(it):
    aid, typ, res = it['id'], it['type'], it.get('res', '2k')
    files = json.loads(get(f'https://api.polyhaven.com/files/{aid}'))
    d = f'{OUT}/polyhaven/{aid}'
    if typ == 'hdri':
        save(f'{d}/{aid}_{res}.hdr', get(files['hdri'][res]['hdr']['url']))
    elif typ == 'texture':
        for m in it.get('maps', ['Diffuse', 'nor_gl', 'Rough', 'Displacement', 'AO']):
            if m in files and res in files[m]:
                fmt = 'jpg' if 'jpg' in files[m][res] else next(iter(files[m][res]))
                u = files[m][res][fmt]['url']; save(f'{d}/{os.path.basename(u)}', get(u))
    elif typ == 'model':
        g = files['gltf'][res]['gltf']; save(f'{d}/{os.path.basename(g["url"])}', get(g['url']))
        for p, v in g.get('include', {}).items(): save(f'{d}/{p}', get(v['url']))
    save(f'{d}/info.json', get(f'https://api.polyhaven.com/info/{aid}'))

def kenney(it):
    slug = it['slug']; page = get(f'https://kenney.nl/assets/{slug}').decode('utf8', 'ignore')
    m = [urllib.parse.urljoin('https://kenney.nl/', u) for u in re.findall(r'["\']([^"\'\s]+?\.zip[^"\'\s]*)["\']', page)]
    if not m:
        print('  zip-ish links:', re.findall(r'[^"\'\s]*(?:download|zip)[^"\'\s]*', page)[:20])
        raise RuntimeError(f'no zip link on kenney page {slug}')
    z = zipfile.ZipFile(io.BytesIO(get(m[0])))
    keep = it.get('keep', ['.glb', '.txt', '.png'])
    for n in z.namelist():
        if n.endswith('/') or not any(n.lower().endswith(k) for k in keep): continue
        if it.get('dir') and it['dir'] not in n and not n.lower().endswith('.txt'): continue
        save(f'{OUT}/kenney/{slug}/{n}', z.read(n))

spec = json.load(open(sys.argv[1])); ok = True
for it in spec['items']:
    print('==', it)
    try: {'polyhaven': polyhaven, 'kenney': kenney}[it['kind']](it)
    except Exception as e: ok = False; print('  FAILED', repr(e))
rid = os.path.basename(sys.argv[1])[:-5]
save(f'results/fetch-{rid}/result.json', json.dumps({'ok': ok}).encode())
