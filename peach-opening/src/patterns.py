"""Three alternative openings, 3840x2160 / 60 fps, 24 bars each. Same press kit, three different worlds.
  A MONOLITH    hard techno 156.5 BPM   black, white and one red: brutal type and print
  B ARENA       big room    138.5 BPM   a 3D festival stage; everything is shown on its LED walls
  C PEACH POP   hardstyle   150 BPM     stickers, sunbursts and paper
usage: python3 patterns.py WORK A still OUT.png BEAT...   |   python3 patterns.py WORK A range F0 F1 OUT.mp4     (RS=1 for 1080p)"""
import sys,functools
import numpy as np, cv2
import render as R
from numba import njit
from render import *
K=len(sys.argv)>2 and sys.argv[2] or 'A'; R.FPB={'A':23,'B':26,'C':24,'D':25,'E':24,'F':27,'G':26,'H':24,'I':23,'J':29,'K':28,'L':22}[K]
INK=np.array([.018,.018,.022],np.float32); PAPER=np.array([.925,.915,.90],np.float32)
@njit(fastmath=True,cache=True)
def mixc(im,m,c):
    """paint colour c through mask m, in place"""
    h,w=m.shape
    for j in range(h):
        for i in range(w):
            a=m[j,i]
            if a>0:
                q=1-a; im[j,i,0]=im[j,i,0]*q+c[0]*a; im[j,i,1]=im[j,i,1]*q+c[1]*a; im[j,i,2]=im[j,i,2]*q+c[2]*a
@njit(fastmath=True,cache=True)
def mixl(im,l,a):
    """premultiplied layer over im, in place"""
    h,w=im.shape[:2]
    for j in range(h):
        for i in range(w):
            v=a[j,i,0]
            if v>0:
                q=1-v; im[j,i,0]=im[j,i,0]*q+l[j,i,0]; im[j,i,1]=im[j,i,1]*q+l[j,i,1]; im[j,i,2]=im[j,i,2]*q+l[j,i,2]
@njit(fastmath=True,cache=True)
def dark(im,m,k,c):
    h,w=m.shape
    for j in range(h):
        for i in range(w):
            v=m[j,i]*k
            if v>0: im[j,i,0]*=1-v*c[0]; im[j,i,1]*=1-v*c[1]; im[j,i,2]*=1-v*c[2]
@njit(fastmath=True,cache=True)
def comp4(r,o,g,add):
    h,w=o.shape[:2]
    for j in range(h):
        for i in range(w):
            q=1. if add else 1-o[j,i,3]
            r[j,i,0]=r[j,i,0]*q+o[j,i,0]*g; r[j,i,1]=r[j,i,1]*q+o[j,i,1]*g; r[j,i,2]=r[j,i,2]*q+o[j,i,2]*g
@njit(fastmath=True,cache=True)
def comp2(r,o,c):
    """crowd: channel 0 rim light, channel 1 silhouette"""
    h,w=o.shape[:2]
    for j in range(h):
        for i in range(w):
            a=o[j,i,1]
            if a>0 or o[j,i,0]>0:
                u=o[j,i,0]+a*c[3]; q=1-a; r[j,i,0]=r[j,i,0]*q+u*c[0]; r[j,i,1]=r[j,i,1]*q+u*c[1]; r[j,i,2]=r[j,i,2]*q+u*c[2]
def flat(c): return np.ones((PH,PW,3),np.float32)*np.asarray(c,np.float32)
def rect(im,x0,y0,x1,y1,c,k=1.):
    """axis-aligned box in virtual px, sub-pixel edges"""
    x0,x1,y0,y1=[v*S for v in(x0,x1,y0,y1)]; a0,a1,b0,b1=max(int(np.floor(x0)),0),min(int(np.ceil(x1)),PW),max(int(np.floor(y0)),0),min(int(np.ceil(y1)),PH)
    if a1<=a0 or b1<=b0: return
    wx=np.clip(np.minimum(np.arange(a0,a1)+1-x0,x1-np.arange(a0,a1)),0,1); wy=np.clip(np.minimum(np.arange(b0,b1)+1-y0,y1-np.arange(b0,b1)),0,1)
    q=(wy[:,None]*wx[None]*k)[...,None].astype(np.float32); im[b0:b1,a0:a1]=im[b0:b1,a0:a1]*(1-q)+q*np.asarray(c,np.float32)
@functools.lru_cache(16)
def spr(n,mode):
    """cutout at 1700 px (premultiplied RGBA): small enough to keep a whole cast in memory. mode: a grade or a LUT name"""
    a=np.array(Image.open(f'{WORK}/mat/{n}.png')).astype(np.float32)/255; al=np.clip((a[...,3]-.06)/.88,0,1); core=cv2.erode((al>.97).astype(np.float32),np.ones((5,5))); num=cv2.blur(a[...,:3]*core[...,None],(31,31)); den=cv2.blur(core,(31,31))[...,None]
    k=cv2.GaussianBlur(core,(0,0),1.5)[...,None]; rgb=a[...,:3]*k+np.where(den>.01,num/np.maximum(den,.01),a[...,:3])*(1-k)*.92
    ys,xs=np.where(al>.5); y0,x0,x1=max(ys.min()-20,0),max(xs.min()-20,0),xs.max()+20; y1=y0+int((len(al)-y0)*.80); rgb,al=rgb[y0:y1,x0:x1],al[y0:y1,x0:x1]
    c=np.clip(rgb,0,1)**1.12*.93 if mode=='full' else np.clip(rgb,0,1)**.92 if mode=='day' else duo((np.clip(rgb,0,1)*255).astype(np.uint8),LUTS[mode],False)
    o=np.dstack([c*al[...,None],al]).astype(np.float32); q=1700/len(o); return cv2.resize(o,None,fx=q,fy=q,interpolation=cv2.INTER_AREA) if q<1 else o
LUTS={'red':L_RED,'mono':L_MONO,'pink':L_PINK}
def fig(n,mode,h,x,y,rot=0.,flip=False):
    """like place(), from the light sprites; big ones come from the full-resolution cutout"""
    if h*S*.8>1900 and mode in('full','red','mono','pink') and n in('A10','A13'): return place(n,mode,h,x,y,rot,flip)
    s=spr(n,mode); ih,iw=s.shape[:2]; k=h*S*.8/ih; x*=S; y*=S
    if k<.55: s=_sh(n,mode); ih,iw=s.shape[:2]; k=h*S*.8/ih
    M=np.array([[-k if flip else k,0,x+(k*iw/2 if flip else -k*iw/2)],[0,k,y]],np.float64)
    if rot: r=np.vstack([cv2.getRotationMatrix2D((x,y+h*S*.4),rot,1),[0,0,1]]); M=(r@np.vstack([M,[0,0,1]]))[:2]
    o=np.clip(cv2.warpAffine(s,M,(PW,PH),flags=cv2.INTER_CUBIC if k>1.1 else cv2.INTER_LINEAR),0,1); return o[...,:3],o[...,3:]
@functools.lru_cache(16)
def _sh(n,mode): return cv2.resize(spr(n,mode),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
def dots(g,cell):
    """grey (0..1) -> 45-degree halftone coverage"""
    o=np.empty_like(g); R._dots(cv2.GaussianBlur(g,(0,0),cell*S*.35),cell*S,o); return o
def logo(im,x,y,w,col,k=1.,s=1.): m=letters()[1]; stamp(im,m,x,y,col,k,.5,.5,w/m.shape[1]*s,vs=True)
@functools.lru_cache(32)
def outline(s,sz,wt=900,th=4):
    m=text(s,sz,wt,125,-.03); p=int(th*S)+2; m=cv2.copyMakeBorder(m,p,p,p,p,cv2.BORDER_CONSTANT,value=0); e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(th*S)|1,)*2); return np.clip(m-cv2.erode(m,e),0,1)
def fitw(m,w): return w*S/m.shape[1]
def run():
    import importlib
    P=importlib.import_module('pat_'+K.lower()); R.SHOTS=P.SHOTS; assert P.SHOTS[0][0]==0 and P.SHOTS[-1][1]==96 and all(a[1]==b[0] for a,b in zip(P.SHOTS,P.SHOTS[1:]))
    m,a=sys.argv[3],sys.argv[4:]
    if m=='still':
        fs=[cv2.resize(frame(int(round(float(b)*R.FPB))),(640,360),interpolation=cv2.INTER_AREA) for b in a[1:]]
        for f,b in zip(fs,a[1:]): cv2.putText(f,b,(8,24),0,.7,(0,200,0),2)
        while len(fs)%4: fs.append(fs[0]*0)
        cv2.imwrite(a[0],cv2.cvtColor(np.vstack([np.hstack(fs[i:i+4]) for i in range(0,len(fs),4)]),cv2.COLOR_RGB2BGR))
    elif m=='one': cv2.imwrite(a[0],cv2.cvtColor(frame(int(round(float(a[1])*R.FPB))),cv2.COLOR_RGB2BGR))
    else: encode(int(a[0]),int(a[1]),a[2])
if __name__=='__main__': sys.modules['patterns']=sys.modules['__main__']; run()
