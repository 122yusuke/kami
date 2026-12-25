"""Soundtracks for the three alternative openings (24 bars each, synthesised from scratch, no samples).
python3 src/audio3.py A|B|C OUT.wav      A hard techno 156.5 BPM   B big room 138.5 BPM   C hardstyle 150 BPM
bars: 0 intro, 4 build, 7.5 void, 8 drop, 16 break, 18 climax, 22 last hit"""
import sys
import numpy as np
import synth
V=sys.argv[1]; synth.setup(3600/{'A':23,'B':26,'C':24}[V],24)      # 60 fps * 60 s / frames per beat
from synth import *
bt=lambda bar,beat=0: bar*BAR+beat*B
Dr,Bs,Mu,Fx=(Bus() for _ in range(4)); kt=[]
def clp(b,q,g=.42): Dr.add(clap(),bt(b,q),g)
def roll(a,b,step,g0,g1,lo=900):
    n=int(round((b-a)/step))
    for i in range(n): Dr.add(flt(clap(),lo,'high'),a+i*step,g0+(g1-g0)*i/n)
def rise(a,b,g,lo=250,hi=12000,p=2.4): Fx.add(swell(b-a,lo,hi,p),a,g)
def siren(a,b,f0,oct_,g):
    t=T(b-a); f=f0*2**(oct_*(t/t[-1])**1.5); x=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.4+np.sin(2*np.pi*np.cumsum(f*1.006)/SR); Fx.add(flt(x,5000)*(t/t[-1])**2,a,g)
def void():
    t=T(2*B); f=110*np.exp(-t/.35)+28; Fx.add(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.5),bt(7,2),.7)
    n=int(B*SR); Fx.add(impact(2.)[::-1][-n:]*(np.linspace(0,1,n)**2)[:,None],bt(7,3),.45)
def chord(ms,d,cut,g,t0,att=.01,rel=.05,v=7,det=.012,hold=1.,seed=0):
    x=sum(supersaw(hz(m),d,v,det,seed=seed+m) for m in ms)/len(ms)**.5; Mu.add(flt(x,cut)*env(len(x),att,.8,hold,rel)[:,None],t0,g)
def drone(f,bars,g):
    t=T(bars*BAR); d=sum(np.sin(2*np.pi*f*k*t+p) for k,p in((1,0),(1.006,1),(2,2)))/3; Bs.add(np.tanh(2*d*(1+.35*np.sin(2*np.pi*t/BAR)))*np.clip(t/2,0,1)*np.clip((t[-1]-t)/.05,0,1),0,g)
if V=='A':                                     # ---------------- hard techno: one note, iron and pressure (F#)
    kk=np.tanh(1.6*kick(.34,7.,1.4)); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),120); drone(46.25,7.5,.22)
    def iron(b,q,g,f=185.,s=0): x=metal(f,.9,s); Fx.add(np.tanh(3*x)*np.exp(-T(.9)/.16),bt(b,q),g,pan=.35*(-1)**s)
    def screech(m,d,cut,seed=0):
        t=T(d); f=hz(m)*(1+.04*np.sin(2*np.pi*31*t)); s=((np.cumsum(f)/SR)%1)*2-1; x=np.tanh(5*flt(s,[cut*.55,cut*1.5],'band')); return x*env(len(t),.004,.1,.55,.03)
    for b in range(0,4):
        for q in(0,.75,2): Dr.add(kl,bt(b,q),.85)
        iron(b,1.5,.30,185,b); iron(b,3.25,.22,277,b+1)
        for s in range(16): Dr.add(hat(.01),bt(b,s/4),.04+.05*(s%4==2)+.01*b,pan=.5*np.sin(s*1.7))
    for b in range(4,8):
        for q in range(4):
            if b==7 and q>1: continue
            Dr.add(kh*.6+kk*.4,bt(b,q),.8); kt.append(bt(b,q)); Dr.add(hat(.06),bt(b,q+.5),.2); iron(b,q+.75,.2,185*(1.5 if q%2 else 1),q)
            for s in range(4): Bs.add(acid(hz(42+(12 if s==3 else 0)),B/4,300*1.45**(b-4+q/4)*2),bt(b,q+s/4),.16)
    roll(bt(5),bt(6),B,.3,.35); roll(bt(6),bt(7),B/2,.35,.45); roll(bt(7),bt(7,2),B/4,.4,.5); rise(bt(4),bt(7,2),.6); siren(bt(5),bt(7,2),185,2.3,.14); void()
    PAT=[0,3,6,8,11,14]
    for b in list(range(8,16))+list(range(18,22)):
        hi=b>=18
        for q in range(4):
            Dr.add(kk,bt(b,q),1.); kt.append(bt(b,q)); Dr.add(hat(.08),bt(b,q+.5),.38)
            for s in(.25,.75): Dr.add(hat(.016),bt(b,q+s),.16,pan=.4*(-1)**q)
            if q%2: clp(b,q,.45)
        for s in PAT:
            m=66+(1 if s==11 and b%2 else 0)+(3 if s==14 and b%4==3 else 0); x=screech(m-(0 if hi else 12),.17,900+500*np.sin(b*.8+s*.4)**2+(700 if hi else 0),s); Mu.add(x,bt(b,s/4),.34,pan=.15*(-1)**s)
        for s in range(16):
            if s%4: Bs.add(acid(hz(30+12*(s in(6,13))),B/4*.9,500+300*np.sin(b+s*.5)**2,3.5),bt(b,s/4),.30)
        iron(b,1.5,.34,185,b); iron(b,3.75,.26,277,b+3)
        if b%4==3: roll(bt(b,2),bt(b+1),B/4,.25,.45)
        if hi: chord((54,61,66),B*.4,3500,.30,bt(b,.5),.002); chord((54,61,67),B*.4,3500,.28,bt(b,2.5),.002)
    drone_t=T(2*BAR); Bs.add(np.tanh(3*np.sin(2*np.pi*46.25*drone_t)*(1+.8*np.sin(2*np.pi*drone_t/B)))*env(len(drone_t),.05,9,1,.1),bt(16),.30)
    for b in(16,17):
        for q in(0,1.5,3): iron(b,q,.4,139,int(q)); 
        for s in range(16): Dr.add(hat(.02),bt(b,s/4),.08+.012*s*(b-15))
    roll(bt(17),bt(18),B/4,.2,.5); rise(bt(16),bt(18),.55); siren(bt(16),bt(18),92.5,2.5,.13)
    LAST=(30,42,54,61,66); rumble=.55
elif V=='B':                                   # ---------------- big room: wide chords, an anthem, long tails (A minor)
    kk=kick(.42,4.5); kh=flt(kk,160,'high'); kl=flt(kick(drive=2,click=.1),130); drone(55,7.5,.16)
    CH=[(57,60,64,69),(53,60,65,69),(48,60,64,67),(55,59,62,67)]; RT=[33,29,36,31]
    LEAD=[(0,76,3),(3,74,3),(6,72,2),(8,74,3),(11,76,5),(16,77,3),(19,76,3),(22,74,2),(24,72,3),(27,69,5),(32,79,3),(35,76,3),(38,74,2),(40,76,3),(43,72,5),(48,74,3),(51,76,3),(54,74,2),(56,71,3),(59,74,5)]
    for i in range(4): chord(CH[i],BAR+.5,500*1.6**i,.24+.03*i,bt(i),.8,.5,5,.009,1.,i)
    for b in range(2,4): Dr.add(kl,bt(b),.8); Dr.add(kl,bt(b,.75),.45)
    for b in range(1,8):                       # glass arpeggio
        for s in range(16):
            if b==7 and s>7: break
            c=CH[b%4]; m=c[(s*3)%4]+12+12*(s%8>4); t=T(.5); x=np.sin(2*np.pi*hz(m)*t+1.6*np.exp(-t/.05)*np.sin(4*np.pi*hz(m)*t))*np.exp(-t/.13); Mu.add(x,bt(b,s/4),.05+.018*b,pan=.6*np.sin(s*1.9))
    for b in range(4,8):
        chord(CH[b%4],BAR if b<7 else 2*B,900*1.6**(b-4),.30,bt(b),.01,.05,7,.012,1.,b)
        for q in range(4):
            if b==7 and q>1: continue
            Dr.add(kh*.5+kk*.5,bt(b,q),.8); kt.append(bt(b,q)); Dr.add(hat(.05),bt(b,q+.5),.18)
    roll(bt(5),bt(6),B,.3,.4); roll(bt(6),bt(7),B/2,.35,.45); roll(bt(7),bt(7,2),B/4,.4,.5); rise(bt(4),bt(7,2),.55); siren(bt(5),bt(7,2),220,2.,.09); void()
    for b in list(range(8,16))+list(range(18,22)):
        c=(b-8)%4 if b<16 else (b-18)%4; hi=b>=12
        for q in range(4):
            Dr.add(kk,bt(b,q),1.); kt.append(bt(b,q)); Dr.add(hat(.09),bt(b,q+.5),.32)
            if q%2: clp(b,q,.45)
            x=supersaw(hz(RT[c]),B*.42,3,.006,seed=q); Bs.add(np.tanh(2*flt(x,700))*env(len(x),.004,.2,.7,.03)[:,None],bt(b,q+.5),.42)
        for s,m,l in LEAD:
            if s//16==c:
                d=l*B/4*.98+.06; x=supersaw(hz(m),d,9,.015,seed=s)+.6*supersaw(hz(m-12),d,7,.012,seed=s+50)+(.5*supersaw(hz(m+7 if b>=18 and m<76 else m+12),d,7,.016,seed=s+90) if hi else 0)
                Mu.add(np.tanh(1.3*flt(x,8000))*env(len(x),.003,.4,.7,.05)[:,None],bt(b,(s%16)/4),.34)
        chord(CH[c],BAR,3500 if not hi else 6000,.26 if not hi else .32,bt(b),.01,.03,7,.013,1.,b)
        if b%4==3: roll(bt(b,2),bt(b+1),B/4,.25,.45)
    for b,c in((16,0),(17,3)):
        chord(CH[c],BAR,1500 if b==16 else 3500,.42,bt(b),.05,.1,9,.012,1.,b)
        for s in range(16): t=T(.6); m=CH[c][(s*3)%4]+24; Mu.add(np.sin(2*np.pi*hz(m)*t)*np.exp(-t/.16),bt(b,s/4),.12,pan=.6*np.sin(s*1.9))
        clp(b,1); clp(b,3)
    roll(bt(17),bt(18),B/4,.15,.5); rise(bt(16),bt(18),.55)
    LAST=(33,45,57,64,69,76); rumble=.34
else:                                          # ---------------- hardstyle: pitched kicks, reverse bass, a bright hook (E major)
    def hk(m,d=.37):
        t=T(d); f=hz(m)*(1+5*np.exp(-t/.012)+.9*np.exp(-t/.05)); p=2*np.pi*np.cumsum(f)/SR; x=np.tanh(9*np.sin(p)*(.55+.45*np.exp(-t/.12)))
        x=.75*flt(x,1500)+.55*flt(np.tanh(4*flt(x,[250,2600],'band')),3500); x+=.5*flt(rng.standard_normal(len(t)),2500,'high')*np.exp(-t/.004); return x*np.clip((d-t)/.04,0,1)
    RT=[37,33,40,35]; KK={m:hk(m) for m in RT}; kk=KK[37]; kl=flt(kick(drive=2,click=.1),130); CH=[(61,64,68),(57,61,64),(59,64,68),(59,63,66)]
    HOOK=[(0,80,3),(3,78,3),(6,76,2),(8,75,2),(10,76,2),(12,78,4),(16,76,3),(19,73,3),(22,76,2),(24,78,2),(26,80,2),(28,81,4),(32,83,3),(35,80,3),(38,76,2),(40,78,2),(42,80,2),(44,76,4),(48,78,3),(51,75,3),(54,78,2),(56,80,2),(58,78,2),(60,75,4)]
    def bell(m,t0,g,pan=0): t=T(.7); Mu.add((np.sin(2*np.pi*hz(m)*t)+.35*np.sin(2*np.pi*hz(m)*4*t)*np.exp(-t/.05))*np.exp(-t/.2),t0,g,pan)
    for b in range(0,4):
        for s,m,l in HOOK:
            if s//16==b: bell(m,bt(b,(s%16)/4),.22,pan=.3*(-1)**s)
        if b>1: chord(CH[b%4],BAR,700*(b-1),.18,bt(b),.1,.1,5)
        for q in range(4): Dr.add(kl,bt(b,q),.35+.1*b); Dr.add(hat(.03),bt(b,q+.5),.12)
        if b: clp(b,1,.22); clp(b,3,.22)
    for b in range(4,8):
        e=2 if b==7 else 4
        chord(CH[b%4],e*B,1000*1.6**(b-4),.30,bt(b),.01,.04,7,.013,1.,b)
        for s,m,l in HOOK:
            if s//16==b%4 and s%16<e*4: x=supersaw(hz(m),l*B/4+.1,7,.013,seed=s); Mu.add(flt(x,900*1.7**(b-4))*env(len(x),.003,.2,.5,.05)[:,None],bt(b,(s%16)/4),.26)
        for q in range(e): Dr.add(flt(kk,150,'high'),bt(b,q),.5); kt.append(bt(b,q)); Dr.add(hat(.05),bt(b,q+.5),.2)
    roll(bt(5),bt(6),B,.3,.4); roll(bt(6),bt(7),B/2,.35,.45); roll(bt(7),bt(7,2),B/4,.4,.5); rise(bt(4),bt(7,2),.55); siren(bt(5),bt(7,2),330,1.6,.08); void()
    for b in list(range(8,16))+list(range(18,22)):
        c=(b-8)%4 if b<16 else (b-18)%4; hi=b>=12
        for q in range(4):
            Dr.add(KK[RT[c]],bt(b,q),.92); kt.append(bt(b,q)); Dr.add(hat(.08),bt(b,q+.5),.34)
            if q%2: clp(b,q,.40)
            t=T(B*.45); f=hz(RT[c]); Bs.add(np.tanh(4*np.sin(2*np.pi*f*t)+1.2*np.sin(4*np.pi*f*t))*env(len(t),.03,.3,.9,.03),bt(b,q+.5),.42)      # reverse bass
        if b%4==3:
            for s in(2,2.5,3,3.25,3.5,3.75): Dr.add(KK[RT[c]][:int(.13*SR)],bt(b,s),.5)
            roll(bt(b,2),bt(b+1),B/4,.2,.4)
        for s,m,l in HOOK:
            if s//16==c:
                d=l*B/4*.96+.05; x=supersaw(hz(m),d,9,.016,seed=s)+.55*supersaw(hz(m-12),d,7,.012,seed=s+50)+(.5*supersaw(hz(m+12),d,7,.016,seed=s+90) if hi else 0)
                Mu.add(np.tanh(1.6*flt(x,9000))*env(len(x),.002,.3,.65,.04)[:,None],bt(b,(s%16)/4),.38)
                if b>=18: bell(m+12,bt(b,(s%16)/4),.08)
        chord(tuple(m+12 for m in CH[c]),BAR,5000,.20,bt(b),.01,.03,7,.013,1.,b)
    for b,c in((16,0),(17,3)):
        chord(CH[c],BAR,2500,.34,bt(b),.02,.1,7,.012,1.,b)
        for s,m,l in HOOK:
            if s//16==c: bell(m,bt(b,(s%16)/4),.30)
        for q in range(4): clp(b,q,.3)
    roll(bt(17),bt(18),B/4,.15,.5); rise(bt(16),bt(18),.5)
    LAST=(40,52,59,64,68,76); rumble=.18
for b,g in((4,.8),(8,1.25),(12,.75),(16,1.),(18,1.2),(22,1.4)): Fx.add(impact(4.),bt(b),g*(.62 if V!='C' else .5))
for b in(12,22): rise(bt(b-1),bt(b),.4,300,11000,2)
for m in LAST: x=supersaw(hz(m),3.,7,.012,seed=m); Mu.add(flt(x,4200)*np.exp(-T(3.)/.8)[:,None],bt(22),.30)
Dr.add(kick(.7,5),bt(22),1.05)
master(sys.argv[2],Dr,Bs,Mu,Fx,kt,kk,bt(7,2),bt(8),bt(22),rumble)
