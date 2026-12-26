"""K  PULSE: nothing but points of light, a few hundred thousand of them. The kick runs through them as a wave; they become names, the logo, her outline."""
from club2 import *
C_=lambda *v: np.array(v,np.float32); sec=lambda b:b*28/60
IB,CY,MG,WH,OR,GO=C_(.10,.26,1.),C_(.12,.78,1.),C_(1.,.14,.62),C_(.92,.96,1.),C_(1.,.30,.06),C_(1.,.72,.26); FXX=dict(bloom=1.,vig=.5,grain=.8); BG=C_(.004,.006,.016)
def ground(b,cam,c1,c2,g=1.,amp=1.,dz=0.,s=6.):
    P,y,f=sea(b,sec(b),amp=amp,dz=dz); P=P.copy(); P[:,1]-=0; q=np.clip(.35+.8*y/max(amp,.2),.05,1.6)[:,None]; fade_=np.clip((40-P[:,2])/16,0,1)[:,None]*np.clip((P[:,2]+.5)/2.5,0,1)[:,None]; return splat(P,(c1*q+(c2*1.3+.25)*f[:,None]*1.5)*fade_,cam,s,10.,.75*g)
def sky(b,g=1.,c=IB): return flat(BG)+haze(b,.035*g,26)*c
def tint(P,b,c1,c2): return (c1+(c2-c1)*np.clip(.5+.5*np.sin(P[:,0]*.9+P[:,1]*.7-b*.8),0,1)[:,None])*(.45+.9*U[:,3:4])+(U[:,4:5]>.985)*WH*2.2
def cloud(b,P,c1,c2,cam=None,g=1.,s=5.): return splat(P.astype(np.float32),tint(P,b,c1,c2),cam or Eye((0,0,-6.6),0,0,0,1.5),s,6.6,.40*g)
def between(A,B_,k,t,wild=1.):
    """every point leaves and arrives at its own moment, and is blown about on the way"""
    e=np.clip(k*1.7-.7*U[:,2:3],0,1); e=e*e*(3-2*e); w=np.sin(np.pi*e); return A+(B_-A)*e+(flow((A+B_)*.5,t*2.,.45)*1.25+GN*.20)*w*wild
def beat_(P,b,t,k=.10): return P+flow(P,t*1.6,.8)*(.012+k*punch(b,5))+GN*(.004+.035*k*10*punch(b,7)*.1)
def spread(seed=1.): return GN*np.float32([3.4,1.5,1.3])+np.float32([0,.2,.6])
def k_first(b,l,n):
    """a line, a tremor, a sea"""
    u=smooth(l/7); im=sky(b,u)+ground(b,Eye((0,1.0+1.7*u,-2),0,-.02-.16*u,0,.95),IB,CY,.35+.75*u,.02+1.0*smooth((l-1)/5),l*.8); capt(im,'FROM JAPAN',W/2,H*.32,smooth((l-1.6)/1.)*(1-smooth((l-7.2)/.6)),46,.6); return im,fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def seq_(b,l,W_,step,c1,c2,cam=None):
    i=min(int(l/step),len(W_)-1); q=l-i*step; A=shape(W_[i-1]) if i else spread(); P=between(A,shape(W_[i]),min(q/.62,1.),sec(b)); return cloud(b,beat_(P,b,sec(b),.03),c1,c2,cam),q
def low(b,g=1.,c1=IB,c2=CY,amp=.8,x=0.): return ground(b,Eye((x,2.7,-2),0,-.05,0,.95),c1,c2,g,amp,l_(b))
def l_(b): return b*.9
def k_names(b,l,n): p,q=seq_(b,l,NM,1.6,CY,MG,Eye((0,-.25,-6.6+.12*(l%1.6)),0,0,0,1.5)); return sky(b)+low(b,.55)+p*1.25,fx(**FXX,shake=3*punch(b,8),split=3*np.exp(-q*5))
def k_star(who,side,c1,c2,num=None,sub=None,logo_=False,h=1570):
    """the swarm finds her outline, then the light comes on"""
    def f(b,l,n):
        u=l/n; X=W/2+side*310; im=sky(b,1.,c1)+low(b,.75,c1,c2,1.,side*2.)
        if logo_: im+=cloud(b,beat_(shape('logo',6.0),b,sec(b),.05),c1,c2,Eye((0,-.66,-5.9),0,0,0,1.5),1.35)
        c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),X,46-18*u); lit=smooth((l-.12)/.35); im*=(1-(.30+.6*lit)*np.clip(soft(a,14),0,1))[...,None]; im=over(im,c*lit,a*lit)+(rim(a,c1,-10,2,10,1.1)+rim(a,c2,10,2,10,1.1))*(.4+.6*lit)
        m=cv2.resize(a[...,0],(480,270),interpolation=cv2.INTER_AREA); e=cv2.morphologyEx((m>.5).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)); e[-3:]=0; y,x=np.where(e>0); k=(U[:60000,0]*len(x)).astype(int); z=3.2+.5*GN[:60000,2]; Q=np.stack([((x[k]+U[:60000,1])/480-.5)*W/H,-((y[k]+U[:60000,5])/270-.5),np.ones(60000)],1)*(z/1.5)[:,None]*np.array([1,1,1.5]); t=ease(l/.7,3); D=Q+GN[:60000]*np.array([1.6,1.1,.5])*(1-t)+flow(Q.astype(np.float32),sec(b)*2,1.2)*(.03+.10*U[:60000,3:4]**3*4+.10*punch(b,5)); p=splat(D.astype(np.float32),tint(Q.astype(np.float32),b,c1,c2) if 0 else (c1+(c2-c1)*U[:60000,2:3])*(.4+U[:60000,3:4]),Eye((0,0,0),0,0,0,1.5),4.,3.2,.55); im+=p*(1-.96*np.clip(cv2.erode(a[...,0],np.ones((int(9*S),)*2)),0,1)*lit)[...,None]
        if num: A=shape(num,2.5 if len(num)<5 else 3.0,.55,.25); im*=1-.5*mask(np.ones((8,8),np.float32),W/2-side*430,H*.42,40*S)[...,None]*0; im+=cloud(b,beat_(between(spread(),A,min((l+.1)/.8,1.),sec(b),.6),b,sec(b),.03),c2*.5+WH*.5,WH,Eye((side*2.6*.76,-.38,-6.6),0,0,0,1.5),.75,4.)
        for i,s in enumerate(sub or ()): capt(im,s,W/2-side*430,H*.42+160+i*54,smooth((l-.7-.3*i)/.3),36 if i==0 else 25,.12)
        return im,fx(**FXX,shake=4*punch(b,8),split=7*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def k_rush(b,l,n):
    """flying low and fast while the letters pull themselves together"""
    u=l/n; im=sky(b)+ground(b,Eye((0,1.9,-2),0,-.03,.12*np.sin(l*.7),.95-.2*u),IB*(1-u)+MG*u*.8,CY,1.,.8+.7*u,l*2+l*l*1.1); T_=np.float32([9.,3.,5.]); P=between(GN*T_,shape('logo'),.22+.78*u**1.05,sec(b)*(1+u),1.2); im+=cloud(b,P,CY,MG,Eye((0,-.15,-7.6+1.9*u),.35*(1-u),0,0,1.5),1.15); return im,fx(bloom=1.,vig=.5,grain=.8,shake=2+8*u,split=1+7*u,zb=.10*u*u)
def k_void(b,l,n):
    """everything falls into one thread"""
    e=ease(l/.9,3); P=shape('logo').copy(); P[:,1]*=1-e; P[:,2]*=1-e; P[:,0]*=1+.9*e; P+=flow(P,sec(b)*3,1.)*np.float32([.02,.004,.02]); k=1-.85*smooth((l-.9)/.9); return flat(BG)+cloud(b,P,WH,CY,None,.35*k,4.),fx(bloom=.9,vig=.6,grain=.8)
def k_drop(c1=CY,c2=MG,sd=1):
    def f(b,l,n):
        q=l%4 if n>4 else l; e=ease(l/1.1,4); L=shape('logo'); d=GN*np.float32([1.,.8,1.])+L*np.float32([.5,1.2,1.]); P=L+d*(1-e)*2.6+flow(L,sec(b)*3,.6)*(1-e)*.6; t=sd*.32*np.sin(b*.39); D=6.9; im=sky(b,1.5,c1)+low(b,1.1,IB if c1 is CY else OR,c2,1.15); cam=Eye((-np.sin(t)*D,-.28,-np.cos(t)*D),t*.8,0,0,1.5); im*=1-.55*np.clip(cv2.GaussianBlur(lmask(W/2,H*.44,1500),(0,0),40*S),0,1)[...,None]*e; im+=cloud(b,beat_(P,b,sec(b),.06),c1,c2,cam,2.0,5.)
        fly=GN*np.float32([4.5,2.5,3.])*(.4+.10*l)+flow(GN,sec(b),.5)*.6; im+=splat(fly[:40000].astype(np.float32),tint(fly,b,c1,c2)[:40000],cam,5.,5.9,.35)
        return im,fx(**FXX,shake=18*np.exp(-l*3)+6*punch(b,8),split=12*np.exp(-l*4)+2,flash=.35*np.exp(-l*7),cold=1,zb=.09*np.exp(-l*5))
    return f
def k_live(k,cx,cy,z,c1,c2,sd=1):
    def f(b,l,n): im=photo_(k,cx,cy,z+.012*punch(b,8),l/n,1.02,1.14); g=im.mean(2,keepdims=True); im=im*.82+g*c1*.18; im=im*(1-.25*np.clip(np.abs(NX)-.9,0,1))[...,None]; im=screen(im,leak(b,c1,c2,.22+.08*punch(b,4),sd)); P=GN[:16000]*np.float32([4.,2.2,2.])+flow(GN[:16000],sec(b)*2,.5)*.5; return im+splat(P.astype(np.float32),(c1+(c2-c1)*U[:16000,2:3])*(.3+U[:16000,3:4]),Eye((0,0,-6.6),0,0,0,1.5),4.,6.6,.45),fx(bloom=.7,vig=.6,grain=.9,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def k_genre(b,l,n): p,q=seq_(b,l,('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE'),1.34,MG,CY,Eye((0,-.25,-6.2),0,0,0,1.5)); return sky(b,1.,MG)+low(b,.7,IB,MG)+p*1.3,fx(**FXX,shake=5*punch(b,8),split=5*np.exp(-q*5),zb=.04*np.exp(-q*6))
def k_break(b,l,n):
    """curtains of light, breathing"""
    u=l/n; k=smooth(l/1.2); x=(U[:,0]-.5)*38; j=(U[:,1]*4).astype(int); z=6+j*2.2; y=-1.6+.25*GN[:,0]*U[:,3]+(U[:,2]**1.6)*(3.2+.9*np.sin(x*.5+j+sec(b)*.6)); zz=z+1.1*np.sin(x*.7+sec(b)*.5+j*1.9)+.4*np.sin(x*1.9-sec(b)*.7); P=np.stack([x,y,zz],1).astype(np.float32); col=(IB*1.2+(MG-IB)*(U[:,2:3]**.8))*(1-U[:,2:3])**1.2*(.5+.8*U[:,3:4]); im=sky(b,k)+splat(P,col,Eye((-.6+1.2*u,.3,-1.5),0,.02,0,1.05),6.,8.,1.5*k)
    c,a=fig('A03','full',1500*(1+.05*u),W/2,96-26*u); lit=smooth((l-.8)/2.); im*=1-.5*np.clip(soft(a,24),0,1)[...,None]; im=over(im,c*(.03+.96*lit),a)+rim(a,IB,-9,-3,10,1.2*k)+rim(a,MG,9,-3,10,1.*k); capt(im,'TO THE WORLD',W/2-590,H*.52,smooth((l-3.)/.8)*(1-smooth((l-7.4)/.5)),38,.6); return im,fx(bloom=1.,vig=.5,grain=.8,zb=.05*smooth((l-6)/2))
def k_final(b,l,n):
    g=1-smooth((l-6)/1.6); im,p=k_drop(OR,GO)(b,l,5); q=smooth((l-5.6)/2.); capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.74,smooth((l-2)/.8),28,.22); return im*g,p
SHOTS=[(0,8,k_first),(8,16,k_names),(16,20,k_star('A10',1,CY,MG,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'))),(20,24,k_star('A13',-1,MG,CY,'No.16',('DJANEMAG ASIA TOP50 2023',))),(24,30,k_rush),(30,32,k_void),(32,40,k_drop()),(40,44,k_star('A13',0,CY,MG,logo_=True)),(44,46,k_live('L1',.52,.36,1.02,CY,MG)),(46,48,k_live('L2',.5,.30,1.02,MG,CY,-1)),
 (48,52,k_star('A01',0,MG,CY,logo_=True)),(52,56,k_genre),(56,60,k_star('A03',1,CY,MG)),(60,64,k_star('A10',-1,MG,IB)),(64,72,k_break),(72,76,k_drop(OR,GO,-1)),(76,78,k_star('A05',1,OR,GO)),(78,80,k_star('A12',-1,OR,GO)),(80,82,k_live('L4',.55,.42,1.02,OR,GO)),(82,84,k_live('L2',.5,.45,1.05,OR,GO,-1)),(84,88,k_star('A13',0,OR,GO,logo_=True,h=1660)),(88,96,k_final)]
