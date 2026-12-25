"""DJ PEACH opening movie, 3840x2160 / 60fps / 54.4s. 150 BPM -> 1 beat = 24 frames exactly.
WORK dir holds fr/<clip>/NNNNN.jpg (prep.sh) and mat/<photo>.png (matte.py).
  python3 render.py WORK still OUT.png 12.5 40 ...   (beats)
Coordinates are virtual 1920x1080; env RS=1|2 sets the output scale (2 = 4K, default).
  python3 render.py WORK range F0 F1 OUT.mp4"""
import sys,os,subprocess,functools
import numpy as np, cv2
from numba import njit
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(__file__)); import chrome
cv2.setNumThreads(1)
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK=sys.argv[1]
S=float(os.environ.get('RS','2')); W,H,FPS,FPB=1920,1080,60,24; PW,PH=int(W*S),int(H*S); TOTAL=34*4*FPB
RED=np.array([.93,.02,.10],np.float32); PINK=np.array([1.,.16,.46],np.float32); WHITE=np.array([1,1,1],np.float32); BLACK=WHITE*0
CF={'V23':24,'V29':30}
SDF,SS=chrome.load_sdf(HERE+'/assets/peach_logo.png')
clamp=lambda x,a=0.,b=1.: max(a,min(b,x))
def ease(x,p=4): return 1-(1-clamp(x))**p
def smooth(x): x=clamp(x); return x*x*(3-2*x)
def punch(b,k=6.): return float(np.exp(-(b%1)*k))             # beat envelope
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32)/np.float32(S); NX=(xx-W/2)/H; NY=(yy-H/2)/H
VIG=(1-.62*np.clip((NX**2*.75+NY**2*1.25),0,1)).astype(np.float32)
_r=np.random.default_rng(3); GRAIN=[(lambda g:g/g.std())(cv2.GaussianBlur(_r.standard_normal((PH+64,PW+64)).astype(np.float32),(0,0),.45*S+.2)) for _ in range(2)]
BGR=lambda x:np.asarray(x,np.float32)
def _fbm():
    o=np.zeros((720,1920),np.float32)
    for k in range(6):
        g=_r.standard_normal((720>>(7-k) or 3,(1920>>(7-k)) or 3)).astype(np.float32); o+=cv2.resize(g,(1920,720),interpolation=cv2.INTER_CUBIC)*.62**k
    o-=o.min(); return o/o.max()
FBM=_fbm(); FBM=np.hstack([FBM,FBM[:,::-1]])
# ------------------------------------------------------------ sources
@functools.lru_cache(8)
def _jpg(c,i):
    im=cv2.imread(f'{WORK}/fr/{c}/{i:05d}.jpg')
    if im is None: raise FileNotFoundError(f'{c} {i}')
    return cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
def clip(c,t): return _jpg(c,int(t*CF[c]+1e-3))
@functools.lru_cache(4)
def still(n):
    im=cv2.cvtColor(cv2.imread(f'{WORK}/live/{n}.jpg'),cv2.COLOR_BGR2RGB); im=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
    b=cv2.GaussianBlur(im,(0,0),2.2); return cv2.addWeighted(im,1.35,b,-.35,0)
def cam(im,z=1.,cx=W/2,cy=H/2,rot=0.,dx=0.,dy=0.,edge=cv2.BORDER_REFLECT_101):
    """put source point (cx,cy) at screen centre+(dx,dy), scaled by z"""
    M=cv2.getRotationMatrix2D((cx,cy),rot,z*S); M[0,2]+=PW/2-cx+dx*S; M[1,2]+=PH/2-cy+dy*S
    return cv2.warpAffine(im,M,(PW,PH),flags=cv2.INTER_CUBIC if z*S>1.3 else cv2.INTER_LINEAR,borderMode=edge)
def lut(stops):
    x=np.linspace(0,1,256); p=[s[0] for s in stops]; return np.stack([np.interp(x,p,[s[1][k] for s in stops]) for k in range(3)],1).astype(np.float32)
L_RED=lut([(0,(0,0,0)),(.18,(.035,0,.004)),(.5,(.55,0,.045)),(.78,(.97,.07,.12)),(1,(1,.80,.78))])
L_MONO=lut([(0,(0,0,0)),(.2,(.03,.03,.033)),(.55,(.42,.41,.42)),(1,(1,.98,.98))])
L_PINK=lut([(0,(.01,0,.01)),(.3,(.22,0,.09)),(.6,(.93,.06,.36)),(.85,(1,.5,.68)),(1,(1,.95,.96))])
def norm(g,lo=2,hi=99.3):
    s=g[::8,::8]; a,b=np.percentile(s,(lo,hi)); return np.clip((g.astype(np.float32)-a)*(255/max(b-a,60)),0,255).astype(np.uint8)
def duo(im,L,auto=True):
    g=im if im.ndim==2 else cv2.cvtColor(im,cv2.COLOR_RGB2GRAY); return L[norm(g) if auto else g]
@njit(fastmath=True,cache=True)
def full(im,sat=1.12,con=1.12):
    h,w,_=im.shape; o=np.empty((h,w,3),np.float32)
    for j in range(h):
        for i in range(w):
            r,g,b=im[j,i,0]/255,im[j,i,1]/255,im[j,i,2]/255; m=(r+g+b)/3
            o[j,i,0]=min(max((m+(r-m)*sat-.5)*con+.47,0.),1.); o[j,i,1]=min(max((m+(g-m)*sat-.5)*con+.47,0.),1.); o[j,i,2]=min(max(((m+(b-m)*sat-.5)*con+.47)*.95,0.),1.)
    return o
L_G=np.clip((np.arange(256)/255.)**.60*1.28-.05,0,1).astype(np.float32)
GR={'club':lambda i:L_G[i],'red':lambda i:duo(i,L_RED),'mono':lambda i:duo(i,L_MONO),'pink':lambda i:duo(i,L_PINK),'full':full}
# ------------------------------------------------------------ cutouts (faces and bodies stay untouched: light and colour only)
@functools.lru_cache(1)
def cut(n):
    hi=f'{WORK}/hi/{n}.png'; a=np.array(Image.open(hi if S>1 and os.path.exists(hi) else f'{WORK}/mat/{n}.png')).astype(np.float32)/255; al=np.clip((a[...,3]-.06)/.88,0,1); rgb=a[...,:3]
    core=(al>.97).astype(np.float32); core=cv2.erode(core,np.ones((5,5))); num=cv2.blur(rgb*core[...,None],(31,31)); den=cv2.blur(core,(31,31))[...,None]
    F=np.where(den>.01,num/np.maximum(den,.01),rgb); k=cv2.GaussianBlur(core,(0,0),1.5)[...,None]; rgb=rgb*k+F*(1-k)*.92+rgb*0
    ys,xs=np.where(al>.5); y0,x0,x1=max(ys.min()-20,0),max(xs.min()-20,0),xs.max()+20
    y1=y0+int((len(al)-y0)*.80); return rgb[y0:y1,x0:x1].copy(),al[y0:y1,x0:x1].copy()
@functools.lru_cache(3)
def cutg(n,mode):
    rgb,al=cut(n)
    if mode=='full': c=np.clip(rgb,0,1)**1.12*.93
    else: c=duo((np.clip(rgb,0,1)*255).astype(np.uint8),{'red':L_RED,'mono':L_MONO,'pink':L_PINK}[mode],False)
    return np.dstack([c*al[...,None],al]).astype(np.float32)
def place(n,mode,h,x,y,rot=0.,flip=False):
    """h = pixel height of the cutout, (x,y) = where its top-centre lands. -> premultiplied layer, alpha"""
    h*=S*.80; x*=S; y*=S; s=cutg(n,mode); ih,iw=s.shape[:2]; k=h/ih                       # cut() keeps the top 80%
    if k<.6: s=_half(n,mode); ih,iw=s.shape[:2]; k=h/ih
    M=np.array([[k*(-1 if flip else 1),0,x+(k*iw/2 if flip else -k*iw/2)],[0,k,y]],np.float64)
    if rot: R=np.vstack([cv2.getRotationMatrix2D((x,y+h*.4),rot,1),[0,0,1]]); M=(R@np.vstack([M,[0,0,1]]))[:2]
    o=np.clip(cv2.warpAffine(s,M,(PW,PH),flags=cv2.INTER_CUBIC if k>1.15 else cv2.INTER_LINEAR),0,1); return o[...,:3],o[...,3:]
@functools.lru_cache(4)
def _half(n,mode): return cv2.resize(cutg(n,mode),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
def soft(a,sg):
    q=max(int(sg*S/4),1); m=cv2.resize(a[...,0] if a.ndim==3 else a,(PW//q,PH//q),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(m,(0,0),sg*S/q),(PW,PH))
def rim(a,col,dx,dy,w=9,g=1.):
    M=np.float32([[1,0,dx*S],[0,1,dy*S]]); s=cv2.warpAffine(soft(a,w),M,(PW,PH)); return (np.clip(a[...,0]-s,0,1)**1.3*g)[...,None]*col
@njit(fastmath=True,cache=True)
def _over(b,l,a,k,g):
    h,w,_=b.shape; o=np.empty((h,w,3),np.float32)
    for j in range(h):
        for i in range(w):
            q=1-a[j,i,0]*k
            for c in range(3): o[j,i,c]=b[j,i,c]*q+l[j,i,c]*k*g
    return o
def over(bg,l,a,k=1.,g=1.): return _over(bg.astype(np.float32),l,a,k,g)
# ------------------------------------------------------------ type
@functools.lru_cache(64)
def font(sz,wt=800,wd=125,mono=False):
    f=ImageFont.truetype(HERE+('/assets/JetBrainsMono.ttf' if mono else '/assets/Archivo.ttf'),sz)
    ax=[a['name'] for a in f.get_variation_axes()]; f.set_variation_by_axes([wt] if len(ax)==1 else ([wt,wd] if b'eight' in ax[0] else [wd,wt])); return f
@functools.lru_cache(256)
def text(s,sz,wt=800,wd=125,tr=0.,mono=False):
    sz=int(sz*S); f=font(sz,wt,wd,mono); ws=[f.getlength(c) for c in s]; w=int(sum(ws)+tr*sz*(len(s)-1))+20; im=Image.new('L',(w,int(sz*1.3))); d=ImageDraw.Draw(im); x=10.
    for c,cw in zip(s,ws): d.text((x,sz*1.05),c,fill=255,font=f,anchor='ls'); x+=cw+tr*sz
    a=np.array(im); xs=np.where(a.any(0))[0]; return (a[:,xs[0]:xs[-1]+1] if len(xs) else a).astype(np.float32)/255
def stamp(img,m,x,y,col=WHITE,k=1.,ax=.5,ay=.5,s=1.,vs=False):
    """draw alpha mask m, anchor (ax,ay) at x,y (sub-pixel)"""
    if vs: s*=S
    x*=S; y*=S; h,w=m.shape; M=np.float32([[s,0,x-ax*w*s],[0,s,y-ay*h*s]]); a=cv2.warpAffine(m,M,(PW,PH),flags=cv2.INTER_LINEAR)
    y0,y1=max(int(y-ay*h*s)-2,0),min(int(y+(1-ay)*h*s)+3,PH); x0,x1=max(int(x-ax*w*s)-2,0),min(int(x+(1-ax)*w*s)+3,PW)
    if y1>y0 and x1>x0: q=a[y0:y1,x0:x1,None]*k; img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*(1-q)+q*col
    return a[...,None]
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
    o=np.zeros((540,960,3),np.float32); _beams(o,np.array(P,np.float64)); return cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC)
def haze(t,k=1.,sp=60):
    x=int(t*sp)%1920; f=FBM[:,x:x+1920]; return cv2.resize(f,(PW,PH))[...,None]*k
def horizon(y,I,sw=.5,col=RED):
    """the breathing red field with a hard-soft horizon (from the kit's INTRO 1 film)"""
    d=(NY-y); m=1/(1+np.exp(np.clip(d*30,-40,40))); a=m*np.exp(np.clip(d*(1/sw),-9,0))*I; line=np.exp(-(d*90)**2)*np.exp(-(NX*1.1)**2)*I
    return a[...,None]*col*.95+line[...,None]*np.array([1,.35,.35],np.float32)*.8
def glow(x,y,r,col,I): return (np.exp(-((NX-x)**2+(NY-y)**2)/(r*r))*I)[...,None].astype(np.float32)*col
def rgbsplit(im,d,ang=0.):
    """lens-style fringing: grows towards the frame edge, leaves the centre (faces) clean"""
    if d<.6: return im
    o=im.copy()
    for c,k in((0,1),(2,-1)): z=1+k*d/820; o[...,c]=cv2.warpAffine(im[...,c],np.float32([[z,0,PW/2*(1-z)],[0,z,PH*.40*(1-z)]]),(PW,PH),borderMode=cv2.BORDER_REPLICATE)
    return o
def slices(im,amt,seed):
    r=np.random.default_rng(seed); o=im.copy(); y=0
    while y<PH:
        h=int(r.integers(14,130)*S)
        if r.random()<.45: o[y:y+h]=np.roll(im[y:y+h],int(r.normal()*amt*S),1)
        y+=h
    return o
def zoomblur(im,z):
    o=im.copy()
    for k in(1,2,3,4): e=1+z*k/4; o+=cv2.warpAffine(im,np.float32([[e,0,PW/2*(1-e)],[0,e,PH/2*(1-e)]]),(PW,PH))
    return o/5
_p=np.random.default_rng(11); PT=_p.uniform(-1,1,(520,3)); PS=_p.uniform(.4,1,520); PV=_p.uniform(-1,1,(520,2))
def sparks(t,cols,n=260,g=1.,burst=None,sp=.16,sz=1.):
    """embers with real depth: near ones go out of focus. burst = seconds since an explosion"""
    h,w=540,960; near=np.zeros((h,w,3),np.float32); far=np.zeros((h,w,3),np.float32)
    for i in range(n):
        x,y,z=PT[i]
        if burst is None: z=(z*.5+.5-t*sp*PS[i])%1*2.2+.25; x=x*2.2+.12*np.sin(t*.8+i); y=((y+1-t*.10*PS[i])%2-1)*1.4
        else: e=(1-np.exp(-burst*2.6))*1.5; q=np.hypot(x,y)+.05; x,y,z=x/q*e*PS[i]*1.6+PV[i,0]*.1,y/q*e*PS[i]+PV[i,1]*.1+.25*burst**2,.5+(z+1)*.7
        u,v=x/z*h*.62+w/2,y/z*h*.62+h/2
        if not(-20<u<w+20 and -20<v<h+20): continue
        r=sz/z*PS[i]; c=np.array(cols[i%len(cols)])*g*(.5+.5*np.sin(t*5*PS[i]+i))*min(1,(2.4-z)*2)
        if r>1.7: cv2.circle(near,(int(u*8),int(v*8)),int(r*r*2.2*8),(c*.16).tolist(),-1,cv2.LINE_AA,3)
        else: cv2.circle(far,(int(u*8),int(v*8)),int(max(r,.7)*8),c.tolist(),-1,cv2.LINE_AA,3)
    return cv2.resize(far+cv2.GaussianBlur(near,(0,0),1.6),(PW,PH),interpolation=cv2.INTER_CUBIC)
@njit(fastmath=True,cache=True)
def _dots(g,cell,out):
    c,sn=.7071,.7071; h,w=g.shape
    for j in range(h):
        for i in range(w):
            u=(i*c+j*sn)/cell; v=(-i*sn+j*c)/cell; fu=u-np.floor(u)-.5; fv=v-np.floor(v)-.5
            cu,cv=(np.floor(u)+.5)*cell,(np.floor(v)+.5)*cell; x=min(max(int(cu*c-cv*sn),0),w-1); y=min(max(int(cu*sn+cv*c),0),h-1)
            r=.72*np.sqrt(g[y,x]); d=(r-np.sqrt(fu*fu+fv*fv))*cell+.5; out[j,i]=min(max(d,0.),1.)
def halftone(im,ink,paper,cell=5.,mix=1.,gam=1.):
    g=norm(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)).astype(np.float32)/255; g=g**gam; o=np.empty_like(g); _dots(cv2.GaussianBlur(g,(0,0),cell*S*.35),cell*S,o); o=(o*mix+g*(1-mix))[...,None]; return paper*(1-o)+ink*o
def logo3d(**k):
    k['q']=k.get('q',1.5)*(1. if S==1 else .8); o=chrome.render(SDF,SS,W=PW,H=PH,**k); return o[...,:3],o[...,3:]
# ------------------------------------------------------------ shots   f(b,l,n): b absolute beat, l local beat, n length
def fx(**k): return k
def dim(r0=1.32,k=1.05): return np.clip(r0-k*np.sqrt(NX**2+NY**2*1.2),0,1)[...,None]
def cap(im,s,l,n): stamp(im,text(s,26,600,125,.55),W/2,H-92,WHITE,smooth(l/.35)*(1-smooth((l-n+.5)/.5))*.95)
def s_horizon(b,l,n):
    I=smooth(l/5)*(.5+.5*np.cos((l%4)/4*2*np.pi-np.pi))*.75+.06*smooth(l/2)
    im=horizon(.10+.10*np.sin(l*.35),I,.42)*(.55+.9*haze(l,1,40))+sparks(b*.4,[RED,(1,.4,.4)],120,.5*smooth(l/4))
    stamp(im,text('FROM JAPAN',34,600,125,.68),W/2,H/2+12,WHITE,smooth((l-2.2)/1.2)*(1-smooth((l-7)/.9)),s=1+.012*l)
    return im,fx(bloom=.9)
def s_sun(b,l,n):
    """a red sun comes up behind her silhouette"""
    u=l/n; y=.42-.52*ease(u*1.15,2); d=np.sqrt(NX**2+(NY-y)**2); R=.36+.02*punch(l*.25,6)
    im=((np.clip((R-d)*H*S/3,0,1)*(.95-.55*np.clip((NY-y)/R,0,1))+np.exp(-np.maximum(d-R,0)*7)*.30)*(.25+.75*smooth(u*2.5)))[...,None]*RED*(.75+.6*haze(b,1,50))
    c,a=place('A10','red',1500*(1.04-.04*u),W/2+10,95-15*u); im=over(im,c*.035,a)+rim(a,np.array([1,.20,.22],np.float32),-7,4,8,1.0*smooth(u*2))+rim(a,np.array([1,.20,.22],np.float32),7,4,8,1.0*smooth(u*2))
    return im+sparks(b*.4,[RED,(1,.4,.4)],160,.7*smooth(u*2)),fx(bloom=.6)
@functools.lru_cache(1)
def hisdf():
    """finer distance field for the macro shots, and the centre of every letter (unit = logo height)"""
    d,h=chrome.load_sdf(HERE+'/assets/peach_logo.png',h=900,pad=225,sig=4.)
    n,_,st,_=cv2.connectedComponentsWithStats((d<0).astype(np.uint8)); k=sorted([st[i] for i in range(1,n) if st[i,4]>9000],key=lambda q:q[0]); return d,h,[((q[0]+q[2]/2)-d.shape[1]/2)/h for q in k]
def macro(tx,ty,rx,ry,dist,L,rz=0.,warm=1.,q=1.25):
    """camera on a point (tx,ty) of the chrome logo"""
    d,h,_=hisdf(); cb,sb,ca,sa,cc,sc=np.cos(rx),np.sin(rx),np.cos(ry),np.sin(ry),np.cos(rz),np.sin(rz)
    x,y,z=tx,ty,-chrome.DEPTH; x,z=ca*x+sa*z,-sa*x+ca*z; y,z=cb*y-sb*z,sb*y+cb*z; x,y=cc*x-sc*y,sc*x+cc*y; D=dist-z; f=1.6      # object -> world, then keep that point centred
    o=chrome.render(d,h,rx,ry,D,-x/(dist)*f,-y/(dist)*f,L,warm,rz,W=PW,H=PH,q=q*(1. if S==1 else .8),foc=f); return o[...,:3],o[...,3:]
MAC=[dict(o=(-.10,-.10),d=(.16,.10),rx=(-.30,-.16),ry=(.62,.34),rz=(-.10,-.03),z=(1.55,1.95)),dict(o=(.10,.12),d=(-.18,-.12),rx=(.36,.20),ry=(-.55,-.30),rz=(.08,.02),z=(1.50,1.90)),
     dict(o=(0,.16),d=(0,-.18),rx=(-.52,-.22),ry=(.20,-.12),rz=(0,0),z=(1.70,2.0)),dict(o=(-.14,0),d=(.14,.02),rx=(.10,.22),ry=(.78,.42),rz=(.12,.03),z=(1.50,1.95)),dict(o=(.05,.0),d=(-.05,-.0),rx=(.24,0),ry=(-.52,0),rz=(-.06,0),z=(1.75,1.95))]
def s_macro(i,capt,rush=0.):
    """one letter, one country: a light crawls over the chrome"""
    m=MAC[i]
    def f(b,l,n):
        u=l/n; k=smooth(u); g=lambda v:v[0]+(v[1]-v[0])*(.75*u+.25*k); x0=hisdf()[2][i]; q=smooth((l-n+1.3)/1.3)**2*rush
        c,a=macro(x0+(m['o'][0]+m['d'][0]*u)*(1-q),(m['o'][1]+m['d'][1]*u)*(1-q)-.33*q,g(m['rx']),g(m['ry']),g(m['z'])*(1-.03*punch(b,9))*(1-.90*q),-2.0+4.0*u+.5*i,g(m['rz']))
        I=.62+.38*punch(b,4); im=glow(0,.05,.75,RED,.10+.10*punch(b,4))*(.4+1.1*haze(b,1,60)); im=over(im,c*I,a)*dim(1.30,.80)+sparks(b*.4+i,[RED,(1,.5,.45)],90,.8)
        im*=1-.80*np.exp(-((NY-.415)/.06)**2-(NX/.40)**2)[...,None]; cap(im,capt,l,n); im+=glow(.15,-.02,.12+.6*q,RED,1.1*q)*(.6+.7*haze(b,1,60)) if rush else 0
        return im,fx(split=12*np.exp(-l*5),bloom=.75,flash=.18*np.exp(-l*6),zb=.05*np.exp(-l*6)+(.10*smooth((l-n+1)/1) if rush else 0))
    return f
def s_race(b,l,n):
    """flat out along the logo, from P to H, into the light"""
    u=l/n; c_=hisdf()[2]; x=c_[0]-.5+(c_[4]-c_[0]+.6)*u**1.7; c,a=macro(x,.05*np.sin(b*3),.10,.95-.25*u,1.45-.25*u,-1.2+5*u,-.12+.1*u)
    im=over(glow(0,0,.8,RED,.22)*(.4+1.1*haze(b,1,300)),c,a); v=u**1.5; im=cv2.blur(im,(int(1+2*int(40*v*S)),1)); rushlight(im,b,l,n); return im,fx(split=16*u,shake=5+16*u,bloom=.8,zb=.05+.10*u)
def s_hero(b,l,n):
    u=l/n; im=glow(.42,-.06,.44,RED,.42+.75*smooth(u*1.4)+.18*punch(b))*(.45+1.0*haze(b,1,70)); im+=beams(b*.7,[RED],7,g=.22*smooth(u*2),wd=.03)
    c,a=place('A13','red',1500+70*u,W*.735,70-20*u); sw=np.exp(-((NX+NY*.35-(.05+1.05*smooth(u*1.15)))*2.6)**2)[...,None]
    im=over(im,c*(.03+.95*sw+.85*smooth((u-.44)*3)),a)+rim(a,np.array([1,.22,.25],np.float32),-10,3,10,1.1)+sparks(b*.4,[RED,(1,.5,.45)],220,.8)
    if l>=4:
        q=l-4; k=ease(q/.8); x=150; stamp(im,text('No.1',330,900,125,-.03),x-50*(1-k),430,WHITE,min(1,q*4),0,.5)
        for i,(s,sz,w) in enumerate((('FEMALE DJ IN JAPAN',46,800),('FRESH TOP20 DJANES AWARD 2022',23,500))):
            kk=ease((q-.35-.25*i)/.8); stamp(im,text(s,sz,w,125,.03 if i==0 else .12),x+6-40*(1-kk),632+62*i,WHITE,kk*(1 if i==0 else .75),0,.5)
    else: stamp(im,text('TO THE WORLD',34,600,125,.62),W*.30,H/2+12,WHITE,smooth(l/.6)*(1-smooth((l-3.2)/.7)))
    return im,fx(bloom=.7,split=9*punch(l*.25,16),shake=5*punch(l*.25,9))
def foot(c,ts,grade='red',sp=1.,z0=1.06,z1=1.14,cx=W/2,cy=H/2,rot=0.,sh=7,tx=None,fl=0.,sl=0,g=1.,hold=0.):
    """real footage. ts list + hold: step through hand-picked frames on the beat"""
    def f(b,l,n):
        u=l/n; t=ts[min(int(l/hold),len(ts)-1)] if hold else ts+l*.4*sp; q=(l%hold) if hold else l
        im=GR[grade](cam(clip(c,t),z0+(z1-z0)*u+.05*np.exp(-q*9),cx,cy,rot*(1-u)))*g
        if sl and l<.16: im=slices(im,sl,int(b*FPB))
        if tx: tx(im,b,l,n)
        return im,fx(split=11*np.exp(-q*7),shake=sh*punch(b,9),bloom=.6,flash=fl*np.exp(-l*7),zb=.045*np.exp(-q*8))
    return f
def photo(n_,x,y,z,z1=None,grade='red',y1=None,ht=0.,rot=0.,tx=None,fl=0.,g=1.,sl=0):
    """a live photograph (2x plate coords x,y), optionally as a screen print"""
    def f(b,l,n):
        u=l/n; src=cam(still(n_),z+((z1 or z*1.08)-z)*u+z*.04*np.exp(-l*9),x,y+((y1 or y)-y)*smooth(u*1.15),rot*(1-u*.5))
        if ht: ink,pap={'red':(RED,BLACK),'mono':(WHITE*.93,BLACK),'paper':(BLACK,RED)}[grade]; im=halftone(src if grade!='paper' else 255-src,ink,pap,ht,.92,1.25)
        else: im=full(src,1.12,1.16) if grade=='full' else GR[grade](src)
        im=im*g
        if sl and l<.16: im=slices(im,sl,int(b*FPB))
        if tx: tx(im,b,l,n)
        return im,fx(split=12*np.exp(-l*7),shake=8*punch(b,9),bloom=.4 if ht else .5,flash=fl*np.exp(-l*7),zb=.05*np.exp(-l*8))
    return f
def rushlight(im,b,l,n): u=l/n; im+=glow(0,-.05,.03+.75*u**2.2,np.array([1,.55,.55],np.float32),1.7*u**1.6)
def big(s,sub=None,sz=620,col=WHITE,b0=0,subsz=44,k0=.55):
    def t(im,b,l,n):
        q=b-b0; k=ease(q/.5,5); im*=k0; stamp(im,text(s,sz,900,125,-.03),W/2,H/2-(40 if sub else 0),col,1.,.5,.52,(1.22-.22*k)+.02*q)
        if sub: stamp(im,text(sub,subsz,700,125,.42),W/2,H/2+sz*.42+30,WHITE,smooth((q-.25)/.3))
    return t
def word(s,sz=300,col=WHITE,y=.80):
    def t(im,b,l,n):
        m=text(s,sz,900,125,-.035); s0=min(1.,(W-150)*S/m.shape[1]); k=ease(l/.35,5); im*=1-np.clip((NY-.05)*1.6,0,.6)[...,None]*(y>.6); stamp(im,m,W/2,H*y,col,1.,.5,.5,s0*(1.12-.12*k)+.004*l)
    return t
@functools.lru_cache(1)
def flywall():
    r=np.random.default_rng(5); C,Rr=8,6; g=24; o=np.zeros((Rr*(448+g),C*(448+g),3),np.uint8); last=[]
    for j in range(Rr):
        p=r.permutation(23)
        for i in range(C): y,x=j*(448+g)+g//2,i*(448+g)+g//2; o[y:y+448,x:x+448]=np.array(Image.open(f'{WORK}/fly/{p[i]:02d}.png'))
    return o
def s_flyers(b,l,n):
    """the actual club and festival flyers from the profile, as a wall in perspective"""
    w=flywall(); h0,w0=w.shape[:2]; u=l/n; t=.42-.10*u; d=2.3-.55*ease(u*1.3,2); c_,s_=np.cos(t),np.sin(t); F=1.5
    q=[]; pts=[(-1,-1),(1,-1),(1,1),(-1,1)]
    for x,y in pts:
        X=x*w0/h0*2.15+.25; Y=y*2.15+.35-.7*u; X,Z=c_*X,-s_*X+d; Z=max(Z,.2); q.append([(X/Z*F*.5+.5*W/H)*H*S,(Y/Z*F*.5+.5)*H*S])
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w0,0],[w0,h0],[0,h0]]),np.float32(q)); src=cv2.warpPerspective(w,M,(PW,PH),flags=cv2.INTER_AREA if S<2 else cv2.INTER_LINEAR)
    im=duo(src,L_RED,False)*(1.0+.25*punch(b,5))*dim(1.3,.8); big('12','COUNTRIES',b0=b-l,k0=.62)(im,b,l,n)
    return im,fx(split=14*np.exp(-l*6)+4*punch(b,7),shake=9*punch(b,9),bloom=.55,flash=.3*np.exp(-l*7),zb=.05*np.exp(-l*6))
def s_void(b,l,n):
    im=np.zeros((PH,PW,3),np.float32)
    if l<1: k=np.exp(-l*5); im+=glow(0,0,.05+.5*k,WHITE,k*.8)
    else:
        q=l-1; w=.012+1.1*q**3; im+=(np.exp(-(NY*(260-120*q))**2)*(np.abs(NX)<w)*(.35+.65*q))[...,None]*np.array([1,.55,.6],np.float32)
        if q>.88: im*=0
    return im,fx(bloom=.9,grain=.5)
def stage(b,cols,I=1.,seed=0,sp=1.):
    p=punch(b,3.2); im=beams(b,cols,13,g=(.20+.30*p)*I,seed=seed)*(.45+1.0*haze(b,1,90)); im+=glow(0,.12,.62,cols[0],(.13+.20*p)*I)
    im+=beams(b*1.3+2,[cols[-1]],7,y=-.6,g=.16*I,wd=.012,seed=4+seed,up=True)
    if sp: im+=sparks(b*.4,[cols[0],(1,.75,.7)],300,sp)
    return im
def s_drop(b,l,n):
    im=stage(b,[RED,RED,WHITE*.55],sp=0); k=ease(l/.75,5); p=punch(b,5)
    d=5.75-4.7*(1-k)-.88*l/n-.28*p; kw=dict(rx=.16*np.sin(l*.52+1)*k+.5*(1-k),ry=-(1-k)+.34*np.sin(l*.785)*k,dist=d,L=-1.6+l*.72,warm=.22)
    c,a=logo3d(cy=-.03,**kw); f=cv2.resize(np.dstack([c,a]),(960,540),interpolation=cv2.INTER_AREA); f=np.roll(cv2.flip(f,0),int(540*.41),0); f[:324]=0; f=cv2.resize(cv2.GaussianBlur(f,(0,0),3.5),(PW,PH))
    im+=f[...,:3]*np.clip(1-(NY-.16)*2.6,0,1)[...,None]*.30; im=over(im,c,a,1.,1.02+.25*p)+sparks(0,[(1,.25,.25),(1,.8,.75),(1,.1,.2)],520,1.2*np.exp(-l*.22),burst=l*.4+.02,sz=1.4)
    return im,fx(split=26*np.exp(-l*4)+6*p,shake=30*np.exp(-l*2.5)+9*p,bloom=1.1,flash=1.0*np.exp(-l*6),zb=.16*np.exp(-l*4))
def s_star(n_,grade,cols,side,h=1560,y=40,bgc=None,tx=None,logo=True):
    def f(b,l,n):
        u=l/n; p=punch(b,5); im=stage(b,cols,1.25,seed=side+3)
        if bgc: im=im*.75+GR['red' if cols[0] is RED else 'pink'](cam(clip(bgc[0],bgc[1]+l*.4),1.1+.1*u))*(.22+.18*p)
        if logo: c,a=logo3d(rx=.05*side,ry=.30*side*(1-u*1.3),dist=4.75-.35*u-.15*p,cy=-.12,cx=0,L=side*(-1.0+l*.6),q=1.25,warm=.45); im=over(im,c,a,1.,.92)
        k=ease(l/.6,4); c,a=place(n_,grade,h*(1.02+.05*u+.018*p),W/2+side*(1-k)*520+side*18*u,y-30*u); im*=1-.55*soft(a,26)[...,None]
        im=over(im,c,a)+rim(a,cols[0],-9*side,2,9,.85)+rim(a,PINK if cols[0] is RED else WHITE,10*side,2,9,.45)+sparks(b*.4+7,[cols[0],(1,.8,.75)],60,.9,sp=.3)
        if tx: tx(im,b,l,n)
        return im,fx(split=16*np.exp(-l*5)+4*p,shake=10*p,bloom=.5,flash=.45*np.exp(-l*6),zb=.05*np.exp(-l*6))
    return f
def s_trip(order,grades,cxs,b_per=1.):
    """live photographs as three LED columns, one slammed in per beat"""
    def f(b,l,n):
        im=np.zeros((PH,PW,3),np.float32); g=int(10*S); w=PW//3
        for i,(nm,gr,cx) in enumerate(zip(order,grades,cxs)):
            q=l-i*b_per
            if q<0: continue
            k=ease(q/.45,5); src=still(nm); sh,sw=src.shape[:2]; ph,pw=PH,w-g; z=max(pw/sw,ph/sh)*(1.03+.030*q+.04*punch(b,9)); M=np.float32([[z,0,pw/2-np.clip(cx*sw,pw/2/z,sw-pw/2/z)*z],[0,z,ph/2-sh/2*z+(1-k)*ph*(1 if i%2 else -1)]])
            p=cv2.warpAffine(src,M,(pw,ph),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT); p=full(p,1.12,1.16) if gr=='full' else GR[gr](p)
            im[:,i*w+g//2:i*w+g//2+pw]=p*(1+.8*np.exp(-q*7))
        return im,fx(split=9*np.exp(-(l%1)*7),shake=10*punch(b,9),bloom=.5,vig=.5)
    return f
LET=[(RED,BLACK,'A13',1),(WHITE*.90,RED,'A10',-1),(BLACK,WHITE*.95,'A09',1),(PINK,BLACK,'A03',-1),(RED,WHITE*.95,'A01',1)]
def s_letter(i):
    bg,fc,who,side=LET[i]
    def f(b,l,n):
        u=l/n; k=ease(l/.4,5); im=(bg*(1-.20*NY[...,None])).astype(np.float32); m=letters()[0][i]
        s=(H*1.22/m.shape[0])*(1.25-.25*k+.05*u+.02*punch(b,7)); stamp(im,m,W/2-side*(300+40*u),H*.55,fc,1.,.5,.5,s,vs=True)
        c,a=place(who,'full',1500*(1.03+.05*u),W/2+side*(330+(1-k)*500),60-25*u)
        sh=cv2.warpAffine(soft(a,20),np.float32([[1,0,-side*34*S],[0,1,18*S]]),(PW,PH))[...,None]; im*=1-.38*sh; im=over(im,c,a)
        return im,fx(split=14*np.exp(-l*7),shake=9*punch(b,8),bloom=.18,vig=.25,zb=.04*np.exp(-l*8))
    return f
def s_mask(b,l,n):
    seq=[lambda q:full(cam(clip('V23',110.55+q*.4),1.3)),lambda q:full(cam(clip('V23',71.5),1.15+.1*q)),lambda q:full(cam(clip('V23',73.75),1.25+.1*q)),lambda q:full(cam(clip('V23',74.3),1.15+.1*q))]
    im=seq[int(l)%4](l%1)*1.35+.05; m=letters()[1]; s=(W*.86*S/m.shape[1])*(1+.10*l+(7.5*max(0,(l-3.1)/.9)**3))
    a=np.clip(cv2.warpAffine(m,np.float32([[s,0,PW/2-m.shape[1]*s*.5],[0,s,PH/2-m.shape[0]*s*.47]]),(PW,PH)),0,1)
    e=soft(a,24)[...,None]; a=a[...,None]; return im*a+(1-a)*e*RED*.55,fx(split=10*punch(b,6),shake=8*punch(b,8),bloom=.7,flash=.25*np.exp(-l*7),zb=.10*smooth((l-3)/1))
def s_breath(b,l,n):
    """silence: the raised arm as a silhouette, the same pose the climax lights up"""
    u=l/n; im=glow(-.06,-.05,.55,RED,.30+.65*smooth(u))*(.35+1.1*haze(b,1,50)); c,a=place('L2x','red',1330*(1.0+.03*u),W/2+30,30)
    return over(im,c*.05,a)+rim(a,np.array([1,.16,.2],np.float32),-6,3,7,.5+.5*u)+rim(a,np.array([1,.16,.2],np.float32),6,3,7,.3+.4*u),fx(bloom=.6)
def s_burst(b,l,n):
    """hands up in front of the logo, confetti everywhere"""
    p=punch(b,5); k=ease(l/.5,5); im=stage(b,[PINK,RED,WHITE*.6],1.6,2,sp=0); c,a=logo3d(rx=.08,ry=.10*np.sin(l),dist=4.6+1.2*(1-k)*-1-.25*p,cy=.02,L=-1.+l*1.1,q=1.25,warm=.25); im=over(im,c,a,1.,1.05)
    im+=sparks(0,[PINK,RED,(1,.8,.85)],420,1.2,burst=l*.4+.03,sz=1.7)
    c,a=place('L2x','full',1330*(1.05+.03*l+.015*p),W/2+30,15+60*(1-k)); im*=1-.5*soft(a,26)[...,None]; im=over(im,c,a)+rim(a,PINK,-7,2,8,.7)+rim(a,RED,7,2,8,.7)
    im+=sparks(.3,[PINK,(1,.85,.9)],200,1.4,burst=l*.4+.12,sz=2.1); return im,fx(split=20*np.exp(-l*5)+4*p,shake=22*np.exp(-l*3)+9*p,bloom=.8,flash=.9*np.exp(-l*6),zb=.12*np.exp(-l*5))
def s_spin(b,l,n):
    im=stage(b,[PINK,RED,WHITE*.5],1.3,2); p=punch(b,5); c,a=logo3d(rx=.12*np.sin(b),ry=-1.15+1.15*ease(l/1.4,3)+.12*l,dist=5.1-.3*p,L=.4+l*1.3,warm=.25); im=over(im,c,a,1.,1.05)
    return im,fx(split=10*p,shake=12*p,bloom=1.,flash=.35*np.exp(-l*6),zb=.06*np.exp(-l*5))
def s_clones(who,cols,grs):
    def f(b,l,n):
        im=stage(b,cols,1.2,5); p=punch(b,5); k=ease(l/.7,4)
        for d in(3,2,1):
            for sd in(-1,1): c,a=place(who,grs,1330-60*d,W/2+sd*d*300*k,110+34*d); im=over(im,c,a,.95,.62-.14*d)
        c,a=place(who,'full',1520*(1+.03*l/n+.015*p),W/2,45); im*=1-.5*soft(a,24)[...,None]; im=over(im,c,a)+rim(a,cols[0],-9,2,9,.8)+rim(a,cols[0],9,2,9,.8)
        return im,fx(split=14*np.exp(-l*6)+3*p,shake=11*p,bloom=.5,flash=.35*np.exp(-l*7),zb=.06*np.exp(-l*6))
    return f
def s_final(b,l,n):
    k=ease(l/1.2,4); u=l/n; im=horizon(.27,.55*np.exp(-l*.38)+.10,.16)*(.6+.8*haze(b*.4,1,40)); im+=beams(b*.35,[RED],9,g=.34*np.exp(-l*.8),wd=.03)
    c,a=logo3d(rx=.35*(1-k),ry=0.,dist=6.1-3.0*(1-k)+.45*u,L=-1.9+4.2*smooth(u*.95),cy=-.02,warm=.25,q=1.7); im=over(im,c,a,1.,1.05)+sparks(0,[(1,.25,.25),(1,.7,.65)],420,np.exp(-l*.5),burst=l*.4+.02)+sparks(b*.3,[RED,(1,.5,.5)],140,.6)
    return im*(1-smooth((l-6.2)/1.5)),fx(split=24*np.exp(-l*3.5),shake=26*np.exp(-l*2.2),bloom=1.0,flash=.95*np.exp(-l*5),zb=.14*np.exp(-l*4))
def poster(who,bg,gr,side):
    def f(b,l,n):
        im=np.ones((PH,PW,3),np.float32)*bg; m=letters()[1]; s=W*.955/m.shape[1]
        for r in(-1,0,1): stamp(im,m,W/2,H*.5+r*m.shape[0]*s*1.12-side*50*(l-.5),BLACK if bg is not BLACK else RED,1.,.5,.5,s,vs=True)
        c,a=place(who,gr,1560+60*l,W/2,40); return over(im,c,a),fx(split=16*np.exp(-l*12),shake=9*punch(b*2,8),bloom=.15,vig=.25,zb=.04*np.exp(-l*9))
    return f
def seq(items,step):
    def f(b,l,n): i=min(int(l/step),len(items)-1); return items[i](b,l-i*step,step)
    return f
V=foot
SHOTS=[(0,8,s_horizon),(8,12,s_sun),(12,16,s_macro(0,'THAILAND')),(16,20,s_macro(1,'SINGAPORE')),(20,24,s_macro(2,'HONG KONG')),(24,28,s_macro(3,'TAIWAN')),(28,32,s_macro(4,'PHILIPPINES',1.)),
 (32,40,s_hero),
 (40,42,photo('L1',860,800,1.13,1.28,'red',fl=.2)),(42,44,V('V23',[71.8,72.05],'mono',hold=1.,z0=1.08,z1=1.2,g=.8)),
 (44,45.5,V('V23',[105.15],'red',hold=2.,z0=1.12,z1=1.28,cx=1130,cy=560)),(45.5,46.5,V('V23',[109.95],'red',hold=2.,z0=1.25,z1=1.38,cx=820,cy=430)),(46.5,48,photo('L2',900,700,1.10,1.25,'red')),
 (48,52,s_flyers),
 (52,54,V('V23',[72.3,70.26],'mono',hold=1.,g=.8,tx=big('No.16','DJANEMAG ASIA TOP50 2023',470,RED,b0=52,subsz=38,k0=.45),fl=.2)),(54,56,photo('L4',1500,900,.80,.88,'mono',g=.8,tx=big('No.16','DJANEMAG ASIA TOP50 2023',470,RED,b0=52,subsz=38,k0=.45))),
 (56,60,seq([photo('L1',700,740,1.75,1.9,'red',sl=160),V('V23',[71.5],'red',hold=1.,g=.5),photo('L2',840,740,1.5,1.62,'red'),V('V23',[110.6],'red',hold=1.),photo('L3',600,1060,1.75,1.88,'red'),V('V23',[73.75],'red',hold=1.,g=.5),photo('L4',1500,900,.95,1.02,'red',sl=160),V('V23',[74.3],'red',hold=1.,g=.5)],.5)),
 (60,62,s_race),(62,64,s_void),
 (64,72,s_drop),(72,76,s_star('A13','full',[RED,RED,WHITE*.5],1,bgc=('V29',27.6))),(76,80,s_star('A10','full',[PINK,RED,WHITE*.5],-1,bgc=('V23',86.2))),
 (80,84,s_trip(('L1','L2','L3'),('full','full','full'),(.52,.5,.45))),
 (84,86,V('V23',[110.6,110.75,110.95,111.17],'club',hold=.5,z0=1.05,z1=1.2,tx=word('BIGROOM TECHNO',y=.53),fl=.3)),(86,88,photo('L1',860,800,1.10,1.22,'full')),
 (88,90,photo('L3',634,366,1.56,1.66,'full',y1=470,tx=word('HARD TECHNO',y=.82))),(90,92,photo('L2',900,760,1.12,1.25,'full',rot=3)),
 (92,95,s_star('A05','full',[RED,RED,WHITE*.5],1,1500,45,bgc=('V29',27.6),tx=word('HARDSTYLE',y=.84),logo=False)),(95,96,V('V23',[109.95],'full',hold=2.,z0=1.25,z1=1.36,cx=820,cy=430)),
 *[(96+2*i,98+2*i,s_letter(i)) for i in range(5)],(106,110,s_mask),(110,112,s_breath),
 (112,116,s_burst),(116,118,s_clones('A09',[PINK,RED],'pink')),(118,119,photo('L1',730,740,1.42,1.52,'full')),(119,120,photo('L3',620,1040,1.6,1.70,'full')),
 (120,122,s_clones('A13',[RED,RED],'red')),(122,124,s_spin),
 (124,128,seq([poster('A10',RED,'mono',1),poster('A01',WHITE*.88,'mono',-1),poster('A03',PINK,'mono',1),poster('A13',BLACK,'full',-1)],1.)),
 (128,136,s_final)]
# ------------------------------------------------------------ finishing
@njit(fastmath=True,cache=True)
def _finish(im,G,gx,gy,vig,v,f,gr,F):
    h,w,_=im.shape; o=np.empty((h,w,3),np.uint8); q=1-.6*f
    for j in range(h):
        for i in range(w):
            k=(1-(1-vig[j,i])*v)*q; r=im[j,i,0]*k+F[0]; g=im[j,i,1]*k+F[1]; b=im[j,i,2]*k+F[2]
            n=G[j+gy,i+gx]*(.013*gr+.016*min((r+g+b)/3,.5))
            for c,x in((0,r+n),(1,g+n),(2,b+n)):
                if x>.85: x=.85+.15*np.tanh((x-.85)/.15)
                o[j,i,c]=int(min(max(x,0.),1.)*255+.5)
    return o
def frame(n):
    b=n/FPB; s=next(s for s in SHOTS if s[0]<=b<s[1]); im,p=s[2](b,b-s[0],s[1]-s[0]); im=im.astype(np.float32); sh=p.get('shake',0)
    if sh>.5:
        d=np.random.default_rng(n//2).normal(size=2)*sh*.6*S; z=1+abs(sh)*.0016; im=cv2.warpAffine(im,np.float32([[z,0,PW/2*(1-z)+d[0]],[0,z,PH/2*(1-z)+d[1]]]),(PW,PH),borderMode=cv2.BORDER_REFLECT_101)
    if p.get('zb',0)>.004: im=zoomblur(im,p['zb'])
    im=rgbsplit(im,p.get('split',0)); sm=np.maximum(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA)-.55,0)
    t=cv2.resize(cv2.GaussianBlur(cv2.resize(sm,(120,68),interpolation=cv2.INTER_AREA),(0,0),5),(480,270),interpolation=cv2.INTER_CUBIC); g=(cv2.GaussianBlur(sm,(0,0),5)*.55+t*.75)*p.get('bloom',.6)
    im+=cv2.resize(g,(PW,PH)); r=np.random.default_rng(n); x,y=r.integers(0,64,2)
    f=min(float(p.get('flash',0)),1.); F=(f*(.25+.7*f),f*(.45+.5*f),f) if p.get('cold') else (f,f*(.10+.85*f),f*(.14+.81*f))      # colour of the flash
    return _finish(im,GRAIN[n%2],x,y,VIG,p.get('vig',1.),f,p.get('grain',1.),F)
def encode(a,b,out):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{PW}x{PH}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-crf','15','-threads','2','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-g','60',out],stdin=subprocess.PIPE)
    for n in range(a,b): p.stdin.write(frame(n).tobytes())
    p.stdin.close(); sys.exit(p.wait())
if __name__=='__main__':
    m=sys.argv[2]
    if m=='still':
        fs=[cv2.resize(frame(int(round(float(b)*FPB))),(640,360),interpolation=cv2.INTER_AREA) for b in sys.argv[4:]]
        for f,b in zip(fs,sys.argv[4:]): cv2.putText(f,b,(8,24),0,.7,(255,255,0),2)
        while len(fs)%3: fs.append(fs[0]*0)
        cv2.imwrite(sys.argv[3],cv2.cvtColor(np.vstack([np.hstack(fs[i:i+3]) for i in range(0,len(fs),3)]),cv2.COLOR_RGB2BGR))
    else:
        encode(int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
