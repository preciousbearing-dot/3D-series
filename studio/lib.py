"""Shared helpers for the studio workers. Standard library + numpy/soundfile only."""
import base64, json, os, re, subprocess, time, urllib.error, urllib.request

TOOLS = os.environ.get("STUDIO_TOOLS", "/opt/studio-tools")
API = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"


def api_key():
    """Gemini key from the environment. GEMINI_API_KEY2 wins (the key reserved for Claude's sandbox);
    GEMINI_API_KEY is the fallback (GitHub Actions, laptop). Never commit a key."""
    k = os.environ.get("GEMINI_API_KEY2") or os.environ.get("GEMINI_API_KEY")
    if not k:
        raise SystemExit("No Gemini key: set GEMINI_API_KEY2 (sandbox) or GEMINI_API_KEY (Actions, laptop).")
    return k


def gemini(model, parts, config=None, retries=3):
    """POST one generateContent request. Retries 429/5xx with backoff. Returns the parsed JSON."""
    body = {"contents": [{"parts": parts}]}
    if config:
        body["generationConfig"] = config
    data = json.dumps(body).encode()
    for attempt in range(retries + 1):
        req = urllib.request.Request(API.format(m=model), data=data,
                                     headers={"Content-Type": "application/json", "x-goog-api-key": api_key()})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            full = e.read().decode(); msg = full[:300]
            if e.code == 429 and "PerDay" in full:    # the metric name can sit past the first 300 characters
                raise SystemExit("Daily Gemini quota used up (resets 00:00 Pacific): " + msg)
            if e.code in (429, 500, 503) and attempt < retries:
                if e.code == 429 and "PerDay" in full:
                    raise SystemExit("Daily Gemini quota used up (resets 00:00 Pacific): " + msg)
                time.sleep(8 * (attempt + 1)); continue
            raise SystemExit(f"Gemini error {e.code} on {model}: {msg}")
        except (TimeoutError, urllib.error.URLError) as e:   # slow upload or read: try again
            if attempt < retries:
                time.sleep(10 * (attempt + 1)); continue
            raise SystemExit(f"Gemini timed out on {model}: {e}")


def text_of(res):
    return "".join(p.get("text", "") for p in res["candidates"][0]["content"]["parts"])


def audio_part(path, mime="audio/mp3"):
    return {"inlineData": {"mimeType": mime, "data": base64.b64encode(open(path, "rb").read()).decode()}}


def to_mp3(src, dst, rate=16000):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(rate), dst], check=True)
    return dst


def spoken_text(line_text):
    """Script line without [stage tags]."""
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", line_text)).strip()


def norm_words(text):
    return [w for w in (re.sub(r"[^a-z0-9']", "", x.lower()) for x in text.split()) if w]
