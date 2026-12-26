"""J  MIRROR: the discotheque. Hundreds of light spots circle a velvet room, the floor glows, everything is made of mirrors.
The ball itself is never shown (a lone sphere could read as an eye), only its light."""
from club2 import *
C_=lambda *v: np.array(v,np.float32); sec=lambda b:b*29/60
RO,AM,VI,GO,WM=C_(1.,.10,.50),C_(1.,.56,.16),C_(.42,.20,1.),C_(1.,.74,.34),C_(1.,.93,.84)
P1=np.stack([RO,AM,VI]); P2=np.stack([GO,WM*.9,RO*.9]); FXX=dict(bloom=.85,vig=.55,grain=.9)
def disco(b,cam,g=1.,C=P1,vol=.07,fl=1.): return room(cam,b,sec(b)*1.7,C,1.75*g,vol,fl)
def mosaic(im,m,b,C,k=1.,cell=21,g=1.):
    """type cut from mirror: every little square catches the light at its own moment"""
    c=int(cell*S); h,w=PH//c+1,PW//c+1; r=np.random.default_rng(5).random((h,w,3)).astype(np.float32); X,Y=np.meshgrid(np.arange(w),np.arange(h)); v=.36+.50*r[...,0]+.55*np.clip(np.sin(X*.23-Y*.35-b*1.6+r[...,1]*1.6),0,1)**3+1.5*(.5+.5*np.sin(b*1.5+r[...,1]*50))**14; col=C[(r[...,2]*2.99).astype(int)]*.45+WM*.55; t=np.repeat(np.repeat((v[...,None]*col),c,0),c,1)[:PH,:PW]; y,x=np.arange(PH)%c,np.arange(PW)%c; e=max(int(1.6*S),1); t=t*np.where((y[:,None]<e)|(x[None]<e),.22,1.)[...,None]
    a=np.clip(m,0,1)*(np.repeat(np.repeat(np.clip((k*1.3-r[...,1])*8,0,1),c,0),c,1)[:PH,:PW]); im=im*(1-.75*np.clip(soft(m[...,None],34)*1.4,0,1)[...,None]*min(k*2,1)); ed=np.clip(m-cv2.erode(m,np.ones((int(3*S),)*2)),0,1)*min(k*1.5,1); return im*(1-a[...,None])+a[...,None]*np.minimum(t,1.7)*g+ed[...,None]*WM*.9
def star4(im,b,n=9,g=1.,box=(.85,.24),y0=-.06,seed=1):
    """glints: thin four-pointed crosses"""
    for i in range(n):
        q=b*.9+i*.618; j=int(q); q-=j; r=np.random.default_rng(seed*991+i*37+j).random(3); x,y=(r[0]*2-1)*box[0],y0+(r[1]*2-1)*box[1]; e=np.sin(np.pi*q)**3*g*(.5+.8*r[2]); s=.05+.06*r[2]; X,Y=np.abs(NX-x),np.abs(NY-y); im=im+(e*(np.exp(-X/s)*np.exp(-(Y/.0016)**2)+np.exp(-Y/s)*np.exp(-(X/.0016)**2)))[...,None]*WM
    return im
def j_first(b,l,n):
    u=smooth(l/7); im=disco(b,Eye((0,1.7+.4*u,-23+4*u),0,.12-.02*u,0,.95),smooth((l-.3)/5)*.95,P1,.07,smooth((l-3.)/3)); capt(im,'FROM JAPAN',W/2,H*.40,smooth((l-1.6)/1.)*(1-smooth((l-7.2)/.6)),46,.6); return im,fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def word_(s,q,w,y=.46): t=text(s,300,900,125,-.02); return mask(t,W/2,H*y,w*S/t.shape[1]*(1+.035*q))
def j_names(b,l,n):
    i=min(int(l/1.6),4); q=l-i*1.6; sd=(-1)**i; im=disco(b,Eye((-4*sd+1.2*q*sd,2.6,-20),.16*sd,.05,.05*sd,.95),.80); im=mosaic(im,word_(NM[i],q,1600),b,P1,ease(q/.7,2)); return star4(im,b,6,.9,(.7,.10),-.04),fx(**FXX,split=3*np.exp(-q*5),shake=3*punch(b,8))
def j_star(who,side,num=None,sub=None,C=P1,logo_=False,h=1570):
    def f(b,l,n):
        u=l/n; X=W/2+side*310; im=disco(b,Eye((-side*2.5+u*side,2.1,-19+1.2*u),-.10*side,.09,0,.95),.85+.15*punch(b,4),C,.08)
        if logo_: im=star4(mosaic(im,lmask(W/2,H*.36,1760*(1+.02*u)),b,C,ease((l+.3)/.9,2),24),b,7,.9,(.85,.14),-.14)
        e=ease(l/.6,4); c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),X+side*(1-e)*220,46-18*u); im*=1-.45*np.clip(soft(a,30)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,C[0],-10,2,10,1.0)+rim(a,C[1],10,2,10,1.0)
        if num: t=text(num,300,900,125,-.03); im=star4(mosaic(im,mask(t,W/2-side*430,H*.42,(600 if len(num)<5 else 740)*S/t.shape[1]),b,C,ease((l-.15)/.7,2),17),b,4,.8,(.3,.08),-.08) if side<0 or 1 else im
        for i,s in enumerate(sub or ()): capt(im,s,W/2-side*430,H*.42+160+i*54,smooth((l-.7-.3*i)/.3),36 if i==0 else 25,.12)
        return im,fx(**FXX,shake=4*punch(b,8),split=7*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def logo_on(im,b,C,ry,dist,cy=-.05,g=1.,beat=None,rx=0.):
    c,a=solid(rx=.05*np.sin(b*.3)-.03+rx,ry=ry,dist=dist,cy=cy,t=sec(b)*2.0,mode=0,C=C,beat=punch(b,4) if beat is None else beat); im=im*(1-.60*np.clip(soft(a,36),0,1)[...,None]); return over(im,c*g,a)
def j_rush(b,l,n):
    u=l/n; im=disco(b,Eye((0,1.3+.8*u,-26+11*u*u),0,.07,.10*np.sin(l*.6),.95-.15*u),.9,P1,.08+.05*u); im=logo_on(im,b,P1,1.25*(1-u)**1.5-.10,7.6-2.4*u,-.04); return star4(im,b*(1+u),8,.8+.4*u,(.8,.2)),fx(bloom=.85,vig=.55,grain=.9,shake=2+8*u,split=1+7*u,zb=.08*u*u)
def j_void(b,l,n):
    c,a=solid(ry=.15-.06*l,dist=4.9,cy=-.02,t=sec(b)*2,mode=0,C=P1,beat=0.); k=smooth(l/.3)*(1-smooth((l-1.6)/.35)); w=np.exp(-((NX-(-1.1+1.25*l))/.30)**2)[...,None]; return star4(flat(C_(.006,.004,.010))+c*a*w*.8*k,b,5,.7*k,(.8,.15),0.),fx(bloom=.9,vig=.6,grain=.9)
def j_drop(C=P1,sd=1,hands=True):
    def f(b,l,n):
        ry=sd*.30*np.sin(b*.39); im=disco(b,Eye((1.5*np.sin(b*.2),2.0,-18.5),-.06*np.sin(b*.2),.10,.03*np.sin(b*.39),.95),1.+.15*punch(b,4),C,.11); im=logo_on(im,b,C,ry,5.1-1.*(1-ease(l,4))-.10*punch(b,6),-.07); im=star4(im,b,10,1.,(.85,.16),-.07)
        if hands: im=crowd(im,b,(C[0]*.6+C[1]*.5),0)
        return im,fx(**FXX,shake=18*np.exp(-l*3)+5*punch(b,8),split=12*np.exp(-l*4)+1,flash=.35*np.exp(-l*7),zb=.09*np.exp(-l*5))
    return f
def j_live(k,cx,cy,z,C=P1,sd=1):
    def f(b,l,n): im=photo_(k,cx,cy,z+.012*punch(b,8),l/n,1.02,1.12); im=im*(1-.25*np.clip(np.abs(NX)-.9,0,1))[...,None]; im=screen(im,leak(b,C[0],C[1],.26+.08*punch(b,4),sd)); return star4(im,b,4,.6,(.85,.12),-.40,3),fx(bloom=.6,vig=.6,grain=.9,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def j_genre(b,l,n):
    G=('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE'); i=min(int(l/1.34),2); q=l-i*1.34; s=(-1)**i; im=disco(b,Eye((3*s-q*s,2.0,-18),-.12*s,.09,-.04*s,.95),.85); im=mosaic(im,word_(G[i],q,1760,.44),b,P1,ease(q/.5,2),18); im=star4(im,b,7,.9,(.85,.08),-.06); return crowd(im,b,RO*.8+AM*.3,50),fx(**FXX,shake=5*punch(b,8),split=6*np.exp(-q*5),zb=.05*np.exp(-q*6))
def j_break(b,l,n):
    """slow dance"""
    u=l/n; k=smooth(l/1.2); V=np.stack([VI,C_(.20,.45,1.),RO]); im=room(Eye((-3+3*u,2.3,-20),.10-.10*u,.08,0,.95),b*.5,sec(b)*.8,V,1.7*k,.11,.8); c,a=fig('A03','full',1500*(1+.05*u),W/2,96-26*u); lit=smooth((l-.8)/2.); im=over(im,c*(.03+.96*lit),a)+rim(a,VI,-9,-3,10,1.*k)+rim(a,RO,9,-3,10,1.*k); capt(im,'TO THE WORLD',W/2-590,H*.52,smooth((l-3.)/.8)*(1-smooth((l-7.4)/.5)),38,.6); return star4(im,b*.6,5,.6,(.85,.2),-.25,4),fx(bloom=.9,vig=.55,grain=.9,zb=.05*smooth((l-6)/2))
def j_final(b,l,n):
    k=1-smooth((l-6)/1.5); im=disco(b,Eye((0,2.0,-18.5-.12*l),0,.10,0,.95),(1.05-.05*l)*1.,P2,.11); im=logo_on(im,b,P2,.20*np.sin(l*.3)*np.exp(-l*.2),5.1-1.*(1-ease(l,4)),-.07); im=star4(im,b,11,1.,(.85,.16),-.07); im=crowd(im,b,GO*.8,90); capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.72,smooth((l-2)/.8),28,.22); return im*k,fx(**FXX,shake=20*np.exp(-l*3),split=12*np.exp(-l*4)+1,flash=.35*np.exp(-l*6),zb=.10*np.exp(-l*5))
SHOTS=[(0,8,j_first),(8,16,j_names),(16,20,j_star('A10',1,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'))),(20,24,j_star('A13',-1,'No.16',('DJANEMAG ASIA TOP50 2023',))),(24,30,j_rush),(30,32,j_void),(32,40,j_drop()),(40,44,j_star('A13',0,logo_=True)),(44,46,j_live('L1',.52,.36,1.02)),(46,48,j_live('L2',.5,.30,1.02,P1,-1)),
 (48,52,j_star('A01',0,logo_=True)),(52,56,j_genre),(56,60,j_star('A03',1,logo_=False)),(60,64,j_star('A10',-1)),(64,72,j_break),(72,76,j_drop(P2,-1)),(76,78,j_star('A05',1,C=P2)),(78,80,j_star('A12',-1,C=P2)),(80,82,j_live('L4',.55,.42,1.02,P2)),(82,84,j_live('L2',.5,.45,1.05,P2,-1)),(84,88,j_star('A13',0,C=P2,logo_=True,h=1660)),(88,96,j_final)]
