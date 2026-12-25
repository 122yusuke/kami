"""look.py <assets> <out.jpg> : style frames for THE GROOVE. Inputs are still photos and the logo only, no video."""
import sys, numpy as np, moderngl
from PIL import Image
A, OUT = sys.argv[1:3]; W, H = 1280, 720; SS = 2
c = moderngl.create_standalone_context(backend='egl')
FS = '''#version 330
uniform vec2 res;uniform sampler2D ph,lg;uniform vec2 foc,ctr;uniform float zoom,N,rot,tilt,wob,par,logoH,logoY,cut,cutW,arm;uniform vec3 bg,ink,hot,leaf;out vec4 o;
vec4 P(vec2 p){vec2 s=vec2(textureSize(ph,0));vec2 u=foc+vec2(p.x*s.y/s.x,-p.y)/zoom;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return vec4(0);return texture(ph,u);}
float L(vec2 p){vec4 q=P(p);return dot(q.rgb,vec3(.3,.55,.15))*q.a;}
float logo(vec2 p){if(logoH<=0.)return 0.;vec2 s=vec2(textureSize(lg,0));vec2 u=vec2((p.x)/(logoH*s.x/s.y),-(p.y-logoY)/logoH)+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return 0.;return texture(lg,u).r;}
void main(){vec2 s=(gl_FragCoord.xy-.5*res)/res.y;vec2 p=s;
 if(tilt>0.){float k=1./(1.+tilt*(s.y+.5)*1.7);p=vec2(s.x*k,(s.y+.5)*k*1.5-.5);}
 float px=max(length(dFdx(p)),length(dFdy(p)));
 vec2 q=p-ctr;float r=length(q),a=atan(q.y,q.x)+rot;
 float g=logo(s);
 float rr=r+wob*sin(a*9.+r*26.)*smoothstep(.05,.6,r)+g*.5/N;           // the logo pushes the groove half a turn aside
 float f=fract(rr*N-a/6.2831853);float d=abs(f-.5);
 float l=L(p),al=P(p).a;l=smoothstep(.06,.88,l);
 float w=mix(.045,.47,pow(l,.85));w=mix(w,.40,g);
 float e=max(px*N,.012);float m=smoothstep(w+e,w-e,d);
 vec3 inkc=mix(ink,hot,smoothstep(.25,.0,l)*al*.9);inkc=mix(inkc,hot,g);
 vec3 col=mix(bg,inkc,m);
 float side=dot(s,normalize(vec2(1.,1.)))-cut;                            // the 45 degree cut of the logo corners
 if(cutW>0.&&side>0.){vec4 v=P(p);col=mix(leaf,v.rgb/max(v.a,.001),v.a);}
 if(cutW>0.&&abs(side)<cutW)col=hot;
 if(r<.018)col=leaf;
 o=vec4(col,1);}'''
pr = c.program(vertex_shader='#version 330\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}', fragment_shader=FS)
va = c.vertex_array(pr, []); fb = c.simple_framebuffer((W*SS, H*SS), 3); T = {}
def tex(p):
    if p not in T:
        im = Image.open(p); im = im.convert('L' if 'logo' in p else 'RGBA')
        if im.mode == 'RGBA': n = np.asarray(im).astype('f4')/255; n[..., :3] *= n[..., 3:]; im = Image.fromarray((n*255).astype('u1'), 'RGBA')
        t = c.texture(im.size, len(im.getbands()), im.tobytes(), alignment=1); t.build_mipmaps(); t.anisotropy = 8.; T[p] = t
    return T[p]
PLUM, FLESH, HOT, LEAF, CREAM = (.075, .012, .06), (1., .70, .52), (1., .22, .26), (.72, .93, .20), (1., .91, .80)
def shot(photo, **k):
    d = dict(res=(W*SS, H*SS), foc=(.5, .2), ctr=(0, 0), zoom=2.6, N=62., rot=0., tilt=0., wob=0., logoH=0., logoY=0., cut=0., cutW=0., bg=PLUM, ink=FLESH, hot=HOT, leaf=LEAF); d.update(k)
    tex(f'{A}/cut/{photo}.png').use(0); tex(f'{A}/logo/logo.png').use(1); d.update(ph=0, lg=1)
    for n, v in d.items():
        if n in pr: pr[n].value = v
    fb.use(); va.render(moderngl.TRIANGLES, vertices=3)
    return Image.frombytes('RGB', fb.size, fb.read(components=3, alignment=1)).transpose(1).resize((W, H), Image.LANCZOS)
F = [shot('p12', foc=(.55, .21), zoom=3.0, ctr=(-.13, .06), N=70),
     shot('p09', foc=(.50, .17), zoom=3.4, ctr=(.55, -.2), N=58, bg=HOT, ink=CREAM, hot=PLUM),
     shot('p12', foc=(.55, .24), zoom=2.3, N=64, cut=.10, cutW=.012),
     shot('p12', foc=(9, 9), N=30, logoH=.34, wob=.010),
     shot('p08', foc=(.45, .22), zoom=2.9, tilt=.75, ctr=(.1, .1), N=60, bg=LEAF, ink=PLUM, hot=HOT, leaf=HOT),
     shot('p02', foc=(.50, .20), zoom=2.6, N=66, ctr=(-.6, .3), wob=.006, logoH=.20, logoY=-.33)]
im = Image.new('RGB', (W*2, H*3)); [im.paste(f, (i % 2*W, i//2*H)) for i, f in enumerate(F)]; im.save(OUT, quality=90)
