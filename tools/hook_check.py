"""python3 tools/hook_check.py episodes/<ep> [danger words ...]
First 3 seconds check (PRODUCTION.md rule 22, lab 21 Dec): the voice says "you" and the danger inside 1.5 s.
Danger words come from the args or from the episode's PLAN.md line 'Hook words: a, b, c'. Reads words_new.json
(real word times from the picked take), falling back to words.json (estimates) with a warning. Exit 1 on fail."""
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, ROOT)
from engine3d.cards import hook_times
LIMIT = 1.5
ep = sys.argv[1]; danger = [a.lower() for a in sys.argv[2:]]
if not danger and os.path.exists(os.path.join(ep, 'PLAN.md')):
    m = re.search(r'Hook words:\s*(.+)', open(os.path.join(ep, 'PLAN.md')).read())
    if m: danger = [x.strip().lower() for x in m.group(1).split(',') if x.strip()]
if not danger: sys.exit('no danger words: pass them or add "Hook words: ..." to PLAN.md')
f = os.path.join(ep, 'words_new.json'); real = os.path.exists(f)
if not real: f = os.path.join(ep, 'words.json')
you, dng = hook_times(json.load(open(f)), set(danger))
ok = you is not None and dng is not None and you <= LIMIT and dng <= LIMIT
print(f"{'PASS' if ok else 'FAIL'}: 'you' at {you}, danger ({'/'.join(danger)}) at {dng}, limit {LIMIT} s"
      + ('' if real else ' (ESTIMATED times: re-run after voice_build)'))
sys.exit(0 if ok else 1)
