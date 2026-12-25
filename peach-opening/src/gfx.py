"""Small headless HDR compositor on top of OpenGL (moderngl / EGL).
Scene is linear RGBA16F; finish() adds bloom, anamorphic streaks, lens artefacts, grain and tone mapping."""
import math, os, numpy as np, moderngl
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

COMMON = '''
#version 330
#define PI 3.14159265
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vn(p)*.55+vn(p*2.1+7.)*.28+vn(p*4.3+19.)*.17;}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 duo(float l){ // black > blood > signal red > peach > bone white
 vec3 a=vec3(.0,.0,.0),b=vec3(.10,.0,.006),c=vec3(.95,.012,.03),d=vec3(1.15,.36,.22),e=vec3(1.25,1.12,1.05);
 l=clamp(l,0.,1.);
 return l<.22?mix(a,b,l/.22):l<.52?mix(b,c,(l-.22)/.30):l<.78?mix(c,d,(l-.52)/.26):mix(d,e,(l-.78)/.22);}
'''
VS_FULL = '#version 330\nin vec2 p;out vec2 uv;void main(){uv=p;gl_Position=vec4(p*2.-1.,0,1);}'
VS_QUAD = '''#version 330
in vec2 p;out vec2 uv;out vec2 sp;uniform vec2 c,s;uniform float rot,asp;uniform vec4 uvr;uniform vec2 shear;
void main(){vec2 q=(p-.5)*2.*s;q.x+=q.y*shear.x;float a=cos(rot),b=sin(rot);q=vec2(a*q.x-b*q.y,b*q.x+a*q.y)+c;
 uv=mix(uvr.xy,uvr.zw,vec2(p.x,1.-p.y));sp=q;gl_Position=vec4(q.x/asp,q.y,0,1);}'''

HALL = COMMON + '''
in vec2 uv;out vec4 o;
uniform float asp,fov,t,fog,refl,haze,chamfer,gasp,tube,floorY,glow,ripple;uniform vec3 ro,hazeCol;uniform mat3 cam;uniform vec2 gc;
uniform int nG;uniform vec4 G[28];uniform vec3 Gc[28];
uniform int nB;uniform vec3 Bo[18],Bd[18],Bc[18];uniform float Bw;
uniform int nC;uniform vec3 Cp[4];uniform vec2 Cs[4];uniform vec4 Cm[4];uniform sampler2D C0,C1,C2,C3;uniform vec3 rimCol;
float cham(vec2 p,vec2 b,float c){p=abs(p)-b;p=(p.y>p.x)?p.yx:p.xy;p.y+=c;
 if(p.y<0.&&p.y+p.x*(1.-sqrt(.5))<0.)return p.x;if(p.x<p.y)return(p.x+p.y)*sqrt(.5);return length(p);}
vec4 tex(int i,vec2 u,float l){return i==0?textureLod(C0,u,l):i==1?textureLod(C1,u,l):i==2?textureLod(C2,u,l):textureLod(C3,u,l);}
vec3 world(vec3 ro,vec3 rd,float smax,float blur,float s0){
 vec3 col=vec3(0);float px=fov/540.;
 // cards: silhouettes (mode 0), lit figures (mode 1), LED slabs (mode 2) -- nearest occludes
 float occS[4];float occA[4];
 for(int i=0;i<4;i++){occS[i]=1e9;occA[i]=0.;}
 for(int i=0;i<nC;i++){float ya=Cm[i].x;vec3 n=vec3(sin(ya),0,-cos(ya)),r=vec3(cos(ya),0,sin(ya));
  float s=dot(Cp[i]-ro,n)/dot(rd,n);if(s<=0.||s>smax)continue;vec3 p=ro+rd*s-Cp[i];vec2 u=vec2(dot(p,r),p.y)/Cs[i];
  if(abs(u.x)>1.||abs(u.y)>1.)continue;vec2 q=vec2(u.x*.5+.5,.5-u.y*.5);float md=Cm[i].y;
  float w=px*(s+s0)/Cs[i].y*.5;vec2 ts=vec2(i==0?textureSize(C0,0):i==1?textureSize(C1,0):i==2?textureSize(C2,0):textureSize(C3,0));
  float lod=max(0.,log2(w*ts.y*1.0+blur*40.));vec4 c=tex(i,q,lod);c.rgb=lin(c.rgb);
  float att=exp(-(s+s0)*fog*.6);
  if(md<1.5){ // figure
   float e=0.;for(int k=0;k<6;k++){float an=float(k)*1.047;e+=tex(i,q+vec2(cos(an)*Cs[i].y/Cs[i].x,sin(an))*.012,lod+1.).a;}
   float rim=c.a*(1.-smoothstep(.15,1.,e/6.));float br=dot(c.rgb,vec3(.3,.5,.2));
   vec3 f=md<.5?c.rgb*.03+vec3(br)*rimCol*.10:c.rgb*mix(vec3(1),rimCol,.25);
   f+=rimCol*rim*2.4*(.5+br*4.);float fade=smoothstep(-1.,-.72,u.y);
   occS[i]=s;occA[i]=c.a*fade;col+=f*Cm[i].z*c.a*fade*att;
  }else{ // LED slab
   vec2 cell=q*Cs[i]*vec2(1,1)*46.;vec2 g=fract(cell)-.5;float dots=smoothstep(.5,.2,length(g));float far=smoothstep(.12,.5,w*Cs[i].y*92.);
   vec2 qq=(floor(cell)+.5)/(Cs[i]*46.);vec3 cc=mix(lin(tex(i,qq,lod).rgb),c.rgb,far);float l=max(cc.r,max(cc.g,cc.b));
   vec3 f=mix(cc,duo(pow(l,.45)*1.05),Cm[i].w)*mix(dots*1.9,1.,far);vec2 bw=max(vec2(.02)/Cs[i],vec2(w*3.)*vec2(Cs[i].y/Cs[i].x,1.));vec2 ed=smoothstep(vec2(1),vec2(1)-bw,abs(u));
   f+=rimCol*(1.-ed.x*ed.y)*1.6;occS[i]=s;occA[i]=1.;col+=f*Cm[i].z*att;}
 }
 for(int i=0;i<nG;i++){float s=(G[i].x-ro.z)/rd.z;if(s<=.05||s>smax||G[i].w<=0.001)continue;vec2 p=(ro+rd*s).xy-gc;
  float ca=cos(G[i].z),sa=sin(G[i].z);p=vec2(ca*p.x-sa*p.y,sa*p.x+ca*p.y);
  float d=abs(cham(p,vec2(gasp,1.)*G[i].y,chamfer*G[i].y));float a=px*(s+s0)+blur*s;float w=tube;
  float core=smoothstep(w+a,max(w-a,0.),d)*min(1.,w/(a*.7));float gl=glow*w*w/(d*d+w*w*3.+a*a)*(1./(1.+d*.9));
  float vis=1.;for(int k=0;k<nC;k++)if(occS[k]<s)vis*=1.-occA[k];
  float at=exp(-(s+s0)*fog);col+=(mix(Gc[i],vec3(1),.35)*core*5.+Gc[i]*gl)*G[i].w*at*vis;}
 for(int i=0;i<nB;i++){vec3 b=Bd[i],w0=ro-Bo[i];float B=dot(rd,b),d=dot(rd,w0),e=dot(b,w0),D=1.-B*B;
  float s=(B*e-d)/D,u=(e-B*d)/D;if(s<0.||u<0.||s>smax*1.2)continue;vec3 P=ro+rd*s,Q=Bo[i]+b*u;float dist=length(P-Q);
  float r=Bw*(1.+u*.10);float I=exp(-dist*dist/(r*r))*exp(-u*.05)/(.6+u*.05)*smoothstep(0.,.9,u);I+=exp(-dot(P-Bo[i],P-Bo[i])/(r*r)*.8)*2.5;
  float vis=1.;for(int k=0;k<nC;k++)if(occS[k]<s)vis*=1.-occA[k];
  I*=.55+.9*vn(P.xy*vec2(.5,.5)+vec2(t*.35,P.z*.35-t*.2));col+=Bc[i]*I*vis*exp(-(s+s0)*fog*.5)*smoothstep(smax*1.2,smax*.9,s);}
 return col;}
void main(){vec2 q=(uv*2.-1.)*vec2(asp,1);vec3 rd=normalize(cam*vec3(q*fov,1));
 float sf=rd.y<-1e-4?(floorY-ro.y)/rd.y:1e6;vec3 col=world(ro,rd,sf,0.,0.);
 if(sf<400.&&refl>0.){vec3 pf=ro+rd*sf;vec2 k=pf.xz*vec2(.85,.28);float e=.12;float rp=ripple/(1.+sf*.05);
  float n0=fbm(k+vec2(0,t*.25)),n1=fbm(k+vec2(e,t*.25)),n2=fbm(k+vec2(0,e+t*.25));
  vec3 n=normalize(vec3((n1-n0)/e*rp,1.,(n2-n0)/e*rp*.35));vec3 rr=reflect(rd,n);rr.y=abs(rr.y);
  float fr=mix(.18,1.,pow(1.-abs(rd.y),4.));vec2 sm=abs(fract(pf.xz*vec2(.4,.25))-.5);float seam=smoothstep(.0,.012+sf*.002,.5-max(sm.x,sm.y));
  float wet=.55+.45*smoothstep(.35,.62,fbm(pf.xz*.35+3.));
  col+=world(pf,rr,1e6,.010+.03*(1.-wet),sf)*refl*fr*wet*mix(.55,1.,seam);}
 float hz=fbm(q*1.3+vec2(t*.05,-t*.03))*.7+.3;float hor=exp(-pow(abs(rd.y+.02)*5.,1.3));
 col+=hazeCol*haze*hz*(hor*.8+.12);
 o=vec4(col,1);}'''

MESH_V = '''#version 330
in vec3 pos,nor;in vec2 meta;uniform mat4 VP;uniform mat4 LM[5];uniform float flipY,floorY;out vec3 N,P;out float em,lid;out vec3 L;
void main(){int l=int(meta.x+.5);vec4 w=LM[l]*vec4(pos,1);vec3 n=mat3(LM[l])*nor;if(flipY>.5){w.y=2.*floorY-w.y;n.y=-n.y;}
 P=w.xyz;N=n;em=meta.y;lid=meta.x;L=pos;gl_Position=VP*w;}'''
MESH_F = COMMON + '''
in vec3 N,P,L;in float em,lid;out vec4 o;uniform vec3 eye;uniform float t,face,edge,gain,sweep,flipY,floorY,crack,alpha;uniform vec3 envA,envB;uniform vec3 faceCol;
uniform sampler2D plate;uniform float plateMix;
float bx(float x,float c,float w,float s){s*=1.7;return smoothstep(c-w-s,c-w,x)*smoothstep(c+w+s,c+w,x);}
vec3 env(vec3 r){float a=atan(r.x,r.z);vec3 c=vec3(.006)+envA*.05*smoothstep(-.6,.3,r.y);
 c+=vec3(1.0,.97,.95)*3.2*bx(r.y,.62,.10,.05)*(.35+.65*bx(fract(a/PI*1.5+t*.05),.5,.33,.05));
 c+=envA*4.*bx(r.y,-.18,.045,.06);c+=envB*2.6*bx(fract(a/PI*2.+t*.11+.2),.5,.05,.04)*smoothstep(-.7,.1,r.y);
 c+=vec3(1)*1.6*bx(fract(a/PI*3.-t*.07),.25,.03,.02)*smoothstep(.75,.2,abs(r.y));
 return c;}
void main(){vec3 n=normalize(N),v=normalize(P-eye);if(dot(n,v)>0.)n=-n;
 vec3 n2=normalize(n+vec3(sin(L.x*2.6+.6)*.16+L.x*.10,L.y*.55,0)*step(.9,em));
 vec3 r=reflect(v,n2);float f=pow(1.-max(dot(-v,n),0.),5.);
 vec3 c=env(r)*mix(vec3(.62),vec3(1),f)*gain;
 if(em>.9&&n.z<.0001){} 
 if(em>.9){float s=L.x*.8+L.y*.6;vec3 fc=faceCol;if(plateMix>0.){vec2 u=vec2(L.x*.5+.5,.5-L.y*.9);vec3 pc=lin(texture(plate,u).rgb);fc=mix(fc,duo(pow(max(pc.r,max(pc.g,pc.b)),.45)*1.1)*2.2,plateMix);}
  c=mix(c,fc,face);c+=vec3(1,.93,.9)*7.*exp(-pow((s-sweep)*9.,2.));}
 if(em>.3&&em<.7)c+=mix(envA,vec3(1),.5)*edge;
 float a=alpha;if(flipY>.5)a*=.42*exp(-max(floorY-P.y,0.)*1.1);
 o=vec4(c*a,a);}'''

PHOTO = COMMON + '''
in vec2 uv,sp;out vec4 o;uniform sampler2D tx;uniform float t,tone,expo,con,sat,alpha,rimW,sweep,sweepW,split,slice,seed,fadeB,led,dark,rimLod,sweepG,wipe;uniform vec3 rimL,rimR,tint;uniform vec2 px;
vec4 smp(vec2 u){vec4 c=texture(tx,u);if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)c=vec4(0);return c;}
void main(){vec2 u=uv;
 if(slice>0.){float r=floor(uv.y*mix(9.,46.,h11(seed+3.)));float h=h11(r*7.13+seed*91.7);if(h>.52)u.x+=(h11(r*3.7+seed*17.)-.5)*slice;}
 if(led>0.){vec2 g=vec2(textureSize(tx,0))/led;u=(floor(u*g)+.5)/g;}
 vec4 c=smp(u);if(split>0.){c.r=smp(u+vec2(split,0)).r*1.;c.b=smp(u-vec2(split,0)).b;c.a=max(c.a,max(smp(u+vec2(split,0)).a,smp(u-vec2(split,0)).a)*.0+c.a);}
 vec3 k=lin(c.rgb);float l=dot(k,vec3(.30,.55,.15));
 k=mix(vec3(l),k,sat);k=pow(max(k,0.),vec3(con))*expo*tint;float lg=clamp(pow(l*expo,.4545*con),0.,1.);k=mix(k,duo(lg),tone);
 k*=1.-dark;
 float aL=1.-textureLod(tx,u+vec2(-rimW,-rimW*.35)*vec2(1,px.x/px.y),rimLod).a,aR=1.-textureLod(tx,u+vec2(rimW,-rimW*.35)*vec2(1,px.x/px.y),rimLod).a;
 k+=(rimL*smoothstep(.12,.95,aL)+rimR*smoothstep(.12,.95,aR))*(.25+2.2*l);
 float s=sp.x*.85+sp.y*.5;float b=exp(-pow((s-sweep)/max(sweepW,.001),2.));k+=lin(c.rgb)*b*sweepG*vec3(1,.9,.86)*step(.0011,sweepW);
 if(led>0.){vec2 g=fract(uv*vec2(textureSize(tx,0))/led)-.5;k*=smoothstep(.52,.18,length(g))*2.;}
 float a=c.a*alpha;if(fadeB>0.)a*=smoothstep(1.,1.-fadeB,uv.y+(fbm(uv*vec2(5,3)+t*.2)-.5)*fadeB*.5);
 a*=step(uv.y,wipe);
 o=vec4(k*a,a);}'''

PLATE = COMMON + '''
in vec2 uv,sp;out vec4 o;uniform sampler2D tx;uniform float t,tone,expo,con,alpha,zoom,kal,krot,led,inv,split,slice,seed,mn,lv,soft;uniform vec2 pan;uniform vec3 tint;uniform vec2 px;
vec3 s1(vec2 u){u=abs(mod(u+1.,2.)-1.);return textureLod(tx,u,soft).rgb;}
void main(){vec2 q=(uv-.5)*vec2(px.x/px.y,1);
 if(kal>.5){float a=atan(q.y,q.x)+krot,r=length(q);float n=PI/kal;a=abs(mod(a,2.*n)-n);q=r*vec2(cos(a),sin(a));}
 if(slice>0.){float r=floor(uv.y*mix(7.,38.,h11(seed+3.)));float h=h11(r*7.13+seed*91.7);if(h>.5)q.x+=(h11(r*3.7+seed*17.)-.5)*slice;}
 vec2 g=vec2(led);if(led>0.)q=(floor(q*g)+.5)/g;
 vec2 u=q/zoom/vec2(16./9.,1)+.5+pan;
 vec3 c=s1(u);if(split>0.){c.r=s1(u+vec2(split,0)).r;c.b=s1(u-vec2(split,0)).b;}
 float l=(max(c.r,max(c.g,c.b))*(1.-mn)+min(c.r,min(c.g,c.b))*mn)*lv;l=mix(l,1.-l,inv);l=clamp((l-.5)*con+.5,0.,1.);
 vec3 k=mix(lin(c)*tint,duo(l)*tint,tone)*expo;
 if(led>0.){vec2 f=fract((uv-.5)*vec2(px.x/px.y,1)*g)-.5;k*=smoothstep(.5,.16,length(f))*2.2;}
 o=vec4(k*alpha,alpha);}'''

TEXT = COMMON + '''
in vec2 uv,sp;out vec4 o;uniform sampler2D tx;uniform vec3 col;uniform float alpha,wipe,slice,seed,split,scan;uniform sampler2D plate;uniform float plateMix;uniform float asp;
float S(vec2 u){if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return 0.;return texture(tx,u).r;}
void main(){vec2 u=uv;if(slice>0.){float r=floor(uv.y*11.+seed*3.);float h=h11(r*5.31+seed*37.);u.x+=(h>.45?(h11(r*2.7+seed*11.)-.5)*slice:0.);}
 float a=S(u);vec3 c=col*a;if(split>0.){float r=S(u+vec2(split,0)),b=S(u-vec2(split,0));c=vec3(col.r*max(a,r),col.g*a,col.b*a)+vec3(1.,.05,.05)*max(r-a,0.)*.9+vec3(.9,.85,.8)*max(b-a,0.)*.35;a=max(a,max(r,b));}
 if(plateMix>0.){vec3 p=lin(texture(plate,vec2(sp.x/asp*.5+.5,.5-sp.y*.5)).rgb);float pl=pow(max(p.r,max(p.g,p.b)),.4545);c=mix(c,a*(duo(pl*.86)*1.25+vec3(.42,.008,.015)),plateMix);}
 float w=step(uv.x,wipe);if(scan>0.)w*=mix(1.,step(.5,fract(uv.y*scan)),.6);
 o=vec4(c*alpha*w,a*alpha*w);}'''

RAYS = COMMON + '''
in vec2 uv;out vec4 o;uniform float asp,t,n,rot,amt,core,seed,hard;uniform vec2 c;uniform vec3 colA,colB;
void main(){vec2 q=(uv*2.-1.)*vec2(asp,1)-c;float r=length(q),a=atan(q.y,q.x)/(2.*PI)+.5;float x=a*n+rot;float i=mod(floor(x),n),f=fract(x)-.5;
 float h=h11(i+seed*13.);float w=mix(.05,.42,h11(i*3.1+seed));float b=smoothstep(w,w*(1.-hard)-.02,abs(f))*step(.35,h);
 float hz=.55+.6*fbm(q*2.+vec2(t*.3,0));o=vec4((mix(colA,colB,h11(i*9.7))*b*amt/(1.+r*.8)*hz+colA*core*exp(-r*r*5.)),1.);o.a=0.;}'''

PTS_V = '''#version 330
in vec4 a;uniform mat4 VP;uniform vec3 eye,vel,box,org;uniform float t,size,sph,burst;out float al;out float bl;
float h(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
void main(){vec3 p;if(burst>0.){vec3 d=normalize(a.xyz*2.-1.);float sp=.35+a.w*1.4;p=org+d*sp*(1.-exp(-burst*2.2))*box.x+vec3(0,-burst*burst*.35,0);}
 else{p=a.xyz*box+vel*t*(.4+a.w)+.25*sin(vec3(t*.7+a.w*30.,t*.5+a.x*40.,t*.6+a.y*40.));p=org+mod(p-org+box*.5,box)-box*.5;}
 gl_Position=VP*vec4(p,1);float z=gl_Position.w;float foc=abs(z-sph)/max(z,.2);bl=clamp(foc*1.2,.0,1.);float s=size*(.4+a.w)/max(z,.05)*(1.+foc*3.);
 gl_PointSize=clamp(s,1.,70.);al=min(1.,s)*(.25+.75*h(a.w*913.+floor(t*3.+a.x*9.)))/(1.+foc*foc*5.);if(z<.12)al=0.;}'''
PTS_F = '''#version 330
in float al,bl;out vec4 o;uniform vec3 col;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,mix(.0,.82,bl),d);o=vec4(col*a*al,0.);}'''

DOWN = '#version 330\nin vec2 uv;out vec4 o;uniform sampler2D tx;uniform vec2 d;uniform float first;void main(){vec4 c=texture(tx,uv+d*vec2(-1,-1))+texture(tx,uv+d*vec2(1,-1))+texture(tx,uv+d*vec2(-1,1))+texture(tx,uv+d*vec2(1,1));c*=.25;if(first>.5){c=min(c,vec4(14.));float l=max(c.r,max(c.g,c.b));c*=smoothstep(.35,1.6,l);}o=c;}'
UP = '#version 330\nin vec2 uv;out vec4 o;uniform sampler2D a,b;uniform vec2 d;uniform float k;void main(){vec4 c=vec4(0);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)c+=texture(b,uv+d*vec2(x,y))*float((2-abs(x))*(2-abs(y)));o=texture(a,uv)+c/16.*k;}'
POST = COMMON + '''
in vec2 uv;out vec4 o;uniform sampler2D sc,bl,st;uniform float asp,t,expo,bloom,streak,ca,grain,vig,flash,inv,zblur,glitch,seed,lid,lidx,fade,barrel,mono;uniform vec2 shake;uniform float zoom;uniform vec3 flashCol,streakCol;
vec3 S(vec2 u){return textureLod(sc,u,0.).rgb;}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 q=uv-.5;float r2=dot(q*vec2(asp/1.78,1),q*vec2(asp/1.78,1));q*=1.+barrel*r2;q=q/zoom+shake;vec2 u=q+.5;
 if(glitch>0.){float b=floor(uv.y*mix(5.,28.,h11(seed)));float h=h11(b*3.3+seed*71.);if(h>1.-glitch*.6)u.x+=(h11(b+seed*7.)-.5)*glitch*.35;
  vec2 bk=floor(uv*vec2(16,9));if(h21(bk+seed*31.)>1.-glitch*.10)u+=(vec2(h21(bk+seed),h21(bk+seed+5.))-.5)*.25*glitch;}
 vec3 c=vec3(0);vec2 d=(u-.5);float cc=ca*(.25+r2*3.)+glitch*.012;
 if(zblur>0.){float j=h21(gl_FragCoord.xy+seed);int M=zblur>.08?26:12;for(int i=0;i<M;i++){float f=(float(i)+j)/float(M)*zblur;vec2 v=u-d*f;c+=vec3(S(v+d*cc).r,S(v).g,S(v-d*cc).b);}c/=float(M);}
 else c=vec3(S(u+d*cc).r,S(u).g,S(u-d*cc).b);
 c+=texture(bl,u).rgb*bloom+texture(st,u).rgb*streak*streakCol;
 c*=expo;c*=1.-vig*smoothstep(.10,.62,r2);
 if(mono>0.)c=mix(c,vec3(dot(c,vec3(.4,.4,.2))),mono);
 c*=1.+flash*5.;c+=mix(vec3(1.,.10,.08),flashCol,smoothstep(.45,1.05,flash))*flash*flash*flash*2.4;c=aces(c);c=pow(c,vec3(1./2.2));if(inv>0.)c=mix(c,1.-c,inv);
 if(lid<1.){float x=(uv.x-.5)*2./max(lidx,.001);float op=lid*1.35*(1.-min(x*x,1.));float y=abs(uv.y-.5)*2.;float m=smoothstep(op+.004,op-.006,y);c*=m;}
 c*=fade;float g=h21(gl_FragCoord.xy*1.01+fract(t*7.13)*719.)+h21(gl_FragCoord.xy*.97+fract(t*3.71)*353.)-1.;float L=dot(c,vec3(.33));
 c+=g*grain*(.35+.65*(1.-abs(L*2.-1.)))*step(.0005,L+fade*.001)*min(1.,L*14.+.12);o=vec4(c,1);}'''

def look(eye, tgt, roll=0.):
    f = np.array(tgt, float)-np.array(eye, float); f /= np.linalg.norm(f); r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    c, s = math.cos(roll), math.sin(roll); return np.stack([c*r+s*u, -s*r+c*u, f])   # rows right, up, fwd

def rotm(x=0, y=0, z=0):
    cx, sx, cy, sy, cz, sz = (f(a) for a in (x, y, z) for f in (math.cos, math.sin))
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])@np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])

class Stage:
    def __init__(s, W, H, assets):
        s.W, s.H, s.asp, s.A = W, H, W/H, assets
        c = s.ctx = moderngl.create_standalone_context(backend='egl'); c.enable(moderngl.BLEND); c.enable(moderngl.PROGRAM_POINT_SIZE)
        q = s.q = c.buffer(np.array([0, 0, 1, 0, 0, 1, 1, 1], 'f4').tobytes()); s.pr = {}; s.va = {}
        for n, (v, f) in dict(hall=(VS_FULL, HALL), photo=(VS_QUAD, PHOTO), plate=(VS_QUAD, PLATE), text=(VS_QUAD, TEXT), rays=(VS_FULL, RAYS),
                              down=(VS_FULL, DOWN), up=(VS_FULL, UP), post=(VS_FULL, POST)).items():
            p = s.pr[n] = c.program(vertex_shader=v.strip(), fragment_shader=f.strip()); s.va[n] = c.vertex_array(p, [(q, '2f', 'p')])
        z = np.load(f'{assets}/logo/logo3d.npz'); V = z['V'].astype('f4'); s.centers = z['C']
        p = s.pr['mesh'] = c.program(vertex_shader=MESH_V, fragment_shader=MESH_F.strip()); s.va['mesh'] = c.vertex_array(p, [(c.buffer(V.tobytes()), '3f 3f 2f', 'pos', 'nor', 'meta')])
        p = s.pr['pts'] = c.program(vertex_shader=PTS_V, fragment_shader=PTS_F); r = np.random.default_rng(7).random((2600, 4)).astype('f4')
        s.va['pts'] = c.vertex_array(p, [(c.buffer(r.tobytes()), '4f', 'a')])
        T = lambda w, h: s._t(w, h)
        s.scene = T(W, H); s.fb = c.framebuffer([s.scene])
        s.msfb = c.framebuffer([c.renderbuffer((W, H), 4, samples=4, dtype='f2')], c.depth_renderbuffer((W, H), samples=4)); s.mtex = T(W, H); s.mfb = c.framebuffer([s.mtex])
        s.ch = []; w, h = W, H
        for i in range(6): w, h = max(w//2, 2), max(h//2, 2); a, b = T(w, h), T(w, h); s.ch.append((a, c.framebuffer([a]), b, c.framebuffer([b])))
        s.sx = []; w, h = W//4, H//4
        for i in range(5): w = max(w//2, 4); a, b = T(w, h), T(w, h); s.sx.append((a, c.framebuffer([a]), b, c.framebuffer([b])))
        s.out = c.texture((W, H), 4); s.ofb = c.framebuffer([s.out]); s.black = c.texture((1, 1), 4, b'\0\0\0\0'); s.pl = {}; s.pc = {}
    def _t(s, w, h):
        t = s.ctx.texture((w, h), 4, dtype='f2'); t.repeat_x = t.repeat_y = False; return t
    # ------- assets
    @lru_cache(40)
    def cut(s, name):
        im = Image.open(f'{s.A}/cut/{name}.png'); im.thumbnail((3000, 3000), Image.LANCZOS)
        a = np.asarray(im).copy(); a[a[..., 3] == 0] = 0; return s._up(Image.fromarray(a))
    @lru_cache(8)
    def img(s, path):
        im = Image.open(path).convert('RGBA'); im.thumbnail((2200, 2200), Image.LANCZOS); return s._up(im)
    def _up(s, im):
        t = s.ctx.texture(im.size, 4 if im.mode == 'RGBA' else 1, im.tobytes(), alignment=1); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8; t.repeat_x = t.repeat_y = False; return t
    @lru_cache(200)
    def txt(s, text, font='ArchivoExpBlack', px=300, track=0, stroke=0):
        f = ImageFont.truetype(f'{s.A}/fonts/{font}.ttf', px); w = sum(f.getlength(c)+track for c in text)-track
        if track == 0: w = f.getlength(text)
        pad = 12+stroke; asc = int(px*.74); im = Image.new('L', (int(w)+pad*2, asc+pad*2)); d = ImageDraw.Draw(im); x = pad
        kw = dict(anchor='ls', fill=0 if stroke else 255, stroke_width=stroke, stroke_fill=255)
        if track == 0: d.text((x, pad+asc-2), text, font=f, **kw)
        else:
            for c in text: d.text((x, pad+asc-2), c, font=f, **kw); x += f.getlength(c)+track
        return s._up(im)
    @lru_cache(4)
    def logo2d(s, stroke=0):
        im = Image.open(f'{s.A}/logo/logo.png')
        if stroke:
            im = im.resize((im.width//2, im.height//2)); b = im.filter(ImageFilter.MinFilter(stroke*2+1)); im = Image.fromarray(np.asarray(im)-np.minimum(np.asarray(im), np.asarray(b)))
        return s._up(im)
    def clip(s, name, sec, speed=1.):
        if name not in s.pl:
            m = np.memmap(f'{s.A}/plates/{name}.rgb', 'u1', 'r').reshape(-1, 720, 1280, 3); nx = np.arange(len(m))
            if name in ('club', 'liquid'):          # skip the solid red flash frames baked into the source edit
                q = m[:, ::16, ::16].astype('f4'); r = q[:, :18, :, 0]; lap = np.abs(np.diff(q.max(3), axis=2)).mean((1, 2)); bad = ((r.mean((1, 2)) > 95) & (r.std((1, 2)) < 62) & (lap < 9)) | (lap < 1.2)
                for i in range(len(m)-1, -1, -1): nx[i] = i if not bad[i] else (nx[i+1] if i+1 < len(m) else i)
            s.pl[name] = (m, nx)
        m, nx = s.pl[name]; n = len(m); i = int(sec*30*speed+1e-3) % (2*n); i = nx[i if i < n else 2*n-1-i]; k = name
        if k not in s.pc: t = s.ctx.texture((1280, 720), 3, alignment=1); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); s.pc[k] = [t, -1]
        t, j = s.pc[k]
        if j != i: t.write(m[i].tobytes()); t.build_mipmaps(); s.pc[k][1] = i
        return t
    # ------- drawing
    def set(s, n, /, **kw):
        p = s.pr[n]
        for k, v in kw.items():
            if k not in p: continue
            u = p[k]
            if isinstance(v, np.ndarray): u.write(v.astype('f4').tobytes())
            else: u.value = v
    def blend(s, m):
        s.ctx.blend_func = {'over': (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA), 'add': (moderngl.ONE, moderngl.ONE), 'mul': (moderngl.ZERO, moderngl.SRC_COLOR)}[m]
    def begin(s): s.fb.use(); s.fb.clear(0, 0, 0, 1); s.blend('over')
    def camera(s, eye, tgt, fov=.55, roll=0.):
        R = look(eye, tgt, roll); s.eye, s.R, s.fov = np.array(eye, 'f4'), R, fov; n, f = .05, 300.
        P = np.array([[1/(fov*s.asp), 0, 0, 0], [0, 1/fov, 0, 0], [0, 0, (f+n)/(f-n), -2*f*n/(f-n)], [0, 0, 1, 0]]); V = np.eye(4); V[:3, :3] = R; V[:3, 3] = -R@np.array(eye); s.VP = (P@V).T.astype('f4')
    def hall(s, t, gates=(), beams=(), cards=(), chamfer=.42, gasp=1.25, gc=(0, 3.4), tube=.035, floorY=0., glow=.40, fog=.03, refl=.85, haze=.0, hazeCol=(.5, .01, .02), Bw=.16, rimCol=(1, .05, .06), ripple=.05):
        s.fb.use(); s.blend('over'); G = np.zeros((28, 4)); C = np.zeros((28, 3)); gates = gates[:28]
        for i, (z, size, tw, I, col) in enumerate(gates): G[i] = z, size, tw, I; C[i] = col
        O, D, K = np.zeros((18, 3)), np.zeros((18, 3)), np.zeros((18, 3)); beams = beams[:18]
        for i, (o, d, col) in enumerate(beams): O[i] = o; D[i] = np.array(d)/np.linalg.norm(d); K[i] = col
        cp, cs, cm = np.zeros((4, 3)), np.ones((4, 2)), np.zeros((4, 4))
        for i in range(4):
            tx = s.black
            if i < len(cards): tx, cp[i], cs[i], cm[i] = cards[i]
            tx.use(i); s.set('hall', **{f'C{i}': i})
        s.set('hall', asp=s.asp, fov=s.fov, t=t, fog=fog, refl=refl, haze=haze, chamfer=chamfer, gasp=gasp, tube=tube, floorY=floorY, glow=glow, ripple=ripple, ro=s.eye, hazeCol=hazeCol, cam=s.R, gc=gc, nG=len(gates), G=G, Gc=C, nB=len(beams), Bo=O, Bd=D, Bc=K, Bw=Bw, nC=len(cards), Cp=cp, Cs=cs, Cm=cm, rimCol=rimCol)
        s.va['hall'].render(moderngl.TRIANGLE_STRIP)
    def logo(s, t, mats, face=0., edge=.4, gain=1., sweep=9., envA=(1, .03, .05), envB=(1, .45, .3), faceCol=(1.4, 1.3, 1.25), reflect=None, plate=None, alpha=1.):
        s.msfb.use(); s.msfb.clear(0, 0, 0, 0, 1); s.ctx.enable(moderngl.DEPTH_TEST); s.blend('over'); (plate or s.black).use(0)
        LM = np.stack([m.T for m in mats]); kw = dict(VP=s.VP, LM=LM, eye=s.eye, t=t, face=face, edge=edge, gain=gain, sweep=sweep, envA=envA, envB=envB, faceCol=faceCol, plate=0, plateMix=1. if plate else 0., alpha=alpha)
        if reflect is not None: s.set('mesh', **kw, flipY=1., floorY=reflect); s.va['mesh'].render()
        s.set('mesh', **kw, flipY=0., floorY=0.); s.va['mesh'].render(); s.ctx.disable(moderngl.DEPTH_TEST)
        s.ctx.copy_framebuffer(s.mfb, s.msfb); s.fb.use(); s.mtex.use(0)
        if 'copy' not in s.pr:
            s.pr['copy'] = s.ctx.program(vertex_shader=VS_FULL, fragment_shader='#version 330\nin vec2 uv;out vec4 o;uniform sampler2D tx;void main(){o=texture(tx,uv);}'); s.va['copy'] = s.ctx.vertex_array(s.pr['copy'], [(s.q, '2f', 'p')])
        s.blend('over'); s.va['copy'].render(moderngl.TRIANGLE_STRIP)
    def photo(s, tx, c, h, rot=0., blend='over', uvr=(0, 0, 1, 1), t=0., flip=False, **kw):
        """h = half height in screen units (screen is 2 high)"""
        s.fb.use(); s.blend(blend); tx.use(0); ar = tx.width*(uvr[2]-uvr[0])/(tx.height*(uvr[3]-uvr[1])); u = (uvr[2], uvr[1], uvr[0], uvr[3]) if flip else uvr
        d = dict(tone=0., expo=1., con=1., sat=1., alpha=1., rimW=.012, rimLod=4., sweepG=2.4, sweep=9., sweepW=0., split=0., slice=0., seed=0., fadeB=0., led=0., dark=0., wipe=1., rimL=(0, 0, 0), rimR=(0, 0, 0), tint=(1, 1, 1)); d.update(kw)
        s.set('photo', c=tuple(c), s=(h*ar, h), rot=rot, asp=s.asp, uvr=u, shear=(0, 0), tx=0, t=t, px=(ar, 1.), **d); s.va['photo'].render(moderngl.TRIANGLE_STRIP)
    def plate(s, tx, c=(0, 0), sz=None, rot=0., blend='over', shear=0., t=0., **kw):
        s.fb.use(); s.blend(blend); tx.use(0); sz = sz or (s.asp, 1.)
        d = dict(tone=1., expo=1., con=1., alpha=1., zoom=1., kal=0., krot=0., led=0., inv=0., split=0., slice=0., seed=0., pan=(0., 0.), tint=(1, 1, 1), soft=0., mn=.28, lv=1.); d.update(kw)
        s.set('plate', c=tuple(c), s=tuple(sz), rot=rot, asp=s.asp, uvr=(0, 0, 1, 1), shear=(shear, 0), tx=0, t=t, px=(sz[0], sz[1]), **d); s.va['plate'].render(moderngl.TRIANGLE_STRIP)
    def text(s, tx, c, h, col=(1, .97, .95), alpha=1., wipe=1., slice=0., seed=0., split=0., rot=0., anchor='c', blend='over', plate=None, shear=0., scan=0., stretch=1.):
        s.fb.use(); s.blend(blend); tx.use(0); w = h*tx.width/tx.height*stretch; x = c[0]+(w if anchor == 'l' else -w if anchor == 'r' else 0)
        (plate or s.black).use(1)
        s.set('text', c=(x, c[1]), s=(w, h), rot=rot, asp=s.asp, uvr=(0, 0, 1, 1), shear=(shear, 0), tx=0, plate=1, plateMix=1. if plate else 0., col=tuple(col), alpha=alpha, wipe=wipe, slice=slice, seed=seed, split=split, scan=scan); s.va['text'].render(moderngl.TRIANGLE_STRIP); return w
    def rays(s, t, c=(0, 0), n=40., rot=0., amt=1., core=0., seed=1., hard=.4, colA=(1, .04, .05), colB=(1, .9, .85)):
        s.fb.use(); s.blend('add'); s.set('rays', asp=s.asp, t=t, c=c, n=n, rot=rot, amt=amt, core=core, seed=seed, hard=hard, colA=colA, colB=colB); s.va['rays'].render(moderngl.TRIANGLE_STRIP)
    def dust(s, t, n=900, size=5., col=(1, .5, .4), vel=(0, .15, 0), box=(14, 7, 14), org=None, focus=6., burst=0.):
        s.fb.use(); s.blend('add'); org = org if org is not None else tuple(float(x) for x in s.eye+s.R[2]*5)
        s.set('pts', VP=s.VP, eye=s.eye, vel=vel, box=box, org=org, t=t, size=size*s.H/1080*10, sph=focus, burst=burst, col=col); s.va['pts'].render(moderngl.POINTS, vertices=min(n, 2600))
    # ------- finishing
    def finish(s, t, expo=1., bloom=.55, streak=.35, ca=.004, grain=.05, vig=.55, flash=0., inv=0., zblur=0., glitch=0., seed=0., lid=1., lidx=1.15, fade=1., barrel=.0, mono=0., shake=(0, 0), zoom=1., flashCol=(1, .95, .92), streakCol=(1, .25, .22)):
        c = s.ctx; c.disable(moderngl.BLEND); src = s.scene; D = lambda tx, fb, d, f=0.: (fb.use(), tx.use(0), s.set('down', tx=0, d=d, first=f), s.va['down'].render(moderngl.TRIANGLE_STRIP))
        for i, (a, fa, b, fb) in enumerate(s.ch): D(src, fa, (.5/src.width, .5/src.height), 1. if i == 0 else 0.); src = a
        up = s.ch[-1][0]
        for i in range(len(s.ch)-2, -1, -1):
            a, fa, b, fb = s.ch[i]; fb.use(); a.use(0); up.use(1); s.set('up', a=0, b=1, d=(1/up.width, 1/up.height), k=1.); s.va['up'].render(moderngl.TRIANGLE_STRIP); up = b
        src = s.ch[3][0]                                   # soft in height, so the flares have no hard upper/lower edge
        for a, fa, b, fb in s.sx: D(src, fa, (.5/src.width, 0)); src = a
        su = s.sx[-1][0]
        for i in range(len(s.sx)-2, -1, -1):
            a, fa, b, fb = s.sx[i]; fb.use(); a.use(0); su.use(1); s.set('up', a=0, b=1, d=(1/su.width, 0), k=1.1); s.va['up'].render(moderngl.TRIANGLE_STRIP); su = b
        s.ofb.use(); s.scene.use(0); up.use(1); su.use(2)
        s.set('post', sc=0, bl=1, st=2, asp=s.asp, t=t, expo=expo, bloom=bloom/6, streak=streak/5, ca=ca, grain=grain, vig=vig, flash=flash, inv=inv, zblur=zblur, glitch=glitch, seed=seed, lid=lid, lidx=lidx, fade=fade, barrel=barrel, mono=mono, shake=shake, zoom=zoom, flashCol=flashCol, streakCol=streakCol)
        s.va['post'].render(moderngl.TRIANGLE_STRIP); c.enable(moderngl.BLEND)
        a = np.frombuffer(s.ofb.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)[::-1]; return a

def lmat(centers, pos=(0, 0, 0), scale=1., rot=(0, 0, 0), per=None):
    """model matrices for the five letters; per(i) → (offset xyz, rot xyz, scale)"""
    out = []; R = rotm(*rot)
    for i, c in enumerate(centers):
        o, r, k = per(i) if per else ((0, 0, 0), (0, 0, 0), 1.); A = np.eye(4); A[:3, :3] = rotm(*r)*k; A[:3, 3] = c+np.array(o)-A[:3, :3]@c
        B = np.eye(4); B[:3, :3] = R*scale; B[:3, 3] = pos; out.append(B@A)
    return out
