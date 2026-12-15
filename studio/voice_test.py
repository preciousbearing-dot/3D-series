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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--speechify-voices", type=int, default=3)
    ap.add_argument("--skip", choices=["gemini", "speechify"], action="append", default=[])
    a = ap.parse_args()
    spec = json.load(open(a.spec)); base = os.path.dirname(os.path.abspath(a.spec)); takes = os.path.join(base, "takes")
    os.makedirs(takes, exist_ok=True)
    tts = os.path.join(HERE, "tts.py")
    if "speechify" not in a.skip:
        vs = spec.get("speechify", {}).get("voices") or []
        if not vs:
            vfile = os.path.join(base, "speechify-voices.json")
            run(tts, "speechify-voices", vfile)
            if os.path.exists(vfile):
                ranked = json.load(open(vfile))
                vs = [v["id"] for v in ranked if "male" == str(v.get("gender", "")).lower()][: a.speechify_voices]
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
        meta = json.load(open(wav[:-4] + ".json")) if os.path.exists(wav[:-4] + ".json") else {}
        q = json.load(open(qa)) if os.path.exists(qa) else {}
        o = q.get("overall", {})
        bad = [l["n"] for l in q.get("lines", []) if not l.get("emotion_matches_direction", True)]
        rows.append(f"| {f} | {meta.get('model', '')} | {meta.get('duration', '')} s | {o.get('verdict', 'no QA')} | "
                    f"{o.get('lines_to_retake', [])} | {bad} | {o.get('summary', '').replace('|', '/')} |")
    rep = [f"# Voice test: {spec.get('title', spec['id'])}", "",
           "Gemini QA listened to each take (a second opinion: Claude cannot hear). Precious makes the call by ear.", "",
           "| Take | Model | Length | QA verdict | Lines to retake | Emotion off on lines | QA summary |",
           "|---|---|---|---|---|---|---|", *rows]
    open(os.path.join(base, "report.md"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
