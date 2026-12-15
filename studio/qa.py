#!/usr/bin/env python3
"""Worker 2: QA listener and watcher (Gemini). Claude's ears and moving-picture eyes.

  python3 studio/qa.py voice SPEC.json AUDIO       # does the take match the script and the direction?
  python3 studio/qa.py video VIDEO.mp4 [--notes "what to check"]
  python3 studio/qa.py transcribe AUDIO_OR_VIDEO   # plain transcript (reference clips, competitor videos)

Every mode prints JSON (and writes it next to the input with --out). Exit code 1 if verdict is "fail".
The model only reports; Claude decides what to do with the findings.
"""
import argparse, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import audio_part, gemini, spoken_text, text_of, to_mp3

MODEL = "gemini-3-flash-preview"
TRANSCRIBE = "gemini-transcribe-1"
JSON_CFG = {"responseMimeType": "application/json", "temperature": 0}


def _json(res):
    t = text_of(res).strip()
    return json.loads(t[t.index("{"): t.rindex("}") + 1]) if "{" in t else json.loads(t)


def qa_voice(spec, audio):
    mp3 = to_mp3(audio, os.path.join(tempfile.mkdtemp(), "a.mp3"))
    script = "\n".join(f"{i+1}. {l.get('speaker', 'Narrator')} (direction: {l.get('style') or (l['text'][:l['text'].find(']')+1] if l['text'].startswith('[') else 'none')}): "
                       f"{spoken_text(l['text'])}" for i, l in enumerate(spec["lines"]))
    personas = "\n".join(f"- {s['name']}: {s['persona']}" for s in spec.get("speakers", [])) or "- Narrator: one male narrator"
    scene = spec.get("qa_context", "a 60-second second-person survival Short narrated by one voice")
    prompt = f"""You are the audio QA listener for {scene}. Listen to the whole recording and check it against the script.
Director notes: {spec.get('director_notes', '')}
Speakers:
{personas}
Script, in order ({len(spec['lines'])} lines, with the intended performance in brackets):
{script}

Be strict and literal. Only report what you actually hear. Return ONLY JSON:
{{"lines":[{{"n":1,"heard":"exact words you hear for this line","words_match":true,"stage_direction_read_aloud":"the direction words spoken aloud, or empty","emotion_heard":"one short phrase","emotion_matches_direction":true,"accent_ok":true,"glitch":"artifact, cut-off, stutter, long dead air, or empty","note":"only if something is wrong"}}],
"overall":{{"verdict":"pass or fail","summary":"two sentences","lines_to_retake":[numbers]}}}}
Mark a line for retake if words are wrong or missing, a direction was read aloud, the emotion clearly contradicts its direction, the accent is wrong, or there is an audible glitch."""
    return _json(gemini(MODEL, [{"text": prompt}, audio_part(mp3)], JSON_CFG))


def qa_video(video, notes=""):
    prev = os.path.join(tempfile.mkdtemp(), "p.mp4")     # small preview keeps the upload light
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vf", "scale=-2:480,fps=12",
                    "-c:v", "libx264", "-crf", "30", "-preset", "veryfast", "-c:a", "aac", "-b:a", "64k", prev], check=True)
    if os.path.getsize(prev) > 18_000_000:
        raise SystemExit("Preview over 18 MB: cut the video into parts first.")
    prompt = f"""You are the QA watcher for a code-rendered 3D vertical survival Short (60 s, captions, on-screen clock). Watch the video and listen to its audio.
Check: frozen or dead beats, broken poses or limbs, objects passing through each other, camera jumps, clipping/overlapping text, caption timing and readability, audio clipping or sudden volume jumps, audio that does not match the picture. {notes}
Return ONLY JSON: {{"duration_seconds":0,"issues":[{{"t":"mm:ss.s","kind":"freeze|pose|caption|audio|other","severity":"blocker|major|minor","what":"..."}}],"transcript":"what is said","strengths":["..."],"verdict":"pass or fail","summary":"two sentences"}}
Fail only for blocker or several major issues. Say nothing about story quality."""
    return _json(gemini(MODEL, [{"text": prompt}, audio_part(prev, "video/mp4")], JSON_CFG))


def transcribe(path):
    mp3 = to_mp3(path, os.path.join(tempfile.mkdtemp(), "a.mp3"))
    return {"transcript": text_of(gemini(TRANSCRIBE, [audio_part(mp3)])).strip()}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("voice"); v.add_argument("spec"); v.add_argument("audio")
    w = sub.add_parser("video"); w.add_argument("video"); w.add_argument("--notes", default="")
    t = sub.add_parser("transcribe"); t.add_argument("path")
    for p in (v, w, t):
        p.add_argument("--out")
    a = ap.parse_args()
    if a.mode == "voice":
        r = qa_voice(json.load(open(a.spec)), a.audio)
    elif a.mode == "video":
        r = qa_video(a.video, a.notes)
    else:
        r = transcribe(a.path)
    s = json.dumps(r, indent=1, ensure_ascii=False)
    if a.out:
        open(a.out, "w").write(s)
    print(s)
    verdict = (r.get("overall", {}) or {}).get("verdict") or r.get("verdict")
    sys.exit(1 if verdict == "fail" else 0)


if __name__ == "__main__":
    main()
