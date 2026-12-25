"""DJ PEACH opening soundtrack: original hard techno, 150 BPM, F minor.
Synthesised from scratch (no samples).  python3 src/audio.py OUT.wav"""
import sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000; BPM=150; B=60/BPM; BAR=4*B; TOTAL=34*BAR; N=int(TOTAL*SR)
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
# ---------------------------------------------------------------- arrangement
K,Dr,Bs,Mu,Fx=(Bus() for _ in range(5)); kt=[]
kk=kick(); kl=flt(kick(drive=2,click=.1),130); kh=flt(kick(),160,'high')
bt=lambda bar,beat=0: bar*BAR+beat*B
# INTRO 0-8: drone, heartbeat, a hit on each circle match-cut
t=T(16*BAR); dr=sum(np.sin(2*np.pi*f*t+p) for f,p in((43.65,0),(43.9,1),(87.3,2)))/3
dr=np.tanh(2*dr*(1+.35*np.sin(2*np.pi*t/BAR)))*np.clip(t/3,0,1)*np.clip((16*BAR-1.2-t)/.05,0,1); Bs.add(dr,0,.2)
CH=[(53,60,65,68),(53,60,65,68),(49,56,61,68),(51,58,63,67)]
for i in range(7):
    d=2*BAR+.6; ch=CH[i%4]
    x=sum(supersaw(hz(m),d,5,.009,seed=m+i) for m in ch)/2; x=flt(x,300*1.32**i,o=2)*env(len(x),1.2,9,1,.6)[:,None]; Mu.add(x,i*2*BAR+BAR,.10+.012*i)
for b in range(2,8): 
    Dr.add(kl,bt(b),.9); Dr.add(kl,bt(b,.75),.5)
for b in range(3,9):
    Fx.add(impact(3.)*.5,bt(b),.55 if b<8 else .9); Fx.add(metal(174.6*(1 if b%2 else 1.498),3,b),bt(b),.22,pan=(-1)**b*.4)
    sw=swell(BAR*.6,400,6000); Fx.add(sw,bt(b)-len(sw)/SR,.22)
for b in range(4,8):
    for s in range(16): Dr.add(hat(.012),bt(b,s/4),.05+.04*(s%4==2),pan=.5*np.sin(s*2.1))
# riff (minor, big-room contour) : (16th, midi, length)
RIFF=[(0,65,2),(3,65,1),(4,68,2),(6,65,1),(8,72,2),(10,70,1),(12,68,2),(14,67,2),
      (16,65,2),(19,65,1),(20,68,2),(22,65,1),(24,73,2),(26,72,2),(28,70,2),(30,68,2)]
RT=[41,41,37,39]                              # F F Db Eb
# BUILD 8-16
for b in range(8,15):
    for q in range(4):
        if b<14: Dr.add(kh*.45+(kk*.55 if b>=10 else 0),bt(b,q),.8); kt.append(bt(b,q))
        Dr.add(hat(.05),bt(b,q+.5),.16)
    for s in range(16):
        c=350*(9000/350)**(((b-8)+s/16)/7.); m=RT[(b//2)%4]+(12 if s%8 in(3,6) else 0)+(1 if s==13 else 0)
        Bs.add(acid(hz(m),B/4,c),bt(b,s/4),.10+.02*(b-8),pan=.15*np.sin(s))
    if b>=10:
        for s,m,l in RIFF:
            if s//16==b%2:
                x=supersaw(hz(m),l*B/4+.15,5,.012,seed=s); Mu.add(flt(x,600*1.5**(b-10))*env(len(x),.003,.09,.15,.05)[:,None],bt(b,(s%16)/4),.22)
def roll(t0,t1,step,g0,g1):
    n=int(round((t1-t0)/step))
    for i in range(n): Dr.add(flt(clap(),200+1500*(t0+i*step-bt(12))/(3.5*BAR),'high'),t0+i*step,g0+(g1-g0)*i/n)
roll(bt(12),bt(13),B,.35,.4); roll(bt(13),bt(14),B/2,.35,.45); roll(bt(14),bt(15),B/4,.35,.5); roll(bt(15),bt(15,2),B/8,.38,.55)
Fx.add(swell(7.5*BAR,250,12000,2.6),bt(8),.55)
t=T(5.5*BAR); f=174.6*2**(2.6*(t/t[-1])**1.6); x=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.4+np.sin(2*np.pi*np.cumsum(f*1.006)/SR)
Fx.add(flt(x,5200)*(t/t[-1])**2,bt(10),.13)
# the void: bar 15 beat 2 -> drop. sub fall, then a reversed breath into the hit
t=T(2*B); f=110*np.exp(-t/.35)+28; Fx.add(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.5),bt(15,2),.7)
rv=(impact(2.)[::-1]); n=int(1.*B*SR); Fx.add(rv[-n:]*(np.linspace(0,1,n)**2)[:,None],bt(15,3),.45)
# DROP 16-32
for b in range(16,32):
    fill=b in(23,27,31)
    for q in range(4):
        if b==27 and q>=2: continue
        Dr.add(kk,bt(b,q),1.); kt.append(bt(b,q))
        if q%2 and not(fill and q==3): Dr.add(clap(),bt(b,q),.42)
        Dr.add(hat(.07),bt(b,q+.5),.34)
        for s in(.25,.75): Dr.add(hat(.018),bt(b,q+s),.13,pan=.4*(-1)**q)
    if fill: roll(bt(b,2),bt(b+1),B/4 if b!=27 else B/8,.25,.5)
    for s in range(16):
        if s%4==0: continue
        m=RT[(b//2)%4]+(12 if s in(7,14) else 0); Bs.add(acid(hz(m),B/4*.95,900+700*np.sin(b*.7+s*.5)**2+(500 if b>=24 else 0),3.),bt(b,s/4),.21)
    root=RT[(b//2)%4]
    for s,m,l in RIFF:
        if s//16==b%2 and not(b==27 and s%16>=8):
            d=l*B/4*.95+.05
            x=supersaw(hz(m),d,9,.014,seed=s)+.55*supersaw(hz(m-12),d,5,.01,seed=s+50)+(.55*supersaw(hz(m+12),d,7,.016,seed=s+90) if b>=20 else 0)
            x=np.tanh(1.5*flt(x,7500))*env(len(x),.002,.25,.6,.03)[:,None]; Mu.add(x,bt(b,(s%16)/4),.36)
    if b>=24:
        ch={41:(53,60,65,68),37:(49,56,61,65),39:(51,58,63,67)}[root]; x=sum(supersaw(hz(m+12),BAR,5,.011,seed=m) for m in ch)/2
        Mu.add(flt(flt(x,250,'high'),5000)*env(len(x),.01,5,1,.02)[:,None],bt(b),.17)
    if b%2==0:                                # hoover stab
        x=supersaw(1,.5,1)*0; tt=T(.55); f=hz(root+24)*(1+.5*np.exp(-tt/.05)); o=sum(((np.cumsum(f*(1+dd))/SR)%1)*2-1 for dd in(-.02,-.007,.008,.021))/2
        Mu.add(np.tanh(2*flt(flt(o,300,'high'),4500))*env(len(tt),.004,.25,.2,.1),bt(b,3.5 if b%4 else 1.5),.16)
for b,g in((8,.8),(16,1.25),(20,.8),(24,1.1),(28,1.15),(32,1.4)): Fx.add(impact(4.),bt(b),g*.62)
for b in(20,24,28,32): sw=swell(BAR,300,11000,2); Fx.add(sw,bt(b)-BAR,.42)
# final hit: unison F over open fifth, long tail
for m,g in((29,.5),(41,.5),(53,.5),(60,.35),(65,.4),(72,.25)):
    x=supersaw(hz(m),3.1,7,.012,seed=m); tt=T(3.1); Mu.add(flt(x,3800)*np.exp(-tt/.75)[:,None],bt(32),g*.55)
Dr.add(kick(.7,5),bt(32),1.05); Fx.add(metal(87.3,3.1,3),bt(32),.3)
# ---------------------------------------------------------------- mix
sc=np.ones(N); r=int(.30*SR); shape=.12+.88*np.clip(np.arange(r)/r,0,1)**1.4
for t0 in kt:
    i=int(t0*SR); n=min(r,N-i); sc[i:i+n]=np.minimum(sc[i:i+n],shape[:n])
sc=sc[:,None]
kb=np.zeros((N,2)); 
for t0 in kt:
    if t0>=bt(16)-.01: i=int(t0*SR); n=min(len(kk),N-i); kb[i:i+n]+=kk[:n,None]
rum=np.tanh(3*flt(rev(kb,.9,lo=30,hi=400,seed=5),[35,130],'band'))*sc*.42           # rumble
def mono_low(x,f=130): m=x.mean(1,keepdims=True); return flt(x,f,'high')+flt(m,f)
mu=Mu.b*sc; bs=flt(Bs.b,55,'high')*sc
wet=rev(mu*.8+Fx.b*.35,2.4,seed=2)*.32+rev(Dr.b*.25,.7,lo=700,seed=3)*.35
gate=np.ones(N); i0,i1=int(bt(15,2)*SR),int(bt(16)*SR); gate[i0:i1]=.25; gate=np.convolve(gate,np.ones(400)/400,'same')[:,None]
mix=Dr.b*.95+rum+bs*.8+mu*.85+(wet*(.45+.55*sc))*gate+Fx.b*.6
mix=mono_low(flt(mix,27,'high'))
mix[int(bt(16)*SR):int(bt(32)*SR)]*=1.12
# limiter: soft clip then look-ahead gain
mix=flt(np.tanh(mix*.80)/np.tanh(.80)*.86,18000,o=4)
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from scipy.signal import resample_poly
pk=np.abs(resample_poly(mix,4,1,axis=0)).max(1)[:4*N].reshape(-1,4).max(1)       # 4x oversampled = true peak
g=np.minimum(1,.80/np.maximum(pk,1e-6)); w=int(.004*SR)|1; g=uniform_filter1d(minimum_filter1d(g,2*w),w); mix*=g[:,None]
fo=np.clip((TOTAL-np.arange(N)/SR)/.8,0,1); mix*=fo[:,None]
from scipy.io import wavfile
wavfile.write(sys.argv[1],SR,(np.clip(mix,-1,1)*2147483000).astype(np.int32))
