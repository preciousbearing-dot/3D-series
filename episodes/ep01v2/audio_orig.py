"""Audio for the ep01 remake: the original episode's finished mix (Kokoro af_heart voice, music, sound effects),
taken straight from the original video so every word lands on the same frame as before."""
import json, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'work', 'out_ep01v2'); os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(ROOT, 'videos', 'the-last-minute-ep01-car-off-a-bridge.mp4')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', SRC, '-vn', '-ac', '2', '-ar', '48000', os.path.join(OUT, 'mix.wav')], check=True)
json.dump({'source': 'original ep01 mix', 'file': os.path.relpath(SRC, ROOT)}, open(os.path.join(OUT, 'cues.json'), 'w'), indent=1)
print('mix.wav from', SRC)
