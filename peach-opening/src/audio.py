"""Original hard-techno / euphoric soundtrack, fully synthesised (no samples, no existing song).
usage: audio.py <voice_dir> <out.wav>"""
import sys, numpy as np, wave
from numba import njit
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
import timeline as T
SR = 48000; N = int(T.DUR*SR); rng = np.random.default_rng(150); B, S16, BAR = T.BEAT, T.S16, T.BAR
VO = sys.argv[1]
def f(n):
    k = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[n[0]]+n.count('b')*-1+n.count('#'); return 440*2**((k+12*(int(n[-1])+1)-69)/12)
def tt(d): return np.arange(int(d*SR))/SR
def flt(x, fc, kind, o=2): return sosfilt(butter(o, fc, kind, fs=SR, output='sos'), x, axis=0)
lp = lambda x, c, o=2: flt(x, c, 'low', o); hp = lambda x, c, o=2: flt(x, c, 'high', o); bp = lambda x, a, b, o=2: flt(x, [a, b], 'band', o)
def noise(n): return rng.standard_normal(n)
def saw(fr, n, ph=0.):
    """band-limited (polyBLEP) saw, fr scalar or array"""
    dt = np.broadcast_to(np.asarray(fr, float)/SR, n); p = (np.cumsum(dt)+ph) % 1; y = 2*p-1
    a = p < dt; b = p > 1-dt; t = p[a]/dt[a]; y[a] -= t+t-t*t-1; t = (p[b]-1)/dt[b]; y[b] -= t*t+t+t+1; return y
def sq(fr, n, w=.5): return saw(fr, n)-saw(fr, n, w)
def env(n, a=.003, d=.2, s=0., r=.02, hold=None):
    t = np.arange(n)/SR; e = np.minimum(t/a, 1)*(s+(1-s)*np.exp(-np.maximum(t-a, 0)/d)); k = min(int(r*SR), n); e[-k:] *= np.linspace(1, 0, k); return e
@njit(cache=True)
def svf(x, fc, q, mode):
    y = np.empty_like(x); a = b = 0.
    for i in range(len(x)):
        g = np.tan(np.pi*min(fc[i], 21000.)/48000.); k = 1./q; a1 = 1./(1.+g*(g+k)); v3 = x[i]-b; v1 = a1*a+g*a1*v3; v2 = b+g*v1; a = 2*v1-a; b = 2*v2-b
        y[i] = v2 if mode == 0 else (x[i]-k*v1-v2 if mode == 1 else v1*k)
    return y
def SV(x, fc, q=.8, mode=0): return svf(x.astype(float), np.broadcast_to(np.asarray(fc, float), len(x)).copy(), q, mode)
class Bus:
    def __init__(s): s.x = np.zeros((N+SR*8, 2))
    def add(s, y, t, g=1., pan=0.):
        i = int(round(t*SR)); 
        if y.ndim == 1: y = np.stack([y*np.cos((pan+1)*np.pi/4), y*np.sin((pan+1)*np.pi/4)], 1)*1.414
        if i < 0: y = y[-i:]; i = 0
        n = min(len(y), len(s.x)-i)
        if n > 0: s.x[i:i+n] += y[:n]*g
def ir(d, lo, hi, pre=.012):
    n = int(d*SR*1.2); x = np.stack([noise(n), noise(n)], 1)*np.exp(-np.arange(n)/SR*6.9/d)[:, None]; x = hp(lp(x, hi), lo); x[:int(.004*SR)] *= np.linspace(0, 1, int(.004*SR))[:, None]
    x = np.vstack([np.zeros((int(pre*SR), 2)), x]); return x/np.sqrt((x**2).sum(0))
def rev(x, h): return np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1)
def norm(x): return x/np.abs(x).max()
drv = lambda x, g: np.tanh(x*g)/np.tanh(g)
HALLIR, ROOM, PLATE = ir(5.5, 180, 7000, .03), ir(.55, 90, 5200, .002), ir(2.0, 350, 9500, .018)

# ------------------------------------------------------------------ drums
def kick_techno():
    t = tt(.40); fr = 47+210*np.exp(-t/.011)+90*np.exp(-t/.045); x = np.sin(2*np.pi*np.cumsum(fr)/SR); x = drv(x*np.exp(-t/.17), 2.6)
    c = hp(noise(len(t)), 2500)*np.exp(-t/.0035)*.35; return norm((x+c)*np.minimum(1, (t[-1]-t)/.03))
def kick_hard(d=.385):
    t = tt(d); fr = 43.65*1.12+2600*np.exp(-t/.0035)+340*np.exp(-t/.022)+70*np.exp(-t/.075); x = np.sin(2*np.pi*np.cumsum(fr)/SR)
    x = drv(x, 5.); x = x+.9*bp(x, 130, 420)-.35*bp(x, 480, 950); x = drv(x*(.55+.45*np.exp(-t/.09)), 2.4)
    x = lp(x, 7200)+.25*hp(noise(len(t)), 3500)*np.exp(-t/.004); sub = np.sin(2*np.pi*np.cumsum(43.65+120*np.exp(-t/.03))/SR)*np.exp(-t/.22)
    return norm((x*(.35+.65*np.exp(-t/.13))+.75*sub)*np.minimum(1, (t[-1]-t)/.022))
def hat(d=.035, lo=7500): t = tt(d*6); n = hp(noise(len(t)), lo, 4); m = sum(np.sign(np.sin(2*np.pi*q*t)) for q in (3170, 4210, 5433, 6791, 8123, 9377)); return norm((n*.8+hp(m, lo, 4)*.35)*np.exp(-t/d))
def clap():
    t = tt(.32); n = bp(noise(len(t)), 900, 5200); e = sum(np.where(t >= o, np.exp(-(t-o)/.007), 0) for o in (0, .011, .021))*.6+np.where(t >= .03, np.exp(-(t-.03)/.075), 0); return norm(n*e)
def snare():
    t = tt(.2); return norm(.8*np.sin(2*np.pi*np.cumsum(190+160*np.exp(-t/.012))/SR)*np.exp(-t/.05)+hp(noise(len(t)), 1500)*np.exp(-t/.06)*.5)
def metal(p, d=1.4):
    t = tt(d); x = sum(np.sin(2*np.pi*p*r*t+2.2*np.sin(2*np.pi*p*r*1.41*t)*np.exp(-t/.08))*np.exp(-t*(3+r*1.2)) for r in (1, 1.483, 2.127, 2.93, 4.17, 5.43)); return norm(x+hp(noise(len(t)), 3000)*np.exp(-t/.006)*2)
def boom(d=3.2, lo=31):
    t = tt(d); x = np.sin(2*np.pi*np.cumsum(lo+95*np.exp(-t/.09))/SR)*np.exp(-t/(d*.32)); n = lp(noise(len(t)), 900)*np.exp(-t/.18)*.5; return norm(drv(x, 2)+n)
def crash(d=2.6): t = tt(d); return norm(hp(noise(len(t)), 4200)*np.exp(-t/(d*.25))+.4*bp(noise(len(t)), 1800, 4200)*np.exp(-t/.25))
KT, KH, CH, OH, CL, SN = kick_techno(), kick_hard(), hat(.022), hat(.085, 6500), clap(), snare()
kick, drums, rumble, bass, stab, lead, pad, fx, vox = (Bus() for _ in range(9))
KS = T.kicks()
for k in KS[:-1]:
    hard = T.DROP1 <= k < T.BREAK or k >= T.DROP2; kick.add(KH if hard else KT, k, 1.0 if hard else .82)
kick.add(kick_hard(.9), T.END, 1.0)
for b in range(8, 36):
    if b in (16, 17) or 26 <= b < 30: continue
    dr = b >= 18; t0 = b*BAR
    for s in range(16):
        if s % 4 == 2: drums.add(OH, t0+s*S16, .30 if dr else .30)
        if b >= 10: drums.add(CH, t0+s*S16+(s % 2)*.004, (.17 if s % 2 == 0 else .10)*(1.25 if dr else 1.4)*rng.uniform(.8, 1.1), rng.uniform(-.35, .35))
    if b >= 10:
        for s in (4, 12): drums.add(CL, t0+s*S16, .40 if dr else .42)
    if dr:
        for s in range(0, 16, 2): t = tt(.2); drums.add(hp(noise(len(t)), 5200, 4)*np.exp(-t/.05), t0+s*S16, .05, .3)
for t0, g in ((T.HALL, .5), (T.GROOVE, .45), (T.GROOVE+2*BAR, .3), (T.BUILD, .5), (T.DROP1, .8), (T.DROP1+4*BAR, .5), (T.BREAK, .7), (T.DROP2, .85), (T.DROP2+4*BAR, .5), (T.END, .9)): drums.add(crash(), t0, g*.55)
# snare build: 4ths → 8ths → 16ths → 32nds, pitch and level rise
t = T.BUILD
while t < T.GAP1-1e-6:
    p = max((t-T.BUILD)/(T.GAP1-T.BUILD), 0); st = B if p < .28 else B/2 if p < .57 else B/4 if p < .86 else B/8
    y = np.interp(np.arange(0, len(SN), 1+p*.55), np.arange(len(SN)), SN); drums.add(hp(y, 120+500*p), t, .14+.42*p**1.4); t += st
t = T.DROP2-2*BAR
while t < T.GAP2-1e-6:
    p = max((t-T.DROP2+2*BAR)/(2*BAR-B), 0); drums.add(hp(np.interp(np.arange(0, len(SN), 1+p*.6), np.arange(len(SN)), SN), 200+500*p), t, .08+.42*p**1.3); t += B/2 if p < .4 else B/4 if p < .8 else B/8

# ------------------------------------------------------------------ rumble + bass
kt = np.zeros(N); 
for k in KS:
    if T.GROOVE <= k < T.BUILD+2*BAR: i = int(k*SR); n = min(len(KT), N-i); kt[i:i+n] += KT[:n]
r = lp(fftconvolve(kt, ROOM[:, 0])[:N], 105, 4); r = drv(r/np.abs(r).max(), 3.); r = lp(r, 170); rumble.x[:N] += np.stack([r, r], 1)*.50
for b in list(range(18, 26))+list(range(30, 36)):
    root = {30: 'F1', 31: 'Db1', 32: 'Ab1', 33: 'Eb1', 34: 'Db1', 35: 'Eb1'}.get(b, 'F1'); fr = f(root)*(2 if root in ('Db1', 'Eb1') else 1) if False else f(root)
    for i in range(4):
        for s, g in ((2, 1.), (3, .7)):
            n = int(S16*SR*.95); x = drv(saw(fr, n)*.6+saw(fr*2.005, n)*.5+np.sin(2*np.pi*fr*np.arange(n)/SR), 2.2); x = SV(x, 180+1500*np.exp(-np.arange(n)/SR/.05), 1.2)*env(n, .002, .12, .35, .01)
            bass.add(norm(x), b*BAR+(i*4+s)*S16, .42*g)
# acid line – resonant 303-style sweep across the whole phrase
AC = ['F2', 'F2', 'F3', 'F2', 'Ab2', 'F2', 'Eb3', 'F2', 'F2', 'Gb2', 'F3', 'F2', 'C3', 'F2', 'Ab2', 'Bb2']; ACC = {2, 6, 10, 12}
def acid(t0, t1, c0, c1, g):
    n = int((t1-t0)*SR); fr = np.zeros(n); amp = np.zeros(n); ce = np.zeros(n); m = int(S16*SR)
    for i in range(n//m+1):
        a, b = i*m, min((i+1)*m, n)
        if a >= n: break
        q = np.arange(b-a)/SR; fr[a:b] = f(AC[i % 16]); amp[a:b] = np.minimum(q/.002, 1)*np.exp(-q/.16)*np.minimum(1, (S16-q)/.004); ce[a:b] = np.exp(-q/(.07 if i % 16 in ACC else .04))*(1. if i % 16 in ACC else .55)
    fr = np.exp(uniform_filter1d(np.log(np.maximum(fr, 20)), int(.012*SR))); p = np.linspace(0, 1, n); base = c0*(c1/c0)**p
    x = SV(saw(fr, n), base*(1+3.5*ce), 9.); x = drv(x*np.maximum(amp, 0), 2.6); return hp(x, 160)*g
bass.add(acid(T.GROOVE+2*BAR, T.BUILD, 200, 800, .30), T.GROOVE+2*BAR, 1, -.15); bass.add(acid(T.BUILD, T.GAP1, 420, 3600, .26), T.BUILD, 1, .1)
bass.add(acid(T.DROP1+4*BAR, T.BREAK, 900, 2600, .24), T.DROP1+4*BAR, 1, .15)

# ------------------------------------------------------------------ rave stabs (drop 1)
def hoover(notes, d=.26, cut=5200):
    n = int(d*SR); t = np.arange(n)/SR; o = np.zeros((n, 2)); bend = 2**((-5*np.exp(-t/.018))/12)
    for q in notes:
        for j, dt in enumerate(np.linspace(-.17, .17, 7)):
            y = saw(f(q)*bend*2**(dt/12), n, rng.random()); pn = (j-3)/3.5; o += y[:, None]*np.array([1-pn*.7, 1+pn*.7])
        y = sq(f(q)*bend*.5, n)*1.4; o += y[:, None]
    o = drv(o/np.abs(o).max(), 3.); fc = 700+cut*np.exp(-t/.09); o = np.stack([SV(o[:, c], fc, 1.1) for c in (0, 1)], 1); return o/np.abs(o).max()*env(n, .001, .16, .25, .015)[:, None]
h1, h2, h3 = hoover(['F3', 'Ab3', 'C4', 'F4']), hoover(['Gb3', 'Bb3', 'Db4', 'Gb4']), hoover(['Eb3', 'G3', 'Bb3', 'Eb4'])
for k in T.stabs():
    s = round((k % BAR)/S16) % 16; b = int(k/BAR+1e-6); y = h1 if s < 8 else (h2 if b % 4 in (1, 3) else h3) if s >= 12 else h1; stab.add(y, k, .40)
for b in (8, 10, 12, 13): stab.add(hoover(['F2', 'C3', 'F3'], .5, 1400), b*BAR+3*S16, .16)

# ------------------------------------------------------------------ harmony
def supersaw(fr, n, w=.24, v=7):
    o = np.zeros((n, 2))
    for j, dt in enumerate(np.linspace(-w, w, v)):
        y = saw(fr*2**(dt/12), n, rng.random()); pn = (j-(v-1)/2)/((v-1)/2)*(1 if j % 2 else -1); o += y[:, None]*np.array([1-pn*.6, 1+pn*.6])
    return o/v
CH4 = [['F3', 'Ab3', 'C4', 'F4'], ['Db3', 'F3', 'Ab3', 'Db4'], ['Ab3', 'C4', 'Eb4', 'Ab4'], ['Eb3', 'G3', 'Bb3', 'Eb4']]
MEL = [[(0, 6, 'C5'), (6, 2, 'Eb5'), (8, 4, 'F5'), (12, 4, 'C5')], [(0, 6, 'Db5'), (6, 2, 'C5'), (8, 4, 'Ab4'), (12, 4, 'Bb4')],
       [(0, 6, 'C5'), (6, 2, 'Eb5'), (8, 4, 'Ab5'), (12, 4, 'G5')], [(0, 4, 'G5'), (4, 4, 'F5'), (8, 4, 'Eb5'), (12, 4, 'Bb4')],
       [(0, 6, 'F5'), (6, 2, 'Eb5'), (8, 4, 'Db5'), (12, 4, 'F5')], [(0, 4, 'G5'), (4, 4, 'Ab5'), (8, 4, 'Bb5'), (12, 4, 'G5')]]
def swell(ch, d, c0, c1, g, t0, a=.05):
    n = int(d*SR); o = sum(supersaw(f(q), n) for q in ch); fc = c0*(c1/c0)**np.linspace(0, 1, n); o = np.stack([SV(o[:, c], fc, .8) for c in (0, 1)], 1); pad.add(o*env(n, a, 99, 1, .06)[:, None], t0, g)
# prelude: low drone with a slow opening filter, vowel choir on the hall reveal
n = int(T.GROOVE*SR); d = sum(saw(f('F1')*k, n, rng.random()) for k in (1, 1.004, .997, 2.003)); d = SV(d, 70+430*np.linspace(0, 1, n)**2.2, 1.6); pad.add(d*np.linspace(.15, 1, n)*env(n, 1.5, 99, 1, .4), 0, .15)
def choir(ch, d, g, t0, a=.6):
    n = int(d*SR); t = np.arange(n)/SR; o = np.zeros((n, 2))
    for q in ch:
        for v in range(5):
            y = saw(f(q)*2**((rng.normal(0, .07)+.09*np.sin(2*np.pi*(4.6+rng.random())*t+rng.random()*6))/12), n, rng.random()); pn = rng.uniform(-.8, .8); o += y[:, None]*np.array([1-pn, 1+pn])
    w = sum(bp(o, c*.9, c*1.1)*k for c, k in ((640, 1.), (1080, .55), (2500, .3), (3300, .18))); pad.add(w*env(n, a, 99, 1, .5)[:, None], t0, g)
choir(['F3', 'C4', 'F4', 'Ab4'], 2*BAR+.3, .10, T.HALL); choir(['Db3', 'Ab3', 'F4', 'Ab4'], BAR+.2, .11, T.HALL+2*BAR, .1); choir(['Eb3', 'Bb3', 'G4', 'Bb4'], BAR, .12, T.HALL+3*BAR, .1)
swell(['F3', 'Ab3', 'C4', 'Eb4', 'F4'], T.GAP1-T.BUILD, 250, 9000, .13, T.BUILD)
for i, c in enumerate(CH4):                                   # break
    d = BAR if i < 3 else BAR-B; choir(c, d+.15, .13, T.BREAK+i*BAR, .05); swell(c, d, 500*1.75**i, 900*2.0**i, .16, T.BREAK+i*BAR)
def mel(t0, bars, g, br):
    for b, notes in enumerate(bars):
        for s, l, q in notes:
            n = int(l*S16*SR*.98); o = supersaw(f(q), n, .20)+.6*supersaw(f(q)*2, n, .14)+.5*supersaw(f(q)/2, n, .12); e = env(n, .004, .5, .6, .03)
            fc = br*(1+1.2*np.exp(-np.arange(n)/SR/.12)); o = np.stack([SV(o[:, c], fc, .9) for c in (0, 1)], 1); lead.add(drv(o*1.4, 1.6)*e[:, None], t0+b*BAR+s*S16, g)
mel(T.BREAK, MEL[:3]+[[x for x in MEL[3] if x[0] < 12]], .26, 3200); mel(T.DROP2, MEL, .44, 7500)
for i, c in enumerate([CH4[0], CH4[1], CH4[2], CH4[3], CH4[1], CH4[3]]):
    for s in range(16):
        if s % 4: n = int(S16*SR*.9); o = sum(supersaw(f(q), n) for q in c); pad.add(lp(o, 6500)*env(n, .002, .09, .4, .01)[:, None], T.DROP2+i*BAR+s*S16, .17)
n = int(2.3*SR); o = sum(supersaw(f(q), n) for q in ('F2', 'C3', 'F3', 'Ab3', 'C4', 'F4', 'C5')); pad.add(np.stack([SV(o[:, c], 300+9000*np.exp(-np.arange(n)/SR/.35), .8) for c in (0, 1)], 1)*env(n, .002, .8, 0, .3)[:, None], T.END, .30)

# ------------------------------------------------------------------ fx
def riser(d, f0, f1, g, t0):
    n = int(d*SR); p = np.linspace(0, 1, n); x = SV(noise(n), f0*(f1/f0)**p, 2.2, 2)*p**1.6; y = saw(110*2**(p*3), n)*p**2*.12; fx.add(np.stack([x+y, np.roll(x, 500)+y], 1)*(.75+.25*np.sin(2*np.pi*np.cumsum(2+14*p)/SR))[:, None], t0, g)
def down(d, g, t0): n = int(d*SR); p = np.linspace(0, 1, n); x = SV(noise(n), 9000*(250/9000)**p, 1.2)*(1-p)**1.5; fx.add(np.stack([x, np.roll(x, 700)], 1), t0, g)
def revcrash(t1, d, g): x = crash(d)[::-1]; fx.add(np.stack([x, np.roll(x, 300)], 1), t1-len(x)/SR, g)
for i in range(4):                                                      # heartbeat + slit opening
    hb = boom(1.0, 38); fx.add(hb, i*BAR, .50+.06*i); fx.add(hb, i*BAR+.26, .30+.04*i)
    if i: fx.add(metal([0, 87.3, 98, 103.8][i], 2.), i*BAR, .10); down(.7, .10+.03*i, i*BAR)
riser(BAR*1.0, 300, 7000, .16, T.HALL-BAR); revcrash(T.HALL, 1.4, .28); fx.add(boom(3.6), T.HALL, .85)
PIT = ['F2', 'F2', 'Ab2', 'F2', 'C3', 'Bb2', 'Ab2', 'G2']
for i in range(16): fx.add(metal(f(PIT[i % 8])*(1 if i < 8 else 2), 1.1), T.HALL+i*B, .13+.006*i, (-1)**i*.45)
riser(2*BAR, 250, 6000, .14, T.GROOVE-2*BAR); revcrash(T.GROOVE, 1.2, .3)
for k in (T.GROOVE, T.GROOVE+2*BAR, T.GROOVE+4*BAR): fx.add(boom(2.2), k, .5); down(1.6, .16, k)
riser(T.GAP1-T.BUILD, 200, 11000, .36, T.BUILD); down(.5, .10, T.GAP1); fx.add(boom(1.2, 34), T.GAP1, .35)
fx.add(boom(4.), T.DROP1, .85); down(2.4, .3, T.DROP1); revcrash(T.DROP1+4*BAR, .8, .3); down(1.2, .2, T.DROP1+4*BAR)
fx.add(boom(4.), T.BREAK, .7); down(3., .3, T.BREAK); riser(2*BAR-B, 400, 10000, .30, T.DROP2-2*BAR); revcrash(T.DROP2, .55, .35)
fx.add(boom(4.), T.DROP2, .85); down(2., .3, T.DROP2); revcrash(T.END, .8, .3); fx.add(boom(4.5, 29), T.END, .95); down(2.2, .3, T.END)
for i in range(3): fx.add(boom(.8, 38), T.END+BAR*.5+.0+i*.0, .0)

# ------------------------------------------------------------------ voice: public-domain TTS → vocoder
def wav(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), '<i2')/32768; x = resample_poly(x, SR//50, w.getframerate()//50); e = np.abs(x) > .02; i = np.flatnonzero(e); return norm(x[max(i[0]-400, 0):i[-1]+3000])
def vocode(x, notes, bands=34, breath=.10):
    n = len(x); car = sum(saw(f(q)*k, n, rng.random()) for q in notes for k in (.997, 1.003)); car = car/np.abs(car).max()+breath*noise(n); ed = np.geomspace(110, 9800, bands+1); y = np.zeros(n)
    for a, b in zip(ed[:-1], ed[1:]):
        e = sosfiltfilt(butter(2, 42, 'low', fs=SR, output='sos'), np.abs(bp(x, a, b))); y += bp(car, a, b)*np.maximum(e, 0)
    return norm(norm(y)+.38*hp(x, 3800)/np.abs(x).max())
def raw(p): w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), '<i2')/32768; return resample_poly(x, 320, 147)
def cutw(x, a, b): y = x[max(int(a*SR), 0):int(b*SR)].copy(); return norm(y*env(len(y), .006, 99, 1, .04))
def lower(x, k): return np.interp(np.arange(0, len(x)-1, 1/k), np.arange(len(x)), x)     # slower + deeper
def voice(x, notes, dry=.55, k=1.10): x = lower(x, k); y = vocode(x, notes, breath=.22); return drv(norm(y+dry*norm(hp(x, 140))), 1.7)
op, pe = raw(VO+'/open_full.wav'), raw(VO+'/peach_full.wav')
for i, (a, b) in enumerate(((.90, 1.27), (1.25, 1.52), (1.49, 2.12))):
    vox.add(voice(cutw(op, a, b), ['F2', 'C3', 'F3'][:2+(i == 2)], .9, 1.22), (i+1)*BAR+.03, .62)
pe = cutw(pe, 1.93, 2.62)
pl = voice(pe, ['F2', 'F3', 'Ab3', 'C4'], .8, 1.16); vox.add(pl, T.GAP1+.06, .95)
i0 = np.flatnonzero(np.abs(pl) > .12)[0]; cut = pl[i0:i0+int(.26*SR)]; cut = cut*env(len(cut), .002, 99, 1, .02)
for b, ss in ((19, (14, 15)), (21, (11, 14)), (23, (14, 15)), (25, (11, 14, 15))):
    for s in ss: vox.add(cut[:int(S16*SR*1.6)]*env(int(S16*SR*1.6), .002, 99, 1, .01), b*BAR+s*S16, .42)
vox.add(pl, T.END+.42, 1.0)

# ------------------------------------------------------------------ mix
def duck(depth, rel, ks):
    g = np.ones(N+SR*8)
    for k in ks:
        i = int(k*SR); n = int(rel*3*SR); q = np.arange(n)/SR; w = 1-depth*np.exp(-(q/rel)**2.2); g[i:i+n] = np.minimum(g[i:i+n], w[:len(g[i:i+n])])
    return g[:, None]
D = duck(.92, .16, KS); Dl = duck(.55, .13, KS)
send = pad.x*.55*D+lead.x*.35+stab.x*.22+vox.x*.45+fx.x*.35; wetH = rev(send, HALLIR)*2.3; wetP = rev(stab.x*.30+drums.x*.12+lead.x*.30+vox.x*.35, PLATE)*1.8
def delay(x, d, fb, k=5):
    o = np.zeros_like(x); m = int(d*SR)
    for i in range(1, k+1): y = np.zeros_like(x); y[m*i:] = x[:-m*i]*fb**i; o += y[:, ::-1] if i % 2 else y
    return hp(lp(o, 5200), 350)
wetD = delay(lead.x*.5+vox.x*.5+stab.x*.12, 3*S16, .55)
wet = hp(wetH*duck(.8, .19, KS)+wetP*Dl+wetD*Dl, 130)
gate = np.ones(N+SR*8); 
for a, b in ((T.GAP2, T.DROP2),): i, j = int(a*SR), int(b*SR); gate[i:j] = np.maximum(np.linspace(1, 0, j-i)**2.5, .0)
ve = uniform_filter1d(np.minimum(np.abs(vox.x).max(1)*2.2, 1.), int(.06*SR)); vd = (1-.62*np.minimum(ve*1.6, 1.))[:, None]     # the music makes room for the voice
mus = hp(pad.x, 60)*D+hp(lead.x, 160)*Dl+hp(stab.x, 130)*Dl+wet*gate[:, None]
low = rumble.x*duck(.97, .15, KS)+bass.x*duck(.9, .10, KS)
mid = (mus+low).mean(1, keepdims=True); side = (mus+low)-mid; side = hp(side, 180); wd = np.full(N+SR*8, 1.1); wd[int(T.BREAK*SR):int(T.DROP2*SR)] = .62; wd[int(T.DROP2*SR):int(T.END*SR)] = .85; wd[:int(T.GROOVE*SR)] = .85; mix = mid+side*uniform_filter1d(wd, 4800)[:, None]
mix = mix*vd+drums.x*duck(.35, .07, KS)*(.4+.6*vd)+fx.x*vd*duck(.5, .12, [k for k in KS if k not in (T.GROOVE, T.DROP1, T.DROP2, T.END)])+vox.x+kick.x*.98
mix = mix[:N]
# master: gentle tone, glue saturation, look-ahead limiter
mix = mix+.34*hp(mix, 6500)+.14*bp(mix, 2000, 5000)-.30*bp(mix, 220, 520); mix = hp(mix, 26, 4)
sec = np.ones(N)
for a, b, g in ((0, T.HALL, .40), (T.HALL, T.GROOVE, .46), (T.GROOVE, T.GROOVE+2*BAR, .62), (T.GROOVE+2*BAR, T.BUILD, .70), (T.BUILD, T.GAP1, .72), (T.GAP1, T.DROP1, .60), (T.DROP1, T.BREAK, 1.0), (T.BREAK, T.DROP2, .52), (T.DROP2, T.END, .95), (T.END, T.DUR, .8)): sec[int(a*SR):int(b*SR)] = g
mix *= uniform_filter1d(sec, 480)[:, None]; mix = np.tanh(mix*1.35)/1.02
up = resample_poly(mix, 4, 1, axis=0); pk = np.abs(up).max(1).reshape(-1, 4).max(1); ceil = 10**(-1.0/20); gn = np.minimum(1, ceil/np.maximum(pk*1.12, 1e-9)); L = int(.0025*SR); gn = uniform_filter1d(minimum_filter1d(gn, 2*L+1), 2*L+1); mix = mix*1.12*gn[:, None]
fo = int(.35*SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]**1.5; mix = np.clip(mix, -ceil, ceil)
x = (mix*8388607).astype('<i4'); raw = np.ascontiguousarray(x).view('u1').reshape(-1, 4)[:, :3].tobytes()
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw); w.close(); print('ok', mix.shape, np.abs(mix).max())
