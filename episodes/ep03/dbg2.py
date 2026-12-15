exec(open('look.py').read().split("if __name__")[0])
import numpy as np
e,g=(6, 9, 12), (0, 0, 0)
base=scene(e,g,torch=False); base['env']['fogDens']=0
for name,flt in [('terrain',lambda k:k=='terrain'),('noleaves',lambda k:not k.startswith(('leaves','bush','fern'))),('all',lambda k:True)]:
    sc=dict(base); sc['items']=[it for it in base['items'] if flt(it[0])]
    im=R.render(sc); print(name, round(im.mean(),2))
