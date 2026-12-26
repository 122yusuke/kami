"""music.py <laser|riot|prism|stage|mirror|fire> <out.wav> : original 60 s club tracks, all synthesised: no samples, no voice."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trio'))
from tracks import *
edge = lambda d, n=.05: np.minimum(1, np.minimum(tt(d)/n, (d-tt(d))/n))[:, None]
def acid(m, d, c, acc=1., slide=None):                                    # a squelching line: saw through a resonant, falling filter
    t = tt(d+.03); f = hz(m)*np.ones(len(t)) if slide is None else hz(m+(slide-m)*np.clip((t-d*.4)/(d*.5), 0, 1)); ph = np.cumsum(f)/SR; x = 2*(ph % 1)-1; cut = np.clip(c*(1+2.6*acc)*np.exp(-t/(.05+.05*acc))+c*.45, 60, 9000); lo = bp = 0.; y = np.empty(len(t)); fc = 2*np.sin(np.pi*np.minimum(cut, 9000)/SR/2); q = .13
    for i in range(len(t)):
        for _ in range(2): lo += fc[i]*bp; hp = x[i]-lo-q*bp; bp += fc[i]*hp
        y[i] = lo+.35*bp
    return np.tanh(y*(1.2+.8*acc))*gate(t, d+.03, .02)
def snare(d=.12): t = tt(.4); return np.tanh((np.sin(TAU*np.cumsum(185+90*np.exp(-t/.015))/SR)*np.exp(-t/.07)*1.1+filt(nz(t), 1300, 'high')*np.exp(-t/d)*.8)*1.6)*.8
def reese(m, d, c): t = tt(d); f = hz(m); return np.stack([np.tanh(filt(sum(saw(f*r, t+ph, 40) for r, ph in ((1, .0+ch*.3), (1.007, .7), (.993, 1.9-ch*.4)))/2.4, c, 'low', 3)*2.2) for ch in (0, 1)], 1)+(np.sin(TAU*f*t)*.55)[:, None]
def blip(m, d=.05): t = tt(d*3); return np.sign(np.sin(TAU*hz(m)*t))*np.exp(-t/d)*.3
def laser(out):                                                          # 140 BPM, 35 bars: peak-time techno, acid and a rolling low end
    B = 60/140; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; P = (0, 0, 12, 0, 3, 0, 12, 10, 0, 0, 15, 12, 0, 3, 7, 10); cache = {}
    for b in range(35):
        t0 = b*BAR; main = 20 <= b < 28 or 30 <= b < 34; mid = 4 <= b < 19; ro = 33 if b % 8 < 6 else 31
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(46, .19, 200, 3.4), t0+q*B, 1. if main else .88); D.add(hat(.07, 7000), t0+(q+.5)*B, (.8 if main else .55) if b >= 8 else .0, .1)
            for s in range(16):
                if s % 4: Ba.add(bass(ro, X*.92, 260 if not main else 420, 2.4), t0+s*X, .50)
                if b >= 6: D.add(hat(.012, 10500), t0+s*X, .14+.12*(s % 4 == 2), -.35)
            if b >= 12:
                for q in (1, 3): D.add(clap(.10), t0+q*B, .8 if main else .5)
            if main and b % 4 == 3: [D.add(tom(43+i*2, .08), t0+(12+i)*X, .35) for i in range(4)]
        if 6 <= b < 28 and b != 19 or 30 <= b < 34:
            c = int((280+130*(b-6)) if b < 19 else 2300 if main else 900)
            for s, o in enumerate(P):
                key = (ro+12+o, c, s % 4 == 3 or s in (2, 10))
                if key not in cache: cache[key] = acid(key[0], X*.95, c, 1. if key[2] else .35, None)
                Y.add(cache[key], t0+s*X, (.30 if main else .16+.007*b), .25*np.sin(s))
        if main:
            for s in (0, 3, 6, 11, 14): Y.add(np.tanh(chord((57, 60, 64), .30, 4200, .007)*1.6)*ad(tt(.30), .002, .11)[:, None], t0+s*X, .34)
        if b < 4: F.add(chord((33, 45), BAR+.4, 200+120*b)*edge(BAR+.4, .3), t0, .30); F.add(blip(93-12*(b % 2)), t0+.5*B, .5, (-1)**b*.6)
        if 28 <= b < 30: Y.add(chord((57, 64, 69, 72), BAR+.1, 700+900*(b-28))*edge(BAR+.1, .1), t0, .32); [Y.add(pluck(81+(0, 3, 7, 12)[s % 4], .2, .8), t0+s*X*2, .14, .6*(-1)**s) for s in range(8)]
        if b in (18, 29): [D.add(snare(.07), t0+s*X, .10+.035*s) for s in range(16)]
    F.add(noise_rise(3*BAR), 16*BAR, .9); F.add(noise_rise(2*BAR-B*.3), 28*BAR, .8)
    for a in (4, 8, 12, 16, 20, 24, 30, 34): F.add(crash(.6), a*BAR, .8); F.add(boom(), a*BAR, .8)
    Y.add(chord((33, 45, 57, 60, 64), 2.6, 2600)*ad(tt(2.6), .004, .7)[:, None], 34*BAR, .6); ks.append(34*BAR); K.add(kick(42, .3), 34*BAR)
    master('laser', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .35, .14, .5))
def riot(out):                                                           # 172 BPM, 43 bars: drum and bass
    B = 60/172; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; RT = (29, 29, 32, 27)
    for b in range(43):
        t0 = b*BAR; main = 20 <= b < 32 or 36 <= b < 42; mid = 6 <= b < 19; c = (b//2) % 4
        if main or mid:
            kk = (0, 10) if b % 4 != 3 else (0, 7, 10); [(ks.append(t0+s*X), K.add(kick(52, .12, 210, 3.), t0+s*X, 1. if main else .9)) for s in kk]
            [D.add(snare(.13 if main else .10), t0+s*X, 1.0 if main else .78) for s in (4, 12)]
            [D.add(snare(.04), t0+s*X, .16, .2) for s in ((7, 9, 15) if b % 2 else (7, 14))]
            for s in range(16): D.add(hat(.045 if s % 4 == 2 else .013, 9000), t0+s*X, .42 if s % 4 == 2 else (.22, .30)[s % 2], -.3 if s % 2 else .3)
        if main:
            for s, l, o in ((0, 3, 0), (3, 3, 0), (6, 2, 12), (8, 2, 3), (11, 3, 0), (14, 2, -2)) if b % 2 == 0 else ((0, 4, 0), (5, 1, 12), (6, 4, 0), (11, 1, 10), (12, 4, 5)): Ba.add(reese(RT[c]+12+o, X*l, 500+2400*abs(np.sin(b*1.3+s*.7)))*gate(tt(X*l), X*l-.012, .01)[:, None], t0+s*X, .62)
        elif mid: Ba.add(reese(RT[c]+12, BAR*.98, 160+50*(b-6))*edge(BAR*.98, .02), t0, .46)
        elif b < 6: F.add(reese(29, BAR+.1, 110+40*b)*edge(BAR+.1, .1), t0, .30); [F.add(blip(77+(0, 12, 7, 3)[s % 4], .02), t0+s*X*2, .16+.03*b, .7*(-1)**s) for s in range(8)]
        if main or 10 <= b < 19:
            for s in ((0, 3, 6) if b % 2 == 0 else (0, 10)): Y.add(np.tanh(chord([m+RT[c]+36 for m in (0, 3, 7, 10)], .22, 4600 if main else 1500, .007)*1.7)*ad(tt(.22), .002, .08)[:, None], t0+s*X, .38 if main else .24)
        if 32 <= b < 36: Y.add(chord([m+RT[b % 4]+36 for m in (0, 3, 7, 10, 14)], BAR+.1, 800+300*(b-32))*edge(BAR+.1, .12), t0, .32); [Y.add(pluck(RT[b % 4]+60+(0, 7, 3, 10)[s % 4], .3, .7), t0+s*X*2, .15, .6*(-1)**s) for s in range(8)]
        if b in (18, 35): [D.add(snare(.06), t0+s*X, .12+.04*s) for s in range(16)]
        if 16 <= b < 19: [F.add(blip(65+int(q), .03), t0+q*B, .35) for q in range(4)]
    F.add(noise_rise(3*BAR), 16*BAR, .9); F.add(noise_rise(2*BAR), 34*BAR-.05, .9)
    for a in (6, 10, 12, 14, 20, 26, 36, 42): F.add(crash(.55), a*BAR, .85); F.add(boom(), a*BAR, .7)
    Y.add(np.tanh(chord((29, 41, 53, 60, 65), 1.3, 4000)*1.6)*ad(tt(1.3), .003, .45)[:, None], 42*BAR, .65); ks.append(42*BAR); K.add(kick(44, .28), 42*BAR)
    master('riot', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .32, .10, .4))
def prism(out):                                                          # 148 BPM, 37 bars: hard trance, glass bells
    B = 60/148; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; CH = ((54, 57, 61, 66), (50, 54, 57, 62), (57, 61, 64, 69), (52, 56, 59, 64)); RT = (30, 26, 33, 28); AR = (0, 1, 2, 3, 2, 1, 3, 2)
    def bell(m, d=1.2): t = tt(d); return sum(np.sin(TAU*hz(m)*h*t)*g*np.exp(-t*r/d) for h, g, r in ((1, 1, 4), (2.76, .5, 7), (5.4, .28, 11), (8.93, .14, 18)))*np.minimum(1, t/.001)*.5
    def smash(): t = tt(.9); return filt(nz(t), 4200, 'high')*np.exp(-t/.09)*.5+sum(bell(R.uniform(88, 112), .9)*.10*np.concatenate([np.zeros(z := int(R.uniform(0, .25)*SR)), np.ones(len(t)-z)]) for _ in range(14))
    for b in range(37):
        t0 = b*BAR; main = 18 <= b < 26 or 29 <= b < 36; mid = 4 <= b < 17; c = b % 4
        if main or mid:
            for q in range(4):
                ks.append(t0+q*B); K.add(kick(50, .15, 210, 3.6), t0+q*B, 1. if main else .88); D.add(hat(.06, 8000), t0+(q+.5)*B, .8 if main else .5, .1)
                for s in (1, 2, 3): Ba.add(bass(RT[c]+(12 if s == 2 else 0), X*.85, 1500 if main else 380+60*b, 2.2), t0+q*B+s*X, .58 if s == 2 else .42)
            if b >= 8: [D.add(clap(.09), t0+q*B, .85 if main else .5) for q in (1, 3)]
            for s in range(16): D.add(hat(.011, 11000), t0+s*X, .13+.10*(s % 2), -.4)
        if 2 <= b < 17 or 26 <= b < 29 or main:
            for s in range(16): m = CH[c][AR[s % 8]]+(24 if s % 3 == 0 else 12); Y.add(np.tanh(chord((m,), X*1.3, 5200 if main else 500+190*min(b, 16), .009)*1.4)*gate(tt(X*1.3), X*.8, .04)[:, None], t0+s*X, .30 if main else .20, )
        if main:
            Y.add(chord([m+12 for m in CH[c]], BAR, 4800, .010)*edge(BAR, .01), t0, .34)
            for s, i, l in ((0, 3, 3), (3, 2, 3), (6, 3, 4), (10, 1, 2), (12, 2, 4)): Y.add(chord((CH[c][i]+24,), X*l, 6500, .008)*gate(tt(X*l), X*l*.9, .04)[:, None], t0+s*X, .26)
        elif b < 4 or 26 <= b < 29: Y.add(chord(CH[c], BAR+.3, 420+260*(b if b < 4 else b-25))*edge(BAR+.3, .2), t0, .34)
        if b < 8 or 26 <= b < 29: [F.add(bell(CH[c][i]+24+12*(i == 3)), t0+s*X, .22, .6*np.sin(s*2.)) for s, i in ((0, 3), (5, 1), (10, 2))]
        if b in (16, 28): [D.add(snare(.05), t0+s*X, .10+.035*s) for s in range(16)]
    for a, g in ((6, .7), (7, 1.), (10, .6), (11.333, .6), (12.667, .6), (17, .8), (18, 1.), (29, 1.)): F.add(smash(), a*BAR, g)
    F.add(noise_rise(3*BAR-B*.3), 14*BAR, .8); F.add(noise_rise(2*BAR), 27*BAR, .8)
    for a in (4, 8, 18, 22, 29, 33, 36): F.add(crash(.6), a*BAR, .85); F.add(boom(), a*BAR, .7)
    Y.add(chord((30, 42, 54, 61, 66, 69), 2.2, 3600)*ad(tt(2.2), .004, .7)[:, None], 36*BAR, .6); [F.add(bell(m, 1.6), 36*BAR+i*.06, .3) for i, m in enumerate((78, 85, 90, 93))]; ks.append(36*BAR); K.add(kick(42, .3), 36*BAR)
    master('prism', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .45, .08, .55))
def swell(d, up=True):                                                   # a crowd-like roar: many bands of breath, no voices
    t = tt(d); e = np.clip(t/d, 0, 1)**1.6 if up else np.exp(-t/(d*.35)); return np.stack([sum(filt(nz(t), c, 'band', 2)*g*(1+.35*np.sin(TAU*r*t+ch*2)) for c, g, r in (((500, 900), 1., 3.1), ((1000, 1700), .8, 4.3), ((2300, 3400), .4, 5.7))) for ch in (0, 1)], 1)*e[:, None]*.5
def stage(out):                                                          # 128 BPM, 32 bars: main-room house, hands up
    B = 60/128; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; CH = ((53, 56, 60, 63), (49, 53, 56, 60), (56, 60, 63, 68), (51, 55, 58, 63)); RT = (29, 25, 32, 27); HK = ((0, 3), (3, 2), (6, 3), (8, 1), (11, 2), (14, 3))
    for b in range(32):
        t0 = b*BAR; main = 16 <= b < 24 or 26 <= b < 31; mid = 4 <= b < 15; c = b % 4
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(48, .20, 210, 3.2), t0+q*B, 1. if main else .9); D.add(hat(.08, 7500), t0+(q+.5)*B, .8 if main else .5, .1); Ba.add(bass(RT[c]+12, B*.46, 1300 if main else 500, 2.2), t0+(q+.5)*B, .72); Ba.add(bass(RT[c]+12, X*.8, 900, 2.), t0+q*B+3*X, .34)
            [D.add(clap(.13), t0+q*B, .95 if main else .7) for q in (1, 3)]
            for s in range(16): D.add(hat(.012, 11000), t0+s*X, .14+.1*(s % 4 == 2), -.4)
        if main or 4 <= b < 15:
            for s, i in HK: Y.add(np.tanh(chord([m+12 for m in CH[c]]+[CH[c][i]+24], X*2.2, 6500 if main else 900+240*b, .010)*1.5)*ad(tt(X*2.2), .003, .16)[:, None], t0+s*X, .46 if main else .24)
        if main:
            Y.add(chord([m+12 for m in CH[c]], BAR, 3200, .010)*edge(BAR, .01), t0, .24)
            for s, i, l in ((0, 3, 3), (3, 2, 3), (6, 3, 2), (8, 1, 3), (11, 2, 3), (14, 3, 2)): Y.add(pluck(CH[c][i]+24, .5, .9), t0+s*X, .40, .3*(-1)**s)
        if b < 4 or 24 <= b < 26: Y.add(chord(CH[c], BAR+.3, 350+250*(b if b < 4 else 3+3*(b-24)))*edge(BAR+.3, .25), t0, .36); [F.add(pluck(CH[c][i]+24, .6, .5), t0+j*B*.75, .16, .6*(-1)**j) for j, i in enumerate((0, 2, 3, 1, 2))]; F.add(kick(42, .16, 90, 1.5), t0, .5); F.add(kick(42, .14, 90, 1.5), t0+.75*B, .3)
        if b in (14, 25): [D.add(snare(.06), t0+s*X, .12+.04*s) for s in range(16)]
        if b == 15: [(F.add(boom(), t0+q*B, .7), D.add(clap(.2), t0+q*B, .9)) for q in range(3)]
    F.add(noise_rise(3*BAR), 12*BAR, .9); F.add(noise_rise(2*BAR), 24*BAR, .8); F.add(swell(2*BAR), 2*BAR, .35); F.add(swell(3*BAR), 13*BAR-B, .45)
    for a in (4, 8, 16, 20, 26, 30, 31): F.add(crash(.6), a*BAR, .9); F.add(boom(), a*BAR, .8)
    for a in (16, 26, 31): F.add(swell(2.4, False), a*BAR, .45); F.add(filt(nz(tt(1.6)), 3000, 'high')*np.exp(-tt(1.6)/.5), a*BAR, .35)
    Y.add(chord((29, 41, 53, 60, 65, 68), 1.7, 4200)*ad(tt(1.7), .004, .7)[:, None], 31*BAR, .6); ks.append(31*BAR); K.add(kick(42, .3), 31*BAR); master('stage', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .40, .12, .5))
def mirror(out):                                                         # 124 BPM, 31 bars: disco house
    B = 60/124; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; CH = ((57, 60, 64, 67, 71), (50, 57, 60, 65, 69), (55, 59, 62, 65, 69), (52, 55, 60, 64, 71)); RT = (33, 26, 31, 24); SW = .16*X
    def strings(ms, d, c): t = tt(d); return chord(ms, d, c, .013)*(1+.12*np.sin(TAU*5.4*t))[:, None]
    def bell(m, d=1.): t = tt(d); return (np.sin(TAU*hz(m)*t+1.6*np.sin(TAU*hz(m)*3.5*t)*np.exp(-t*7))*np.exp(-t*4.5))*.4
    for b in range(31):
        t0 = b*BAR; main = 16 <= b < 24 or 26 <= b < 30; mid = 4 <= b < 15; c = b % 4; at = lambda s: t0+s*X+(SW if s % 2 else 0)
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(50, .15, 190, 2.8), t0+q*B, 1. if main else .9); D.add(hat(.10, 7000), t0+(q+.5)*B, .85 if main else .6, .1)
            [D.add(clap(.12), t0+q*B, .85 if main else .65) for q in (1, 3)]
            for s in range(16): D.add(hat(.014, 10000), at(s), .15+.12*(s % 4 == 3), -.35)
            for s, o, l in ((0, 0, 1.6), (2, 12, 1), (3, 12, .8), (5, 0, .9), (6, 12, 1.2), (8, 0, 1.4), (10, 12, 1), (11, 10, .8), (13, 7, .9), (14, 12, 1.2)): Ba.add(bass(RT[c]+12+o, X*l, 1700 if main else 700, 1.9), at(s), .66)
        if main or 6 <= b < 15:
            for s in ((2, 5, 8, 11, 14) if b % 2 == 0 else (0, 3, 6, 10, 13)): Y.add(np.tanh(chord([m+12 for m in CH[c]], .2, 5200 if main else 700+220*b, .006)*1.5)*ad(tt(.2), .002, .08)[:, None], at(s), .40 if main else .28)
        if main: Y.add(strings([m+12 for m in CH[c][1:]], BAR, 4200)*edge(BAR, .02), t0, .30); [Y.add(strings((m,), X*2, 7000)*ad(tt(X*2), .006, .12)[:, None], at(s), .26) for s, m in zip(range(8), [CH[c][i]+24 for i in (0, 1, 2, 3, 4, 3, 2, 4)]) if b % 4 == 3]
        if b < 4 or 24 <= b < 26: Y.add(strings(CH[c], BAR+.3, 400+300*(b if b < 4 else b-23))*edge(BAR+.3, .3), t0, .34)
        if b < 8 or 24 <= b < 26 or main and b % 2: [F.add(bell(CH[c][(j*2) % 5]+24), at(s), .20, .6*np.sin(j*2.)) for j, s in enumerate((0, 3, 6, 9, 12))]
        if b in (14, 25): [D.add(tom(48-s//2, .1), t0+s*X, .14+.03*s) for s in range(0, 16)]
    F.add(noise_rise(3*BAR-B), 12*BAR, .7); F.add(noise_rise(2*BAR), 24*BAR, .7)
    for a in (4, 8, 16, 20, 26, 30): F.add(crash(.6), a*BAR, .85); F.add(boom(), a*BAR, .6)
    Y.add(strings((45, 57, 64, 67, 71, 76), 1.9, 4800)*ad(tt(1.9), .004, .7)[:, None], 30*BAR, .55); [F.add(bell(m, 1.6), 30*BAR+i*.07, .3) for i, m in enumerate((81, 84, 88, 91, 95))]; ks.append(30*BAR); K.add(kick(46, .25), 30*BAR); master('mirror', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .38, .10, .5))
def fire(out):                                                           # 132 BPM, 33 bars: bass house, a growl that answers the kick
    B = 60/132; BAR = 4*B; X = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []; RT = (28, 28, 31, 26); cache = {}
    def growl(m, d, r, dp=1.): t = tt(d); w = .5+.5*np.sin(TAU*r*t-1.2); f = hz(m); x = np.tanh((2*((f*t) % 1)-1+1.2*np.sin(TAU*f*t+3.2*dp*w*np.sin(TAU*f*2*t)))*1.6); lo = filt(x, 420, 'low'); hi = filt(x, (500, 3600), 'band'); return np.tanh((lo*1.0+hi*(.25+1.3*w))*1.7)*gate(t, d-.012, .01)*.62
    def crackle(d): t = tt(d); x = np.zeros(len(t)); i = R.integers(0, len(t), int(d*34)); x[i] = R.uniform(-1, 1, len(i))**3*7; return filt(x, 1800, 'high')*1.6+filt(nz(t), (90, 420), 'band')*.35*(1+.5*np.sin(TAU*.7*t))
    PT = (((0, 3, 4, 0), (4, 2, 8, 12), (7, 3, 4, 0), (11, 2, 8, 3), (14, 2, 16, 10)), ((0, 2, 8, 0), (3, 3, 4, 12), (6, 2, 16, 0), (10, 4, 8, 3), (14, 2, 4, 5)))
    for b in range(33):
        t0 = b*BAR; main = 16 <= b < 24 or 27 <= b < 32; mid = 4 <= b < 15; c = (b//2) % 4
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(45, .20, 210, 3.8), t0+q*B, 1. if main else .9); D.add(hat(.06, 8000), t0+(q+.5)*B, .8 if main else .45, .1)
            [D.add(clap(.10), t0+q*B, .95 if main else .6) for q in (1, 3)]; [D.add(tom(55, .05), t0+s*X, .22, .3) for s in (3, 6, 11)]
            for s in range(16): D.add(hat(.012, 11000), t0+s*X, .13+.1*(s % 2), -.35)
        if main:
            for s, l, r, o in PT[b % 2]:
                key = (RT[c]+12+o, l, r)
                if key not in cache: cache[key] = growl(RT[c]+12+o, X*l, r/(4*B))
                Ba.add(cache[key], t0+s*X, .78)
            for s in (0, 6, 12) if b % 4 != 3 else (0, 3, 6, 9, 12): Y.add(np.tanh(chord([RT[c]+m for m in (24, 31, 36, 39)], .24, 5200, .009)*2)*ad(tt(.24), .002, .09)[:, None], t0+s*X, .32)
        elif mid:
            for s in (2, 3, 6, 10, 11, 14): Ba.add(bass(RT[c]+12, X*.85, 300+60*b, 2.6), t0+s*X, .70)
            if b >= 8: [Y.add(np.tanh(chord([RT[c]+m for m in (24, 31, 34)], .2, 700+200*b, .007)*1.6)*ad(tt(.2), .002, .08)[:, None], t0+s*X, .26) for s in (3, 9, 14)]
        if b < 4 or 24 <= b < 27: Y.add(chord((28, 40, 47), BAR+.3, 220+170*(b if b < 4 else b-23))*edge(BAR+.3, .25), t0, .40)
        if 24 <= b < 27: [Y.add(pluck(64+(0, 3, 7, 10)[s % 4], .6, .5), t0+s*2*X, .16, .6*(-1)**s) for s in range(8)]
        if b in (14, 26): [D.add(snare(.06), t0+s*X, .12+.04*s) for s in range(16)]
    F.add(crackle(7.6), 0, .55); F.add(crackle(5.4), 24*BAR, .5); F.add(crackle(1.7), 32*BAR, .6); F.add(noise_rise(3*BAR), 12*BAR, .9); F.add(noise_rise(2*BAR), 25*BAR, .8)
    for a in (2, 4, 8, 16, 20, 27, 31, 32): F.add(crash(.5), a*BAR, .8); F.add(boom(), a*BAR, .9); F.add(filt(nz(tt(1.4)), (120, 1500), 'band')*np.exp(-tt(1.4)/.35)*np.minimum(1, tt(1.4)/.03), a*BAR, .9)
    Y.add(np.tanh(chord((28, 40, 52, 59, 64), 1.7, 3600)*1.5)*ad(tt(1.7), .004, .55)[:, None], 32*BAR, .6); ks.append(32*BAR); K.add(kick(40, .32), 32*BAR); master('fire', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .32, .14, .5))
if __name__ == '__main__': globals()[sys.argv[1]](sys.argv[2])
