"""Headless real-time 3D renderer (OpenGL 3.3 via EGL, runs on CPU Mesa or any GPU).
Forward shading, moonlight shadow map, point/spot lights, height fog, animated water,
procedural night sky, bloom, depth of field, ACES grade, grain. Draw lists are rebuilt per frame."""
import numpy as np, moderngl
from .mathx import gl, perspective, look_at, ortho, norm

MAXL = 16
COMMON = """
uniform vec3 camPos; uniform vec3 sunDir; uniform vec3 sunCol; uniform vec3 skyAmb; uniform vec3 groundAmb;
uniform int nL; uniform vec4 lPos[16]; uniform vec4 lCol[16]; uniform vec4 lSpot[16];
uniform vec3 fogCol; uniform float fogDens; uniform float waterY; uniform int camUnder; uniform vec3 uwCol; uniform float uwDens;
uniform float time;
vec3 skyEnv(vec3 d){ float y=clamp(d.y,-1.,1.); vec3 hi=vec3(.010,.022,.055), lo=vec3(.07,.085,.13);
  vec3 c=mix(lo,hi,pow(max(y,0.),.45)); c+=vec3(.30,.16,.07)*exp(-max(y,0.)*9.)*.55; return c; }
vec3 applyFog(vec3 col, vec3 p){ float d=length(p-camPos);
  vec3 c=mix(col, fogCol, 1.-exp(-d*fogDens));
  if(camUnder==1){ c=mix(c, uwCol, 1.-exp(-d*uwDens)); }
  else if(p.y<waterY){ float depth=waterY-p.y; c=mix(c, uwCol, 1.-exp(-depth*1.1)); }
  return c; }
vec3 lights(vec3 p, vec3 n, vec3 v, vec3 base, float rough, float wrap, float shadow){
  float shin=clamp(2./max(pow(rough,4.),1e-4)-2.,2.,2048.);
  float specK=(1.-rough)*(1.-rough);
  vec3 l=normalize(-sunDir); vec3 h=normalize(l+v);
  float nd=max((dot(n,l)+wrap)/(1.+wrap),0.);
  vec3 c=base*sunCol*nd*shadow + sunCol*specK*pow(max(dot(n,h),0.),shin)*shadow*nd;
  float hem=dot(n,vec3(0,1,0))*.5+.5; c+=base*mix(groundAmb,skyAmb,hem);
  for(int i=0;i<16;i++){ if(i>=nL) break;
    vec3 L=lPos[i].xyz-p; float d=length(L); L/=d; float rad=lPos[i].w;
    float att=1./(1.+d*d/(rad*rad)); att*=clamp(1.-pow(d/(rad*4.),4.),0.,1.);
    if(lSpot[i].w>-1.5){ float cs=dot(-L,normalize(lSpot[i].xyz)); att*=smoothstep(lSpot[i].w,lSpot[i].w+.12,cs); }
    float ndl=max((dot(n,L)+wrap)/(1.+wrap),0.); vec3 hh=normalize(L+v);
    c+=(base*ndl + specK*pow(max(dot(n,hh),0.),shin)*ndl)*lCol[i].rgb*att; }
  float ndv=clamp(dot(n,v),0.,1.); float F=.04+.96*pow(1.-ndv,5.);
  c+=skyEnv(reflect(-v,n))*F*(1.-rough)*1.6;
  return c; }
"""

VS = """#version 330
uniform mat4 M; uniform mat4 VP; uniform mat4 LVP;
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in vec4 i_off; in vec4 i_col;
out vec3 wp; out vec3 wn; out vec2 uv; out vec4 lp; out vec4 ic; out float vdepth;
uniform mat4 V;
void main(){ vec4 w=M*vec4(in_pos*i_off.w,1.); w.xyz+=i_off.xyz; wp=w.xyz;
  wn=normalize(mat3(M)*in_nrm); uv=in_uv; ic=i_col; lp=LVP*w; vec4 vv=V*w; vdepth=-vv.z;
  gl_Position=VP*w; }"""

FS = """#version 330
""" + COMMON + """
uniform vec3 base; uniform float rough; uniform vec3 emis; uniform float alpha; uniform float wrap;
uniform sampler2D tex; uniform int useTex; uniform sampler2DShadow shadowMap; uniform int unlit;
in vec3 wp; in vec3 wn; in vec2 uv; in vec4 lp; in vec4 ic; in float vdepth;
layout(location=0) out vec4 o; layout(location=1) out vec4 od;
float shadowF(){ vec3 s=lp.xyz/lp.w*.5+.5; if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.;
  float sum=0.; vec2 tx=1./vec2(textureSize(shadowMap,0));
  for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) sum+=texture(shadowMap, vec3(s.xy+vec2(x,y)*tx*1.5, s.z-.0015));
  return sum/9.; }
void main(){ vec3 n=normalize(wn); if(!gl_FrontFacing) n=-n; vec3 v=normalize(camPos-wp);
  vec3 b=base*ic.rgb; float a=alpha*ic.a; vec3 e=emis;
  if(useTex==1){ vec4 t=texture(tex,uv); b*=t.rgb; a*=t.a; e*=t.rgb; }
  vec3 c = unlit==1 ? b : lights(wp,n,v,b,rough,wrap,shadowF());
  c+=e;
  if(wp.y<waterY && camUnder==0){ float k=clamp((waterY-wp.y)*.5,0.,1.); c*=mix(vec3(1),vec3(.35,.75,.8),k); }
  c=applyFog(c,wp);
  o=vec4(c,a); od=vec4(vdepth,0,0,a); }"""

SHADOW_VS = """#version 330
uniform mat4 M; uniform mat4 LVP; in vec3 in_pos; in vec4 i_off;
void main(){ vec4 w=M*vec4(in_pos*i_off.w,1.); w.xyz+=i_off.xyz; gl_Position=LVP*w; }"""
SHADOW_FS = """#version 330
void main(){}"""

WATER_VS = """#version 330
uniform mat4 VP; uniform mat4 V; uniform float time; uniform float waterY; uniform vec4 rip[6]; uniform float amp;
in vec3 in_pos; out vec3 wp; out float vdepth;
float H(vec2 p){ float h=0.;
  h+=sin(dot(p,vec2(.35,.12))*1.+time*1.1)*.10; h+=sin(dot(p,vec2(-.2,.41))*1.3+time*1.4)*.07;
  h+=sin(dot(p,vec2(.7,-.5))*1.9+time*2.1)*.035;
  for(int i=0;i<6;i++){ float t=time-rip[i].z; if(t<0.||rip[i].w<=0.) continue; float d=length(p-rip[i].xy);
    float front=t*4.; h+=rip[i].w*sin((d-front)*3.)*exp(-abs(d-front)*.8)*exp(-t*.6)/(1.+d*.3); }
  return h*amp; }
void main(){ vec3 p=in_pos; p.y=waterY+H(p.xz); wp=p; vec4 vv=V*vec4(p,1.); vdepth=-vv.z; gl_Position=VP*vec4(p,1.); }"""

WATER_FS = """#version 330
""" + COMMON + """
uniform vec4 rip[6]; uniform float amp; uniform vec3 deep; uniform float wAlpha;
in vec3 wp; in float vdepth; layout(location=0) out vec4 o; layout(location=1) out vec4 od;
float Hf(vec2 p){ float h=0.;
  h+=sin(dot(p,vec2(.35,.12))*1.+time*1.1)*.10; h+=sin(dot(p,vec2(-.2,.41))*1.3+time*1.4)*.07;
  h+=sin(dot(p,vec2(.7,-.5))*1.9+time*2.1)*.035; h+=sin(dot(p,vec2(1.7,1.1))*2.3+time*3.)*.018;
  h+=sin(dot(p,vec2(-2.9,1.6))*2.1+time*3.7)*.010; h+=sin(dot(p,vec2(4.1,-3.3))*1.7+time*5.)*.006;
  h+=sin(dot(p,vec2(-6.3,-5.1))*1.3+time*6.)*.004;
  for(int i=0;i<6;i++){ float t=time-rip[i].z; if(t<0.||rip[i].w<=0.) continue; float d=length(p-rip[i].xy);
    float front=t*4.; h+=rip[i].w*sin((d-front)*3.)*exp(-abs(d-front)*.8)*exp(-t*.6)/(1.+d*.3); }
  return h*amp; }
uniform mat4 holeInv; uniform int holeOn;
void main(){ if(holeOn==1){ vec3 hp=(holeInv*vec4(wp,1.)).xyz; if(abs(hp.x)<.84 && hp.z>-1.58 && hp.z<.92) discard; }
  vec2 e=vec2(.03,0.); float h0=Hf(wp.xz);
  vec3 n=normalize(vec3(h0-Hf(wp.xz+e.xy), e.x, h0-Hf(wp.xz+e.yx)));
  vec3 v=normalize(camPos-wp);
  if(camUnder==1){ n=-n; float ndv=clamp(dot(n,v),0.,1.); vec3 c=mix(uwCol*2.2, vec3(.25,.45,.5), pow(ndv,2.)*.8);
     c=applyFog(c,wp); o=vec4(c,.92); od=vec4(vdepth,0,0,1.); return; }
  float ndv=clamp(dot(n,v),0.,1.); float F=.02+.98*pow(1.-ndv,5.);
  vec3 refl=skyEnv(reflect(-v,n));
  vec3 c=mix(deep, refl, F);
  vec3 l=normalize(-sunDir); vec3 h=normalize(l+v); c+=sunCol*pow(max(dot(n,h),0.),900.)*6.;
  for(int i=0;i<16;i++){ if(i>=nL) break; vec3 L=lPos[i].xyz-wp; float d=length(L); L/=d;
    vec3 hh=normalize(L+v); float att=1./(1.+d*d/(lPos[i].w*lPos[i].w*4.));
    if(lSpot[i].w>-1.5){ float cs=dot(-L,normalize(lSpot[i].xyz)); att*=smoothstep(lSpot[i].w,lSpot[i].w+.12,cs); }
    c+=lCol[i].rgb*pow(max(dot(n,hh),0.),400.)*att*1.1+deep*lCol[i].rgb*att*.6; }
  float foam=0.; for(int i=0;i<6;i++){ float t=time-rip[i].z; if(t<0.||rip[i].w<=0.) continue; float d=length(wp.xz-rip[i].xy);
     foam+=smoothstep(.5,0.,abs(d-t*4.))*exp(-t*.9)*rip[i].w; foam+=smoothstep(3.,.0,d)*exp(-t*.5)*rip[i].w*.6; }
  c+=vec3(.55,.62,.66)*clamp(foam,0.,1.)*.7;
  c=applyFog(c,wp);
  o=vec4(c, mix(wAlpha,1.,F)); od=vec4(vdepth,0,0,1.); }"""

SKY_VS = """#version 330
in vec2 in_p; out vec2 q; void main(){ q=in_p; gl_Position=vec4(in_p,.9999,1.); }"""
SKY_FS = """#version 330
""" + COMMON + """
uniform mat4 invVP; uniform vec3 moonDir; uniform float stars; in vec2 q;
layout(location=0) out vec4 o; layout(location=1) out vec4 od;
float hash(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
void main(){ vec4 a=invVP*vec4(q,1.,1.); vec4 b=invVP*vec4(q,-1.,1.); vec3 d=normalize(a.xyz/a.w-b.xyz/b.w);
  if(camUnder==1){ o=vec4(uwCol*.6,1); od=vec4(1e4,0,0,1); return; }
  vec3 c=skyEnv(d);
  float md=dot(d,normalize(moonDir)); c+=vec3(1.,.96,.85)*smoothstep(.9994,.9997,md)*3.; c+=vec3(.5,.55,.7)*pow(max(md,0.),300.)*.5+vec3(.2,.25,.35)*pow(max(md,0.),12.)*.12;
  vec3 g=floor(d*420.); float s=hash(g); if(s>.9965 && d.y>.05) c+=vec3(.8,.85,1.)*(s-.9965)*280.*stars*smoothstep(.05,.3,d.y);
  c=mix(c,fogCol,exp(-max(d.y,0.)*14.)*.7);
  o=vec4(c,1.); od=vec4(1e4,0,0,1); }"""

QUAD_VS = """#version 330
in vec2 in_p; out vec2 uv; void main(){ uv=in_p*.5+.5; gl_Position=vec4(in_p,0,1); }"""
BRIGHT_FS = """#version 330
uniform sampler2D src; uniform float thr; in vec2 uv; out vec4 o;
void main(){ vec3 c=texture(src,uv).rgb; float l=max(c.r,max(c.g,c.b)); o=vec4(c*max(l-thr,0.)/max(l,1e-4),1); }"""
BLUR_FS = """#version 330
uniform sampler2D src; uniform vec2 dir; in vec2 uv; out vec4 o;
void main(){ vec2 px=dir/vec2(textureSize(src,0)); vec3 c=texture(src,uv).rgb*.227;
  c+=(texture(src,uv+px*1.385).rgb+texture(src,uv-px*1.385).rgb)*.316;
  c+=(texture(src,uv+px*3.231).rgb+texture(src,uv-px*3.231).rgb)*.070; o=vec4(c,1); }"""
DOF_FS = """#version 330
uniform sampler2D col; uniform sampler2D dep; uniform float focus; uniform float aper; uniform float maxR; in vec2 uv; out vec4 o;
float coc(float z){ return clamp(aper*abs(z-focus)/max(z,.05), 0., maxR); }
void main(){ vec2 px=1./vec2(textureSize(col,0)); float z=texture(dep,uv).r; float c0=coc(z);
  vec3 acc=texture(col,uv).rgb; float w=1.;
  for(int i=1;i<40;i++){ float a=float(i)*2.39996; float r=sqrt(float(i)/40.)*maxR; vec2 off=vec2(cos(a),sin(a))*r;
    vec2 s=uv+off*px; float zs=texture(dep,s).r; float cs=coc(zs); float rr=min(cs, zs>z? c0: cs);
    float wt=smoothstep(r-1.,r+.5,rr); acc+=texture(col,s).rgb*wt; w+=wt; }
  o=vec4(acc/w, c0); }"""
FINAL_FS = """#version 330
uniform sampler2D sharp; uniform sampler2D blur; uniform sampler2D bloom1; uniform sampler2D bloom2; uniform sampler2D bloom3; uniform sampler2D dep;
uniform float focus; uniform float aper; uniform float maxR; uniform float expo; uniform float bloomK; uniform vec3 lift; uniform vec3 gain; uniform float sat;
uniform float vig; uniform float grain; uniform float seed; uniform float ca; uniform float fade; uniform float contrast; in vec2 uv; out vec4 o;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
float hash(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453); }
void main(){ vec2 d=uv-.5; float z=texture(dep,uv).r; float c0=clamp(aper*abs(z-focus)/max(z,.05),0.,maxR);
  vec3 s; if(ca>0.){ s.r=texture(sharp,uv+d*ca).r; s.g=texture(sharp,uv).g; s.b=texture(sharp,uv-d*ca).b; } else s=texture(sharp,uv).rgb;
  vec4 bl=texture(blur,uv); float m=smoothstep(.6,2.2,max(c0,bl.a*.9)); vec3 c=mix(s,bl.rgb,m);
  c+=(texture(bloom1,uv).rgb*.5+texture(bloom2,uv).rgb*.35+texture(bloom3,uv).rgb*.45)*bloomK;
  c*=expo; c=aces(c);
  c=pow(c,vec3(1./1.05)); c=(c-.5)*contrast+.5;
  float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,sat); c=c*gain+lift*(1.-c);
  c*=1.-vig*pow(length(d*vec2(1.,.82))*1.35,2.4);
  c+=(hash(uv*1000.)-.5)*grain; c*=fade;
  o=vec4(clamp(c,0.,1.),1); }"""


class Mat:
    def __init__(self, base=(.8, .8, .8), rough=.6, emis=(0, 0, 0), alpha=1.0, wrap=.25, tex=None, unlit=False, shadow=True):
        self.base, self.rough, self.emis, self.alpha, self.wrap, self.tex, self.unlit, self.shadow = base, rough, emis, alpha, wrap, tex, unlit, shadow
    def but(self, **k):
        m = Mat(**self.__dict__); m.__dict__.update(k); return m



def make_context():
    """Headless GL context: EGL on Linux (servers, Actions, sandbox); the OS default on Windows and macOS."""
    import platform
    if platform.system() == 'Linux':
        try:
            return moderngl.create_standalone_context(backend='egl')
        except Exception:
            pass
    return moderngl.create_standalone_context()

class Renderer:
    def __init__(self, W=1080, H=1920, msaa=4, shadow_res=2048):
        self.W, self.H = W, H
        self.ctx = make_context()
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.sprog = ctx.program(vertex_shader=SHADOW_VS, fragment_shader=SHADOW_FS)
        self.wprog = ctx.program(vertex_shader=WATER_VS, fragment_shader=WATER_FS)
        self.skyprog = ctx.program(vertex_shader=SKY_VS, fragment_shader=SKY_FS)
        self.bright = ctx.program(vertex_shader=QUAD_VS, fragment_shader=BRIGHT_FS)
        self.blur = ctx.program(vertex_shader=QUAD_VS, fragment_shader=BLUR_FS)
        self.dofp = ctx.program(vertex_shader=QUAD_VS, fragment_shader=DOF_FS)
        self.final = ctx.program(vertex_shader=QUAD_VS, fragment_shader=FINAL_FS)
        quad = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4').tobytes())
        self.qvao = {p: ctx.vertex_array(p, [(quad, '2f', 'in_p')]) for p in (self.skyprog, self.bright, self.blur, self.dofp, self.final)}
        # main MSAA target (HDR color + view depth) and resolve target
        self.msc = ctx.renderbuffer((W, H), 4, samples=msaa, dtype='f2')
        self.msd = ctx.renderbuffer((W, H), 4, samples=msaa, dtype='f4')
        self.msz = ctx.depth_renderbuffer((W, H), samples=msaa)
        self.msfbo = ctx.framebuffer([self.msc, self.msd], self.msz)
        self.rc = ctx.texture((W, H), 4, dtype='f2'); self.rd = ctx.texture((W, H), 4, dtype='f4')
        for t in (self.rc, self.rd): t.repeat_x = t.repeat_y = False
        self.rfbo_c = ctx.framebuffer([self.rc]); self.rfbo_d = ctx.framebuffer([self.rd])
        self.msfbo_c = ctx.framebuffer([self.msc]); self.msfbo_d = ctx.framebuffer([self.msd])
        # shadow
        self.smap = ctx.depth_texture((shadow_res, shadow_res)); self.smap.compare_func = '<='
        self.smap.repeat_x = self.smap.repeat_y = False
        self.sfbo = ctx.framebuffer(depth_attachment=self.smap)
        # post chain
        hw, hh = W // 2, H // 2
        def tex(w, h): t = ctx.texture((w, h), 4, dtype='f2'); t.repeat_x = t.repeat_y = False; return t, ctx.framebuffer([t])
        self.dof_t, self.dof_f = tex(hw, hh)
        self.bl = [tex(W // s, H // s) for s in (2, 4, 8, 16)]
        self.bl2 = [tex(W // s, H // s) for s in (2, 4, 8, 16)]
        self.out = ctx.texture((W, H), 3); self.outf = ctx.framebuffer([self.out])
        self.white = ctx.texture((1, 1), 4, np.array([255, 255, 255, 255], 'u1').tobytes())
        self.one_inst = ctx.buffer(np.array([0, 0, 0, 1, 1, 1, 1, 1], 'f4').tobytes())
        self.cache = {}; self.texcache = {}
        self.water = None

    # ---------- resources
    def mesh(self, key, builder):
        if key not in self.cache:
            data = builder()
            vbo = self.ctx.buffer(data.tobytes())
            self.cache[key] = (vbo, len(data))
        return key

    def texture(self, key, rgba):
        if key not in self.texcache:
            h, w = rgba.shape[:2]
            t = self.ctx.texture((w, h), 4, np.ascontiguousarray(rgba[::-1]).tobytes())
            t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8
            self.texcache[key] = t
        return self.texcache[key]

    def _vao(self, prog, key, inst):
        vbo, n = self.cache[key]
        if prog is self.sprog:
            fmt = [(vbo, '3f 3x4 2x4', 'in_pos'), (inst, '4f 4x4/i', 'i_off')]
        else:
            fmt = [(vbo, '3f 3f 2f', 'in_pos', 'in_nrm', 'in_uv'), (inst, '4f 4f/i', 'i_off', 'i_col')]
        return self.ctx.vertex_array(prog, fmt), n

    # ---------- frame
    def render(self, scene):
        """scene: dict with cam, items[(meshkey, M, Mat, inst|None)], lights, env, water, post."""
        ctx = self.ctx
        cam = scene['cam']; env = scene['env']; post = scene['post']
        V = look_at(cam['eye'], cam['target'], roll=cam.get('roll', 0.0))
        P = perspective(cam['fov'], self.W / self.H, cam.get('near', .05), cam.get('far', 600))
        VP = P @ V
        sun = norm(np.asarray(env['sunDir'], float))
        c = np.asarray(cam['target'], float) if 'shadowCenter' not in env else np.asarray(env['shadowCenter'], float)
        sr = env.get('shadowRadius', 18)
        LV = look_at(c - sun * 60, c, up=(0, 0, 1) if abs(sun[1]) > .99 else (0, 1, 0))
        LVP = ortho(-sr, sr, -sr, sr, 1, 140) @ LV
        under = int(cam['eye'][1] < env.get('waterY', -1e9) + scene.get('_wh', 0))
        items = scene['items']
        insts = []
        # shadow pass
        self.sfbo.use(); self.sfbo.clear(depth=1.0); ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
        self.sprog['LVP'].write(gl(LVP))
        for it in items:
            key, M, mat = it[0], it[1], it[2]
            if not mat.shadow or mat.alpha < .5: continue
            inst = self._inst(it); vao, n = self._vao(self.sprog, key, inst)
            self.sprog['M'].write(gl(M)); vao.render(instances=inst.size // 32); vao.release(); insts.append(inst)
        # main pass
        self.msfbo.use(); ctx.viewport = (0, 0, self.W, self.H)
        self.msfbo.clear(0, 0, 0, 1, depth=1.0)
        lp = np.zeros((MAXL, 4), 'f4'); lc = np.zeros((MAXL, 4), 'f4'); ls = np.full((MAXL, 4), -2.0, 'f4')
        L = scene.get('lights', [])[:MAXL]
        for i, l in enumerate(L):
            lp[i] = (*l['pos'], l.get('radius', 4)); lc[i] = (*l['col'], 1)
            if 'dir' in l: ls[i] = (*norm(np.asarray(l['dir'], float)), np.cos(np.radians(l.get('cone', 30))))
        common = dict(camPos=tuple(cam['eye']), sunDir=tuple(sun), sunCol=tuple(env['sunCol']), skyAmb=tuple(env['skyAmb']),
                      groundAmb=tuple(env['groundAmb']), nL=len(L), fogCol=tuple(env['fogCol']), fogDens=env['fogDens'],
                      waterY=env.get('waterY', -1e9), camUnder=under, uwCol=tuple(env.get('uwCol', (.0, .05, .06))),
                      uwDens=env.get('uwDens', .12), time=scene['time'])
        for p in (self.prog, self.wprog, self.skyprog):
            for k, v in common.items():
                if k in p: p[k].value = v
            for nm, arr in (('lPos', lp), ('lCol', lc), ('lSpot', ls)):
                if nm in p: p[nm].write(arr.tobytes())
        # sky
        ctx.disable(moderngl.DEPTH_TEST)
        self.skyprog['invVP'].write(gl(np.linalg.inv(VP)))
        self.skyprog['moonDir'].value = tuple(norm(np.asarray(env.get('moonDir', -sun), float)))
        self.skyprog['stars'].value = env.get('stars', 1.0)
        self.qvao[self.skyprog].render()
        ctx.enable(moderngl.DEPTH_TEST)
        pr = self.prog
        pr['VP'].write(gl(VP)); pr['V'].write(gl(V)); pr['LVP'].write(gl(LVP))
        self.smap.use(1); pr['shadowMap'].value = 1; pr['tex'].value = 0
        opaque = [it for it in items if it[2].alpha >= .999]
        trans = [it for it in items if it[2].alpha < .999]
        eye = np.asarray(cam['eye'], float)
        trans.sort(key=lambda it: -np.linalg.norm(it[1][:3, 3] - eye) - it[4] if len(it) > 4 else -np.linalg.norm(it[1][:3, 3] - eye))
        def draw(it):
            key, M, mat = it[0], it[1], it[2]
            inst = self._inst(it); insts.append(inst)
            vao, n = self._vao(pr, key, inst)
            pr['M'].write(gl(M)); pr['base'].value = tuple(mat.base); pr['rough'].value = mat.rough
            pr['emis'].value = tuple(mat.emis); pr['alpha'].value = mat.alpha; pr['wrap'].value = mat.wrap
            pr['unlit'].value = int(mat.unlit)
            if mat.tex is not None: mat.tex.use(0); pr['useTex'].value = 1
            else: self.white.use(0); pr['useTex'].value = 0
            vao.render(instances=inst.size // 32); vao.release()
        for it in opaque: draw(it)
        # water
        w = scene.get('water')
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        if w:
            if self.water is None:
                g = self._water_grid(); self.water = (ctx.buffer(g.tobytes()), len(g))
            wp = self.wprog; wp['VP'].write(gl(VP)); wp['V'].write(gl(V))
            rip = np.zeros((6, 4), 'f4')
            for i, r in enumerate(w.get('ripples', [])[:6]): rip[i] = r
            wp['rip'].write(rip.tobytes()); wp['amp'].value = w.get('amp', 1.0)
            wp['deep'].value = tuple(w.get('deep', (.004, .02, .03))); wp['wAlpha'].value = w.get('alpha', .82)
            if 'hole' in w and w['hole'] is not None:
                wp['holeInv'].write(gl(np.linalg.inv(w['hole']))); wp['holeOn'].value = 1
            else: wp['holeOn'].value = 0
            off = np.asarray(w.get('center', (0, 0)), float)
            vbo = ctx.buffer((np.frombuffer(self.water[0].read(), 'f4').reshape(-1, 3) + np.array([off[0], 0, off[1]], 'f4')).tobytes())
            ctx.disable(moderngl.CULL_FACE)
            vao = ctx.vertex_array(wp, [(vbo, '3f', 'in_pos')]); vao.render(); vao.release(); vbo.release()
        ctx.depth_mask = False
        for it in trans: draw(it)
        ctx.depth_mask = True; ctx.disable(moderngl.BLEND)
        for b in insts:
            if b is not self.one_inst: b.release()
        # resolve
        ctx.copy_framebuffer(self.rfbo_c, self.msfbo_c); ctx.copy_framebuffer(self.rfbo_d, self.msfbo_d)
        ctx.disable(moderngl.DEPTH_TEST)
        # bloom
        self.rc.use(0); self.bright['src'].value = 0; self.bright['thr'].value = post.get('bloomThr', 1.0)
        self.bl[0][1].use(); ctx.viewport = (0, 0, *self.bl[0][0].size); self.qvao[self.bright].render()
        for i in range(4):
            if i > 0:
                self.bl[i - 1][0].use(0); self.blur['src'].value = 0; self.blur['dir'].value = (0, 0)
                self.bl[i][1].use(); ctx.viewport = (0, 0, *self.bl[i][0].size); self.qvao[self.blur].render()
            for d in ((1, 0), (0, 1)):
                src, dst = (self.bl[i], self.bl2[i]) if d == (1, 0) else (self.bl2[i], self.bl[i])
                src[0].use(0); self.blur['dir'].value = d; dst[1].use(); ctx.viewport = (0, 0, *dst[0].size); self.qvao[self.blur].render()
        # dof (half res)
        focus = cam.get('focus', 5.0); aper = cam.get('aperture', 0.0); maxR = post.get('dofMax', 9.0)
        self.rc.use(0); self.rd.use(1); self.dofp['col'].value = 0; self.dofp['dep'].value = 1
        self.dofp['focus'].value = focus; self.dofp['aper'].value = aper * self.H / 1920 * 0.5; self.dofp['maxR'].value = maxR
        self.dof_f.use(); ctx.viewport = (0, 0, *self.dof_t.size)
        if aper > 0: self.qvao[self.dofp].render()
        # final
        f = self.final; self.outf.use(); ctx.viewport = (0, 0, self.W, self.H)
        self.rc.use(0); self.dof_t.use(1); self.bl[1][0].use(2); self.bl[2][0].use(3); self.bl[3][0].use(4); self.rd.use(5)
        for k, v in dict(sharp=0, blur=1, bloom1=2, bloom2=3, bloom3=4, dep=5).items(): f[k].value = v
        f['focus'].value = focus; f['aper'].value = aper; f['maxR'].value = maxR * 2 if aper > 0 else 0.0
        if aper <= 0: f['aper'].value = 0.0
        for k, dv in dict(expo=1.0, bloomK=.8, sat=1.0, vig=.35, grain=.035, ca=.0015, fade=1.0, contrast=1.05).items():
            f[k].value = post.get(k, dv)
        f['lift'].value = tuple(post.get('lift', (0, 0, 0))); f['gain'].value = tuple(post.get('gain', (1, 1, 1)))
        f['seed'].value = scene['time'] * 13.7 % 100
        self.qvao[self.final].render()
        img = np.frombuffer(self.outf.read(components=3), 'u1').reshape(self.H, self.W, 3)[::-1]
        return img

    def _inst(self, it):
        if len(it) > 3 and it[3] is not None:
            return self.ctx.buffer(np.ascontiguousarray(it[3], 'f4').tobytes())
        return self.one_inst

    def _water_grid(self):
        # radial-ish grid: dense near origin, sparse far
        xs = np.concatenate([-np.geomspace(400, 1, 40), np.linspace(-1, 1, 30)[1:-1], np.geomspace(1, 400, 40)])
        xs = np.unique(np.round(np.concatenate([xs, np.linspace(-14, 14, 150)]), 3))
        X, Z = np.meshgrid(xs, xs)
        P = np.stack([X, np.zeros_like(X), Z], -1).reshape(-1, 3)
        from .geo import grid_faces
        tr = grid_faces(len(xs) - 1, len(xs) - 1)
        return P[tr].reshape(-1, 3).astype('f4')
