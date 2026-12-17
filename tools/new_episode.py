"""Start a new episode folder with the templates every episode needs (fast lane or normal).
Usage: python3 tools/new_episode.py <epNN-slug> "<Scenario title>" [--fast] [--search "what to do if ..."]
Creates episodes/<epNN-slug>/ with BRIEF.md, PLAN.md and POST.md skeletons and prints the board row to paste."""
import argparse, datetime, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

PLAN = """# {ep} plan: {title}

Owner: <workspace>. Lane: {lane}. Benchmark: Episode 1 v3 (`BENCHMARK.md`). Started {today}.
Topic source (rule 20): <radar date / outlier / backlog line>. Why now: <season, news, search trend>.

## 1. Facts, checked {today}
| Claim used | Where in the script | Source (read today) | Note |
|---|---|---|---|

## 2. DNA checklist (BENCHMARK.md section 1)

## 3. What flexes and why

## 4. Script (about 140 words for 60 s with Algieba)

## 5. Shot list (8-12 shots on word times, plus T0 cover)

## 6. Sound list (every cue names its file id; verified or cleared only)

## 7. Cover frame plan (rule 16)
"""

POST = """# {ep} posting pack: upload videos/the-last-minute-{ep}-v1.mp4 (full quality)

**Title:** {title}. What do you do? #shorts

**Description:**
{search}

<Story line: the danger and the three choices.> Comment your pick before the answer.

<The answer in two or three sentences.>

Based on <official sources>.
This is general safety information. <Any catch.>

#TheLastMinute #survival #whatwouldyoudo

**Thumbnail:** the first frame (0.0 to 0.3 s) is the cover.

**Pinned comment:** Which one did you pick? Send this to the friend who <...>.

**Upload (rule 19):** upload as Private. Make it Public only when Checks says "No issues found" and HD has finished processing.

**YouTube settings:** Altered or synthetic content: yes (AI voice). Made for kids: no.
"""

BRIEF = """# {ep} brief: {title}

Lane: {lane} (see FASTLANE.md). Search line: {search}
Danger in one line:
Three wrong choices people would pick:
The right move (official source):
Set to reuse:
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep"); ap.add_argument("title")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--search", default="What to do if <danger>: how to <survive / get out / get found>.")
    a = ap.parse_args()
    d = os.path.join(ROOT, "episodes", a.ep)
    if os.path.exists(d):
        sys.exit(f"{d} already exists")
    os.makedirs(d)
    v = dict(ep=a.ep, title=a.title.rstrip("."), lane="fast lane" if a.fast else "normal",
             today=datetime.date.today().isoformat(), search=a.search)
    for name, tpl in (("PLAN.md", PLAN), ("POST.md", POST), ("BRIEF.md", BRIEF)):
        open(os.path.join(d, name), "w").write(tpl.format(**v))
    print(f"Made episodes/{a.ep}/ (BRIEF.md, PLAN.md, POST.md). Board row:")
    print(f"| {a.ep[2:4]} | {v['title']} | Planning ({v['lane']}) | <workspace> | `episodes/{a.ep}/` | {v['today']} |")
    if a.fast:
        print("Fast lane: copy hero6.py, ui6.py, shots.py, stills.py, voice_build.py, render.py from episodes/ep06-ice/ "
              "and re-dress (FASTLANE.md).")


if __name__ == "__main__":
    main()
