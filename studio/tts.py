#!/usr/bin/env python3
"""Directed narrator voiceover with Gemini TTS or Speechify, from one script spec.

  python3 studio/tts.py gemini SPEC.json OUTDIR [--voice NAME ...]
  python3 studio/tts.py speechify SPEC.json OUTDIR [--voice ID ...]
  python3 studio/tts.py speechify-voices OUT.json      # list Speechify voices, ranked for a cinematic male narrator

Spec: see voice-tests/vt01-rip-current/script.json. Each line has `text` (may hold <breath>, <short pause>),
`style` (Gemini delivery direction) and `rate` / `pitch` / `pause_after` (Speechify SSML, which has no
emotion control on its current Simba 3.x models). One request per voice per engine.
Writes OUTDIR/<engine>-<voice>.wav (24 kHz+ mono) and OUTDIR/<engine>-<voice>.json (request settings,
duration, word marks when the engine gives them). Keys come from the environment only:
GEMINI_API_KEY2 or GEMINI_API_KEY, and SPEECHIFY (or SPEECHIFY_API_KEY).
"""
import argparse, base64, io, json, os, re, sys, time, urllib.error, urllib.request, wave
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import api_key

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
SPEECHIFY_HOSTS = ["https://api.speechify.ai", "https://api.sws.speechify.com"]
TAG = re.compile(r"<(breath|short pause|long pause|laugh|sigh|gasp|cough)>")


def post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:600]


def get(url, headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return json.load(r)


def save_audio(raw, mime, path):
    """Gemini returns WAV, or raw 16-bit PCM (audio/L16;rate=24000). Always write a WAV."""
    if raw[:4] == b"RIFF":
        open(path, "wb").write(raw); return
    m = re.search(r"rate=(\d+)", mime or ""); sr = int(m.group(1)) if m else 24000
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(raw)


def duration(path):
    with wave.open(path) as w:
        return round(w.getnframes() / w.getframerate(), 2)


# ---------- Gemini ----------
def gemini_bodies(spec, voice):
    """Request bodies to try in order: the 3.8 per-line style format, then the older one-prompt format."""
    base = spec.get("style_base", "low, intimate male narrator, close to the mic")
    parts = [{"text": l["text"] + " ", "speech_metadata": {"style": f"{l['style']}; {base}"}} for l in spec["lines"]]
    g = spec.get("gemini", {})
    m38, m31 = g.get("model", "gemini-3.8-flash-tts"), g.get("fallback_model", "gemini-3.1-flash-tts-preview")
    yield m38, {"contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voice": voice}}}
    yield m38, {"contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    # older models: one prompt, direction as [bracket] tags that are performed, not read
    script = "\n".join(f"[{l['style']}] " + TAG.sub(lambda m: f"[{m.group(1)}]", l["text"]) for l in spec["lines"])
    prompt = (f"Voice: {spec.get('persona', base)}\nPerform the bracketed directions without reading them aloud. "
              f"Say only the words of the script.\n\n{script}")
    yield m31, {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}


def gemini_take(spec, voice, out):
    errors = []
    for model, body in gemini_bodies(spec, voice):
        for attempt in range(3):
            code, res = post(GEMINI_URL.format(m=model), body, {"x-goog-api-key": api_key()})
            if code in (429, 500, 503) and attempt < 2 and "PerDay" not in str(res):
                time.sleep(10 * (attempt + 1)); continue
            break
        if code == 200:
            for p in res["candidates"][0]["content"]["parts"]:
                d = p.get("inlineData") or p.get("inline_data")
                if d:
                    save_audio(base64.b64decode(d["data"]), d.get("mimeType") or d.get("mime_type"), out)
                    return {"engine": "gemini", "model": model, "voice": voice, "format": list(body["generationConfig"]["speechConfig"]),
                            "per_line_style": "speech_metadata" in json.dumps(body), "duration": duration(out), "tried_before": errors}
            errors.append(f"{model}: answered without audio")
        else:
            errors.append(f"{model} HTTP {code}: {res}")
            if code == 429:
                break
    raise RuntimeError("Gemini failed: " + " | ".join(errors))


# ---------- Speechify ----------
def speechify_key():
    k = os.environ.get("SPEECHIFY") or os.environ.get("SPEECHIFY_API_KEY")
    if not k:
        raise SystemExit("No Speechify key: set SPEECHIFY (or SPEECHIFY_API_KEY).")
    return k


def ssml(spec):
    out = []
    for l in spec["lines"]:
        t = escape(TAG.sub("\0", l["text"])).replace("\0", '<break time="300ms"/>')
        out.append(f'<prosody rate="{l.get("rate", "100%")}" pitch="{l.get("pitch", "0%")}">{t}</prosody>')
        if l.get("pause_after"):
            out.append(f'<break time="{l["pause_after"]}ms"/>')
    return "<speak>" + "".join(out) + "</speak>"


def speechify_call(path, body=None):
    h = {"Authorization": f"Bearer {speechify_key()}"}
    last = None
    for host in SPEECHIFY_HOSTS:
        try:
            if body is None:
                return get(host + path, h)
            code, res = post(host + path, body, h)
            if code == 200:
                return res
            last = f"{host} HTTP {code}: {res}"
            if code in (400, 401, 402, 403):
                break
        except (urllib.error.URLError, OSError) as e:
            last = f"{host}: {e}"
    raise RuntimeError("Speechify failed: " + str(last))


def speechify_voices():
    v = speechify_call("/v1/voices")
    v = v.get("voices", v) if isinstance(v, dict) else v
    words = ("deep", "cinematic", "narrat", "dramatic", "documentary", "storytell", "trailer", "intense", "bass", "warm", "calm", "authorit")
    def score(x):
        blob = json.dumps(x).lower()
        return sum(w in blob for w in words) + (2 if '"male"' in blob else 0) + (1 if "en-us" in blob or "en-gb" in blob else 0)
    return sorted(v, key=score, reverse=True)


def speechify_take(spec, voice, out):
    s = spec.get("speechify", {})
    body = {"input": ssml(spec), "voice_id": voice, "model": s.get("model", "simba-3.5"), "audio_format": "wav", "language": "en-US"}
    res = speechify_call("/v1/audio/speech", body)
    open(out, "wb").write(base64.b64decode(res["audio_data"]))
    return {"engine": "speechify", "model": body["model"], "voice": voice, "duration": duration(out),
            "billable_characters": res.get("billable_characters_count"), "speech_marks": res.get("speech_marks")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("engine", choices=["gemini", "speechify", "speechify-voices"])
    ap.add_argument("spec"); ap.add_argument("outdir", nargs="?")
    ap.add_argument("--voice", action="append")
    a = ap.parse_args()
    if a.engine == "speechify-voices":
        json.dump(speechify_voices(), open(a.spec, "w"), indent=1); print("saved", a.spec); return
    spec = json.load(open(a.spec)); os.makedirs(a.outdir, exist_ok=True)
    voices = a.voice or spec.get(a.engine, {}).get("voices") or []
    if not voices:
        raise SystemExit(f"No {a.engine} voices given (spec or --voice).")
    fails = 0
    for v in voices:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", v)
        wav = os.path.join(a.outdir, f"{a.engine}-{safe}.wav")
        try:
            meta = (gemini_take if a.engine == "gemini" else speechify_take)(spec, v, wav)
            json.dump(meta, open(wav[:-4] + ".json", "w"), indent=1)
            print(f"ok {a.engine} {v}: {meta['duration']} s ({meta['model']})", flush=True)
        except Exception as e:
            fails += 1; print(f"FAIL {a.engine} {v}: {e}", flush=True)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
