"""C  PEACH POP: cut-out stickers, sunbursts, print dots and a peach. Bright, fast, happy."""
from patterns import *
from patterns import _sh
CR=np.array([1.,.945,.85],np.float32); PC=np.array([1.,.56,.42],np.float32); HP=np.array([1.,.17,.46],np.float32); YE=np.array([1.,.80,.20],np.float32); MI=np.array([.30,.86,.74],np.float32); LV=np.array([.60,.46,.98],np.float32); PLUM=np.array([.20,.03,.16],np.float32); LP=np.array([1.,.72,.78],np.float32)
ANG=np.arctan2(NY-.04,NX).astype(np.float32); RAD=np.hypot(NX,NY-.04).astype(np.float32)
tw=lambda b:np.floor(b*5)/5                              # stickers move on twos, like stop motion
def wob(b,k=0,a=1.): return a*np.sin(np.floor(b*2)*2.4+k*1.7)
def burst(c1,c2,rot,n=14,tw_=0.):
    a=np.sin(ANG*n+rot*n+RAD*tw_); q=np.clip(a*np.maximum(RAD,.01)*H*S/n*.9+.5,0,1)[...,None]; return c1*(1-q)+c2*q
_DG=np.clip(.72-1.05*(NY+.5),0,1).astype(np.float32)
@functools.lru_cache(6)
def _dotbg(cell,up): return dots(_DG if up else _DG[::-1],cell)[...,None]
def dotbg(c1,c2,cell=17,up=False): q=_dotbg(cell,up); return c1*(1-q)+c2*q
def shadow(im,a,dx=12,dy=16,k=.26,sg=9): M=np.float32([[1,0,dx*S],[0,1,dy*S]]); dark(im,cv2.warpAffine(soft(a,sg),M,(PW,PH)),k,1-PLUM*.8)
def border(a,w): return np.clip((soft(a,w*.62)-.085)*9*S*w/14,0,1)[...,None].astype(np.float32)
def sticker(im,l,a,w=15,col=WHITE,k=.26):
    """white die-cut edge and a soft drop shadow"""
    e=np.maximum(border(a,w),a); shadow(im,e,k=k); mixc(im,e[...,0],col); mixl(im,l,a); return im
def person(im,n_,h,x,y,rot=0.,pop=1.,mode='day',w=15,col=WHITE,flip=False):
    if pop<=0: return im
    c,a=fig(n_,mode,h*pop,x,y+(1-pop)*h*.45,rot,flip); return sticker(im,c,a,w,col)
def spring(q,k=5.5,f=9.): return 0. if q<=0 else 1-np.exp(-k*q)*np.cos(f*q)
def disc(im,x,y,r,c): d=np.clip((r-np.hypot((NX*H+W/2)-x,(NY*H+H/2)-y))*S+.5,0,1)[...,None]; im[:]=im*(1-d)+np.asarray(c,np.float32)*d
def poly(im,P,c):
    P=np.array(P); x0,y0=np.floor(P.min(0)*S).astype(int)-2; x1,y1=np.ceil(P.max(0)*S).astype(int)+2; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,PW),min(y1,PH)
    if x1<=x0 or y1<=y0: return
    m=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillPoly(m,[np.int32((P*S-[x0,y0])*16)],255,cv2.LINE_AA,4); m=(m.astype(np.float32)/255)[...,None]; im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-m)+np.asarray(c,np.float32)*m
def star_(x,y,r,rot=0.,n=12,k=.80): return [(x+np.cos(rot+i*np.pi/n)*r*(1 if i%2==0 else k),y+np.sin(rot+i*np.pi/n)*r*(1 if i%2==0 else k)) for i in range(2*n)]
_c=np.random.default_rng(12); CF_=_c.random((260,6))
def paper(im,t,n=90,cols=(HP,YE,MI,WHITE,LV),burst_=None,sz=1.):
    """cut paper: triangles, bars, rings"""
    for i in range(n):
        a=CF_[i]; z=.5+a[2]
        if burst_ is None: x=(a[0]*1.2-.1)*W+30*np.sin(t*2+i); y=((a[1]+t*(.10+.12*z))%1.25-.12)*H
        else: e=1-np.exp(-burst_*3.2); th=a[0]*6.283; x=W/2+np.cos(th)*e*(300+1000*a[1]); y=H/2+np.sin(th)*e*(200+640*a[1])+380*burst_**2*z
        if not(-60<x<W+60 and -60<y<H+60): continue
        r=(13+15*a[3])*z*sz; q=a[4]*6+np.floor(t*10)/10*3*(a[5]-.5); c=cols[i%len(cols)]; k=i%4
        if k==0: poly(im,[(x+np.cos(q+j*2.094)*r,y+np.sin(q+j*2.094)*r) for j in range(3)],c)
        elif k==1: u,v=np.array([np.cos(q),np.sin(q)])*r*1.3,np.array([-np.sin(q),np.cos(q)])*r*.38; p=np.array([x,y]); poly(im,[p-u-v,p+u-v,p+u+v,p-u+v],c)
        elif k==2: poly(im,star_(x,y,r*1.1,q,5,.45),c)
        else:
            u,v=np.array([np.cos(q),np.sin(q)])*r*.75,np.array([-np.sin(q),np.cos(q)])*r*.45; p=np.array([x,y]); L=[p+u*(j-2)+v*(1 if j%2 else -1) for j in range(5)]; w=v*.55; poly(im,L+[m+np.array([0,r*.36]) for m in L[::-1]],c)
@functools.lru_cache(1)
def peach_():
    """the fruit: flat shapes, print dots for the blush. premultiplied RGBA 1400 px"""
    n=1400; k=2; t=np.linspace(0,2*np.pi,400); im=Image.new('L',(n*k,n*k)); 
    def m(P): i=Image.new('L',(n*k,n*k)); ImageDraw.Draw(i).polygon([(float(x)*n*k,float(y)*n*k) for x,y in P],fill=255); return np.array(i.resize((n,n),Image.LANCZOS)).astype(np.float32)/255
    th=t-np.pi/2; r=.36*(1+.035*np.cos(2*t))-.055*np.exp(-(np.minimum(t,2*np.pi-t)/.20)**2)+.035*np.exp(-((t-np.pi)/.26)**2); B=m(np.c_[.5+np.cos(th)*r*1.04,.585+np.sin(th)*r*.98])
    v,u=np.mgrid[0:n,0:n].astype(np.float32)/n; o=np.zeros((n,n,3),np.float32)+np.array([1.,.60,.40],np.float32); g=np.clip(1.25-np.hypot(u-.74,v-.70)/.34,0,1); d=np.zeros_like(g); R._dots(g*.95,15.,d); o=o*(1-d[...,None])+np.array([1.,.25,.42],np.float32)*d[...,None]
    s=np.linspace(0,1,60); cx=.495-.105*np.sin(s*2.6); cy=.245+.50*s; w=.0085*(1-s*.85); C=m(np.r_[np.c_[cx-w,cy],np.c_[cx+w,cy][::-1]]); o=o*(1-C[...,None])+np.array([.86,.16,.32],np.float32)*C[...,None]
    hl=np.linspace(0,1,40); a_=3.55+hl*.75; H_=m(np.r_[np.c_[.5+np.cos(a_)*.300,.585+np.sin(a_)*.285],np.c_[.5+np.cos(a_)*(.300-.034*np.sin(hl*np.pi)),.585+np.sin(a_)*(.285-.034*np.sin(hl*np.pi))][::-1]]); o=o*(1-H_[...,None])+H_[...,None]
    def leaf(x,y,L,wd,an): q=np.linspace(0,1,40); e=wd*np.sin(q*np.pi)**.8; p=np.r_[np.c_[q*L,-e],np.c_[q*L,e*.75][::-1]]; c_,s_=np.cos(an),np.sin(an); return m(np.c_[x+p[:,0]*c_-p[:,1]*s_,y+p[:,0]*s_+p[:,1]*c_])
    A=B.copy()
    for (x,y,L,wd,an),c in(((.50,.262,.33,.075,-.42),(.16,.70,.46)),((.50,.262,.25,.055,-2.62),(.10,.58,.42))): q=leaf(x,y,L,wd,an)[...,None]; o=o*(1-q)+np.array(c,np.float32)*q; A=np.maximum(A,q[...,0])
    q=m([(.488,.275),(.512,.275),(.527,.165),(.497,.160)])[...,None]; o=o*(1-q)+np.array([.42,.20,.16],np.float32)*q; A=np.maximum(A,q[...,0]); return np.dstack([o*A[...,None],A]).astype(np.float32)
def peach(im,x,y,d,rot=0.,sx=1.,sy=1.,edge=14):
    """d = size in px, (x,y) = centre; sx,sy = squash"""
    t=peach_(); n=t.shape[0]; k=d*S/n; f=1
    if k<.4: t=_ph(); f=n/t.shape[0]
    c,s=np.cos(rot),np.sin(rot); M=np.array([[c*sx,-s*sy],[s*sx,c*sy]])*k*f; p=M@np.array([t.shape[0]/2,t.shape[0]*.56]); o=np.clip(cv2.warpAffine(t,np.float32([[M[0,0],M[0,1],x*S-p[0]],[M[1,0],M[1,1],y*S-p[1]]]),(PW,PH),flags=cv2.INTER_LINEAR),0,1)
    return sticker(im,o[...,:3],o[...,3:],edge) if edge else over(im,o[...,:3],o[...,3:])
@functools.lru_cache(1)
def _ph(): return cv2.resize(peach_(),(350,350),interpolation=cv2.INTER_AREA)
def pop_letters(im,b,l,y,w,col,edge=WHITE,sh=PLUM,step=.12,j=1.,depth=16):
    """PEACH, five letters that hop one after another: solid side, white rim, colour"""
    L=letters()[0]; hh=max(m.shape[0] for m in L); tot=sum(m.shape[1] for m in L)+4*46; s=w/tot; x=W/2-w/2
    for i,m in enumerate(L):
        k=spring(l-i*step); hop=-46*j*abs(np.sin(np.pi*(b+i*.2)))**1.5; r=wob(b,i,.05*j)
        if k>0:
            q=s*k*S; cx=(x+m.shape[1]*s/2)*S; cy=(y+hop)*S; c,sn=np.cos(r)*q,np.sin(r)*q; M=np.float32([[c,-sn,cx-(c*m.shape[1]-sn*m.shape[0])/2],[sn,c,cy-(sn*m.shape[1]+c*m.shape[0])/2]]); a=cv2.warpAffine(m,M,(PW,PH))[...,None]
            e=border(a,17); u=e.copy()
            for d in range(1,depth//4+1): o=int(d*4*S); cv2.max(u[o:],e[:-o],u[o:])
            c_=col[i%len(col)] if isinstance(col,(list,tuple)) else col; mixc(im,u[...,0],sh); mixc(im,e[...,0],edge); mixc(im,a[...,0],c_)
        x+=(m.shape[1]+46)*s
    return im
def badge(im,x,y,r,s1,s2,c,rot,pop=1.,tc=WHITE):
    if pop<=0: return
    P=star_(x,y,r*pop,rot,14,.88); poly(im,[(u+10,v+14) for u,v in P],PLUM); poly(im,star_(x,y,r*pop*1.07,rot,14,.88),WHITE); poly(im,P,c); m=text(s1,140,900,125,-.03); stamp(im,m,x,y-(r*.12*pop if s2 else 0),tc,1.,.5,.56,r*1.45*pop*S/m.shape[1])
    if s2: m=text(s2,60,800,125,.02); stamp(im,m,x,y+r*.42*pop,tc,1.,.5,.56,r*1.15*pop*S/m.shape[1])
def tape(im,s,y,sp,b,bg,fg,h=92,rot=0.):
    """running banner"""
    m=text(s+'  /  ',int(h*.62),900,125,.0); m=np.hstack([m,np.zeros((m.shape[0],int(64*S)),np.float32)]); w=m.shape[1]; x=(b*sp*S)%w; t=np.zeros((int(h*S),PW+int(400*S)),np.float32); y0=int((h*S-m.shape[0])/2-h*.05*S); y0=max(y0,0); mm=m[:t.shape[0]-y0]
    for k in range(-1,int(t.shape[1]/w)+2):
        a=int(k*w+x-w); s0,s1=max(a,0),min(a+w,t.shape[1])
        if s1>s0: t[y0:y0+len(mm),s0:s1]=np.maximum(t[y0:y0+len(mm),s0:s1],mm[:,s0-a:s1-a])
    M=cv2.getRotationMatrix2D((t.shape[1]/2,t.shape[0]/2),rot,1.); M[0,2]+=PW/2-t.shape[1]/2; M[1,2]+=y*S-t.shape[0]/2; a=cv2.warpAffine(t,M,(PW,PH))[...,None]; q=cv2.warpAffine(np.ones_like(t),M,(PW,PH))[...,None]; shadow(im,q,0,10,.22,8); im[:]=im*(1-q)+q*(bg*(1-a)+fg*a)
def ff(b,l,sh=5,**k): return fx(**{**dict(bloom=.0,vig=.16,grain=.8,shake=sh*punch(b,9)),**k})
# ------------------------------------------------------------ shots
def c_fall(b,l,n):
    """a peach drops in and bounces on every kick"""
    im=dotbg(CR,LP,19); q=l%1; h=[900,430,330,300][min(int(l),3)]*(1 if l<6 else .75); y=(760-820*(1-min(l,1)**2)*1.) if l<1 else 760-h*4*q*(1-q); con=np.exp(-q*9)+np.exp(-(1-q)*9) if l>=.93 else 0; sx=1+.20*con; sy=1-.22*con
    e=np.clip(1-((NX*H-0)/(300-110*(760-y)/500))**2-((NY*H+H/2-985)/30)**2,0,1)[...,None]*.30; im*=1-e*(1-PLUM)
    if l>=1:
        k=q; 
        for i in range(12): a=-np.pi*(i+.5)/12; d0,d1=250+230*ease(k*2,2),250+330*ease(k*1.6,3); c_=np.array([np.cos(a),np.sin(a)*.62]); nrm=np.array([-c_[1],c_[0]])*7*(1-k); p=np.array([W/2,930]); k<.7 and poly(im,[p+c_*d0-nrm,p+c_*d1-nrm*.4,p+c_*d1+nrm*.4,p+c_*d0+nrm],HP)
    if l>=4: stamp(im,text('FROM JAPAN',74,900,125,.10),W/2,135,HP,1.,.5,.5,spring(l-4) or .01)
    im=peach(im,W/2,y+30*con,620,.10*np.sin(b*1.57),sx,sy); return im,ff(b,l,4)
CC=[('A03','THAILAND',HP,LP,YE),('A05','SINGAPORE',YE,CR,HP),('A01','HONG KONG',MI,CR,HP),('A12','TAIWAN',PC,YE,MI),('A11','PHILIPPINES',LV,LP,YE)]
def c_country(i):
    who,name,c1,c2,c3=CC[i]; sd=1 if i%2==0 else -1
    def one(b,l,n,j):
        w_,nm,a1,a2,a3=CC[j]; s_=1 if j%2==0 else -1; im=dotbg(a1,a1*.55+a2*.45,23,j%2==1); m=text(nm,330,900,125,-.04); q=fitw(m,W-110); 
        for r_ in range(2): stamp(im,m,W/2+(-1)**r_*(60-30*l),H*(.20+.30*r_),a2 if r_!=1 else WHITE,.95,.5,.5,q)
        im=person(im,w_,1480,W/2+s_*60,70,wob(b,j,1.6),.55+.45*spring(l+.12)); p=np.float32([[q,0,PW/2-m.shape[1]*q/2+(60-30*l)*S],[0,q,H*.82*S-m.shape[0]*q/2]]); a=cv2.warpAffine(m,p,(PW,PH))[...,None]; im=sticker(im,WHITE*a,a,13,PLUM,.2)      # the last row runs in front: the name is always readable
        k=spring(l-.35); return peach(im,W/2-s_*660,H*.50,330*k,wob(b,j,.12),1,1,12) if k>.02 else im
    def f(b,l,n):
        im=one(b,l,n,i); k=1-ease(l/.45,4)
        if k>.002 and i:                       # the page is pushed off by the next one
            pv=one(b,l+2,n,i-1) if S==1 or k>.01 else im; d=int(PW*(1-k)); o=np.empty_like(im); o[:,:PW-d]=pv[:,d:]; o[:,PW-d:]=im[:,:d]; im=o
        return im,ff(b,l,6)
    return f
@functools.lru_cache(24)
def polaroid(i): a=np.array(Image.open(f'{WORK}/fly/{i:02d}.png')).astype(np.float32)/255; o=np.ones((540,496,3),np.float32)*.985; o[24:472,24:472]=a; return np.dstack([o,np.ones((540,496),np.float32)])
def put(im,t,x,y,w,rot):
    h_,w0=t.shape[:2]; k=w*S/w0; a=np.deg2rad(rot); c,s=np.cos(a)*k,np.sin(a)*k; M=np.float32([[c,-s,x*S-(c*w0-s*h_)/2],[s,c,y*S-(s*w0+c*h_)/2]]); o=cv2.warpAffine(t,M,(PW,PH),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC); shadow(im,o[...,3:],8,12,.30,8); mixl(im,np.clip(o[...,:3],0,1),o[...,3:]); return im
_pp=np.random.default_rng(3); PP=[(((i*7)%23+.5)/23*W*1.02-20+_pp.uniform(-40,40),[230,560,880][i%3]+_pp.uniform(-60,60),_pp.uniform(-16,16)) for i in range(23)]
_FC={}
def c_flyers(b,l,n):
    """her real flyers land on the table, faster and faster"""
    im=burst(PC,PC*.55+YE*.45,b*.09,12); T=[i*.42 if i<8 else 3.36+(i-8)*.25 for i in range(23)]; done=[i for i in range(23) if l-T[i]>=.4]; key=len(done)
    if key not in _FC:                      # settled ones are kept as one layer
        _FC.clear(); lay=np.zeros((PH,PW,4),np.float32)
        for i in done:
            x,y,r=PP[i]; t=polaroid(i); k=400*S/496; a=np.deg2rad(r); c,s=np.cos(a)*k,np.sin(a)*k; M=np.float32([[c,-s,x*S-(c*496-s*540)/2],[s,c,y*S-(s*496+c*540)/2]]); o=np.clip(cv2.warpAffine(t,M,(PW,PH),flags=cv2.INTER_AREA),0,1); q=soft(o[...,3:],8); q=cv2.warpAffine(q,np.float32([[1,0,8*S],[0,1,12*S]]),(PW,PH))[...,None]*.30; lay[...,:3]*=1-q; lay[...,3:]=lay[...,3:]*(1-q)+q; lay=lay*(1-o[...,3:])+o
        _FC[key]=lay
    lay=_FC[key]; im=im*(1-lay[...,3:])+lay[...,:3]
    for i in range(23):
        q=l-T[i]
        if 0<=q<.4: k=ease(q/.4,3); x,y,r=PP[i]; im=put(im,polaroid(i),x+(W/2-x)*0,y,400*(2.3-1.3*k),r+50*(1-k))
    if l>=4.5: k=spring(l-4.5); badge(im,W/2,H/2,330,'12','COUNTRIES',HP,tw(b)*.35,k)
    return im,ff(b,l,4+l*.8,zb=.05*smooth((l-8)/2))
def c_dive(b,l,n):
    """into the peach"""
    u=l/n; im=burst(YE,HP,b*.5,14); d=520*np.exp(2.9*smooth(u)**1.5*1.0); im=peach(im,W/2+d*.05*u,H/2+d*.06*u,d,.25*u); k=smooth((u-.72)/.28); im=im*(1-k)+PC*k; return im,ff(b,l,8+10*u,zb=.10*u)
def c_void(b,l,n):
    im=flat(PC); q=1-smooth((l-.15)/1.2); k=smooth((l-1.0)/.7); r=26+10*np.sin(l*6); y=H/2-0
    im=peach(im,W/2,y,150*(1+.12*np.sin(l*12.5)*(l<1))*(1-smooth((l-1.55)/.35))+.5,.12*np.sin(l*25)*k,1,1,8); return im*(1-.0*q),ff(b,l,0,vig=.35)
def c_drop(who,c1,c2,col,h=1180,sh=PLUM,rev=1):
    def f(b,l,n):
        im=burst(c1,c2,rev*(b*.10+.05*ease(b%1,4)),14,.0); r=RAD; im=im*(1-.0); paper(im,b*.4,40)
        im=pop_letters(im,b,l+.25,H*.33,1560,col,sh=sh)
        if l<2.4: paper(im,b*.4,170,burst_=l*.4+.02,sz=1.3)
        if l>=2: im=person(im,who,h*(1+.018*punch(b,8)),W/2,H*.33+(1-min(spring(l-2),1.06))*800,wob(b,1,1.4))
        return im,ff(b,l,9+18*np.exp(-l*3),flash=0,zb=.10*np.exp(-l*5))
    return f
def _plut(a,b_,c): return lut([(0,a),(.32,a),(.62,b_),(1,c)])
for k,(a,b_,c) in enumerate(((PLUM,HP,CR),(PLUM,PC,YE),(PLUM,MI*.9,CR),(PLUM,LV,LP),(PLUM,HP,YE),(PLUM,MI*.8,YE),(PLUM,PC,CR),(PLUM,LV*.9,CR))): LUTS[f'p{k}']=_plut(a,b_,c)
PB=(YE,LV,HP,MI,PC,CR,LV,YE)
@functools.lru_cache(20)
def panel(who,k,w,h):
    s=_sh(who,f'p{k}'); q=h*1.55/len(s); a=cv2.warpAffine(s,np.float32([[q,0,w/2-s.shape[1]*q/2],[0,q,h*.05]]),(w,h),flags=cv2.INTER_AREA); return PB[k]*(1-a[...,3:])+a[...,:3]
def c_pop(who,C=4,Rr=2):
    """print-shop repeats; the inks change places on the beat"""
    def f(b,l,n):
        im=flat(WHITE); g=int(9*S); w,h=PW//C,PH//Rr; i0=int(l)
        for j in range(C*Rr):
            x,y=(j%C)*w,(j//C)*h; k=(j*3+i0*5+(j//C)*3)%8; t=panel(who[j%len(who)],k,w-g,h-g); q=ease(((l%1)-.03*(j%C))/.3,3) if i0 else ease((l-j*.05)/.3,3); t0=panel(who[j%len(who)],(k-5)%8,w-g,h-g) if i0 else np.ones_like(t); d=int((w-g)*q); a=t0.copy(); a[:,:d]=t[:,:d]; im[y+g//2:y+g//2+h-g,x+g//2:x+g//2+w-g]=a
        return im,ff(b,l,6)
    return f
def c_style(b,l,n):
    im=dotbg(MI,MI*.5+YE*.5,23); 
    for i in range(5): tape(im,'HARDSTYLE',H*(.08+.21*i)+14*np.sin(b*1.57+i),(-1)**i*230,b+.25*ease(b%1,4),(HP,WHITE,YE,WHITE,HP)[i],(WHITE,HP,PLUM,HP,WHITE)[i],168,-5.)
    im=person(im,'A05',1500*(1+.015*punch(b,8)),W/2,50,wob(b,2,1.8),spring(l+.05)); return im,ff(b,l,8)
def c_rank(s1,s2,sub,who,c1,c2,cb,sd):
    def f(b,l,n):
        im=burst(c1,c2,sd*b*.07,12); im=person(im,who,1500*(1+.015*punch(b,8)),W/2+sd*400,50,wob(b,3,1.5),spring(l+.1)); badge(im,W/2-sd*430,H*.44,340,s1,None,cb,tw(b)*.3,spring(l-.2)); tape(im,s2,H-150,sd*60,b,PLUM,WHITE,110,-2.) if l>.5 else None; tape(im,sub,H-62,-sd*50,b,YE,PLUM,66,-2.) if l>.8 else None
        return im,ff(b,l,7)
    return f
def c_rain(b,l,n):
    """break: slow motion, a peach shower"""
    u=l/n; t=NY[...,None]+.5; im=(LP*(1-t)+CR*t)*(1-.0)+0*t; q=_dotbg(27,False); im=im*(1-q*.35)+q*.35*PC
    r=np.random.default_rng(6); P=[(r.random(),r.random(),r.uniform(.35,1.),r.uniform(-1,1)) for _ in range(15)]
    def rain(im,near):
        for x,y,z,a in P:
            if (z>.72)==near: im=peach(im,x*W*1.04-40,((y+u*(.45+.9*z)*1.1)%1.35-.17)*H,(110 if not near else 230)*z+20,a+l*.22*a,1,1,7)
        return im
    im=rain(im,False); im=person(im,'A03',1560*(1+.05*u),W/2,52-26*u,.8*np.sin(l*.785)); im=rain(im,True); k=smooth((l-6)/2); im=im*(1-.0); return im,ff(b,l,2+8*k,zb=.08*k)
def c_jump(b,l,n):
    im=burst(HP,PC,-b*.12,14); paper(im,b*.4,170,burst_=l*.4+.03,sz=1.4); k=spring(l+.1); hop=-60*abs(np.sin(np.pi*b))
    im=pop_letters(im,b,l+.4,H*.52,1780,YE,j=.6); im=person(im,'L2x',1420*(1+.015*punch(b,8)),W/2+20,60+hop+(1-k)*300,wob(b,1,2.)); return im,ff(b,l,10+16*np.exp(-l*3),zb=.08*np.exp(-l*5))
def c_live(b,l,n):
    """tour photographs, taped up one per beat"""
    im=dotbg(YE,PC,21,True)
    for i,(k,x,y,w,r,cx,cy) in enumerate((('L1',480,470,760,-7,.5,.42),('L4',1400,360,860,5,.55,.45),('L2',980,640,740,-2,.5,.40),('L3',1560,740,560,9,.45,.62))):
        q=l-i*.75
        if q>0: e=ease(q/.35,3); im=put(im,photo_(k,cx,cy),x,y,w*(1.9-.9*e)*(1+.01*punch(b,8)),r+25*(1-e)+wob(b,i,.8))
    return im,ff(b,l,8)
@functools.lru_cache(6)
def photo_(k,cx,cy): s=still(k); sh,sw=s.shape[:2]; c=min(sw,sh); x0=int(np.clip(cx*sw-c/2,0,sw-c)); y0=int(np.clip(cy*sh-c/2,0,sh-c)); a=cv2.resize(s[y0:y0+c,x0:x0+c],(1080,1080),interpolation=cv2.INTER_AREA).astype(np.float32)/255; o=np.ones((1290,1180,3),np.float32)*.985; o[50:1130,50:1130]=np.clip((a-.5)*1.08+.52,0,1); return np.dstack([o,np.ones((1290,1180),np.float32)])
def c_cast(b,l,n):
    """the whole wardrobe turns up"""
    im=burst(MI,YE,b*.10,16); paper(im,b*.4,50)
    for i,(w,x,h,y) in enumerate((('A01',185,1180,260),('A12',1735,1180,260),('A11',590,1240,210),('A05',1390,1240,210),('A13',960,1420,110))): im=person(im,w,h*(1+.012*punch(b,8)),x,y-26*abs(np.sin(np.pi*(b+i*.5))),wob(b,i,1.6),spring(l-i*.28+.15),w=12)
    return im,ff(b,l,8)
def c_final(b,l,n):
    im=burst(PC,PC*.6+LP*.4,b*.03,14); 
    if l<3: paper(im,b*.4,200,burst_=l*.4+.02,sz=1.4)
    else: paper(im,b*.4,40)
    k=spring(l+.12); q=l%1; con=np.exp(-l*3)*.0; im=peach(im,W/2,300-34*abs(np.sin(np.pi*b))*np.exp(-max(l-3,0)*.5),470*k+1,.07*np.sin(b*1.57)); im=pop_letters(im,b,l+.1,H*.685,1420,HP,j=float(np.exp(-max(l-2.5,0)*.8)))
    if l>1.6: tape(im,'BIGROOM TECHNO  /  HARD TECHNO  /  HARDSTYLE',H-74,-70,b,PLUM,WHITE,80,0.)
    e=smooth((l-6.3)/.9); return im*(1-e),ff(b,l,20*np.exp(-l*3)+3*np.exp(-l*.6)*punch(b,8),zb=.10*np.exp(-l*5))
SHOTS=[(0,8,c_fall),*[(8+2*i,10+2*i,c_country(i)) for i in range(5)],(18,28,c_flyers),(28,30,c_dive),(30,32,c_void),(32,40,c_drop('A13',HP,PC,(YE,WHITE,YE,WHITE,YE))),(40,48,c_pop(('A05',))),(48,56,c_style),
 (56,60,c_rank('No.1','FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022','A10',YE,CR,HP,1)),(60,64,c_rank('No.16','DJANEMAG ASIA TOP50 2023','FROM JAPAN  /  TO THE WORLD','A01',LV,LP,HP,-1)),(64,72,c_rain),(72,76,c_jump),(76,80,c_live),(80,84,c_pop(('A03','A13','A01','A10','A05'),5,2)),(84,88,c_cast),(88,96,c_final)]
