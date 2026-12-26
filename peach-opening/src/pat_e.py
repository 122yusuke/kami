"""E  NEON CITY: a night flight through a city that only plays PEACH. Ray-traced streets, wet asphalt, rain.
The city is invented. World in metres: street along +z, |x|<8 is road and pavement."""
from cine import *
MG=np.array([1.,.10,.52],np.float32); CY=np.array([.08,.80,1.],np.float32); VI=np.array([.42,.16,1.],np.float32); OR=np.array([1.,.46,.14],np.float32)
sec=lambda b:b*24/60; TN=1024
@njit(fastmath=True,cache=True)
def hs(a,b,c):
    x=np.sin(a*127.1+b*311.7+c*74.7)*43758.5453; return x-np.floor(x)
@njit(fastmath=True,cache=True)
def tx(T,k,u,v):
    n=T.shape[1]; x=min(max(u,0.),.9999)*(n-1); y=min(max(v,0.),.9999)*(n-1); i=int(x); j=int(y); a=x-i; b=y-j; w0,w1,w2,w3=(1-a)*(1-b),a*(1-b),(1-a)*b,a*b; I=min(i+1,n-1); J=min(j+1,n-1)
    return (T[k,j,i,0]*w0+T[k,j,I,0]*w1+T[k,J,i,0]*w2+T[k,J,I,0]*w3)/255.,(T[k,j,i,1]*w0+T[k,j,I,1]*w1+T[k,J,i,1]*w2+T[k,J,I,1]*w3)/255.,(T[k,j,i,2]*w0+T[k,j,I,2]*w1+T[k,J,i,2]*w2+T[k,J,I,2]*w3)/255.
@njit(fastmath=True,cache=True)
def pal(h):
    if h<.34: return 1.,.10,.50
    if h<.62: return .08,.75,1.
    if h<.80: return .50,.20,1.
    if h<.92: return 1.,.45,.12
    return .95,.95,1.
@njit(fastmath=True,cache=True)
def facade(T,nad,i,j,ax,u,v,wu,h,sd,t,beat,on,foot):
    """light leaving one wall. u along the wall 0..wu, v height"""
    s=hs(i,j,3.); r=g=b=.0045; b=.009
    # windows, melting into an even glow when they get smaller than a pixel
    ww=1.05+.7*hs(i,j,5.); wh=2.1+.7*hs(i,j,6.); a=u/ww; c=v/wh; ia,ic=np.floor(a),np.floor(c); fa,fc=a-ia,c-ic; q=hs(ia+i*17,ic+j*31,1.); band=hs(ic,i*3.+j,9.)
    lit=(q<.40*on) or (band<.10*on); e=min(max(1.35-foot/(ww*.55),0.),1.); inside=1. if (.12<fa<.88 and .22<fc<.80) else 0.
    m=(inside*(1. if lit else .03))*e+(1-e)*.20*on; k=.35+.65*hs(ia,ic,j+2.); wr,wg,wb=(1.,.72,.40) if hs(i,j,7.)<.45 else (.55,.78,1.)
    if v>4.5: r+=wr*m*k*.60; g+=wg*m*k*.60; b+=wb*m*k*.60
    else:                                                        # shop fronts
        q=hs(np.floor(u/3.2),i*5.+j,11.); pr,pg,pb=pal(q); f=(u/3.2)%1.; z=(1. if .06<f<.94 and .5<v<3.4 else .12)*(.45+.55*np.exp(-((v-2.1)*.9)**2))*(.72+.28*np.sin(u*(2.+3.*q)+q*40.)); w=1.5 if 3.6<v<4.2 else z*.8; r+=(pr*.65+.35)*w*on; g+=(pg*.65+.35)*w*on; b+=(pb*.65+.35)*w*on
    if s<.75 and v<h:                                            # vertical sign: blocks of light, no readable words
        x0=.5 if hs(i,j,12.)<.5 else wu-2.1; top=min(h*.8,34.); 
        if x0<u<x0+1.6 and 6.<v<top:
            pr,pg,pb=pal(hs(i,j,13.)); f=(v-6.)/1.9; c=np.floor(f); y=f-c; x=(u-x0)/1.6; z=1.5 if (x<.07 or x>.93) else .10
            if .12<x<.88 and .12<y<.88 and hs(np.floor((x-.12)*5.3),np.floor((y-.12)*6.6),c*7.+i*3.+j)<.55: z=1.25
            z*=on; r=pr*z; g=pg*z; b=pb*z
    if h-.35<v: pr,pg,pb=pal(hs(i,j,14.)); r+=pr*1.6*on; g+=pg*1.6*on; b+=pb*1.6*on      # lit roof line
    if ax==0 and (i==1 or i==-1) and nad>0 and hs(i,j,15.)<.86:  # her, five floors high
        A=wu-4.4; Ah=A*1.5; x0=2.2+ (.6 if hs(i,j,12.)<.5 else -.6); y0=6.5
        if x0-.25<u<x0+A+.25 and y0-.25<v<y0+Ah+.25:
            if x0<u<x0+A and y0<v<y0+Ah:
                tu=(u-x0)/A; tu=1-tu if sd>0 else tu; k=int(hs(i,j,16.)*997)%nad; r,g,b=tx(T,k,tu,1-(v-y0)/Ah); z=(1.05+.25*beat)*on; r*=z; g*=z; b*=z
            else: r,g,b=1.*on,.25*on,.65*on
    return r,g,b
@njit(fastmath=True,cache=True)
def shoot(T,nad,B,ox,oy,oz,dx,dy,dz,t,beat,on,px,ref):
    """nearest wall along a ray, with haze. returns colour, distance"""
    C=16.; r=g=b=0.; tr=1.
    ix=np.floor(ox/C+.5); iz=np.floor(oz/C); sx=1. if dx>0 else -1.; sz=1. if dz>0 else -1.; idx=1/dx if abs(dx)>1e-7 else 1e7*sx; idz=1/dz if abs(dz)>1e-7 else 1e7*sz
    tx_=((ix+.5*sx)*C-ox)*idx; tz_=((iz+(1. if sz>0 else 0.))*C-oz)*idz; hit=1e9; cr=cg=cb=0.; tg=-oy/dy if dy<-1e-6 else 1e9; far=460. if not ref else 170.
    for k in range(74 if not ref else 30):
        if ix!=0 and (iz%6!=0 or abs(ix)>3):
            h=16.+30.*hs(ix,iz,1.)**1.3+(38.*hs(ix,iz,2.)**3 if abs(ix)>1 else 0.)+min(abs(ix),6.)*4.; m=.35+1.1*hs(ix,iz,4.); mz=.25+.9*hs(ix,iz,8.); x0,x1,z0,z1=ix*C-8+m,ix*C+8-m,iz*C+mz,(iz+1)*C-mz
            a0,a1=(x0-ox)*idx,(x1-ox)*idx
            if a0>a1: a0,a1=a1,a0
            c0,c1=(z0-oz)*idz,(z1-oz)*idz
            if c0>c1: c0,c1=c1,c0
            u0=max(a0,c0); u1=min(a1,c1)
            if u0<u1 and u1>0:
                y=oy+dy*max(u0,0.)
                if u0>0 and 0<=y<h:
                    hit=u0
                    if a0>c0: sd=ix; cr,cg,cb=facade(T,nad,ix,iz,0,oz+dz*u0-z0,y,z1-z0,h,sd,t,beat,on,px*u0/max(abs(dx),.06))
                    else: cr,cg,cb=facade(T,nad,ix,iz,1,ox+dx*u0-x0,y,x1-x0,h,1.,t,beat,on,px*u0/max(abs(dz),.06))
                    break
                if y>=h and dy<0:
                    q=(h-oy)/dy
                    if max(u0,0.)<q<u1: hit=q; cr=cg=.012; cb=.022; e=(ox+dx*q)*.5; e=e-np.floor(e); break
        if tx_<tz_: cur=tx_; ix+=sx; tx_+=C*abs(idx)
        else: cur=tz_; iz+=sz; tz_+=C*abs(idz)
        if cur>far or cur>tg or (dy>0 and oy+dy*cur>125.): break
    # haze: magenta near the street, blue above
    if tg<hit: d=tg
    else: d=hit
    y=oy+dy*min(d,400.); f=1-np.exp(-min(d,900.)*(.0052 if not ref else .008)*np.exp(-max((y+oy)*.5,0.)*.011)); up=max(dy,0.); hz=np.exp(-abs(dy)*4.5); fr=(.30*hz+.02)*on+.012; fg=(.05*hz+.015)*on+.012; fb=(.36*hz+.07)*on+.028
    if hit>1e8: cr,cg,cb=.012+.34*hz*on,.010+.07*hz*on,.036+.42*hz*on; f*=.5
    cr=cr*(1-f)+fr*f; cg=cg*(1-f)+fg*f; cb=cb*(1-f)+fb*f
    # floating screens, nearest last
    fr=1.
    for k in range(B.shape[0]):
        if dz<=1e-6: break
        q=(B[k,0]-oz)/dz
        if q<=.2 or q>=d: continue
        x=(ox+dx*q-B[k,1])/(B[k,2]-B[k,1]); y=(oy+dy*q-B[k,3])/(B[k,4]-B[k,3])
        if 0<x<1 and 0<y<1:
            p,s,w=tx(T,int(B[k,5]),x,1-y); a=B[k,6]*np.exp(-q*.0035); fr*=1-min(a*(max(p,s,w) if B[k,7]>0 else 1.),1.)
            if B[k,7]>0:                                          # hologram: light only, fine scan lines
                a*=.86+.14*np.sin(y*(B[k,4]-B[k,3])*22.); cr=cr*(1-.45*a*max(p,s,w))+p*a*1.15; cg=cg*(1-.45*a*max(p,s,w))+s*a*1.15; cb=cb*(1-.45*a*max(p,s,w))+w*a*1.15
            else: cr=cr*(1-a)+p*a*.92; cg=cg*(1-a)+s*a*.92; cb=cb*(1-a)+w*a*.92
    return cr,cg,cb,(hit if hit<tg else 1e9),fr
@njit(fastmath=True,cache=True)
def _city(o,T,nad,B,p,M,foc,t,beat,on):
    h,w,_=o.shape; px=1/(foc*h)
    for j in range(h):
        for i in range(w):
            X=(i+.5-w*.5)/h; Y=-(j+.5-h*.5)/h; n=1/np.sqrt(X*X+Y*Y+foc*foc); a,b,c=X*n,Y*n,foc*n; dx=M[0,0]*a+M[1,0]*b+M[2,0]*c; dy=M[0,1]*a+M[1,1]*b+M[2,1]*c; dz=M[0,2]*a+M[1,2]*b+M[2,2]*c
            r,g,bb,d,A=shoot(T,nad,B,p[0],p[1],p[2],dx,dy,dz,t,beat,on,px,False)
            if dy<-1e-4 and d>1e8:
                q=-p[1]/dy; x=p[0]+dx*q; z=p[2]+dz*q
                if q<420.:
                    wet=.5+.5*np.sin(x*.7+1.3*np.sin(z*.31))*np.sin(z*.43+.8*np.sin(x*.5)); s=.4*(hs(x*23.,z*13.,1.)-.5); nx=(.012+.03*(1-wet))*(np.sin(x*3.1+z*1.7+t*2)+s)*1.; nz=(.03+.09*(1-wet))*(np.sin(z*4.3-x*2.1+t*3)+.5*np.sin(z*11.+x*5.-t*4)+.5*(hs(x*31.,z*17.,4.)-.5))
                    m=1/np.sqrt(1+nx*nx+nz*nz); k=2*(dx*nx+dy+dz*nz)*m*m; ex,ey,ez=dx-k*nx,dy-k,dz-k*nz; ey=max(ey,.004); r1,g1,b1,_d,_a=shoot(T,nad,B,x,.02,z,ex,ey,ez,t,beat,on,px*3,True); F=.40+.60*(1-abs(dy))**4; F*=.55+.45*wet; f=np.exp(-q*.0055)*A; L=0.
                    if abs(x)<.12 and (z*.16)%1.<.5: L=.10
                    if 6.4<abs(x)<6.6: L=.10
                    r=r*(1-f)+f*(r1*F+.006+L*on); g=g*(1-f)+f*(g1*F+.006+L*on); bb=bb*(1-f)+f*(b1*F+.010+L*on)
            o[j,i,0]=r; o[j,i,1]=g; o[j,i,2]=bb
class C3:
    def __init__(s,p,yaw=0.,pitch=0.,roll=0.,f=.95): s.p=np.array(p,float); a,b,c,d=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch); z=np.array([b*c,d,a*c]); x=np.array([a,0,-b]); y=np.cross(z,x); q,r=np.cos(roll),np.sin(roll); s.M=np.array([q*x+r*y,q*y-r*x,z]); s.f=f
    def pr(s,P): d=(np.asarray(P,float)-s.p)@s.M.T; z=np.maximum(d[...,2],.01); return W/2+d[...,0]/z*s.f*H,H/2-d[...,1]/z*s.f*H,d[...,2]
# ---- screens. every texture is stored square and stretched to its frame
def _sq(im): return np.clip(cv2.resize(im,(TN,TN),interpolation=cv2.INTER_AREA)*255,0,255).astype(np.uint8)
def _ad(who,c1,c2,w=1024,h=1536,mode='full'):
    y=np.linspace(0,1,h)[:,None,None].astype(np.float32); im=(c1*(1-y)+c2*y)*np.ones((h,w,3),np.float32); X=(np.arange(w)/w)[None,:,None]; im=im*(.75+.35*np.sin(X*5+y*7)); s=spr(who,mode); q=h*1.02*.86/len(s); a=np.clip(cv2.warpAffine(s,np.float32([[q,0,w/2-s.shape[1]*q/2],[0,q,h*.06]]),(w,h),flags=cv2.INTER_AREA),0,1); im=im*(1-a[...,3:])+a[...,:3]*1.02
    b=int(h*.84); im[b:]=INKB; m=letters()[1]; q=w*.86/m.shape[1]; t=cv2.warpAffine(m,np.float32([[q,0,w*.07],[0,q,h*.92-m.shape[0]*q/2]]),(w,h),flags=cv2.INTER_AREA)[...,None]; return im*(1-t)+t
INKB=np.array([.02,.015,.05],np.float32)
def _photo(k,cx,cy,w=1600,h=900):
    s=still(k); sh,sw=s.shape[:2]; q=max(w/sw,h/sh)*1.02; return full(cv2.warpAffine(s,np.float32([[q,0,w/2-np.clip(cx*sw,w/2/q,sw-w/2/q)*q],[0,q,h/2-np.clip(cy*sh,h/2/q,sh-h/2/q)*q]]),(w,h),flags=cv2.INTER_AREA if q<1 else cv2.INTER_CUBIC),1.12,1.15)
def _word(s,col,w=2000,h=500,sub=None):
    m=text(s,300,900,125,-.02); q=min(w*.90/m.shape[1],h*(.62 if not sub else .52)/m.shape[0]*1.5); a=cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h*(.5 if not sub else .40)-m.shape[0]*q/2*1.02]]),(w,h),flags=cv2.INTER_AREA)
    if sub: m=text(sub,120,800,125,.10); q=min(w*.80/m.shape[1],h*.16/m.shape[0]*1.3); a=np.maximum(a,cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h*.80-m.shape[0]*q/2]]),(w,h),flags=cv2.INTER_AREA))
    g=cv2.GaussianBlur(a,(0,0),14)*.9+cv2.GaussianBlur(a,(0,0),40)*.6; e=np.zeros((h,w),np.float32); cv2.rectangle(e,(16,16),(w-17,h-17),.8,5); return np.clip(a[...,None]*(col*.35+.65)+(g*.55+e)[...,None]*col,0,1)
def _holo(who,w=1100,h=1600):
    s=spr(who,'mono'); q=h*.98/len(s); a=np.clip(cv2.warpAffine(s,np.float32([[q,0,w/2-s.shape[1]*q/2],[0,q,h*.01]]),(w,h),flags=cv2.INTER_AREA),0,1); y=np.linspace(0,1,h)[:,None,None].astype(np.float32); c=(CY*.75+.25)*(1-y)+(MG*.8+.2)*y; al=a[...,3]; e=np.clip(cv2.GaussianBlur(al,(0,0),7)-al,0,1)+np.clip(al-cv2.erode(al,np.ones((5,5))),0,1); return np.clip((a[...,:3]*1.15+.10*a[...,3:])*c*np.clip((1-y)*5,0,1)+e[...,None]*c*.9*np.clip((1-y)*5,0,1),0,1)
NM=['ad0','ad1','ad2','ad3','ad4','ad5','logo','L1','L2','L4','TH','SG','HK','TW','PH','n1','n16','g1','g2','g3','h1','h2','world']; IX={k:i for i,k in enumerate(NM)}; NAD=7
@functools.lru_cache(1)
def tex():
    lg=np.ones((1536,1024,3),np.float32)*INKB; m=np.rot90(letters()[1]).copy(); q=1536*.88/m.shape[0]; a=cv2.warpAffine(m,np.float32([[q,0,512-m.shape[1]*q/2],[0,q,768-m.shape[0]*q/2]]),(1024,1536),flags=cv2.INTER_AREA); lg=lg+(cv2.GaussianBlur(a,(0,0),30)*.8)[...,None]*MG+a[...,None]
    L=[_ad('A13',MG*.9,VI*.8),_ad('A03',CY*.7,VI*.9),_ad('A10',VI*.9,MG*.7),_ad('A05',CY*.8,MG*.8),_ad('A01',MG*.8,OR*.9),_ad('A12',VI*.7,CY*.6),lg,_photo('L1',.52,.42),_photo('L2',.5,.36),_photo('L4',.55,.45)]
    L+=[_word(s,c) for s,c in(('THAILAND',MG),('SINGAPORE',CY),('HONG KONG',OR),('TAIWAN',CY),('PHILIPPINES',MG))]+[_word('No.1',MG,2000,1000,'FEMALE DJ IN JAPAN'),_word('No.16',CY,2000,1000,'DJANEMAG ASIA TOP50 2023'),_word('BIGROOM TECHNO',MG),_word('HARD TECHNO',CY),_word('HARDSTYLE',OR),_holo('A13'),_holo('A03'),_word('TO THE WORLD',CY)]; return np.stack([_sq(x) for x in L])
def bd(z,cx,cy,w,h,k,a=1.,holo=1.): return (z,cx-w/2,cx+w/2,cy-h/2,cy+h/2,IX[k],a,holo)
def city(cam,b,on=1.,B=(),q=None):
    q=q or (1. if S==1 else .75); w,h=int(PW*q),int(PH*q); o=np.empty((h,w,3),np.float32); B=np.array(sorted(B,key=lambda r:-r[0]),np.float64).reshape(-1,8); _city(o,tex(),NAD,B,cam.p,cam.M,cam.f,b*.4,punch(b,5),float(on)); np.minimum(o,1.8,out=o); return o if q==1 else np.maximum(cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC),0)
_q=np.random.default_rng(31); RN=_q.random((700,5))
def rain(b,g=.30,n=420,sl=.10,v=1.):
    q=2 if S>1 else 1; o=np.zeros((540*q,960*q),np.float32); t=sec(b)
    for a in RN[:n]:
        z=.4+a[2]; L=(26+34*a[2])*q*v; x=((a[0]+t*sl*z)%1.1-.05)*960*q; y=((a[1]+t*(1.9+1.2*a[3])*z)%1.2-.1)*540*q; cv2.line(o,(int(x*8),int(y*8)),(int((x-L*sl*1.2)*8),int((y-L)*8)),float(.25+.75*a[4]),max(int(z*q*.8),1),cv2.LINE_AA,3)
    return cv2.resize(o,(PW,PH),interpolation=cv2.INTER_LINEAR)[...,None]*g*np.array([.72,.80,1.],np.float32)
def cars(cam,b,g=1.,zmax=1e9):
    """streams of head and tail lights, and their streaks on the wet road"""
    q=2 if S>1 else 1; o=np.zeros((540*q,960*q,3),np.float32); t=sec(b)
    for k in range(46):
        a=RN[k]; sd=1 if k%2 else -1; x=sd*(1.9+2.3*(k%4>1)); z=(k*9.+a[0]*7+(t*17 if sd>0 else -t*20))%420+np.floor((cam.p[2])/420)*420; z+=420 if z<cam.p[2]+4 else 0
        for w in(-.7,.7):
            X,Y,d=cam.pr(np.array([x+w,.75,z])); X1,Y1,_=cam.pr(np.array([x+w,.75,z+3.2])); 
            if d<3 or d>330 or z>zmax: continue
            r=max(.17*cam.f*540*q/d,.45*q); c=np.array((1.,.09,.07) if sd>0 else (1.,.92,.80))*g*np.exp(-d*.005)*1.3; c=tuple(float(v) for v in c); cv2.line(o,(int(X/2*q*8),int(Y/2*q*8)),(int(X1/2*q*8),int(Y1/2*q*8)),c,max(int(r*1.5),1),cv2.LINE_AA,3); _x,Y2,_=cam.pr(np.array([x+w,-1.8,z])); cv2.line(o,(int(X/2*q*8),int((Y+(Y2-Y)*.55)/2*q*8)),(int(X/2*q*8),int(Y2/2*q*8)),tuple(v*.22 for v in c),max(int(r*1.6),1),cv2.LINE_AA,3)
    return cv2.resize(cv2.GaussianBlur(o,(0,0),.8*q),(PW,PH),interpolation=cv2.INTER_LINEAR)
def e_cap(im,s,y,k,sz=34,x=W/2): stamp(im,text(s,sz,700,125,.5),x,y,WHITE,k)
def neon(im,m,col,k=1.):
    """a glass tube bent along the outline of a mask"""
    e=cv2.dilate(m,np.ones((int(5*S)|1,)*2))-cv2.erode(m,np.ones((int(5*S)|1,)*2)); e=cv2.GaussianBlur(e,(0,0),1.1*S); return im+(e[...,None]*(col*.4+.6)+(soft(e,10)*1.6+soft(e,34)*1.5)[...,None]*col)*k
# ------------------------------------------------------------ shots
F0=dict(bloom=.95,vig=.6,grain=1.)
def e_descend(b,l,n):
    u=smooth(l/n); cam=C3((3-3*u,78-66*u**1.2,-40+70*u),.10*(1-u),-.62+.54*u,.10*(1-u),.95); im=city(cam,b,smooth(l/5)*.95+.05)+cars(cam,b,smooth(l/5)*.8); im+=rain(b,.20,300); e_cap(im,'FROM JAPAN',H/2,smooth((l-1.2)/1.)*(1-smooth((l-6.6)/.9)),44); return im,fx(**F0)
def e_names(b,l,n):
    """five gates of light over the avenue"""
    u=l/n; z0=60; v=27.; cam=C3((1.2*np.sin(b*.5),9.2+1.2*np.sin(b*.3),z0+l*v),.05*np.sin(b*.4),-.02,.05*np.sin(b*.45),.95); K=('TH','SG','HK','TW','PH'); B=[bd(z0+46+i*1.55*v,0,10.6,13.5,3.9,k,smooth((52-(46+(i*1.55-l)*v))/16)) for i,k in enumerate(K)]; im=city(cam,b,1.,B)+cars(cam,b,.9)+rain(b,.24); return im,fx(**F0,shake=3*punch(b,8),split=3)
def e_ads(k,side):
    """slow pass under the big screens"""
    def f(b,l,n):
        u=l/n; z=330+side*60+l*9; cam=C3((-side*3.2,7.5+2*u,z),side*(.40-.10*u),.13,side*.05,.90); im=city(cam,b,1.,[bd(z+58-l*4,0,13.5,14.5,7.2,k,1.4)])+cars(cam,b,.9)+rain(b,.24); return im,fx(**F0,shake=3*punch(b,8),split=3)
    return f
def e_rush(b,l,n):
    u=l/n; z=600+26*l+16*l*l; cam=C3((1.5*np.sin(l*1.2),5+3*np.sin(l*.7),z),.05*np.sin(l),0.,.22*np.sin(l*.9)*(.4+u),.95-.30*u); im=city(cam,b,1.)+cars(cam,b,1.)+rain(b,.24,420,.02,1.5); return im,fx(**F0,shake=4+9*u,split=3+10*u,zb=.04+.12*u*u)
def e_void(b,l,n):
    """the power goes"""
    cam=C3((0,5.5,1300+l*3),0,.02,0,.95); im=city(cam,b,max(.02,1-l*5)*.6+.012)+rain(b,.12,260); return im,fx(bloom=.5,vig=.7,grain=1.)
def e_drop(z0,yaw,B0=(),dist=5.4,sd=1):
    """lights back on: the logo stands over the skyline"""
    def f(b,l,n):
        u=l/n; e=ease(l/2.5,3); cam=C3((14*np.sin(l*.10)*sd,26+30*e+6*u,z0+l*7),yaw+sd*(.12-.24*u),-.20-.05*u,sd*.05*np.cos(l*.3),.90); im=city(cam,b,min(.35+l*2,1.),B0)+cars(cam,b,.8); P=[]
        for i in range(9): P.append(((i/8-.5)*1.9,.42,-1.5708+np.sin(b*.393+i*1.1)*.55,.018,*((CY,MG,VI)[i%3]*.30*(.7+.5*punch(b,5))),.55))
        o=np.zeros((540,960,3),np.float32); R._beams(o,np.array(P,np.float64)); im+=cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC); c,a=metal(rx=.10*np.sin(b*.3)-.06,ry=sd*.34*np.sin(b*.39),dist=dist-1.0*(1-ease(l,4))-.10*punch(b,6),cy=-.10,L=b*.5,kind=2,t=b); im*=1-.45*soft(a,36)[...,None]; im=over(im,c*1.2,a); m=a[...,0]; im=neon(im,m,MG,.42+.35*punch(b,4))
        return im+rain(b,.20,300),fx(**F0,shake=20*np.exp(-l*3)+6*punch(b,8),split=14*np.exp(-l*4)+2,flash=.40*np.exp(-l*7),cold=1,zb=.09*np.exp(-l*5))
    return f
def e_star(who,side=0,z0=900,cols=(MG,CY),word=None,h=1600):
    """her in the rain, the avenue out of focus behind"""
    def f(b,l,n):
        u=l/n; cam=C3((2*side,5.5,z0+l*10),-.10*side,.04,.03,1.15); bg=city(cam,b,1.,(),.5)+cars(cam,b,1.3); hot=np.maximum(bg-.45,0); k=8 if S>1 else 4; sm=cv2.resize(hot,(PW//k,PH//k),interpolation=cv2.INTER_AREA); ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)).astype(np.float32); ker/=ker.sum(); bk=cv2.resize(cv2.filter2D(sm,-1,ker),(PW,PH),interpolation=cv2.INTER_CUBIC); im=frost(bg,5.5)*.85+np.maximum(bk,0)*1.5
        if word: im=neon(im,lmask(W/2,H*.34,1720*(1.05-.05*ease(l/.6,4))),cols[0],.8+.4*punch(b,4))
        e=ease(l/.6,4); c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),W/2+side*(300+(1-e)*400),44-16*u); im*=1-.42*np.clip(soft(a,34)-a[...,0],0,1)[...,None]; im+=rain(b,.16,200); im=over(im,c,a)+rim(a,cols[0],-11,2,12,1.05)+rim(a,cols[1],11,2,12,1.); im=screen(im,leak(b,cols[0],cols[1],.14)); return im+rain(b+3,.12,140,.12,1.8),fx(**F0,shake=5*punch(b,8),split=9*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def e_boards(ks,z0,v=24.,gap=2.,ww=15.5,hh=8.7,holo=0.):
    """straight down the avenue, one screen per hit"""
    def f(b,l,n):
        cam=C3((1.5*np.sin(b*.6),9+1.*np.sin(b*.4),z0+l*v),.05*np.sin(b*.5),0,.07*np.sin(b*.5),.95); B=[bd(z0+17+(i+.72)*gap*v,(-1)**i*.6,7.9 if k=='L1' else 10.2,ww,hh,k,1. if not holo else smooth((44-(17+((i+.72)*gap-l)*v))/16),holo) for i,k in enumerate(ks)]; im=city(cam,b,1.,B)+cars(cam,b,1.,min([r[0] for r in B if not holo and r[0]>cam.p[2]+.2] or [1e9]))+rain(b,.22,360,.04,1.3); return im,fx(**F0,shake=6*punch(b,8),split=3+7*np.exp(-l*5),zb=.02+.05*np.exp(-l*6))
    return f
def e_giant(who,z0,x=0):
    """break: she stands among the towers, a hundred metres of light"""
    def f(b,l,n):
        u=l/n; cam=C3((-26+24*u,52+6*u,z0+16*u),.16-.16*u,-.03+.02*u,.03*(1-u),1.0); im=city(cam,b,.80,[bd(z0+122,x,58,62,90,who,1.7*smooth(l/1.5))])+cars(cam,b,.7); im+=rain(b,.18,300,.06,.7); e_cap(im,'TO THE WORLD',H-90,smooth((l-3)/1.)*(1-smooth((l-7.3)/.6)),36); return im,fx(bloom=1.05,vig=.6,grain=1.,zb=.06*smooth((l-6)/2),split=2+6*smooth((l-6)/2))
    return f
def e_final(b,l,n):
    k=1-smooth((l-6)/1.5); cam=C3((0,60+l*3.,3300+l*4),0,-.16,0,.92); im=city(cam,b,1-.75*smooth((l-4.5)/2.5))+cars(cam,b,.8*k); c,a=metal(rx=-.04,ry=.22*np.sin(l*.3)*np.exp(-l*.2),dist=5.2-1.*(1-ease(l,4)),cy=-.08,L=b*.35,kind=2,t=b); im*=1-.45*soft(a,40)[...,None]; im=over(im,c*1.2,a); im=neon(im,a[...,0],MG,.8*np.exp(-l*.25)+.15); m=mask(text('BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',28,700,125,.22),W/2,H*.76); im*=1-.6*soft(m,22)[...,None]; e_cap(im,'',0,0) if 0 else stamp(im,text('BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',28,700,125,.22),W/2,H*.76,WHITE,smooth((l-2)/.8)); return (im+rain(b,.18,300))*k,fx(**F0,shake=22*np.exp(-l*3),split=14*np.exp(-l*4)+1,flash=.40*np.exp(-l*6),cold=1,zb=.10*np.exp(-l*5))
SHOTS=[(0,8,e_descend),(8,16,e_names),(16,20,e_ads('n1',1)),(20,24,e_ads('n16',-1)),(24,30,e_rush),(30,32,e_void),(32,40,e_drop(1500,0.)),(40,44,e_star('A13',0,900,(MG,CY),True)),(44,48,e_star('A03',-1,1000,(CY,MG))),
 (48,56,e_boards(('L1','L2','L4','L1'),1800)),(56,60,e_boards(('g1','g2','g3'),2100,15.,1.3,17,4.8,1.)),(60,64,e_star('A10',1,1100,(VI,CY))),(64,72,e_giant('h1',2400)),(72,76,e_drop(2700,0.,(),5.3,-1)),(76,80,e_star('A01',0,1200,(CY,MG),True)),(80,84,e_boards(('L2','L4'),2900)),(84,86,e_star('A05',1,1300,(MG,VI))),(86,88,e_star('A13',-1,1350,(MG,CY),None,1720)),(88,96,e_final)]
