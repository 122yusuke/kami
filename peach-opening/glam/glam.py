"""Shared by the glam films: photo, type and distance-field layers, studio light, glossy floor, bloom. Stills and the logo only."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trio'))
from kit import *
from scipy.ndimage import distance_transform_edt, gaussian_filter
GL = '''#version 330
uniform vec2 res;uniform float tm;out vec4 o;const float TAU=6.2831853;
float H(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float N(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}
vec2 scr(){return (gl_FragCoord.xy-.5*res)/res.y;} mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
'''
PHOTO = GL+'''uniform sampler2D tx,fd;uniform vec2 c,fc,la,lb;uniform float h,rt,asp,pad,expo,flip,alpha,sweep,sat,shadow,ky;uniform vec3 ra,rb,key,fill;uniform vec4 cut;
void main(){vec2 s=scr();if(s.x<cut.x||s.x>cut.z||s.y<cut.y||s.y>cut.w)discard;vec2 q=rot(rt)*(s-c)/h;q.x*=flip;vec2 u=vec2(q.x/asp+fc.x,fc.y-q.y);vec2 fu=(u*vec2(asp,1)+pad)/(vec2(asp,1)+2.*pad);
 if(shadow>0.){float d=texture(fd,fu).r;float a=smoothstep(-.10,.05,d)*shadow;if(u.y>1.)a=0.;o=vec4(0,0,0,a*alpha);return;}
 if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)discard;vec4 t=texture(tx,u);if(t.a<.004)discard;vec3 k=pow(t.rgb/t.a,vec3(2.2));float l=dot(k,vec3(.25,.65,.1));k=mix(vec3(l),k,sat);
 float e=.004;float d=texture(fd,fu).r;vec2 g=vec2(texture(fd,fu+vec2(e,0)).r-texture(fd,fu-vec2(e,0)).r,texture(fd,fu-vec2(0,e)).r-texture(fd,fu+vec2(0,e)).r);vec2 n=-g/max(length(g),1e-4);n.x*=flip;n=n*rot(rt);
 float ed=exp(-max(d,0.)/.016),wd=exp(-max(d,0.)/.05);float A=max(dot(n,normalize(la)),0.),B=max(dot(n,normalize(lb)),0.);
 float side=dot(s-c,normalize(la))/h*3.;vec3 lit=mix(fill,key,clamp(.62+side*ky,0.,1.));k*=lit*expo;
 float tex=.18+1.5*sqrt(l);k+=ra*(ed*1.3+wd*.35)*A*A*tex+rb*(ed*1.3+wd*.35)*B*B*tex;
 float w=(s.x-c.x)*.9+(s.y-c.y)*.45-sweep;k+=(ra*.5+key*.5)*exp(-w*w/.006)*l*1.1;
 o=vec4(k,1)*t.a*alpha;}'''
TYPE = GL+'''uniform sampler2D tx;uniform vec2 c,hs;uniform vec3 c0,c1;uniform float rt,alpha,wipe,glow;uniform vec4 cut;void main(){vec2 s=scr();if(s.x<cut.x||s.x>cut.z||s.y<cut.y||s.y>cut.w)discard;vec2 u=rot(rt)*(s-c)/hs*vec2(.5,-.5)+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)discard;float a=texture(tx,u).r*alpha*smoothstep(0.,.04,wipe*1.04-u.x);o=vec4(mix(c0,c1,u.y)*a,a)*vec4(vec3(glow),1);}'''
FLOOR = GL+'''uniform sampler2D a;uniform float hy,amp,refl;uniform vec3 tint,base;void main(){vec2 s=scr();float dy=hy-s.y;if(dy<0.)discard;float z=.10/(dy+.012);vec2 w=vec2(s.x*z*4.,z*6.);
 float n=N(w*vec2(1.6,1.)+vec2(0,tm*.35))-.5+.5*(N(w*vec2(4.,2.4)-tm*.3)-.5);vec2 u=vec2(s.x+n*amp*(.3+dy),hy+dy*(1.+.10*n)+n*amp*1.8*(.25+dy));vec2 v=u*res.y/res+.5;vec3 c=textureLod(a,v,1.+5.*dy).rgb*(v.y<1.?1.:0.);float f=refl*mix(1.,.35,smoothstep(0.,.45,dy));o=vec4(base+c*tint*f,1);}'''
BLOOM = GL+'''uniform sampler2D a;uniform float thr;uniform vec2 full;
vec3 blur(vec2 u,float l){vec2 e=exp2(l)/full;vec3 c=textureLod(a,u,l).rgb*4.;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)if(i!=0||j!=0)c+=textureLod(a,u+vec2(i,j)*e,l).rgb*(i*j==0?2.:1.);return c/16.;}
void main(){vec2 u=gl_FragCoord.xy/res;vec3 b=vec3(0);for(int i=2;i<8;i++)b+=max(blur(u,float(i))-thr,0.)*(i<5?1.:.8);o=vec4(b,1);}'''
POST = GL+'''uniform sampler2D a,bl;uniform float gain,raw,fade,flash,bloom,vig,grain,ca;uniform vec3 fc;
void main(){vec2 u=gl_FragCoord.xy/res,q=u-.5;vec3 c=vec3(texture(a,u+q*ca).r,texture(a,u).g,texture(a,u-q*ca).b);c+=texture(bl,u).rgb*bloom/5.;c*=1./(1.+vig*dot(q,q)*dot(q,q)*14.);c=mix(c,fc,flash);
 c*=gain;if(raw<.5)c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));c+=(H(gl_FragCoord.xy+fract(tm*7.1)*91.)-.5)*grain;o=vec4(c*fade,1);}'''
ALL = (-9., -9., 9., 9.)
class Glam(Base):
    def __init__(s, *a, **progs):
        super().__init__(*a); c = s.c; T = lambda: c.texture((s.W, s.H), 4, dtype='f2'); s.a, s.b = T(), T(); s.fa, s.fb = c.framebuffer([s.a]), c.framebuffer([s.b]); s.out = c.simple_framebuffer((s.W, s.H), 3); s.P = {}
        for n, f in dict(photo=PHOTO, type=TYPE, floor=FLOOR, bloom=BLOOM, post=POST, **progs).items(): p = c.program(vertex_shader=VS, fragment_shader=f); s.P[n] = (p, c.vertex_array(p, []))
        s.q = c.texture((s.W//4, s.H//4), 4, dtype='f2'); s.fq = c.framebuffer([s.q])
        for t in (s.a, s.b, s.q): t.repeat_x = t.repeat_y = False
    def begin(s, bg=(0, 0, 0)): s.fa.use(); s.c.enable(moderngl.BLEND); s.c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; s.fa.clear(*bg, 1)
    def go(s, n, add=False, **k):
        s.c.blend_func = (moderngl.ONE, moderngl.ONE) if add else (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA); p, v = s.P[n]; setu(p, res=(s.W, s.H), tm=s.t, **k); v.render(moderngl.TRIANGLES, vertices=3)
    def field(s, a, q, pad):                                              # signed distance, + inside, in units of the picture's height; a is a 0..1 mask q pixels high
        p = int(pad*q); a = np.pad(a, p); d = distance_transform_edt(a > .5)-distance_transform_edt(a <= .5); return gaussian_filter(d, .8).astype('f4')/q
    @lru_cache(None)
    def ph(s, n):
        im = s.img(n, 2200); a = np.asarray(im).astype('f4')/255; a[..., :3] *= a[..., 3:]; sm = np.asarray(im.getchannel('A').resize((round(700*im.width/im.height), 700))).astype('f4')/255; sm = np.concatenate([sm, np.repeat(sm[-1:], 1, 0)]); f = s.field(sm[:700], 700, .25)
        # the photo is cropped at its foot, which is no outline: continue the mask below it
        ext = np.pad(sm[:700], ((175, 175), (175, 175))); ext[875:] = ext[874]; f = gaussian_filter((distance_transform_edt(ext > .5)-distance_transform_edt(ext <= .5)).astype('f4'), 1.2)/700; return s.tex((a*255).astype('u1')), s.tex(f.astype('f4')), im.width/im.height
    def her(s, n, x, y, h, rot=0., flip=1., expo=1., key=(1, 1, 1), fill=None, ra=(0, 0, 0), rb=(0, 0, 0), la=(1, .3), lb=(-1, .3), alpha=1., sweep=9., sat=1., shadow=0., ky=1., cut=ALL):
        t, f, asp = s.ph(n); t.use(0); f.use(1); s.go('photo', tx=0, fd=1, c=(x, y), fc=FACE[n], h=h, rt=rot, asp=asp, pad=.25, flip=flip, expo=expo, key=key, fill=fill or key, ra=ra, rb=rb, la=la, lb=lb, alpha=alpha, sweep=sweep, sat=sat, shadow=shadow, ky=ky, cut=cut)
    @lru_cache(None)
    def tt(s, w, f='ArchivoExpSemi', tr=14): im = s.textim(w, f, tr) if w != 'LOGO' else s.logoim(); return s.tex(np.asarray(im)), im.width/im.height
    def type(s, w, x, y, h, c0=(1, 1, 1), c1=None, anchor=0., f='ArchivoExpSemi', tr=14, rot=0., alpha=1., wipe=2., glow=1., cut=ALL): t, a = s.tt(w, f, tr); t.use(0); s.go('type', tx=0, c=(x-anchor*h*a/2, y), hs=(h*a/2, h/2), c0=c0, c1=c1 or c0, rt=rot, alpha=alpha, wipe=wipe, glow=glow, cut=cut)
    @lru_cache(None)
    def sd(s, w):                                                         # distance field of the logo or a word: texture, aspect
        im = s.logoim() if w == 'LOGO' else s.textim(w, 'ArchivoExpBlack', 0); bb = im.getbbox(); im = im.crop(bb); q = 300; im = im.resize((round(im.width*q/im.height), q), Image.LANCZOS); f = s.field(np.asarray(im).astype('f4')/255, q, .8); return s.tex(f), im.width/im.height
    def floor(s, hy, **k): s.c.copy_framebuffer(s.fb, s.fa); s.b.build_mipmaps(); s.fa.use(); s.b.use(0); s.go('floor', **{**dict(a=0, hy=hy, amp=.05, refl=.6, tint=(1, 1, 1), base=(0, 0, 0)), **k})
    def end(s, fade=1., flash=0., fc=(1, .8, .7), bloom=.6, vig=.7, grain=.022, ca=.002, thr=.8, raw=0., gain=1.):
        s.a.build_mipmaps(); s.c.disable(moderngl.BLEND); s.a.use(0)
        if bloom > 0: p, v = s.P['bloom']; s.fq.use(); setu(p, res=(s.W//4, s.H//4), full=(s.W, s.H), a=0, thr=thr); v.render(moderngl.TRIANGLES, vertices=3)     # soft light needs only a quarter of the pixels
        s.out.use(); s.q.use(1); s.go('post', a=0, bl=1, fade=fade, flash=flash, fc=fc, bloom=bloom, vig=vig, grain=grain, ca=ca, raw=raw, gain=gain); return np.frombuffer(s.out.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)[::-1]
