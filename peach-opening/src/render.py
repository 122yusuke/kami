"""DJ PEACH opening movie, 1920x1080 / 60fps / 54.4s. 150 BPM -> 1 beat = 24 frames exactly.
WORK dir holds fr/<clip>/NNNNN.jpg (prep.sh) and mat/<photo>.png (matte.py).
  python3 render.py WORK still OUT.png 12.5 40 ...   (beats)
  python3 render.py WORK range F0 F1 OUT.mp4"""
import sys,os,subprocess,functools
import numpy as np, cv2
from numba import njit
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(__file__)); import chrome
cv2.setNumThreads(1)
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK=sys.argv[1]
W,H,FPS,FPB=1920,1080,60,24; TOTAL=34*4*FPB
RED=np.array([.93,.02,.10],np.float32); PINK=np.array([1.,.16,.46],np.float32); WHITE=np.array([1,1,1],np.float32); BLACK=WHITE*0
CF={'V23':24,'V24':24,'V27':25,'V28':24,'V29':30}
SDF,SS=chrome.load_sdf(HERE+'/assets/peach_logo.png')
clamp=lambda x,a=0.,b=1.: max(a,min(b,x))
def ease(x,p=4): return 1-(1-clamp(x))**p
def smooth(x): x=clamp(x); return x*x*(3-2*x)
def punch(b,k=6.): return float(np.exp(-(b%1)*k))             # beat envelope
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); NX=(xx-W/2)/H; NY=(yy-H/2)/H
VIG=(1-.62*np.clip((NX**2*.75+NY**2*1.25),0,1))[...,None].astype(np.float32)
_r=np.random.default_rng(3); FEATH=np.clip(np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy))/150,0,1)[...,None]; GRAIN=[cv2.GaussianBlur(_r.standard_normal((H+64,W+64)).astype(np.float32),(0,0),.7)*1.5 for _ in range(3)]
def _fbm():
    o=np.zeros((720,1920),np.float32)
    for k in range(6):
        g=_r.standard_normal((720>>(7-k) or 3,(1920>>(7-k)) or 3)).astype(np.float32); o+=cv2.resize(g,(1920,720),interpolation=cv2.INTER_CUBIC)*.62**k
    o-=o.min(); return o/o.max()
FBM=_fbm(); FBM=np.hstack([FBM,FBM[:,::-1]])
# ------------------------------------------------------------ sources
@functools.lru_cache(10)
def _jpg(c,i):
    im=cv2.imread(f'{WORK}/fr/{c}/{i:05d}.jpg')
    if im is None: raise FileNotFoundError(f'{c} {i}')
    return cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
def clip(c,t): return _jpg(c,int(t*CF[c]+1e-3))
def cam(im,z=1.,cx=W/2,cy=H/2,rot=0.,dx=0.,dy=0.,edge=cv2.BORDER_REFLECT_101):
    """put source point (cx,cy) at screen centre+(dx,dy), scaled by z"""
    M=cv2.getRotationMatrix2D((cx,cy),rot,z); M[0,2]+=W/2-cx+dx; M[1,2]+=H/2-cy+dy
    return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=edge)
def lut(stops):
    x=np.linspace(0,1,256); p=[s[0] for s in stops]; return np.stack([np.interp(x,p,[s[1][k] for s in stops]) for k in range(3)],1).astype(np.float32)
L_RED=lut([(0,(0,0,0)),(.18,(.035,0,.004)),(.5,(.55,0,.045)),(.78,(.97,.07,.12)),(1,(1,.80,.78))])
L_MONO=lut([(0,(0,0,0)),(.2,(.03,.03,.033)),(.55,(.42,.41,.42)),(1,(1,.98,.98))])
L_PINK=lut([(0,(.01,0,.01)),(.3,(.22,0,.09)),(.6,(.93,.06,.36)),(.85,(1,.5,.68)),(1,(1,.95,.96))])
def norm(g,lo=2,hi=99.3):
    s=g[::8,::8]; a,b=np.percentile(s,(lo,hi)); return np.clip((g.astype(np.float32)-a)*(255/max(b-a,60)),0,255).astype(np.uint8)
def duo(im,L,auto=True):
    g=im if im.ndim==2 else cv2.cvtColor(im,cv2.COLOR_RGB2GRAY); return L[norm(g) if auto else g]
def full(im,sat=1.12,con=1.12):
    f=im.astype(np.float32)/255; g=f.mean(2,keepdims=True); f=g+(f-g)*sat; f=(f-.5)*con+.47
    f[...,2]*=.95; return np.clip(f,0,1)
GR={'red':lambda i:duo(i,L_RED),'mono':lambda i:duo(i,L_MONO),'pink':lambda i:duo(i,L_PINK),'full':full}
# ------------------------------------------------------------ cutouts (faces and bodies stay untouched: light and colour only)
@functools.lru_cache(8)
def cut(n):
    a=np.array(Image.open(f'{WORK}/mat/{n}.png')).astype(np.float32)/255; al=np.clip((a[...,3]-.06)/.88,0,1); rgb=a[...,:3]
    core=(al>.97).astype(np.float32); core=cv2.erode(core,np.ones((5,5))); num=cv2.blur(rgb*core[...,None],(31,31)); den=cv2.blur(core,(31,31))[...,None]
    F=np.where(den>.01,num/np.maximum(den,.01),rgb); k=cv2.GaussianBlur(core,(0,0),1.5)[...,None]; rgb=rgb*k+F*(1-k)*.92+rgb*0
    ys,xs=np.where(al>.5); y0,x0,x1=max(ys.min()-20,0),max(xs.min()-20,0),xs.max()+20
    return rgb[y0:,x0:x1].copy(),al[y0:,x0:x1].copy()
@functools.lru_cache(24)
def cutg(n,mode):
    rgb,al=cut(n)
    if mode=='full': c=np.clip(rgb,0,1)**1.12*.93
    else: c=duo((np.clip(rgb,0,1)*255).astype(np.uint8),{'red':L_RED,'mono':L_MONO,'pink':L_PINK}[mode],False)
    return np.dstack([c*al[...,None],al]).astype(np.float32)
def place(n,mode,h,x,y,rot=0.,flip=False):
    """h = pixel height of the cutout, (x,y) = where its top-centre lands. -> premultiplied layer, alpha"""
    s=cutg(n,mode); ih,iw=s.shape[:2]; k=h/ih
    if k<.6: s=_half(n,mode); ih,iw=s.shape[:2]; k=h/ih
    M=np.array([[k*(-1 if flip else 1),0,x+(k*iw/2 if flip else -k*iw/2)],[0,k,y]],np.float64)
    if rot: R=np.vstack([cv2.getRotationMatrix2D((x,y+h*.4),rot,1),[0,0,1]]); M=(R@np.vstack([M,[0,0,1]]))[:2]
    o=cv2.warpAffine(s,M,(W,H),flags=cv2.INTER_LINEAR); return o[...,:3],o[...,3:]
@functools.lru_cache(24)
def _half(n,mode): return cv2.resize(cutg(n,mode),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
def rim(a,col,dx,dy,w=9,g=1.):
    M=np.float32([[1,0,dx],[0,1,dy]]); s=cv2.warpAffine(cv2.GaussianBlur(a[...,0],(0,0),w),M,(W,H)); return (np.clip(a[...,0]-s,0,1)**1.3*g)[...,None]*col
def over(bg,l,a,k=1.): return bg*(1-a*k)+l*k
# ------------------------------------------------------------ type
@functools.lru_cache(64)
def font(sz,wt=800,wd=125,mono=False):
    f=ImageFont.truetype(HERE+('/assets/JetBrainsMono.ttf' if mono else '/assets/Archivo.ttf'),sz)
    ax=[a['name'] for a in f.get_variation_axes()]; f.set_variation_by_axes([wt] if len(ax)==1 else ([wt,wd] if b'eight' in ax[0] else [wd,wt])); return f
@functools.lru_cache(256)
def text(s,sz,wt=800,wd=125,tr=0.,mono=False):
    f=font(sz,wt,wd,mono); ws=[f.getlength(c) for c in s]; w=int(sum(ws)+tr*sz*(len(s)-1))+20; im=Image.new('L',(w,int(sz*1.3))); d=ImageDraw.Draw(im); x=10.
    for c,cw in zip(s,ws): d.text((x,sz*1.05),c,fill=255,font=f,anchor='ls'); x+=cw+tr*sz
    a=np.array(im); xs=np.where(a.any(0))[0]; return (a[:,xs[0]:xs[-1]+1] if len(xs) else a).astype(np.float32)/255
def stamp(img,m,x,y,col=WHITE,k=1.,ax=.5,ay=.5,s=1.):
    """draw alpha mask m, anchor (ax,ay) at x,y (sub-pixel)"""
    h,w=m.shape; M=np.float32([[s,0,x-ax*w*s],[0,s,y-ay*h*s]]); a=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)[...,None]*k; img*=1-a; img+=a*col; return a
@functools.lru_cache(8)
def letters():
    a=(255-cv2.imread(HERE+'/assets/peach_logo.png',0)); ys,xs=np.where(a>127); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]; n,lab,st,_=cv2.connectedComponentsWithStats((a>127).astype(np.uint8))
    ids=sorted([i for i in range(1,n) if st[i,4]>5000],key=lambda i:st[i,0]); o=[]
    for i in ids: x,y,w,h,_=st[i]; o.append(cv2.resize(a[:,x:x+w].astype(np.float32)/255,None,fx=.8,fy=.8,interpolation=cv2.INTER_AREA))
    return o,cv2.resize(a.astype(np.float32)/255,None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA)
# ------------------------------------------------------------ light
@njit(fastmath=True,cache=True)
def _beams(o,P):
    h,w,_=o.shape
    for n in range(P.shape[0]):
        x0,y0,a,wd,r,g,b,ln=P[n]; ca,sa=np.cos(a),np.sin(a)
        for j in range(h):
            for i in range(w):
                x=(i-w*.5)/h-x0; y=(j-h*.5)/h-y0; u=x*ca+y*sa
                if u<=0: continue
                v=-x*sa+y*ca; q=wd*(.25+u*1.1); f=v/q; f=f*f
                if f>12: continue
                e=np.exp(-f)*np.exp(-u*ln)*min(u*12,1.); c=np.exp(-f*14)*e; q=max(r,g,b)*.22
                o[j,i,0]+=e*r+c*(r*1.5+q); o[j,i,1]+=e*g+c*(g*1.5+q); o[j,i,2]+=e*b+c*(b*1.5+q)
def beams(t,cols,n=12,y=-.62,spread=1.1,wd=.018,g=.5,seed=0,ln=.7,up=False):
    P=[]
    for k in range(n):
        a=np.pi/2+spread*np.sin(t*.55+k*.83+seed)*(.35+.65*abs(2*k/(n-1)-1)); a=-a if up else a; c=cols[k%len(cols)]*g
        P.append((1.75*(k/(n-1)-.5),-y if up else y,a,wd,c[0],c[1],c[2],ln))
    o=np.zeros((H//2,W//2,3),np.float32); _beams(o,np.array(P,np.float64)); return cv2.resize(o,(W,H))
def haze(t,k=1.,sp=60):
    x=int(t*sp)%1920; f=FBM[:,x:x+1920]; return cv2.resize(f,(W,H))[...,None]*k
def horizon(y,I,sw=.5,col=RED):
    """the breathing red field with a hard-soft horizon (from the kit's INTRO 1 film)"""
    d=(NY-y); m=1/(1+np.exp(np.clip(d*30,-40,40))); a=m*np.exp(np.clip(d*(1/sw),-9,0))*I; line=np.exp(-(d*90)**2)*np.exp(-(NX*1.1)**2)*I
    return a[...,None]*col*.95+line[...,None]*np.array([1,.35,.35],np.float32)*.8
def glow(x,y,r,col,I): return (np.exp(-((NX-x)**2+(NY-y)**2)/(r*r))*I)[...,None].astype(np.float32)*col
def rgbsplit(im,d,ang=0.):
    if d<.6: return im
    o=im.copy()
    for c,s in((0,1),(2,-1)): o[...,c]=cv2.warpAffine(im[...,c],np.float32([[1,0,s*d*np.cos(ang)],[0,1,s*d*np.sin(ang)]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
    return o
def slices(im,amt,seed):
    r=np.random.default_rng(seed); o=im.copy(); y=0
    while y<H:
        h=int(r.integers(14,130))
        if r.random()<.45: o[y:y+h]=np.roll(im[y:y+h],int(r.normal()*amt),1)
        y+=h
    return o
def logo3d(**k): o=chrome.render(SDF,SS,**k); return o[...,:3],o[...,3:]
# ------------------------------------------------------------ shots   f(b,l,n): b absolute beat, l local beat, n length
def fx(**k): return k
def s_horizon(b,l,n):
    I=smooth(l/5)*(.5+.5*np.cos((l%4)/4*2*np.pi-np.pi))*.75+.06*smooth(l/2)
    im=horizon(.10+.10*np.sin(l*.35),I,.42)*(.55+.9*haze(l,1,40))
    m=text('FROM JAPAN',34,600,125,.62+.10*l/8); stamp(im,m,W/2,H/2+12,WHITE,smooth((l-2.2)/1.2)*(1-smooth((l-7)/.9)))
    return im,fx(bloom=.9)
def circ(c,t0,sp,cx,cy,r,R0=290,R1=390,grade='red',cap=None,rot=0.,hold=None):
    def f(b,l,n):
        u=l/n; t=t0+l*.4*sp
        if hold and t<hold[0]: t=hold[1]
        x,y,rr=[(np.interp(t,v[0],v[1]) if isinstance(v,tuple) else v) for v in(cx,cy,r)]
        z=max((R0+(R1-R0)*u+26*punch(l*.25,14)),1)/rr
        src=clip(c,t)
        if z<1.25 or c!='V24': src=(src*FEATH).astype(np.uint8)
        im=GR[grade](cam(src,z,x,y,rot*(u-.5),edge=cv2.BORDER_CONSTANT))
        im=im*(np.clip(1.32-1.05*np.sqrt(NX**2+NY**2*1.2),.0,1)[...,None])
        if cap: stamp(im,text(cap,26,600,125,.55),W/2,H-92,WHITE,smooth(l/.35)*(1-smooth((l-n+.5)/.5))*.95)
        return im,fx(split=14*np.exp(-l*5),bloom=.7,flash=.22*np.exp(-l*6))
    return f
def s_closed(b,l,n):
    im=GR['red'](cam(clip('V24',4.46),1.18+.05*l/n,900,600))*(.16+.30*smooth(l/3))*(np.clip(1.25-1.1*np.sqrt(NX**2+NY**2),0,1)[...,None])
    return im+horizon(.55,.10*punch(l*.25,3),.3),fx(bloom=.6)
def s_hero(b,l,n):
    u=l/n; im=glow(.42,-.06,.44,RED,.42+.75*smooth(u*1.4)+.18*punch(b))*(.45+1.0*haze(b,1,70)); im+=beams(b*.7,[RED],7,g=.22*smooth(u*2),wd=.03)
    c,a=place('A13','red',1500+70*u,W*.735,70-20*u)
    sw=np.exp(-((NX+NY*.35-(.05+1.05*smooth(u*1.15)))*2.6)**2)[...,None]             # travelling key light
    lit=c*(.03+.95*sw+.85*smooth((u-.44)*3)); im=over(im,lit,a)+rim(a,np.array([1,.22,.25],np.float32),-10,3,10,1.1)
    if l>=4:
        q=l-4; k=ease(q/.8); x=150
        stamp(im,text('No.1',330,900,125,-.03),x-50*(1-k),430,WHITE,min(1,q*4),0,.5)
        for i,(s,sz,w) in enumerate((('FEMALE DJ IN JAPAN',46,800),('FRESH TOP20 DJANES AWARD 2022',23,500))):
            kk=ease((q-.35-.25*i)/.8); stamp(im,text(s,sz,w,125,.03 if i==0 else .12),x+6-40*(1-kk),632+62*i,WHITE,kk*(1 if i==0 else .75),0,.5)
    else:
        stamp(im,text('TO THE WORLD',34,600,125,.62),W*.30,H/2+12,WHITE,smooth(l/.6)*(1-smooth((l-3.2)/.7)))
    return im,fx(bloom=.8,split=9*punch(l*.25,16),shake=5*punch(l*.25,9))
def foot(c,t0,grade='red',sp=1.,z0=1.06,z1=1.14,cx=W/2,cy=H/2,rot=0.,sh=7,tx=None,fl=.0,sl=0):
    def f(b,l,n):
        u=l/n; im=GR[grade](cam(clip(c,t0+l*.4*sp),z0+(z1-z0)*u+.05*punch(b,9),cx,cy,rot*(1-u)))
        if sl and l<.16: im=slices(im,sl,int(b*FPB))
        if tx: tx(im,b,l,n)
        return im,fx(split=11*np.exp(-l*7),shake=sh*punch(b,9),bloom=.65,flash=fl*np.exp(-l*7))
    return f
def big(s,sub=None,sz=620,col=WHITE,b0=None,wd=125,subsz=44):
    def t(im,b,l,n):
        q=(b-b0) if b0 is not None else l; k=ease(q/.5,5); m=text(s,sz,900,wd,-.03); im*=.55
        stamp(im,m,W/2,H/2-(40 if sub else 0),col,1.,.5,.52,(1.22-.22*k)+.02*q)
        if sub: stamp(im,text(sub,subsz,700,125,.42),W/2,H/2+sz*.42+30,WHITE,smooth((q-.25)/.3))
    return t
def word(s,sz=300,col=WHITE):
    def t(im,b,l,n):
        m=text(s,sz,900,125,-.035); s0=min(1.,(W-150)/m.shape[1]); k=ease(l/.35,5)
        a=cv2.warpAffine(m,np.float32([[s0*(1.12-.12*k),0,W/2-m.shape[1]*s0*(1.12-.12*k)/2],[0,s0*(1.12-.12*k),H*.80-m.shape[0]*s0*.6]]),(W,H))[...,None]
        im[:]=im*(1-a)+(1-np.clip(im*1.0,0,1))*a*.0+a*col
    return t
def s_void(b,l,n):
    im=np.zeros((H,W,3),np.float32)
    if l<1: k=np.exp(-l*5); im+=glow(0,0,.05+.5*k,WHITE,k*.8)
    else:
        q=l-1; w=.012+1.1*q**3; im+=(np.exp(-(NY*(260-120*q))**2)*(np.abs(NX)<w)*(.35+.65*q))[...,None]*np.array([1,.55,.6],np.float32)
        if q>.88: im*=0
    return im,fx(bloom=.9,grain=.5)
def stage(b,cols,I=1.,seed=0,fl=0.):
    p=punch(b,3.2); im=beams(b,cols,13,g=(.20+.30*p)*I,seed=seed)*(.45+1.0*haze(b,1,90)); im+=glow(0,.12,.62,cols[0],(.13+.20*p)*I)
    im+=beams(b*1.3+2,[cols[-1]],7,y=-.6,g=.16*I,wd=.012,seed=4+seed,up=True); return im
def s_drop(b,l,n):
    im=stage(b,[RED,RED,WHITE*.55]); k=ease(l/.75,5); p=punch(b,5)
    d=5.75-4.7*(1-k)-.22*l/n*4-.28*p; ry=1.0*(1-k)*-1+.34*np.sin(l*.785+.0)*k; rx=.16*np.sin(l*.52+1)*k+.5*(1-k)
    kw=dict(rx=rx,ry=ry,dist=d,L=-1.6+l*.72,warm=.22)
    c,a=logo3d(cy=-.03,**kw); f=cv2.flip(np.dstack([c,a]),0); f=cv2.GaussianBlur(np.roll(f,int(H*.41),0),(0,0),7); f[:int(H*.6)]=0
    im+=f[...,:3]*np.clip(1-(NY-.16)*2.6,0,1)[...,None]*.30; im=over(im,c*(1.02+.25*p),a)
    return im,fx(split=26*np.exp(-l*4)+7*p,shake=30*np.exp(-l*2.5)+9*p,bloom=1.15,flash=1.0*np.exp(-l*6))
def s_star(n_,grade,cols,side,h=1560,y=40,bgc=None):
    def f(b,l,n):
        u=l/n; p=punch(b,5); im=stage(b,cols,1.25,seed=side+3)
        if bgc: im=im*.75+GR['red' if cols[0] is RED else 'pink'](cam(clip(bgc[0],bgc[1]+l*.4),1.1+.1*u))*(.22+.18*p)
        c,a=logo3d(rx=.05*side,ry=.30*side*(1-u*1.3),dist=4.75-.35*u-.15*p,cy=-.12,cx=0,L=side*(-1.0+l*.6),q=1.25,warm=.45); im=over(im,c*.92,a)
        k=ease(l/.6,4); c,a=place(n_,grade,h*(1.02+.05*u+.018*p),W/2+side*(1-k)*520+side*18*u,y-30*u)
        sh=cv2.GaussianBlur(a,(0,0),26)[...,None]; im*=1-.55*sh
        im=over(im,c,a)+rim(a,cols[0],-9*side,2,9,.85)+rim(a,PINK if cols[0] is RED else WHITE,10*side,2,9,.45)
        return im,fx(split=16*np.exp(-l*5)+5*p,shake=10*p,bloom=.5,flash=.45*np.exp(-l*6))
    return f
LET=[(RED,BLACK,'A13','full',1),(WHITE*.90,RED,'A10','full',-1),(BLACK,WHITE*.95,'A09','full',1),(PINK,BLACK,'A03','full',-1),(RED,WHITE*.95,'A01','full',1)]
def s_letter(i):
    bg,fc,who,gr,side=LET[i]
    def f(b,l,n):
        u=l/n; k=ease(l/.4,5); im=np.ones((H,W,3),np.float32)*bg*(1-.10*NY[...,None]*2); m=letters()[0][i]
        s=(H*1.22/m.shape[0])*(1.25-.25*k+.05*u+.02*punch(b,7)); stamp(im,m,W/2-side*(300+40*u),H*.55,fc,1.,.5,.5,s)
        c,a=place(who,gr,1500*(1.03+.05*u),W/2+side*(330+(1-k)*500),60-25*u)
        sh=cv2.warpAffine(cv2.GaussianBlur(a[...,0],(0,0),20),np.float32([[1,0,-side*34],[0,1,18]]),(W,H))[...,None]; im*=1-.38*sh; im=over(im,c,a)
        return im,fx(split=14*np.exp(-l*7),shake=9*punch(b,8),bloom=.18,vig=.25,flash=.0)
    return f
def s_mask(b,l,n):
    u=l/n; seq=[('V24',15.0),('V28',85.2),('V24',17.6),('V28',70.6)]; c,t=seq[int(l)%4]; im=full(cam(clip(c,t+(l%1)*.4),1.15),1.2,1.2)*1.25+.05
    m=letters()[1]; s=(W*.86/m.shape[1])*(1+.10*l+(7.5*max(0,(l-3.1)/.9)**3)); a=cv2.warpAffine(m,np.float32([[s,0,W/2-m.shape[1]*s*(.5)],[0,s,H/2-m.shape[0]*s*.47]]),(W,H),flags=cv2.INTER_LINEAR)[...,None]
    e=cv2.GaussianBlur(a,(0,0),24)[...,None]; return im*a+(1-a)*e*RED*.55,fx(split=10*punch(b,6),shake=8*punch(b,8),bloom=.7,flash=.3*np.exp(-l*7))
def s_breath(b,l,n):
    im=GR['red'](cam(clip('V24',18.79+min(l*.03,.05)),1.12+.10*l/n,1010,540))*(.75-.25*l/n); return im*np.clip(1.35-1.2*np.sqrt(NX**2+NY**2),0,1)[...,None],fx(bloom=.8)
def s_spin(b,l,n):
    im=stage(b,[PINK,RED,WHITE*.5],1.3,2); p=punch(b,5); c,a=logo3d(rx=.12*np.sin(b),ry=-1.15+1.15*ease(l/1.4,3)+.12*l,dist=5.1-.3*p,L=.4+l*1.3,warm=.3); im=over(im,c*1.05,a)
    return im,fx(split=12*p,shake=12*p,bloom=1.,flash=.4*np.exp(-l*6))
def s_clones(who,cols,grs):
    def f(b,l,n):
        im=stage(b,cols,1.2,5); p=punch(b,5); k=ease(l/.7,4)
        for d in(3,2,1):
            for sd in(-1,1):
                c,a=place(who,grs,1290-90*d,W/2+sd*d*300*k,120+46*d); im=over(im,c*(.62-.14*d),a,.95)
        c,a=place(who,'full',1520*(1+.03*l/n+.015*p),W/2,45); im*=1-.5*cv2.GaussianBlur(a,(0,0),24)[...,None]; im=over(im,c,a)+rim(a,cols[0],-9,2,9,.8)+rim(a,cols[0],9,2,9,.8)
        return im,fx(split=14*np.exp(-l*6)+4*p,shake=11*p,bloom=.5,flash=.35*np.exp(-l*7))
    return f
def s_final(b,l,n):
    k=ease(l/1.2,4); u=l/n; im=horizon(.27,.55*np.exp(-l*.38)+.10,.16)*(.6+.8*haze(b*.4,1,40)); im+=beams(b*.35,[RED],9,g=.34*np.exp(-l*.8),wd=.03)
    c,a=logo3d(rx=.35*(1-k),ry=0.,dist=6.1-3.0*(1-k)+.45*u,L=-1.9+4.2*smooth(u*.95),cy=-.02,warm=.25,q=2.); im=over(im,c*1.05,a)
    im*=1-smooth((l-6.2)/1.5); return im,fx(split=24*np.exp(-l*3.5),shake=26*np.exp(-l*2.2),bloom=1.05,flash=.95*np.exp(-l*5))
def poster(who,bg,gr,side):
    def f(b,l,n):
        im=np.ones((H,W,3),np.float32)*bg; m=letters()[1]; s=W*.955/m.shape[1]
        for r in(-1,0,1): stamp(im,m,W/2,H*.5+r*m.shape[0]*s*1.12-side*50*(l-.5),BLACK if bg is not BLACK else RED,1.,.5,.5,s)
        c,a=place(who,gr,1560+60*l,W/2,40); return over(im,c,a),fx(split=16*np.exp(-l*12),shake=9*punch(b*2,8),bloom=.15,vig=.25)
    return f
def seq(items,step):
    def f(b,l,n):
        i=min(int(l/step),len(items)-1); return items[i](b,l-i*step,step)
    return f
V=foot
WX,WY,WR=([66.583,66.75,66.917,67.083],[232,572,700,928]),([66.583,66.75,66.917,67.083],[500,532,548,572]),([66.583,66.75,66.917,67.083],[540,532,512,484])
SHOTS=[(0,8,s_horizon),(8,12,s_closed),
 (12,16,circ('V24',4.56,.9,945,573,223,250,330,cap='THAILAND')),
 (16,20,circ('V23',40.2,1,972,557,241,cap='SINGAPORE')),
 (20,24,circ('V27',.10,.62,([0,.5,1,1.4],[941,898,867,860]),([0,.5,1,1.4],[483,446,483,470]),([0,.5,1,1.4],[359,433,600,760]),cap='HONG KONG')),
 (24,28,circ('V23',90.9,.8,975,486,320,300,420,cap='TAIWAN')),
 (28,32,circ('V28',66.75,.205,WX,WY,WR,500,690,cap='PHILIPPINES')),
 (32,40,s_hero),
 (40,43,V('V28',30.35,'mono',1.0,fl=.25)),(43,44,V('V28',32.05,'red',1.,1.12,1.3,cy=420)),
 (44,45.5,V('V28',44.10,'red',.9)),(45.5,46.5,V('V28',42.0,'mono',1.,1.05,1.2)),(46.5,48,V('V28',56.62,'red',1.1,1.05,1.2)),
 (48,50,V('V24',15.0,'red',1.,tx=big('12','COUNTRIES',b0=48),fl=.3)),(50,52,V('V23',110.7,'red',1.,1.1,1.2,tx=big('12','COUNTRIES',b0=48))),
 (52,54,V('V24',7.7,'mono',1.,tx=big('No.16','DJANEMAG ASIA TOP50 2023',470,RED,b0=52,subsz=38),fl=.2)),(54,56,V('V24',8.7,'mono',1.,tx=big('No.16','DJANEMAG ASIA TOP50 2023',470,RED,b0=52,subsz=38))),
 (56,60,seq([V('V24',.62,'red',.4,sl=120),V('V28',60.0,'mono',z0=1.1),V('V23',70.45,'red'),V('V24',13.5,'mono'),V('V28',71.2,'red'),V('V29',28.0,'mono'),V('V28',69.1,'red',sl=200),V('V23',73.4,'mono')],.5)),
 (60,62,V('V28',73.52,'red',.93,1.0,1.35,sh=12)),(62,64,s_void),
 (64,72,s_drop),(72,76,s_star('A13','full',[RED,RED,WHITE*.5],1,bgc=('V29',13.6))),(76,80,s_star('A10','full',[PINK,RED,WHITE*.5],-1,bgc=('V23',86.2))),
 (80,81,V('V24',13.45,'full',fl=.3)),(81,82,V('V24',14.2,'full',rot=4)),(82,84,V('V24',15.0,'full',1.,1.02,1.2)),
 (84,86,V('V24',16.13,'full',1.1,tx=word('BIGROOM TECHNO'))),(86,88,V('V24',17.35,'full',.95,rot=-3)),
 (88,90,V('V28',75.6,'full',1.6,tx=word('HARD TECHNO'))),(90,92,V('V28',82.6,'full',1.7)),
 (92,94,V('V28',85.1,'full',1.8,tx=word('HARDSTYLE'))),(94,95,V('V28',86.8,'full',1.2)),(95,96,seq([V('V28',73.75,'full',1.),V('V24',18.0,'full')],.5)),
 *[(96+2*i,98+2*i,s_letter(i)) for i in range(5)],(106,110,s_mask),(110,112,s_breath),
 (112,114,V('V24',19.0,'full',1.1,1.0,1.08,fl=.8,sh=16)),(114,116,s_spin),(116,118,s_clones('A09',[PINK,RED],'pink')),(118,119,V('V24',17.9,'full',1.)),(119,120,V('V28',84.98,'full',1.5,1.15,1.35,cy=460)),
 (120,122,s_clones('A13',[RED,RED],'red')),(122,123,V('V28',65.6,'full',1.)),(123,124,V('V24',15.5,'full',1.)),
 (124,128,seq([poster('A10',RED,'mono',1),poster('A01',WHITE*.88,'mono',-1),poster('A03',PINK,'mono',1),poster('A13',BLACK,'full',-1),],1.)),
 (128,136,s_final)]
# ------------------------------------------------------------ finishing
def frame(n):
    b=n/FPB; s=next(s for s in SHOTS if s[0]<=b<s[1]); im,p=s[2](b,b-s[0],s[1]-s[0]); im=im.astype(np.float32)
    sh=p.get('shake',0)
    if sh>.5:
        r=np.random.default_rng(n//2); d=r.normal(size=2)*sh*.6; z=1+abs(sh)*.0016; M=np.float32([[z,0,W/2*(1-z)+d[0]],[0,z,H/2*(1-z)+d[1]]]); im=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REFLECT_101)
    im=rgbsplit(im,p.get('split',0))
    k=p.get('bloom',.6); sm=cv2.resize(np.maximum(im-.58,0),(W//4,H//4),interpolation=cv2.INTER_AREA); g=cv2.GaussianBlur(sm,(0,0),5)*.55+cv2.GaussianBlur(cv2.resize(sm,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),5).repeat(4,0).repeat(4,1)[:H//4,:W//4]*.75 if H//16*4==H//4 else None
    if g is None:
        t=cv2.GaussianBlur(cv2.resize(sm,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),5); g=cv2.GaussianBlur(sm,(0,0),5)*.55+cv2.resize(t,(W//4,H//4),interpolation=cv2.INTER_CUBIC)*.75
    im=im+cv2.resize(g,(W,H))*k; v=p.get('vig',1.); im*=1-(1-VIG)*v
    f=p.get('flash',0)
    if f>.01: f=min(f,1); im=im*(1-.6*f)+np.array([f,f*(.10+.85*f),f*(.14+.81*f)],np.float32)
    r=np.random.default_rng(n); G=GRAIN[n%3]; x,y=r.integers(0,64,2); im+=G[y:y+H,x:x+W,None]*(.016*p.get('grain',1.)+.018*np.clip(im.mean(2,keepdims=True),0,.5))
    im=np.where(im>.85,.85+.15*np.tanh((im-.85)/.15),im); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    m=sys.argv[2]
    if m=='still':
        fs=[cv2.resize(frame(int(round(float(b)*FPB))),(640,360),interpolation=cv2.INTER_AREA) for b in sys.argv[4:]]
        for f,b in zip(fs,sys.argv[4:]): cv2.putText(f,b,(8,24),0,.7,(255,255,0),2)
        while len(fs)%3: fs.append(fs[0]*0)
        cv2.imwrite(sys.argv[3],cv2.cvtColor(np.vstack([np.hstack(fs[i:i+3]) for i in range(0,len(fs),3)]),cv2.COLOR_RGB2BGR))
    else:
        a,b=int(sys.argv[3]),int(sys.argv[4])
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','medium','-crf','14','-threads','2','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-g','60',sys.argv[5]],stdin=subprocess.PIPE)
        for n in range(a,b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); sys.exit(p.wait())
