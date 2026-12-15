import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys; sys.path.insert(0,ROOT); sys.path.insert(0,os.path.join(ROOT, 'episodes/ep02'))
import numpy as np; from PIL import Image
from engine3d.gl import Renderer
from engine3d.mathx import *
import models as md, anim as A, look
R=Renderer(540,960); md.register(R); md.register_tapers(R)
poses=[('run0',A.run(0),A.run_y(0)),('run25',A.run(.25),A.run_y(.25)),('all4',A.ALL4,A.ALL4_Y),('brace',A.BRACE,A.BRACE_Y),('kneel',A.KNEEL,A.KNEEL_Y),('turtle',A.TURTLE,A.TURTLE_Y),('hug',A.HUG,A.HUG_Y),('alarm',A.ALARM,A.SEAT_Y)]
sel=sys.argv[1:] or [p[0] for p in poses]
ims=[]
for nm,p,y in poses:
    if nm not in sel: continue
    it=[('box',chain(T(0,-.05,0),S(6,.1,6)),md.M['carpet'])]+md.person(A.root(0,y,0,yaw=-.9),p)
    c=dict(eye=(2.6,.9,1.6),target=(0,.5,0),fov=42,aperture=0,focus=2.5)
    ims.append(Image.fromarray(R.render(dict(cam=c,items=it,lights=[],env=dict(look.ENV,sunDir=(-.6,-.5,-.3)),post=look.POST,time=1))).resize((270,480)))
s=Image.new('RGB',(270*len(ims),480))
for i,im in enumerate(ims): s.paste(im,(270*i,0))
s.save(os.path.join(ROOT, 'episodes/ep02/poses.png'))
