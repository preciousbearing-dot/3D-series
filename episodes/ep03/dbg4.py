exec(open('look.py').read().split("if __name__")[0])
e,g=(6, 9, 12), (0, 0, 0)
base=scene(e,g,torch=False); base['env']['fogDens']=0
T_=[it for it in base['items'] if it[0]=='terrain']
for pre in ('leaves','bush','fern'):
    sc=dict(base); sc['items']=T_+[it for it in base['items'] if it[0].startswith(pre)]; im=R.render(sc); print(pre, round(im.mean(),2))
