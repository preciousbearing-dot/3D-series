#!/usr/bin/env python3
"""Rename library sounds after their real Freesound title (Precious, 17 Dec: the search word was often wrong).

  python3 tools/sfx_rename.py           # dry run: prints old -> new
  python3 tools/sfx_rename.py --apply   # git mv + updates every live reference + writes the rename map

New name: <freesound-title-slug>-<freesound-id>.mp3 (title without extension, lowercase, at most 6 words).
The Freesound id stays at the end, so a file is always findable by its number. The search word stays in
index.json as "query" (how we found it), not as the name. Dated records under results/ and rnd/ keep the old
names; assets/sfx/renames-<date>.json maps old to new.
"""
import json, os, re, subprocess, sys

IDX = "assets/sfx/index.json"
LIVE = ["assets/sfx/index.json", "assets/CREDITS.md", "assets/sfx/quarantine.json", "PRODUCTION.md", "tools/sfx_match.py",
        "episodes/ep05-forest/audio5.py", "episodes/ep01v2/audio_v3.py", "episodes/ep05-forest/audio-preview/cues.json"]


def slug(title, fid, words=6):
    t = re.sub(r"\.(wav|mp3|aiff?|flac|ogg|m4a)$", "", title.strip(), flags=re.I)
    w = [x for x in re.sub(r"[^a-z0-9]+", " ", t.lower()).split() if x]
    w = [x for x in w if not re.fullmatch(r"\d{6,}", x)] or w        # drop date stamps like 20240102
    s = "-".join(w[:words]) or "sound"
    return f"{s}-{fid}"


def main():
    apply = "--apply" in sys.argv
    idx = json.load(open(IDX))
    mp = {}
    for x in idx:
        old = os.path.basename(x["file"])[:-4]
        new = slug(x.get("name", ""), x["id"])
        if new != old:
            mp[old] = new
    for o, n in list(mp.items())[:12]:
        print(f"{o:45s} -> {n}")
    print(f"{len(mp)} of {len(idx)} files get a new name")
    if not apply:
        return
    for o, n in mp.items():
        subprocess.run(["git", "mv", f"assets/sfx/{o}.mp3", f"assets/sfx/{n}.mp3"], check=True)
    pat = re.compile("|".join(re.escape(o) for o in sorted(mp, key=len, reverse=True)) + r"(?![0-9])")
    for f in LIVE:
        if not os.path.exists(f):
            continue
        s = open(f, encoding="utf-8").read()
        s2 = pat.sub(lambda m: mp[m.group(0)], s)
        if s2 != s:
            open(f, "w", encoding="utf-8").write(s2)
            print("updated", f)
    json.dump(mp, open("assets/sfx/renames-2026-12-17.json", "w"), indent=1)


if __name__ == "__main__":
    main()
