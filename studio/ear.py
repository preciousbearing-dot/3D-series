#!/usr/bin/env python3
"""Two Gemini listeners hear a finished mix at the same time and answer a short checklist. usage: ear.py MIX.mp3 QUESTIONS.txt OUT.json"""
import concurrent.futures as cf, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import audio_part, gemini, text_of
ask = open(sys.argv[2]).read(); part = audio_part(sys.argv[1])


def one(m):
    try: return m, json.loads(text_of(gemini(m, [{'text': ask}, part], {'responseMimeType': 'application/json', 'temperature': 0}, retries=1)))
    except (Exception, SystemExit) as e: return m, {'failed': str(e)[:300]}


ms = ('gemini-3.8-flash', 'gemini-3.5-flash', 'gemini-3-flash-preview')
with cf.ThreadPoolExecutor(3) as ex: json.dump(dict(ex.map(one, ms)), open(sys.argv[3], 'w'), indent=1, ensure_ascii=False)
