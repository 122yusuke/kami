"""Kernels for the second set of openings (D LIQUID, E NEON CITY, F BLOSSOM):
liquid metal, melting 3D logo, glass type, a night city and flying petals. numpy + numba, no GPU."""
from patterns import *
from chrome import samp,ss,field,DEPTH
from numba import njit
A_=R.HERE+'/assets/'
@functools.lru_cache(128)
def ty(s,sz,f='Bodoni-500',tr=0.,vert=False):
    """type mask in another face. vert = one glyph under another"""
    k=int(sz*S); F=ImageFont.truetype(A_+f+'.ttf',k); ws=[F.getlength(c) for c in s]
    if vert: im=Image.new('L',(int(k*1.3),int(k*(1+tr)*len(s)+k*.4))); d=ImageDraw.Draw(im); [im.paste(_vg(c,F,k),(0,int(i*k*(1+tr)-k*.05)),_vg(c,F,k)) for i,c in enumerate(s)]
    else:
        im=Image.new('L',(int(sum(ws)+tr*k*len(s)+k*.6),int(k*1.5))); d=ImageDraw.Draw(im); x=k*.2
        for c,w in zip(s,ws): d.text((x,k*1.1),c,fill=255,font=F,anchor='ls'); x+=w+tr*k
    a=np.array(im); ys,xs=np.where(a>0); return a[max(ys.min()-2,0):ys.max()+3,max(xs.min()-2,0):xs.max()+3].astype(np.float32)/255
def _vg(c,F,k):
    """one glyph for vertical setting; the long-vowel bar turns upright"""
    g=Image.new('L',(int(k*1.3),)*2); ImageDraw.Draw(g).text((k*.65,k*.65),c,fill=255,font=F,anchor='mm'); return g.transpose(Image.ROTATE_90).transpose(Image.FLIP_LEFT_RIGHT) if c=='ー' else g
# ------------------------------------------------------------ light studios. kind: 0 holographic pearl, 1 gold, 2 neon night
@njit(fastmath=True,cache=True)
def env3(x,y,z,L,kind):
    az=np.arctan2(x,-z)
    if kind==0:
        u=y*1.5+.35*np.sin(az*2+L)+L*.15; v=.5+.5*np.sin(az*3.1-y*4+L*.7)
        r=.5+.5*np.cos(6.2832*(u+.00)); g=.5+.5*np.cos(6.2832*(u+.36)); b=.5+.5*np.cos(6.2832*(u+.62)); k=.34+.66*v*v
        r=(.30+.70*r)*k*1.05; g=(.16+.55*g)*k*.86; b=(.34+.66*b)*k*1.08
        s=ss(.25,.32,-y)*(1-ss(.52,.64,-y))*(.55+.45*np.cos(az*2+L)); h=np.exp(-((y-.12)*9)**2)*.9; r+=1.7*s+h; g+=1.6*s+.72*h; b+=1.75*s+.9*h; d=ss(.1,.8,y); r*=1-.50*d; g*=1-.62*d; b*=1-.42*d
        return r,g,b
    if kind==1:
        k=.05+.32*(.5+.5*np.sin(az*2.3+y*5+L))**2; s=ss(.22,.30,-y)*(1-ss(.55,.68,-y))*(.5+.5*np.cos(az*2.+L)); h=np.exp(-((y-.06)*8)**2)*(.75+.35*np.sin(az*2+L)); q=az-L; q=q-6.2832*np.floor(q/6.2832+.5); p=np.exp(-(q*3)**2)*ss(-.6,.1,-y)
        e=k+1.5*s+1.0*h+1.4*p; hot=max(e-1.,0.); d=1-.75*ss(.1,.9,y); return (e*1.02+hot*.1)*d,(e*.66+hot*.45)*d,(e*.27+hot*.75)*d
    if kind==3:                                            # a dark room full of thin beams (tint it afterwards)
        a=np.sin(az*7+y*5+L); c=np.sin(az*4-y*9-L*1.3); e=.030+1.5*np.exp(-(a*7)**2)+1.0*np.exp(-(c*8)**2)*ss(-.9,.2,-y)+.45*np.exp(-((y+.05)*7)**2); return e,e,e
    if kind==4:                                            # rows of white tubes, one of them red
        a=az*1.6+L*.5; a=a-np.floor(a/.62+.5)*.62; e=.035+1.6*np.exp(-(a*13)**2)*ss(-.35,.0,-y)+1.5*ss(.30,.34,-y)*(1-ss(.44,.48,-y))+.25*ss(-.2,.6,-y); q=np.exp(-((y-.16)*12)**2)*1.5; return e+q,e*.97+.05*q,e+.08*q
    if kind==5:                                            # standing in a fire: heat from below, soot above
        h=ss(-.55,.75,y+.16*np.sin(az*5+L*2.1)+.10*np.sin(az*11-L*3.3+y*4)); e=np.exp(-((y+.42)*13)**2)*.55; return .02+1.9*h+e,.012+1.15*h*h+e*.62,.010+.55*h**4+e*.35
    m=np.exp(-((y+.10)*6)**2); a=.5+.5*np.sin(az*2.+L); r=.02+1.7*m*a; g=.015+1.0*m*(1-a)+.1*m; b=.05+1.5*m; t=ss(.35,.42,-y)*(1-ss(.60,.70,-y))*(.5+.5*np.cos(az*3+L)); r+=.9*t; g+=1.*t; b+=1.3*t
    q=az+L*.8; q=q-6.2832*np.floor(q/6.2832+.5); p=np.exp(-(q*4)**2)*ss(-.4,.3,y); return r+1.8*p,g+.10*p,b+1.0*p
# ------------------------------------------------------------ the logo as liquid metal
@njit(fastmath=True,cache=True)
def fm(D,s,x,y,z,melt,t,P):
    d=field(D,s,x,y,z)
    if melt>.001:                                          # the letters lose their edges, sag and ripple
        d=d*(1-.25*melt)+melt*(.055*np.sin(5.1*x+1.7*t)*np.sin(4.3*y-1.3*t+2*x)*np.cos(5*z+t)+.02*np.sin(11*y+7*x-2.1*t))-.02*melt
    for k in range(P.shape[0]):
        if P[k,3]<=0: continue
        u,v,w=x-P[k,0],y-P[k,1],z-P[k,2]; e=np.sqrt(u*u+v*v+w*w)-P[k,3]; q=.16; h=max(q-abs(d-e),0.)/q; d=min(d,e)-h*h*q*.25
    return d
@njit(fastmath=True,cache=True)
def march3(D,s,W,H,rx,ry,rz,dist,cx,cy,L,kind,foc,melt,t,P,ex,only,out):
    ca,sa,cb,sb,cc,sc=np.cos(ry),np.sin(ry),np.cos(rx),np.sin(rx),np.cos(rz),np.sin(rz)
    for j in range(H):
        for i in range(W):
            X=(i+.5-W*.5)/H-cx; Y=(j+.5-H*.5)/H-cy; n=1/np.sqrt(X*X+Y*Y+foc*foc); a,b,c=X*n,Y*n,foc*n
            x,y=cc*a+sc*b,-sc*a+cc*b; y,z=cb*y+sb*c,-sb*y+cb*c; vx,vy,vz=ca*x-sa*z,y,sa*x+ca*z
            y,z=-sb*dist,-cb*dist; px,py,pz=-sa*z,y,ca*z
            t0,t1=0.,1e9
            for p,v,e in((px,vx,2.75+ex),(py,vy,.62+ex),(pz,vz,DEPTH+.03+ex)):
                if abs(v)<1e-7: v=1e-7
                a=(-e-p)/v; b=(e-p)/v
                if a>b: a,b=b,a
                t0=max(t0,a); t1=min(t1,b)
            if t0>=t1: continue
            u=t0; hit=False
            for k in range(130):
                x,y,z=px+vx*u,py+vy*u,pz+vz*u
                if only:
                    d=9.
                    for q in range(P.shape[0]):
                        if P[q,3]>0: e=np.sqrt((x-P[q,0])**2+(y-P[q,1])**2+(z-P[q,2])**2)-P[q,3]; h=max(.30-abs(d-e),0.)/.30; d=min(d,e)-h*h*.075
                    d+=.012*np.sin(6*x+t)*np.sin(5*y-t)*np.sin(5*z+t)
                else: d=fm(D,s,x,y,z,melt,t,P)
                if d<.0014: hit=True; break
                u+=d*(.80 if melt<.2 else .62)
                if u>t1: break
            if not hit: continue
            x,y,z=px+vx*u,py+vy*u,pz+vz*u; N=np.zeros(3); e=.005
            for q in range(3):
                g=0.
                for sg in(-1.,1.):
                    X1,Y1,Z1=x+(e*sg if q==0 else 0),y+(e*sg if q==1 else 0),z+(e*sg if q==2 else 0)
                    if only:
                        d=9.
                        for w in range(P.shape[0]):
                            if P[w,3]>0: f=np.sqrt((X1-P[w,0])**2+(Y1-P[w,1])**2+(Z1-P[w,2])**2)-P[w,3]; h=max(.30-abs(d-f),0.)/.30; d=min(d,f)-h*h*.075
                        d+=.012*np.sin(6*X1+t)*np.sin(5*Y1-t)*np.sin(5*Z1+t)
                    else: d=fm(D,s,X1,Y1,Z1,melt,t,P)
                    g+=sg*d
                N[q]=g
            N[0]+=.0007*np.sin(7*y+3*x+L); N[1]+=.0009*np.sin(5*x-2*y+L*1.3); m=1/np.sqrt(N[0]**2+N[1]**2+N[2]**2+1e-12); nx,ny,nz=N[0]*m,N[1]*m,N[2]*m
            c=max(-(vx*nx+vy*ny+vz*nz),0.); k2=2*c; r1,r2,r3=vx+k2*nx,vy+k2*ny,vz+k2*nz; a,b,c1=ca*r1+sa*r3,r2,-sa*r1+ca*r3; b,c1=cb*b-sb*c1,sb*b+cb*c1; a,b=cc*a-sc*b,sc*a+cc*b
            r,g,b=env3(a,b,c1,L,kind); f=.74+.26*(1-c)**4
            if kind==0: w=(1-c)*1.6+L*.1; f1=.78+.30*np.cos(6.28*w); r*=f1; g*=.72+.30*np.cos(6.28*(w+.33)); b*=.80+.28*np.cos(6.28*(w+.6))
            out[j,i,0]=r*f; out[j,i,1]=g*f; out[j,i,2]=b*f; out[j,i,3]=1.
NOP=np.zeros((1,4))
def metal(rx=0.,ry=0.,dist=4.6,cx=0.,cy=0.,L=0.,kind=0,rz=0.,melt=0.,t=0.,P=None,only=False,q=None,foc=1.6):
    q=q or (1.5 if S==1 else .78 if melt<.05 and not only else .62); w,h=int(PW*q),int(PH*q); o=np.zeros((h,w,4),np.float32); P=NOP if P is None else np.asarray(P,np.float64)
    march3(R.SDF,float(R.SS),w,h,rx,ry,rz,dist,cx,cy,L,kind,foc,melt,t,P,1.4 if P is not NOP else .10*melt,only,o); np.minimum(o,2.4,out=o); o=cv2.resize(o,(PW,PH),interpolation=cv2.INTER_AREA if q>1 else cv2.INTER_CUBIC); o[...,3]=np.clip(o[...,3],0,1); return np.maximum(o[...,:3],0),o[...,3:]
# ------------------------------------------------------------ liquid surface seen from above
@njit(fastmath=True,cache=True)
def _liq(o,t,sc,amp,L,kind,ox,oy,sx,k0):
    h,w,_=o.shape
    def H(x,y):
        # folds of one running sheet: the phase always climbs along w, so the bands stay open and never close into rings
        v=.45*x-.9*y; w=.9*x+.45*y+.30*np.sin(1.05*v+.5*t)+.07*np.sin(2.1*v-.7*t+.5*x)
        return 1.05*np.sin(1.75*w+.5*t)+.42*np.sin(3.6*w-.35*t+.25*np.sin(.8*v))+.10*np.sin(7.4*w+.9*t+.25*np.sin(1.1*v+.3*t))
    for j in range(h):
        for i in range(w):
            x=((i+.5-w*.5)/h)*sc*sx+ox; y=((j+.5-h*.5)/h)*sc+oy; e=.012; c=H(x,y); nx=(H(x+e,y)-c)/e*amp; ny=(H(x,y+e)-c)/e*amp; m=1/np.sqrt(nx*nx+ny*ny+1); nx*=-m; ny*=-m; nz=-m
            X=(i-w*.5)/h; Y=(j-h*.5)/h; n=1/np.sqrt(X*X+Y*Y+1.7); vx,vy,vz=X*n,Y*n,1.304*n; d=2*(vx*nx+vy*ny+vz*nz); r,g,b=env3(vx-d*nx,vy-d*ny-.25,vz-d*nz,L,kind); f=k0*(.75+.25*np.tanh(c*.9)); o[j,i,0]=r*f; o[j,i,1]=g*f; o[j,i,2]=b*f
def liquid(t,sc=2.6,amp=.42,L=0.,kind=0,ox=0.,oy=0.,sx=1.,k=1.):
    w,h=(1920,1080) if S>1 else (1280,720); o=np.empty((h,w,3),np.float32); _liq(o,t,sc,amp,L,kind,ox,oy,sx,k); np.minimum(o,1.8,out=o); return np.maximum(cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC),0)
# ------------------------------------------------------------ glass type: bends what is behind it
def glass(im,m,g=1.,bev=16.,bend=46.,tint=(1.,1.,1.),kind=0,L=0.,edge=1.,lift=.05):
    """m: PHxPW mask. A rounded bevel refracts the picture, splits its colours and catches the studio lights"""
    q=2 if S>1 else 1; a=m[...,0] if m.ndim==3 else m; w,h=PW//q,PH//q; s=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA); b=bev*S/q
    d=cv2.distanceTransform((s>.5).astype(np.uint8),cv2.DIST_L2,5); z=np.sqrt(np.clip(1-(1-np.clip(d/b,0,1))**2,0,1)); z=cv2.GaussianBlur(z,(0,0),b*.16+.6)
    gx=cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3)/8*b; gy=cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3)/8*b; sp=np.zeros((h,w,3),np.float32); _spec(sp,gx,gy,L,kind); gx,gy,sp=[cv2.resize(v,(PW,PH),interpolation=cv2.INTER_LINEAR) for v in(gx,gy,sp)]
    X,Y=grid(); o=np.empty_like(im); f=np.hypot(gx,gy); src=im.astype(np.float32)
    for c,k in enumerate((1.,1.14,1.28)): o[...,c]=cv2.remap(src[...,c],X-gx*bend*S*k,Y-gy*bend*S*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)*tint[c]
    o=o*(1-.30*np.clip(f,0,1))[...,None]+sp*edge+lift; a=(a*g)[...,None]; return im*(1-a)+o*a
@functools.lru_cache(1)
def grid(): return np.meshgrid(np.arange(PW,dtype=np.float32),np.arange(PH,dtype=np.float32))
@njit(fastmath=True,cache=True)
def _spec(o,gx,gy,L,kind):
    h,w=gx.shape
    for j in range(h):
        for i in range(w):
            a,b=gx[j,i]*1.5,gy[j,i]*1.5; f=a*a+b*b
            if f<1e-4: continue
            m=1/np.sqrt(f+1); nx,ny,nz=-a*m,-b*m,-m; X=(i-w*.5)/h; Y=(j-h*.5)/h; n=1/np.sqrt(X*X+Y*Y+2.5); vx,vy,vz=X*n,Y*n,1.58*n; d=2*(vx*nx+vy*ny+vz*nz); r,g,c=env3(vx-d*nx,vy-d*ny,vz-d*nz,L,kind); k=min(f*.9,.85); o[j,i,0]=r*k; o[j,i,1]=g*k; o[j,i,2]=c*k
def mask(m,x,y,s=1.,ax=.5,ay=.5,rot=0.):
    """place a type mask on an empty frame (virtual px)"""
    h,w=m.shape; c,q=np.cos(rot)*s,np.sin(rot)*s; return cv2.warpAffine(m,np.float32([[c,-q,x*S-(c*ax*w-q*ay*h)],[q,c,y*S-(q*ax*w+c*ay*h)]]),(PW,PH))
def lmask(x,y,w): m=letters()[1]; return mask(m,x,y,w*S/m.shape[1])
def frost(im,sg):
    k=8 if S>1 else 4; return cv2.resize(cv2.GaussianBlur(cv2.resize(im,(PW//k,PH//k),interpolation=cv2.INTER_AREA),(0,0),sg),(PW,PH),interpolation=cv2.INTER_CUBIC)
def leak(b,c1,c2,g=.35,seed=0.):
    """slow coloured light spilling into the lens"""
    return glow(.75*np.sin(b*.21+seed),-.35+.2*np.cos(b*.17+seed),.55,np.asarray(c1,np.float32),g)+glow(-.8*np.cos(b*.16+seed),.30*np.sin(b*.23+seed),.60,np.asarray(c2,np.float32),g*.8)
def screen(im,l): return 1-(1-np.clip(im,0,1))*(1-np.clip(l,0,1))
