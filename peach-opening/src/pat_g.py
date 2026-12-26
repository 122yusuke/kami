"""G  LASER: a black room, smoke, and nothing but light. Beams draw the names, the logo and her outline."""
from club import *
C_=lambda *v: np.array(v,np.float32)
GR=C_(.10,1.,.34); CY=C_(.10,.72,1.); BL=C_(.12,.24,1.); RD=C_(1.,.07,.10); MG=C_(1.,.10,.62); WH=C_(.86,.94,1.); sec=lambda b:b*26/60
VO=C_(.008,.010,.014)
def room(b,P,g=1.,amb=0.,c=WH): im=flat(VO)+sheets(P,sec(b))*g; return im+haze(b,amb,30)*c if amb else im
def fans(b,c1,c2,g=1.,n=14,op=.5,z=9.,y=-1.0,sw=.5):
    """two corner projectors and one behind, sweeping on the beat"""
    s=np.sin(b*.3927); return [sheet(-7.6,y-2.4,z,.40+.20*s,.16,c1,op,n,b*.25,1.7*g,1.25+sw*.45*s),sheet(7.6,y-2.4,z,-.40-.20*s,.16,c1,op,n,-b*.25,1.7*g,-1.25-sw*.45*s),sheet(-7.6,3.6,z+1,-.42-.15*s,-.10,c1,op*.8,n-4,-b*.2,1.1*g,1.2+.2*s),sheet(7.6,3.6,z+1,.42+.15*s,-.10,c1,op*.8,n-4,b*.2,1.1*g,-1.2-.2*s),sheet(0,y,z+3,.25*np.sin(b*.26),.05+.05*np.sin(b*.5),c2,1.35,0,0,1.25*g)]
def glint(im,x,y,c,g=1.,r=.05):
    """the lens catches the projector: a long flat streak, never a ball"""
    u,v=NX-(x-W/2)/H,NY-(y-H/2)/H; return im+(np.exp(-(v/.0035)**2-np.abs(u)/.55)*.9*g+np.exp(-(v/.020)**2-np.abs(u)/.30)*.35*g)[...,None]*(c*.6+.4)+(np.exp(-(v/(r*2.2))**2-(u/(r*14))**2)*.22*g)[...,None]*c
FXX=dict(bloom=.95,vig=.55,grain=1.)
def g_first(b,l,n):
    """one beam; then two, four, eight"""
    k=int(min(l//1.6,4)); nb=(1,3,7,15,0)[k]; sp=(.02,.35,.7,1.05,1.4)[k]; q=l-k*1.6; P=[sheet(0,-.35,9,.0+.22*np.sin(l*.5)*(k>0),-.045-.01*l,GR,max(sp,.04),nb,0. if nb%2 else .5,1.5*min(l*2,1.))]; 
    if k>=3: P.append(sheet(0,-.35,9,np.pi/2,0.,GR,.5,9,b*.2,.8*smooth(q if k==3 else 1)))
    im=glint(room(b,P,1.,.010,GR),W/2,H/2-40,GR,min(l*2,1.)*(.8+.3*punch(b,4))); capt(im,'FROM JAPAN',W/2,H*.80,smooth((l-1.6)/1.)*(1-smooth((l-7.2)/.7)),44,.6); return im,fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def g_names(b,l,n):
    i=min(int(l/1.6),4); q=l-i*1.6; c=GR; w=1500; P=[sheet(0,-1.7,10,.30*(-1)**i+.12*np.sin(b),.10,c,1.3,0,0,1.5),sheet(0,2.2,10,-.16*(-1)**i,-.1,c,1.3,26,b*.3,1.0),sheet(-7.5*(-1)**i,-3.4,9,-.3*(-1)**i,.2,c,.5,12,b*.3,1.1,.6*(-1)**i)]; im=room(b,P)*(1-.35*smooth(q*4)); L=trace((NM[i],300,900,125,-.02),W/2,H*.5,w*(1+.03*q),ease(q/.9,2),th=2.2)
    return laser(im,L,c,1.05,cone(L,W/2,H*1.35,1.,.0,b),.55),fx(**FXX,split=4*np.exp(-q*5),shake=3*punch(b,8))
def g_star(who,side,c1,c2,num=None,sub=None,logo_=False,h=1560,rise=0.,k0=1.):
    """she steps out of the light"""
    def f(b,l,n):
        u=l/n; X=W/2+side*300; im=room(b,fans(b,c1,c2,.95*k0+.35*punch(b,4),16,.55)); im=glint(im,X,H*.40,c2,.55+.35*punch(b,4),.10)
        if logo_: L=trace('logo',W/2,H*.38,1780*(1+.02*u),ease(l/1.2,2),th=2.4); im=laser(im,L,c1,1.0+.35*punch(b,4),cone(L,X,H*.45,1.,.0,b),.45)
        e=ease(l/.6,4); c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),X+side*(1-e)*220,46-18*u); lit=smooth((l-rise)/.35) if rise else 1.; im*=1-.40*np.clip(soft(a,30)-a[...,0],0,1)[...,None]
        im=over(im,c*(.03+.97*lit),a)+rim(a,c1,-11,2,11,1.25)+rim(a,c2,11,2,11,1.15); im+=sheets([sheet(-7 if side>=0 else 7,-3.6,6.,-.35 if side>=0 else .35,.2,c1,.45,9,b*.2,.8,.7 if side>=0 else -.7)],sec(b)+7)*(1-.75*np.clip(soft(a,40),0,1))[...,None]
        if num: L=trace((num,300,900,125,-.03),W/2-side*430,H*.42,620 if len(num)<5 else 760,ease((l-.2)/.8,2),th=2.6); im=laser(im*(1-.45*soft(cv2.dilate(L,np.ones((9,9))),60)[...,None]),L,c1,1.2,cone(L,W/2-side*430,H*1.2,1.,0.,b),.35)
        for i,s in enumerate(sub or ()): capt(im,s,W/2-side*430,H*.42+170+i*56,smooth((l-.7-.3*i)/.3),36 if i==0 else 25,.12)
        return im,fx(**FXX,shake=5*punch(b,8),split=9*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def g_rush(b,l,n):
    """a tunnel of sheets spinning up"""
    u=l/n; w=l*(.5+.32*l); K=4+int(l/1.5)*2; P=[sheet(1.5*np.sin(t),-1.5*np.cos(t),13-4*u,t,.0,WH*u+GR*(1-u) if i%2 else GR,1.5,int(12+14*u) if i%2 else 0,b*(.4+u),.75+.35*u) for i in range(K) for t in [w*.35+i*2*np.pi/K]]; im=room(b,P,1.,.01,GR); L=trace('logo',W/2,H/2,420+1500*u**2.2,1.,th=1.8+1.6*u); im=laser(im*(1-.75*np.clip(soft(cv2.dilate(L,np.ones((15,15))),30)*1.6,0,1)[...,None]),L,GR*(1-u)+WH*u,1.1,cone(L,W/2,H/2,.8,.5,b),.36); return im,fx(bloom=.95+.2*u,vig=.55,grain=1.,shake=3+9*u,split=2+9*u,zb=.10*u*u)
def g_void(b,l,n):
    """everything off but one thread"""
    k=np.exp(-l*1.1)*(1-smooth((l-1.7)/.25)); im=flat(VO*.5); x=H/2; y=np.abs(NY*H)/H; im+=(np.exp(-(y/.0016)**2)*1.5+np.exp(-y/.018)*.22)[...,None]*C_(.55,1.,.7)*k*(1-.25*np.abs(NX))[...,None]; return im,fx(bloom=.7,vig=.7,grain=.9)
def g_drop(c1=CY,c2=BL,sd=1,dist=5.1,hands=True):
    def f(b,l,n):
        k=.85+.5*punch(b,4); s=np.sin(b*.3927)*sd; P=fans(b,c1,c2,k,18,.60,9.,-1.4,.42)+[sheet(-2.6,-3.4,11,.9+.2*s,.05,c1,.5,10,b*.3,1.0*k),sheet(2.6,-3.4,11,-.9+.2*s,.05,c1,.5,10,-b*.3,1.0*k)]; im=room(b,P,1.,.018,c1); ry=sd*.30*np.sin(b*.39); c,a=metal(rx=.07*np.sin(b*.3)-.03,ry=ry,dist=dist-1.0*(1-ease(l,4))-.10*punch(b,6),cx=-.12*np.sin(ry),cy=-.05,L=b*.6,kind=3,t=b); im*=1-.62*soft(a,34)[...,None]; im=over(im,c*(c1*.65+.45)*1.15,a); e=np.clip(a[...,0]-cv2.erode(a[...,0],np.ones((int(3*S),)*2)),0,1); im=laser(im,e,c1,.9+.5*punch(b,4),cone(e,W/2,H*.40,1.,0.,b),.42)
        if hands: im=crowd(im+(np.exp(-((NY-.50)/.16)**2)*(.30+.16*punch(b,4)))[...,None]*c1,b,c1*1.2,-10)
        return im,fx(**FXX,shake=20*np.exp(-l*3)+6*punch(b,8),split=14*np.exp(-l*4)+2,flash=.40*np.exp(-l*7),cold=1,zb=.09*np.exp(-l*5))
    return f
def g_live(k,cx,cy,z,c1,c2,sd=1):
    def f(b,l,n):
        im=photo_(k,cx,cy,z+.012*punch(b,8),l/n,1.02,1.16); g=im.mean(2,keepdims=True); im=im*.80+g*c2*.22; im=im*(1-.25*np.clip(np.abs(NX)-.9,0,1))[...,None]; im=screen(im,sheets([sheet(-sd*7,-3.5,7,sd*.65+.1*np.sin(b),.2,c1,.6,12,b*.3,.75),sheet(sd*7,-3.8,8,-sd*.8,.15,c2,.6,0,0,.55)],sec(b))*(.75+.4*punch(b,4))*(.25+.75*np.clip(-NY*1.5+.45,0,1))[...,None]); return im,fx(bloom=.7,vig=.7,grain=1.,shake=5*punch(b,8),split=9*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def g_genre(b,l,n):
    G=('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE'); i=min(int(l/1.34),2); q=l-i*1.34; c=(CY,GR,MG)[i]; s=(-1)**i; im=room(b,[sheet(0,-2.4,9,.2*s,.16,c,1.35,0,0,.9),sheet(-6*s,3,8,-.8*s,-.1,c,.6,14,b*.4,.8)])*.75; L=trace((G[i],300,900,125,-.02),W/2,H*.46,1700*(1+.04*q),ease(q/.7,2),th=2.6); m=mask(text(G[i],300,900,125,-.02),W/2,H*.46,1700*S*(1+.04*q)/text(G[i],300,900,125,-.02).shape[1])*smooth((q-.45)/.2); im=im*(1-m[...,None]*.9)+m[...,None]*(c*.25+.72); im=laser(im,L,c,1.1,cone(L,W/2,H*1.3,1.,0.,b),.55); return crowd(im+(np.exp(-((NY-.50)/.14)**2)*.28)[...,None]*c,b,c*1.1,50),fx(**FXX,shake=6*punch(b,8),split=8*np.exp(-q*5),zb=.05*np.exp(-q*6))
def g_break(b,l,n):
    """liquid sky: one closed sheet of light over the whole room, her shape in front of it"""
    u=l/n; k=smooth(l/1.5); y=-2.2+1.3*np.sin(l*.35); im=room(b,[sheet(0,-1.9+1.2*smooth(l/5),13,.10*np.sin(l*.4),.045,BL,1.5,0,0,1.5*k),sheet(0,-2.6,12,-.12*np.sin(l*.3+1),.08,VIO_,1.5,0,0,.9*k)],1.,.014,BL); im=glint(im,W/2,H*.36,BL,.9*k,.09); c,a=fig('A03','full',1500*(1+.05*u),W/2,96-26*u); lit=smooth((l-3.2)/2.2); im=over(im,c*(.02+.96*lit),a)+rim(a,CY,-9,-5,10,1.1*k)+rim(a,VIO_,9,-5,10,1.1*k); im=crowd(im,b,BL*1.3,170-60*smooth(l/2)); capt(im,'TO THE WORLD',W/2,H-70,smooth((l-3.5)/.8)*(1-smooth((l-7.4)/.5)),38,.6); return im,fx(bloom=.95,vig=.55,grain=.9,zb=.06*smooth((l-6)/2),split=2+6*smooth((l-6)/2))
VIO_=C_(.50,.14,1.)
def g_final(b,l,n):
    k=1-smooth((l-6)/1.5); g=np.exp(-l*.22); im=room(b,fans(b,CY,BL,1.1*g*k,18,.6)+[sheet(0,-2.2,12,.08*np.sin(l),.06,CY,1.5,0,0,.9*g*k)],1.,.012*k,CY); ry=.22*np.sin(l*.3)*np.exp(-l*.2); c,a=metal(rx=-.02,ry=ry,dist=5.2-1.*(1-ease(l,4)),cx=-.12*np.sin(ry),cy=-.05,L=b*.4,kind=3,t=b); im*=1-.65*soft(a,40)[...,None]; im=over(im,c*(CY*.4+.68)*1.15,a); e=np.clip(a[...,0]-cv2.erode(a[...,0],np.ones((int(3*S),)*2)),0,1); im=laser(im,e,CY,1.,cone(e,W/2,H*.42,1.,0.,b),.5*g); im=crowd(im+(np.exp(-((NY-.52)/.13)**2)*.25*k*g)[...,None]*CY,b,CY*1.0*k,90); capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.73,smooth((l-2)/.8),28,.22); return im*k,fx(**FXX,shake=22*np.exp(-l*3),split=14*np.exp(-l*4)+1,flash=.40*np.exp(-l*6),cold=1,zb=.10*np.exp(-l*5))
SHOTS=[(0,8,g_first),(8,16,g_names),(16,20,g_star('A10',1,GR,CY,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'),rise=.5)),(20,24,g_star('A13',-1,CY,GR,'No.16',('DJANEMAG ASIA TOP50 2023',),rise=.4)),(24,30,g_rush),(30,32,g_void),(32,40,g_drop()),
 (40,44,g_star('A13',0,CY,MG,logo_=True)),(44,46,g_live('L1',.52,.36,1.02,CY,MG)),(46,48,g_live('L2',.5,.30,1.02,MG,CY,-1)),(48,52,g_star('A01',0,GR,CY,logo_=True)),(52,56,g_genre),(56,60,g_star('A03',1,MG,BL)),(60,64,g_star('A10',-1,CY,BL)),(64,72,g_break),
 (72,76,g_drop(RD,MG,-1,5.1)),(76,78,g_star('A05',1,RD,MG)),(78,80,g_star('A12',-1,RD,MG)),(80,82,g_live('L4',.55,.42,1.02,RD,MG)),(82,84,g_live('L2',.5,.45,1.05,RD,MG,-1)),(84,88,g_star('A13',0,RD,WH,logo_=True,h=1660)),(88,96,g_final)]
