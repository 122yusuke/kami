"""Kernels for the third set of openings (G LASER, H WAREHOUSE, I INFERNO): laser sheets in smoke, beams that draw,
a concrete hall lit by tubes, a dancing crowd, burning light. numpy + numba, no GPU."""
from cine import *
FB=np.ascontiguousarray(R.FBM[:,:1920].astype(np.float32)); FB=(FB-FB.min())/(FB.max()-FB.min())
@njit(fastmath=True,cache=True)
def nz(T,x,y):
    """smooth noise, endless: x wraps, y mirrors. one unit = 256 texels"""
    h,w=T.shape; x=x*256; y=y*256; i=np.floor(x); j=np.floor(y); a=x-i; b=y-j; i=int(i)%w; I=(i+1)%w; j=int(j)%(2*h); J=(j+1)%(2*h); j=2*h-1-j if j>=h else j; J=2*h-1-J if J>=h else J
    return (T[j,i]*(1-a)+T[j,I]*a)*(1-b)+(T[J,i]*(1-a)+T[J,I]*a)*b
# ------------------------------------------------------------ laser sheets ("liquid sky") and fans, cut out of drifting smoke
@njit(fastmath=True,cache=True)
def _sheet(o,T,P,t,foc):
    """P rows: source x,y,z | roll, pitch | r,g,b | half angle | beams (0 = closed sheet) | phase | gain | aim to the right.   x right, y down, z away"""
    h,w,_=o.shape
    for k in range(P.shape[0]):
        sx,sy,sz,ro,pi,cr,cg,cb,sp,nb,ph,g,aim=P[k]
        nx,ny,nz_=np.sin(ro)*np.cos(pi),-np.cos(ro)*np.cos(pi),np.sin(pi); ax,ay,az=nz_*nx,nz_*ny,nz_*nz_-1.; m=1/np.sqrt(ax*ax+ay*ay+az*az); ax*=m; ay*=m; az*=m; bx,by,bz=ny*az-nz_*ay,nz_*ax-nx*az,nx*ay-ny*ax; sn=sx*nx+sy*ny+sz*nz_
        for j in range(h):
            Y=(j+.5-h*.5)/h
            for i in range(w):
                X=(i+.5-w*.5)/h; n=1/np.sqrt(X*X+Y*Y+foc*foc); dx,dy,dz=X*n,Y*n,foc*n; dn=dx*nx+dy*ny+dz*nz_
                if abs(dn)<1e-5: dn=1e-5
                q=sn/dn
                if q<=.15 or q>60: continue
                vx,vy,vz=dx*q-sx,dy*q-sy,dz*q-sz; u=vx*ax+vy*ay+vz*az; v=vx*bx+vy*by+vz*bz; r=np.sqrt(u*u+v*v); f=np.arctan2(v,u)-aim; f=f-6.2831853*np.floor(f/6.2831853+.5); e=(sp-abs(f))/.03
                if e<=0: continue
                s=nz(T,v*.10+t*.05+k*.37,u*.10+t*.11); s=nz(T,v*.26+s*.55-t*.03,u*.17+s*.4+t*.16+k*.7); c=ss(.30,.74,s)
                a=min(e,1.)*g/(.55+.16*r)*min(1/abs(dn),7.)*.20*np.exp(-q*.03)
                if nb>0:
                    z=(f/sp*.5+.5)*nb+ph; z=abs(z-np.floor(z)-.5)*2*sp/nb*r; wd=.011+.0016*q; z=z/wd; a*=(np.exp(-z*z)*2.6+np.exp(-z*z*.03)*.10)*(.35+.9*c)
                else: a*=.05+1.25*c*c
                o[j,i,0]+=cr*a; o[j,i,1]+=cg*a; o[j,i,2]+=cb*a
def sheets(P,t,foc=.95,q=None):
    q=q or (.75 if S==1 else .5); w,h=int(PW*q),int(PH*q); o=np.zeros((h,w,3),np.float32); _sheet(o,FB,np.array(P,np.float64).reshape(-1,13),float(t),foc); np.minimum(o,2.,out=o); return np.maximum(cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC),0)
def sheet(x,y,z,roll,pitch,c,sp=1.2,nb=0,ph=0.,g=1.,aim=0.): return (x,y,z,roll,pitch,c[0],c[1],c[2],sp,nb,ph,g,aim)
# ------------------------------------------------------------ a beam that writes: outlines, drawn in order, with the light cone behind them
@functools.lru_cache(64)
def _cont(key):
    m=letters()[1] if key=='logo' else ty(*key[1:]) if key[0]=='ty' else text(*key); q=1400/m.shape[1]; a=cv2.resize(m,None,fx=q,fy=q,interpolation=cv2.INTER_AREA if q<1 else cv2.INTER_CUBIC); a=cv2.copyMakeBorder(a,8,8,8,8,cv2.BORDER_CONSTANT,value=0); c,_=cv2.findContours((a>.5).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); o=[]
    for p in sorted(c,key=lambda p:p[:,0,0].min()):
        p=p[:,0].astype(np.float32)-8
        if len(p)<24: continue
        k=5; e=np.pad(p,((k,k),(0,0)),mode='wrap'); s=np.stack([np.convolve(e[:,i],np.ones(2*k+1)/(2*k+1),'valid') for i in(0,1)],1); o.append(np.vstack([s,s[:1]])/1400)
    return o,m.shape[0]/m.shape[1]
def trace(key,x,y,w,k=1.,col=(1,1,1),th=1.6,rot=0.):
    """light drawing of a word or 'logo', centred on x,y, w wide (virtual px). k 0..1 draws it"""
    c,r=_cont(key); o=np.zeros((PH,PW),np.float32); ca,sa=np.cos(rot),np.sin(rot); tips=[]
    for p in c:
        n=max(int(len(p)*min(k,1.)),2); q=(p[:n]-[.5,r/2])*w; q=np.stack([q[:,0]*ca-q[:,1]*sa+x,q[:,0]*sa+q[:,1]*ca+y],1)*S; cv2.polylines(o,[np.round(q*16).astype(np.int32)],False,1.,max(int(round(th*S)),1),cv2.LINE_AA,4); tips.append(q[-1])
    if k<1:
        for q in tips: cv2.circle(o,(int(q[0]*16),int(q[1]*16)),int(5*S*16),1.,-1,cv2.LINE_AA,4)
    return o
def cone(l,sx,sy,out=1.,back=.5,t=0.):
    """the haze lit between the projector (sx,sy virtual px) and a drawing, and on past it"""
    w,h=960,540; a=cv2.resize(l,(w,h),interpolation=cv2.INTER_AREA)*1.6; x,y=sx*w/W,sy*h/H; o=np.zeros_like(a)
    for g,st,sg in((out,1.010,1),(back,1/1.012,-1)):
        if g<=0: continue
        c=a.copy()
        for i in range(6): z=st**(2**i); c=(c+cv2.warpAffine(c,np.float32([[z,0,x*(1-z)],[0,z,y*(1-z)]]),(w,h))*.93)*(.62 if i<5 else 1.)
        o+=c*g
    return cv2.resize(cv2.GaussianBlur(o,(0,0),.8),(PW,PH),interpolation=cv2.INTER_CUBIC)[...,None]*(.45+.75*haze(t,1.,40))
def laser(im,l,col,g=1.,c=None,cg=.5):
    """add a drawing to the picture: white-hot core, coloured halo"""
    col=np.asarray(col,np.float32); im=im+(l[...,None]*(col*.45+.62)+(soft(l,5)*1.5+soft(l,22)*1.6)[...,None]*col)*g
    return im if c is None else im+c*col*cg
# ------------------------------------------------------------ the floor: heads and raised hands
@functools.lru_cache(4)
def _crowd(seed):
    w,h=2600,520; r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); x=-20
    while x<w+20:
        s=r.uniform(.85,1.15); y=330+r.uniform(-34,26); hr=30*s; p=lambda a,b:(int((x+a*s)*8),int((y+b*s)*8))
        cv2.ellipse(o,p(0,0),(int(hr*.80*8),int(hr*8)),0,0,360,1.,-1,cv2.LINE_AA,3); cv2.ellipse(o,p(0,108),(int(66*s*8),int(74*s*8)),0,0,360,1.,-1,cv2.LINE_AA,3); cv2.line(o,p(0,20),p(0,60),1.,int(26*s),cv2.LINE_AA,3)
        if r.random()<.42:
            for sd in((-1,1) if r.random()<.35 else (r.choice([-1,1]),)):
                a=sd*r.uniform(28,52); e=p(sd*62+a*.3,-10-r.uniform(0,30)); hx,hy=sd*62+a*.2+r.uniform(-26,10)*sd,-130-r.uniform(0,70); cv2.line(o,p(sd*50,70),e,1.,int(24*s),cv2.LINE_AA,3); cv2.line(o,e,p(hx,hy),1.,int(19*s),cv2.LINE_AA,3); cv2.ellipse(o,p(hx,hy-8),(int(11*s*8),int(17*s*8)),sd*10,0,360,1.,-1,cv2.LINE_AA,3)
                for f in range(4): cv2.line(o,p(hx+(f-1.5)*6,hy-14),p(hx+(f-1.5)*(8 if r.random()<.6 else 5),hy-36+abs(f-1.5)*4),1.,int(5*s),cv2.LINE_AA,3)
        x+=r.uniform(62,96)*s
    return cv2.GaussianBlur(o,(0,0),1.1)
def crowd(im,b,col,y=0.,g=1.,rows=((.55,150,.35),(.80,70,.6),(1.25,-70,1.)),drift=6.):
    """three rows, jumping on the beat, black against the light with a thin rim. y>0 lowers them"""
    im=im.copy()
    for i,(s,up,k) in enumerate(rows):
        m=_crowd(5+i); j=26*s*abs(np.sin(np.pi*(b+.08*i)))**.7; x=-(300*i+90+b*drift*(i+1))%600; M=np.float32([[s*S,0,-x*s*S-60*S],[0,s*S,(H-up-340*s-j+y)*S+100*s*S]]); a=cv2.warpAffine(m,M,(PW,PH),flags=cv2.INTER_AREA if s*S<.7 else cv2.INTER_LINEAR); 
        yb=int(min(max((H-up-340*s-j+y+100*s+430*s)*S,0),PH)); a[yb:]=1.; e=np.clip(a-cv2.warpAffine(cv2.GaussianBlur(a,(0,0),2.2*S),np.float32([[1,0,0],[0,1,5*s*S]]),(PW,PH),borderMode=cv2.BORDER_REPLICATE),0,1)
        im=im*(1-a[...,None]*(.90+.08*i))+(e*g*(1.1-.3*i))[...,None]*np.asarray(col,np.float32)
    return im
def photo_(k,cx,cy,z,u=0.,sat=1.1,con=1.14):
    """tour photograph, full frame"""
    s=still(k); sh,sw=s.shape[:2]; q=max(PW/sw,PH/sh)*(z+.06*u); return full(cv2.warpAffine(s,np.float32([[q,0,PW/2-np.clip(cx*sw,PW/2/q,sw-PW/2/q)*q],[0,q,PH/2-np.clip(cy*sh,PH/2/q,sh-PH/2/q)*q]]),(PW,PH),flags=cv2.INTER_CUBIC),sat,con)
def capt(im,s,x,y,k,sz=34,tr=.36,wt=700,col=WHITE): stamp(im,text(s,sz,wt,125,tr),x,y,col,k)
# ------------------------------------------------------------ the hall: concrete, columns, tubes. metres; x right, y up, z ahead
HX,HY,CX,CS,CP=8.,6.4,5.2,.42,7.
@njit(fastmath=True,cache=True)
def _rs(ox,oy,oz,dx,dy,dz,A):
    """ray against tube: squared distance, distance along the ray"""
    ex,ey,ez=A[3]-A[0],A[4]-A[1],A[5]-A[2]; wx,wy,wz=ox-A[0],oy-A[1],oz-A[2]; b=dx*ex+dy*ey+dz*ez; c=ex*ex+ey*ey+ez*ez; d=dx*wx+dy*wy+dz*wz; e=ex*wx+ey*wy+ez*wz; m=c-b*b
    s=(e-b*d)/m if m>1e-6 else 0.; s=min(max(s,0.),1.); t=max(b*s-d,0.); x,y,z=wx+dx*t-ex*s,wy+dy*t-ey*s,wz+dz*t-ez*s; return x*x+y*y+z*z,t
@njit(fastmath=True,cache=True)
def _hall(o,T,B,p,M,foc,fog,amb):
    h,w,_=o.shape; n=B.shape[0]
    for j in range(h):
        for i in range(w):
            X=(i+.5-w*.5)/h; Y=-(j+.5-h*.5)/h; q=1/np.sqrt(X*X+Y*Y+foc*foc); a,b,c=X*q,Y*q,foc*q; dx=M[0,0]*a+M[1,0]*b+M[2,0]*c; dy=M[0,1]*a+M[1,1]*b+M[2,1]*c; dz=M[0,2]*a+M[1,2]*b+M[2,2]*c
            if abs(dx)<1e-6: dx=1e-6
            if abs(dy)<1e-6: dy=1e-6
            if abs(dz)<1e-6: dz=1e-6
            tf=-p[1]/dy if dy<0 else (HY-p[1])/dy; tw=((HX if dx>0 else -HX)-p[0])/dx; hit=min(tf,tw); nx=ny=nz_=0.; kind=0
            if tf<tw: ny=1. if dy<0 else -1.; kind=0 if dy<0 else 1
            else: nx=-1. if dx>0 else 1.; kind=2
            k0=int(np.floor(p[2]/CP)); sd=1. if dz>0 else -1.
            for s in(-1.,1.):
                for k in range(11):
                    zc=(k0+sd*k)*CP; a0,a1=(s*CX-CS-p[0])/dx,(s*CX+CS-p[0])/dx; c0,c1=(zc-CS-p[2])/dz,(zc+CS-p[2])/dz
                    if a0>a1: a0,a1=a1,a0
                    if c0>c1: c0,c1=c1,c0
                    u0=max(a0,c0)
                    if u0>.05 and u0<min(a1,c1):
                        if u0<hit:
                            hit=u0; kind=3; ny=0.; nx=nz_=0.
                            if a0>c0: nx=-1. if dx>0 else 1.
                            else: nz_=-1. if dz>0 else 1.
                        break
            hit=min(hit,90.); x,y,z=p[0]+dx*hit,p[1]+dy*hit,p[2]+dz*hit
            if kind<2: u,v=x,z
            elif kind==2: u,v=z,y
            else: u,v=x+z,y
            g=nz(T,u*.13+kind*.3,v*.13); g2=nz(T,u*.9,v*.9+kind*.41); al=.20+.30*g+.16*(g2-.5); f=u/2.4; f=abs(f-np.floor(f)-.5); f2=v/2.4; f2=abs(f2-np.floor(f2)-.5); se=.008*(1+hit*.12)
            if kind and (f>.5-se or f2>.5-se): al*=.55
            r=al*amb; gg=al*amb; bb=al*amb*1.12; wet=0.
            if kind==0: wet=ss(.38,.62,nz(T,u*.07+.2,v*.07)); al*=1-.55*wet
            fr=fg=fb=0.
            for k in range(n):
                A=B[k]
                if max(A[6],A[7],A[8])<.004: continue
                ex,ey,ez=A[3]-A[0],A[4]-A[1],A[5]-A[2]; s=((x-A[0])*ex+(y-A[1])*ey+(z-A[2])*ez)/(ex*ex+ey*ey+ez*ez); s=min(max(s,0.),1.); lx,ly,lz=A[0]+ex*s-x,A[1]+ey*s-y,A[2]+ez*s-z; d2=lx*lx+ly*ly+lz*lz; e=max(lx*nx+ly*ny+lz*nz_,0.)/np.sqrt(d2+.02)*.75+.25; e*=al*2.3/(d2+.45); r+=e*A[6]; gg+=e*A[7]; bb+=e*A[8]
                d2,t=_rs(p[0],p[1],p[2],dx,dy,dz,A)
                if t<hit+.10:
                    wd=.030+.0011*t; e=fog/(d2+.05+.004*t)*np.exp(-t*.030)+(3.2 if d2<wd*wd else 3.2*np.exp(-(np.sqrt(d2)-wd)/(.35*wd)) if d2<wd*wd*16 else 0.); fr+=e*A[6]; fg+=e*A[7]; fb+=e*A[8]
                if kind==0:                                      # wet floor
                    rn=(g2-.5)*.05*(1.3-wet); d2,t=_rs(x,0.,z,dx+rn,-dy+rn*.5,dz,A); w1=.05+.05*t+.25*(1-wet); e=(.10+.75*(1-abs(dy))**4)*(.30+.70*wet)*(.030/(d2+w1*w1*.6)*.55+.10/(d2+.6)); r+=e*A[6]; gg+=e*A[7]; bb+=e*A[8]
            f=np.exp(-hit*.028); o[j,i,0]=r*f+fr; o[j,i,1]=gg*f+fg; o[j,i,2]=bb*f+fb
class Eye:
    """camera: position, yaw, pitch, roll"""
    def __init__(s,p,yaw=0.,pitch=0.,roll=0.,f=.95): s.p=np.array(p,float); a,b,c,d=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch); z=np.array([b*c,d,a*c]); x=np.array([a,0,-b]); y=np.cross(z,x); q,r=np.cos(roll),np.sin(roll); s.M=np.array([q*x+r*y,q*y-r*x,z]); s.f=f
    def pr(s,P): d=(np.atleast_2d(np.asarray(P,float))-s.p)@s.M.T; z=np.maximum(d[...,2],.01); return np.stack([W/2+d[...,0]/z*s.f*H,H/2-d[...,1]/z*s.f*H],-1),d[...,2]
def hall(cam,B,fog=.030,amb=.010,q=None):
    q=q or (.70 if S==1 else .5); w,h=int(PW*q),int(PH*q); o=np.empty((h,w,3),np.float32); _hall(o,FB,np.array(B,np.float64).reshape(-1,9),cam.p,cam.M,cam.f,fog,amb); np.minimum(o,2.2,out=o); return np.maximum(cv2.resize(o,(PW,PH),interpolation=cv2.INTER_CUBIC),0)
def panel(im,cam,tex,cx,cy,z,w,h,g=1.,add=False,refl=.30):
    """an upright screen in the hall and its mirror image in the wet floor. tex RGB"""
    for mir in(1,0):
        if mir and refl<=0: continue
        y0,y1=(cy+h/2,cy-h/2); 
        if mir: y0,y1=-y0,-y1
        p,d=cam.pr([(cx-w/2,y0,z),(cx+w/2,y0,z),(cx+w/2,y1,z),(cx-w/2,y1,z)])
        if d.min()<.25: continue
        t=tex; th,tw=t.shape[:2]; k=(p[1,0]-p[0,0])*S/tw
        if k<.6: t=cv2.resize(t,None,fx=max(k*1.5,.05),fy=max(k*1.5,.05),interpolation=cv2.INTER_AREA); th,tw=t.shape[:2]
        o=cv2.warpPerspective(np.dstack([t,np.ones(t.shape[:2],np.float32)]).astype(np.float32),cv2.getPerspectiveTransform(np.float32([[0,0],[tw,0],[tw,th],[0,th]]),np.float32(p*S)),(PW,PH),flags=cv2.INTER_LINEAR)
        if mir: o=cv2.GaussianBlur(o,(0,0),sigmaX=5*S,sigmaY=16*S)*(refl*g); a=o[...,3:]; im=im+o[...,:3]*(.6+.8*haze(0,1.,1)); continue
        im=im+o[...,:3]*g if add else im*(1-o[...,3:])+o[...,:3]*g
    return im
