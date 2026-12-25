"""Synth voices, drums and mastering shared by the soundtracks. No samples."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000; N=0; BPM=B=BAR=TOTAL=0
def setup(bpm,bars):
    """tempo and length; call before importing the names"""
    global BPM,B,BAR,TOTAL,N
    BPM=bpm; B=60/BPM; BAR=4*B; TOTAL=bars*BAR; N=int(TOTAL*SR)
rng=np.random.default_rng(7)
def flt(x,f,kind='low',o=2):
    return sosfilt(butter(o,np.clip(np.array(f)/(SR/2),1e-4,.98),kind,output='sos'),x,axis=0)
def T(d): return np.arange(int(d*SR))/SR
def hz(m): return 440*2**((m-69)/12)
def st(x): return np.column_stack([x,x]) if x.ndim==1 else x
class Bus:
    def __init__(s): s.b=np.zeros((N,2))
    def add(s,x,t,g=1.,pan=0.):
        x=st(x)*g*np.array([min(1,1-pan),min(1,1+pan)]); i=int(round(t*SR))
        if i<0: x=x[-i:]; i=0
        n=min(len(x),N-i)
        if n>0: s.b[i:i+n]+=x[:n]
def rev(x,dur,lo=250,hi=7000,pre=.012,seed=1):
    r=np.random.default_rng(seed); t=T(dur); ir=r.standard_normal((len(t),2))*np.exp(-6.9*t/dur)[:,None]
    ir=flt(flt(ir,lo,'high'),hi); ir/=np.sqrt((ir**2).sum(0)); ir=np.vstack([np.zeros((int(pre*SR),2)),ir])
    return np.column_stack([fftconvolve(x[:,c],ir[:,c])[:N] for c in (0,1)])
def supersaw(f,d,v=7,det=.012,seed=0):
    r=np.random.default_rng(seed); t=T(d); o=np.zeros((len(t),2))
    for k in range(v):
        a=(k-(v-1)/2)/((v-1)/2) if v>1 else 0
        ff=f*(1+det*a); p=(ff*t+r.random())%1; dt=ff/SR
        s=2*p-1
        m=p<dt; q=p[m]/dt; s[m]-=q+q-q*q-1
        m=p>1-dt; q=(p[m]-1)/dt; s[m]-=q*q+q+q+1
        o+=s[:,None]*np.array([1-.7*max(a,0),1+.7*min(a,0)])
    return o/np.sqrt(v)
def env(n,a,d,s,r):
    t=np.arange(n)/SR; L=n/SR
    return np.minimum(t/a,1)*(s+(1-s)*np.exp(-t/d))*np.clip((L-t)/r,0,1)
# --- drums
def kick(d=.38,drive=4.,click=1.):
    t=T(d); f=43.65+210*np.exp(-t/.022)+45*np.exp(-t/.09); ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t/.17); x=np.tanh(drive*x)*.9+.25*np.tanh(9*flt(x,180,'high'))*np.exp(-t/.09)
    x+=click*.5*flt(rng.standard_normal(len(t)),2500,'high')*np.exp(-t/.004)
    return x*np.clip((d-t)/.03,0,1)
def hat(d,g=1): t=T(.3); return flt(rng.standard_normal((len(t),2)),7500,'high',4)*np.exp(-t/d)[:,None]*g
def clap():
    t=T(.35); e=sum(np.where(t>=o,np.exp(-(t-o)/.008),0) for o in(0,.011,.023))*.6+np.where(t>.03,np.exp(-(t-.03)/.09),0)
    return flt(rng.standard_normal((len(t),2)),[900,8500],'band')*e[:,None]
def impact(d=4.):
    t=T(d); f=30+90*np.exp(-t/.1); x=np.tanh(3*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.7))
    n=flt(rng.standard_normal((len(t),2)),3800)*np.exp(-t/.5)[:,None]; c=flt(rng.standard_normal((len(t),2)),6000,'high')*np.exp(-t/1.1)[:,None]*.35
    return st(x)*.9+n*.7+c
def metal(f,d,seed=0):
    t=T(d); r=np.random.default_rng(seed); return sum(np.sin(2*np.pi*f*k*t+r.random()*6)*np.exp(-t/(d*.28/k**.5)) for k in(1,1.483,2.09,2.73,3.61,5.2))/3
def swell(d,lo=300,hi=9000,p=2.2):
    t=T(d); n=rng.standard_normal((len(t),2)); o=np.zeros_like(n); K=24
    for k in range(K):                       # moving band-pass in crossfaded slices
        a=k/K; f=lo*(hi/lo)**a; w=np.clip(1-abs(t/d*K-k-.5),0,1)
        o+=flt(n,[f*.6,min(f*1.7,20000)],'band')*w[:,None]
    return o*((t/d)**p)[:,None]
def acid(f,d,cut,res_drive=2.):
    t=T(d); s=2*((f*t)%1)-1; e=np.exp(-t/.07); lo=flt(s,max(cut*.35,120)); hi=flt(s,max(cut,200),o=2); bp=flt(s,[cut*.8,cut*1.2],'band')
    return np.tanh(res_drive*(lo*(1-e)+hi*e+1.6*bp*e))*env(len(t),.002,.12,.5,.015)
def master(out,Dr,Bs,Mu,Fx,kt,kk,void,drop,end,rumble=.42):
    """sidechain, rumble, reverbs, limiter (true peak), wav"""
    sc=np.ones(N); r=int(.30*SR); shape=.12+.88*np.clip(np.arange(r)/r,0,1)**1.4
    for t0 in kt:
        i=int(t0*SR); n=min(r,N-i); sc[i:i+n]=np.minimum(sc[i:i+n],shape[:n])
    sc=sc[:,None]
    kb=np.zeros((N,2)); 
    for t0 in kt:
        if t0>=drop-.01: i=int(t0*SR); n=min(len(kk),N-i); kb[i:i+n]+=kk[:n,None]
    rum=np.tanh(3*flt(rev(kb,.9,lo=30,hi=400,seed=5),[35,130],'band'))*sc*rumble           # rumble
    def mono_low(x,f=130): m=x.mean(1,keepdims=True); return flt(x,f,'high')+flt(m,f)
    mu=Mu.b*sc; bs=flt(Bs.b,55,'high')*sc
    wet=rev(mu*.8+Fx.b*.35,2.4,seed=2)*.32+rev(Dr.b*.25,.7,lo=700,seed=3)*.35
    gate=np.ones(N); i0,i1=int(void*SR),int(drop*SR); gate[i0:i1]=.25; gate=np.convolve(gate,np.ones(400)/400,'same')[:,None]
    mix=Dr.b*.95+rum+bs*.8+mu*.85+(wet*(.45+.55*sc))*gate+Fx.b*.6
    mix=mono_low(flt(mix,27,'high'))
    mix[int(drop*SR):int(end*SR)]*=1.12
    # limiter: soft clip then look-ahead gain
    mix=flt(np.tanh(mix*.80)/np.tanh(.80)*.86,18000,o=4)
    from scipy.ndimage import minimum_filter1d,uniform_filter1d
    from scipy.signal import resample_poly
    pk=np.abs(resample_poly(mix,4,1,axis=0)).max(1)[:4*N].reshape(-1,4).max(1)       # 4x oversampled = true peak
    g=np.minimum(1,.80/np.maximum(pk,1e-6)); w=int(.004*SR)|1; g=uniform_filter1d(minimum_filter1d(g,2*w),w); mix*=g[:,None]
    fo=np.clip((TOTAL-np.arange(N)/SR)/.8,0,1); mix*=fo[:,None]
    from scipy.io import wavfile
    wavfile.write(out,SR,(np.clip(mix,-1,1)*2147483000).astype(np.int32))
