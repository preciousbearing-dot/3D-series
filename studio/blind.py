#!/usr/bin/env python3
"""Listeners write down what they hear, without being told the words. usage: blind.py OUT.json a.wav b.wav ..."""
import concurrent.futures as cf, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import audio_part, gemini, text_of, to_mp3
ask = 'A Nigerian man answers the phone. Write down exactly the words he says, nothing else. If he says a name, spell the name the way it sounds. JSON only: {"heard": ""}'


def one(a):
    m, f = a
    try: return [m, os.path.basename(f), json.loads(text_of(gemini(m, [{'text': ask}, audio_part(to_mp3(f, f'/tmp/{os.path.basename(f)}.mp3', 24000))], {'responseMimeType': 'application/json', 'temperature': 0}, retries=1)))]
    except (Exception, SystemExit) as e: return [m, os.path.basename(f), str(e)[:200]]


with cf.ThreadPoolExecutor(4) as ex: json.dump(list(ex.map(one, [(m, f) for f in sys.argv[2:] for m in ('gemini-3.5-flash', 'gemini-3-flash-preview')])), open(sys.argv[1], 'w'), indent=1, ensure_ascii=False)
