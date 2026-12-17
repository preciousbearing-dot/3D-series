"""Join finished Shorts into one 16:9 long video (watch hours count on long videos, not Shorts).
Each vertical episode sits in the middle; a blurred copy fills the sides. The left panel names the scenario,
the right panel asks for a pick before the answer. An 8 s end card leaves room for YouTube's end screen.
Writes the video, a 1280x720 thumbnail and <out>.chapters.txt (paste into the description).
Usage: python3 tools/compile_long.py compilations/vol1.json   (add more episodes to the JSON for vol 2, 3 ...)"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F_BOLD = os.path.join(ROOT, "fonts", "InterDisplay-Bold.otf")
F_SEMI = os.path.join(ROOT, "fonts", "Inter-SemiBold.otf")
F_MED = os.path.join(ROOT, "fonts", "Inter-Medium.otf")
W, H, FPS = 1920, 1080, 30
ACCENT = (255, 74, 58)       # warning red, as in the episodes' danger bars
END = 8.0


def font(p, s):
    return ImageFont.truetype(p, s)


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


def side_panels(path, n, total, title):
    """Transparent overlay for one segment: left = scenario, right = pick prompt."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pw = (W - int(H * 9 / 16)) // 2           # 656 px each side
    for x0 in (0, W - pw):                      # soft darkening so text reads on any blur
        g = Image.new("RGBA", (pw, H), (8, 10, 14, 120))
        im.alpha_composite(g, (x0, 0))
    x = 64
    d.text((x, 300), "THE LAST MINUTE", font=font(F_SEMI, 26), fill=(255, 255, 255, 200))
    d.rectangle((x, 344, x + 56, 350), fill=ACCENT + (255,))
    d.text((x, 380), f"SCENARIO {n} OF {total}", font=font(F_SEMI, 34), fill=ACCENT + (255,))
    f = font(F_BOLD, 60)
    y = 440
    for line in wrap(d, title, f, pw - 2 * x):
        d.text((x, y), line, font=f, fill=(255, 255, 255, 255)); y += 72
    rx = W - pw + 64
    d.text((rx, 430), "What would you do?", font=font(F_BOLD, 48), fill=(255, 255, 255, 255))
    fm = font(F_MED, 32)
    y = 505
    for line in wrap(d, "Pick before the answer. Pause if you need to.", fm, pw - 128):
        d.text((rx, y), line, font=fm, fill=(255, 255, 255, 190)); y += 44
    im.save(path)


def end_card(path, cfg, stills):
    im = Image.new("RGB", (W, H), (10, 12, 16))
    if stills:
        bg = Image.open(stills[0]).convert("RGB").resize((W, int(W * 16 / 9)))
        bg = bg.crop((0, (bg.height - H) // 2, W, (bg.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(40))
        im = Image.blend(bg, im, 0.75)
    d = ImageDraw.Draw(im)
    f = font(F_BOLD, 76)
    t = "Which one would you have failed?"
    d.text(((W - d.textlength(t, font=f)) / 2, 150), t, font=f, fill=(255, 255, 255))
    f2 = font(F_MED, 38)
    t2 = "Tell us in the comments. Watch the next one:"
    d.text(((W - d.textlength(t2, font=f2)) / 2, 260), t2, font=f2, fill=(255, 255, 255, 220))
    for bx in (300, 1020):                      # where the two end-screen videos go
        d.rounded_rectangle((bx, 400, bx + 600, 738), radius=18, outline=(255, 255, 255, 90), width=3)
    im.save(path)


def thumbnail(path, cfg, stills):
    im = Image.new("RGB", (1280, 720), (10, 12, 16))
    n = len(stills[:3]); cw = 1280 // n
    for i, s in enumerate(stills[:3]):
        fr = Image.open(s).convert("RGB")
        sc = 720 / fr.height
        fr = fr.resize((int(fr.width * sc), 720))
        x0 = (fr.width - cw) // 2
        im.paste(fr.crop((x0, 0, x0 + cw, 720)), (i * cw, 0))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(1, n):
        d.rectangle((i * cw - 3, 0, i * cw + 3, 720), fill=(10, 12, 16, 255))
    d.rectangle((0, 520, 1280, 720), fill=(10, 12, 16, 215))
    f = font(F_BOLD, 92)
    t = cfg["headline"]
    d.text(((1280 - d.textlength(t, font=f)) / 2, 548), t, font=f, fill=(255, 255, 255))
    d.rectangle((560, 670, 720, 678), fill=ACCENT + (255,))
    im.save(path, quality=92)


def run(cmd):
    subprocess.run(cmd, check=True)


def dur(v):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", v]).decode())


def main(cfg_path):
    cfg = json.load(open(cfg_path))
    os.chdir(ROOT)
    tmp = tempfile.mkdtemp()
    eps = cfg["episodes"]; total = len(eps)
    parts, stills, chapters, t = [], [], [], 0.0
    for i, ep in enumerate(eps, 1):
        still = os.path.join(tmp, f"s{i}.png")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", ep["video"], "-frames:v", "1", still])
        stills.append(still)
        ov = os.path.join(tmp, f"o{i}.png"); side_panels(ov, i, total, ep["title"])
        seg = os.path.join(tmp, f"p{i}.mp4")
        fg_w = int(H * 9 / 16) // 2 * 2
        vf = (f"[0:v]split[a][b];[a]scale={W}:-2,crop={W}:{H},boxblur=40:2,eq=brightness=-0.12:saturation=0.8[bg];"
              f"[b]scale={fg_w}:{H}[fg];[bg][fg]overlay=(W-w)/2:0[v1];[v1][1:v]overlay=0:0,fps={FPS},format=yuv420p[v]")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", ep["video"], "-loop", "1", "-i", ov,
             "-filter_complex", vf, "-map", "[v]", "-map", "0:a", "-shortest",
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-ac", "2",
             "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-c:a", "aac", "-b:a", "192k", seg])
        chapters.append((t, ep.get("short", ep["title"]))); t += dur(seg); parts.append(seg)
    ec = os.path.join(tmp, "end.png"); end_card(ec, cfg, stills)
    endv = os.path.join(tmp, "end.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(END), "-i", ec,
         "-f", "lavfi", "-t", str(END), "-i", "anullsrc=r=48000:cl=stereo",
         "-vf", f"fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.5", "-c:v", "libx264", "-preset", "medium",
         "-crf", "22", "-c:a", "aac", "-b:a", "192k", "-shortest", endv])
    parts.append(endv); chapters.append((t, "Which one would you have failed?"))
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
         "-movflags", "+faststart", cfg["out"]])
    thumbnail(cfg["thumb"], cfg, stills)
    with open(cfg["out"].rsplit(".", 1)[0] + ".chapters.txt", "w") as f:
        for s, name in chapters:
            f.write(f"{int(s // 60)}:{int(s % 60):02d} {name}\n")
    print("wrote", cfg["out"], f"{dur(cfg['out']):.1f} s", cfg["thumb"])


if __name__ == "__main__":
    main(sys.argv[1])
