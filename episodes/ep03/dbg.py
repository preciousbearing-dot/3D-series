import sys; sys.argv=['x','d']
exec(open('look.py').read().split("if __name__")[0])
import numpy as np
e,g=(6, 9, 12), (0, 0, 0)
for name,mod in [('nofog',dict(fogDens=0.0)),('noshadow',dict(fogDens=0.0, shadowRadius=0.01)),('base',{})]:
    sc=scene(e,g,torch=False); sc['env'].update(mod)
    if name=='noshadow':
        for it in sc['items']: pass
    im=R.render(sc); print(name, im.mean(), np.percentile(im,99))
    Image.fromarray(im).save(f'/tmp/d_{name}.png')
