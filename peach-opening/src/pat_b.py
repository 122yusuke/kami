"""B  ARENA: a night festival stage in 3D. Every photo, word and logo lives on its LED walls; the camera flies.
World in metres: x right, y up, z towards the audience. Main wall at z=0."""
from patterns import *
from patterns import _sh
BLUE=np.array([.06,.26,1.],np.float32); CYAN=np.array([.12,.80,1.],np.float32); VIO=np.array([.46,.12,1.],np.float32); GOLD=np.array([1.,.62,.22],np.float32); PCH=np.array([1.,.46,.36],np.float32)
TW,TH=(1664,704) if S>1 else (1040,440)                   # main LED texture
class Cam:
    def __init__(s,p,t,f=1.15,roll=0.):
        s.p=np.array(p,float); z=np.array(t,float)-s.p; z/=np.linalg.norm(z); x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(x,z); c,q=np.cos(roll),np.sin(roll); s.x,s.y,s.z,s.f=c*x+q*y,c*y-q*x,z,f
    def __call__(s,P):
        """world points -> virtual px, depth"""
        d=np.atleast_2d(np.asarray(P,float))-s.p; z=d@s.z; q=np.maximum(z,.05); return np.stack([W/2+d@s.x/q*s.f*H,H/2-d@s.y/q*s.f*H],1),z
def quad(im,tex,P,cam,g=1.,add=False,lin=True):
    """textured rectangle (tl,tr,br,bl); tex RGB, or RGBA premultiplied"""
    p,z=cam(P)
    if z.min()<.3: return
    p=p*S; x0,y0=np.floor(np.maximum(p.min(0),0)).astype(int); x1,y1=np.ceil(np.minimum(p.max(0),(PW,PH))).astype(int)
    if x1-x0<2 or y1-y0<2: return
    h,w=tex.shape[:2]; M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(p-[x0,y0])); t=tex if tex.shape[2] in(2,4) else np.dstack([tex,np.ones((h,w),np.float32)])
    far=(p[1,0]-p[0,0])/w; 
    if far<.5: t=cv2.resize(t,None,fx=max(far*1.4,.05),fy=max(far*1.4,.05),interpolation=cv2.INTER_AREA); q=t.shape; M=M@np.diag([w/q[1],h/q[0],1.])
    o=cv2.warpPerspective(t.astype(np.float32),M,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR); 
    if o.shape[2]==2: comp2(im[y0:y1,x0:x1],o,g)
    else: comp4(im[y0:y1,x0:x1],o,float(g),add)
def wall(x0,x1,y0,y1,z,z1=None): z1=z if z1 is None else z1; return [(x0,y1,z),(x1,y1,z1),(x1,y0,z1),(x0,y0,z)]
MAIN=wall(-13,13,2.2,13.2,0.); BOOTH=wall(-3.6,3.6,1.2,2.9,5.); COLS=[wall(s*x-1.35,s*x+1.35,1.2,12.2,z,z) for x,z in((16.2,1.),(20.4,3.),(24.8,6.)) for s in(-1,1)]
# ---- LED content, all return TH x TW x 3 float
def tf(c): return np.ones((TH,TW,3),np.float32)*np.asarray(c,np.float32)
_ty,_tx=np.mgrid[0:TH,0:TW].astype(np.float32); TX=(_tx-TW/2)/TH; TY=(_ty-TH/2)/TH
def tstamp(t,m,x,y,w,col,k=1.):
    q=w*TW/m.shape[1]; a=cv2.warpAffine(m,np.float32([[q,0,x*TW-m.shape[1]*q/2],[0,q,y*TH-m.shape[0]*q/2]]),(TW,TH),flags=cv2.INTER_AREA)[...,None]*k; t[:]=t*(1-a)+a*col; return a
def pix(t):
    """the LED lattice"""
    return t*(.80+.20*((_tx.astype(int)%4>0)&(_ty.astype(int)%4>0)))[...,None].astype(np.float32)
def t_field(b,c1,c2,g=.5):
    a=np.sin(TX*3+b*.8+2*np.sin(TY*2.2+b*.35))*.5+.5; d=np.sin(TY*4-b*.6+1.7*np.sin(TX*1.9-b*.27))*.5+.5; return ((a*d)[...,None]*c1+((1-a)*d)[...,None]*c2*.7)*g
def t_rays(b,c,g=.5,n=18): a=np.arctan2(TY-.55,TX); return (np.clip(np.sin(a*n+b*1.2)*3,0,1)*np.exp(-np.hypot(TX,TY-.55)*.6)*g)[...,None]*c
def t_word(s,sub=None,c1=BLUE,c2=VIO,w=.86):
    def f(b,l,n):
        t=t_field(b,c1,c2,.45+.35*punch(b,4)); m=text(s,300,900,125,-.03); k=ease(l/.4,5); tstamp(t,m,.5,.5 if not sub else .40,w*(1.2-.2*k),WHITE)
        if sub: tstamp(t,text(sub,110,800,125,.12),.5,.74,.60,WHITE,smooth((l-.4)/.4))
        return t
    return f
def t_small(s,k=1.,w=.42): 
    def f(b,l,n): t=tf(0); tstamp(t,text(s,80,600,125,.55),.5,.5,w,WHITE,smooth((l-1.2)/1.2)*k); return t
    return f
def t_logo(c1,c2,L=1.,bright=1.):
    def f(b,l,n):
        p=punch(b,5); k=ease(l/.7,4); t=t_rays(b,c1,.35+.35*p)+t_field(b,c2,c1,.22+.2*p); o=chrome.render(SDF,SS,.10*np.sin(b*.4),.30*np.sin(b*.39)*k,4.35+1.1*(1-k)*-1-.18*p,0,0,-1.5+b*.7*L,0.,W=TW,H=TH,q=1.); return (t*(1-o[...,3:])+o[...,:3]*(1.05+.25*p)*np.array([.93,.97,1.06],np.float32))*bright
    f.logo=1; return f
def t_photo(n_,cx,cy,z,z1=None):
    def f(b,l,n):
        s=still(n_); sh,sw=s.shape[:2]; q=max(TW/sw,TH/sh)*(z+((z1 or z*1.08)-z)*l/n+.03*punch(b,8)); o=cv2.warpAffine(s,np.float32([[q,0,TW/2-np.clip(cx*sw,TW/2/q,sw-TW/2/q)*q],[0,q,TH/2-np.clip(cy*sh,TH/2/q,sh-TH/2/q)*q]]),(TW,TH),flags=cv2.INTER_AREA if q<1 else cv2.INTER_CUBIC); return full(o,1.1,1.12)*1.08
    return f
def t_fig(who,c1,c2,mode='full',h=2.35,xs=(.5,),dark=0.,y=.03):
    def f(b,l,n):
        t=t_field(b,c1,c2,.55+.35*punch(b,4))+t_rays(b,c2,.25)
        for x in xs:
            s=_sh(who,mode); q=TH*h*.8*(1+.03*l/n+.012*punch(b,8))/len(s); o=cv2.warpAffine(s,np.float32([[q,0,x*TW-s.shape[1]*q/2],[0,q,y*TH]]),(TW,TH),flags=cv2.INTER_AREA if q<1 else cv2.INTER_LINEAR); t=t*(1-o[...,3:])+o[...,:3]*(1-dark*(1-smooth(l/n*1.4)))
        return t
    return f
def t_off(b,l,n): return None
def t_split(b,l,n):
    """three live pictures side by side, one more on every beat"""
    t=tf(0); w=TW//3
    for i,(k,cx) in enumerate((('L1',.52),('L2',.5),('L3',.45))):
        if l>=i*.5: s=still(k); sh,sw=s.shape[:2]; q=max(w/sw,TH/sh)*(1.04+.03*l/n); t[:,i*w+3:(i+1)*w-3]=full(cv2.warpAffine(s,np.float32([[q,0,w/2-cx*sw*q],[0,q,TH/2-(.5 if i<2 else .56)*sh*q]]),(w-6,TH),flags=cv2.INTER_AREA),1.1,1.12)
    return t
# ---- side columns
CW,CH=(200,815) if S>1 else (125,510)
def c_eq(c1,c2):
    def f(b,i):
        o=np.zeros((CH,CW,3),np.float32); r=np.random.default_rng(int(b*4)*7+i); n=22; v=int(n*(.25+.7*punch(b+i*.03,2.6)*(.7+.3*r.random()))); g=CH/n
        for k in range(v): o[int(CH-(k+1)*g+g*.22):int(CH-k*g),int(CW*.08):int(CW*.92)]=c1+(c2-c1)*k/n
        return o
    return f
def c_word(ws,c1):
    """vertical names, lit one after another. ws[i] = (text, beat it comes on)"""
    def f(b,i):
        o=np.zeros((CH,CW,3),np.float32); w,t0=ws[i]; q=b-t0
        if q<0: return o
        o[:]=c1*(.30+.7*np.exp(-q*3)); m=np.rot90(text(w,120,900,125,.0)); s=min(CH*.9/m.shape[0],CW*.62/m.shape[1]); a=cv2.warpAffine(m.copy(),np.float32([[s,0,CW/2-m.shape[1]*s/2],[0,s,CH/2-m.shape[0]*s/2]]),(CW,CH),flags=cv2.INTER_AREA)[...,None]; return o*(1-a)+a*WHITE
    return f
def c_sweep(c): return lambda b,i: np.exp(-((((np.arange(CH)/CH+b*.5+i*.12)%1)-.5)*5)**2)[:,None,None].astype(np.float32)*np.ones((1,CW,1),np.float32)*c
# ---- crowd: procedural silhouettes, eight rows
@functools.lru_cache(8)
def crowd(i):
    r=np.random.default_rng(i+20); k=2; w,h=3000,330; m=Image.new('L',(w*k//2,h*k//2)); d=ImageDraw.Draw(m); x=-20.
    e=lambda x,y,a,b_: d.ellipse([x-a,y-b_,x+a,y+b_],fill=255)
    while x<w+20:
        s=r.uniform(.85,1.15); y=h*.60+r.uniform(-16,20); hr=17*s; e(x,y,hr*.86,hr*1.12); d.rounded_rectangle([x-36*s,y+hr*1.25,x+36*s,h+40],20,fill=255); d.rectangle([x-8*s,y,x+8*s,y+hr*1.7],fill=255)
        if r.random()<.42: e(x-hr*.2,y+hr*.35,hr*1.02,hr*1.35)       # longer hair
        for sd in(-1,1):
            if r.random()<.34:
                sx,sy=x+sd*31*s,y+hr*1.9; ex,ey=sx+sd*r.uniform(4,20),sy-r.uniform(30,48); hx,hy=ex-sd*r.uniform(-6,18),ey-r.uniform(42,60); d.line([(sx,sy),(ex,ey),(hx,hy)],fill=255,width=int(13*s),joint='curve'); e(sx,sy,6.5*s,6.5*s); e(hx,hy,7.5*s,9*s)
                if r.random()<.35: [d.line([(hx,hy),(hx+q,hy-17*s)],fill=255,width=4) for q in(-7,0,6)]
        x+=r.uniform(46,74)*s
    a=np.array(m).astype(np.float32)/255; g=cv2.GaussianBlur(a,(0,0),1.2); up=np.clip(g-np.roll(cv2.GaussianBlur(a,(0,0),1.6),3,0),0,1)*a; return np.dstack([up,a]).astype(np.float32)
def row(im,t,x,y0,y1,z,cam,c):
    """a row 88 m long; where it passes the camera it is cut into slices so only the hidden part drops out"""
    for q in(-44,0):
        P=wall(x+q,x+q+44,y0,y1,z)
        if cam(P)[1].min()>=.3: quad(im,t,P,cam,c)
        else:
            w=t.shape[1]//40
            for k in range(40): quad(im,t[:,k*w:(k+1)*w],wall(x+q+k*1.1,x+q+(k+1)*1.1,y0,y1,z),cam,c)
def put_crowd(im,cam,b,col,jump,rim_,rows=16,z0=10.,dz=1.75):
    for i in range(rows):
        z=z0+i*dz; t=crowd(i%8); hy=.42*jump*abs(np.sin(np.pi*(b+.13*(i%3))))**.8; f=np.exp(-i*.05); c=np.array([*(col*rim_*f),.012/(rim_*f)],np.float32); x=((i*37)%11-5)*.6; row(im,t,x,-1.25+hy,2.95+hy,z,cam,c)
# ---- lights
def proj(o,cam,p,q,wd,c,ln=.55):
    a,z=cam([p,q])
    if z[0]<.5: return
    s=960/W; x0,y0=(a[0]*s-[480,270])/540; q_=(a[1]-a[0]); o.append((x0,y0,np.arctan2(q_[1],q_[0]),wd*12/max(z[0],3),c[0],c[1],c[2],ln))
def lights(cam,b,cols,g,spread=1.,n=14,fl=True,mode=0):
    """moving heads on the truss, plus floor units firing up"""
    P=[]
    for i in range(n):
        u=2*i/(n-1)-1; c=cols[i%len(cols)]*g; a=np.sin(b*.785+i*.9)*.6*spread if mode==0 else u*.9*spread*np.cos(b*.39) if mode==1 else (-u*.55); tz=16+7*np.sin(b*.5+i*1.3); p=(u*14,14.,.8); proj(P,cam,p,(p[0]+a*16,0,tz),.017,c)
    if fl:
        for i in range(8): u=2*i/7-1; a=np.sin(b*.785+i*.7+1)*.5*spread+u*.4; proj(P,cam,(u*13,1.3,3.),(u*13+a*18,24,7+4*np.sin(b*.4+i)),.013,cols[(i+1)%len(cols)]*g*.7)
    o=np.zeros((540,960,3),np.float32)
    if P: R._beams(o,np.array(P,np.float64))
    return cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC)
_q=np.random.default_rng(8); QA=_q.random((900,6))
def dotsprite(L):
    """particles in 960x540 px: (x,y,r,colour) round | (x,y,r,colour,x2,y2) streak | (x,y,r,colour,angle,flatness,0) paper. Big near ones go out of focus"""
    q=2 if S>1 else 1; far=np.zeros((540*q,960*q,3),np.float32); near=np.zeros((540,960,3),np.float32); I=lambda v:int(max(min(v*q*8,3e6),-3e6))
    for p in L:
        x,y,r,c=p[:4]
        if len(p)==6: cv2.line(far,(I(x),I(y)),(I(p[4]),I(p[5])),c,max(int(r*q*1.3+.5),1),cv2.LINE_AA,3)
        elif r>6: cv2.circle(near,(int(x*8),int(y*8)),int(r*8),tuple(v*.35 for v in c),-1,cv2.LINE_AA,3)
        elif len(p)==7:
            ca,sa=np.cos(p[4]),np.sin(p[4]); u=np.array([(-1,-.6),(1,-.6),(1,.6),(-1,.6)])*[1,p[5]]*max(r,.7)*1.25; cv2.fillPoly(far,[np.array([(I(x+a*ca-b*sa),I(y+a*sa+b*ca)) for a,b in u],np.int32)],c,cv2.LINE_AA,3)
        else: cv2.circle(far,(I(x),I(y)),max(int(max(r,.55)*q*8),1),c,-1,cv2.LINE_AA,3)
    return cv2.resize(far,(PW,PH),interpolation=cv2.INTER_CUBIC)+cv2.resize(cv2.GaussianBlur(near,(0,0),1.8),(PW,PH),interpolation=cv2.INTER_LINEAR)
def pyro(cam,t,g=1.):
    """six spark fountains along the stage edge. t = seconds since ignition"""
    if t<0 or t>2.6: return 0
    L=[]
    for k in range(6):
        x0=(-11,-7.4,-4.6,4.6,7.4,11)[k]
        for i in range(150):
            a=QA[(i+k*150)%900]; age=(t*1.0+a[0]*1.1)%1.1; 
            if t-age<0 or t-age>1.5: continue
            v=15.5+3*a[1]; p=[(x0+(a[2]-.5)*3.6*age,1.3+v*age-9.8*age*age,6.4+(a[3]-.5)*2*age)]; s,z=cam(p); s0,_=cam([(p[0][0]-(a[2]-.5)*3.6*.035,p[0][1]-(v-19.6*age)*.035,p[0][2])])
            if z[0]>.5: q=(1-age/1.1)*g; L.append((s[0,0]/2,s[0,1]/2,.030*cam.f*540/z[0],(2.2*q,1.35*q,.55*q),s0[0,0]/2,s0[0,1]/2))
    return dotsprite(L)
def confetti(cam,t,cols,n=520,g=1.):
    if t<0: return 0
    L=[]
    for i in range(n):
        a=QA[i]; y=14*(1-np.exp(-t*3.2))*(.55+.55*a[1])-(1.7+a[4])*max(t-.35,0)+1.5; x=(a[0]-.5)*34+1.1*np.sin(t*2.2+a[5]*6); z=6+a[2]*22
        if y<0: continue
        s,d=cam([(x,y,z)])
        if d[0]<.8: continue
        w=abs(np.sin(t*7*(.6+a[3])+a[5]*9)); L.append((s[0,0]/2,s[0,1]/2,.10*cam.f*540/d[0]*(.35+.65*w),tuple(float(v)*g*(.25+.75*w) for v in cols[i%len(cols)]),a[5]*6+t*2.5*(a[3]-.5),.2+.8*w,0))
    return dotsprite(L)
def phones(cam,b,g):
    L=[]
    for i in range(420):
        a=QA[i+300]; x=(a[0]-.5)*44+.25*np.sin(b*.785+a[4]*6); s,d=cam([(x,1.9+.5*a[1]+.12*np.sin(b*.785+a[5]*6),9+a[2]*30)]); on=smooth((g*1.35-a[3])*4)
        if d[0]>1 and on>0: L.append((s[0,0]/2,s[0,1]/2,.05*cam.f*540/d[0],(1.*on,.93*on,.80*on)))
    return dotsprite(L)
# ---- one frame of the arena
def arena(b,l,n,cam,main,cols=None,lit=1.,beams_=None,g=.34,jump=1.,spread=1.,mode=0,hz=.10,crowd_=True,fg=None,pt=-1,cf=-1,cfc=(GOLD,WHITE,PCH),ph=0.,amb=BLUE,mg=1.,fl=True,dj=True,rows=16):
    im=np.zeros((PH,PW,3),np.float32); p=punch(b,4); t=main(b,l,n) if main else None; av=t[::8,::8].mean((0,1))*lit if t is not None else np.zeros(3,np.float32)
    s,_=cam([(0,0,0),(0,8,0)]); hy=(s[0,1]/H-.5); im+=glow((s[1,0]-W/2)/H,(s[1,1]-H/2)/H,.85,amb*.35+av,.10*lit+.10*p*lit)*(.35+1.*haze(b,1,30))
    # wet stage floor: mirrored walls
    def screens(q,flip):
        if t is not None:
            tt=pix(t)*lit; quad(q,tt,[(x,-y+.0,z) for x,y,z in MAIN] if flip else MAIN,cam,1.)
        if cols:
            for i,w in enumerate(COLS): quad(q,cols(b,i)*lit*mg,[(x,-y,z) for x,y,z in w] if flip else w,cam,1.)
    rf=np.zeros((PH,PW,3),np.float32); screens(rf,True); k=8 if S>1 else 4; rf=cv2.resize(cv2.GaussianBlur(cv2.resize(rf,(PW//k,PH//k),interpolation=cv2.INTER_AREA),(0,0),3.5,sigmaY=9),(PW,PH)); im+=rf*.34
    fr=np.ones((8,8,3),np.float32)*(amb*.02); quad(im,fr,wall(-13.5,13.5,1.9,13.5,-.05),cam); screens(im,False)
    quad(im,np.ones((8,8,3),np.float32)*(.004+av*.05),wall(-28,28,0,1.2,6.6),cam); e=np.zeros((4,8,3),np.float32)+(amb*.5+av)*(.35+.5*p)*lit; quad(im,e,wall(-28,28,1.13,1.2,6.62),cam)
    if dj:
        if dj!='booth': s_=_sh('L2x','full').copy(); s_[...,:3]*=(.42+av*1.1)*lit; h=3.; w=h*s_.shape[1]/s_.shape[0]; quad(im,s_,wall(-w/2,w/2,2.2,2.2+h,4.2),cam)
        q=np.zeros((60,254,3),np.float32)+.01; m=letters()[1]; v=230/m.shape[1]; a=cv2.warpAffine(m,np.float32([[v,0,12],[0,v,30-m.shape[0]*v/2]]),(254,60),flags=cv2.INTER_AREA)[...,None]
        if getattr(main,'logo',0): hh=(np.abs(np.arange(254)//8-15.5)/16); lv=(.35+.6*punch(b,3))*(.6+.4*np.sin(np.arange(254)//8*1.7+np.floor(b*2))**2); a=((np.abs(np.arange(60)-30)[:,None]<28*lv*(1.1-hh*.6))&(np.arange(254)%8<6))[...,None].astype(np.float32)      # the wall already says PEACH: the booth plays the meter
        quad(im,q*(1-a)+a*(WHITE*.9*lit*(.5+.5*p)),BOOTH,cam)
    if beams_: im+=lights(cam,b,beams_,g*(.62+.55*p),spread,14,fl,mode)*(.40+1.1*haze(b*.7,1,60))
    if crowd_: put_crowd(im,cam,b,(amb*.55+av*1.5+.03)*max(lit,.12),jump,1.5+1.2*p,rows)
    im+=glow(0,.10,1.2,amb*.5+av,hz*lit)*haze(b*.8,1,50)
    if ph>0: im+=phones(cam,b,ph)
    im+=pyro(cam,pt)+confetti(cam,cf,cfc,g=min(lit,1.))
    if fg: im=fg(im,b,l,n)
    return im
def path(*k):
    """keyframes (u, pos, target, f, roll) with smooth interpolation"""
    def f(u):
        for a,b_ in zip(k,k[1:]):
            if u<=b_[0] or b_ is k[-1]: q=clamp((u-a[0])/(b_[0]-a[0])); q=q*q*(3-2*q)*.6+q*.4; L=lambda i:np.array(a[i],float)+(np.array(b_[i],float)-np.array(a[i],float))*q; return Cam(L(1),L(2),float(L(3)),float(L(4)))
    return f
def shot(cam,main,sp=1.,f=None,**k):
    """k values may be functions of (b,l,n)"""
    fx_=f or {}
    def s(b,l,n):
        c=cam(clamp(l/n)); a={q:(v(b,l,n) if callable(v) and q in('lit','g','pt','cf','ph','jump','hz') else v) for q,v in k.items()}; im=arena(b,l,n,c,main,**a)
        return im,fx(bloom=.95,vig=.7,grain=1.,cold=1,**{q:(v(b,l,n) if callable(v) else v) for q,v in fx_.items()})
    return s
SEC=lambda l: l*26/60
def star(who,side,h=1560,rimc=(BLUE,PCH),y=36):
    def f(im,b,l,n):
        k=8 if S>1 else 4; u=l/n; bg=cv2.resize(cv2.GaussianBlur(cv2.resize(im,(PW//k,PH//k),interpolation=cv2.INTER_AREA),(0,0),2.6),(PW,PH),interpolation=cv2.INTER_CUBIC); e=ease(l/.6,4); c,a=fig(who,'full',h*(1.02+.05*u+.014*punch(b,6)),W/2+side*(190+(1-e)*600),y-20*u)
        bg*=1-.45*soft(a,26)[...,None]; return over(bg,c,a)+rim(a,rimc[0],-9,2,9,.95)+rim(a,rimc[1],9,2,9,.8)
    return f
HIT=dict(split=lambda b,l,n:14*np.exp(-l*5)+3*punch(b,6),shake=lambda b,l,n:22*np.exp(-l*3)+7*punch(b,8),flash=lambda b,l,n:.55*np.exp(-l*6),zb=lambda b,l,n:.09*np.exp(-l*5)); BT=dict(split=lambda b,l,n:8*np.exp(-l*5)+2*punch(b,6),shake=lambda b,l,n:6*punch(b,8),flash=lambda b,l,n:.12*np.exp(-l*7))
NAMES=[('THAILAND',8),('SINGAPORE',9),('HONG KONG',10),('TAIWAN',11),('PHILIPPINES',12),('DJ PEACH',13)]
SHOTS=[
 (0,8,shot(path((0,(-3,1.75,37),(0,4.5,0),1.15,0),(1,(1,3.2,31),(0,6.,0),1.15,0)),t_small('FROM JAPAN'),lit=lambda b,l,n:.35+.65*smooth(l/5),beams_=[BLUE],g=lambda b,l,n:.16*smooth(l/6),jump=.12,spread=.5,ph=lambda b,l,n:.25*smooth(l/5),dj=False)),
 (8,16,shot(path((0,(7,3.6,38),(1.5,6.3,0),.92,.05),(1,(-4,5.6,37),(-.6,6.6,0),.92,-.04)),t_word('12 COUNTRIES',None,BLUE,VIO,.8),cols=c_word(NAMES,BLUE*.8+VIO*.3),lit=lambda b,l,n:1.,beams_=[BLUE,VIO],g=lambda b,l,n:.12+.018*l,jump=.4,mg=1.,f=BT)),
 (16,24,shot(path((0,(-12,2.2,24),(0,6,0),1.05,-.05),(1,(4,8.5,25),(0,7,0),1.15,.03)),t_fig('A10',BLUE,VIO,'full',2.5,dark=.97),dj='booth',cols=c_eq(BLUE,CYAN),beams_=[BLUE,CYAN,VIO],g=lambda b,l,n:.10+.012*l,fl=False,jump=.7,f=BT)),
 (24,30,shot(path((0,(0,15,40),(0,6,0),1.0,0),(.55,(0,8,25),(0,7.5,0),1.05,0),(1,(0,7.4,11.5),(0,7.6,0),1.0,0)),t_word('No.1','FEMALE DJ IN JAPAN',VIO,BLUE,.60),cols=c_eq(VIO,CYAN),beams_=[VIO,CYAN,WHITE*.6],g=lambda b,l,n:.26+.03*l,jump=1.,spread=1.3,dj=True,f=dict(split=lambda b,l,n:2+12*smooth((l-4)/2),shake=lambda b,l,n:4+10*smooth((l-3)/3),zb=lambda b,l,n:.09*smooth((l-4)/2)))),
 (30,32,shot(path((0,(0,2.3,33),(0,6,0),1.1,0),(1,(0,2.5,31),(0,6.5,0),1.1,0)),None,lit=0.,ph=lambda b,l,n:.6*(1-smooth((l-1.4)/.5)),jump=0.,dj=False)),
 (32,40,shot(path((0,(0,5.5,13),(0,7,0),1.0,0),(.12,(0,5.2,23),(0,7,0),1.0,0),(1,(-5,6.4,31),(0,7,0),1.05,.03)),t_logo(BLUE,VIO,1.,1.3),cols=c_eq(BLUE,WHITE),beams_=[BLUE,CYAN,WHITE*.7],g=.36,spread=1.1,pt=lambda b,l,n:SEC(l),f=HIT)),
 (40,42,shot(path((0,(13,4.2,20),(1,7,0),1.0,.06),(1,(10,4.6,18),(1,7,0),1.05,.04)),t_photo('L1',.5,.33,1.0),dj='booth',cols=c_eq(PCH,GOLD),beams_=[PCH,GOLD,BLUE],amb=PCH,f=BT)),(42,44,shot(path((0,(-13,3.,19),(-1,7,0),1.0,-.06),(1,(-10,3.4,17),(-1,7,0),1.05,-.04)),t_photo('L2',.5,.30,1.0),dj='booth',cols=c_eq(VIO,PCH),beams_=[VIO,PCH],amb=VIO,f=BT)),
 (44,48,shot(path((0,(0,17,30),(0,5,2),1.0,.08),(1,(6,12,27),(0,6,2),1.05,-.03)),t_split,dj='booth',cols=c_eq(BLUE,CYAN),beams_=[BLUE,CYAN,WHITE*.6],mode=1,f=BT)),
 (48,56,shot(path((0,(6,4.5,25),(0,7,0),1.1,.03),(1,(-6,5.5,23),(0,7,0),1.1,-.03)),t_logo(BLUE,CYAN,1.,.75),cols=c_eq(BLUE,CYAN),beams_=[BLUE,CYAN],crowd_=False,fg=star('A13',0),f=HIT)),
 (56,60,shot(path((0,(0,2.4,30),(0,6.4,0),1.25,0),(1,(0,2.9,24),(0,6.8,0),1.25,0)),t_word('BIGROOM TECHNO',None,BLUE,VIO,.92),cols=c_eq(CYAN,WHITE),beams_=[CYAN,VIO,WHITE*.6],jump=1.3,pt=lambda b,l,n:SEC(l),f=BT)),
 (60,64,shot(path((0,(-15,9,22),(0,6.5,0),1.05,-.08),(1,(-3,10,27),(0,6.5,0),1.05,.02)),t_word('No.16','DJANEMAG ASIA TOP50 2023',VIO,PCH,.66),cols=c_eq(VIO,PCH),beams_=[VIO,PCH],amb=VIO,mode=1,f=BT)),
 (64,72,shot(path((0,(5,2.6,36),(0,6,0),1.15,0),(1,(-3,4.6,30),(0,7,0),1.25,0)),t_fig('A03',GOLD*.8,PCH,'full',2.3),dj='booth',cols=c_sweep(GOLD*.8),lit=lambda b,l,n:.55+.45*smooth(l/6),beams_=[GOLD,PCH],g=lambda b,l,n:.07+.012*l,jump=.10,spread=.5,amb=GOLD,ph=lambda b,l,n:smooth(l/3),fl=False)),
 (72,80,shot(path((0,(0,22,38),(0,4,4),1.0,.10),(.6,(8,7,26),(0,6.5,0),1.05,0),(1,(9,4,21),(0,7,0),1.1,-.03)),t_logo(GOLD,PCH,1.,1.3),cols=c_eq(GOLD,WHITE),beams_=[GOLD,WHITE*.8,BLUE],amb=GOLD*.6+BLUE*.4,jump=1.3,g=.36,pt=lambda b,l,n:SEC(l),cf=lambda b,l,n:SEC(l),f=HIT)),
 (80,84,shot(path((0,(-5,4.5,24),(0,7,0),1.1,-.03),(1,(4,5,23),(0,7,0),1.1,.03)),t_logo(GOLD,VIO,1.,.75),cols=c_eq(GOLD,PCH),beams_=[GOLD,PCH],amb=GOLD,crowd_=False,cf=lambda b,l,n:SEC(l)+3.4,fg=star('A10',0,1560,(GOLD,PCH)),f=HIT)),
 (84,86,shot(path((0,(0,3,15),(0,6,2),1.05,.04),(1,(2,3.2,13),(0,6,2),1.05,0)),t_photo('L4',.55,.42,1.0),dj='booth',cols=c_eq(GOLD,PCH),beams_=[GOLD,WHITE*.7],amb=GOLD,cf=lambda b,l,n:SEC(l)+.6,crowd_=False,f=BT)),(86,88,shot(path((0,(0,3.2,34),(0,6.5,0),1.3,0),(1,(0,4,30),(0,6.8,0),1.35,0)),t_photo('L2',.5,.30,1.0),dj='booth',cols=c_eq(BLUE,WHITE),beams_=[BLUE,CYAN,WHITE*.7],jump=1.4,cf=lambda b,l,n:SEC(l)+1.5,f=BT)),
 (88,96,shot(path((0,(0,6.6,16),(0,7.4,0),1.0,0),(.15,(0,6.4,22),(0,7.2,0),1.0,0),(1,(0,7.5,36),(0,7,0),1.0,0)),t_logo(BLUE,VIO,1.6),cols=c_eq(BLUE*.6,CYAN*.6),lit=lambda b,l,n:1-smooth((l-5.6)/1.6),beams_=[BLUE,WHITE*.6],g=lambda b,l,n:.42*np.exp(-l*.55),jump=.15,pt=lambda b,l,n:SEC(l),cf=lambda b,l,n:SEC(l)+.2,ph=lambda b,l,n:.35*smooth((l-2)/2)*(1-smooth((l-6)/1.4)),f=HIT))]
