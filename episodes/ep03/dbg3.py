exec(open('look.py').read().split("if __name__")[0])
import numpy as np
e,g=(6, 9, 12), (0, 0, 0)
base=scene(e,g,torch=False); base['env']['fogDens']=0
lv=[it for it in base['items'] if it[0].startswith('leaves')]
other=[it for it in base['items'] if it[0]=='terrain']
for name,items in [('1leaf',other+lv[:1]),('5leaf',other+lv[:5]),('leaf_noat',other+[(k,m,mt.but(atest=0.0)) for k,m,mt in lv[:5]])]:
    sc=dict(base); sc['items']=items; im=R.render(sc); print(name, round(im.mean(),2))
print(lv[0][1])
