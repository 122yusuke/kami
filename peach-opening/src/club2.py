"""Kernels for the fourth set (J MIRROR, K PULSE, L COLOR BOMB): a mirrored logo, a dance floor full of moving light,
particle clouds that take any shape, coloured powder. numpy + numba, no GPU."""
from club import *
@njit(fastmath=True,cache=True)
def h3(a,b,c): x=np.sin(a*127.1+b*311.7+c*74.7)*43758.5453; return x-np.floor(x)
# ------------------------------------------------------------ the logo as a solid. mode 0: skin of small mirrors, 1: matte body splashed with paint
@njit(fastmath=True,cache=True)
def _solid(D,s,W_,H_,rx,ry,dist,cx,cy,t,foc,mode,C,T,beat,out):
    ca,sa,cb,sb=np.cos(ry),np.sin(ry),np.cos(rx),np.sin(rx); py0,pz0=-sb*dist,-cb*dist; ox,oy,oz=-sa*pz0,py0,ca*pz0
    for j in range(H_):
        for i in range(W_):
            X=(i+.5-W_*.5)/H_-cx; Y=(j+.5-H_*.5)/H_-cy; n=1/np.sqrt(X*X+Y*Y+foc*foc); a,b,c=X*n,Y*n,foc*n; y,z=cb*b+sb*c,-sb*b+cb*c; vx,vy,vz=ca*a-sa*z,y,sa*a+ca*z; t0,t1=0.,1e9
            for p,v,e in((ox,vx,2.75),(oy,vy,.62),(oz,vz,DEPTH+.03)):
                if abs(v)<1e-7: v=1e-7
                q=(-e-p)/v; w=(e-p)/v
                if q>w: q,w=w,q
                t0=max(t0,q); t1=min(t1,w)
            if t0>=t1: continue
            u=t0; hit=False
            for k in range(130):
                d=field(D,s,ox+vx*u,oy+vy*u,oz+vz*u)
                if d<.0014: hit=True; break
                u+=d*.80
                if u>t1: break
            if not hit: continue
            x,y,z=ox+vx*u,oy+vy*u,oz+vz*u; e=.006; nx=field(D,s,x+e,y,z)-field(D,s,x-e,y,z); ny=field(D,s,x,y+e,z)-field(D,s,x,y-e,z); nz_=field(D,s,x,y,z+e)-field(D,s,x,y,z-e); m=1/np.sqrt(nx*nx+ny*ny+nz_*nz_+1e-12); nx*=m; ny*=m; nz_*=m
            r=g=b=0.
            if mode==0:
                if abs(nz_)>.6: p,q,f=x,y,1.
                elif abs(nx)>abs(ny): p,q,f=z,y,2.
                else: p,q,f=x,z,3.
                p=p/.088+.5; q=q/.088; I,J=np.floor(p),np.floor(q); fp,fq=abs(p-I-.5),abs(q-J-.5); h1,h2,hh=h3(I,J,f),h3(I,J,f+7),h3(I,J,f+13); nx+=.20*(h1-.5); ny+=.20*(h2-.5); nz_+=.10*(hh-.5); m=1/np.sqrt(nx*nx+ny*ny+nz_*nz_); nx*=m; ny*=m; nz_*=m
                k2=-2*(vx*nx+vy*ny+vz*nz_); a,b_,c=vx+k2*nx,vy+k2*ny,vz+k2*nz_; a,c=ca*a+sa*c,-sa*a+ca*c
                v=.055+.16*hh+.22*ss(-.3,.7,-b_); r=v*C[0,0]; g=v*C[0,1]; b=v*C[0,2]
                for k in range(8):                              # spotlights circling the room
                    an=k*.785+t*.33*(1 if k%2 else -1); el=-.55+.35*np.sin(k*2.1+t*.2); lx,ly,lz=np.sin(an)*.86,el,-np.cos(an)*.86; m=1/np.sqrt(lx*lx+ly*ly+lz*lz); e=max((a*lx+b_*ly+c*lz)*m,0.); e=e**26*2.3+e**6*.20; q=k%3; r+=e*C[q,0]; g+=e*C[q,1]; b+=e*C[q,2]
                tw=(.5+.5*np.sin(t*2.4+h1*51.))**22*(2.2+1.6*beat); r+=tw; g+=tw*.95; b+=tw*.92; e=1-.80*ss(.425,.465,max(fp,fq)); r*=e; g*=e; b*=e
            else:
                n1=nz(T,x*.35+.2,y*.35+z*.3); n2=nz(T,x*.9+.7,y*.9+z*.5); base=.86; w1=ss(.50,.53,n1*.7+n2*.3); k=int(np.floor((x+2.75)/1.1+n2*.9))%5; pr=(1-w1)*base+w1*C[k,0]; pg=(1-w1)*base+w1*C[k,1]; pb=(1-w1)*base+w1*C[k,2]
                X1,Z1=ca*nx+sa*nz_,-sa*nx+ca*nz_
                for lx,ly,lz,q in((-.86,-.25,-.45,0),(.86,-.25,-.45,3),(0.,-.95,-.3,1),(0.,.2,-.98,4)): e=max(X1*lx+ny*ly+Z1*lz,0.)*(1.05+.35*beat); L=.42 if q!=4 else .75; r+=e*(C[q,0]*(1-L)+L); g+=e*(C[q,1]*(1-L)+L); b+=e*(C[q,2]*(1-L)+L)
                r=pr*(r*.62+.10)+w1*C[k,0]*.42; g=pg*(g*.62+.10)+w1*C[k,1]*.42; b=pb*(b*.62+.12)+w1*C[k,2]*.42
            out[j,i,0]=r; out[j,i,1]=g; out[j,i,2]=b; out[j,i,3]=1.
def solid(rx=0.,ry=0.,dist=4.6,cy=0.,t=0.,mode=0,C=None,beat=0.,foc=1.6,cx=None):
    q=1.5 if S==1 else .85; w,h=int(PW*q),int(PH*q); o=np.zeros((h,w,4),np.float32); _solid(R.SDF,float(R.SS),w,h,rx,ry,dist,-.12*np.sin(ry) if cx is None else cx,cy,t,foc,mode,np.asarray(C,np.float64),FB,beat,o); np.minimum(o,2.4,out=o); o=cv2.resize(o,(PW,PH),interpolation=cv2.INTER_AREA if q>1 else cv2.INTER_CUBIC); return np.maximum(o[...,:3],0),np.clip(o[...,3:],0,1)
# ------------------------------------------------------------ the dance floor: velvet walls, lit tiles, hundreds of circling light spots
@njit(fastmath=True,cache=True)
def _spot(x,y,z,t,C,sh):
    """light thrown to a point by an unseen mirror ball hanging at the origin"""
    d2=x*x+y*y+z*z; d=np.sqrt(d2); la=np.arcsin(min(max(y/d,-1.),1.)); n=17.; v=la/3.14159*n; J=np.floor(v); m=np.floor(2*n*np.cos((J+.5)/n*3.14159)*.78)+1; an=np.arctan2(x,z)+t*(.22 if int(J)%2 else .19); u=(an/6.28318)*m; I=np.floor(u); q=h3(I%m,J,3.)
    if q<.20: return 0.,0.,0.
    a=np.sqrt((u-I-.5)**2*1.3+(v-J-.5)**2); e=(1-ss(.27-sh,.27+sh,a))*60./(d2+40.)*(.6+.8*h3(I,J,9.)); k=int(q*97)%3; return e*C[k,0],e*C[k,1],e*C[k,2]
@njit(fastmath=True,cache=True)
def _room(o,p,M,foc,t,beat,B,C,g,vol,fl,ZB):
    h,w,_=o.shape; bx,by,bz=0.,8.2,ZB-8.
    for j in range(h):
        for i in range(w):
            X=(i+.5-w*.5)/h; Y=-(j+.5-h*.5)/h; q=1/np.sqrt(X*X+Y*Y+foc*foc); a,b,c=X*q,Y*q,foc*q; dx=M[0,0]*a+M[1,0]*b+M[2,0]*c; dy=M[0,1]*a+M[1,1]*b+M[2,1]*c; dz=M[0,2]*a+M[1,2]*b+M[2,2]*c; ox,oy,oz=p[0],p[1],p[2]; A=1.; r=gg=bb=0.; h0=0.
            for bn in range(2):
                dx=dx if abs(dx)>1e-6 else 1e-6; dy=dy if abs(dy)>1e-6 else 1e-6; dz=dz if abs(dz)>1e-6 else 1e-6
                t1=((11. if dx>0 else -11.)-ox)/dx; t2=((9.2 if dy>0 else 0.)-oy)/dy; t3=((ZB if dz>0 else ZB-60.)-oz)/dz; u=min(t1,t2,t3); x,y,z=ox+dx*u,oy+dy*u,oz+dz*u
                if bn==0: h0=u
                s1,s2,s3=_spot(x-bx,y-by,z-bz,t,C,.05); fg=np.exp(-u*.022)
                if u==t2 and dy<0:                              # floor of light
                    I,J=np.floor(x/1.5),np.floor(z/1.5); e=1-ss(.44,.475,max(abs(x/1.5-I-.5),abs(z/1.5-J-.5))); q=h3(I,J,np.floor(B)*3.+1.); k=int(q*89)%3; v=fl*e*((.09+.95*np.exp(-(B-np.floor(B))*2.6)) if q>.62 else .05); al=.55; r+=A*fg*(s1*al+v*C[k,0]); gg+=A*fg*(s2*al+v*C[k,1]); bb+=A*fg*(s3*al+v*C[k,2])
                    if bn: break
                    A*=(.20+.60*(1-abs(dy))**4)*(.55+.45*e); ox,oy,oz=x,.002,z; dy=-dy
                else:
                    f=x if u==t3 else z; k=.5+.5*np.sin(f*3.1+.8*np.sin(f*.9)); al=(.30+.70*k) if u!=t2 else .35; v=.020*k+.05*np.exp(-y*.55)*k; e=0. if u==t2 else ss(9.,6.,y); s1*=e; s2*=e; s3*=e; r+=A*fg*(s1*al*.95+v*C[0,0]*1.2); gg+=A*fg*(s2*al*.80+v*C[0,1]*.8); bb+=A*fg*(s3*al*.92+v*C[0,2]*1.1); break
            if vol>0:                                          # the same rays, hanging in the smoke
                jt=h3(i,j,1.)
                for k in range(11):
                    u=(k+jt)/11*min(h0,24.); s1,s2,s3=_spot(p[0]+(a*M[0,0]+b*M[1,0]+c*M[2,0])*u-bx,p[1]+(a*M[0,1]+b*M[1,1]+c*M[2,1])*u-by,p[2]+(a*M[0,2]+b*M[1,2]+c*M[2,2])*u-bz,t,C,.10); r+=vol*s1; gg+=vol*s2; bb+=vol*s3
            o[j,i,0]=r*g; o[j,i,1]=gg*g; o[j,i,2]=bb*g
def room(cam,b,t,C,g=1.,vol=.05,fl=1.,ZB=0.,q=None):
    q=q or (.75 if S==1 else .5); w,h=int(PW*q),int(PH*q); o=np.zeros((h,w,3),np.float32); _room(o,cam.p,cam.M,cam.f,float(t),punch(b,4),float(b),np.asarray(C,np.float64),g,vol,fl,ZB); np.minimum(o,2.,out=o); return np.maximum(cv2.resize(cv2.GaussianBlur(o,(0,0),.7),(PW,PH),interpolation=cv2.INTER_CUBIC),0)
# ------------------------------------------------------------ particles
@njit(fastmath=True,cache=True)
def _splat(o,x,y,z,r,g,b,s,foc,foe):
    """points in camera space, added as soft dots; near and far ones open up"""
    h,w,_=o.shape
    for k in range(len(x)):
        if z[k]<.15: continue
        i=x[k]/z[k]*foc*h+w*.5; j=y[k]/z[k]*foc*h+h*.5
        if not(-30<i<w+30 and -30<j<h+30): continue
        q=s*h/1080./z[k]; c=abs(1/z[k]-1/foe)*h*.0105*s; R_=np.sqrt(q*q+c*c); 
        if R_<.75: e=max((R_/.75)**2,.10); R_=.75
        else: e=1.
        if R_>16: R_=16.
        e*=min(1.,(1.25/max(R_,1.25))**1.55); n=int(R_*2+1); i0,j0=int(np.floor(i)),int(np.floor(j)); v=1/(R_*R_)
        for J in range(max(j0-n,0),min(j0+n+2,h)):
            dy=J+.5-j
            for I in range(max(i0-n,0),min(i0+n+2,w)):
                dx=I+.5-i; f=(dx*dx+dy*dy)*v
                if f<4: f=np.exp(-f*1.4)*e; o[J,I,0]+=r[k]*f; o[J,I,1]+=g[k]*f; o[J,I,2]+=b[k]*f
def splat(P,C,cam,s=5.,foe=6.,g=1.):
    d=(P-cam.p.astype(np.float32))@cam.M.T.astype(np.float32); o=np.zeros((PH,PW,3),np.float32); C=(C*g).astype(np.float32); _splat(o,d[:,0],-d[:,1],d[:,2],C[:,0],C[:,1],C[:,2],float(s),cam.f,float(foe)); return o
NP=190000; _r=np.random.default_rng(77); U=_r.random((NP,6)).astype(np.float32); GN=_r.standard_normal((NP,3)).astype(np.float32)
@functools.lru_cache(12)
def shape(key,w=6.4,edge=.55,depth=.42):
    """points filling a word (or 'logo'), denser on the outline, spread through its thickness. centred on the origin"""
    m=letters()[1] if key=='logo' else text(key,300,900,125,-.02); q=1400/m.shape[1]; a=(cv2.resize(m,None,fx=q,fy=q,interpolation=cv2.INTER_AREA)>.5).astype(np.uint8); a=cv2.copyMakeBorder(a,3,3,3,3,cv2.BORDER_CONSTANT); e=a-cv2.erode(a,np.ones((5,5),np.uint8)); r=np.random.default_rng(3); n1=int(NP*edge); y1,x1=np.where(e>0); y2,x2=np.where(a>0); i=r.integers(0,len(y1),n1); j=r.integers(0,len(y2),NP-n1); y=np.r_[y1[i],y2[j]]+r.random(NP); x=np.r_[x1[i],x2[j]]+r.random(NP); z=np.r_[(r.random(n1)-.5)*depth,-depth/2*np.ones(NP-n1)]; P=np.stack([(x/1406-.5)*w,-(y-len(a)/2)/1406*w,z],1).astype(np.float32); return P[r.permutation(NP)]
def flow(P,t,f=.55):
    """a slow swirling wind, the same for every point that stands in the same place"""
    x,y,z=P[:,0]*f,P[:,1]*f,P[:,2]*f; return np.stack([np.sin(y*2.1+t)+np.cos(z*1.7-t*.8)+.5*np.sin(y*4.7+z*3-t*1.3),np.sin(z*2.3+t*.9)+np.cos(x*1.9-t)+.5*np.sin(x*5.1+z*2+t*1.1),np.sin(x*2.2-t*.7)+np.cos(y*1.6+t*1.1)+.5*np.sin(x*4.3-y*3+t)],1).astype(np.float32)*.5
def sea(b,t,n=(620,300),W_=34.,Z=(0.,40.),amp=1.,dz=0.):
    """a floor of points: long swells, and a front that runs away from the camera on every beat"""
    x,z=np.meshgrid(np.linspace(-W_/2,W_/2,n[0],dtype=np.float32),np.linspace(Z[0],Z[1],n[1],dtype=np.float32)); zz=z+dz; y=amp*(.42*np.sin(x*.42+t*.9+.6*np.sin(zz*.21))+.34*np.sin(zz*.55-t*1.3+.5*np.sin(x*.3))+.12*np.sin(x*1.3+zz*.9+t*2)); q=z-((b%1)*26.); f=np.exp(-(q/1.5)**2)*(1-.75*(b%1)); y=y+f*1.15*amp; return np.stack([x,y,z],-1).reshape(-1,3).astype(np.float32),y.ravel(),f.ravel()
# ------------------------------------------------------------ powder
@functools.lru_cache(4)
def sim(k): return np.load(f'{WORK}/fire/{k}.npy',mmap_mode='r')
def powder(k,f,g=1.,x=0.,y=0.,s=1.,flip=False,glow_=.55,dens=1.5):
    """one frame of the powder simulation, lit from above left like a solid cloud. returns colour, alpha"""
    d=sim(k); n=len(d); f=f%(2*n-2); f=2*n-2-f if f>n-1 else f; i=int(f); q=f-i; a=d[i].astype(np.float32); a=(a*(1-q)+d[min(i+1,n-1)].astype(np.float32)*q)/255. if q>.01 else a/255.; a=a[:,::-1].copy() if flip else a
    if k=='jets': a=a*np.clip(np.arange(len(a))/110,0,1)[:,None,None].astype(np.float32)**1.3            # no hard upper edge when the wall is moved down
    al=a[...,3]; c=a[...,:3]/np.maximum(al,.02)[...,None]; w=cv2.GaussianBlur(al,(0,0),1.2); w2=cv2.GaussianBlur(al,(0,0),5); e=np.clip((cv2.Sobel(w,cv2.CV_32F,0,1,ksize=3)*.8+cv2.Sobel(w,cv2.CV_32F,1,0,ksize=3)*.5)*2.2+(cv2.Sobel(w2,cv2.CV_32F,0,1,ksize=3))*3.,-1,1); L=(.62+.42*e+.18*(w-w2)*4)[...,None]; A=np.clip(al*dens,0,1)[...,None]; c=np.clip(c*L+np.clip(L-.85,0,1)*.5,0,1.6)*A; M=PW/640*s; M=np.float32([[M,0,PW/2-320*M+x*S],[0,M,PH/2-180*M+y*S]]); o=cv2.warpAffine(np.dstack([c,A]),M,(PW,PH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT); fine=(cv2.resize(FBM[:540,int(f*2)%900:int(f*2)%900+960],(PW,PH))[...,None]-.5)*.35; o=np.clip(o*(1+fine*o[...,3:]*(1-o[...,3:])*4),0,1.5); return o[...,:3]*g*(1+glow_*.3),np.clip(o[...,3:]*min(g,1.),0,1)
