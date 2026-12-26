"""D  LIQUID: a fashion film made of mercury, pearl light and glass."""
from cine import *
PEARL=np.array([1.,.80,.88],np.float32); LILAC=np.array([.62,.48,1.],np.float32); AQUA=np.array([.35,.85,1.],np.float32); ROSE=np.array([1.,.28,.55],np.float32); INKD=np.array([.030,.020,.045],np.float32)
sec=lambda b:b*25/60
def dcap(im,s,y,k,sz=38,x=W/2,tr=.42,ax=.5): stamp(im,ty(s,sz,'Bodoni-500',tr),x,y,WHITE,k,ax,.5)
def d_mercury(b,l,n):
    """the wordmark, still molten, turning in the dark"""
    u=l/n; k=smooth(l/3); im=flat(INKD)+leak(b,LILAC,ROSE,.12+.08*u)*(.5+haze(b,.8,20)); c,a=metal(rx=.25-.2*u,ry=.42-.30*u,dist=4.7+.2*u,cx=-.13+.05*u,cy=-.05,L=b*.3,kind=0,t=b*.5,melt=1.); im=over(im,c*k,a)
    dcap(im,'FROM JAPAN',H/2+400,smooth((l-2)/1.5)*(1-smooth((l-7.2)/.7)),44); return im,fx(bloom=.7,vig=.7,grain=.9,split=3)
CN=(('Thailand','A05'),('Singapore','A12'),('Hong Kong','A01'),('Taiwan','A03'),('Philippines','A11'))
def d_names(b,l,n):
    """each country set in clear glass over flowing pearl"""
    i=min(int(l/1.6),4); q=l-i*1.6; im=liquid(b*.16+i*1.7,2.2,.40,b*.12,0,i*1.3,0,1.,.62)*(.80+.2*punch(b,4)); w=ty(CN[i][0],430,'Bodoni-500i' if i%2 else 'Bodoni-500',-.01); s=min(1.,1640*S/w.shape[1])*(1+.05*q/1.6); m=mask(w,W/2,H/2,s*(1.05-.05*ease(q/.5,4)))
    im=glass(im,m,smooth(q/.12),13,60,(.7,.66,.74),0,b*.4,1.1,.50); return im,fx(bloom=.45,vig=.5,grain=.8,split=5*np.exp(-q*6),shake=4*punch(b,8))
def beauty(who,side=0,h=1560,y=40,col=(ROSE,AQUA),word=None,k0=.42,big=False,sub=None):
    """her, lit by moving pearl; the wordmark in glass behind"""
    def f(b,l,n):
        u=l/n; im=liquid(b*.12,2.0,.36,b*.1,0,side*.8,.4*u,1.,k0*(1+.25*punch(b,5))); im=im*.75+frost(im,3.)*.25
        if big: im=glass(im,lmask(W/2,H*.40,1800*(1.04-.04*ease(l/.8,4)+.02*u)),smooth(l/.2),20,80,(.8,.76,.84),0,b*.4,1.2,.30)
        e=ease(l/.7,4); c,a=fig(who,'full',h*(1+.045*u+.008*punch(b,6)),W/2+side*(300+(1-e)*260),y-18*u); im=im*(1-.42*np.clip(soft(a,34)-a[...,0],0,1)[...,None]); im=over(im,c,a)+rim(a,col[0],-10,3,12,.85)+rim(a,col[1],10,3,12,.75)
        im=screen(im,leak(b,col[0],col[1],.20))
        if word: X,Y=grid(); q=smooth((l-.2)/.4)*.80; im=im*(1-q*np.exp(-(((X/S-(W/2-side*430))/560)**2)**1.5-(((Y/S-H*.54)/330)**2)**1.5)[...,None]).astype(np.float32)
        if word: im=glass(im,mask(ty(word,250,'Bodoni-500i',-.01),W/2-side*430,H*.47),smooth((l-.4)/.3),9,46,(.7,.66,.74),0,b*.4,1.1,.50)
        if sub:
            for i,s in enumerate(sub): dcap(im,s,H*.47+(175 if word else 0)+i*58,smooth((l-.8-.3*i)/.4),36 if i==0 else 27,W/2-side*430,.16)
        return im,fx(bloom=.6,vig=.55,grain=.8,split=8*np.exp(-l*5),shake=4*punch(b,8),flash=0)
    return f
def d_rush(b,l,n):
    """faster and faster round the molten letters"""
    u=l/n; im=liquid(b*.3,2.4+1.*u,.5,b*.4,0,0,l*.5,1.,.36*(1-.4*u)); c,a=metal(rx=.2*np.sin(l*.5),ry=.55-1.0*u,rz=.10*np.sin(l*.8),dist=3.9-1.7*u*u,L=b*.35,kind=0,t=b*(1+u),melt=1.-.5*u); im=over(im*(1-.4*soft(a,30)[...,None]),c*1.1,a); return im,fx(bloom=.7,vig=.6,grain=.9,split=3+10*u,shake=4+10*u,zb=.10*u*u)
def d_void(b,l,n):
    """only the edges of a glass logo, a light passing once"""
    im=flat(INKD*.4); k=smooth(l/.4)*(1-smooth((l-1.5)/.4)); g=glass(im,lmask(W/2,H/2,1250*(1+.03*l)),1.,14,0,(1,1,1),0,-1.5+l*1.5,1.3,0.); w=np.exp(-((NX-(-1.1+1.3*l))/.42)**2)[...,None]; return im+(g-im)*w*k,fx(bloom=.9,vig=.6,grain=.9)
def d_drop(k1=1,mel=1.,dist=5.35,bg=.60):
    """the splash freezes into the logo"""
    def f(b,l,n):
        e=ease(l/1.6,3); im=liquid(b*.22+3*k1,2.4,.46,b*.2,0,0,0,1.,bg*(.85+.35*punch(b,5))); im=frost(im,1.2)*.5+im*.4; g=mel*(1-e)+.05*punch(b,5)
        c,a=metal(rx=.10*np.sin(b*.3),ry=.34*np.sin(b*.39)*k1,dist=dist-1.0*(1-ease(l/1.,4))-.10*punch(b,6),cx=-.12*np.sin(.34*np.sin(b*.39)*k1),L=b*.45,kind=0,melt=g,t=b*.7); im=im*(1-.55*np.clip(soft(a,40),0,1)[...,None]); im=over(im,c*1.05,a)
        return im,fx(bloom=.75,vig=.55,grain=.8,shake=20*np.exp(-l*3)+6*punch(b,8),split=16*np.exp(-l*4)+2,flash=.35*np.exp(-l*7),cold=1,zb=.09*np.exp(-l*5))
    return f
def d_live(k,cx,cy,z,w=None,rot=0.):
    """tour photograph, washed with pearl light, type in glass"""
    def f(b,l,n):
        u=l/n; s=still(k); sh,sw=s.shape[:2]; q=max(PW/sw,PH/sh)*(z+.06*u+.012*punch(b,8)); M=np.float32([[q,0,PW/2-np.clip(cx*sw,PW/2/q,sw-PW/2/q)*q],[0,q,PH/2-np.clip(cy*sh,PH/2/q,sh-PH/2/q)*q]]); im=full(cv2.warpAffine(s,M,(PW,PH),flags=cv2.INTER_CUBIC),1.1,1.12); im=screen(im,leak(b,ROSE,LILAC,.34,l*.3)+leak(b+9,AQUA,ROSE,.14))
        if w: im=glass(im,mask(ty(w,330,'Bodoni-500i',-.01),W/2,H*.80,min(1.,1700*S/ty(w,330,'Bodoni-500i',-.01).shape[1])),smooth((l-.15)/.2),11,55,(1,1,1),0,b*.4,1.2,.16)
        return im,fx(bloom=.6,vig=.6,grain=1.,shake=5*punch(b,8),split=9*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def d_genre(b,l,n):
    G=('Bigroom Techno','Hard Techno','Hardstyle'); i=min(int(l/1.34),2); q=l-i*1.34; im=liquid(b*.2+i*2,2.3,.46,b*.2,0,i*2.,0,1.,.66); w=ty(G[i],400,'Bodoni-500' if i%2 else 'Bodoni-500i',-.01); m=mask(w,W/2,H/2,min(1.,1720*S/w.shape[1])*(1+.04*q)); im=glass(im,m,1.,14,64,(.7,.66,.74),0,b*.4,1.1,.50); return im,fx(bloom=.5,vig=.5,grain=.8,shake=6*punch(b,8),split=9*np.exp(-q*5),zb=.05*np.exp(-q*6))
def d_break(b,l,n):
    """the logo floats over its own reflection"""
    u=l/n; im=flat(INKD)+leak(b,ROSE,LILAC,.22)*(.5+haze(b,.9,25)); c,a=metal(rx=.05,ry=.55-.75*u,dist=5.3-.8*u,cy=-.10,L=-1+l*.55,kind=0,melt=.10+.06*np.sin(b*.5),t=b*.5); im=over(im,c,a); hy=int(PH*.60); f=im[max(2*hy-PH,0):hy][::-1]; h=len(f); X,Y=grid(); X,Y=X[:h],Y[:h]; d=(Y/h); rp=(9*np.sin(Y/S*.10*(1.6-d)+b*1.4)+6*np.sin(Y/S*.23+X/S*.004-b*2))*S*(.25+d)
    im[hy:hy+h]=cv2.remap(f,X+rp,Y+rp*.4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)*(np.linspace(.62,.10,h)[:,None,None]).astype(np.float32); return im,fx(bloom=.8,vig=.6,grain=.9,zb=.05*smooth((l-6)/2),split=2+6*smooth((l-6)/2))
def d_final(b,l,n):
    e=ease(l/1.4,3); k=1-smooth((l-6)/1.5); im=liquid(b*.12,2.2,.40,b*.15,0,0,0,1.,.55*np.exp(-l*.25)+.12); c,a=metal(rx=0,ry=.25*np.sin(l*.3)*np.exp(-l*.2),dist=5.3-1.*(1-ease(l,4)),cy=-.03,L=b*.35,kind=0,melt=.8*(1-e),t=b*.6); im=over(im*(1-.5*soft(a,40)[...,None]),c*1.08,a)
    dcap(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',H*.80,smooth((l-2)/.8),32,tr=.26); return im*k,fx(bloom=.8,vig=.6,grain=.9,shake=22*np.exp(-l*3),split=16*np.exp(-l*4)+1,flash=.4*np.exp(-l*6),cold=1,zb=.10*np.exp(-l*5))
SHOTS=[(0,8,d_mercury),(8,16,d_names),(16,20,beauty('A13',1,1560,40,(ROSE,LILAC),'No.1',.42,False,('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'))),(20,24,beauty('A10',-1,1560,40,(LILAC,AQUA),'No.16',.36,False,('DJANEMAG ASIA TOP50','2023'))),(24,30,d_rush),(30,32,d_void),(32,40,d_drop(1)),
 (40,44,beauty('A03',0,1600,60,(ROSE,AQUA),None,.62,True)),(44,46,d_live('L1',.52,.36,1.02)),(46,48,d_live('L2',.5,.30,1.02)),(48,52,beauty('A01',0,1600,60,(AQUA,ROSE),None,.62,True)),(52,56,d_genre),(56,64,beauty('A13',0,1720,30,(ROSE,LILAC),None,.55,True)),
 (64,72,d_break),(72,76,d_drop(-1,.8,5.25,.75)),(76,78,beauty('A05',1,1600,40,(LILAC,ROSE),None,.6)),(78,80,beauty('A12',-1,1600,40,(ROSE,AQUA),None,.6)),(80,82,d_live('L4',.55,.42,1.02)),(82,84,d_live('L2',.5,.45,1.05)),(84,88,beauty('A10',0,1660,40,(ROSE,AQUA),None,.46,True)),(88,96,d_final)]
