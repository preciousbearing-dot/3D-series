import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import time, numpy as np, sys
sys.path.insert(0,ROOT)
from engine3d.gl import Renderer, Mat
from engine3d import geo
from engine3d.mathx import *
from PIL import Image
R=Renderer(1080,1920)
R.mesh('box', lambda: geo.rounded_box(1,.5,2,.2,5))
R.mesh('sph', lambda: geo.sphere(1))
R.mesh('ground', lambda: geo.plane(200,200,4,4))
env=dict(sunDir=(-.3,-.6,-.5), sunCol=(.35,.42,.6), skyAmb=(.05,.07,.12), groundAmb=(.02,.02,.03), fogCol=(.05,.06,.09), fogDens=.012, waterY=0.0, moonDir=(.3,.35,.6))
t0=time.time()
for f in range(10):
    tt=f/30
    items=[('ground', T(0,-3,0), Mat((.1,.1,.1),.9)),
           ('box', chain(T(0,.2,0),Ry(tt)), Mat((.75,.08,.06),.35)),
           ('sph', T(2.5,.8,-2), Mat((1,.9,.6),.3,emis=(4,3,1.5)))]
    sc=dict(time=tt, cam=dict(eye=(4,1.2,7),target=(0,.2,0),fov=40,focus=8,aperture=.25), env=env,
            lights=[dict(pos=(2.5,.8,-2),col=(3,2.2,1.2),radius=3)], water=dict(ripples=[(0,0,0,.3)]), items=items, post={})
    img=R.render(sc)
print('per frame', (time.time()-t0)/10)
Image.fromarray(img).save(os.path.join(WORK, 'bench.png'))
