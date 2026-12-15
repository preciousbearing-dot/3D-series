import sys; sys.argv=['x']; exec(open('look.py').read().split("if __name__")[0])
R = Renderer(540, 960); md.register(R); md.register_tapers(R)
world = static_world()
cam=dict(eye=(2.0, 1.4, 1.5), target=(-1.5, 1.6, -6.5), fov=50, aperture=0, focus=5)
outs=[]
for nm,p,e,it in [('base',POST,ENV,world),('norays',dict(POST,rays=0),ENV,world),('noAO',dict(POST,rays=0,ao=0),ENV,world),
                  ('outside',POST,ENV,md.tower_items()+md.skyline())]:
    outs.append(Image.fromarray(R.render(dict(cam=cam if nm!='outside' else dict(eye=(0,1.4,-8),target=(0,-20,-300),fov=60,aperture=0,focus=5),items=it,lights=lights(),env=e,post=p,time=1.0))))
s=Image.new('RGB',(540*4,960))
for i,o in enumerate(outs): s.paste(o,(540*i,0))
s.resize((1080,480)).save('dbg.png')
