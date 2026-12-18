#!/usr/bin/env python3
"""Worker 2: QA listener and watcher (Gemini). Claude's ears and moving-picture eyes.

  python3 studio/qa.py voice SPEC.json AUDIO       # does the take match the script and the direction?
  python3 studio/qa.py video VIDEO.mp4 [--notes "what to check"]
  python3 studio/qa.py transcribe AUDIO_OR_VIDEO   # plain transcript (reference clips, competitor videos)
  python3 studio/qa.py mix MIX.mp3 CUES.json [--notes ".."] [--scene ".."] [--stems ".."] [--script words_new.json]
                                                    # checklist + open "anything else": cues, levels, clipping, pacing, word match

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
    t = t[t.index("{"): t.rindex("}") + 1] if "{" in t else t
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        import re  # light repair: trailing commas, then let the caller retry
        return json.loads(re.sub(r",\s*([}\]])", r"\1", t))


def _ask(parts, tries=3):
    """Gemini sometimes returns broken JSON on long answers (ep07): ask again instead of giving up."""
    err = None
    for k in range(tries):
        cfg = dict(JSON_CFG, temperature=0 if k == 0 else .4)  # temperature 0 repeats the same broken answer
        p = parts if k == 0 else [{"text": parts[0]["text"] + "\nKeep every list short and the JSON strictly valid."}] + parts[1:]
        try:
            return _json(gemini(MODEL, p, cfg))
        except (json.JSONDecodeError, ValueError) as e:
            err = e; print("qa: bad JSON from Gemini, asking again:", e, file=sys.stderr)
    raise err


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
    return _ask([{"text": prompt}, audio_part(mp3)])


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
    return _ask([{"text": prompt}, audio_part(prev, "video/mp4")])


def qa_mix(audio, cues, notes="", scene="", stems="", script=""):
    """listen to a finished sound mix against its cue sheet (time, sound, visible cause)."""
    rows, steps = [], {}
    for c in cues:
        if c.get("sound") == "leaf step":                       # footsteps: summarise as runs, not 100 rows
            k = c["cause"]; steps.setdefault(k, []).append(c["t"]); continue
        rows.append(f'{c["t"]:6.2f}s  [{c.get("stem", "sfx")}] {c["sound"]}  <- {c.get("cause", "")}')
    for k, ts in steps.items():
        rows.append(f'{min(ts):6.2f}-{max(ts):.2f}s  [sfx] {len(ts)} footsteps on dry leaves  <- {k}')
    rows.sort()
    scene = scene or 'lost in the forest at night'
    stems = stems or ('[sfx] things seen on screen, [forest] the night-forest ambience, '
                      '[bed] a cinematic suspense layer (drones, string swells, hits; no music)')
    script_part = f"\nThe narration should say exactly this script:\n{script}\n" if script else ""
    prompt = f"""You are the sound QA listener for a 3D animated vertical survival Short ("{scene}"), one male narrator.
Stems: {stems}.
The picture is not attached; judge the audio against this cue sheet (output times):
{chr(10).join(rows)}
{notes}{script_part}
Checklist (answer every item): 1 the narrator is clear everywhere; 2 every cue lands at its time and sounds like its name;
3 levels: effects, ambience and bed sit under the voice (ducking works, nothing jumps out); 4 no clipping, distortion,
clicks or cut-off tails; 5 the background layer suits the scene and never drowns the voice; 6 pacing: pauses feel
intentional, no dead air, no rushed lines; 7 the spoken words match the script (if given); 8 no audible loops or
repeated grains that sound fake. Then flag ANYTHING ELSE you notice that is not on this list.
Listen to the whole mix on a phone speaker standard. Be strict and literal; only report what you actually hear.
Return ONLY JSON:
{{"voice_clear_everywhere":true,"voice_masked_at":["mm:ss.s what covers it"],
"cues":[{{"t":"mm:ss.s","cue":"name from the sheet","heard":true,"sounds_like":"what it actually sounds like","fits":true,"level":"too quiet|ok|too loud","note":""}}],
"footsteps":{{"heard":true,"natural":true,"note":""}},
"suspense_bed":{{"audible":true,"helps_the_mood":true,"distracts_from_voice":false,"note":""}},
"forest":{{"believable":true,"note":""}},
"pacing":{{"ok":true,"note":""}},"words_match_script":true,"word_errors":["what was said vs the script"],
"problems":[{{"t":"mm:ss.s","severity":"blocker|major|minor","what":""}}],"anything_else":["things not on the checklist"],
"verdict":"pass or fail","summary":"three sentences"}}
List every non-footstep cue from the sheet in "cues". Fail for any blocker or masked narration."""
    return _ask([{"text": prompt}, audio_part(audio)])


def transcribe(path):
    mp3 = to_mp3(path, os.path.join(tempfile.mkdtemp(), "a.mp3"))
    return {"transcript": text_of(gemini(TRANSCRIBE, [audio_part(mp3)])).strip()}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("voice"); v.add_argument("spec"); v.add_argument("audio")
    w = sub.add_parser("video"); w.add_argument("video"); w.add_argument("--notes", default="")
    t = sub.add_parser("transcribe"); t.add_argument("path")
    m = sub.add_parser("mix"); m.add_argument("audio"); m.add_argument("cues"); m.add_argument("--notes", default="")
    m.add_argument("--scene", default=""); m.add_argument("--stems", default=""); m.add_argument("--script", default="", help="script text or a .txt/.json path")
    for p in (v, w, t, m):
        p.add_argument("--out")
    a = ap.parse_args()
    if a.mode == "voice":
        r = qa_voice(json.load(open(a.spec)), a.audio)
    elif a.mode == "mix":
        sc = a.script
        if sc and os.path.exists(sc):          # words_new.json / script.json lines, or a plain text file
            try: d = json.load(open(sc)); sc = "\n".join(spoken_text(l["text"]) for l in d["lines"])
            except Exception: sc = open(sc).read()
        r = qa_mix(a.audio, json.load(open(a.cues)), a.notes, a.scene, a.stems, sc)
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
