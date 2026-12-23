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
uniform float time; uniform vec3 skyHi; uniform vec3 skyLo; uniform vec3 skyGlow; uniform float glowK; uniform float sunGlow;
uniform float envK;
uniform sampler2D envT; uniform sampler2D envB; uniform sampler2D envI; uniform int useHdr; uniform float hdrRot; uniform float hdrK; uniform float hdrBg; uniform float hdrGround;
vec2 eqUV(vec3 d){ d=normalize(d); return vec2(fract(atan(d.z,d.x)/6.2831853+.5+hdrRot), 1.-acos(clamp(d.y,-1.,1.))/3.14159265); }
float gDim(vec3 d){ return mix(hdrGround,1.,smoothstep(-.12,.04,normalize(d).y)); }
vec3 hdrS(vec3 d){ return textureLod(envT, eqUV(d), 0.).rgb*gDim(d); }
vec3 hdrR(vec3 d, float r){ vec2 u=eqUV(d); return mix(textureLod(envT,u,0.).rgb, textureLod(envB,u,0.).rgb, clamp(r*2.2,0.,1.))*gDim(d); }
vec3 skyEnv(vec3 d){ if(useHdr==1) return hdrS(d)*hdrK; float y=clamp(d.y,-1.,1.);
  vec3 c=mix(skyLo,skyHi,pow(max(y,0.),.45)); c+=skyGlow*exp(-max(y,0.)*9.)*glowK;
  c+=skyGlow*pow(max(dot(d,normalize(-sunDir)),0.),6.)*sunGlow; return c; }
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
  if(useHdr==1) c+=base*textureLod(envI,eqUV(n),0.).rgb*hdrK*gDim(n); else { float hem=dot(n,vec3(0,1,0))*.5+.5; c+=base*mix(groundAmb,skyAmb,hem); }
  for(int i=0;i<16;i++){ if(i>=nL) break;
    vec3 L=lPos[i].xyz-p; float d=length(L); L/=d; float rad=lPos[i].w;
    float att=1./(1.+d*d/(rad*rad)); att*=clamp(1.-pow(d/(rad*4.),4.),0.,1.);
    if(lSpot[i].w>-1.5){ float cs=dot(-L,normalize(lSpot[i].xyz)); att*=smoothstep(lSpot[i].w,lSpot[i].w+.12,cs); }
    float ndl=max((dot(n,L)+wrap)/(1.+wrap),0.); vec3 hh=normalize(L+v);
    c+=(base*ndl + specK*pow(max(dot(n,hh),0.),shin)*ndl)*lCol[i].rgb*att; }
  float ndv=clamp(dot(n,v),0.,1.); float F=.04+.96*pow(1.-ndv,5.);
  if(useHdr==1) c+=hdrR(reflect(-v,n),rough)*hdrK*F*(1.-rough*.6)*envK*1.3;
  else c+=min(skyEnv(reflect(-v,n)),vec3(envK>.99?100.:.7))*F*(1.-rough)*(envK>.99?1.:(1.-rough))*1.6*envK;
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
uniform float atest; uniform int pat; uniform vec4 patP; uniform vec3 pat2; uniform mat4 patInv; uniform float dustK; uniform vec3 dustCol;
float h21(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p=p*2.03+vec2(17.1,3.7); a*=.5; } return s; }
vec2 planar(vec3 p, vec3 n){ vec3 an=abs(n); return (an.y>an.x&&an.y>an.z)? p.xz : (an.x>an.z? p.zy : p.xy); }
float farK(vec2 q, vec2 per){ vec2 fw=fwidth(q); return smoothstep(.2,.7,max(fw.x/per.x,fw.y/per.y)); }
float gridLine(vec2 q, vec2 per, float w){ vec2 fw=max(fwidth(q),vec2(.002)); vec2 g=abs(fract(q/per+.5)-.5)*per;
  vec2 a=1.-smoothstep(vec2(w*.5)-fw, vec2(w*.5)+fw, g); float l=max(a.x,a.y);
  float cov=clamp(w/per.x+w/per.y,0.,1.); return mix(l,cov,farK(q,per)); }
in vec3 wp; in vec3 wn; in vec2 uv; in vec4 lp; in vec4 ic; in float vdepth;
layout(location=0) out vec4 o; layout(location=1) out vec4 od;
float shadowF(){ vec3 s=lp.xyz/lp.w*.5+.5; if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.;
  float sum=0.; vec2 tx=1./vec2(textureSize(shadowMap,0));
  for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) sum+=texture(shadowMap, vec3(s.xy+vec2(x,y)*tx*1.5, s.z-.0015));
  return sum/9.; }
uniform int clipOn; uniform float clipY;
uniform int isSkin; uniform float skinRim; uniform float skinRimPow;
void main(){ if(clipOn==1 && wp.y<clipY) discard; vec3 n=normalize(wn); if(!gl_FrontFacing) n=-n; vec3 v=normalize(camPos-wp);
  vec3 b=base*ic.rgb; float a=alpha*ic.a; vec3 e=emis;
  if(pat==12){ vec3 an=abs(n); vec2 q=(an.y>an.x&&an.y>an.z)? wp.xz : (an.x>an.z? wp.zy : wp.xy); b*=texture(tex,q*patP.x).rgb*patP.y; }
  else if(useTex==1){ vec4 t=texture(tex,uv); if(atest>0.){ if(t.a<atest) discard; t.a=1.; } b*=t.rgb; a*=t.a; e*=t.rgb; }
  float r=rough;
  if(pat>0){ vec3 op=(patInv*vec4(wp,1.)).xyz; vec3 on=mat3(patInv)*n; vec2 q=planar(op,on); float S=patP.x, K=patP.y;
    if(pat==1){ // carpet
      float f=fbm(q*S*3.)*.6+vn(q*S*60.)*.4; b*=1.+K*(f-.5)*1.4; b=mix(b,pat2,step(.93,h21(floor(q*S*240.)))*.35*K); }
    else if(pat==2){ // wood
      float g=fbm(vec2(q.x*S*.6,q.y*S*9.))*5.; float ring=fract(g); b=mix(b,pat2,smoothstep(.1,.9,ring)*K); b*=.92+.16*vn(q*S*30.); r=rough*(.85+.3*ring); }
    else if(pat==3){ // concrete / plaster
      float f=fbm(q*S); float st=fbm(q*S*.25+5.); b*=1.-K*(f-.45)-K*.6*smoothstep(.55,.8,st); b*=.97+.06*vn(q*S*80.); }
    else if(pat==10){ // lap siding: horizontal boards in world y, so separate wall pieces line up
      float y=wp.y*S; float f=fract(y); float id=floor(y);
      b*=(.72+.28*smoothstep(0.,.14,f))*(.93+.1*h21(vec2(id,3.)))*(1.-K*(fbm(q*2.)-.5)); }
    else if(pat==11){ // roof shingles: rows along local x, staggered tabs along z
      float y=op.x*S; float id=floor(y); float f=fract(y); float tz=fract(op.z*S*1.4+.5*mod(id,2.));
      b*=(.7+.3*smoothstep(0.,.2,f))*(1.-.35*step(.95,tz))*(.85+.3*h21(vec2(id,floor(op.z*S*1.4+.5*mod(id,2.))))); }
    else if(pat==13){ // city facade: lit windows on a world grid (x+z along the facade, y up)
      vec3 an=abs(n); if(an.y>.7){ b=pat2; } else {
      vec2 q2=vec2((an.x>an.z? wp.z: wp.x)/patP.z, wp.y/patP.w); vec2 cell=floor(q2); vec2 f=fract(q2);
      float seed=h21(floor(patInv[3].xz*.37)); float hh=h21(cell+seed*91.7);
      // occupancy is clustered per floor (whole rows of offices on/off) with a few single windows, like real towers
      float floorOn=step(h21(vec2(cell.y, seed*17.3)), K*1.6); float lit=max(step(hh, K*.35), floorOn*step(hh,.82));
      float win=step(.12,f.x)*step(f.x,.88)*step(.18,f.y)*step(f.y,.8);
      float fk=farK(q2,vec2(1.)); float warm=step(.35,h21(vec2(cell.y*1.7,seed)));
      float val=mix(win*lit*(.6+.5*h21(cell*1.31+seed)), K*.55*.7, fk);
      vec3 lc=mix(vec3(.78,.86,1.), vec3(1.,.74,.46), warm);
      e+=lc*val*S + win*(1.-lit)*(1.-fk)*vec3(.010,.016,.026)*S;   // dark glass still reads as a window
      b=mix(b,b*.35,win*(1.-fk)); r=mix(.45,.12,win); } }
    else if(pat==4){ // ceiling tiles
      float l=gridLine(q,vec2(patP.z),.025); float hole=mix(step(.72,h21(floor(q*90.))),.28,farK(q,vec2(1./90.)))*.25; b=mix(b*(1.-hole*K),pat2,l); }
    else if(pat==5){ // glass curtain wall facade
      vec2 per=vec2(patP.z,patP.w); vec2 cell=floor(q/per); float l=gridLine(q,per,.09*patP.z);
      float fk=farK(q,per); float lit=mix(step(1.-K,h21(cell+floor(op.y*.0)+17.)),K*.8,fk); float h=mix(h21(cell*1.7),.5,fk);
      vec3 glass=b*(.55+.5*h); r=.05+.12*h;
      e+=vec3(1.,.8,.5)*lit*(.5+h)*1.2;
      b=mix(glass,pat2,l); r=mix(r,.5,l); }
    else if(pat==6){ // carpet tiles
      vec2 tc=floor(q/patP.z); float tv=h21(tc)*.12-.06; float f=fbm(q*S*3.)*.5+vn(q*S*60.)*.5;
      b*=1.+K*(f-.5)+tv; b*=1.-.25*gridLine(q,vec2(patP.z),.006); }
    else if(pat==7){ // forest floor: leaf litter, twigs, damp patches
      vec2 w=wp.xz; float f=fbm(w*S*.35); float l=vn(w*S*7.)*.55+vn(w*S*17.+3.)*.45;
      vec2 c=floor(w*S*9.); vec2 fr=fract(w*S*9.)-.5; float rr=h21(c); vec2 rd=vec2(cos(rr*6.28),sin(rr*6.28));
      float leaf=smoothstep(.36,.18,length(vec2(dot(fr,rd)*1.,dot(fr,vec2(-rd.y,rd.x))*2.2)));
      vec3 lc=mix(vec3(.5,.31,.14),vec3(.3,.18,.08),h21(c+7.)); lc=mix(lc,vec3(.36,.33,.15),step(.8,h21(c+3.)));
      b=mix(b*(.7+.6*l),lc*.55,leaf*K*step(.25,h21(c+11.))); b=mix(b,pat2,smoothstep(.55,.75,f)*.6);
      float tw=1.-smoothstep(.0,.025,abs(fract(dot(w,vec2(.8,.6))*S*1.3+vn(w*S*2.)*1.5)-.5)); b*=1.-.35*tw*step(.75,vn(w*S*1.7));
      r=mix(r,.35,smoothstep(.6,.8,f)); }
    else if(pat==8){ // bark: vertical furrows
      float ang=atan(op.z,op.x); vec2 bq=vec2(ang*patP.z, op.y*S); float fu=fbm(vec2(bq.x*2.2,bq.y*.35)); float rid=abs(fract(bq.x*1.1+fu*1.4)-.5)*2.;
      b*=.55+.7*smoothstep(.15,.6,rid)*(.7+.6*fbm(bq*3.)); b=mix(b,pat2,smoothstep(.62,.8,fbm(bq*.8+9.))*K); r=mix(r,1.,.2); }
    else if(pat==9){ // rock with moss on top
      float f=fbm(q*S); b*=.75+.5*f; float up=smoothstep(.3,.8,n.y)*smoothstep(.4,.6,fbm(q*S*.6+4.)); b=mix(b,pat2,up*K); }
  }
  if(dustK>0.){ float up=smoothstep(.35,.9,n.y); float dn=fbm(wp.xz*2.3)*.7+vn(wp.xz*40.)*.3; b=mix(b,dustCol,clamp(dustK*up*(.5+dn),0.,.85)); r=mix(r,1.,dustK*up*.7); }
  vec3 c = unlit==1 ? b : lights(wp,n,v,b,r,wrap,shadowF());
  c+=e;
  if(isSkin==1 && skinRim>0. && unlit==0){ // skin-only rim: edges of face and hands catch the sky so they lift off dark hair/trees
    float ndv=clamp(dot(n,v),0.,1.); float rimF=pow(1.-ndv,skinRimPow)*smoothstep(-.35,.25,n.y);
    vec3 sky=skyEnv(normalize(n+vec3(0.,.35,0.))); vec3 tint=b/max(max(b.r,b.g),max(b.b,1e-3));
    c+=sky*mix(vec3(1.),tint,.45)*rimF*skinRim; }
  if(wp.y<waterY && camUnder==0){ float k=clamp((waterY-wp.y)*.5,0.,1.); c*=mix(vec3(1),vec3(.35,.75,.8),k); }
  c=applyFog(c,wp);
  o=vec4(c,a); od=vec4(vdepth,0,0,a); }"""

SHADOW_VS = """#version 330
uniform mat4 M; uniform mat4 LVP; in vec3 in_pos; in vec2 in_uv; in vec4 i_off; out vec2 uv;
void main(){ vec4 w=M*vec4(in_pos*i_off.w,1.); w.xyz+=i_off.xyz; uv=in_uv; gl_Position=LVP*w; }"""
SHADOW_FS = """#version 330
uniform sampler2D tex; uniform float atest; in vec2 uv;
void main(){ if(atest>0. && texture(tex,uv).a<atest) discard; }"""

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
uniform sampler2D reflT; uniform int useRefl; uniform vec2 res; uniform vec2 rDist; uniform float sparkle; uniform float micro; uniform float streak; uniform float reflK;
float wh(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float wn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(wh(i),wh(i+vec2(1,0)),f.x),mix(wh(i+vec2(0,1)),wh(i+vec2(1,1)),f.x),f.y); }
float wf(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*wn(p); p=p*2.07+vec2(5.3,1.7); a*=.5; } return s; }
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
  if(micro>0.){ vec2 q=wp.xz*vec2(2.2,.9)+vec2(time*.3,time*.1); float m0=wf(q); float ee=.05;
    vec2 g=vec2(wf(q+vec2(ee,0.))-m0, wf(q+vec2(0.,ee))-m0)/ee; float fadeD=1./(1.+vdepth*(camUnder==1?.25:.04));
    n=normalize(n+vec3(-g.x*2.2,0.,-g.y*.9)*micro*fadeD); }
  vec3 v=normalize(camPos-wp);
  if(camUnder==1 && useHdr==1){ vec3 nn=-n; vec3 rd=refract(-v,nn,1.333); vec3 c;
     if(dot(rd,rd)<1e-4) c=uwCol*1.5; else { float T=1.-pow(1.-clamp(dot(-rd,nn),0.,1.),5.); vec2 u2=eqUV(rd); c=mix(textureLod(envT,u2,0.).rgb,textureLod(envB,u2,0.).rgb,.55)*gDim(rd)*hdrBg*.9*T+uwCol*.6; }
     c=applyFog(c,wp); o=vec4(c,1.); od=vec4(vdepth,0,0,1.); return; }
  if(camUnder==1){ n=-n; float ndv=clamp(dot(n,v),0.,1.); vec3 c=mix(uwCol*2.2, vec3(.25,.45,.5), pow(ndv,2.)*.8);
     c=applyFog(c,wp); o=vec4(c,.92); od=vec4(vdepth,0,0,1.); return; }
  float ndv=clamp(dot(n,v),0.,1.); float F=.02+.98*pow(1.-ndv,5.);
  vec3 refl=skyEnv(reflect(-v,n));
  if(useRefl==1){ vec2 su=gl_FragCoord.xy/res+vec2(n.x*rDist.x, n.z*rDist.y)/max(vdepth*.08,1.);
    vec3 acc=vec3(0.); float wt=0.; for(int k=-3;k<=3;k++){ float w=1.-abs(float(k))/4.; acc+=texture(reflT,clamp(su+vec2(0.,float(k)*streak/res.y),.001,.999)).rgb*w; wt+=w; }
    refl=acc/wt*reflK; }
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
uniform mat4 invVP; uniform float horizFog; uniform vec3 moonDir; uniform float stars; uniform float sunDisc; uniform float clouds; uniform vec3 cloudCol; in vec2 q;
float h21(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p=p*2.03+vec2(17.1,3.7); a*=.5; } return s; }
layout(location=0) out vec4 o; layout(location=1) out vec4 od;
float hash(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
void main(){ vec4 a=invVP*vec4(q,1.,1.); vec4 b=invVP*vec4(q,-1.,1.); vec3 d=normalize(a.xyz/a.w-b.xyz/b.w);
  if(camUnder==1){ o=vec4(uwCol,1); od=vec4(1e4,0,0,1); return; }
  if(useHdr==1){ o=vec4(min(hdrS(d)*hdrBg,vec3(3.)),1.); od=vec4(1e4,0,0,1); return; }
  vec3 c=skyEnv(d);
  float md=dot(d,normalize(moonDir)); c+=vec3(1.,.96,.85)*smoothstep(.9994,.9997,md)*3.; c+=vec3(.5,.55,.7)*pow(max(md,0.),300.)*.5+vec3(.2,.25,.35)*pow(max(md,0.),12.)*.12;
  if(sunDisc>0.){ float sd=dot(d,normalize(-sunDir)); c+=sunCol*(smoothstep(.99955,.9998,sd)*sunDisc+pow(max(sd,0.),400.)*sunDisc*.08); }
  if(clouds>0. && d.y>0.){ vec2 cp=d.xz/(d.y+.08)*1.6+vec2(time*.004,0.); float cl=smoothstep(.48,.78,fbm(cp))*clouds*smoothstep(.0,.06,d.y);
    float sd=max(dot(d,normalize(-sunDir)),0.); vec3 cc=cloudCol*(1.+pow(sd,4.)*1.5); c=mix(c,cc,cl); }
  vec3 g=floor(d*420.); float s=hash(g); if(s>.9965 && d.y>.05) c+=vec3(.8,.85,1.)*(s-.9965)*280.*stars*smoothstep(.05,.3,d.y);
  c=mix(c,fogCol,exp(-max(d.y,0.)*14.)*horizFog);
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
AO_FS = """#version 330
uniform sampler2D dep; uniform float R; uniform float K; uniform vec2 proj; in vec2 uv; out vec4 o;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ float z=texture(dep,uv).r; if(z>300.){ o=vec4(1); return; }
  float occ=0.; float rot=h(gl_FragCoord.xy)*6.283;
  for(int i=0;i<16;i++){ float a=float(i)*2.39996+rot; float rr=sqrt((float(i)+.5)/16.);
    vec2 off=vec2(cos(a)*proj.x, sin(a)*proj.y)*R/z*.5*rr; float zs=texture(dep,uv+off).r; float dz=z-zs;
    occ+=smoothstep(.015*z*.1+.01,.08+R*.3,dz)*(1.-smoothstep(R*1.5,R*4.,dz)); }
  float ao=clamp(1.-K*occ/16.,0.,1.); o=vec4(ao,ao,ao,1); }"""
MB_FS = """#version 330
uniform sampler2D src; uniform sampler2D dep; uniform mat4 invV; uniform mat4 prevVP; uniform vec2 proj; uniform float K; in vec2 uv; out vec4 o;
void main(){ float z=min(texture(dep,uv).r,400.); vec2 ndc=uv*2.-1.; vec4 vp=vec4(ndc.x*z/proj.x, ndc.y*z/proj.y, -z, 1.);
  vec4 w=invV*vp; vec4 pc=prevVP*w; vec2 puv=pc.xy/pc.w*.5+.5; vec2 vel=(uv-puv)*K; float L=length(vel); if(L>.05) vel*=.05/L;
  vec3 c=vec3(0); for(int i=0;i<10;i++){ float t=float(i)/9.-.5; c+=texture(src,uv-vel*t).rgb; } o=vec4(c/10.,1); }"""
PART_VS = """#version 330
uniform mat4 VP; uniform mat4 V; uniform vec3 camPos;
in vec2 in_c; in vec4 p_pos; in vec4 p_col; in vec4 p_vel;
out vec2 c; out vec4 col; out float vd; flat out float kind; flat out float seed;
void main(){ vec3 view=normalize(camPos-p_pos.xyz); vec3 up=abs(view.y)>.99?vec3(1,0,0):vec3(0,1,0);
  vec3 r=normalize(cross(up,view)); vec3 u=cross(view,r); float s=p_pos.w; float st=1.;
  vec3 vel=p_vel.xyz; vec3 vp=vel-dot(vel,view)*view; if(length(vp)>1e-4){ u=normalize(vp); r=normalize(cross(u,view)); st=1.+length(vp)/max(s,1e-4); }
  float rot=float(gl_InstanceID)*1.7; vec2 cc=in_c; if(length(vp)<=1e-4){ cc=mat2(cos(rot),-sin(rot),sin(rot),cos(rot))*in_c; }
  vec3 w=p_pos.xyz+r*cc.x*s+u*cc.y*s*st; c=in_c; col=p_col; kind=p_vel.w; seed=fract(float(gl_InstanceID)*.6180339);
  vec4 vv=V*vec4(w,1.); vd=-vv.z; gl_Position=VP*vec4(w,1.); }"""
PART_FS = """#version 330
uniform sampler2D dep; uniform vec2 res; uniform vec3 fogCol; uniform float fogDens; uniform float soft; uniform int add;
in vec2 c; in vec4 col; in float vd; flat in float kind; flat in float seed; out vec4 o;
float h21(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
void main(){ float d=length(c); float a;
  if(kind<.5) a=exp(-d*d*3.5)*smoothstep(1.,.7,d);
  else if(kind<1.5){ float n=vn(c*2.2+seed*37.)*.6+vn(c*4.7+seed*91.)*.4; a=smoothstep(1.,.15,d)*smoothstep(.25,.75,n+.35*(1.-d)); }
  else if(kind<2.5){ a=step(abs(c.x)*1.3+abs(c.y)*.8,.85)*(.55+.45*step(.3,c.x+c.y)); }
  else { a=exp(-c.x*c.x*5.)*smoothstep(1.,.4,abs(c.y)); }
  float zs=texture(dep,gl_FragCoord.xy/res).r; a*=clamp((zs-vd)/soft,0.,1.)*col.a; if(a<.002) discard;
  float fg=1.-exp(-vd*fogDens); vec3 cc=mix(col.rgb,fogCol,fg);
  if(add==1) o=vec4(cc*a*(1.-fg),1.); else o=vec4(cc,a); }"""
GR_FS = """#version 330
uniform sampler2D col; uniform sampler2D dep; uniform vec2 sun; uniform float dens; in vec2 uv; out vec4 o;
void main(){ vec2 d=(sun-uv)/48.*dens; vec2 p=uv; vec3 acc=vec3(0); float w=1.;
  for(int i=0;i<48;i++){ float z=texture(dep,p).r; vec3 c=texture(col,p).rgb; acc+=(z>800.? min(c,vec3(6.)):vec3(0))*w; w*=.965; p+=d; }
  o=vec4(acc/48.,1); }"""
FINAL_FS = """#version 330
uniform sampler2D sharp; uniform sampler2D blur; uniform sampler2D bloom1; uniform sampler2D bloom2; uniform sampler2D bloom3; uniform sampler2D dep;
uniform float focus; uniform float aper; uniform float maxR; uniform float expo; uniform float bloomK; uniform vec3 lift; uniform vec3 gain; uniform float sat;
uniform float vig; uniform float grain; uniform float seed; uniform float ca; uniform float fade; uniform float contrast; uniform sampler2D aoT; uniform float aoK; uniform sampler2D grT; uniform float grK; in vec2 uv; out vec4 o;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
uniform int tone; uniform float punch;
vec3 agxC(vec3 x){ vec3 x2=x*x; vec3 x4=x2*x2; return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; }
vec3 agx(vec3 v){ const mat3 m=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  const mat3 mi=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  v=m*max(v,1e-10); v=clamp(log2(v),-12.47393,4.026069); v=(v+12.47393)/16.499999; v=agxC(v);
  float l=dot(v,vec3(.2126,.7152,.0722)); v=pow(max(v,0.),vec3(1.+.35*punch)); v=l+(1.+.4*punch)*(v-l);
  v=mi*v; return clamp(v,0.,1.); }
float hash(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453); }
void main(){ vec2 d=uv-.5; float z=texture(dep,uv).r; float c0=clamp(aper*abs(z-focus)/max(z,.05),0.,maxR);
  vec3 s; if(ca>0.){ s.r=texture(sharp,uv+d*ca).r; s.g=texture(sharp,uv).g; s.b=texture(sharp,uv-d*ca).b; } else s=texture(sharp,uv).rgb;
  vec4 bl=texture(blur,uv); float m=smoothstep(.6,2.2,max(c0,bl.a*.9)); vec3 c=mix(s,bl.rgb,m); if(aoK>0.) c*=mix(1.,texture(aoT,uv).r,aoK); if(grK>0.) c+=texture(grT,uv).rgb*grK;
  c+=(texture(bloom1,uv).rgb*.5+texture(bloom2,uv).rgb*.35+texture(bloom3,uv).rgb*.45)*bloomK;
  c*=expo; if(tone==1){ c=agx(c); } else { c=aces(c); c=pow(c,vec3(1./1.05)); }
  c=(c-.5)*contrast+.5;
  float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,sat); c=c*gain+lift*(1.-c);
  c*=1.-vig*pow(length(d*vec2(1.,.82))*1.35,2.4);
  c+=(hash(uv*1000.)-.5)*grain; c*=fade;
  o=vec4(clamp(c,0.,1.),1); }"""


class Mat:
    def __init__(self, base=(.8, .8, .8), rough=.6, emis=(0, 0, 0), alpha=1.0, wrap=.25, tex=None, unlit=False, shadow=True,
                 pat=0, patP=(1, .3, 1, 1), pat2=(0, 0, 0), atest=0.0, skin=False):
        self.atest = atest; self.skin = skin
        self.base, self.rough, self.emis, self.alpha, self.wrap, self.tex, self.unlit, self.shadow = base, rough, emis, alpha, wrap, tex, unlit, shadow
        self.pat, self.patP, self.pat2 = pat, patP, pat2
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
        self.aop = ctx.program(vertex_shader=QUAD_VS, fragment_shader=AO_FS)
        self.mbp = ctx.program(vertex_shader=QUAD_VS, fragment_shader=MB_FS)
        self.grp = ctx.program(vertex_shader=QUAD_VS, fragment_shader=GR_FS)
        self.pprog = ctx.program(vertex_shader=PART_VS, fragment_shader=PART_FS)
        self.corner = ctx.buffer(np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], 'f4').tobytes())
        quad = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4').tobytes())
        self.qvao = {p: ctx.vertex_array(p, [(quad, '2f', 'in_p')]) for p in (self.skyprog, self.bright, self.blur, self.dofp, self.final, self.aop, self.mbp, self.grp)}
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
        self.ao_t, self.ao_f = tex(hw, hh); self.ao2_t, self.ao2_f = tex(hw, hh)
        self.mb_t, self.mb_f = tex(W, H)
        self.gr_t, self.gr_f = tex(hw, hh)
        self.white = ctx.texture((1, 1), 4, np.array([255, 255, 255, 255], 'u1').tobytes())
        self.one_inst = ctx.buffer(np.array([0, 0, 0, 1, 1, 1, 1, 1], 'f4').tobytes())
        self.cache = {}; self.texcache = {}
        self.water = None; self.hdr = {}
        self.rf_c = ctx.texture((W, H), 4, dtype='f2'); self.rf_c.repeat_x = self.rf_c.repeat_y = False
        self.rf_z = ctx.depth_renderbuffer((W, H)); self.rf_f = ctx.framebuffer([self.rf_c], self.rf_z)

    def hdri(self, path):
        if path not in self.hdr:
            z = np.load(path); out = []
            for k in ('sharp', 'blur', 'irr'):
                a = np.ascontiguousarray(z[k][::-1].astype('f2')); h, w = a.shape[:2]
                a4 = np.concatenate([a, np.ones((h, w, 1), 'f2')], 2)
                t = self.ctx.texture((w, h), 4, a4.tobytes(), dtype='f2'); t.repeat_x = True; t.repeat_y = False; out.append(t)
            self.hdr[path] = out
        return self.hdr[path]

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
            fmt = [(vbo, '3f 3x4 2f', 'in_pos', 'in_uv'), (inst, '4f 4x4/i', 'i_off')]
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
            at = getattr(mat, 'atest', 0.0)
            if at > 0 and mat.tex is not None: mat.tex.use(0); self.sprog['tex'].value = 0; self.sprog['atest'].value = at
            else: self.sprog['atest'].value = 0.0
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
                      uwDens=env.get('uwDens', .12), time=scene['time'],
                      skyHi=tuple(env.get('skyHi', (.010, .022, .055))), skyLo=tuple(env.get('skyLo', (.07, .085, .13))),
                      skyGlow=tuple(env.get('skyGlow', (.30, .16, .07))), glowK=env.get('glowK', .55), sunGlow=env.get('sunGlow', 0.0),
                      envK=env.get('envK', 1.0), dustK=env.get('dust', 0.0), dustCol=tuple(env.get('dustCol', (.52, .5, .47))),
                      skinRim=float(env.get('skinRim', 0.0)), skinRimPow=float(env.get('skinRimPow', 3.0)))
        hd = env.get('hdri')
        common.update(useHdr=int(bool(hd)), hdrRot=env.get('hdriRot', 0.0), hdrK=env.get('hdriK', 1.0), hdrBg=env.get('hdriBg', 1.0), hdrGround=env.get('hdriGround', 1.0))
        if hd:
            for unit, t in zip((8, 9, 10), self.hdri(hd)): t.use(unit)
        for p in (self.prog, self.wprog, self.skyprog):
            for nm, unit in (('envT', 8), ('envB', 9), ('envI', 10)):
                if nm in p: p[nm].value = unit
            for k, v in common.items():
                if k in p: p[k].value = v
            for nm, arr in (('lPos', lp), ('lCol', lc), ('lSpot', ls)):
                if nm in p: p[nm].write(arr.tobytes())
        w = scene.get('water'); pr = self.prog; pr['clipOn'].value = 0
        if w and w.get('reflect'):
            wy = env.get('waterY', 0.0); Mr = np.diag([1.0, -1.0, 1.0, 1.0]); Mr[1, 3] = 2 * wy; VPr = VP @ Mr
            self.rf_f.use(); ctx.viewport = (0, 0, self.W, self.H); self.rf_f.clear(0, 0, 0, 1, depth=1.0)
            ceye = np.asarray(cam['eye'], float).copy(); ceye[1] = 2 * wy - ceye[1]
            for p in (pr, self.skyprog):
                if 'camPos' in p: p['camPos'].value = tuple(ceye)
            ctx.disable(moderngl.DEPTH_TEST); self.skyprog['invVP'].write(gl(np.linalg.inv(VPr)))
            self.skyprog['moonDir'].value = tuple(norm(np.asarray(env.get('moonDir', -sun), float))); self.skyprog['stars'].value = env.get('stars', 1.0)
            self.skyprog['sunDisc'].value = env.get('sunDisc', 0.0); self.skyprog['clouds'].value = env.get('clouds', 0.0)
            self.skyprog['cloudCol'].value = tuple(env.get('cloudCol', (.9, .6, .45))); self.skyprog['horizFog'].value = env.get('horizFog', .7)
            self.qvao[self.skyprog].render(); ctx.enable(moderngl.DEPTH_TEST)
            pr['VP'].write(gl(VPr)); pr['V'].write(gl(V @ Mr)); pr['LVP'].write(gl(LVP)); self.smap.use(1); pr['shadowMap'].value = 1; pr['tex'].value = 0
            pr['clipOn'].value = 1; pr['clipY'].value = wy - .02
            for it in items:
                if it[2].alpha < .999 or getattr(it[2], 'noRefl', False): continue
                key, M, mat = it[0], it[1], it[2]; inst = self._inst(it); insts.append(inst); vao, n = self._vao(pr, key, inst)
                pr['M'].write(gl(M)); pr['base'].value = tuple(mat.base); pr['rough'].value = mat.rough; pr['emis'].value = tuple(mat.emis)
                pr['alpha'].value = mat.alpha; pr['wrap'].value = mat.wrap; pr['unlit'].value = int(mat.unlit); pr['atest'].value = float(getattr(mat, 'atest', 0.0))
                pr['isSkin'].value = int(bool(getattr(mat, 'skin', False)))
                pat = getattr(mat, 'pat', 0); pr['pat'].value = int(pat)
                if pat:
                    Rm = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); Pi = np.eye(4); Pi[:3, :3] = Rm.T; Pi[:3, 3] = -Rm.T @ M[:3, 3]
                    pr['patInv'].write(gl(Pi)); pr['patP'].value = tuple(float(x) for x in mat.patP); pr['pat2'].value = tuple(mat.pat2)
                if mat.tex is not None: mat.tex.use(0); pr['useTex'].value = 1
                else: self.white.use(0); pr['useTex'].value = 0
                vao.render(instances=inst.size // 32); vao.release()
            pr['clipOn'].value = 0
            for p in (pr, self.skyprog):
                if 'camPos' in p: p['camPos'].value = tuple(cam['eye'])
            self.msfbo.use(); ctx.viewport = (0, 0, self.W, self.H)
        # sky
        ctx.disable(moderngl.DEPTH_TEST)
        self.skyprog['invVP'].write(gl(np.linalg.inv(VP)))
        self.skyprog['moonDir'].value = tuple(norm(np.asarray(env.get('moonDir', -sun), float)))
        self.skyprog['stars'].value = env.get('stars', 1.0)
        self.skyprog['sunDisc'].value = env.get('sunDisc', 0.0); self.skyprog['clouds'].value = env.get('clouds', 0.0)
        self.skyprog['cloudCol'].value = tuple(env.get('cloudCol', (.9, .6, .45)))
        self.skyprog['horizFog'].value = env.get('horizFog', .7)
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
            pr['unlit'].value = int(mat.unlit); pr['atest'].value = float(getattr(mat, 'atest', 0.0))
            pr['isSkin'].value = int(bool(getattr(mat, 'skin', False)))
            pat = getattr(mat, 'pat', 0); pr['pat'].value = int(pat)
            if pat:
                R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); Pi = np.eye(4); Pi[:3, :3] = R.T; Pi[:3, 3] = -R.T @ M[:3, 3]
                pr['patInv'].write(gl(Pi)); pr['patP'].value = tuple(float(x) for x in mat.patP); pr['pat2'].value = tuple(mat.pat2)
            if mat.tex is not None: mat.tex.use(0); pr['useTex'].value = 1
            else: self.white.use(0); pr['useTex'].value = 0
            vao.render(instances=inst.size // 32); vao.release()
        for it in opaque: draw(it)
        # water
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        if w:
            if self.water is None:
                g = self._water_grid(); self.water = (ctx.buffer(g.tobytes()), len(g))
            wp = self.wprog; wp['VP'].write(gl(VP)); wp['V'].write(gl(V))
            rip = np.zeros((6, 4), 'f4')
            for i, r in enumerate(w.get('ripples', [])[:6]): rip[i] = r
            wp['rip'].write(rip.tobytes()); wp['amp'].value = w.get('amp', 1.0)
            wp['deep'].value = tuple(w.get('deep', (.004, .02, .03))); wp['wAlpha'].value = w.get('alpha', .82)
            wp['useRefl'].value = int(bool(w.get('reflect'))); self.rf_c.use(11); wp['reflT'].value = 11; wp['res'].value = (float(self.W), float(self.H))
            wp['rDist'].value = tuple(w.get('rDist', (.06, .25))); wp['micro'].value = w.get('micro', 0.0); wp['streak'].value = w.get('streak', 0.0); wp['reflK'].value = w.get('reflK', 1.0)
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
        parts = scene.get('particles', [])
        if parts:
            pp = self.pprog; self.rfbo_c.use(); ctx.viewport = (0, 0, self.W, self.H); ctx.enable(moderngl.BLEND)
            pp['VP'].write(gl(VP)); pp['V'].write(gl(V)); pp['camPos'].value = tuple(cam['eye'])
            self.rd.use(0); pp['dep'].value = 0; pp['res'].value = (self.W, self.H)
            pp['fogCol'].value = tuple(env['fogCol']); pp['fogDens'].value = env['fogDens']
            for arr, mode in parts:
                arr = np.asarray(arr, 'f4')
                if len(arr) == 0: continue
                if mode == 'alpha':
                    d = np.linalg.norm(arr[:, :3] - np.asarray(cam['eye'], 'f4'), axis=1); arr = arr[np.argsort(-d)]
                    ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA; pp['add'].value = 0
                else:
                    ctx.blend_func = moderngl.ONE, moderngl.ONE; pp['add'].value = 1
                pp['soft'].value = scene.get('partSoft', .25)
                ib = ctx.buffer(np.ascontiguousarray(arr).tobytes())
                vao = ctx.vertex_array(pp, [(self.corner, '2f', 'in_c'), (ib, '4f 4f 4f/i', 'p_pos', 'p_col', 'p_vel')])
                vao.render(instances=len(arr)); vao.release(); ib.release()
            ctx.disable(moderngl.BLEND)
        proj = (float(P[0, 0]), float(P[1, 1]))
        aoK = post.get('ao', 0.0)
        if aoK > 0:
            self.rd.use(0); self.aop['dep'].value = 0; self.aop['R'].value = post.get('aoR', .45); self.aop['K'].value = post.get('aoStr', 1.6)
            self.aop['proj'].value = proj; self.ao_f.use(); ctx.viewport = (0, 0, *self.ao_t.size); self.qvao[self.aop].render()
            for d, (src, dst) in (((1, 0), (self.ao_t, self.ao2_f)), ((0, 1), (self.ao2_t, self.ao_f))):
                src.use(0); self.blur['src'].value = 0; self.blur['dir'].value = d; dst.use(); self.qvao[self.blur].render()
        sharp = self.rc
        if 'prevVP' in scene and post.get('mblur', 0) > 0:
            m = self.mbp; self.rc.use(0); self.rd.use(1); m['src'].value = 0; m['dep'].value = 1
            m['invV'].write(gl(np.linalg.inv(V))); m['prevVP'].write(gl(scene['prevVP'])); m['proj'].value = proj; m['K'].value = post['mblur']
            self.mb_f.use(); ctx.viewport = (0, 0, self.W, self.H); self.qvao[self.mbp].render(); sharp = self.mb_t
        grK = post.get('rays', 0.0)
        if grK > 0:
            sd = -sun; sp = VP @ np.r_[np.asarray(cam['eye'], float) + sd * 500, 1.0]
            if sp[3] > 0:
                su = sp[:2] / sp[3] * .5 + .5
                g = self.grp; sharp.use(0); self.rd.use(1); g['col'].value = 0; g['dep'].value = 1; g['sun'].value = tuple(float(x) for x in su)
                g['dens'].value = post.get('raysLen', .9); self.gr_f.use(); ctx.viewport = (0, 0, *self.gr_t.size); self.qvao[self.grp].render()
            else: grK = 0.0
        # bloom
        sharp.use(0); self.bright['src'].value = 0; self.bright['thr'].value = post.get('bloomThr', 1.0)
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
        sharp.use(0); self.rd.use(1); self.dofp['col'].value = 0; self.dofp['dep'].value = 1
        self.dofp['focus'].value = focus; self.dofp['aper'].value = aper * self.H / 1920 * 0.5; self.dofp['maxR'].value = maxR
        self.dof_f.use(); ctx.viewport = (0, 0, *self.dof_t.size)
        if aper > 0: self.qvao[self.dofp].render()
        # final
        f = self.final; self.outf.use(); ctx.viewport = (0, 0, self.W, self.H)
        sharp.use(0); self.dof_t.use(1); self.bl[1][0].use(2); self.bl[2][0].use(3); self.bl[3][0].use(4); self.rd.use(5)
        self.ao_t.use(6); self.gr_t.use(7); f['grT'].value = 7; f['grK'].value = grK
        for k, v in dict(sharp=0, blur=1, bloom1=2, bloom2=3, bloom3=4, dep=5, aoT=6).items(): f[k].value = v
        f['aoK'].value = aoK
        f['focus'].value = focus; f['aper'].value = aper; f['maxR'].value = maxR * 2 if aper > 0 else 0.0
        if aper <= 0: f['aper'].value = 0.0
        for k, dv in dict(expo=1.0, bloomK=.8, sat=1.0, vig=.35, grain=.035, ca=.0015, fade=1.0, contrast=1.05).items():
            f[k].value = post.get(k, dv)
        f['lift'].value = tuple(post.get('lift', (0, 0, 0))); f['gain'].value = tuple(post.get('gain', (1, 1, 1)))
        f['seed'].value = scene['time'] * 13.7 % 100
        f['tone'].value = int(post.get('tone', 'aces') == 'agx'); f['punch'].value = post.get('punch', 1.0)
        self.qvao[self.final].render()
        img = np.frombuffer(self.outf.read(components=3), 'u1').reshape(self.H, self.W, 3)[::-1]
        return img

    def viewproj(self, cam):
        return perspective(cam['fov'], self.W / self.H, cam.get('near', .05), cam.get('far', 600)) @ look_at(cam['eye'], cam['target'], roll=cam.get('roll', 0.0))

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
