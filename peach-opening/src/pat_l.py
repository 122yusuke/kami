"""L  COLOR BOMB: a blacklight rave. Clouds of fluorescent powder (firesim.py) burst behind white letters splashed with paint."""
from club2 import *
C_=lambda *v: np.array(v,np.float32); sec=lambda b:b*22/60; fr=lambda b:sec(b)*60
PK,ORG,LM,CY,VI=PAL5=np.float32([[1.,.06,.52],[1.,.42,.02],[.62,1.,.05],[.02,.80,1.],[.46,.10,1.]]); FXX=dict(bloom=.55,vig=.45,grain=.8)
def uv(b,g=1.): return flat(C_(.030,.008,.075)*g)+glow(0,1.0,1.2,VI,.22*g)+glow(-1.,-.6,.8,PK,.06*g)+glow(1.,-.6,.8,CY,.05*g)
def puff(im,k,f,g=1.,**a): c,q=powder(k,f,1.,**a); return im*(1-q*g)+c*g
def grains(b,n=220,burst=None,g=1.): return sparks(sec(b),[tuple(c) for c in PAL5],n,g,burst,.10,.40)      # small enough never to blur into a round disc
@functools.lru_cache(1)
def tn(): return cv2.resize(FBM[:540,:960],(PW,PH)).astype(np.float32)*.6+cv2.resize(FBM[540:1080,900:1860],(PW,PH),interpolation=cv2.INTER_AREA).astype(np.float32)*.4
def painted(im,m,b,k=1.,seed=0,g=1.):
    """white type; paint has hit it, one colour after the other from left to right"""
    n=tn(); n=(n-n.mean())/n.std(); n=np.roll(n,seed*311*S,1); i=np.clip(((NX+.95)/1.9*5+n*.35),0,4.99).astype(int); w=np.clip((n*.5+np.roll(n,97*S,0)*.5+.35)*9,0,1)*smooth(k*1.4); f=.96*(1-w[...,None])+w[...,None]*PAL5[i]*1.05; a=np.clip(m,0,1)[...,None]; im=im*(1-.80*np.clip(soft(a,26)*1.6,0,1)[...,None]); im=im*(1-a)+a*f*g; return im+(soft(a,20)*(1-a[...,0])*.35)[...,None]*PAL5[i]
def l_first(b,l,n):
    u=smooth(l/7.5); im=uv(b,smooth(l/2)); im=puff(im,'jets',fr(b)*.8,smooth((l-.6)/1.5),y=620*(1-u)+190); capt(im,'FROM JAPAN',W/2,H*.34,smooth((l-1.6)/1.)*(1-smooth((l-7.2)/.6)),46,.6); return im+grains(b,int(60+160*u)),fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def pop(q): return 1+.35*np.exp(-q*9)*np.cos(q*16)
def l_names(b,l,n):
    i=min(int(l/1.6),4); q=l-i*1.6; t=text(NM[i],300,900,125,-.02); im=puff(uv(b),'jets',fr(b),1.,y=210,flip=bool(i%2)); im=painted(im,mask(t,W/2,H*.44,1600*S/t.shape[1]*(1+.03*q)*pop(q+.12)),b,(q-.1)/.45,i); return im+grains(b),fx(**FXX,shake=4*punch(b,8),split=4*np.exp(-q*5))
def l_star(who,side,num=None,sub=None,c1=PK,c2=CY,logo_=False,h=1570,sim_='jets',o=0):
    def f(b,l,n):
        u=l/n; X=W/2+side*310; im=puff(uv(b),sim_,fr(b)+o*77,1.,y=190 if sim_=='jets' else 0,s=1.12 if sim_=='jets' else 1.25,flip=side<0)
        if logo_: im=painted(im,lmask(W/2,H*.36,1780*(1+.02*u)*(1+.012*punch(b,7))),b,1.,o)
        e=ease(l/.5,4); c,a=fig(who,'full',h*(1.01+.045*u+.012*punch(b,6)),X+side*(1-e)*260,46-18*u); im*=1-.45*np.clip(soft(a,26)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,c1,-10,2,10,1.0)+rim(a,c2,10,2,10,1.0)
        if num: t=text(num,300,900,125,-.03); im=painted(im,mask(t,W/2-side*430,H*.42,(620 if len(num)<5 else 760)*S/t.shape[1]*pop(max(l-.1,0))*smooth((l+.05)/.12)+1e-3),b,(l-.3)/.5,o+1)
        if sub: z=np.clip((soft(mask(np.ones((8,60),np.float32),W/2-side*430,H*.42+185,12*S)[...,None],30)),0,1)[...,None]; im*=1-.62*z*smooth((l-.5)/.3)
        for i,s in enumerate(sub or ()): capt(im,s,W/2-side*430,H*.42+160+i*54,smooth((l-.6-.3*i)/.3),36 if i==0 else 25,.12)
        return im+grains(b,140)*(1-a),fx(**FXX,shake=5*punch(b,8),split=7*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def logo_on(im,b,ry,dist,cy=-.05,rx=0.,g=.92): c,a=solid(rx=.06*np.sin(b*.3)-.04+rx,ry=ry,dist=dist,cy=cy,t=sec(b),mode=1,C=PAL5,beat=punch(b,4)); im=im*(1-.55*np.clip(soft(a,30),0,1)[...,None]); return over(im,np.minimum(c,1.15)*g,a)
def l_rush(b,l,n):
    u=l/n; im=puff(uv(b),'jets',fr(24)+(fr(b)-fr(24))*(1+u),1.,y=300-130*u,s=1.05+.3*u); im=logo_on(im,b,1.15*(1-u)**1.4-.12,7.4-2.3*u,-.03,.3*np.sin(l)*(1-u)); return im+grains(b,int(200+300*u)),fx(bloom=.55,vig=.45,grain=.8,shake=2+9*u,split=1+7*u,zb=.10*u*u)
def l_void(b,l,n): k=smooth(l/.2)*(1-smooth((l-1.7)/.25)); im=uv(b,.45*k+.1); m=lmask(W/2,H/2,1250*(1+.03*l)); e=np.clip(m-cv2.erode(m,np.ones((int(4*S),)*2)),0,1); return im+(e*.9+soft(e[...,None],10)*1.2)[...,None]*VI*1.4*k,fx(bloom=.8,vig=.55,grain=.8)
def l_drop(sd=1,o=0,hands=True):
    """bang"""
    def f(b,l,n):
        im=uv(b,1.2); q=l*22; im=puff(im,'letters',60+q*.8+o*60,smooth((l-.7)/1.5),s=1.30,flip=sd<0,y=-20); im=puff(im,'bomb',min(3+q*1.15,239),1-smooth((l-1.6)/2.4),s=1.30+.10*l,flip=sd<0,y=-20)
        im=logo_on(im,b,sd*.28*np.sin(b*.39),5.4-1.3*(1-ease(l,4))-.12*punch(b,6),-.06); im=im+grains(b,240)+sparks(sec(b),[tuple(c) for c in PAL5],300,1.*np.exp(-l*.5),l*22/60,.10,.45)
        if hands: im=crowd(im,b,VI*.5+PK*.35,20)
        return im,fx(**FXX,shake=22*np.exp(-l*3)+7*punch(b,8),split=12*np.exp(-l*4)+1,flash=.35*np.exp(-l*7),zb=.10*np.exp(-l*5))
    return f
def l_live(k,cx,cy,z,c1,c2,sd=1):
    def f(b,l,n): im=photo_(k,cx,cy,z+.014*punch(b,8),l/n,1.05,1.14); im=im*(1-.25*np.clip(np.abs(NX)-.9,0,1))[...,None]; im=screen(im,leak(b,c1,c2,.30+.10*punch(b,4),sd)); return im+grains(b,160,None,.8),fx(bloom=.5,vig=.55,grain=.8,shake=6*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))      # light and dust only over a photo, no clouds
    return f
def l_genre(b,l,n):
    G=('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE'); i=min(int(l/1.34),2); q=l-i*1.34; t=text(G[i],300,900,125,-.02); im=puff(uv(b),'letters',fr(b)*1.1+i*70,1.,s=1.35,flip=bool(i%2)); im=painted(im,mask(t,W/2,H*.45,1780*S/t.shape[1]*(1+.03*q)*pop(q+.12)),b,(q-.1)/.4,i+3); return crowd(im+grains(b),b,VI*.5+CY*.3,60),fx(**FXX,shake=6*punch(b,8),split=6*np.exp(-q*5),zb=.05*np.exp(-q*6))
def l_break(b,l,n):
    """the powder hangs in the air"""
    u=l/n; k=smooth(l/1.); im=puff(uv(b,.8),'letters',40+fr(l)*.30,.85*k,s=1.45+.08*u); c,a=fig('A03','full',1500*(1+.05*u),W/2,96-26*u); lit=smooth((l-.5)/1.6); im*=1-.45*np.clip(soft(a,26)-a[...,0],0,1)[...,None]; im=over(im,c*(.05+.95*lit),a)+rim(a,PK,-9,-3,10,1.*k)+rim(a,CY,9,-3,10,1.*k); capt(im,'TO THE WORLD',W/2-590,H*.52,smooth((l-3.)/.8)*(1-smooth((l-7.4)/.5)),38,.6); return im+grains(b*.4,200)*(1-a),fx(bloom=.6,vig=.5,grain=.8,zb=.05*smooth((l-6)/2))
def l_final(b,l,n): k=1-smooth((l-6)/1.6); im,p=l_drop(1,3)(b,l,n); capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.74,smooth((l-2)/.8),28,.22); return im*k,p
SHOTS=[(0,8,l_first),(8,16,l_names),(16,20,l_star('A10',1,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'))),(20,24,l_star('A13',-1,'No.16',('DJANEMAG ASIA TOP50 2023',),CY,ORG,o=2)),(24,30,l_rush),(30,32,l_void),(32,40,l_drop()),(40,44,l_star('A13',0,None,None,PK,CY,True,sim_='letters')),(44,46,l_live('L1',.52,.36,1.02,PK,CY)),(46,48,l_live('L2',.5,.30,1.02,LM,PK,-1)),
 (48,52,l_star('A01',0,None,None,ORG,VI,True,o=1)),(52,56,l_genre),(56,60,l_star('A03',1,None,None,PK,CY,sim_='letters',o=2)),(60,64,l_star('A10',-1,None,None,LM,PK,o=3)),(64,72,l_break),(72,76,l_drop(-1,2)),(76,78,l_star('A05',1,None,None,PK,ORG,o=4)),(78,80,l_star('A12',-1,None,None,CY,LM,sim_='letters',o=3)),(80,82,l_live('L4',.55,.42,1.02,ORG,CY)),(82,84,l_live('L2',.5,.45,1.05,PK,VI,-1)),(84,88,l_star('A13',0,None,None,CY,PK,True,h=1660,o=5)),(88,96,l_final)]
