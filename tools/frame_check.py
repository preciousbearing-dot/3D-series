"""Frame checks every episode passes before its full render (rules from 17 Dec, engine3d/frame_rules.py).

  python3 tools/frame_check.py captions episodes/<ep> [--step 0.1]
      Runs the episode's shots + overlay at every step with no 3D render (seconds, not minutes) and
      fails if any caption touches the hero's face. Other text over the face is listed as a warning.
  python3 tools/frame_check.py look IMG [IMG ...] [--ref studio/look_ref.json] [--json OUT]
      Brightness, contrast and colour of stills or video frames against Ep01 v3's opening floor.
      Run it on the cover frame and the stills of the first 3 seconds. watch.yml runs it on the
      first 3 s of every rendered video (results/watch-<id>/look.json).
Exit code 1 on any failure.
"""
import sys, os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, ROOT)
from engine3d import frame_rules as FR


def captions(ep, step=.1):
    ep = os.path.abspath(ep); sys.path[:0] = [ep, os.path.join(ROOT, 'episodes', 'ep01v2')]
    from PIL import Image
    import shots, importlib.util, glob
    uf = os.path.join(ep, 'ui.py')
    if not os.path.exists(uf): uf = sorted(glob.glob(os.path.join(ep, 'ui*.py')))[0]   # ep06 on: ui6.py (ep01v2/ui.py shadows a plain 'ui')
    spec = importlib.util.spec_from_file_location('ep_ui', uf); U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)
    from engine3d.gl import Renderer
    R = Renderer(540, 960, shadow_res=256); shots.init_textures(R)   # textures only; nothing is rendered
    U.init(540, 960); blank = Image.new('RGB', (540, 960))
    end = getattr(shots, 'END_ANIM', None) or getattr(shots, 'END', 80.0)   # shots.build takes animation time
    t = 0.0; n = 0
    while t < end - 1e-6:
        sc, info = shots.build(t)
        U.compose(blank, t, sc, info); t = round(t + step, 3); n += 1
    fails, warns = FR.check_boxes(U.BOXES)
    nf = sum(1 for b in U.BOXES if b[1] == 'face')
    print(f'{n} frames checked ({step} s apart), face found in {nf}')
    if not nf:
        print("captions: FAIL (no face boxes: ui.py's draw_captions must register L.reg('face', ...), see ep05-forest/ui.py)"); return False
    for tt, nm in fails: print(f'FAIL t={tt:.2f} caption covers the face')
    seen = set()
    for tt, nm in warns:
        if nm in seen: continue
        seen.add(nm); print(f'warn t={tt:.2f} "{nm}" overlaps the face (check the still)')
    print('captions: PASS' if not fails else f'captions: FAIL ({len(fails)} frames)')
    return not fails


def look(paths, ref_path, out=None):
    from PIL import Image
    ref = json.load(open(ref_path)); floor = ref['floor']; ok = True; rows = []
    for p in paths:
        m = FR.look_metrics(Image.open(p)); probs = FR.look_verdict(m, floor)
        rows.append(dict(file=os.path.basename(p), **m, problems=probs)); ok &= not probs
        print(os.path.basename(p), m, 'PASS' if not probs else 'FAIL: ' + '; '.join(probs))
    print('look: PASS' if ok else 'look: FAIL (brighten the scene or add a warm/coloured light before rendering)')
    if out: json.dump(dict(ref=ref.get('source'), floor=floor, frames=rows, passed=ok), open(out, 'w'), indent=1)
    return ok


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('captions', 'look'): print(__doc__); sys.exit(2)
    if a[0] == 'captions':
        step = float(a[a.index('--step') + 1]) if '--step' in a else .1
        sys.exit(0 if captions(a[1], step) else 1)
    ref = a[a.index('--ref') + 1] if '--ref' in a else os.path.join(ROOT, 'studio', 'look_ref.json')
    out = a[a.index('--json') + 1] if '--json' in a else None
    files = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and a[i - 1] not in ('--ref', '--json')]
    sys.exit(0 if look(files, ref, out) else 1)
