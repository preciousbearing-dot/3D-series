"""python3 fsheet.py final.mp4 out.png t1 t2 ...: contact sheet straight from the final file."""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]; ims = []
for t in ts:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '360x640', '-'], capture_output=True).stdout
    im = Image.frombytes('RGB', (360, 640), raw); ImageDraw.Draw(im).text((8, 8), f'{t:.2f}', fill=(255, 255, 0)); ims.append(im)
cols = min(8, len(ims)); rows = (len(ims) + cols - 1) // cols
s = Image.new('RGB', (360 * cols, 640 * rows))
for i, im in enumerate(ims): s.paste(im, (360 * (i % cols), 640 * (i // cols)))
s.save(out)
