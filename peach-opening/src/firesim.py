"""Fire for I INFERNO: a small 2D fluid solver (vorticity confinement, exact pressure solve), run once and kept as frames.
python3 firesim.py WORK      -> WORK/fire/{wall,logo,burst}.npy (temperature) and {letters,bomb,jets}.npy (coloured powder for L), 640x360, 60 fps"""
import sys,os
import numpy as np, cv2
from scipy.fft import dctn,idctn
W,HH=640,360; H=500                                   # the top 140 rows are spare air, cut off afterwards
X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
LAM=(2*np.cos(np.pi*np.arange(W)/W)-2)[None]+(2*np.cos(np.pi*np.arange(H)/H)-2)[:,None]; LAM[0,0]=1; LAM=LAM.astype(np.float32); O=H-HH
AIR=np.clip(Y/60,0,1)**.5
def adv(f,x,y): return cv2.remap(f,x,y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def dxy(f): return cv2.filter2D(f,-1,np.float32([[-.5,0,.5]]),borderType=cv2.BORDER_REPLICATE),cv2.filter2D(f,-1,np.float32([[-.5],[0],[.5]]),borderType=cv2.BORDER_REPLICATE)
def noise(r,s): return cv2.resize(r.standard_normal((H//s+4,W//s+4)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
G=lambda f,s: cv2.GaussianBlur(f,(0,0),s)
def run(n,warm,src,buoy=.30,cool=.012,eps=.42,init=None,seed=0,turb=.10,grow=0.,sm=0.):
    r=np.random.default_rng(seed); u=np.zeros((H,W),np.float32); v=u.copy(); T=u.copy(); out=np.empty((n,HH,W),np.uint8); N=[noise(r,26)+.5*noise(r,11) for _ in range(8)]; J=[noise(r,48) for _ in range(16)]
    if init: T,u,v=init(r)
    for k in range(-warm,n):
        a=k*.24; i=int(np.floor(a)); f=a-i; nn=N[i%8]*(1-f)+N[(i+1)%8]*f; a=k*.09; i=int(np.floor(a)); f=a-i; T=np.maximum(T,src(k,nn)); v-=buoy*T; u+=turb*(J[i%8]*(1-f)+J[(i+1)%8]*f)*np.minimum(T*2,1); v+=turb*(J[8+i%8]*(1-f)+J[8+(i+1)%8]*f)*np.minimum(T*2,1)
        w=G(dxy(v)[0]-dxy(u)[1],1.); gx,gy=dxy(G(np.abs(w),1.4)); m=1/np.sqrt(gx*gx+gy*gy+1e-4); u+=eps*gy*m*w; v-=eps*gx*m*w
        d=dxy(u)[0]+dxy(v)[1]-(grow*T if np.isscalar(grow) else grow[max(k,0)]*T); d-=d.mean(); p=idctn(dctn(d,type=2)/LAM,type=2).astype(np.float32); gx,gy=dxy(p); u=G(u-gx,.55)*AIR; v=G(v-gy,.55)*AIR
        x,y=X-u*.5,Y-v*.5; x,y=X-cv2.remap(u,x,y,1,borderMode=1),Y-cv2.remap(v,x,y,1,borderMode=1); T0=T; u,v,T=adv(u,x,y)*.990,adv(v,x,y)*.990,adv(T,x,y); lo,hi=cv2.erode(T0,np.ones((3,3))),cv2.dilate(T0,np.ones((3,3))); T=np.clip(T,cv2.remap(lo,x,y,0,borderMode=1),cv2.remap(hi,x,y,0,borderMode=1)); T=np.clip(T-cool*(.35+.65*T*T),0,1.25)*(AIR>.3)
        if sm: T=G(T,sm)
        if k>=0: out[k]=np.clip(T[O:]*200,0,255)
    return out
PAL=np.float32([[1.,.06,.52],[1.,.42,.02],[.62,1.,.05],[.02,.80,1.],[.46,.10,1.]])                # blacklight pigments
def dye(n,warm,src,grow,buoy=.02,fade=.990,eps=.20,seed=0,turb=.15,sm=.35):
    """coloured powder: density and its colour (premultiplied) travel together. src(k,noise,r) -> density, colour, pressure, u, v"""
    r=np.random.default_rng(seed); u=np.zeros((H,W),np.float32); v=u.copy(); D=np.zeros((H,W,4),np.float32); out=np.empty((n,HH,W,4),np.uint8); N=[noise(r,16)+.5*noise(r,7) for _ in range(8)]; J=[noise(r,40) for _ in range(16)]
    for k in range(-warm,n):
        a=k*.2; i=int(np.floor(a)); f=a-i; nn=N[i%8]*(1-f)+N[(i+1)%8]*f; a=k*.08; i=int(np.floor(a)); f=a-i; d,c,p0,du,dv=src(k,nn); q=np.clip(d,0,1)[...,None]; new=np.dstack([c*q,q]); D=np.where(new[...,3:]>D[...,3:],new,D); T=np.minimum(D[...,3]*2,1)
        u+=du+turb*(J[i%8]*(1-f)+J[(i+1)%8]*f)*T; v+=dv-buoy*D[...,3]+turb*(J[8+i%8]*(1-f)+J[8+(i+1)%8]*f)*T
        w=G(dxy(v)[0]-dxy(u)[1],1.); gx,gy=dxy(G(np.abs(w),1.4)); m=1/np.sqrt(gx*gx+gy*gy+1e-4); u+=eps*gy*m*w; v-=eps*gx*m*w
        e=dxy(u)[0]+dxy(v)[1]-p0-(grow(k) if callable(grow) else grow)*D[...,3]; e-=e.mean(); p=idctn(dctn(e,type=2)/LAM,type=2).astype(np.float32); gx,gy=dxy(p); u=G(u-gx,.55)*AIR; v=G(v-gy,.55)*AIR
        x,y=X-u*.5,Y-v*.5; x,y=X-cv2.remap(u,x,y,1,borderMode=1),Y-cv2.remap(v,x,y,1,borderMode=1); u,v=adv(u,x,y)*.985,adv(v,x,y)*.985; D=np.clip(cv2.remap(D,x,y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT),0,1); D=(G(D,sm) if sm else D)*fade; D[...,:3]=np.minimum(D[...,:3],D[...,3:])
        if k>=0: out[k]=np.clip(D[O:]*255,0,255)
    return out
def colours(d,L):
    """the powder of L: letters smoking in five colours, one great burst, a wall rising from the floor"""
    zero=np.zeros((H,W),np.float32); xs=np.clip((X-(W/2-260))/104,0,4.999); i=xs.astype(int); ci=PAL[i]
    if 'letters' in sys.argv[2:]: np.save(d+'/letters.npy',dye(400,60,lambda k,n: (L*np.clip(.55+.6*n,0,1),ci,.02*L,zero,zero),.006,.035,.986,.18,11,.16))
    if 'bomb' in sys.argv[2:]:
        r=np.random.default_rng(4); A=noise(r,14); B=noise(r,60); dx,dy=X-W/2,Y-(O+HH*.52); q=np.hypot(dx*.72,dy)+1e-3; ci=PAL[(np.floor((np.arctan2(dy,dx)/6.2832+.5)*5+B*.9+.3).astype(int)*2)%5]
        def src(k,n):
            if k>=20: return zero,ci,zero,zero,zero
            e=1-(1-k/20)**2; m=np.clip((16+104*e*(1+.35*A)-q)/7,0,1)*(1-k/24); return m*np.clip(.55+.75*n,0,1),ci,.075*m,m*dx/q*.9*(1-e),m*dy/q*.9*(1-e)
        np.save(d+'/bomb.npy',dye(240,0,src,.010,.012,.9885,.20,12,.16))
    if 'jets' in sys.argv[2:]:                               # a wall of colour standing on the floor
        def src(k,n):
            q=np.clip(X/W*5+(n-.5)*1.3,0,4.999).astype(int); d=np.clip((Y-(H-46-26*n))/8,0,1)*np.clip(.5+.7*n,0,1); return d,PAL[q],.022*d,zero,zero-.03*d
        np.save(d+'/jets.npy',dye(400,140,src,.006,.040,.988,.18,13,.16))
def main(work):
    import render as R
    d=work+'/fire'; os.makedirs(d,exist_ok=True); what=sys.argv[2:]=sys.argv[2:] or ['wall','logo','burst','letters','bomb','jets']
    m=R.letters()[1]; q=520/m.shape[1]; L=cv2.warpAffine(m,np.float32([[q,0,W/2-260],[0,q,O+HH*.52-m.shape[0]*q/2]]),(W,H),flags=cv2.INTER_AREA); L=np.clip(L*1.2,0,1)
    colours(d,L)
    if 'wall' in what:                                   # patches of burning gas over the lower half, thinning out upwards
        y=(Y-O)/HH; M=np.clip((y-.42)/.55,0,1)**.8*np.clip((1.12-y)/.1,0,1); np.save(d+'/wall.npy',run(420,110,lambda k,n: np.clip(M*(.55+.85*n)-.10,0,1.1).astype(np.float32),.125,.0215,.20,seed=3,turb=.17,grow=.008,sm=.42))
    if 'logo' in what: np.save(d+'/logo.npy',run(420,70,lambda k,n: L*np.clip(.50+.50*n,0,1.1),.105,.0235,.16,seed=5,turb=.12,grow=.008,sm=.40))
    if 'burst' in what:
        def ini(r):
            q=np.hypot((X-W/2)/1.7,Y-(O+HH*.56)); T=(np.clip((30*(1+.45*noise(r,9))-q)/9,0,1)*np.clip(.72+.40*noise(r,5)+.25*noise(r,11),.12,1.25)).astype(np.float32); return T,np.zeros_like(T),np.zeros_like(T)
        g=np.concatenate([np.linspace(.42,.10,14),np.linspace(.10,.0,26),np.zeros(200)]); np.save(d+'/burst.npy',run(170,0,lambda k,n: np.float32(0),.05,.0150,.34,ini,8,1.3,g,.45))
if __name__=='__main__': W_=sys.argv[1]; main(W_)
