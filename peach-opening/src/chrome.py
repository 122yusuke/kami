"""Ray-marched chrome PEACH logo, built from the official vector's distance field.
render(rx,ry,dist,cx,cy,light,W,H) -> premultiplied RGB float32 (linear-ish), alpha"""
import numpy as np, cv2
from numba import njit, prange
def load_sdf(path,h=360,pad=90,sig=.8):
    a=255-cv2.imread(path,0); ys,xs=np.where(a>127); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    k=4; w=int(a.shape[1]*h*k/a.shape[0]); a=cv2.resize(a,(w,h*k),interpolation=cv2.INTER_AREA)
    a=cv2.copyMakeBorder(a,pad*k,pad*k,pad*k,pad*k,cv2.BORDER_CONSTANT,value=0); m=(a>127).astype(np.uint8)
    d=cv2.distanceTransform(1-m,cv2.DIST_L2,5)-cv2.distanceTransform(m,cv2.DIST_L2,5)
    d=cv2.resize(d,None,fx=1/k,fy=1/k,interpolation=cv2.INTER_AREA)/k/h      # unit = logo height
    return cv2.GaussianBlur(d,(0,0),sig).astype(np.float32),h
@njit(fastmath=True,cache=True)
def samp(D,s,x,y):
    H,W=D.shape; u=x*s+W*.5-.5; v=y*s+H*.5-.5; ex=0.
    if u<0: ex=-u; u=0.
    elif u>W-1.001: ex=u-W+1.001; u=W-1.001
    ey=0.
    if v<0: ey=-v; v=0.
    elif v>H-1.001: ey=v-H+1.001; v=H-1.001
    i=int(u); j=int(v); a=u-i; b=v-j
    return (D[j,i]*(1-a)+D[j,i+1]*a)*(1-b)+(D[j+1,i]*(1-a)+D[j+1,i+1]*a)*b+(ex+ey)/s*.8
DEPTH=.17; BEV=.055
@njit(fastmath=True,cache=True)
def field(D,s,x,y,z):
    d=samp(D,s,x,y)+BEV; w=abs(z)-DEPTH+BEV              # 45-degree chamfered extrusion
    a=max(d,0.); b=max(w,0.)
    return max(min(max(d,w),0.)+max(a,b), (a+b)*.7071+0.*a)-BEV if (a>0 or b>0) else max(d,w)-BEV
@njit(fastmath=True,cache=True)
def ss(a,b,x):
    t=(x-a)/(b-a); t=0. if t<0 else (1. if t>1 else t); return t*t*(3-2*t)
@njit(fastmath=True,cache=True)
def envmap(x,y,z,L,warm):
    # black studio, long white softboxes, a crimson horizon, a hot-pink kicker that travels with L
    az=np.arctan2(x,-z); r=g=b=.012
    h=np.exp(-((y-.04)*7)**2); c=1-warm; v=.80+.35*np.sin(az*2.3+L*1.2+y*9); r+=h*(.95*warm+v*c); g+=h*(.03*warm+v*.96*c); b+=h*(.10*warm+v*c)
    t=ss(.30,.36,-y)*(1-ss(.62,.72,-y))*(.55+.45*np.cos(az*3+L)); r+=1.5*t; g+=1.45*t; b+=1.5*t
    q=az-L; q=q-2*np.pi*np.floor(q/(2*np.pi)+.5); s=np.exp(-(q*5)**2)*ss(-.7,-.1,-y); r+=2.6*s; g+=2.2*s; b+=2.4*s
    q=az+L*.7-1.2; q=q-2*np.pi*np.floor(q/(2*np.pi)+.5); s=np.exp(-(q*3.2)**2)*ss(-.1,.5,y); r+=1.5*s; g+=.12*s; b+=.55*s
    f=ss(.15,.9,y)*.10; r+=f; b+=f*.4
    return r,g,b
@njit(parallel=False,fastmath=True,cache=True)
def march(D,s,W,H,rx,ry,rz,dist,cx,cy,L,warm,foc,out):
    ca,sa=np.cos(ry),np.sin(ry); cb,sb=np.cos(rx),np.sin(rx); cc,sc=np.cos(rz),np.sin(rz)
    def_r=2.75
    for j in range(H):
        for i in range(W):
            X=(i+.5-W*.5)/H-cx; Y=(j+.5-H*.5)/H-cy; n=1/np.sqrt(X*X+Y*Y+foc*foc)
            dx,dy,dz=X*n,Y*n,foc*n; ox,oy,oz=0.,0.,-dist
            # world -> object : Rz Rx Ry
            def rot(x,y,z):
                x,y=cc*x+sc*y,-sc*x+cc*y; y,z=cb*y+sb*z,-sb*y+cb*z; return ca*x-sa*z,y,sa*x+ca*z
            px,py,pz=rot(ox,oy,oz); vx,vy,vz=rot(dx,dy,dz)
            # slab test against the bounding box
            t0=0.; t1=1e9; hit=True
            for p,v,e in((px,vx,def_r),(py,vy,.62),(pz,vz,DEPTH+.01)):
                if abs(v)<1e-7: v=1e-7
                a=(-e-p)/v; b=(e-p)/v
                if a>b: a,b=b,a
                t0=max(t0,a); t1=min(t1,b)
            if t0>=t1: continue
            t=t0; hit=False
            for k in range(160):
                d=field(D,s,px+vx*t,py+vy*t,pz+vz*t)
                if d<.0012: hit=True; break
                t+=d*.85
                if t>t1: break
            if not hit: continue
            x,y,z=px+vx*t,py+vy*t,pz+vz*t; e=.004
            nx=field(D,s,x+e,y,z)-field(D,s,x-e,y,z); ny=field(D,s,x,y+e,z)-field(D,s,x,y-e,z); nz=field(D,s,x,y,z+e)-field(D,s,x,y,z-e)
            # brushed micro-undulation keeps the flat faces alive
            nx+=.0005*np.sin(9*y+3*x+L); ny+=.0007*np.sin(5*x-2*y+L*1.3)
            m=1/np.sqrt(nx*nx+ny*ny+nz*nz+1e-12); nx*=m; ny*=m; nz*=m
            c=-(vx*nx+vy*ny+vz*nz); c=0. if c<0 else c; k=2*c; r1,r2,r3=vx+k*nx,vy+k*ny,vz+k*nz
            # back to world for the environment lookup
            a,b2,cz=ca*r1+sa*r3,r2,-sa*r1+ca*r3; b2,cz=cb*b2-sb*cz,sb*b2+cb*cz; a,b2=cc*a-sc*b2,sc*a+cc*b2
            r,g,b=envmap(a,b2,cz,L,warm); f=.72+.28*(1-c)**5
            out[j,i,0]=r*f; out[j,i,1]=g*f; out[j,i,2]=b*f; out[j,i,3]=1.
def render(D,s,rx,ry,dist,cx=0.,cy=0.,L=0.,warm=1.,rz=0.,W=1920,H=1080,q=1.5,foc=1.6):
    w,h=int(W*q),int(H*q); o=np.zeros((h,w,4),np.float32); march(D,float(s),w,h,rx,ry,rz,dist,cx,cy,L,warm,foc,o)
    np.minimum(o,2.2,out=o); return cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA)
