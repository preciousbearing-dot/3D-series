#!/usr/bin/env python3
"""Record a voice test on GitHub (the Gemini key is the repo secret GEMINI_API_KEY; it is never printed or saved).
usage: voice_job.py voice-jobs/NAME.json     Resumes: whatever is already in the job's "out" folder is not asked for again.
Takes: "roles"   = designed voices, one request per man with a style for every line, cut and put back together as a conversation
       "scene38" = Gemini 3.8, both ready-made voices in one request, so they answer each other
       "scene31" = Gemini 3.1, the same, directed with notes and [tags]
Then a Gemini listener hears each finished scene. report.json holds what worked, what failed and what was heard."""
import base64, concurrent.futures as cf, io, json, os, re, subprocess, sys, traceback
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import threading, time, align, voice38
from lib import audio_part, gemini, text_of, to_mp3
JOB = json.load(open(sys.argv[1])); OUT = JOB['out']; os.makedirs(OUT + '/raw', exist_ok=True)
RP = OUT + '/report.json'; REP = json.load(open(RP)) if os.path.exists(RP) else {'voices': {}, 'done': {}, 'failed': {}, 'cuts': {}, 'heard': {}}
SR = 24000; LOCK = threading.Lock()


def save():
    with LOCK: json.dump(json.loads(json.dumps(dict(REP))), open(RP, 'w'), indent=1, ensure_ascii=False)


plain = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', '', t)).strip()


def step(name, fn, *a):
    """One request: a failure is written down and the rest goes on."""
    t0 = time.time()
    try: r = fn(*a); REP['done'][name] = True; REP['failed'].pop(name, None); print('ok  ', name, round(time.time() - t0), 's', flush=True); return r
    except (Exception, SystemExit) as e: REP['failed'][name] = str(e)[:400]; print('FAIL', name, round(time.time() - t0), 's', flush=True)
    finally: save()


def audio38(body):
    r = voice38.post('interactions', body); xs = [c['data'] for s in r['steps'] for c in s.get('content', []) if c.get('type') == 'audio']
    out = []
    for x in xs:
        a, sr = sf.read(io.BytesIO(base64.b64decode(x)), dtype='float32'); a = a if a.ndim == 1 else a.mean(1)
        out.append(a if sr == SR else np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a))
    if not out: raise RuntimeError('no audio came back')
    return np.concatenate(out)


def turn(l, speaker=False):
    m = {'type': 'speech_metadata', 'style': l[3]}
    if speaker: m['speaker'] = l[0]
    return {'type': 'text', 'text': l[2] + '\n\n', 'annotations': [m]}


def role(who, model, ids=None, path=None):
    ls = [l for s in JOB['scenes'].values() for l in s if l[0] == who and (not ids or l[1] in ids)]
    a = audio38({'model': model, 'input': [{'type': 'user_input', 'content': [turn(l) for l in ls]}], 'response_format': {'type': 'audio'},
                 'generation_config': {'speech_config': [{'voice': REP['voices'][who]}]}})
    sf.write(path, a, SR); return ls


def cut(path, ls, d):
    os.makedirs(d, exist_ok=True); cuts, rep = align.cut_points(path, [plain(l[2]) for l in ls]); align.write_lines(path, cuts, [l[1] for l in ls], d)
    REP['cuts'][path] = {l[1]: f'{h}/{n}' for l, (h, n) in zip(ls, rep['matched'])}


def assemble(scene, d, dst):
    out = [np.zeros(int(.3 * SR), 'float32')]
    for i, l in enumerate(JOB['scenes'][scene]):
        a, sr = sf.read(f'{d}/{l[1]}.wav', dtype='float32'); loud = np.flatnonzero(np.abs(a) > .012)
        a = a[max(0, loud[0] - sr // 40): loud[-1] + sr // 10] if len(loud) else a
        out += [np.zeros(int((l[4] if i else 0) * SR), 'float32'), a]
    sf.write(dst, np.concatenate(out), SR)


def scene38(scene, t, dst):
    v = t['voices']; ls = lines_of(scene)
    sf.write(dst, audio38({'model': t['model'], 'input': [{'type': 'user_input', 'content': [turn(l, True) for l in ls]}], 'response_format': {'type': 'audio'},
             'generation_config': {'speech_config': {'speakers': [{'speaker': k, 'voice': x} for k, x in v.items()]}}}), SR)


def scene31(scene, t, dst):
    v = t['voices']; ls = lines_of(scene)
    p = '\n'.join([JOB['notes'], JOB['context'][scene], ''] + [f'{k}: {x}' for k, x in JOB['personas'].items()] +
                  ['', 'TRANSCRIPT (perform the bracketed directions, never read them aloud):'] + [f'{l[0]}: {l[5]} {plain(l[2])}' for l in ls])
    r = gemini(t['model'], [{'text': p}], {'responseModalities': ['AUDIO'], 'speechConfig': {'multiSpeakerVoiceConfig': {'speakerVoiceConfigs': [
        {'speaker': k, 'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': x}}} for k, x in v.items()]}}})
    pcm = b''.join(base64.b64decode(x['inlineData']['data']) for x in r['candidates'][0]['content']['parts'] if 'inlineData' in x)
    if not pcm: raise RuntimeError('no audio came back')
    sf.write(dst, np.frombuffer(pcm, '<i2').astype('float32') / 32768, SR)


def lines_of(scene):    # the name lines ride along with the last scene, so they cost no request of their own
    s = JOB['scenes']; return s[scene] + (s['names'] if scene == 'room' else [])


def listen(path, scene):
    ls = lines_of(scene)
    ask = f"""You are a Nigerian film director listening to an audition by two Nigerian actors. Be strict; most first takes have weak lines.
{JOB['context'][scene]}
Script: """ + '\n'.join(f'{l[1]} {l[0]}: "{plain(l[2])}"  (wanted: {l[3]})' for l in ls) + """
Report only what you really hear. JSON only:
{"lines":[{"id":"c1","heard":"exact words, spelt the way they SOUND","lived_or_read":"lived | half | read","feeling_heard":"a few words","pause_before":"too short | right | too long","weak_because":"empty if fine"}],
"names":[{"word":"Kelvin | Moses | Samuel | Bello | Baba | naira","sounded_like":"how it was said","natural_in_Nigeria":true}],
"accent":{"Kelvin":"where he sounds from, 0-10 natural","Landlord":"where he sounds from, 0-10 natural"},
"ages":{"Kelvin":0,"Landlord":0},"do_they_answer_each_other":"0-10 and why","kelvin_three_voices":"which of deep / sweet / tiny you can tell apart",
"direction_read_aloud":"any stage direction spoken as words, or empty","glitches":"or empty","weakest_three":["id"],"acting_score":0}"""
    mp3 = to_mp3(path, path[:-4] + '-q.mp3', 24000); err = ''
    for m in ('gemini-3.8-flash', 'gemini-3.5-flash', 'gemini-3-flash-preview'):
        try:
            t = text_of(gemini(m, [{'text': ask}, audio_part(mp3)], {'responseMimeType': 'application/json', 'temperature': 0}, retries=1)); REP['heard'][os.path.basename(path)] = {'model': m, **json.loads(t[t.index('{'):t.rindex('}') + 1])}; break
        except (Exception, SystemExit) as e: err = f'{m}: {e}'
    else: raise RuntimeError(err)
    os.remove(mp3)


def one_take(n, t):
    need = lambda p: not os.path.exists(p)
    if t['how'] == 'roles':
        d = f'{OUT}/raw/{n}'
        def whole(who):
            p = f'{OUT}/raw/{n}-{who}.wav'
            if need(p) and who in REP['voices']:
                ls = step(f'{n} {who}', role, who, t['model'], JOB.get('only', {}).get(who), p)
                if ls: step(f'{n} {who} cut', cut, p, ls, d)
        with cf.ThreadPoolExecutor(2) as ex: list(ex.map(whole, JOB['design']))
        for r in JOB['retakes']:                       # {"take": "A", "who": "Kelvin", "ids": [...], "tag": "r1"}
            p = f"{OUT}/raw/{n}-{r['who']}-{r['tag']}.wav"
            if r['take'] == n and need(p):
                ls = step(f"{n} {r['who']} {r['tag']}", role, r['who'], t['model'], r['ids'], p)
                if ls: step(f"{n} {r['who']} {r['tag']} cut", cut, p, ls, d); REP['heard'].pop(f'{n}-call.wav', 0); REP['heard'].pop(f'{n}-room.wav', 0); [os.remove(f) for s in ('call', 'room', 'names') if os.path.exists(f := f'{OUT}/{n}-{s}.wav')]
        for s in t.get('scenes', ('call', 'room', 'names')):
            if need(f'{OUT}/{n}-{s}.wav') and all(os.path.exists(f'{d}/{l[1]}.wav') for l in JOB['scenes'][s]): step(f'{n} {s} joined', assemble, s, d, f'{OUT}/{n}-{s}.wav')
    else:
        for s in t.get('scenes', ('call', 'room')):
            if need(f'{OUT}/{n}-{s}.wav'): step(f'{n} {s}', {'scene38': scene38, 'scene31': scene31}[t['how']], s, t, f'{OUT}/{n}-{s}.wav')
    for s in t.get('scenes', ('call', 'room')):
        p = f'{OUT}/{n}-{s}.wav'
        if not need(p) and os.path.basename(p) not in REP['heard'] and not os.environ.get('DEAF'): step(f'{n} {s} listened', listen, p, s)


def main():
    if not os.environ.get('GEMINI_API_KEY'): REP['failed']['key'] = 'The secret GEMINI_API_KEY is empty or missing in this repository.'; save(); sys.exit('no key')
    REP['failed'].pop('key', None)
    need = lambda p: not os.path.exists(p)
    if any(t['how'] == 'roles' for t in JOB['takes'].values()):
        for who, (brief, sex) in JOB['design'].items():
            if who not in REP['voices']:
                v = step(f'design {who}', voice38.design, who, brief, OUT + '/raw', 'en-NG', sex)
                if v: REP['voices'][who] = v; save()
    with cf.ThreadPoolExecutor(3) as ex: list(ex.map(lambda nt: one_take(*nt), JOB['takes'].items()))   # takes side by side
    print(json.dumps({'failed': REP['failed'], 'cuts': REP['cuts']}, indent=1))


if __name__ == '__main__': main()
