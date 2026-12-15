"""Ep04 textures (RGBA uint8): alarm clock face, phone screens."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; FS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
def _f(p, s):
    try: return ImageFont.truetype(p, s)
    except Exception: return ImageFont.load_default()

def clock_face(text='3:07', w=520, h=200):
    im = Image.new('RGBA', (w, h), (6, 4, 4, 255)); d = ImageDraw.Draw(im)
    d.text((w * .5, h * .52), '8:88', font=_f(FB, 150), fill=(40, 6, 5, 255), anchor='mm')   # unlit segments
    d.text((w * .5, h * .52), text, font=_f(FB, 150), fill=(255, 40, 30, 255), anchor='mm')
    d.text((w * .9, h * .2), 'AM', font=_f(FS, 36), fill=(255, 40, 30, 255), anchor='mm')
    return np.asarray(im)

def phone_screen(kind='call', w=300, h=620):
    im = Image.new('RGBA', (w, h), (10, 14, 20, 255)); d = ImageDraw.Draw(im)
    if kind == 'call':
        d.text((w / 2, h * .2), 'Calling', font=_f(FS, 34), fill=(200, 210, 230, 255), anchor='mm')
        d.text((w / 2, h * .32), '911', font=_f(FB, 96), fill=(255, 255, 255, 255), anchor='mm')
        d.ellipse([w / 2 - 46, h * .78 - 46, w / 2 + 46, h * .78 + 46], fill=(235, 60, 50, 255))
    elif kind == 'torch':
        d.rounded_rectangle([w * .3, h * .4, w * .7, h * .6], radius=30, fill=(240, 240, 240, 255))
        d.text((w / 2, h * .5), 'ON', font=_f(FB, 44), fill=(20, 20, 20, 255), anchor='mm')
    return np.asarray(im)
