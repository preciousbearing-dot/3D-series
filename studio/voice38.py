#!/usr/bin/env python3
"""Gemini 3.8 voices: design a character's voice once, then act each line with a short style note.
The 3.8 models read plain text word for word, so directions go in "style" (whole line) or <tags> (one moment),
never in [brackets] and never as notes in front of the text.

  voice38.py design NAME "one or two sentences: age, accent, timbre, manner" OUTDIR
  voice38.py act SPEC.json OUTDIR [id ...]      SPEC: {"voices": {who: id}, "lines": [{id, who, text, style}]}
      a line may have "parts": [{text, style}, ...] when the mood turns in the middle; parts are joined with "gap" seconds
Needs GEMINI_API_KEY."""
import base64, concurrent.futures as cf, io, json, os, sys, time, urllib.error, urllib.request
import numpy as np, soundfile as sf
API = 'https://generativelanguage.googleapis.com/v1beta/'; MODEL = os.environ.get('TTS_MODEL', 'gemini-3.8-flash-tts')


def post(path, body):
    for wait in (4, 12, None):
        try:
            req = urllib.request.Request(API + path, json.dumps(body).encode(), {'content-type': 'application/json', 'x-goog-api-key': os.environ['GEMINI_API_KEY']})
            return json.load(urllib.request.urlopen(req, timeout=240))
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if wait is None or e.code not in (429, 500, 503): raise SystemExit(f'{path}: HTTP {e.code} {msg}')
        except OSError as e:
            if wait is None: raise SystemExit(f'{path}: {e}')
        time.sleep(wait)


def design(name, brief, out, lang='en-NG', gender='male'):
    v = post('voices', {'store': True, 'voice': {'model': MODEL, 'type': 'prompted', 'display_name': name, 'gender': gender, 'language_code': lang, 'prompted': {'input': brief}}})
    os.makedirs(out, exist_ok=True)
    if v.get('sample_audio', {}).get('data'): open(f'{out}/{name}.wav', 'wb').write(base64.b64decode(v['sample_audio']['data']))
    print(name, v['id']); return v['id']


def say(voice, text, style):
    r = post('interactions', {'model': MODEL, 'input': [{'type': 'user_input', 'content': [{'type': 'text', 'text': text, 'annotations': [{'type': 'speech_metadata', 'style': style}]}]}],
                              'response_format': {'type': 'audio'}, 'generation_config': {'speech_config': [{'voice': voice}]}})
    data = next(c['data'] for s in r['steps'] for c in s.get('content', []) if c.get('type') == 'audio')
    a, sr = sf.read(io.BytesIO(base64.b64decode(data))); a = a if a.ndim == 1 else a.mean(1)
    loud = np.flatnonzero(np.abs(a) > .012); return a[max(0, loud[0] - sr // 40):loud[-1] + sr // 12], sr   # trim silence


def act(line, spec, out):
    bits = []
    for p in line.get('parts', [line]):
        a, sr = say(spec['voices'][line['who']], p['text'], p.get('style', '')); bits += [a, np.zeros(int(p.get('gap', .3) * sr))]
    a = np.concatenate(bits[:-1]); sf.write(f"{out}/{line['id']}.wav", a, sr); return line['id'], round(len(a) / sr, 2)


if __name__ == '__main__':
    if sys.argv[1] == 'design': design(*sys.argv[2:5])
    else:
        spec = json.load(open(sys.argv[2])); out = sys.argv[3]; os.makedirs(out, exist_ok=True); want = sys.argv[4:]
        with cf.ThreadPoolExecutor(3) as ex:
            for r in ex.map(lambda l: act(l, spec, out), [l for l in spec['lines'] if not want or l['id'] in want]): print(*r)
