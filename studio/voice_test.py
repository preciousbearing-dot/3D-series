#!/usr/bin/env python3
"""Engine shoot-out: voice one script on Gemini and Speechify, have Gemini listen to every take, write a report.

  python3 studio/voice_test.py voice-tests/vt01-rip-current/script.json [--speechify-voices 3]

Takes go to voice-tests/<id>/takes/, QA JSON beside each take, summary in voice-tests/<id>/report.md.
Claude cannot hear: the QA verdicts are a second opinion. Precious listens and picks.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*args):
    print("$", " ".join(args), flush=True)
    return subprocess.run([sys.executable, *args]).returncode


def measure(wav, spec, blind):
    """Length, speaking pace, total silence (ffmpeg), and word match of a blind transcript to the script."""
    import difflib, re, subprocess
    sys.path.insert(0, HERE)
    from lib import norm_words
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True)
    secs = float(r.stdout.strip())
    sd = subprocess.run(["ffmpeg", "-i", wav, "-af", "silencedetect=n=-40dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = sum(float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", sd))
    want = norm_words(re.sub(r"<[^>]+>", " ", " ".join(l["text"] for l in spec["lines"])))
    got = norm_words(json.load(open(blind)).get("transcript", "")) if os.path.exists(blind) else []
    match = difflib.SequenceMatcher(None, want, got, autojunk=False).ratio() if got else None
    return {"seconds": round(secs, 1), "wpm": round(len(want) / secs * 60), "silence": round(sil, 1),
            "match": f"{match:.0%}" if match is not None else "n/a"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--speechify-voices", type=int, default=3)
    ap.add_argument("--skip", choices=["gemini", "speechify"], action="append", default=[])
    a = ap.parse_args()
    spec = json.load(open(a.spec)); base = os.path.dirname(os.path.abspath(a.spec)); takes = os.path.join(base, "takes")
    os.makedirs(takes, exist_ok=True)
    if "engines" in spec: a.skip += [e for e in ("gemini", "speechify") if e not in spec["engines"]]
    tts = os.path.join(HERE, "tts.py")
    if "speechify" not in a.skip:
        vs = spec.get("speechify", {}).get("voices") or []
        if not vs:
            vfile = os.path.join(base, "speechify-voices.json")
            run(tts, "speechify-voices", vfile)
            if os.path.exists(vfile):
                ranked = json.load(open(vfile))
                vs = [v["id"] for v in ranked][: a.speechify_voices]
                print("Speechify voices picked:", [(v["id"], v.get("display_name")) for v in ranked if v["id"] in vs])
        if vs:
            run(tts, "speechify", a.spec, takes, *sum((["--voice", v] for v in vs), []))
    if "gemini" not in a.skip:
        run(tts, "gemini", a.spec, takes)
    rows = []
    for f in sorted(os.listdir(takes)):
        if not f.endswith(".wav"):
            continue
        wav = os.path.join(takes, f); qa = wav[:-4] + ".qa.json"
        if not os.path.exists(qa):
            run(os.path.join(HERE, "qa.py"), "voice", a.spec, wav, "--out", qa)
        blind = wav[:-4] + ".transcript.json"
        if not os.path.exists(blind):
            run(os.path.join(HERE, "qa.py"), "transcribe", wav, "--out", blind)
        meta = json.load(open(wav[:-4] + ".json")) if os.path.exists(wav[:-4] + ".json") else {}
        m = measure(wav, spec, blind)
        q = json.load(open(qa)) if os.path.exists(qa) else {}
        o = q.get("overall", {})
        bad = [l["n"] for l in q.get("lines", []) if not l.get("emotion_matches_direction", True)]
        rows.append(f"| {f} | {meta.get('model', '')} | {m['seconds']} s | {m['wpm']} | {m['silence']} s | {m['match']} | "
                    f"{o.get('verdict', 'no QA')} | {o.get('lines_to_retake', [])} | {bad} | {o.get('summary', '').replace('|', '/')} |")
    rep = [f"# Voice test: {spec.get('title', spec['id'])}", "",
           "Gemini QA listened to each take (a second opinion: Claude cannot hear). Precious makes the call by ear.", "",
           "Length, words per minute and silence are measured locally. Word match compares a blind transcript (Gemini was not given the script) with the script.", "",
           "| Take | Model | Length | Words/min | Silence | Word match | QA verdict | Lines to retake | Emotion off on lines | QA summary |",
           "|---|---|---|---|---|---|---|---|---|---|", *rows]
    open(os.path.join(base, "report.md"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
