"""music.py <gold|neon|cover> <out.wav> : three original 60 s tracks, all synthesised: no samples, no voice."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trio'))
from tracks import *
def rim(): t = tt(.12); return (np.sin(TAU*1720*t)+.6*np.sin(TAU*2480*t))*np.exp(-t/.012)*.5+filt(nz(t), 2000, 'high')*np.exp(-t/.006)*.3
def ep(m, d): t = tt(d); f = hz(m); return np.sin(TAU*f*t+1.3*np.exp(-t/.35)*np.sin(TAU*f*2*t)+.25*np.exp(-t/.06)*np.sin(TAU*f*14*t))*np.minimum(1, t/.003)*np.exp(-t/(d*.45))*.5
def drop_(m): t = tt(.35); return np.sin(TAU*np.cumsum(hz(m)*(1+.9*(t/.35)**.6))/SR)*np.exp(-t/.07)*np.minimum(1, t/.002)
def sweepdn(d): t = tt(d); return filt(nz(t), 700, 'high')*(1-t/d)**2*.3
def shutter(): t = tt(.12); a = filt(nz(t), 2500, 'high')*np.exp(-t/.006); b = np.roll(filt(nz(t), 1500, 'high')*np.exp(-t/.009), 2600); return (a+.8*b)*.9
def page(d=.22): t = tt(d); return filt(nz(t), (900, 7000), 'band')*np.sin(np.pi*t/d)**2*(1+.5*np.sin(TAU*31*t))*.5
def edge(d, n=.05): t = tt(d); return np.minimum(1, np.minimum(t/n, (d-t)/n))[:, None]
def gold(out):                                                           # 124 BPM, 31 bars: slow, deep, expensive
    B = 60/124; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []
    CH = ((53, 56, 60, 63, 67), (49, 53, 56, 60, 63), (46, 53, 56, 60, 65), (48, 55, 58, 62, 65)); RT = (29, 25, 22, 24); sw = X*.16
    for b in range(31):
        t0 = b*BAR; main = 16 <= b < 24 or 26 <= b < 30; mid = 4 <= b < 15; c = (b//2) % 4 if b < 30 else 0
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(45, .19, 140, 2.0), t0+q*B, .95 if main else .82); D.add(hat(.05, 8500), t0+(q+.5)*B, .55 if main else .35, .2)
            for q in (1, 3): D.add(clap(.11), t0+q*B, .75 if main else .42)
            for s in (3, 6, 11, 14): D.add(rim(), t0+s*X+sw*(s % 2), .30, -.4)
            for s in range(16): D.add(hat(.012, 10500), t0+s*X+sw*(s % 2), (.12, .22, .16, .26)[s % 4], .4)
            for s, o, d in (((0, 0, 1.6), (3, 0, 1), (6, 12, 1), (7, 0, 2), (10, 7, 1), (11, 10, 1), (14, 12, 1.5)) if main else ((2, 0, 1.5), (6, 0, 1.5), (10, 0, 1.2), (13, 7, 1), (14, 12, 1.4))): Ba.add(bass(RT[c]+12+o, X*d, 1300 if main else 500+40*b, 1.9), t0+s*X+sw*(s % 2), .62)
        if b < 30: Y.add(chord(CH[c], BAR+.3, 480+(60*b if b < 16 else 1700 if main else 700))*edge(BAR+.3, .25), t0, .26 if not main else .30)
        if b >= 2 and b < 30:
            for s, i in ((0, 4), (3, 2), (6, 3), (10, 4), (13, 1)) if not 24 <= b < 26 else ((0, 4), (8, 3)): [Y.add(ep(CH[c][i]+12+o, 1.6), t0+s*X+sw*(s % 2), g*(1. if main else .75), .5*(-1)**s) for o, g in ((0, .24), (12, .09))]
        if main:
            for s in (0, 3, 6, 12): Y.add(np.tanh(chord([m+12 for m in CH[c][1:]], .22, 3300)*1.5)*ad(tt(.22), .003, .10)[:, None], t0+s*X, .42)
            if b % 2: [Y.add(pluck(CH[c][i]+24, .22, .9), t0+(8+j)*X, .22, .6*(-1)**j) for j, i in enumerate((4, 3, 2, 1, 2, 3, 4, 4))]
        if b < 6 or 24 <= b < 26: [F.add(drop_(72+(0, 3, 7, 10, 12)[(b*3+j) % 5]), t0+(.5+j*1.37)*B, .28, .7*np.sin(b*2+j*3)) for j in range(1 if b < 2 else 3)]
        if b in (15, 25): [D.add(tom(41+s//3, .12), t0+s*X, .12+.04*s) for s in range(12)]
    F.add(noise_rise(2*BAR-B*.4), 14*BAR, .8); F.add(noise_rise(BAR-B*.4), 25*BAR, .7); F.add(noise_rise(BAR), 5*BAR, .4)
    for a in (4, 6, 8, 16, 20, 26, 30): F.add(crash(.8), a*BAR, .7); F.add(boom(), a*BAR, .7)
    Y.add(chord((29, 41, 53, 56, 60, 63, 67), 3.4, 2600)*ad(tt(3.4), .004, .9)[:, None], 30*BAR, .6); ks.append(30*BAR); K.add(kick(40, .3), 30*BAR)
    master('gold', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .5, .10, .5))
def neon(out):                                                           # 132 BPM, 33 bars: mains hum, then a big bright electro riff
    B = 60/132; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []
    CH = ((57, 60, 64, 69), (53, 57, 60, 67), (48, 55, 60, 64), (55, 59, 62, 67)); RT = (33, 29, 36, 31); RF = (12, None, 12, 15, None, 12, None, 19, None, 17, None, 15, 12, None, 10, None)
    hum = lambda d: (sum(np.sin(TAU*60*h*tt(d)+h)/h**.8 for h in (1, 2, 3, 4, 6, 8, 12))*(1+.25*np.sin(TAU*.7*tt(d))))*np.minimum(1, tt(d)/.4)*np.clip((d-tt(d))/.05, 0, 1); F.add(hum(4*BAR), 0, .085); F.add(hum(1.35), 32*BAR, .05)
    for a in (0, 1.0, 2.2, 3.0): F.add(rim(), a*BAR+.45, .8); F.add(koto(88+int(a*2), .9), a*BAR+.45, .25)
    for b in range(33):
        t0 = b*BAR; main = 16 <= b < 24 or 28 <= b < 32; mid = 4 <= b < 15; c = b % 4 if main or b >= 24 else (b//2) % 4
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(48, .16, 190, 2.8), t0+q*B, .98 if main else .84); D.add(hat(.055, 8000), t0+(q+.5)*B, .75 if main else .5, -.1)
            for q in (1, 3): D.add(clap(.10), t0+q*B, .9 if main else .5)
            for s in range(16):
                if s % 4: Ba.add(bass(RT[c]+(12 if s % 4 == 3 else 0), X*.8, 1900 if main else 420+70*b, 2.2), t0+s*X, .60)
                D.add(hat(.011, 11000), t0+s*X, .24 if s % 2 else .14, .4)
        if 2 <= b < 15 or 24 <= b < 28:
            for s in range(16): Y.add(pluck(CH[c][s*3 % 4]+12*(1+(s//4) % 2)+0, .16, .5+.03*min(b, 15)), t0+s*X, .13+.006*min(b, 15), .7*np.sin(s*2.2))
        if main:
            for s, o in enumerate(RF):
                if o is not None: Y.add(np.tanh(chord((57+o, 69+o, 57+o+7), X*1.5, 6200, .008)*1.6)*gate(tt(X*1.5), X*1.05, .03)[:, None], t0+s*X, .34)
            Y.add(chord(CH[c], BAR, 3400, .009)*edge(BAR, .01), t0, .30)
        elif 6 <= b < 15 or 24 <= b < 28: Y.add(chord(CH[c], BAR+.2, 600+170*(b-4 if b < 15 else (b-23)*2))*edge(BAR+.2, .1), t0, .26)
        if 25 <= b < 28: [Y.add(chord((69+o,), X*2.4, 2600, .006)*gate(tt(X*2.4), X*2, .1)[:, None], t0+s*X, .2) for s, o in ((0, 12), (3, 10), (6, 7), (10, 5), (12, 7))]
        if b in (15, 27): [D.add(clap(.05), t0+s*X, .08+.03*s) for s in range(14)]
    F.add(noise_rise(2*BAR-B*.5), 14*BAR, .9); F.add(noise_rise(2*BAR-B*.5), 26*BAR, .9); F.add(sweepdn(1.2), 24*BAR, .8)
    for a in (4, 6, 8, 12, 16, 20, 28, 32): F.add(crash(.6), a*BAR, .85); F.add(boom(), a*BAR, .6)
    Y.add(chord((33, 45, 57, 64, 69, 72), 2.6, 3200)*ad(tt(2.6), .004, .7)[:, None], 32*BAR, .6); ks.append(32*BAR); K.add(kick(42, .3), 32*BAR); F.add(rim(), 32.72*BAR, 1.2)
    master('neon', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .45, .08, .4))
def cover(out):                                                          # 136 BPM, 34 bars: speed garage, shutters and turning pages
    B = 60/136; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; sh = lambda s: s*X+(X*.30 if s % 2 else 0)
    CH = ((60, 63, 67, 70), (58, 62, 65, 69), (56, 60, 63, 67), (55, 58, 62, 65)); RT = (36, 34, 32, 31)
    def warp(m, d, dr=2.6): t = tt(d+.03); f = hz(m)*(1+.5*np.exp(-t/.018)); ph = TAU*np.cumsum(f)/SR; x = np.sin(ph+1.8*np.exp(-t/.12)*np.sin(ph*2))+.35*np.sin(ph*3); return np.tanh(x*dr*.6)*gate(t, d, .03)
    def organ(ms, d): t = tt(d); return sum(np.sin(TAU*hz(m)*h*t)*g for m in ms for h, g in ((1, 1), (2, .6), (3, .35), (4, .2)))/len(ms)*np.minimum(1, t/.002)*np.exp(-t/(d*.5))*.8
    for b in range(34):
        t0 = b*BAR; main = 16 <= b < 24 or 28 <= b < 32; mid = 4 <= b < 15; c = (b//2) % 4
        if b < 4: F.add(shutter(), t0, 1.); F.add(shutter(), t0+2.5*B, .6, .5)
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(50, .14, 170, 2.6), t0+q*B, .95 if main else .84); D.add(hat(.06, 8200), t0+(q+.5)*B, .7 if main else .5, .15)
            for q in (1, 3): D.add(clap(.07), t0+q*B, .9 if main else .6)
            for s in range(16): D.add(hat(.011, 10500), t0+sh(s), (.14, .30, .10, .26)[s % 4], -.4)
            for s in (3, 7, 10, 15): D.add(rim(), t0+sh(s), .35, .5)
            for s, o, d in ((0, 0, 2), (3, 0, 1), (5, 12, 1), (7, 10, 1), (8, 0, 1.6), (11, 7, 1), (13, 3, 1), (14, 12, 1.4)) if b % 2 == 0 else ((0, 0, 1.4), (2, 12, 1), (5, 7, 1.2), (8, 10, 1), (9, 0, 1.4), (12, 15, 1), (13, 12, 1), (15, 10, .8)): Ba.add(warp(RT[c]+o, X*d) if main else filt(warp(RT[c]+o, X*d), 300+60*b, 'low'), t0+sh(s), .55)
        if b >= 2 and not b in (15,) and b < 32:
            br = 24 <= b < 28
            for s in ((0, 3, 9, 14) if not br else (0, 10)): Y.add(organ([m+(12 if main else 0) for m in CH[c]], .30 if not br else 1.1), t0+sh(s), .42 if main else .26+.01*min(b, 12))
        if main or 24 <= b < 28: Y.add(chord(CH[c], BAR+.1, 2300 if main else 900)*edge(BAR+.1, .03), t0, .20)
        if main and b % 2: [Y.add(pluck(CH[c][i]+12, .15, 1.), t0+sh(8+j), .26, .5*(-1)**j) for j, i in ((0, 3), (1, 2), (3, 3), (5, 1), (6, 2), (7, 3))]
        if 4 <= b < 8: [F.add(page(), t0+q*B-.05, .55, .4) for q in (0, 2)]
        if 12 <= b < 15: [F.add(page(.2), t0+q*B-.02, .6, -.3) for q in (0, 2)]; F.add(shutter(), t0+B, .5)
        if 16 <= b < 24: F.add(shutter(), t0, .7); F.add(page(.25), t0-.05, .6)
        if b in (15, 27): [D.add(clap(.05), t0+s*X, .08+.035*s) for s in range(13)]
    for i in range(3): F.add(page(.4), (8+i*4/3)*BAR, .9)
    F.add(noise_rise(2*BAR-B*.5), 14*BAR, .8); F.add(noise_rise(BAR*1.5), 26.3*BAR, .8)
    for a in (4, 8, 16, 20, 28, 32): F.add(crash(.6), a*BAR, .8); F.add(boom(), a*BAR, .6)
    Y.add(organ((48, 55, 60, 63, 67, 70), 2.4), 32*BAR, .7); ks.append(32*BAR); K.add(kick(44, .28), 32*BAR); F.add(shutter(), 33.6*BAR, 1.1)
    master('cover', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .35, .08, .35))
if __name__ == '__main__': globals()[sys.argv[1]](sys.argv[2])
