"""Measured sound check: does each sound file actually sound like its label?

Uses LAION CLAP (laion/clap-htsat-unfused, Apache-2.0), an open model that scores audio against text.
For each file it scores the file's own label against every other label in the set plus a list of
"red flag" labels (music, gunshot, glitch, speech...). A file passes when its own label is in the top 5
and no red flag beats it. Run it on assets/sfx/index.json, or on an episode's cues.json before a mix.

  python3 tools/sfx_match.py assets/sfx/index.json --out results/sfx-match/index.json
  python3 tools/sfx_match.py episodes/<ep>/cues.json --out results/sfx-match/<ep>.json

Input: a list of {"file": path, "query" or "label": text}, or an episode cues.json whose "sound" ends in the library id,
e.g. "bush rustle (bushmovement-106114)" (the file is assets/sfx/<id>.mp3, the label is the cue's own words: what we use it as).
Cues with no id in brackets are listed as unchecked, so every cue should name its file.
Tiers: PASS; CHECK (borderline, listen); LIKELY_WRONG (label ranked below 30 or score under 0.10: listen, then replace).
Each row also carries the file's library screen status from assets/sfx/screen.json (tools/sfx_screen.py): only
"verified" or "cleared" sounds belong in a mix; "doubtful" and "unscreened" rows are flagged for Gemini's mix listen.
Runs on CPU (GitHub Actions: sfx-match.yml, and listen.yml runs it before every Gemini listen).
Required step (PRODUCTION.md rule 15). --dry lists what would be checked without loading the model.
"""
import argparse, json, os, sys
import numpy as np

RED_FLAGS = ["music", "hip hop beat loop", "a gunshot", "an explosion", "electronic glitch noise",
             "a video game sound effect", "silence", "white noise static"]
TOPK = 5
WRONG_RANK, WRONG_SCORE = 30, 0.10
SFX = "assets/sfx"
SCREEN = os.path.join(SFX, "screen.json")


def resolve(items):
    """Turn a library index or an episode cues.json into rows of {file, label}; return (rows, unchecked cues)."""
    import re
    idx = {}
    if os.path.exists(os.path.join(SFX, "index.json")):
        for x in json.load(open(os.path.join(SFX, "index.json"))):
            idx[os.path.basename(x["file"])[:-4]] = x
    rows, unchecked, seen = [], [], set()
    for it in items:
        f = it.get("file") or it.get("path")
        lab = it.get("query") or it.get("label") or it.get("cue")
        name = it.get("name", "")
        if not f and it.get("sound"):
            m = re.search(r"\(([\w\-]+)\)\s*$", it["sound"])
            if not m:
                unchecked.append(it["sound"]); continue
            sid = m.group(1); f = os.path.join(SFX, sid + ".mp3")
            ix = idx.get(sid, {})
            lab = it["sound"][:m.start()].strip() or ix.get("query")
            name = ix.get("name", "")
        if not (f and lab) or not os.path.exists(f):
            unchecked.append(it.get("sound") or f or str(it)); continue
        if (f, lab) in seen:
            continue
        seen.add((f, lab))
        rows.append({"file": f, "label": lab, "name": name, "id": idx.get(os.path.basename(f)[:-4], {}).get("id")})
    return rows, sorted(set(unchecked))


def _emb(x):
    """transformers 4.x returns a tensor; 5.x returns an output object with pooler_output."""
    import torch
    if torch.is_tensor(x):
        return x
    return x.pooler_output if getattr(x, "pooler_output", None) is not None else x[0][:, 0]


def load(path, sr=48000, win=10.0):
    import librosa
    y, _ = librosa.load(path, sr=sr, mono=True)
    n = int(sr * win)
    if len(y) <= n:
        return [y]
    starts = sorted({0, max(0, len(y) // 2 - n // 2), len(y) - n})  # start, middle, end windows
    return [y[s:s + n] for s in starts]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("items")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="laion/clap-htsat-unfused")
    ap.add_argument("--dry", action="store_true", help="list what would be checked, no model")
    a = ap.parse_args()
    items = json.load(open(a.items))
    if isinstance(items, dict):
        items = items.get("cues") or items.get("items") or list(items.values())
    rows, unchecked = resolve(items)
    scr = json.load(open(SCREEN))["files"] if os.path.exists(SCREEN) else {}
    for r in rows:
        r["screen"] = scr.get(str(r.get("id")), {}).get("status", "unscreened")
    if a.dry:
        for r in rows:
            print(f"{r['screen']:10} {r['label']!r:28} {r['file']}")
        print(f"{len(rows)} files to check; unchecked cues (no file id): {unchecked}")
        return 0
    import torch
    from transformers import ClapModel, ClapProcessor
    torch.set_num_threads(os.cpu_count() or 2)
    model = ClapModel.from_pretrained(a.model).eval()
    proc = ClapProcessor.from_pretrained(a.model)

    labels = sorted({r["label"] for r in rows})
    allt = labels + RED_FLAGS
    with torch.no_grad():
        ti = proc(text=[f"the sound of {t}" for t in allt], return_tensors="pt", padding=True)
        T = _emb(model.get_text_features(**ti))
        T = torch.nn.functional.normalize(T, dim=-1)
        for i, r in enumerate(rows):
            try:
                wins = load(r["file"])
                try:
                    ai = proc(audios=wins, sampling_rate=48000, return_tensors="pt")
                except TypeError:
                    ai = proc(audio=wins, sampling_rate=48000, return_tensors="pt")
                A = _emb(model.get_audio_features(**ai))
                A = torch.nn.functional.normalize(A, dim=-1).mean(0, keepdim=True)
                A = torch.nn.functional.normalize(A, dim=-1)
                s = (A @ T.T)[0].numpy()
            except Exception as e:  # unreadable file
                r.update(verdict="ERROR", error=str(e)); continue
            own = allt.index(r["label"])
            order = list(np.argsort(-s))
            rank = order.index(own) + 1
            flags = [allt[j] for j in order[:order.index(own)] if allt[j] in RED_FLAGS]
            r.update(score=round(float(s[own]), 3), rank=rank, of=len(allt),
                     top3=[[allt[j], round(float(s[j]), 3)] for j in order[:3]], beaten_by_flags=flags,
                     verdict="PASS" if rank <= TOPK and not flags else "CHECK")
            r["tier"] = ("LIKELY_WRONG" if rank > WRONG_RANK or s[own] < WRONG_SCORE else r["verdict"])
            print(f"{i+1}/{len(rows)} {r['tier']:12} rank {rank:3} {r['label']!r:28} {os.path.basename(r['file'])}", flush=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    summary = {"model": a.model, "rule": f"PASS = own label in top {TOPK} of {len(allt)} and no red flag above it",
               "files": len(rows), "pass": sum(r.get("verdict") == "PASS" for r in rows),
               "check": sum(r.get("verdict") == "CHECK" for r in rows),
               "likely_wrong": [r["file"] for r in rows if r.get("tier") == "LIKELY_WRONG"],
               "not_verified_in_use": [r["file"] for r in rows if r.get("screen") not in ("verified", "cleared")],
               "unchecked_cues": unchecked, "rows": rows}
    json.dump(summary, open(a.out, "w"), indent=1)
    print(f"done: {summary['pass']} pass, {summary['check']} check of {summary['files']}; "
          f"likely wrong {len(summary['likely_wrong'])}; not verified in use {len(summary['not_verified_in_use'])}; "
          f"unchecked cues {len(unchecked)}")


if __name__ == "__main__":
    sys.exit(main())
