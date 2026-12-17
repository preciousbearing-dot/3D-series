"""Outlier scan: find survival videos that got far more views than their channel has subscribers.
A small channel with a huge video means the TOPIC pulled the views (Danny Why's method, 17 Dec). We take the danger,
never the title or thumbnail (rule 20). Runs on GitHub Actions (YouTube is reachable there) with yt-dlp, no API key.

  python3 tools/outlier_scan.py search --out results/radar/<date>-outliers.md      # niche searches, ranked by views/subs
  python3 tools/outlier_scan.py channel <channel-url> --out notes/<name>-top.md     # one channel's videos by views
"""
import argparse, datetime, json, subprocess, sys

QUERIES = [
    "what would you do survival", "how to survive", "survival scenario animated", "what to do if you",
    "can you survive", "survival tips animation", "what if you fell", "you have 60 seconds to survive",
    "survival shorts", "how to escape",
]


def ytdlp(args):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--ignore-errors", "--no-warnings", *args],
                       capture_output=True, text=True, timeout=900)
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


def fmt(n):
    if n is None:
        return "?"
    return f"{n/1e6:.1f}M" if n >= 1e6 else f"{n/1e3:.0f}K" if n >= 1e3 else str(n)


def search(out, per_query=40, check=60, min_ratio=5.0):
    seen = {}
    for q in QUERIES:
        for v in ytdlp(["--flat-playlist", "-j", f"ytsearch{per_query}:{q}"]):
            if v.get("id") and v.get("view_count"):
                seen.setdefault(v["id"], v)
    top = sorted(seen.values(), key=lambda v: v["view_count"], reverse=True)[:check]
    base_of = {}       # outlier = views far above the channel's usual video (median of its last 30 uploads).
    for v in top:      # flat channel lists work on Actions; full video pages hit YouTube's bot check.
        cu = v.get("channel_url") or (f"https://www.youtube.com/channel/{v['channel_id']}" if v.get("channel_id") else None)
        if cu and cu not in base_of:
            tab = "/shorts" if "/shorts/" in (v.get("url") or "") else "/videos"
            views = sorted(x.get("view_count") or 0 for x in ytdlp(["--flat-playlist", "-j", "--playlist-items", "1-30", cu.rstrip("/") + tab]))
            views = [x for x in views if x]
            base_of[cu] = views[len(views) // 2] if len(views) >= 5 else None
        v["_base"] = base_of.get(cu)
    print("channels with a usual-views figure:", sum(1 for x in base_of.values() if x), "of", len(base_of))
    rows = []
    for v in top:
        base = v.get("_base")
        if not base:
            continue
        url = v.get("url") or f"https://www.youtube.com/watch?v={v['id']}"
        rows.append({"title": v.get("title"), "channel": v.get("channel") or v.get("uploader"), "views": v["view_count"],
                     "subs": base, "ratio": v["view_count"] / base, "date": None, "url": url,
                     "short": "/shorts/" in url or (v.get("duration") or 999) <= 180})
    rows.sort(key=lambda r: r["ratio"], reverse=True)
    today = datetime.date.today().isoformat()
    with open(out, "w") as f:
        f.write(f"# Outlier scan {today}\n\n{len(seen)} videos found across {len(QUERIES)} searches; the {len(rows)} most viewed "
                f"have a usual-views figure. Outlier = views at least {min_ratio:g}x that channel's usual video (median of its last 30).\n"
                "Take the danger and the angle, never the title or thumbnail (rule 20).\n\n"
                "| x usual | Views | Usual | Short | Posted | Title | Channel |\n|---|---|---|---|---|---|---|\n")
        for r in rows:
            if r["ratio"] < min_ratio:
                continue
            f.write(f"| {r['ratio']:.0f}x | {fmt(r['views'])} | {fmt(r['subs'])} | {'yes' if r['short'] else 'no'} | "
                    f"{r['date'] or '?'} | [{r['title']}]({r['url']}) | {r['channel']} |\n")
        f.write("\n## Biggest videos regardless of ratio\n\n")
        for r in sorted(rows, key=lambda r: r["views"], reverse=True)[:15]:
            f.write(f"- {fmt(r['views'])} views, usual {fmt(r['subs'])}: [{r['title']}]({r['url']}) ({r['channel']})\n")
    print("wrote", out, len(rows), "checked")


def channel(url, out):
    vids = ytdlp(["--flat-playlist", "-j", url.rstrip("/") + "/videos"])
    vids = [v for v in vids if v.get("view_count")]
    vids.sort(key=lambda v: v["view_count"], reverse=True)
    total = sum(v["view_count"] for v in vids)
    with open(out, "w") as f:
        f.write(f"# {url}: {len(vids)} long videos by views ({fmt(total)} total)\n\n| Views | Title |\n|---|---|\n")
        for v in vids:
            f.write(f"| {fmt(v['view_count'])} | [{v.get('title')}](https://www.youtube.com/watch?v={v['id']}) |\n")
    shorts = ytdlp(["--flat-playlist", "-j", url.rstrip("/") + "/shorts"])
    shorts = sorted([v for v in shorts if v.get("view_count")], key=lambda v: v["view_count"], reverse=True)
    if shorts:
        with open(out, "a") as f:
            f.write(f"\n## Shorts ({len(shorts)})\n\n| Views | Title |\n|---|---|\n")
            for v in shorts[:60]:
                f.write(f"| {fmt(v['view_count'])} | [{v.get('title')}](https://www.youtube.com/shorts/{v['id']}) |\n")
    print("wrote", out, len(vids), "videos", len(shorts), "shorts")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["search", "channel"])
    ap.add_argument("url", nargs="?")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    search(a.out) if a.mode == "search" else channel(a.url, a.out)
