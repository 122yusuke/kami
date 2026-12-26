"""F  BLOSSOM: black lacquer, gold leaf and a storm of peach petals."""
from cine import *
GOLD=np.array([1.,.70,.32],np.float32); LG=np.array([1.,.86,.58],np.float32); PK=np.array([1.,.50,.62],np.float32); LAC=np.array([.022,.012,.014],np.float32); VER=np.array([.80,.10,.09],np.float32)
sec=lambda b:b*27/60
# ---- petals
@functools.lru_cache(8)
def petal(k):
    """one petal, 256 px, premultiplied; k = blur level"""
    n=256; v,u=np.mgrid[0:n,0:n].astype(np.float32)/n*2-1; r=np.random.default_rng(1); y=np.clip((v+.92)/1.84,0,1); w=.70*np.clip(np.sin(y**.80*np.pi),0,1)**.62*(1-.10*y); a=np.clip((w-np.abs(u))*n/5,0,1)*(np.abs(v)<.92); nt=np.clip((v-(-.80+.0)-0*u)*30,0,1); a*=nt
    x=u/np.maximum(w,.02); ve=.5+.5*np.sin(x*22+3*np.sin(y*3)); c=np.stack([.98-.05*(1-y),.76-.36*y**1.6-.05*ve*y,.78-.30*y**1.6-.04*ve*y],-1)*(1-.18*np.abs(x)[...,None]**3)*(.90+.12*np.cos(x*2.2+.6))[...,None]; o=np.dstack([np.clip(c,0,1)*a[...,None],a]).astype(np.float32); o=cv2.copyMakeBorder(o,64,64,64,64,cv2.BORDER_CONSTANT,value=0)
    return o if k==0 else cv2.GaussianBlur(o,(0,0),k)
@njit(fastmath=True,cache=True)
def splat(im,t,cx,cy,a,b,c,d,g0,g1,g2,al):
    """affine sprite: (a b; c d) maps sprite half-size to pixels; keeps its own small box, bilinear"""
    H,W,_=im.shape; n=t.shape[0]; ex=abs(a)+abs(b); ey=abs(c)+abs(d); x0,x1=max(int(cx-ex)-1,0),min(int(cx+ex)+2,W); y0,y1=max(int(cy-ey)-1,0),min(int(cy+ey)+2,H); D=a*d-b*c
    if abs(D)<1e-3 or x1<=x0 or y1<=y0: return
    for j in range(y0,y1):
        for i in range(x0,x1):
            X=i-cx; Y=j-cy; u=(d*X-b*Y)/D; v=(-c*X+a*Y)/D
            if u<=-1 or u>=1 or v<=-1 or v>=1: continue
            p=(u+1)*.5*(n-1.01); q=(v+1)*.5*(n-1.01); I=int(p); J=int(q); fx_=p-I; fy=q-J; w0,w1,w2,w3=(1-fx_)*(1-fy),fx_*(1-fy),(1-fx_)*fy,fx_*fy; A=(t[J,I,3]*w0+t[J,I+1,3]*w1+t[J+1,I,3]*w2+t[J+1,I+1,3]*w3)*al
            if A<=.002: continue
            r=t[J,I,0]*w0+t[J,I+1,0]*w1+t[J+1,I,0]*w2+t[J+1,I+1,0]*w3; g=t[J,I,1]*w0+t[J,I+1,1]*w1+t[J+1,I,1]*w2+t[J+1,I+1,1]*w3; b_=t[J,I,2]*w0+t[J,I+1,2]*w1+t[J+1,I,2]*w2+t[J+1,I+1,2]*w3; e=1-A; im[j,i,0]=im[j,i,0]*e+r*al*g0; im[j,i,1]=im[j,i,1]*e+g*al*g1; im[j,i,2]=im[j,i,2]*e+b_*al*g2
_r=np.random.default_rng(17); PT=_r.random((900,9))
def petals(im,t,n=120,near=False,wind=1.,burst_=None,gold=.12,light=1.,sz=1.,spin=1.,vortex=0.,safe=None):
    """n petals in a 3D box. burst_ = seconds since an explosion. near=True draws only the soft foreground ones"""
    L=[]
    for i in range(n):
        a=PT[i]; z=.55+3.6*a[2]**.7
        if (z<1.05)!=near: continue
        if burst_ is None:
            x=((a[0]+t*.055*wind*(1+.5*a[3])+.02*np.sin(t*1.1+a[4]*6))%1.3-.15-.5)*2.1*z*1.15; y=((a[1]+t*(.05+.03*a[5])*(1+.25*wind))%1.3-.15-.5)*1.25*z*1.1+.06*np.sin(t*1.7+a[3]*6)
            if vortex: th=a[0]*6.283+t*(1.2+a[5])*vortex; q=(.45+1.5*a[1])*(1-.45*min(vortex-1,1)*0); x,y=np.cos(th)*q*1.3,np.sin(th)*q*.62-.1+.3*(a[4]-.5)
        else:
            th=a[0]*6.283; v=(.35+1.5*a[1]); q=v*(1-np.exp(-burst_*2.6))+.10*burst_; x=np.cos(th)*q*1.6; y=np.sin(th)*q*.95+.11*burst_**1.6; z=.55+3.6*a[2]**.7-.25*min(burst_,1)
        L.append((z,x,y,i))
    for z,x,y,i in sorted(L,reverse=True):
        a=PT[i]; X=(x/z*.95*H+W/2)*S; Y=(y/z*.95*H+H/2)*S; r=.070*(.75+.6*a[6])/z*H*S*sz*1.5
        if not(-r*2<X<PW+r*2 and -r*2<Y<PH+r*2): continue
        fade=1. if not safe else smooth((np.hypot((X/S-safe[0]),(Y/S-safe[1])*.85)-safe[2])/110)      # nothing crosses her face
        if fade<.02: continue
        p=t*(1.3+1.6*a[7])*spin+a[8]*6.28; q=t*(.9+1.4*a[5])*spin+a[4]*6.28; ro=a[3]*6.28+t*.6*spin*(a[6]-.5); k1=np.cos(p); k2=.45+.55*abs(np.cos(q)); c,s=np.cos(ro),np.sin(ro); sh=(.70+.42*abs(k1*.6+.4*np.sin(q)))*light*(1. if z<2.6 else 1-.16*(z-2.6)); bl=max(abs(z-1.75)-.55,0)*(9 if z<1.2 else 3); B=0 if bl<1.2 else 3 if bl<4.5 else 7 if z>1 else 11; w=max(abs(k1),.10)*np.sign(k1 if k1 else 1)
        g=(1.25,.98*1.05,.50) if a[6]<gold else (1.,1.,1.); splat(im,petal(B),X,Y,r*w*c,-r*k2*s,r*w*s,r*k2*c,g[0]*sh,g[1]*sh,g[2]*sh,(.96 if z>1.05 else .80)*fade)
    return im
def dust(t,n=170,g=1.,up=.03,col=GOLD):
    """gold dust, twinkling"""
    q=2 if S>1 else 1; o=np.zeros((540*q,960*q,3),np.float32)
    for i in range(n):
        a=PT[i+500-n//2] if n<700 else PT[i%900]; x=((a[0]+.01*np.sin(t+a[3]*9)+t*.006)%1)*960*q; y=((a[1]-t*up*(.4+a[2]))%1)*540*q; k=g*(.25+.75*max(np.sin(t*(2+3*a[4])+a[5]*9),0)**3)*(.4+a[6]); r=(.35+1.1*a[7]**3)*q; cv2.circle(o,(int(x*8),int(y*8)),int(max(r,.5)*8),tuple(float(v*k) for v in col),-1,cv2.LINE_AA,3)
    return cv2.resize(o,(PW,PH),interpolation=cv2.INTER_LINEAR)
# ---- gold leaf, asanoha lattice, sun
@functools.lru_cache(2)
def leaf(seed=0):
    """squares of beaten gold with creases and worn edges"""
    r=np.random.default_rng(seed); h,w=(1080,1920); n=216; o=np.zeros((h,w),np.float32); f=cv2.resize(r.standard_normal((68,120)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); f2=cv2.resize(r.standard_normal((270,480)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); cr=np.exp(-np.abs(f+.35*f2)*7)
    v,u=np.mgrid[0:h,0:w]; j,i=v//n,u//n; g=r.uniform(.80,1.08,(6,10))[j,i]; e=np.minimum(np.minimum(u%n,n-u%n),np.minimum(v%n,n-v%n)); o=g*(.80+.05*f+.05*f2)+.10*cr+.13*np.exp(-e/1.6); return cv2.resize(o.astype(np.float32),(PW,PH),interpolation=cv2.INTER_CUBIC)
def goldleaf(b,k=1.,seed=0):
    """gold leaf under a light that walks across"""
    q=(leaf(seed)*(.58+.72*np.exp(-((NX*.8+NY*.5-1.1*np.sin(b*.20))/.55)**2)))[...,None]*k; return np.clip(q*np.array([1.02,.68,.28],np.float32)+np.maximum(q-.72,0)*np.array([.1,.5,.9],np.float32),0,1.3)
@functools.lru_cache(2)
def asanoha(sz=150,wd=1.5):
    """hemp-leaf lattice, line mask"""
    im=np.zeros((PH,PW),np.uint8); a=sz*S; h=a*.8660254; ln=lambda p,q: cv2.line(im,tuple(int(v*16) for v in p),tuple(int(v*16) for v in q),255,max(int(wd*S),1),cv2.LINE_AA,4)
    for j in range(-1,int(PH/h)+2):
        for i in range(-1,int(PW/a)+2):
            x=i*a+(j%2)*a/2; y=j*h; A,B,C,D=(x,y),(x+a,y),(x+a/2,y+h),(x-a/2,y+h)
            for T in((A,B,C),(A,C,D)):
                g=(sum(p[0] for p in T)/3,sum(p[1] for p in T)/3)
                for k in range(3): ln(T[k],T[(k+1)%3]); ln(T[k],g)
    return im.astype(np.float32)/255
def lacquer(b,g=.16,pat=.10):
    im=flat(LAC)+glow(.2*np.sin(b*.1),.1,.9,VER,.05)+glow(0,-.1,.75,GOLD,.05); m=asanoha()*np.exp(-((NX-1.2*np.sin(b*.13))/.55)**2)*g+asanoha()*pat*.35; return im+m[...,None]*GOLD
def sun(im,x,y,r,col,k=1.,tex=None):
    d=np.clip((r-np.hypot(NX*H-x+W/2,NY*H-y+H/2))*S+.5,0,1)[...,None]*k; return im*(1-d)+d*(col if tex is None else tex)
def silk(b,k=.5,sc=2.0,ox=0.): return liquid(b*.12,sc,.38,b*.12,1,ox,0,1.,k)
def floor(im,b,y=.66,g=.5):
    """still black water"""
    hy=int(PH*y); f=im[max(2*hy-PH,0):hy][::-1]; h=len(f); X,Y=grid(); X,Y=X[:h],Y[:h]; d=Y/h; rp=(7*np.sin(Y/S*.11*(1.6-d)+b*1.1)+4*np.sin(Y/S*.25+X/S*.004-b*1.7))*S*(.2+d); im[hy:hy+h]=cv2.remap(f,X+rp,Y+rp*.3,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)*(np.linspace(g,g*.25,h)[:,None,None]).astype(np.float32)+LAC*.6; return im
def goldtype(im,m,b,k=1.,y=0):
    """type cut from gold: metallic ramp plus a bevelled glint"""
    a=m if m.ndim==2 else m[...,0]; q=.62+.38*np.sin(NY*9+NX*2.2-b*.5)+.5*np.exp(-((NX-1.5*np.sin(b*.35))/.18)**2); g=np.clip(q[...,None]*np.array([1.,.72,.36],np.float32)+np.maximum(q-.85,0)[...,None]*np.array([.1,.45,.7],np.float32),0,1.35); a=(a*k)[...,None]; return im*(1-a)+g*a
def shade(im,m,k=.45,sg=14): im*=1-(soft(m,sg)*k)[...,None]; return im
# ---- a branch in flower
_br=None
def branch():
    global _br
    if _br is None:
        r=np.random.default_rng(23); seg=[]; fl=[]
        def go(x,y,a,L,w,d):
            for k in range(7):
                x1,y1=x+np.cos(a)*L/7,y+np.sin(a)*L/7; seg.append((x,y,x1,y1,w*(1-.07*k),d+k/9)); x,y=x1,y1; a+=r.uniform(-.17,.17)-.012
                if d>.6 and r.random()<.62: fl.append((x+r.uniform(-16,16),y+r.uniform(-16,16),r.uniform(30,56),r.uniform(0,6.28),d+k/9+r.random()*.8))
                if k in(2,4,6) and w>3: go(x,y,a+r.choice([-1,1])*r.uniform(.45,.95),L*r.uniform(.50,.72),w*.58,d+k/9+.25)
        go(-40,820,-.42,1050,26,0.); _br=(seg,sorted(fl,key=lambda f:f[2]))
    return _br
def bloom_(im,b,grow,x=0.,y=0.,s=1.,flip=False,light=1.):
    """grow 0..5 draws the branch out and opens the flowers one after another"""
    seg,fl=branch(); fxy=lambda px,py: ((W-(px*s+x) if flip else px*s+x)*S,(py*s+y+3*np.sin(b*.5+px*.004))*S)
    for sh,c in((0,(.10,.055,.045)),(-.28,(.42,.25,.16))):
        for x0,y0,x1,y1,w,d in seg:
            if d<grow: p,q=fxy(x0,y0+sh*w),fxy(x1,y1+sh*w); cv2.line(im,tuple(int(v*16) for v in p),tuple(int(v*16) for v in q),tuple(v*light for v in c),max(int(w*s*S*(1 if sh==0 else .28)),1),cv2.LINE_AA,4)
    for fx0,fy0,r,a0,d in fl:
        k=spring((grow-d)*.9)
        if k<=.02: continue
        X,Y=fxy(fx0,fy0); r1=r*s*S*k*.62
        for j in range(5):
            a=a0+j*1.2566+.02*np.sin(b+fx0); c,sn=np.cos(a),np.sin(a); L=(.86+.14*np.cos(a-.9))*light; splat(im,petal(0),X+c*r1*.62,Y+sn*r1*.62,-sn*r1*.98,-c*r1,c*r1*.98,-sn*r1,L,L*.97,L,1.)
        for j in range(11):
            a=a0+.3+j*.571; e=(X+np.cos(a)*r1*.42,Y+np.sin(a)*r1*.42); cv2.line(im,(int(X*16),int(Y*16)),(int(e[0]*16),int(e[1]*16)),(.95*light,.30*light,.42*light),max(int(1.1*s*S),1),cv2.LINE_AA,4); cv2.circle(im,(int(e[0]*16),int(e[1]*16)),int(2.3*s*S*16),(1.*light,.78*light,.30*light),-1,cv2.LINE_AA,4)
    return im
def spring(q,k=5.,f=7.): return 0. if q<=0 else 1-np.exp(-k*q)*np.cos(f*q)
def cap_(im,s,x,y,k,sz=34,tr=.36,ax=.5,col=LG): stamp(im,ty(s,sz,'Bodoni-500',tr),x,y,col,k,ax,.5)
# ------------------------------------------------------------ shots
def f_night(b,l,n):
    """one petal, then a few, over black water"""
    u=l/n; im=lacquer(b,.10*smooth(l/4),.02); im+=glow(0,.08,.65,GOLD,.10*smooth(l/5)); cap_(im,'FROM JAPAN',W/2,H*.36,smooth((l-1.5)/1.5)*(1-smooth((l-7)/.8)),44,.6); im=petals(im,b*.45+6,int(14+50*u*u),False,.6,gold=0.); im=floor(im,b,.66,.55); im=petals(im,b*.45+6,int(20+60*u),True,.8,gold=0.); im+=dust(b*.45,120,.7*smooth(l/3)); return im,fx(bloom=.6,vig=.75,grain=.9)
def f_branch(b,l,n):
    im=lacquer(b,.16,.05); im+=glow(.25,-.1,.8,GOLD,.14); k=smooth((l-1)/2); im=sun(im,1240,470,300*spring(l*.5+.3),None,1.,goldleaf(b,.85)); im=bloom_(im,b,l*.52+.4,-30,40,1.06); im=petals(im,b*.45,40,False,.8); N=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES'); J=('タイ','シンガポール','香港','台湾','フィリピン'); i=min(int(l/1.6),4); q=l-i*1.6; a=smooth(q/.25)*(1-smooth((q-1.4)/.2)*(i<4)); m=mask(ty(J[i],150 if len(J[i])<5 else 96,'YujiSyuku',.02,True),300,370); im=goldtype(im,m,b,a); cap_(im,N[i],360,960,a,40,.34); return petals(im,b*.45,60,True,.8),fx(bloom=.5,vig=.6,grain=.9)
def f_muse(who,side,bg='silk',kanji=None,lines=None,h=1580,y=40,num=None):
    """portrait in gold light"""
    def f(b,l,n):
        u=l/n; X=W/2+side*300
        if bg=='leaf': im=goldleaf(b,.80+.10*punch(b,5),1)
        elif bg=='silk': im=silk(b,.62+.15*punch(b,5),2.,side)
        elif bg=='red': im=flat(VER*.62)*(1.05-.5*np.hypot(NX,NY)[...,None])+asanoha()[...,None]*GOLD*(.20+.12*punch(b,5))
        else: im=lacquer(b,.22+.1*punch(b,5),.10); im=sun(im,X,440,400*(1+.015*punch(b,5)),None,1.,goldleaf(b,.95))
        if kanji: m=mask(ty(kanji,900,'YujiSyuku'),W/2-side*480,H*.47,1.04-.04*ease(l/.6,4)); im=goldtype(im,m,b,.95) if bg!='leaf' else im*(1-.92*m[...,None])+m[...,None]*.92*LAC
        im=petals(im,b*.45,90,False,1.3,gold=.2 if bg!='leaf' else 0.); e=ease(l/.7,4); c,a=fig(who,'full',h*(1+.045*u+.008*punch(b,6)),X+side*(1-e)*200,y-16*u); im*=1-.45*np.clip(soft(a,34)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,GOLD,-10,3,12,.9)+rim(a,PK,10,3,12,.55)
        ink=LAC if bg=='leaf' else LG
        if num: m=mask(ty(num,330,'Bodoni-500',-.01),W/2-side*430,H*.42); im=goldtype(shade(im,m),m,b,smooth(l/.2)) if bg!='leaf' else im*(1-m[...,None])+m[...,None]*LAC
        for i,s in enumerate(lines or ()): cap_(im,s,W/2-side*430,H*.42+190+i*58,smooth((l-.6-.3*i)/.4),36 if i==0 else 27,.14,.5,ink)
        im=petals(im,b*.45,150,True,1.5,safe=(X,440,360)); im+=dust(b*.45,130,.6); return im,fx(bloom=.55,vig=.55,grain=.8,split=6*np.exp(-l*5),shake=4*punch(b,8))
    return f
def f_storm(b,l,n):
    """petals wind up into a storm around the character 桃"""
    u=l/n; im=lacquer(b,.18,.06)+glow(0,0,.7,GOLD,.10+.2*u); m=mask(ty('桃',820,'YujiSyuku'),W/2,H/2,.86+.22*u*u); im=goldtype(im,m,b,smooth(l/.5)); im=petals(im,b*.45*(1+.8*u),int(140+260*u),False,1,vortex=1.+1.2*u,spin=1.5); im=petals(im,b*.45*(1+.8*u),int(140+260*u),True,1,vortex=1.+1.2*u,spin=1.5); return im,fx(bloom=.6+.2*u,vig=.6,grain=.9,shake=3+9*u,split=2+8*u,zb=.10*u*u)
def f_void(b,l,n):
    im=flat(LAC*.6); a=(1-smooth((l-1.6)/.3)); p=ease(l/2.,1.4); r=70*S; ph=l*3.1; splat(im,petal(0),PW*.5+np.sin(l*2.4)*60*S,PH*(.18+.36*p),r*np.cos(ph)*.8+8,-r*.35,r*.3,r*.9,1.,1.,1.,1.); return floor(im,b,.70,.5)*a,fx(bloom=.6,vig=.7,grain=.9)
def f_drop(sd=1,bg='silk',dist=5.25):
    """the storm bursts and leaves the logo in solid gold"""
    def f(b,l,n):
        im=silk(b,.46+.14*punch(b,5),1.7,sd*2) if bg=='silk' else flat(VER*.55)*(1.1-.55*np.hypot(NX,NY)[...,None])+asanoha()[...,None]*GOLD*(.18+.14*punch(b,5)); im=petals(im,b*.45,200,False,1.2,burst_=sec(l)+.03 if l<5 else None,gold=.25) if l<5 else petals(im,b*.45,110,False,1.4,gold=.25)
        c,a=metal(rx=.08*np.sin(b*.3),ry=sd*.32*np.sin(b*.39),dist=dist-1.0*(1-ease(l,4))-.10*punch(b,6),cx=-.12*np.sin(sd*.32*np.sin(b*.39)),L=b*.42,kind=1,t=b); im*=1-.60*soft(a,34)[...,None]; im=over(im,c*1.15,a); im=petals(im,b*.45,240,True,1.2,burst_=sec(l)+.03,gold=.2) if l<3 else petals(im,b*.45,150,True,1.4,gold=.2); im+=dust(b*.45,170,.9)
        return im,fx(bloom=.7,vig=.6,grain=.8,shake=20*np.exp(-l*3)+6*punch(b,8),split=14*np.exp(-l*4)+1,flash=.30*np.exp(-l*7),zb=.09*np.exp(-l*5))
    return f
FACE=dict(L4=(940,430,300),L2=(1170,690,330),L1=(570,470,430))
def f_live(k,cx,cy,z):
    def f(b,l,n):
        u=l/n; s=still(k); sh,sw=s.shape[:2]; q=max(PW/sw,PH/sh)*(z+.06*u+.012*punch(b,8)); M=np.float32([[q,0,PW/2-np.clip(cx*sw,PW/2/q,sw-PW/2/q)*q],[0,q,PH/2-np.clip(cy*sh,PH/2/q,sh-PH/2/q)*q]]); im=full(cv2.warpAffine(s,M,(PW,PH),flags=cv2.INTER_CUBIC),1.05,1.12); im=screen(im,leak(b,GOLD,PK,.26,l*.3)); im=petals(im,b*.45,70,False,1.8,safe=FACE[k]); im=petals(im,b*.45,170,True,1.8,safe=FACE[k]); return im+dust(b*.45,120,.7),fx(bloom=.6,vig=.65,grain=1.,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def f_byobu(who,word):
    """six folding screens of gold leaf open on her"""
    def f(b,l,n):
        u=l/n; im=flat(VER*.50)*(1.1-.5*np.hypot(NX,NY)[...,None])+asanoha()[...,None]*GOLD*.22; im=petals(im,b*.45,70,False,1.); c,a=fig(who,'full',1600*(1.02+.04*u+.008*punch(b,6)),W/2,46); im*=1-.4*np.clip(soft(a,34)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,GOLD,-10,3,12,.9)+rim(a,GOLD,10,3,12,.6); g=goldleaf(b,.95); o=ease((l-.15)/1.3,3)*.70; w=PW//6
        for i in range(6):
            sd=-1 if i<3 else 1; x=int((i*w)+sd*o*w*3*(1.)); k=1-.0; f0=np.linspace(.62,1.04,w) if i%2 else np.linspace(1.04,.62,w); x0,x1=max(x,0),min(x+w,PW)
            if x1>x0: im[:,x0:x1]=g[:,i*w+(x0-x):i*w+(x1-x)]*f0[None,x0-x:x1-x,None].astype(np.float32); im[:,x0:min(x0+max(int(3*S),1),x1)]=LAC
        if word: m=mask(ty(word,150,'Bodoni-500',.02),W/2,H*.86); m=m*min(1.,1.); im=goldtype(shade(im,m,.7,20),m,b,smooth((l-.8)/.3))
        im=petals(im,b*.45,150,True,1.4,safe=(W/2,440,360)); return im+dust(b*.45,100,.5),fx(bloom=.5,vig=.55,grain=.8,shake=5*punch(b,8))
    return f
def f_genre(b,l,n):
    G=('Bigroom Techno','Hard Techno','Hardstyle'); i=min(int(l/1.34),2); q=l-i*1.34; im=goldleaf(b,.85+.1*punch(b,5),i) if i!=1 else flat(VER*.62)*(1.05-.4*np.hypot(NX,NY)[...,None])+asanoha()[...,None]*GOLD*.2; w=ty(G[i],380,'Bodoni-500',-.01); m=mask(w,W/2,H/2,min(1.,1720*S/w.shape[1])*(1+.04*q)); im=petals(im,b*.45,90,False,1.6,gold=0.); im=im*(1-m[...,None])+m[...,None]*LAC if i!=1 else goldtype(shade(im,m),m,b); im=petals(im,b*.45,150,True,1.6,gold=0.); return im,fx(bloom=.4,vig=.5,grain=.8,shake=6*punch(b,8),split=7*np.exp(-q*5),zb=.05*np.exp(-q*6))
def f_lake(b,l,n):
    """break: the flowering branch over black water, the logo at rest"""
    u=l/n; im=lacquer(b,.10,.02)+glow(.1,-.1,.75,GOLD,.16); im=sun(im,1290,360,270,None,1.,goldleaf(b,.80)); im=bloom_(im,b,5.,-60-40*u,-190,1.0,light=.92); c,a=metal(rx=.04,ry=.40-.62*u,dist=6.8-.8*u,cy=-.015,L=-1+l*.5,kind=1,t=b); im*=1-.5*soft(a,30)[...,None]; im=over(im,c*1.05,a); im=petals(im,b*.45,60,False,.6,gold=.05); im=floor(im,b,.66,.50); im=petals(im,b*.45,110,True,.6,gold=0.); return im+dust(b*.45,150,.7),fx(bloom=.65,vig=.65,grain=.9,zb=.05*smooth((l-6)/2))
def f_final(b,l,n):
    e=ease(l/1.4,3); k=1-smooth((l-6.2)/1.4); im=lacquer(b,.22,.06)+glow(0,-.05,.85,GOLD,.20*np.exp(-l*.2)); im=bloom_(im,b,6.,-120,-470,1.,light=.8); im=bloom_(im,b,6.,-120,-430,1.,True,light=.8); im=petals(im,b*.45,220,False,1.,burst_=sec(l)+.03,gold=.25); c,a=metal(rx=0,ry=.22*np.sin(l*.3)*np.exp(-l*.2),dist=5.3-1.*(1-ease(l,4)),cy=-.03,L=b*.32,kind=1,t=b); im*=1-.65*soft(a,40)[...,None]; im=over(im,c*1.15,a); m=mask(ty('BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',32,'Bodoni-500',.26),W/2,H*.85); shade(im,m,.75,14); shade(im,m,.85,60); cap_(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.85,smooth((l-2)/.8),32,.26); im=petals(im,b*.45,240,True,1.,burst_=sec(l)+.03,gold=.2); im+=dust(b*.45,170,.9)
    return im*k,fx(bloom=.7,vig=.65,grain=.9,shake=22*np.exp(-l*3),split=14*np.exp(-l*4),flash=.30*np.exp(-l*6),zb=.10*np.exp(-l*5))
SHOTS=[(0,8,f_night),(8,16,f_branch),(16,20,f_muse('A10',1,'sun',None,('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'),num='No.1')),(20,24,f_muse('A13',-1,'silk',None,('DJANEMAG ASIA TOP50','2023'),num='No.16')),(24,30,f_storm),(30,32,f_void),(32,40,f_drop(1)),
 (40,44,f_byobu('A13',None)),(44,46,f_live('L4',.55,.42,1.02)),(46,48,f_live('L2',.5,.30,1.02)),(48,52,f_muse('A01',1,'red','桃')),(52,56,f_genre),(56,60,f_muse('A03',-1,'sun','華')),(60,64,f_muse('A10',1,'leaf','舞')),(64,72,f_lake),(72,76,f_drop(-1,'red',5.15)),(76,80,f_byobu('A05',None)),(80,82,f_live('L1',.52,.36,1.02)),(82,84,f_live('L4',.55,.42,1.1)),(84,88,f_muse('A13',0,'sun')),(88,96,f_final)]
