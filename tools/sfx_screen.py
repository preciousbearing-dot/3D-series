#!/usr/bin/env python3
"""Library screen: every sound is checked once, when it arrives, before any episode may use it (PRODUCTION.md rule 15).

Three opinions per file, kept in assets/sfx/screen.json (keyed by Freesound id):
  1. its real Freesound title, tags and description (what the uploader says it is),
  2. CLAP (free, runs on GitHub): how well the audio fits its own title, and where that title ranks among all titles,
  3. Gemini (listening model): what it hears, in plain words, and whether that matches the title.
Status: "verified" (they agree), "doubtful" (they disagree: kept, not used until someone listens), "cleared"
(Precious listened and said it is right: never flagged again), "unscreened" (not checked yet: not used).

  python3 tools/sfx_screen.py clap                    # CLAP on files with no CLAP score yet (needs torch + transformers)
  python3 tools/sfx_screen.py gemini [--max-calls 8]  # Gemini on files not heard yet, 20 clips per call, stops at the cap
  python3 tools/sfx_screen.py verdict                 # combine into status, print counts
  python3 tools/sfx_screen.py clear <id-or-name> ...  # Precious listened: right as titled
  python3 tools/sfx_screen.py doubt <id-or-name> ...  # Precious listened: wrong
  python3 tools/sfx_screen.py pick picks.json --out results/pick-<ep>.json
        picks.json: [{"cue": "car door opens on a quiet road at night", "candidates": ["car-door-open-...-629322", ...]}]
        Gemini hears every candidate and picks the best fit for each cue (20 clips per call).

Saving quota: the free tier of gemini-3-flash-preview gave about 20 calls a day on 17 Dec, shared with the episode
mix checks (listen.yml, watch.yml), so the screen takes at most 8 a day (sfx-screen.yml, run when Precious says go,
best just after the 09:00 Lagos reset) and leaves the rest for episodes. Each file is screened once and its result saved, so it is never sent again; clips are cut to 10 s mono;
a daily Gemini cap stops the job cleanly (it carries on next run); a "PerDay" quota error stops it at once.
Listening uses gemini-3-flash-preview, which has its own free limit, separate from the voice model (TTS).
"""
import argparse, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio"))
SFX = "assets/sfx"
IDX = os.path.join(SFX, "index.json")
SCREEN = os.path.join(SFX, "screen.json")
MODEL = "gemini-3-flash-preview"
BATCH = 20
CLIP_S = 10


def load_idx():
    return json.load(open(IDX))


def load_screen():
    return json.load(open(SCREEN)) if os.path.exists(SCREEN) else {"note": "", "files": {}}


def save_screen(sc):
    sc["note"] = ("One entry per library sound (key = Freesound id). status: verified = title, Gemini and CLAP agree; "
                  "doubtful = they disagree, do not use until someone listens; cleared = Precious listened, it is right; "
                  "unscreened = not checked yet. Written by tools/sfx_screen.py.")
    json.dump(sc, open(SCREEN, "w"), indent=1, ensure_ascii=False)


def title_text(x):
    t = re.sub(r"\.(wav|mp3|aiff?|flac|ogg|m4a)$", "", x.get("name", ""), flags=re.I)
    t = re.sub(r"[_\-]+", " ", t)
    tags = ", ".join(x.get("tags", [])[:3])
    return f"{t} ({tags})" if tags else t


def find(sc, idx, key):
    for x in idx:
        stem = os.path.basename(x["file"])[:-4]
        if key in (str(x["id"]), stem, x["file"]):
            return str(x["id"]), stem
    raise SystemExit(f"not in the library: {key}")


# ---------- CLAP ----------
def cmd_clap(a):
    import numpy as np, torch
    from sfx_match import _emb, load
    from transformers import ClapModel, ClapProcessor
    idx, sc = load_idx(), load_screen()
    todo = [x for x in idx if a.all or "clap" not in sc["files"].get(str(x["id"]), {})]
    print(f"CLAP: {len(todo)} files to score")
    if not todo:
        return
    torch.set_num_threads(os.cpu_count() or 2)
    model = ClapModel.from_pretrained("laion/clap-htsat-unfused").eval()
    proc = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
    texts = [title_text(x) for x in idx]
    with torch.no_grad():
        T = []
        for i in range(0, len(texts), 64):
            ti = proc(text=[f"the sound of {t}" for t in texts[i:i + 64]], return_tensors="pt", padding=True)
            T.append(_emb(model.get_text_features(**ti)))
        T = torch.nn.functional.normalize(torch.cat(T), dim=-1)
        for n, x in enumerate(todo):
            e = sc["files"].setdefault(str(x["id"]), {})
            try:
                wins = load(x["file"])
                try:
                    ai = proc(audios=wins, sampling_rate=48000, return_tensors="pt")
                except TypeError:
                    ai = proc(audio=wins, sampling_rate=48000, return_tensors="pt")
                A = torch.nn.functional.normalize(_emb(model.get_audio_features(**ai)), dim=-1).mean(0, keepdim=True)
                s = (torch.nn.functional.normalize(A, dim=-1) @ T.T)[0].numpy()
            except Exception as err:
                e["clap"] = {"error": str(err)[:200]}; continue
            own = idx.index(x)
            rank = int((s > s[own]).sum()) + 1
            e["clap"] = {"score": round(float(s[own]), 3), "rank": rank, "of": len(idx),
                         "closest_title": idx[int(np.argmax(s))]["name"]}
            if n % 25 == 0:
                print(f"{n + 1}/{len(todo)} rank {rank:3} {x['name'][:50]}", flush=True)
                save_screen(sc)
    save_screen(sc)


# ---------- Gemini ----------
def clip_mp3(path, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-t", str(CLIP_S), "-ac", "1", "-ar", "16000",
                    "-b:a", "32k", dst], check=True)
    return dst


def ask(parts):
    from lib import gemini, text_of
    t = text_of(gemini(MODEL, parts, {"responseMimeType": "application/json", "temperature": 0}, retries=1)).strip()
    return json.loads(t[t.index("{"): t.rindex("}") + 1])


def cmd_gemini(a):
    from lib import audio_part
    idx, sc = load_idx(), load_screen()
    todo = [x for x in idx if a.all or "gemini" not in sc["files"].get(str(x["id"]), {})]
    calls = 0
    print(f"Gemini: {len(todo)} files to hear, {BATCH} per call, cap {a.max_calls} calls")
    tmp, t0 = tempfile.mkdtemp(), time.time()
    for i in range(0, len(todo), BATCH):
        if time.time() - t0 > a.max_minutes * 60:
            print(f"time budget reached ({a.max_minutes} min); {len(todo) - i} files wait for the next run"); break
        if calls >= a.max_calls:
            print(f"cap reached ({calls} calls); {len(todo) - i} files wait for the next run"); break
        batch = todo[i:i + BATCH]
        parts = [{"text": f"""You are checking a sound-effects library for a 3D animated survival series. Below are {len(batch)} short clips.
For each clip you get the uploader's title, tags and description. First describe what you actually hear, in plain words,
as if you had no title. Then say whether it matches the title: "yes" (a fair recording of what the title says),
"partly" (related but clearly different, e.g. a squeak titled as a door creak), or "no" (something else, e.g. music,
speech or a glitch titled as a deer). Be literal and fair: a quiet or simple recording of the right thing is "yes".
Return ONLY JSON: {{"clips":[{{"n":1,"heard":"what it is, under 12 words","matches_title":"yes|partly|no",
"music":false,"speech":false,"quality":"clean|noisy|distorted","note":"only if something is off"}}]}}"""}]
        for n, x in enumerate(batch, 1):
            desc = re.sub(r"\s+", " ", x.get("description", ""))[:160]
            parts.append({"text": f"Clip {n}. Title: {x.get('name', '')} | tags: {', '.join(x.get('tags', [])[:6])} | description: {desc}"})
            parts.append(audio_part(clip_mp3(x["file"], os.path.join(tmp, f"{n}.mp3"))))
        res = None
        for attempt in range(3):            # busy server (503): wait and try the same batch again
            try:
                res = ask(parts); break
            except SystemExit as err:
                if "quota used up" in str(err):  # daily quota: stop cleanly, the next run carries on
                    print(f"stopped: {err}"); res = "stop"; break
                print(f"batch failed ({str(err)[:80]}), waiting 60 s"); calls += 1; time.sleep(60)
            except (ValueError, KeyError) as err:   # unreadable answer: try again
                print(f"bad answer ({err}), retrying"); calls += 1
        if res == "stop":
            break
        if res is None:
            print("skipping this batch for now"); continue
        calls += 1
        got = {int(c.get("n", 0)): c for c in res.get("clips", [])}
        for n, x in enumerate(batch, 1):
            if n in got:
                c = got[n]; c.pop("n", None)
                sc["files"].setdefault(str(x["id"]), {})["gemini"] = c
        save_screen(sc)
        print(f"call {calls}: {len(got)}/{len(batch)} clips heard", flush=True)
        time.sleep(a.pause)
    print(f"Gemini calls used: {calls}")


# ---------- verdict ----------
def judge(e, n):
    if e.get("status") in ("cleared",) or e.get("by") == "Precious":
        return e["status"], e.get("why", "")
    g, c = e.get("gemini"), e.get("clap") or {}
    if not g:
        return "unscreened", "Gemini has not heard it yet"
    m = g.get("matches_title", "")
    strong = c.get("rank", n) <= max(3, n * 0.05)                       # its own title is among the best fits
    against = c.get("rank", 0) > n * 0.5 and c.get("score", 1) < 0.05   # CLAP clearly hears something else
    if m == "no":
        return "doubtful", f"Gemini hears {g.get('heard', '?')}"
    if m == "yes" and not against:
        return "verified", ""
    if m == "yes":
        return "doubtful", f"Gemini says yes but CLAP disagrees (rank {c.get('rank')}/{n})"
    if strong:
        return "verified", "Gemini partly, CLAP strong"
    return "doubtful", f"Gemini: partly ({g.get('heard', '?')})"


def cmd_verdict(a):
    idx, sc = load_idx(), load_screen()
    counts = {}
    for x in idx:
        e = sc["files"].setdefault(str(x["id"]), {})
        e["file"], e["title"], e["searched_for"] = x["file"], x.get("name", ""), x.get("query", "")
        if e.get("by") != "Precious":
            e["status"], e["why"] = judge(e, len(idx))
        counts[e["status"]] = counts.get(e["status"], 0) + 1
    save_screen(sc)
    print("status:", counts)


def cmd_mark(a, status):
    idx, sc = load_idx(), load_screen()
    for k in a.ids:
        fid, stem = find(sc, idx, k)
        e = sc["files"].setdefault(fid, {})
        e.update(status=status, by="Precious", why=f"Precious listened ({time.strftime('%Y-%m-%d')})")
        print(status, stem)
    save_screen(sc)


# ---------- pick ----------
def cmd_pick(a):
    from lib import audio_part
    idx, sc = load_idx(), load_screen()
    stems = {os.path.basename(x["file"])[:-4]: x for x in idx}
    cues = json.load(open(a.picks))
    for c in cues:
        for s in c["candidates"]:
            if s not in stems:
                raise SystemExit(f"not in the library: {s}")
            st = sc["files"].get(str(stems[s]["id"]), {}).get("status", "unscreened")
            if st not in ("verified", "cleared"):
                print(f"warning: {s} is {st}; only verified or cleared sounds should be picked")
    out, tmp = [dict(c, ranking=[], best=None) for c in cues], tempfile.mkdtemp()
    groups, cur = [], []                  # whole cues per call, at most BATCH clips per call
    for ci, c in enumerate(cues):
        k = len(c["candidates"])
        if cur and sum(len(cues[j]["candidates"]) for j in cur) + k > BATCH:
            groups.append(cur); cur = []
        cur.append(ci)
    if cur:
        groups.append(cur)
    for cis in groups:
        parts = [{"text": "You pick sound effects for a 3D animated survival Short. For each cue below, listen to its "
                          "candidate clips and rank them by how well they fit the moment (realism, timing feel, no music or "
                          "speech unless asked). Return ONLY JSON: {\"cues\":[{\"cue\":1,\"ranking\":[clip numbers best first],"
                          "\"best_fits\":true,\"why\":\"one sentence\"}]}. best_fits=false if none is good enough."}]
        num = 0; nums = {}
        for k, ci in enumerate(cis, 1):
            parts.append({"text": f"Cue {k}: {cues[ci]['cue']}"})
            for s in cues[ci]["candidates"]:
                num += 1; nums[num] = s
                parts.append({"text": f"Clip {num} (title: {stems[s].get('name', '')})"})
                parts.append(audio_part(clip_mp3(stems[s]["file"], os.path.join(tmp, f"{num}.mp3"))))
        res = ask(parts)
        for r in res.get("cues", []):
            ci = cis[int(r["cue"]) - 1]
            rk = [nums[int(n)] for n in r.get("ranking", []) if str(n).isdigit() and int(n) in nums]
            out[ci].update(ranking=rk, best=rk[0] if rk else None, best_fits=r.get("best_fits"), why=r.get("why", ""))
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False)
    for o in out:
        print(f"{o['cue'][:50]:50} -> {o['best']}  {o.get('why', '')}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("clap"); p.add_argument("--all", action="store_true")
    p = sub.add_parser("gemini"); p.add_argument("--all", action="store_true")
    p.add_argument("--max-calls", type=int, default=int(os.environ.get("SCREEN_MAX_CALLS", 8)))
    p.add_argument("--max-minutes", type=float, default=50, help="stop starting new calls after this long")
    p.add_argument("--pause", type=float, default=7.0, help="seconds between calls (stays under per-minute limits)")
    sub.add_parser("verdict")
    for k in ("clear", "doubt"):
        p = sub.add_parser(k); p.add_argument("ids", nargs="+")
    p = sub.add_parser("pick"); p.add_argument("picks"); p.add_argument("--out", required=True)
    a = ap.parse_args()
    {"clap": cmd_clap, "gemini": cmd_gemini, "verdict": cmd_verdict, "pick": cmd_pick,
     "clear": lambda a: cmd_mark(a, "cleared"), "doubt": lambda a: cmd_mark(a, "doubtful")}[a.cmd](a)


if __name__ == "__main__":
    main()
