"""A  MONOLITH: black, white, one red. Everything is type, bars and print."""
from patterns import *
from patterns import _sh
HB=(0,.75,2)                                              # kick pattern of the intro
def hit(b): q=b%4; return max(np.exp(-(q-h)*4.5) if q>=h else 0 for h in HB)
SW=W/13
def a_bars(b,l,n):
    """thirteen slabs answer the kick, and slowly turn into windows on her"""
    im=flat(INK); src=None; r=np.random.default_rng(4).permutation(13); rise=smooth(l/14)
    if l>5:
        c,a=place('A10','mono',1560,W/2+20,20-30*l/n); src=c+(1-a)*(PAPER*(.80-.35*np.clip(NY+.5,0,1)[...,None]))
    for i in range(13):
        d=abs(i-6)/6; lag=max(b-d*.16,0); h=(.06+.20*(1-d*.6)*rise+.42*hit(lag)*(1-.45*d)*(.6+.4*np.sin(i*2.4+np.floor(b))**2))*H; q=smooth((l-6-r[i]*.55)/1.2) if l>5 else 0; h=max(h,0)*(1-q)+H*.5*1.02*q
        if h>H*.5: h=H*.51
        x0,x1=i*SW+7*(1-smooth((l-14.6)/1.2)),(i+1)*SW-7*(1-smooth((l-14.6)/1.2)); y0,y1=H/2-h,H/2+h
        if q>.02 and src is not None:
            a0,a1,b0,b1=int(x0*S),int(np.ceil(x1*S)),max(int(y0*S),0),min(int(y1*S),PH); im[b0:b1,a0:a1]=PAPER*(1-q)+src[b0:b1,a0:a1]*q
        else: rect(im,x0,y0,x1,y1,RED if i==3 and l>3 else PAPER)
    if l<7: stamp(im,text('FROM JAPAN',30,700,125,.60),W/2,H-80,PAPER,smooth((l-1)/.6)*(1-smooth((l-6)/.8)))
    return im,fx(bloom=.12,vig=.5,grain=1.4,split=7*hit(b)*(l>3))
def a_scroll(bg,ink,who,side,sp=1.,grade='mono',tag=None):
    """the wordmark, bigger than the room, passes behind her"""
    def f(b,l,n):
        im=flat(bg); m=letters()[1]; s=H*1.42/m.shape[0]; w=m.shape[1]*s; x=(-(l*330*sp+45*ease(l%1,5)))%w if side<0 else (l*330*sp+45*ease(l%1,5))%w
        for k in(-1,0,1): stamp(im,m,x+k*w*1.03,H*.5,ink,1.,0,.5,s,vs=True)
        rect(im,0,H*.5-9,W*ease(l/1.2,3),H*.5+9,RED if bg is not RED else PAPER)
        k=ease(l/.7,4); c,a=fig(who,grade,1600*(1.0+.04*l/n+.012*punch(b,8)),W/2+side*(1-k)*900,30); im=over(im,c,a)
        if tag: stamp(im,text(tag,30,700,125,.5),W/2,H-70,PAPER,smooth((l-.5)/.4))
        return im,fx(bloom=.10,vig=.35,grain=1.3,shake=6*punch(b,9),split=8*np.exp(-l*6))
    return f
CN=['THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES','12 COUNTRIES']
def a_names(b,l,n):
    """one country per beat, set as tall as the screen"""
    i=min(int(l),5); q=l-i; inv=i%2; bg,ink=(INK,PAPER) if inv else (PAPER,INK)
    if i==5: bg,ink=RED,PAPER
    im=flat(bg); m=text(CN[i],300,900,125,-.04); sx=fitw(m,W-90); k=ease(q/.4,5); hh=[1.,.62,.36,.2]; y=40.
    for j,h_ in enumerate(hh):
        h=H*.43*h_; sy=h*S/(m.shape[0]*.80); M=np.float32([[sx,0,45*S+(1-k)*(-1)**j*900*S],[0,sy,y*S-m.shape[0]*.16*sy]]); a=cv2.warpAffine(m,M,(PW,PH))[...,None]; im=im*(1-a)+a*(ink if j or i==5 else RED if i in(0,3) else ink); y+=h+22
    return im,fx(bloom=.08,vig=.3,grain=1.3,shake=10*np.exp(-q*8),split=9*np.exp(-q*8))
def a_void(b,l,n):
    im=flat(INK); s=150*(1-smooth((l-.2)/1.5))+5; q=1 if l<1.86 else 0; rect(im,W/2-s,H/2-s,W/2+s,H/2+s,RED,q); return im,fx(bloom=.4,vig=.6,grain=1.)
def echo(im,l,b,y,w,cols,top,n=16,dx=0.,dy=1.):
    """stacked copies of the wordmark: extrusion made of print"""
    for k in range(n,-1,-1):
        p=k/n; ox=(150*np.sin(b*.785-p*2.2)+dx*260)*p; oy=dy*(330*p)*(1+.35*punch(b-p*.35,5)); logo(im,W/2+ox,y+oy,w*(1-.34*p),cols[k%2] if k else top)
def a_drop(b,l,n):
    im=flat(RED); k=ease(l/.5,5); w=1580*(1.5-.5*k)*(1+.03*punch(b,8)); echo(im,l,b,H*.33,w,(INK,PAPER),PAPER,18)
    if l>=4:
        q=ease((l-4)/.6,4); c,a=place('A13','mono',1180*(1+.02*punch(b,8)),W/2,H*.34+(1-q)*700); im=over(im,c,a)
    return im,fx(bloom=.10,vig=.35,grain=1.3,shake=26*np.exp(-l*3)+9*punch(b,9),split=22*np.exp(-l*4),flash=.7*np.exp(-l*7),zb=.10*np.exp(-l*5))
def a_rows(word_,who,bg,ink,box,side=1,grade='mono'):
    """five moving rows of type; she stands on a solid block"""
    def f(b,l,n):
        im=flat(bg); k=ease(l/.5,5); full_=text(word_,212,900,125,-.035); ol=outline(word_,212,900,5); gap=70*S
        for j in range(5):
            m=full_ if j%2==0 else ol; w=(m.shape[1]+gap)/S; d=(-1)**j; x=((l*210+60*ease(l%1,5)+j*300)*d)%w; y=H*(.10+.2*j)
            for q in range(-1,int(W/w)+2): stamp(im,m,x+q*w,y,ink,1.,0,.5)
        bw=560; x0=W/2+side*330-bw/2; rect(im,x0,H*(1-k),x0+bw,H,box); c,a=fig(who,grade,1520*(1+.03*l/n+.014*punch(b,8)),W/2+side*(330+(1-k)*700),52); return over(im*(1-.45*np.clip(soft(a,22)-a[...,0],0,1)[...,None]),c,a),fx(bloom=.10,vig=.35,grain=1.3,shake=8*punch(b,9),split=9*np.exp(-l*6))
    return f
@functools.lru_cache(24)
def tile(k,w,h):
    """one still tile of the mosaic, physical px"""
    r=np.random.default_rng(k*7+1); t=k%10; o=np.ones((h,w,3),np.float32)
    if t in(0,2,5,7):
        n_,cx,cy,z=[('L1',.40,.36,1.05),('L2',.47,.42,1.0),('L3',.45,.62,1.5),('L4',.55,.42,1.0)][(0,2,5,7).index(t)]; s=still(n_); sh,sw=s.shape[:2]; q=max(w/sw,h/sh)*z; M=np.float32([[q,0,w/2-np.clip(cx*sw,w/2/q,sw-w/2/q)*q],[0,q,h/2-np.clip(cy*sh,h/2/q,sh-h/2/q)*q]]); return duo(cv2.warpAffine(s,M,(w,h),flags=cv2.INTER_CUBIC),L_RED if k%20>=10 else L_MONO)
    if t in(1,6): m=letters()[0][(k//5)%5]; o*=RED if t==1 else PAPER; q=h*.86/m.shape[0]; a=cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h*.07]]),(w,h))[...,None]; return o*(1-a)+a*(INK)
    if t==3: o*=INK; v,u=np.mgrid[0:h,0:w]//max(h//(18 if k<20 else 6),1); q=[v,u,u+v][(k//10)%3]; o[q%2==0]=PAPER; return o
    if t==4: o*=PAPER; s=spr(['A12','A01','A03'][(k//10)%3],'mono'); q=h*1.9/len(s); a=cv2.warpAffine(s,np.float32([[q,0,w/2-s.shape[1]*q*.5],[0,q,h*.05]]),(w,h),flags=cv2.INTER_AREA); return o*(1-a[...,3:])+a[...,:3]
    if t==8: o*=INK; m=text(['No.1','12','No.16'][(k//10)%3],300,900,125,-.04); q=min(w*.86/m.shape[1],h*.6/m.shape[0]); a=cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h/2-m.shape[0]*q*.56]]),(w,h))[...,None]; return o*(1-a)+a*PAPER
    o*=RED; s=spr('A13','mono'); q=h*1.8/len(s); a=cv2.warpAffine(s,np.float32([[q,0,w/2-s.shape[1]*q*.5],[0,q,h*.04]]),(w,h),flags=cv2.INTER_AREA); return o*(1-a[...,3:])+a[...,:3]
def a_grid(C,Rr,step,seed):
    """a wall of prints; a few tiles are swapped on every hit"""
    ids=[np.random.default_rng(seed).permutation(30)[:C*Rr]]; r=np.random.default_rng(seed+1)
    for _ in range(40):
        v=ids[-1].copy()
        for j in r.permutation(C*Rr)[:max(2,C*Rr//3)]: v[j]=next(x for x in r.permutation(30) if x not in v)
        ids.append(v)
    def f(b,l,n):
        im=flat(INK); i=int(l/step); q=l/step-i; g=int(6*S); w,h=PW//C,PH//Rr
        for j in range(C*Rr):
            x,y=(j%C)*w,(j//C)*h; t=tile(int(ids[i][j]),w-g,h-g); new=i==0 or ids[i][j]!=ids[i-1][j]; k=ease(q/.35,4) if new else 1; o=int((h-g)*(1-k))
            if o>0 and i: p=tile(int(ids[i-1][j]),w-g,h-g); im[y+g//2:y+g//2+o,x+g//2:x+g//2+w-g]=p[h-g-o:]
            im[y+g//2+o:y+g//2+h-g,x+g//2:x+g//2+w-g]=t[:h-g-o]
        return im,fx(bloom=.10,vig=.3,grain=1.3,shake=7*punch(b,9),split=6*punch(b,9),flash=.0)
    return f
def a_rank(big_,a1,a2,who,bg,ink,side,grade='mono',ns=1.):
    def f(b,l,n):
        im=flat(bg); k=ease(l/.5,5); m=text(big_,760,900,125,-.06); s=fitw(m,W*.60*ns)*(1.25-.25*k+.03*l/n); stamp(im,m,W/2-side*W*.165,H*.43,ink,1.,.5,.52,s)
        c,a=fig(who,grade,1430*(1+.03*l/n+.014*punch(b,8)),W/2+side*(585+(1-k)*800),100); im=over(im,c,a)
        rect(im,0,H-190,W*ease((l-.25)/.6),H,INK if bg is not INK else RED); stamp(im,text(a1,58,900,125,.02),70,H-122,PAPER,smooth((l-.5)/.3),0,.5); stamp(im,text(a2,27,600,125,.14),72,H-62,PAPER,smooth((l-.7)/.3)*.85,0,.5); return im,fx(bloom=.10,vig=.35,grain=1.3,shake=9*punch(b,9),split=12*np.exp(-l*6),flash=.25*np.exp(-l*8))
    return f
def a_break(b,l,n):
    """the monolith itself: black glass, a white light walking over it, bars closing in on the roll"""
    u=l/n; c,a=logo3d(rx=.10-.10*u,ry=.55-.55*smooth(u),dist=5.2-1.5*u**2,L=-2.4+5.2*u,cy=0.,warm=0.,q=1.7); g=c.mean(2,keepdims=True); im=glow(0,.02,.8,WHITE,.05+.05*punch(b,3))*(.4+haze(b,1,40)); im=over(im,g*np.array([1,.98,.97],np.float32)*(.8+.3*punch(b,4)),a)
    q=smooth((l-4)/3.8)
    for i in range(13):
        h=H*.5*q*(.55+.45*np.sin(i*1.9+np.floor(l*4)*1.3)**2)*(1 if l<7.8 else 1.4)
        if i%2: rect(im,i*SW,0,(i+1)*SW,h*.9,INK if i%4==1 else RED)
        else: rect(im,i*SW,H-h*.9,(i+1)*SW,H,INK if i%4==0 else RED)
    return im,fx(bloom=.7,vig=.8,grain=1.2,split=6*q)
def a_front(who,bg,cols,top,h=1500,y=60,grade='mono'):
    """wordmark extrusion behind, her in front"""
    def f(b,l,n):
        im=flat(bg); k=ease(l/.45,5); echo(im,l,b,H*.30,1840*(1.3-.3*k)*(1+.02*punch(b,8)),cols,top,14); c,a=fig(who,grade,h*(1+.03*l/n+.016*punch(b,8)),W/2,y+(1-k)*300); im*=1-.4*np.clip(soft(a,24)-a[...,0],0,1)[...,None]; return over(im,c,a),fx(bloom=.10,vig=.35,grain=1.3,shake=18*np.exp(-l*4)+9*punch(b,9),split=16*np.exp(-l*5),flash=.45*np.exp(-l*7),zb=.07*np.exp(-l*6))
    return f
CAST=('A01','A03','A13','A12','A10')
def a_cast(b,l,n):
    """five looks, five columns"""
    im=flat(INK); w=W/5; bg=(RED,PAPER,INK,PAPER,RED)
    for i in range(5):
        q=l-i*.5
        if q<0: continue
        k=ease(q/.4,5); o=(1-k)*H*(1 if i%2 else -1); lay=np.ones((PH,PW,3),np.float32)*bg[i]; c,a=fig(CAST[i],'mono',1500*(1+.03*l/n+.012*punch(b,8)),(i+.5)*w+(12 if i==1 else 0),70+o); lay=over(lay,c,a); x0,x1=int(i*w*S),int((i+1)*w*S); y0,y1=max(int(o*S),0),min(int((H+o)*S),PH); im[y0:y1,x0:x1]=lay[y0:y1,x0:x1]
    return im,fx(bloom=.10,vig=.3,grain=1.3,shake=8*punch(b*2,9),split=6*punch(b,8))
def a_arm(b,l,n):
    """raised hand, bars shooting up behind it"""
    im=flat(INK); k=ease(l/.4,5)
    for i in range(13): d=abs(i-6)/6; h=H*(.24+.70*(1-d*.4)*punch(b-d*.12,2.)*(.55+.45*np.sin(i*2.1+np.floor(b)*1.7)**2)); rect(im,i*SW+7,H-h,(i+1)*SW-7,H,RED if i%3==0 else PAPER)
    c,a=fig('L2x','mono',1330*(1+.04*l/n+.015*punch(b,8)),W/2,20+(1-k)*200); im*=1-.5*np.clip(soft(a,20)-a[...,0],0,1)[...,None]; return over(im,c,a),fx(bloom=.10,vig=.35,grain=1.3,shake=10*punch(b,9),split=10*np.exp(-l*6))
def a_final(b,l,n):
    k=ease(l/.6,5); im=flat(PAPER); w=1500*(1.6-.6*k)
    if l<2: echo(im,l,b,H*.45,w,(RED,PAPER),INK,int(1+15*(1-smooth((l-.5)/1.4))))
    else: logo(im,W/2,H*.45,w,INK)
    q=ease((l-1.6)/.7); rect(im,W/2-w/2,H*.66,W/2-w/2+w*q,H*.66+16,RED)
    for i,s in enumerate(('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE')): stamp(im,text(s,25,700,125,.10),W/2-w/2+(0,w/2,w)[i],H*.66+62,INK,smooth((l-2.2-.3*i)/.3),(0,.5,1)[i],.5)
    if l>5:                                       # slabs shut the page
        for i in range(13): rect(im,i*SW-1,0,(i+1)*SW+1,H*ease((l-5-abs(i-6)*.10)/.5,3),INK)
    return im,fx(bloom=.05,vig=.3,grain=1.3,shake=24*np.exp(-l*3),split=20*np.exp(-l*4),flash=.0,zb=.10*np.exp(-l*5))
SHOTS=[(0,16,a_bars),(16,20,a_scroll(PAPER,INK,'A12',-1)),(20,24,a_scroll(INK,PAPER,'A01',1)),(24,30,a_names),(30,32,a_void),(32,40,a_drop),(40,44,a_rows('HARD TECHNO','A10',PAPER,INK,RED,1)),(44,48,a_rows('HARD TECHNO','A03',INK,PAPER,RED,-1)),
 (48,56,a_grid(4,2,1.,3)),(56,60,a_rank('No.1','FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022','A13',RED,PAPER,1)),(60,64,a_rank('No.16','DJANEMAG ASIA TOP50','2023','A05',PAPER,RED,-1)),(64,72,a_break),
 (72,76,a_front('A13',RED,(INK,PAPER),PAPER)),(76,80,a_arm),(80,84,a_cast),(84,86,a_grid(6,3,.5,11)),(86,88,a_front('A10',PAPER,(RED,PAPER),INK)),(88,96,a_final)]
