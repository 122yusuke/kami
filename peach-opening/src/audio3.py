"""Soundtracks for the alternative openings (24 bars each, synthesised from scratch, no samples).
python3 src/audio3.py A..L OUT.wav      A hard techno 156.5 BPM   B big room 138.5 BPM   C hardstyle 150 BPM
                                          D melodic techno 144   E cyber rave 150   F Japanese big room 133.3
                                          G trance techno 138.5  H warehouse techno 150  I rawstyle 156.5
                                          J disco house 124.1    K melodic techno 128.6    L hard dance rave 163.6
bars: 0 intro, 4 build, 7.5 void, 8 drop, 16 break, 18 climax, 22 last hit"""
import sys
import numpy as np
import synth
V=sys.argv[1]; synth.setup(3600/{'A':23,'B':26,'C':24,'D':25,'E':24,'F':27,'G':26,'H':24,'I':23,'J':29,'K':28,'L':22}[V],24)      # 60 fps * 60 s / frames per beat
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
elif V=='C':                                   # ---------------- hardstyle: pitched kicks, reverse bass, a bright hook (E major)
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
else:                                          # ---------------- D to I: shared frame, three different bands
    def fm(m,d,idx,ratio,t60): t=T(d); return np.sin(2*np.pi*hz(m)*t+idx*np.exp(-t/(t60*.4))*np.sin(2*np.pi*hz(m)*ratio*t))*np.exp(-t/t60)
    def drums(b,fill,k,open_=.34,clap_=.42,shuf=.15):
        for q in range(4):
            Dr.add(k,bt(b,q),1.); kt.append(bt(b,q)); Dr.add(hat(.085),bt(b,q+.5),open_)
            for s in(.25,.75): Dr.add(hat(.016),bt(b,q+s),shuf,pan=.4*(-1)**q)
            if q%2: clp(b,q,clap_)
        if fill: roll(bt(b,2),bt(b+1),B/4,.2,.42)
    def build(k):
        for b in range(4,8):
            for q in range(4 if b<7 else 2): Dr.add(k,bt(b,q),.75); kt.append(bt(b,q)); Dr.add(hat(.05),bt(b,q+.5),.18)
        roll(bt(5),bt(6),B,.28,.36); roll(bt(6),bt(7),B/2,.32,.42); roll(bt(7),bt(7,2),B/4,.38,.48); rise(bt(4),bt(7,2),.55); void()
    def glide(notes,g,cut,b0,trans=0,sub=0.,rel=.12,v=7):
        """legato lead: one voice that slides from note to note. notes = (sixteenth, midi, length)"""
        for (s,m,l),(p0,pm,pl) in zip(notes,[notes[-1]]+notes[:-1]):
            d=l*B/4*.99+rel; t=T(d); f=hz(m+trans)*2**(((pm-m)/12)*np.exp(-t/.022))*(1+.004*np.sin(2*np.pi*5.4*t)*np.clip((t-.15)/.2,0,1)); x=np.zeros((len(t),2)); r=np.random.default_rng(s)
            for k in range(v):
                a=(k-(v-1)/2)/((v-1)/2); ph=(np.cumsum(f*(1+.011*a))/SR+r.random())%1; x+=(2*ph-1)[:,None]*np.array([1-.6*max(a,0),1+.6*min(a,0)])
            x=x/v**.5+sub*np.sin(2*np.pi*np.cumsum(f/2)/SR)[:,None]; Mu.add(np.tanh(1.3*flt(x,cut))*env(len(t),.006,.5,.75,rel)[:,None],bt(b0,s/4),g)
    MB=list(range(8,16))+list(range(18,22)); ci=lambda b:(b-8)%4 if b<16 else (b-18)%4 if b>=18 else b-16
    if V=='D':                                 # melodic techno, F# minor: glass plucks, deep rolling bass, a voice of silk
        kk=kick(.40,3.2,.8); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),125); drone(46.25,7.5,.18); CH=[(54,61,66,69),(50,57,62,66),(57,61,64,69),(52,59,64,68)]; RT=[30,26,33,28]
        ARP=(0,2,1,3,2,1,3,0,2,3,1,2,0,3,2,1); HK=[(0,73,6),(6,69,2),(8,71,4),(12,69,4),(16,66,6),(22,69,2),(24,74,8),(32,73,6),(38,71,2),(40,69,4),(44,73,4),(48,71,6),(54,68,2),(56,76,8)]
        for b in range(0,8): chord(CH[b%4],(BAR if b<7 else 2*B)+.3*(b<7),420*1.32**b,.24+.015*b,bt(b),.4 if b<4 else .05,.3,5,.010,1.,b)
        for b in range(22):
            if b==7: rg=8
            else: rg=16
            c=CH[ci(b) if b>7 else b%4]
            for s in range(rg):
                g=(.05+.022*min(b,6)) if b<8 else .15 if b<16 else .20 if b<18 else .17; Mu.add(fm(c[ARP[s]]+12+12*(s%8==6),.8,1.8+.12*min(b,8),3.0,.26),bt(b,s/4),g*(1.25 if s%3==0 else .8),pan=.65*np.sin(s*1.9))
        for b in range(2,4): Dr.add(kl,bt(b),.7); Dr.add(kl,bt(b,2),.5)
        build(kh*.6+kk*.4)
        for b in MB:
            c=ci(b); drums(b,b%4==3,kk,.32,.40)
            for s in range(16):
                if s%4: t=T(B/4*.95); x=np.tanh(2.2*np.sin(2*np.pi*hz(RT[c]+12*(s in(7,14)))*t)+.7*np.sin(4*np.pi*hz(RT[c])*t)); Bs.add(x*env(len(t),.004,.1,.6,.02),bt(b,s/4),.50 if s%4==2 else .36)
            chord(CH[c],BAR,2200 if b<12 else 4200,.26,bt(b),.01,.05,7,.012,1.,b)
        for b0 in(8,12,18): glide(HK,.30 if b0>8 else .26,5200 if b0>8 else 3600,b0,0,.35); 
        glide(HK,.12,7000,12,12); glide(HK,.15,8000,18,12)
        for b,c in((16,0),(17,3)): chord(CH[c],BAR+.2,1300 if b==16 else 3200,.42,bt(b),.12,.2,9,.012,1.,b)
        LAST=(30,42,54,61,66,73); rumble=.40
    elif V=='E':                               # cyber rave, D minor: sawing reese, neon stabs, a sixteenth engine
        kk=np.tanh(1.3*kick(.36,6.,1.3)); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),125); drone(36.71,7.5,.20); RT=[26,26,22,24]; CH=[(62,65,69,74),(62,65,69,72),(58,62,65,70),(60,64,67,72)]
        SEQ=[0,12,0,7,12,0,15,12,0,12,10,0,7,12,3,7]; HK=[(0,81,2),(3,81,2),(6,77,2),(8,79,3),(11,77,2),(13,74,3),(16,81,2),(19,81,2),(22,84,2),(24,82,3),(27,81,2),(29,77,3),(32,82,2),(35,82,2),(38,81,2),(40,77,3),(43,74,2),(45,77,3),(48,79,2),(51,79,2),(54,81,2),(56,84,4),(60,86,4)]
        for b in range(0,8):
            for s in range(16 if b<7 else 8): Bs.add(acid(hz(38+SEQ[s]),B/4*.95,260*1.38**(b+s/16),2.2),bt(b,s/4),.10+.02*b,pan=.35*np.sin(s*1.3))
        for b in range(0,4):
            chord(CH[b%4],BAR,500+250*b,.20,bt(b),.5,.4,5,.010,1.,b); Dr.add(kl,bt(b),.75)
            for s in(6,14): Mu.add(fm(86,.5,3,2.7,.12),bt(b,s/4),.08,pan=.5*(-1)**s)
        build(kh*.55+kk*.45); siren(bt(5),bt(7,2),293,1.8,.09)
        for b in MB:
            c=ci(b); drums(b,b%4==3,kk,.36,.44,.18); t=T(BAR); f=hz(RT[c]+12); x=sum(((f*k*t+p)%1)*2-1 for k,p in((1,0),(1.009,.3),(.992,.6)))/2; w=.5+.5*np.sin(2*np.pi*t/(B/2)*1.); x=np.tanh(2.4*(flt(x,300)*(1-w)+flt(x,1500)*w)); Bs.add(x*env(len(t),.004,9,1,.02),bt(b),.30)
            for s in range(16): Bs.add(acid(hz(38+SEQ[s]+(RT[c]-26)),B/4*.9,900+700*np.sin(b*.7+s*.2)**2,2.8),bt(b,s/4),.13,pan=.4*np.sin(s*1.3))
            for s in(0,3,6,10,13): chord(CH[c],B*.42,5200,.30 if b<12 else .36,bt(b,s/4),.002,.05,7,.016,1.,s)
        for b0 in(12,18):
            for s,m,l in HK: d=l*B/4*.95+.05; x=supersaw(hz(m),d,9,.017,seed=s)+.6*supersaw(hz(m-12),d,7,.013,seed=s+50); Mu.add(np.tanh(1.6*flt(x,9000))*env(len(x),.002,.25,.6,.04)[:,None],bt(b0,s/4),.33)
        for b,c in((16,0),(17,3)):
            chord(CH[c],BAR+.2,1500 if b==16 else 3600,.40,bt(b),.10,.2,9,.012,1.,b)
            for s in range(16): Bs.add(acid(hz(38+SEQ[s]),B/4*.95,400*1.5**((b-16)*2+s/8),2.4),bt(b,s/4),.15,pan=.4*np.sin(s*1.3))
        LAST=(26,38,50,62,69,74); rumble=.48
    elif V=='F':                               # big room in a Japanese scale (A-B-C-E-F): koto, taiko, gold brass
        kk=kick(.43,4.2); kh=flt(kk,160,'high'); kl=flt(kick(drive=2,click=.1),130); drone(55,7.5,.13); CH=[(57,60,64,69),(53,57,60,65),(52,57,59,64),(53,57,60,64)]; RT=[33,29,28,29]
        def koto(m,t0,g,pan=0.,d=1.6):
            n=int(SR/hz(m)); r=np.random.default_rng(int(m*7+t0*3)); L=int(d*SR); y=np.zeros(L); w=flt(r.standard_normal(n),6500); w-=w.mean(); y[:n]=w; k=.4985
            for i in range(n,L,n): e=min(i+n,L); q=y[i-n:i]; y[i:e]=(k*(q+np.roll(q,1)))[:e-i]
            y=y/np.abs(y).max()*env(L,.001,.8,.5,.15); Mu.add(y+.4*flt(y,2200,'high'),t0,g,pan)
        def taiko(t0,g,f=62): t=T(.9); x=np.sin(2*np.pi*np.cumsum(f*(1+.7*np.exp(-t/.03)))/SR)*np.exp(-t/.22)+.35*flt(rng.standard_normal(len(t)),[150,900],'band')*np.exp(-t/.05); Dr.add(np.tanh(2*x),t0,g)
        KT=[(0,69,0),(3,76,0),(6,77,0),(8,76,0),(11,72,0),(12,71,0),(14,69,0),(16,65,0),(19,72,0),(22,76,0),(24,77,0),(27,76,0),(28,72,0),(30,71,0),(32,64,0),(35,71,0),(38,72,0),(40,76,0),(43,81,0),(44,77,0),(46,76,0),(48,77,0),(51,76,0),(54,72,0),(56,71,0),(59,72,0),(60,71,0),(62,69,0)]
        LD=[(0,81,4),(4,84,2),(6,83,2),(8,81,4),(12,77,4),(16,76,6),(22,77,2),(24,81,8),(32,83,4),(36,84,2),(38,83,2),(40,76,4),(44,77,4),(48,81,6),(54,83,2),(56,84,4),(60,88,4)]
        for b in range(0,8):
            chord(CH[b%4],(BAR+.3 if b<7 else 2*B),380*1.36**b,.20+.02*b,bt(b),.5 if b<4 else .03,.3,5,.009,1.,b)
            for s,m,_ in KT:
                if s//16==b%4 and not(b==7 and s%16>7): koto(m,bt(b,(s%16)/4),.42,.35*np.sin(s)); (b>3 and koto(m+12,bt(b,(s%16)/4)+.012,.22,-.35*np.sin(s)))
        for b in range(2,8):
            for q,g in((0,.8),(1.5,.45),(2,.65),(3,.4),(3.5,.5)):
                if not(b==7 and q>1.6): taiko(bt(b,q),g*(.45+.07*b),62 if q in(0,2) else 84)
        build(kh*.5+kk*.5)
        for b in MB:
            c=ci(b); drums(b,b%4==3,kk,.32,.42,.12)
            for q,g in((.75,.35),(1.75,.3),(2.75,.35),(3.25,.3),(3.75,.4)): taiko(bt(b,q),g,96)
            for q in range(4): x=supersaw(hz(RT[c]),B*.42,3,.006,seed=q); Bs.add(np.tanh(2*flt(x,700))*env(len(x),.004,.2,.7,.03)[:,None],bt(b,q+.5),.42)
            chord(CH[c],BAR,3000 if b<12 else 5200,.28,bt(b),.01,.03,7,.013,1.,b)
            for s,m,_ in KT:
                if s//16==c: koto(m+12,bt(b,(s%16)/4),.30,.4*np.sin(s),.7)
        for b0 in(8,12,18):
            for s,m,l in LD: d=l*B/4*.98+.06; x=supersaw(hz(m-(12 if b0==8 else 0)),d,9,.015,seed=s)+.6*supersaw(hz(m-12),d,7,.012,seed=s+50)+(.4*supersaw(hz(m+12),d,7,.015,seed=s+90) if b0==18 else 0); Mu.add(np.tanh(1.3*flt(x,8200 if b0>8 else 5000))*env(len(x),.004,.4,.7,.05)[:,None],bt(b0,s/4),.33)
        for b,c in((16,0),(17,2)):
            chord(CH[c],BAR+.2,1000 if b==16 else 3000,.36,bt(b),.15,.2,9,.012,1.,b); taiko(bt(b),1.); taiko(bt(b,2),.6)
            for s,m,_ in KT:
                if s//16==c: koto(m,bt(b,(s%16)/4),.60,.35*np.sin(s),2.2)
        LAST=(33,45,57,64,69,76,81); rumble=.32
    elif V=='G':                               # trance techno, E minor: galloping bass, gated chords, a line that climbs
        kk=np.tanh(1.2*kick(.38,4.4,1.)); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),125); drone(41.2,7.5,.18); CH=[(64,67,71,76),(60,64,67,72),(62,67,71,74),(62,66,69,74)]; RT=[28,24,31,26]
        LN=[0,7,12,3,7,15,12,7,0,12,19,15,12,7,3,14]; HK=[(0,83,3),(3,81,3),(6,79,2),(8,83,6),(14,86,2),(16,84,3),(19,83,3),(22,79,2),(24,76,8),(32,86,3),(35,83,3),(38,79,2),(40,86,6),(46,88,2),(48,90,3),(51,88,3),(54,86,2),(56,83,8)]
        def line(b,root,cut,g,n=16):
            for s in range(n): Bs.add(acid(hz(root+LN[s]),B/4*.9,cut*(1+.6*np.sin(b*.9+s*.39)**2),2.6),bt(b,s/4),g*(1.2 if s%4==2 else .85),pan=.45*np.sin(s*1.7))
        def zap(t0,g,f=2400,p=0.): t=T(.22); Fx.add(np.sin(2*np.pi*np.cumsum(f*np.exp(-t/.035)+70)/SR)*np.exp(-t/.06),t0,g,pan=p)
        for b in range(8):
            chord(CH[b%4],BAR if b<7 else 2*B,360*1.45**b,.20+.018*b,bt(b),.35 if b<4 else .02,.3,7,.012,1.,b)
            if b>1: line(b,52,300*1.36**b,.05+.018*b,16 if b<7 else 8)
            for q in((0,2.5) if b<7 else (0,)): zap(bt(b,q),.14+.015*b,1800+300*b,.6*(-1)**int(q))
        for b in range(2,4): Dr.add(kl,bt(b),.75); Dr.add(kl,bt(b,2),.5)
        build(kh*.55+kk*.45)
        for b in MB:
            c=ci(b); drums(b,b%4==3,kk,.38,.42,.16)
            for s in range(16):
                if s%4: t=T(B/4*.92); f=hz(RT[c]+12); x=np.tanh(2.6*flt(((f*t)%1)*2-1,420+260*(s%4==2))+.9*np.sin(2*np.pi*f*t)); Bs.add(x*env(len(t),.003,.09,.55,.02),bt(b,s/4),.44)
            for s in(0,3,6,8,11,14): chord(CH[c],B*.40,3000 if b<12 else 6500,.30,bt(b,s/4),.002,.05,7,.014,1.,s)
            line(b,52+(RT[c]-28 if RT[c]<30 else 3),1500 if b<12 else 2600,.09); zap(bt(b,3.5),.12,2800,.5*(-1)**b)
        for b0 in(12,18):
            for s,m,l in HK: d=l*B/4*.97+.06; x=supersaw(hz(m-12),d,9,.016,seed=s)+.55*supersaw(hz(m),d,7,.013,seed=s+50); Mu.add(np.tanh(1.3*flt(x,8500))*env(len(x),.003,.35,.65,.05)[:,None],bt(b0,s/4),.33)
        for b,c in((16,0),(17,1)): chord(CH[c],BAR+.2,1100 if b==16 else 3400,.42,bt(b),.15,.2,9,.012,1.,b); line(b,52,500*2**(b-16),.12)
        LAST=(28,40,52,59,64,71,76); rumble=.42
    elif V=='H':                               # warehouse techno, E phrygian: rumble, steel, one stab and its echoes
        kk=np.tanh(1.5*kick(.36,6.2,1.2)); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),120); drone(41.2,7.5,.26); RT=[28,28,29,28]
        def steel(b,q,g,f,s=0,d=.12): x=metal(f,.7,s); Fx.add(np.tanh(2.6*x)*np.exp(-T(.7)/d),bt(b,q),g,pan=.5*np.sin(s*2.1))
        def stab(b,q,ms,cut,g,n=4):
            for k in range(n): chord(ms,.16,cut*.72**k,g*.55**k,bt(b,q)+k*B*.75,.002,.06,5,.020,1.,k)
        def tube(b,q,g): t=T(.35); x=np.sign(np.sin(2*np.pi*100*t))*.3+flt(rng.standard_normal(len(t)),[2500,6500],'band'); Fx.add(x*np.exp(-t/.07),bt(b,q),g,pan=.6*np.sin(b*3+q))
        for b in range(8):
            for q in((0,2) if b<4 else (0,1,2,3)):
                if not(b==7 and q>1): tube(b,q,.16)
            for q,f in((.75,311),(1.5,185),(2.75,233),(3.25,415)):
                if b>0 and not(b==7 and q>1.6): steel(b,q,.10+.018*b,f,b+int(q*4),.09)
            if b%2: stab(b,0 if b==7 else 1.5,(52,59,64,65),500*1.35**b,.16+.02*b,2 if b==7 else 4)
        for b in range(1,4):
            for q in range(4): Dr.add(kl,bt(b,q),.45+.1*b)
        build(kh*.55+kk*.45)
        for b in MB:
            c=ci(b); hi=b>=12; drums(b,b%4==3,kk,.40,.36,.20)
            t=T(BAR); r=np.random.default_rng(b); x=flt(r.standard_normal(len(t)),[45,120],'band')*4+np.sin(2*np.pi*hz(RT[c]+12)*t); w=.5-.5*np.cos(2*np.pi*np.clip((t%B)/B*1.25-.2,0,1)); Bs.add(np.tanh(1.8*x)*w*env(len(t),.004,9,1,.02),bt(b),.42)
            for q,f in((.75,311),(1.25,466),(1.75,185),(2.75,233),(3.25,415),(3.75,349)): steel(b,q,.24 if hi else .19,f*(1+.03*(b%3)),b+int(q*4),.10)
            for q in((.5,2.25) if not hi else (.5,1.25,2.25,3.5)): stab(b,q,(52,59,64,65) if c!=2 else (53,60,65,67),1900 if not hi else 4200,.36,3)
            for s in range(16): Bs.add(acid(hz(40+(0,0,12,0,1,0,12,0,0,13,0,12,0,1,0,15)[s]),B/4*.85,(600 if not hi else 1300)*(1+np.sin(b*.6+s*.2)**2),3.2),bt(b,s/4),.12 if not hi else .17,pan=.35*np.sin(s*1.3))
            if b>=18: siren(bt(b,2),bt(b+1),hz(76),.08,.10)
        for b in(16,17):
            stab(b,0,(52,59,64,65),900*(b-15),.50,6); stab(b,2.25,(53,60,65,67),1200*(b-15),.40,4)
            for s in range(16): Dr.add(hat(.02),bt(b,s/4),.07+.012*s*(b-15))
            for q in range(4): tube(b,q,.18)
        drone_t=T(2*BAR); Bs.add(np.tanh(3*np.sin(2*np.pi*41.2*drone_t)*(1+.8*np.sin(2*np.pi*drone_t/B)))*env(len(drone_t),.05,9,1,.1),bt(16),.28)
        LAST=(28,40,52,59,64,65); rumble=.60
    elif V=='J':                               # disco house, F minor: octave bass, open hats, strings and a filtered guitar-like pluck
        kk=np.tanh(1.3*kick(.30,4.2,.9)); kh=flt(kk,170,'high'); kl=flt(kick(drive=1.6,click=.1),125); drone(43.65,7.5,.12); RT=[29,25,27,24]
        CH=[(53,60,63,68,72),(49,56,60,65,68),(51,58,61,65,70),(48,55,58,64,70)]
        HK=[(0,72,3),(3,75,3),(6,77,4),(10,75,2),(12,72,4),(16,72,3),(19,75,3),(22,80,4),(26,79,2),(28,77,4),(32,72,3),(35,75,3),(38,77,4),(42,75,2),(44,72,2),(46,70,2),(48,72,3),(51,70,3),(54,67,2),(56,65,8)]
        def bass(b,s,m,d=.9,cut=700,g=.50): t=T(B/4*d*1.9); f=hz(m); x=np.tanh(1.8*flt(((f*t)%1)*2-1+.8*np.sin(2*np.pi*f*t),cut)); Bs.add(x*env(len(t),.004,.16,.45,.03),bt(b,s/4),g)
        def strings(ms,d,cut,g,t0,a=.12,s=0): chord(ms,d,cut,g,t0,a,.25,9,.010,1.,s); t=T(d); v=sum(np.sin(2*np.pi*hz(m+12)*t+.25*np.sin(2*np.pi*5.4*t+m)*np.clip(t*2,0,1)*3) for m in ms[-3:])/3; Mu.add(v*env(len(t),a,9,1,.25),t0,g*.35)
        def pluck(b,s,m,cut,g): x=supersaw(hz(m),B*.45,3,.006,seed=m); Mu.add(flt(x,cut)*np.exp(-T(B*.45)/.085)[:,None],bt(b,s/4),g,pan=None) if 0 else Mu.add(flt(x,cut)*np.exp(-T(B*.45)/.085)[:,None],bt(b,s/4),g)
        for b in range(8):
            L=BAR if b<7 else 2*B; strings(CH[b%4],L+.2*(b<7),500*1.38**b,.20+.02*b,bt(b),.35 if b<4 else .03,b)
            for s in(range(16) if b<7 else range(8)):
                if s%16 in(0,3,6,8,11,14): pluck(b,s,CH[b%4][(s*2)%5]+12,700*1.34**b,.10+.012*b)
                Dr.add(hat(.014),bt(b,s/4),.04+.05*(s%4==2)+.008*b,pan=.4*np.sin(s*1.7))
        for b in range(1,4):
            for q in range(4): Dr.add(kl,bt(b,q),.5+.08*b)
        build(kh*.5+kk*.45)
        for b in MB:
            c=ci(b); hi=b>=18
            for q in range(4):
                Dr.add(kk,bt(b,q),1.); kt.append(bt(b,q)); Dr.add(hat(.13),bt(b,q+.5),.42); Dr.add(hat(.02),bt(b,q+.25),.13,pan=-.4); Dr.add(hat(.02),bt(b,q+.75),.15,pan=.4)
                if q%2: clp(b,q,.50)
            if b%4==3: roll(bt(b,3),bt(b+1),B/4,.22,.42)
            for s,o,g in((0,0,.5),(2,12,.46),(4,0,.36),(6,12,.50),(7,12,.30),(8,0,.46),(10,12,.48),(12,7,.40),(14,12,.52),(15,10,.32)): bass(b,s,RT[c]+12+o,cut=650+(350 if hi else 0),g=g)
            strings(CH[c],BAR+.05,2600 if b<12 else 6000,.26,bt(b),.05,b)
            for s in(2,5,8,11,14): chord(CH[c],B*.24,4200 if not hi else 7000,.26,bt(b,s/4),.002,.04,5,.012,1.,s)
            for s in range(16):
                if s%3!=2: pluck(b,s,CH[c][(s*2+b)%5]+12,3600,.13)
        for b0 in(8,12,18):
            for s,m,l in HK:
                if b0==8 and s<32 and s%16>12: continue
                d=l*B/4*.95+.08; x=supersaw(hz(m),d,7,.011,seed=s)+.5*supersaw(hz(m+12),d,5,.010,seed=s+9); Mu.add(flt(x,3000 if b0==8 else 7500)*env(len(x),.006,.3,.65,.07)[:,None],bt(b0,s/4),.22 if b0==8 else .30)
        for b,c in((16,0),(17,1)): strings(CH[c],BAR+.2,1300 if b==16 else 3800,.42,bt(b),.20,b); [pluck(b,s,CH[c][(s*2)%5]+12,1400*(b-15),.17) for s in range(16) if s%3!=2]
        LAST=(29,41,53,60,63,68,72); rumble=.10
    elif V=='K':                               # melodic techno, A minor: one pulse, a turning arpeggio, a slow lead that opens
        kk=np.tanh(1.35*kick(.34,4.6,1.)); kh=flt(kk,170,'high'); kl=flt(kick(drive=1.8,click=.1),120); drone(55.,7.5,.20); CH=[(57,60,64,71),(53,60,64,69),(55,59,62,69),(52,59,62,67)]; RT=[33,29,31,28]
        HK=[(0,76,6),(6,74,2),(8,72,4),(12,71,4),(16,72,6),(22,69,2),(24,67,4),(28,69,4),(32,74,6),(38,72,2),(40,71,4),(44,67,4),(48,71,6),(54,72,2),(56,76,8)]
        def arp(b,cut,g,o=12):
            for s in range(16 if b!=7 else 8):
                m=CH[b%4][(0,2,1,3,2,0,3,1)[s%8]]+o+(12 if s%16 in(6,13) else 0); x=supersaw(hz(m),B*.55,3,.007,seed=m); w=flt(x,cut*(1+.5*np.sin(b*.9+s*.39)))*np.exp(-T(B*.55)/.12)[:,None]
                for k in range(3): Mu.add(w,bt(b,s/4)+k*B*.75,g*.42**k)
        for b in range(8): arp(b,420*1.42**b,.12+.014*b); chord(CH[b%4],BAR+.3 if b<7 else 2*B,300*1.36**b,.17+.015*b,bt(b),.6 if b<4 else .03,.3,7,.010,1.,b)
        for b in range(1,4):
            for q in range(4): Dr.add(kl,bt(b,q),.5+.09*b)
            for q in range(4): Dr.add(hat(.03),bt(b,q+.5),.06*b)
        build(kh*.5+kk*.45)
        for b in MB:
            c=ci(b); hi=b>=12; drums(b,b%4==3,kk,.38,.34,.14); arp(b if b%4==c else b,2600 if not hi else 5200,.24)
            for s in(2,3,6,7,10,11,14,15): t=T(B/4*.95); f=hz(RT[c]+12); x=np.tanh(2.4*flt(((f*t)%1)*2-1+((f*1.007*t)%1)*2-1,520+240*np.sin(b*.7+s*.3)**2)); Bs.add(x*env(len(t),.004,.12,.6,.02),bt(b,s/4),.46)
            chord(CH[c],BAR,1500 if not hi else 4200,.24,bt(b),.03,.05,7,.011,1.,b)
            if b%2: chord(tuple(m+12 for m in CH[c]),B*1.4,3200,.20,bt(b,2.5),.004,.3,7,.014,1.,b)
        for b0 in(8,12,18):
            for s,m,l in HK: d=l*B/4+.12; t=T(d); f=hz(m)*(1+.004*np.sin(2*np.pi*5*t)*np.clip(t*2,0,1)); x=supersaw(hz(m),d,7,.010,seed=s)+.6*np.sin(2*np.pi*np.cumsum(f)/SR)[:,None]; w=flt(x,1800 if b0==8 else 6500)*env(len(t),.012,.5,.75,.12)[:,None]; Mu.add(w,bt(b0,s/4),.28); Mu.add(w,bt(b0,s/4)+B*.75,.09)
        for b,c in((16,0),(17,1)): arp(b,1100*(b-15),.24); chord(CH[c],BAR+.2,900 if b==16 else 3000,.40,bt(b),.3,.2,9,.011,1.,b)
        LAST=(33,45,57,60,64,71,76); rumble=.34
    elif V=='L':                               # hard dance rave, C minor: piano, hoover, off-beat donk
        kk=np.tanh(1.8*kick(.30,7.,1.3)); kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),125); drone(32.7*2,7.5,.14); RT=[24,32,27,34]; CH=[(48,55,60,63,67),(44,56,60,63,68),(51,55,58,63,70),(46,53,58,62,70)]
        HK=[(0,79,2),(2,79,2),(4,82,2),(6,79,2),(8,77,2),(10,75,2),(12,77,4),(16,75,2),(18,75,2),(20,79,2),(22,80,2),(24,79,2),(26,77,2),(28,75,4),(32,79,2),(34,79,2),(36,82,2),(38,84,2),(40,82,2),(42,79,2),(44,77,4),(48,74,2),(50,77,2),(52,82,2),(54,84,2),(56,86,8)]
        def piano(ms,d,g,t0):
            t=T(d); y=sum(sum(np.sin(2*np.pi*hz(m)*k*(1+.0004*k*k)*t+k)*np.exp(-t*(1.8+1.3*k))/k**.9 for k in range(1,9)) for m in ms)/len(ms); Mu.add(np.tanh(1.6*y)*np.minimum(1,(d-t)/.03)*np.minimum(1,t/.002),t0,g)
        def hoover(m,d,g,t0,s=0): t=T(d); f=hz(m)*2**(-.6*np.exp(-t/.05)); x=sum(((np.cumsum(f*k)/SR+p)%1)*2-1 for k,p in((1,0),(1.012,.3),(.988,.6),(.5,.1),(2.01,.2))); Mu.add(np.tanh(1.1*flt(x,[240,4200],'band'))*env(len(t),.006,.3,.8,.05),t0,g)
        PT=(0,3,6,8,11,14)
        for b in range(8):
            for s in PT:
                if b==7 and s>7: continue
                if b or s==0: piano(CH[b%4],B*(.7 if b>1 else 1.6),.20+.02*b,bt(b,s/4))
            chord(CH[b%4],BAR if b<7 else 2*B,300*1.42**b,.12+.02*b,bt(b),.3 if b<4 else .02,.2,7,.012,1.,b)
        for b in range(2,4): [Dr.add(kl,bt(b,q),.8) for q in range(4)]
        build(kh*.55+kk*.4); siren(bt(5),bt(7,2),130.8,2.,.10)
        for b in MB:
            c=ci(b); hi=b>=12; drums(b,b%4==3,kk,.40,.40,.16)
            for q in range(4): t=T(B*.45); f=hz(RT[c]+24); x=np.sin(2*np.pi*f*t+2.6*np.exp(-t/.05)*np.sin(2*np.pi*f*2*t)); Bs.add(np.tanh(1.7*x)*env(len(t),.003,.14,.4,.02),bt(b,q+.5),.62)
            for s in PT: piano(tuple(m+12 for m in CH[c]),B*.8,.34 if hi else .26,bt(b,s/4))
            chord(CH[c],BAR,5200 if hi else 2600,.17,bt(b),.01,.03,7,.013,1.,b)
            if not hi: hoover(60 if c!=1 else 63,B*1.4,.24,bt(b),b); hoover(CH[c][3],B*.7,.22,bt(b,1.5)); hoover(CH[c][3]-(1 if b%2 else -2),B*1.2,.22,bt(b,2.5))
        for b0 in(12,18):
            for s,m,l in HK: d=l*B/4*.92+.05; x=supersaw(hz(m),d,9,.015,seed=s)+.55*supersaw(hz(m-12),d,7,.013,seed=s+50); Mu.add(np.tanh(1.4*flt(x,9000))*env(len(x),.002,.3,.65,.04)[:,None],bt(b0,s/4),.32)
        for b,c in((16,0),(17,1)): [piano(CH[c],B*1.3,.36,bt(b,s/4)) for s in PT]; chord(CH[c],BAR+.2,800 if b==16 else 3000,.32,bt(b),.12,.2,9,.012,1.,b)
        LAST=(36,48,60,63,67,72,79); rumble=.16
    else:                                      # rawstyle, F minor: the kick is the bass line, brass and a scream on top
        CH=[(53,60,65,68),(49,56,61,65),(51,58,63,67),(48,55,60,64)]; RT=[29,25,27,24]
        def raw(m,d=.36,g=9.):
            t=T(d); f=hz(m+12)+260*np.exp(-t/.018); x=np.tanh(g*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.30)); x=np.tanh(1.8*(flt(x,[90,3400],'band')+.8*flt(x,110))); return (x*np.minimum(1,(d-t)/.02)+.5*flt(kick(d),2500,'high')[:len(t)] if len(kick(d))>=len(t) else x)*.92
        KK=[raw(m) for m in RT]; kk=KK[0]; kh=flt(kk,170,'high'); kl=flt(kick(drive=2,click=.1),125); drone(43.65,7.5,.20)
        HK=[(0,77,3),(3,80,3),(6,84,2),(8,82,3),(11,80,3),(14,79,2),(16,77,3),(19,80,3),(22,85,2),(24,84,6),(30,82,2),(32,84,3),(35,82,3),(38,80,2),(40,82,4),(44,79,4),(48,76,3),(51,79,3),(54,84,2),(56,88,8)]
        def scream(m,d,seed=0): t=T(d); f=hz(m)*(1+.05*np.sin(2*np.pi*27*t))*(1+.25*np.exp(-t/.03)); x=((np.cumsum(f)/SR)%1)*2-1; w=1100+900*np.sin(2*np.pi*t/(B/2)+seed); x=np.tanh(6*flt(x,[700,2600],'band')); return flt(x,6000)*env(len(t),.004,.1,.6,.03)
        for b in range(8):
            chord(CH[b%4],(BAR+.3 if b<7 else 2*B),340*1.42**b,.22+.02*b,bt(b),.5 if b<4 else .02,.3,7,.011,1.,b); t=T(BAR); Fx.add(flt(rng.standard_normal(len(t)),[300,2200],'band')*(.5+.5*np.sin(2*np.pi*t*.8+b)**2)*(.05+.006*b),bt(b),1.)
            if b>1 and b<7:
                for s in range(16): Mu.add(fm(CH[b%4][(s*3)%4]+12,.5,2.2,2.0,.16),bt(b,s/4),.07+.012*b,pan=.6*np.sin(s*1.9))
        for b in range(2,4): Dr.add(kl,bt(b),.9); Dr.add(kl,bt(b,1.5),.5); Dr.add(kl,bt(b,2.5),.6)
        build(kh*.5+kk*.4); siren(bt(5),bt(7,2),174.6,2.,.11)
        for b in MB:
            c=ci(b)
            for q in range(4):
                Dr.add(KK[c],bt(b,q),1.); kt.append(bt(b,q)); Dr.add(hat(.07),bt(b,q+.5),.30)
                for s in(.25,.75): Dr.add(hat(.016),bt(b,q+s),.13,pan=.4*(-1)**q)
                if q%2: clp(b,q,.44)
                if q==3 and b%2: Dr.add(raw(RT[c]+3,.17),bt(b,3.5),.7); Dr.add(raw(RT[c]+5,.15),bt(b,3.75),.7)
            if b%4==3: roll(bt(b,2),bt(b+1),B/4,.22,.44)
            chord(CH[c],BAR,2600 if b<12 else 5000,.24,bt(b),.01,.03,7,.013,1.,b)
            if b<12:
                for s,m in((0,65),(3,65),(6,68),(8,65),(11,64),(14,72)): Mu.add(scream(m,.20,s),bt(b,s/4),.40,pan=.15*(-1)**s)
            for s in(2,6,10,14): chord(tuple(m+12 for m in CH[c]),B*.22,5200,.20,bt(b,s/4),.002,.03,5,.016,1.,s)
        for b0 in(12,18):
            for s,m,l in HK: d=l*B/4*.96+.05; x=supersaw(hz(m),d,9,.017,seed=s)+.7*supersaw(hz(m-12),d,7,.013,seed=s+50); Mu.add(np.tanh(1.7*flt(x,9000))*env(len(x),.002,.3,.65,.04)[:,None],bt(b0,s/4),.36)
        for b,c in((16,0),(17,3)): chord(CH[c],BAR+.2,900 if b==16 else 3200,.42,bt(b),.12,.2,9,.012,1.,b)
        LAST=(29,41,53,60,65,68,77); rumble=.20
    if V!='F': roll(bt(17),bt(18),B/4,.15,.48)
    else: [taiko(bt(17)+i*B/4,.25+.045*i,70+3*i) for i in range(16)]
    rise(bt(16),bt(18),.55)
for b,g in((4,.8),(8,1.25),(12,.75),(16,1.),(18,1.2),(22,1.4)): Fx.add(impact(4.),bt(b),g*(.62 if V!='C' else .5))
for b in(12,22): rise(bt(b-1),bt(b),.4,300,11000,2)
for m in LAST: x=supersaw(hz(m),3.,7,.012,seed=m); Mu.add(flt(x,4200)*np.exp(-T(3.)/.8)[:,None],bt(22),.30)
Dr.add(kick(.7,5),bt(22),1.05)
master(sys.argv[2],Dr,Bs,Mu,Fx,kt,kk,bt(7,2),bt(8),bt(22),rumble)
