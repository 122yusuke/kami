"""tracks.py <paper|sea|blossom> <out.wav> : three original 60 s tracks. Everything is synthesised: no samples, no voice."""
import sys, wave, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly, lfilter
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR = 48000; N = 60*SR; R = np.random.default_rng(11); TAU = 2*np.pi
def tt(d): return np.arange(int(d*SR))/SR
def filt(x, f, k, o=2): return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)
def hz(m): return 440*2**((m-69)/12)
def nz(t): return R.normal(size=len(t))
def saw(f, t, h=40): return sum(np.sin(TAU*f*k*t+k*k)/k for k in range(1, h) if f*k < 15000)*.6
def ad(t, a, d): return np.minimum(1, t/a)*np.exp(-t/d)
def gate(t, d, r=.01): return np.minimum(1, t/.003)*np.clip((d-t)/r, 0, 1)
class Bus:
    def __init__(s): s.x = np.zeros((N+SR*8, 2))
    def add(s, y, t, g=1., pan=0.):
        i = int(round(t*SR)); y = y if y.ndim == 2 else np.stack([y*np.sqrt((1-pan)/2), y*np.sqrt((1+pan)/2)], 1)*1.414
        if 0 <= i < N: y = y[:len(s.x)-i]; s.x[i:i+len(y)] += y*g
def kick(f=47, d=.17, p=150, dr=2.): t = tt(d*2.6); return np.tanh(dr*np.sin(TAU*np.cumsum(f+p*np.exp(-t/.022)+80*np.exp(-t/.005))/SR)*np.exp(-t/d))*np.clip((t[-1]-t)/.03, 0, 1)
def clap(d=.08): t = tt(.35); return filt(nz(t), (900, 6500), 'band')*(sum(np.exp(-np.maximum(t-q, 0)/.011)*(t >= q) for q in (0, .011, .022))*.5+np.exp(-t/d)*(t > .024))*.55
def hat(d, f=8000): t = tt(d*5); return filt(nz(t), f, 'high')*np.exp(-t/d)*.4
def tom(m, d=.2): t = tt(d*4); return np.tanh(1.6*np.sin(TAU*np.cumsum(hz(m)*(1+.8*np.exp(-t/.02)))/SR)*np.exp(-t/d))+.25*filt(nz(t), (300, 3000), 'band')*np.exp(-t/.012)
def bass(m, d, c, dr=1.5, o=4):
    t = tt(d+.04); f = hz(m); x = saw(f, t, 30)*.7+np.sin(TAU*f*t); e = np.exp(-t/.09); return np.tanh((filt(x, c, 'low', o)*e+filt(x, c*.3+70, 'low')*(1-e))*dr)*gate(t, d+.04, .03)
def pluck(m, d=.3, b=1.): t = tt(d*4); return sum(np.sin(TAU*hz(m)*h*t)*np.exp(-t*h**.7/d)/h**(1.6-.6*b) for h in range(1, 9))*np.minimum(1, t/.002)*.6
def koto(m, d=1.4):
    n = int(SR/hz(m)); x = np.zeros(int(d*SR)); x[:n] = R.uniform(-1, 1, n); x[:n] -= np.mean(x[:n]); a = np.zeros(n+2); a[0] = 1; a[n] = -.996*.55; a[n+1] = -.996*.45; y = lfilter([1.], a, x); t = tt(d)[:len(y)]; return filt(y, 180, 'high')*np.exp(-t/(d*.45))*1.3
def chord(ms, d, c, w=.004): t = tt(d); return np.stack([filt(sum(saw(hz(m)*(1+k*w*(1 if ch else -1)), t+ch*.01*m, 26) for m in ms for k in (-1, .4))/len(ms), c, 'low') for ch in (0, 1)], 1)
def noise_rise(d, g=.35): t = tt(d); p = t/d; return filt(nz(t), 1100, 'high')*p**2.4*g+np.sin(TAU*np.cumsum(160*2**(p*3))/SR)*p**2*.10
def crash(d=.5): t = tt(d*4); return filt(R.normal(size=(len(t), 2)), 2300, 'high')*np.exp(-t/d)[:, None]*.32
def boom(): t = tt(1.6); return np.sin(TAU*np.cumsum(34+60*np.exp(-t/.1))/SR)*np.exp(-t/.5)
def snip(): return np.concatenate([hat(.006, 5000)[:1400], np.zeros(1900), hat(.012, 3500)])*2.2
def master(name, out, K, buses, ks, wetness, wide=1.):
    def duck(d, r):
        g = np.ones(len(K.x))
        for k in ks: i = int(k*SR); q = np.arange(int(r*3*SR))/SR; e = len(g[i:i+len(q)]); g[i:i+e] = np.minimum(g[i:i+e], 1-d*np.exp(-(q[:e]/r)**2))
        return g[:, None]
    L = int(2.4*SR); ir = R.normal(size=(L, 2))*np.exp(-np.arange(L)/SR/.55)[:, None]; ir = filt(filt(ir, 300, 'high'), 6500, 'low')/62
    snd = sum(b.x*w for b, w in zip(buses.values(), wetness)); wet = np.stack([fftconvolve(snd[:, c], ir[:, c])[:len(snd)] for c in (0, 1)], 1)
    m = K.x*.95+wet*duck(.7, .14)
    for n, b in buses.items(): m = m+(b.x.mean(1, keepdims=True)*duck(.88, .11) if n == 'bass' else b.x*duck(.6, .13) if n == 'keys' else b.x)
    m = m[:N]; m = filt(m, 28, 'high'); m = m+.3*filt(m, 6000, 'high')-.2*filt(m, (220, 480), 'band'); m = np.tanh(m*1.2); c = 10**(-1.2/20)
    pk = np.abs(resample_poly(m, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)*1.2; g = np.minimum(1, c/np.maximum(pk, 1e-9)); g = uniform_filter1d(minimum_filter1d(g, 241), 241); m = np.clip(m*1.2*g[:, None], -c, c); m[-SR//3:] *= np.linspace(1, 0, SR//3)[:, None]
    q = (m*8388607).astype('<i4'); raw = np.ascontiguousarray(q).view('u1').reshape(-1, 4)[:, :3].tobytes(); w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw); w.close()
def paper(out):                                                          # 120 BPM, 30 bars: disco house, snips and claps
    B = .5; BAR = 2.; S = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []
    CH = ((57, 60, 64, 67), (62, 65, 69, 72), (55, 59, 62, 65), (60, 64, 67, 71)); RT = (33, 38, 31, 36)
    for b in range(30):
        t0 = b*BAR; main = 16 <= b < 24 or 28 <= b < 29.5; mid = 4 <= b < 15; c = b % 4
        if b < 4:
            for q in range(4): F.add(snip(), t0+q*B, .5, (-.4, .4)[q % 2])
            if b >= 2: [D.add(clap(), t0+q*B, .4) for q in (1, 3)]
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(50, .15), t0+q*B, .9 if main else .8); D.add(hat(.06), t0+(q+.5)*B, .75, .2)
            for q in (1, 3): D.add(clap(), t0+q*B, .85 if main else .6)
            for s in range(16): D.add(hat(.013, 9000), t0+s*S, (.4, .16, .28, .24)[s % 4], -.4)
            for s, o in enumerate((0, None, 12, 0, None, 0, 12, None, 0, None, 12, 0, 7, None, 12, 10)):
                if o is not None: Ba.add(bass(RT[c]+o, S*.8, 1500 if main else 700), t0+s*S, .55)
        if b >= 2 and b < 15 or main or 24 <= b < 28:
            for s in ((0, 3, 6, 10, 12, 14) if not 24 <= b < 28 else (0, 6)): Y.add(np.tanh(chord(CH[c], .13 if b < 24 or b >= 28 else .5, 3800 if main else 1200+130*b)*1.4)*ad(tt(.13 if b < 24 or b >= 28 else .5), .002, .07 if b < 24 or b >= 28 else .2)[:, None], t0+s*S, .36)
        if 20 <= b < 24 or b == 28 or 24 <= b < 28 or 6 <= b < 8:
            for s, m in zip((0, 2, 3, 6, 8, 11, 12, 14), (76, 79, 81, 76, 74, 72, 74, 69)): Y.add(pluck(m, .16), t0+s*S, .26, .5*np.sin(s))
        if b in (3, 15, 27):
            for s in range(16): D.add(clap(.04), t0+s*S, .1+.03*s)
    for a in (14, 26): F.add(noise_rise(2*BAR-.2), a*BAR, .8)
    for a in (4, 8, 16, 20, 28): F.add(crash(), a*BAR, .9); F.add(boom(), a*BAR, .35)
    ks.append(59.); K.add(kick(), 59., .9); Y.add(chord(CH[0], .9, 2500)*ad(tt(.9), .003, .3)[:, None], 59., .5); F.add(snip(), 59.5, .7)
    master('paper', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .4, .15, .3))
def sea(out):                                                            # 128 BPM, 32 bars: wide melodic techno
    B = 60/128; BAR = 4*B; S = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []
    CH = ((50, 57, 60, 65), (46, 53, 58, 62), (53, 57, 60, 64), (48, 55, 60, 64)); RT = (26, 22, 29, 24); AR = (0, 7, 12, 15, 12, 7, 10, 12)
    t = tt(60); sw = filt(R.normal(size=(len(t), 2)), 900, 'low')*(.5+.5*np.sin(TAU*t/7.5-1.6))[:, None]**2; F.add(sw*np.where((t < 7.5) | ((t > 45) & (t < 52)) | (t > 56.2), 1, .25)[:, None], 0, .16)
    for b in range(32):
        t0 = b*BAR; main = 16 <= b < 24 or 28 <= b < 30; mid = 8 <= b < 15; c = (b//2) % 4
        if main or mid or 4 <= b < 8:
            for q in range(4): ks.append(t0+q*B); K.add(kick(44, .2, 170, 2.4), t0+q*B, .95 if main else .8)
        if main or mid:
            for q in range(4): D.add(hat(.07, 7500), t0+(q+.5)*B, .6, .1)
            for q in (1, 3): D.add(clap(.12), t0+q*B, .7 if main else .4)
            for s in range(16):
                if s % 4: Ba.add(bass(RT[c]+(12 if s % 8 == 7 else 0), S*.85, 900 if main else 380+40*b), t0+s*S, .6)
                D.add(hat(.012, 10000), t0+s*S, .22+.1*(s % 2), -.3)
        if b < 30: Y.add(chord(CH[c], BAR+.2, (500+90*b if b < 15 else 3600 if main else 900+500*(b % 4)))*np.minimum(1, np.minimum(tt(BAR+.2)/.08, (BAR+.2-tt(BAR+.2))/.2))[:, None], t0, .42 if main else .28)
        if 2 <= b < 15 or 16 <= b < 30:
            for s in range(16): Y.add(pluck(CH[c][0]+24+AR[(s*3) % 8], .10+.14*main, .6+.4*main), t0+s*S, .20 if main else .13+.004*b, .7*np.sin(s*1.9))
        if 18 <= b < 24 or 24 <= b < 27 or b in (28, 29):
            for s, m, d in ((0, 81, 3), (3, 77, 3), (6, 76, 4), (10, 72, 2), (12, 74, 4)): y = chord((m,), S*d*1.1, 4200, .006); Y.add(y*gate(tt(S*d*1.1), S*d, .04)[:, None], t0+s*S, .17)
        if b in (15, 27): [D.add(tom(45+s//4, .12), t0+s*S, .15+.04*s) for s in range(14)]
    for a in (6, 14, 26): F.add(noise_rise(2*BAR-B*.5), a*BAR, .8)
    for a in (4, 8, 16, 20, 28, 30): F.add(crash(.7), a*BAR, .9); F.add(boom(), a*BAR, .6)
    Y.add(chord((38, 50, 57, 65, 69), 3., 2600)*ad(tt(3.), .004, .9)[:, None], 30*BAR, .55); ks.append(30*BAR); K.add(kick(40, .3), 30*BAR)
    master('sea', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .6, .12, .45))
def blossom(out):                                                        # 144 BPM, 36 bars: koto and taiko, then fast trance
    B = 60/144; BAR = 4*B; S = B/4; K, D, Ba, Y, F = (Bus() for _ in range(5)); ks = []
    SC = (62, 63, 67, 69, 70, 74, 75, 79, 81, 82, 86); PH = ((0, 9), (3, 8), (4, 7), (6, 5), (8, 7), (11, 4), (12, 3), (14, 2)); P2 = ((0, 4), (2, 5), (4, 7), (7, 8), (8, 7), (10, 5), (12, 6), (14, 4)); RT = (26, 26, 22, 21)
    for b in range(36):
        t0 = b*BAR; main = 18 <= b < 27 or 31 <= b < 34; mid = 8 <= b < 17; c = b % 4; r = RT[(b//2) % 4]
        if b < 8 or 27 <= b < 31 or main:
            for s, i in (PH if b % 2 == 0 else P2)[::2 if b < 2 else 1]: Y.add(koto(SC[i]+(12 if main and b % 4 == 3 else 0)), t0+s*S, .5 if not main else .42, .5*np.sin(s))
        if 4 <= b < 8:
            for s, m in ((0, 38), (6, 38), (8, 43), (12, 38), (14, 45)): D.add(tom(m, .28), t0+s*S, .7)
        if main or mid:
            for q in range(4): ks.append(t0+q*B); K.add(kick(48, .13, 190, 3.), t0+q*B, .95 if main else .82); D.add(hat(.05), t0+(q+.5)*B, .65, .15)
            for q in range(4):
                for s in (1, 2, 3): Ba.add(bass(r+(12 if s == 3 and main else 0), S*.8, 1600 if main else 350+60*b, 1.8), t0+(q*4+s)*S, .6)
            for q in (1, 3): D.add(clap(.09), t0+q*B, .7 if main else .35)
            for s, m in ((0, 41), (3, 48), (6, 48), (11, 45), (14, 43)): D.add(tom(m, .1), t0+s*S, .28, .4*np.cos(s))
        if main or 12 <= b < 17:
            ms = ((50, 57, 62, 67), (50, 57, 63, 67), (46, 58, 62, 65), (45, 57, 62, 63))[(b//2) % 4]
            for s in range(16):
                if (s*5) % 16 < 10: Y.add(chord(ms, .1, 4500 if main else 1000+200*(b-12))*ad(tt(.1), .002, .06)[:, None], t0+s*S, .30 if main else .2)
        if 27 <= b < 31 or b < 4: Y.add(chord((38, 50, 57, 62), BAR+.3, 500+150*(b % 4))*np.minimum(1, np.minimum(tt(BAR+.3)/.3, (BAR+.3-tt(BAR+.3))/.3))[:, None], t0, .3)
        if b in (7, 17, 30): [D.add(tom(38+s//5, .16), t0+s*S, .2+.045*s, .3*(-1)**s) for s in range(14)]
    for a, d in ((6, 2), (16, 2), (29, 2)): F.add(noise_rise(d*BAR-B*.4), a*BAR, .8)
    for a in (8, 18, 22, 31, 34): F.add(crash(.6), a*BAR, .9); F.add(boom(), a*BAR, .6)
    D.add(tom(36, .6), 34*BAR, 1.); ks.append(34*BAR); [Y.add(koto(m, 2.6), 34*BAR+i*.045, .5) for i, m in enumerate((50, 57, 62, 67, 69, 74))]; [Y.add(koto(m, 2.), 34*BAR+B*(3+i), .4) for i, m in enumerate((75, 74, 69))]
    master('blossom', out, K, dict(bass=Ba, keys=Y, drum=D, fx=F), ks, (0, .5, .22, .45))
if __name__ == '__main__': globals()[sys.argv[1]](sys.argv[2])
