"""Weekly topic radar (rule 20, from Danny Why's video, 17 Dec): which dangers are people searching for and talking
about THIS week, ranked for a "You're in danger. What do you do?" Short. Gemini searches the web (google_search tool)
and only reports; Claude and Precious choose. Writes results/radar/<date>.md. Runs weekly in scan.yml.
Usage: python3 tools/topic_radar.py --out results/radar/2026-12-17.md [--done "car off a bridge; lost in forest; ..."]"""
import argparse, datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
from lib import gemini, text_of, switch_to_backup

MODEL = "gemini-3-flash-preview"

PROMPT = """Today is {today}. You research topics for "The Last Minute", a YouTube Shorts series of 60-second animated
survival scenarios: one person, one sudden danger, three tempting wrong choices, then the right move from official
safety advice. Viewers are mostly in the US, UK, Canada, Australia, India and Nigeria.

Search the web now. Find dangers that people are searching for or talking about THIS week and the next three weeks:
1. Season and weather in the northern and southern hemispheres (storms, cold, heat, floods, fire season, holidays).
2. News from the last 14 days (disasters, accidents, viral incidents, recalls, outbreaks), named with the date and source.
3. Rising searches of the "what to do if ..." kind.
4. Movies, games or shows out now that make a survival danger topical.

Already made, skip unless there is a fresh angle: {done}.

Return Markdown:
## Top 10 for this week
A numbered list. Each item on its own lines:
**Scenario title** as the hook ("You're trapped in a car in a blizzard."),
Why now: the season or news item, with date and source,
Search phrase: what people type,
Window: how long the interest should last (days or weeks),
Three wrong choices people would pick, and the right move, with the official source to check (Red Cross, CDC, NWS, Ready.gov, NHS ...),
Fit: one line on how well it works as one person in 60 seconds, and any risk (too graphic, too medical, needs a doctor's advice).
## Fast lane
The one or two items rising right now that should be made within 48 hours, and why.
## Evergreen picks
Five dangers people search all year that suit the series.
Only include facts you found or can name a source for."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--done", default="car off a bridge into water; lost in a forest at night; fell through ice; "
                                      "earthquake in a tall building; house fire with smoke under the door")
    a = ap.parse_args()
    today = datetime.date.today().strftime("%A %d %B %Y")
    parts = [{"text": PROMPT.format(today=today, done=a.done)}]
    res = None
    # Web search is not on every model's free tier: try the newest model, then 2.5 Flash, then the backup key.
    for model in (MODEL, "gemini-2.5-flash", "__backup__", "gemini-2.5-flash"):
        if model == "__backup__":
            if not switch_to_backup():
                break
            continue
        try:
            res = gemini(model, parts, tools=[{"google_search": {}}], retries=1)
            print("radar model:", model); break
        except SystemExit as e:
            print("radar:", model, "failed:", str(e)[:160])
    if res is None:
        raise SystemExit("Topic radar: no model with web search answered (quota). Try again tomorrow.")
    text = text_of(res)
    meta = res["candidates"][0].get("groundingMetadata", {})
    srcs = [c.get("web", {}) for c in meta.get("groundingChunks", [])]
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        f.write(f"# Topic radar, {today}\n\n{text}\n")
        if srcs:
            f.write("\n## Pages Gemini searched\n" + "".join(f"- {s.get('title','')}\n" for s in srcs if s))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
