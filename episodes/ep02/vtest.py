import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys; sys.path.insert(0,ROOT); sys.path.insert(0,os.path.join(ROOT, 'episodes/ep02'))
import numpy as np
from engine3d.gl import Renderer; from PIL import Image, ImageDraw
import models as md, shots as S
R=Renderer(360,640); md.register(R); md.register_tapers(R); S.init_textures(R)
cases=[]
def add(t, fn, attr, label): cases.append((t,fn,attr,label))
o4=S.cam4
def c4(t):
    if t<14.45: return o4(t)
    u=S.seg(t,14.45,16.4); c=S.cam((5.6-.3*u,.75-.1*u,5.4),(3.2,.5,3.4),fov=50); return S.hand_cam(c,S.q4(t),k=1.1)
add(15.2,c4,'cam4','S4b side')
def c7a(t):
    u=S.smooth(S.seg(t,24.45,28.9)); c=S.cam((S.lerp(.2,-.3,u),S.lerp(1.55,.85,u),S.lerp(3.4,2.5,u)),(-1.7,S.lerp(.6,.35,u),S.lerp(1.3,.95,u)),fov=S.lerp(48,42,u),ap=.1); return S.hand_cam(c,S.q6(t),k=.9)
def c7b(t):
    u=S.smooth(S.seg(t,24.45,28.9)); c=S.cam((S.lerp(-3.9,-3.5,u),S.lerp(1.4,.75,u),S.lerp(2.9,2.3,u)),(-1.7,S.lerp(.6,.35,u),S.lerp(1.3,.95,u)),fov=S.lerp(48,42,u),ap=.1); return S.hand_cam(c,S.q6(t),k=.9)
for t in (24.6,26,28): add(t,c7a,'cam7','S7 A')
for t in (24.6,26,28): add(t,c7b,'cam7','S7 B')
o8=S.cam8
def c8(t):
    if t>=31.1: return o8(t)
    u=S.smooth(S.seg(t,28.9,31.1)); c=S.cam((S.lerp(-4.5,-4.2,u),S.lerp(.62,.5,u),S.lerp(.5,.7,u)),(-1.8,.33,.85),fov=44,ap=.2); return S.hand_cam(c,S.q6(t),k=.9)
add(30,c8,'cam8','S8a back')
o10=S.cam10
def c10(t):
    if t<41.75: return o10(t)
    a=t-41.75; pos=np.array([-.65,-.17*(a*2.2)-.05+S.A.STAND_Y,.3-.28*a*2.2])
    c=S.cam(pos+np.array([.25,1.0,1.9]),pos+np.array([-.05,-.7,-1.6]),fov=52,ap=.1); return S.hand_cam(c,50,k=.3)
for t in (42.0,42.6,43.4): add(t,c10,'cam10','S10b high')
ims=[]
for t,fn,attr,lab in cases:
    old=getattr(S,attr); setattr(S,attr,fn)
    sc,info=S.build(t); im=Image.fromarray(R.render(sc)); setattr(S,attr,old)
    ImageDraw.Draw(im).text((6,6),f'{t} {lab}',fill=(255,255,0)); ims.append(im)
W=6; H=(len(ims)+W-1)//W; o=Image.new('RGB',(360*W,640*H))
for i,im in enumerate(ims): o.paste(im,((i%W)*360,(i//W)*640))
o.save(os.path.join(ROOT, 'episodes/ep02/vt.png'))
