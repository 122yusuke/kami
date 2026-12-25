"""music.py <out.wav> : original 128 BPM groove, 32 bars = 60 s. Everything is synthesised, no samples, no voice."""
import sys, wave, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR = 48000; B = 60/128; BAR = 4*B; S16 = B/4; N = 60*SR; R = np.random.default_rng(7)
def tt(d): return np.arange(int(d*SR))/SR
def filt(x, f, k, o=2): return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)
def hz(m): return 440*2**((m-69)/12)
def saw(f, t, h=30): return sum(np.sin(2*np.pi*f*k*t+k)/k for k in range(1, h) if f*k < 16000)*.6
class Bus:
    def __init__(s): s.x = np.zeros((N+SR*6, 2))
    def add(s, y, t, g=1., pan=0.):
        i = int(round(t*SR)); y = y if y.ndim == 2 else np.stack([y*np.sqrt((1-pan)/2), y*np.sqrt((1+pan)/2)], 1)*1.414
        if 0 <= i < N: s.x[i:i+len(y)] += y[:len(s.x)-i]*g
kick, drum, bass, keys, fx = (Bus() for _ in range(5))
def K():
    t = tt(.42); f = 47+150*np.exp(-t/.022)+60*np.exp(-t/.006); y = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.17); return np.tanh(2.0*y)*np.minimum(1, (t[-1]-t)/.03)
def clap():
    t = tt(.3); e = sum(np.exp(-np.maximum(t-d, 0)/.011)*(t >= d) for d in (0, .011, .022))*.5+np.exp(-t/.075)*(t > .024); return filt(R.normal(size=len(t)), (900, 6500), 'band')*e*.55
def hat(d, f=8000): t = tt(d*5); return filt(R.normal(size=len(t)), f, 'high')*np.exp(-t/d)*.4
def bongo(m): t = tt(.25); return np.sin(2*np.pi*np.cumsum(hz(m)*(1+.35*np.exp(-t/.012)))/SR)*np.exp(-t/.055)+.12*filt(R.normal(size=len(t)), 2500, 'high')*np.exp(-t/.006)
def bas(m, d, cut):
    t = tt(d+.05); f = hz(m); x = saw(f, t, 24)*.7+np.sin(2*np.pi*f*t); e = np.minimum(1, t/.004)*np.minimum(1, np.maximum(d+.05-t, 0)/.04); b = filt(x, cut, 'low', 4); a = filt(x, cut*.35+60, 'low', 2); q = np.exp(-t/.07); return np.tanh((b*q+a*(1-q))*1.5)*e
def organ(ms, d=.13):
    t = tt(d*5); y = sum(sum(g*np.sin(2*np.pi*hz(m)*h*t+h) for h, g in ((1, 1), (2, .7), (3, .45), (4, .25), (6, .2))) for m in ms)/len(ms); return np.tanh(y*1.3)*np.exp(-t/d)*np.minimum(1, t/.002)
def squelch(m, d, p):
    t = tt(d); x = saw(hz(m), t, 40); c = 500+2600*p; e = np.exp(-t/.09); y = filt(x, (c*.7, c*1.35), 'band')*1.7+filt(x, c, 'low')*.5; return np.tanh(y*2.2)*(.25+.75*e)*np.minimum(1, np.minimum(t/.003, (d-t)/.01))
def pluck(m): t = tt(.8); return sum(np.sin(2*np.pi*hz(m)*h*t)*np.exp(-t*h/.22)/h for h in (1, 2, 3, 5))*np.minimum(1, t/.002)
def scratch(d, a, b):                                                   # a record pushed by hand: noise and tone at the speed of the hand
    t = tt(d); v = a+(b-a)*t/d; ph = np.cumsum(np.abs(v))/SR; n = R.normal(size=4096); n = np.convolve(n, np.ones(6)/6, 'same'); i = ph*9000; y = np.interp(i % 4095, np.arange(4096), n)*2+.5*np.sign(np.sin(2*np.pi*ph*210)); return filt(y, (250, 6000), 'band')*np.sin(np.pi*np.minimum(t/d, 1))**.4
KS = []
on = lambda b: (4 <= b < 15) or b == 15 or (16 <= b < 24) or (28 <= b < 30)
for b in range(32):
    t0 = b*BAR
    if on(b):
        for q in range(4):
            if b == 15 and q == 3: continue
            KS.append(t0+q*B); kick.add(K(), t0+q*B, .95 if b >= 16 else .85)
    main = 16 <= b < 24 or 28 <= b < 30; mid = 6 <= b < 15
    if main or mid:
        for q in (1, 3): drum.add(clap(), t0+q*B, .8 if main else .55)
        for q in range(4): drum.add(hat(.055), t0+(q+.5)*B, .7 if main else .5, .15)
        for s in range(16): drum.add(hat(.014, 9500), t0+s*S16+(s % 2)*.012, (.42, .2, .3, .26)[s % 4], -.35)
    if 4 <= b < 15 or main:
        for s, m, p in ((3, 62, -.5), (6, 57, .5), (7, 57, .5), (10, 65, -.4), (13, 62, .3), (14, 60, -.2)): drum.add(bongo(m), t0+s*S16+(s % 2)*.012, .34, p)
    if 4 <= b < 15 or main:
        rt = (29, 29, 32, 27)[b % 4]
        for s, o, d in ((2, 0, .7), (3, 0, .6), (5, 12, .5), (7, 0, .8), (10, 0, .8), (11, 12, .5), (14, 0, .7), (15, 7, .5)): bass.add(bas(rt+o, S16*d*1.4, 420+(b-4)*70 if b < 15 else 1300), t0+s*S16, .62 if main else .5)
    if 8 <= b < 15 or main:
        ch = ((60, 63, 67, 70), (60, 63, 67, 70), (63, 67, 70, 72), (58, 62, 65, 70))[b % 4]
        for s in (0, 3, 6, 11) if b % 2 == 0 else (0, 3, 6, 10, 13): keys.add(organ(ch), t0+s*S16, .42 if main else .22+.02*(b-8), .1)
    if 20 <= b < 24 or 28 <= b < 30:
        for s, m in enumerate((53, 53, 65, 53, 56, 53, 68, 65, 53, 63, 53, 60, 65, 53, 56, 51)):
            if s % 4: keys.add(squelch(m, S16*.95, .5+.5*np.sin((b*16+s)*.13)), t0+s*S16, .17, .35*np.sin(s))
    if 2 <= b < 4 or 24 <= b < 28:
        for s, m in zip((0, 3, 6, 8, 11, 14), (65, 72, 75, 68, 77, 72)): keys.add(pluck(m+(12 if b % 2 else 0)), t0+s*S16, .26, .6*(-1)**s)
        t = tt(BAR+.4); keys.add(filt(sum(saw(hz(m)*d, t, 14) for m in ((41, 60, 63, 68), (44, 60, 63, 67))[b//2 % 2] for d in (.997, 1.003)), 700+400*(b % 4), 'low')*.05*np.minimum(1, np.minimum(t/.3, (BAR+.4-t)/.4)), t0, 1.)
# needle, crackle, spin-back, rise
t = tt(.5); fx.add(np.sin(2*np.pi*60*t)*np.exp(-t/.09)+.4*filt(R.normal(size=len(t)), (300, 5000), 'band')*np.exp(-t/.03), .47, .9)
cr = np.zeros(int(60*SR)); i = R.integers(0, len(cr), 60*14); cr[i] = R.normal(size=len(i)); cr = filt(cr, (700, 7000), 'band')*2.2+filt(R.normal(size=len(cr)), (400, 3000), 'band')*.012
tm = np.arange(len(cr))/SR; g = np.where(tm < 4*BAR, 1., np.where((tm > 24*BAR) & (tm < 28*BAR), .8, .25))*(tm > .47)*np.clip((59.0-tm)/.1, 0, 1); fx.add(cr*g, 0, .8)
for a in (14, 26): d = 2*BAR-B; t = tt(d); p = t/d; fx.add(filt(R.normal(size=len(t)), 1200, 'high')*p**2.5*.35+np.sin(2*np.pi*np.cumsum(180*2**(p*2.5))/SR)*p**2*.12, a*BAR)
for a in (16*BAR, 28*BAR):
    for k, (x, y) in enumerate(((3, 1), (1, 3.5))): fx.add(scratch(B*.44, x, y), a-B+k*B*.5, .55)
for b in (15, 27):
    for s in range(12): drum.add(clap(), b*BAR+s*S16, .12+.04*s)
for a in (4, 8, 16, 20, 28, 30): t = tt(1.6); fx.add(filt(R.normal(size=(len(t), 2)), 2200, 'high')*np.exp(-t/.4)[:, None]*.3, a*BAR); u = tt(1.1); fx.add(np.sin(2*np.pi*np.cumsum(38+50*np.exp(-u/.1))/SR)*np.exp(-u/.35), a*BAR, .4)
kick.add(K(), 30*BAR, 1.); KS.append(30*BAR); keys.add(organ((53, 60, 63, 67, 70), .5), 30*BAR, .5)
fx.add(scratch(1.5, 4.5, .1), 30*BAR+2*B, .5); t = tt(.12); fx.add(filt(R.normal(size=len(t)), (200, 2500), 'band')*np.exp(-t/.02), 59.0, .5)
def duck(d, r):
    g = np.ones(len(kick.x))
    for k in KS: i = int(k*SR); q = np.arange(int(r*3*SR))/SR; g[i:i+len(q)] = np.minimum(g[i:i+len(q)], 1-d*np.exp(-(q/r)**2))
    return g[:, None]
L = int(1.7*SR); ir = R.normal(size=(L, 2))*np.exp(-np.arange(L)/SR/.38)[:, None]; ir = filt(filt(ir, 350, 'high'), 6500, 'low')/60
snd = keys.x*.5+drum.x*.13+fx.x*.3; wet = np.stack([fftconvolve(snd[:, c], ir[:, c])[:len(snd)] for c in (0, 1)], 1)
bs = bass.x.mean(1, keepdims=True)*duck(.85, .1)
m = (kick.x*.95+bs*.8+filt(keys.x, 180, 'high')*duck(.55, .12)+drum.x*.8+fx.x*.8+wet*duck(.6, .14))[:N]
m = filt(m, 28, 'high'); m += .3*filt(m, 6000, 'high'); m = np.tanh(m*1.25)
pk = np.abs(resample_poly(m, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)*1.15; c = 10**(-1.2/20); g = np.minimum(1, c/np.maximum(pk, 1e-9)); w = 241; g = uniform_filter1d(minimum_filter1d(g, w), w); m = np.clip(m*1.15*g[:, None], -c, c); m[-2400:] *= np.linspace(1, 0, 2400)[:, None]
q = (m*8388607).astype('<i4'); raw = np.ascontiguousarray(q).view('u1').reshape(-1, 4)[:, :3].tobytes(); w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw); w.close()
