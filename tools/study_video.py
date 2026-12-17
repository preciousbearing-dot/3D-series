"""Gemini watches a public YouTube video (by URL) and writes study notes: what is shown and taught, in order.
Used when Precious sends a video to learn from. Gemini only reports; Claude weighs the lessons.
Usage: python3 tools/study_video.py <youtube-url> --notes "what to look for" --out results/study-<id>/notes.md
Key: GEMINI_API_KEY (Actions) with GEMINI_API_KEY_BACKUP after a quota error, as in studio/lib.py."""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
from lib import gemini, text_of

MODEL = "gemini-3-flash-preview"

PROMPT = """Watch this whole YouTube video, picture and sound. Write study notes for a small creator who makes
code-rendered 3D survival YouTube Shorts ("The Last Minute": "You're in danger. What do you do?" episodes).

1. Timeline: in order, with mm:ss times, every point the video teaches AND what the screen shows while it says it
   (analytics screens with their numbers, example channels and video titles, thumbnails, tool demos, on-screen text).
2. Every concrete method or step it gives, written so someone could follow it without watching.
3. Any product or service it promotes: name it, what it does, what it costs as shown, and what the underlying idea is.
   Do not recommend it.
4. Claims that are opinions or unproven, kept apart from the methods.
5. Anything on screen that the spoken words never mention.
{notes}
Plain Markdown. Be literal: only what is in the video."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--notes", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    parts = [{"file_data": {"file_uri": a.url}}, {"text": PROMPT.format(notes=a.notes)}]
    res = gemini(MODEL, parts)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        f.write(text_of(res))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
