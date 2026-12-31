#!/usr/bin/env python3
"""Blind listening: what is each sound, which steps sound like walking, and where a finished mix feels flat. usage: ear2.py DIR OUT.json"""
import concurrent.futures as cf, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import audio_part, gemini, text_of
D = sys.argv[1]; MS = ('gemini-3.5-flash', 'gemini-3-flash-preview')
M = 'The file has up to 12 separate short sounds; sound 0 starts at 0 s, sound 1 at 3 s, sound 2 at 6 s and so on, every 3 seconds. Say what each one really sounds like (a real thing, an instrument or a cartoon effect), in a few plain words, and rate how clean and pleasant the recording is 0-10. JSON only: {"sounds":[{"n":0,"sounds_like":"","clean":0}]}'
WK = 'Ten clips, one every 5 seconds: clip 0 at 0 s, clip 1 at 5 s ... clip 9 at 45 s. For each say what you hear happening, and score 0-10 how much it sounds like (a) a person really walking slowly with a walking stick on a hard floor, (b) a person really running barefoot indoors. JSON only: {"clips":[{"n":0,"hear":"","walk_with_stick":0,"barefoot_run":0}]}'
MX = """You are watching (only listening to) a 3-minute Nigerian comedy cartoon on your phone, for fun. You love Mark Angel comedy, Taaooma and cartoon sound effects. Two men: a broke tenant and his landlord. Listen to the whole thing and answer honestly. JSON only:
{"funny_0_10":0,"sound_design_0_10":0,"flat_stretches":[{"from":"m:ss","to":"m:ss","why":"","what_would_help":""}],"sounds_that_do_not_fit":[{"time":"m:ss","what":"","why":""}],"words_hard_to_hear":[{"time":"m:ss","line":""}],"music":"does it fit each scene, too loud or too quiet, where","footsteps":"do they sound like walking, where","best_moments":["m:ss what"],"too_much_or_too_busy":[{"time":"m:ss","why":""}],"first_things_to_change":["at most five"]}"""
jobs = [(m, f, M) for m in MS for f in sorted(glob.glob(D + '/[0-9].mp3'))] + [(m, D + '/walks.mp3', WK) for m in MS if os.path.exists(D + '/walks.mp3')] + [(m, D + '/mix.mp3', MX) for m in ('gemini-3.8-flash',) + MS]


def one(j):
    m, f, q = j
    try: t = text_of(gemini(m, [{'text': q}, audio_part(f)], {'responseMimeType': 'application/json', 'temperature': 0}, retries=2)); return {'model': m, 'file': os.path.basename(f), **json.loads(t[t.index('{'):t.rindex('}') + 1])}
    except (Exception, SystemExit) as e: return {'model': m, 'file': os.path.basename(f), 'failed': str(e)[:200]}


with cf.ThreadPoolExecutor(5) as ex: json.dump(list(ex.map(one, jobs)), open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
