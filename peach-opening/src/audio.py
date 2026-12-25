"""DJ PEACH opening soundtrack: original hard techno, 150 BPM, F minor.
Synthesised from scratch (no samples).  python3 src/audio.py OUT.wav"""
import sys
import numpy as np
import synth; synth.setup(150,34)
from synth import *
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
master(sys.argv[1],Dr,Bs,Mu,Fx,kt,kk,bt(15,2),bt(16),bt(32))
