"""PEACH – OPEN YOUR EYES. Every shot is a function of time; cuts and hits sit on the 150 BPM grid of timeline.py."""
import math, numpy as np
import timeline as T
from gfx import Stage, lmat, rotm
B, BAR, S16 = T.BEAT, T.BAR, T.S16
RED, WHT, PCH, OFF = (1, .02, .035), (1, .92, .88), (1, .30, .20), (1, .97, .95)
KS = np.array(T.kicks()); ST = np.array(T.stabs())
FACE = dict(p12=(.535, .27), p09=(.49, .22), p08=(.50, .24), p02=(.48, .245), p00=(.48, .20), p11=(.52, .19), p10=(.49, .23), p05=(.53, .235), p04=(.51, .19))
def hit(t, t0, d=.15): return math.exp(-(t-t0)/d) if t >= t0-1e-6 else 0.
def last(a, t): i = np.searchsorted(a, t+1e-6)-1; return a[i] if i >= 0 else -99.
def kp(t, d=.11): return hit(t, last(KS, t), d)
def sp(t, d=.09): return hit(t, last(ST, t), d)
def ss(a, b, x): x = min(max((x-a)/(b-a), 0), 1); return x*x*(3-2*x)
def eo(x, k=5.): return 1-math.exp(-k*max(x, 0))              # exponential ease-out
def lerp(a, b, x): return a+(b-a)*x
def rnd(i, k=0): return (math.sin(i*127.1+k*311.7+1.7)*43758.5453) % 1
def shake(t, a): return (a*math.sin(t*71.)+a*.6*math.sin(t*113.+1), a*math.sin(t*83.+2))
def face(s, name, fx, fy, h, flip=False, **kw):
    tx = s.cut(name); ar = tx.width/tx.height; u, v = FACE[name]; u = 1-u if flip else u
    m = 1.9/h; kw = dict(dict(rimW=.0115*m, rimLod=max(1.5, 4+math.log2(m*tx.height/2500))), **kw)
    s.photo(tx, (fx-(u-.5)*2*h*ar, fy+(v-.5)*2*h), h, flip=flip, **kw)
def fig(s, name, x, z, h, mode, I=1., tone=0., yaw=0., sink=.25, y=None): tx = s.cut(name); return (tx, (x, (h-sink) if y is None else y, z), (h*tx.width/tx.height, h), (yaw, mode, I, tone))
def fit(s, word, w=1.62): tx = s.txt(word); return w*s.asp/1.7778*tx.height/tx.width   # half-height so the word spans the screen

# ---------------------------------------------------------------- A  the eye (0–6.4)
def eye(s, t):
    s.begin(); b = int(t/BAR); u = t-b*BAR; hb = hit(u, 0, .16)+.7*hit(u, .26, .16); z = 1.25+.03*t
    go = ss(5.45, 6.4, t); z *= math.exp(go**2*3.6); tx = s.clip('eye', t+.05); word = ('', 'OPEN', 'YOUR', 'EYES')[b]; W = .98
    show = b > 0 and u < (.92 if b < 3 else .62)
    s.plate(tx, zoom=z, pan=(.012, -.055), con=1.55, expo=(.75+.5*hb)*(1-.95*ss(6.15, 6.4, t)), t=t)
    k = dict(bloom=.45, streak=.35+.5*hb, vig=.75, ca=.006, grain=.07, seed=int(t*12))
    if show:
        s.begin(); hh = fit(s, word, 1.60)*(1+.05*u); s.text(s.txt(word), (0, 0), hh, plate=tx, slice=.35*hit(u, 0, .05), seed=int(t*30)); g = 1.
        if b == 3 and u > .34: q = (u-.34)/.28; s.begin(); s.text(s.txt(word), (.0, 0), hh*math.exp(q*q*3.4), plate=tx)
        return dict(k, expo=(.46 if b == 1 else .80 if b == 2 else 1.5)+.9*hit(u, 0, .10), glitch=.35*hit(u, 0, .04), zblur=.12*hit(u, 0, .08))
    base = (.045, .16, .34, .62)[b]; op = base*(eo(u, 3.) if b == 0 else 1)*(.72+.45*hb)
    if b == 3: op = lerp(.35, 1.02, eo((u-.62)*1.6, 4))
    return dict(k, lid=op, lidx=lerp(.75, 1.25, ss(0, 5, t)), zblur=.25*go, expo=1.1)

# ---------------------------------------------------------------- B  the hall ignites, a silhouette waits (6.4–12.8)
def hall(s, t):
    u = t-T.HALL; n = u/B; p = u/(4*BAR); z = lerp(-9, 7.5, p**1.25)+3.2*ss(15.0, 16, n)**2; s.begin()
    s.camera((.35*math.sin(u*.5), 1.05+.25*p, z), (0, 2.75-.2*p, z+20), lerp(.62, .46, p), .02*math.sin(u*.6)); g = []
    for i in range(16):
        a = n-i; I = 0 if a < 0 else .42+1.7*math.exp(-a/.55)*(1 if a > .06 or int(t*60) % 2 else .4); w = math.exp(-max(a, 0)/.7); g.append((-3.+i*3.4, 3.7, 0, I, tuple(lerp(r, q, w) for r, q in zip(RED, WHT))))
    gl = ss(3, 12, n); bm = [((x, 10.5, 25), (x*.55+.35*math.sin(u*.8+x), -1, -.75), tuple(c*.9*gl for c in RED)) for x in (-7, -4.5, -2, 2, 4.5, 7)]
    bk = (0, 5.2, 39.); bm += [(bk, (math.cos(a), math.sin(a), -.35), tuple(c*.5*gl for c in WHT)) for a in np.linspace(.25, math.pi-.25, 7)+.06*math.sin(u)]
    s.hall(t, g, bm, [fig(s, 'p12', 0, 21.5, 2.75, 0, lerp(.0, 1.9, gl))], haze=.05+.16*gl, fog=.026, rimCol=(1, .10, .09), Bw=.13)
    s.dust(t, n=700, size=2.6, col=(1.2, .45, .35), focus=5); f = hit(t, T.HALL+int(n)*B, .1)
    return dict(expo=lerp(.9, 1.1, p)+.18*f, bloom=.6, streak=.45+.3*f, vig=.7, fade=ss(0, .25, u), zblur=.02+.30*ss(15.2, 16, n)**2, flash=.6*ss(15.5, 16, n)**3, shake=shake(t, .0012*f))

def clipkw(n, inv=0.): return dict(con=2.0, mn=.2) if n == 'club' else dict(con=1.25, mn=.62, lv=1.0 if inv else .80, inv=inv) if n == 'live' else dict(con=1.5)
# ---------------------------------------------------------------- C  credentials + the places she played (12.8–22.4)
def caption(s, x, y, a, b, anchor, u, h=.040):
    s.text(s.txt(a, 'ArchivoExpSemi', 120, 6), (x, y), h, anchor=anchor, wipe=eo(u-.08, 9)); s.text(s.txt(b, 'ArchivoExpSemi', 120, 6), (x, y-.13), h*.82, anchor=anchor, col=(1, .30, .24), wipe=eo(u-.16, 9))
def cred(s, t):
    i = int((t-T.GROOVE)/BAR); u = t-T.GROOVE-i*BAR; k = kp(t); s.begin(); q = eo(u, 9); inn = hit(u, 0, .06); sl = .5*hit(u, 0, .05); sd = int(t*30)
    f = dict(zoom=1+.022*k, bloom=.5, streak=.35, flash=.55*hit(u, 0, .05) if i == 0 else .25*hit(u, 0, .04), glitch=.6*inn, seed=sd, ca=.004+.006*k, vig=.5, zblur=.10*inn)
    T1 = lambda w, x, y, h, an, sd2=0: s.text(s.txt(w), (x, y), h, anchor=an, slice=sl, seed=sd+sd2, split=.005*k)
    if i == 0:
        s.rays(t, (.98, .1), n=46, rot=t*.9, core=.55+.5*k, amt=.45+.45*k); T1('NO.1', -1.66+.03*u, .20, .325+.008*u, 'l')
        face(s, 'p09', lerp(1.42, 1.17, q)-.02*u, .26, 1.98+.05*u, fadeB=.3, con=1.2, expo=1.05, sat=.85, rimL=(2.6, .05, .08), rimR=(1.8, 1.5, 1.4), sweep=lerp(-2, 2.4, u/BAR), sweepW=.16)
        caption(s, -1.62, -.33, 'JAPANESE FEMALE DJ RANKING', 'FRESH TOP20 DJANES AWARD 2022', 'l', u)
    elif i == 1:
        s.camera((lerp(2.4, 1.2, u/BAR), 1.5, -5.6), (.4, 2.45, 5), .56, .02); g = [((j*4-(t*7) % 4)-1, 4.2, 0, .30+.35*k*(j % 2), RED) for j in range(13)]
        s.hall(t, g, [], [], haze=.08); face(s, 'p08', lerp(-1.25, -.98, q)+.02*u, .26, 1.95+.05*u, fadeB=.3, con=1.15, expo=1.05, rimL=(2, 1.7, 1.6), rimR=(3, .06, .1), sweep=lerp(2.4, -2.4, u/BAR), sweepW=.16)
        T1('TOP', 1.66-.03*u, .50, .235, 'r'); T1('50', 1.66-.03*u, -.09, .375+.01*u, 'r', 3); caption(s, 1.64, -.62, 'DJANEMAG ASIA 2023', '16TH IN ASIA / 3RD IN JAPAN', 'r', u)
    else:
        s.plate(s.clip('kalei', u+.4), kal=5., krot=t*.25, con=1.7, expo=.40+.5*k, zoom=1.2+.1*u); T1('NO.1', -1.66+.03*u, .50, .235, 'l'); T1('X3', -1.66+.03*u, -.09, .375+.01*u, 'l', 3)
        face(s, 'p02', lerp(1.2, .92, q)-.02*u, .26, 1.80+.05*u, fadeB=.3, con=1.25, expo=.82, sat=.75, rimL=(3, .06, .1), rimR=(3, .06, .1), sweep=lerp(-2.4, 2.4, u/BAR), sweepW=.16, sweepG=1.4)
        caption(s, -1.64, -.62, 'ITUNES DANCE ALBUM CHART', 'VOL.4 / VOL.5 / VOL.6 IN A ROW', 'l', u)
    return f
PLACES = ['THAILAND', 'SINGAPORE', 'PHILIPPINES', 'MALAYSIA', 'HONG KONG', 'TAIWAN', 'MACAU', 'CHINA', 'CAMBODIA', 'SRI LANKA', 'JAPAN', 'JAPAN']
def places(s, t):
    i = min(int((t-T.GROOVE-3*BAR)/B+1e-6), 11); u = t-T.GROOVE-3*BAR-i*B
    if i >= 11: u += B
    s.begin(); w = PLACES[i]; src = [('club', 5.73), ('live', .60), ('club', 2.17), ('live', 2.1), ('club', 5.07), ('live', 4.0), ('club', 6.20), ('live', 1.1), ('club', 2.40), ('live', 3.0), ('club', 5.73), ('club', 5.73)][i]
    last_ = i >= 10; hh = fit(s, w)*(1.05-.05*eo(u, 10)); f = dict(bloom=.45, vig=.55, ca=.006, glitch=.45*hit(u, 0, .03), seed=i, zoom=1+.05*hit(u, 0, .07), zblur=.10*hit(u, 0, .05), grain=.06)
    tx = s.clip(src[0], src[1]+u)
    if i % 4 == 3 and not last_: s.text(s.txt(w), (0, 0), hh, plate=tx); return dict(f, expo=1.5)
    s.plate(tx, expo=.34 if src[0] == 'club' else .40, zoom=1.08+.12*u, led=150. if i == 5 else 0., split=.004, **clipkw(src[0], 1. if i == 9 else 0.))
    s.text(s.txt(w), (0, 0), hh, slice=.22*hit(u, 0, .035), seed=i*3); return dict(f, flash=.30*hit(u, 0, .05) if i == 10 else 0.)

# ---------------------------------------------------------------- D  acceleration (22.4–28.0) and the held breath (28.0–28.8)
ORD = ['p12', 'p08', 'p09', 'p00', 'p10', 'p02', 'p11', 'p05', 'p04', 'p12', 'p09', 'p08']
def build(s, t):
    L = T.GAP1-T.BUILD; u = t-T.BUILD; p = u/L; z = 9*u+3.1*u**2.55; k = kp(t); s.begin(); rl = .25*math.sin(u*.7)*p+1.1*p**3
    s.camera((.5*math.sin(u*1.1), 2.6, z), (.0, 2.95, z+12), lerp(.52, .95, p**2), rl); j0 = int(z//5); g = []
    for j in range(j0+1, j0+20): w = ((j % 4) == 0)*(1-p)+p**2*(j % 2); g.append((j*5., 4.0, .10*j*p*1.6+u*.35*p, .55+.7*k*((j+int(u/B)) % 2)+.5*p, tuple(lerp(r, q, w) for r, q in zip(RED, WHT))))
    cs = []; c0 = int((z+3)//15)
    for c in range(c0, c0+4):
        n = ORD[c % len(ORD)]; sd = 1 if c % 2 else -1; cz = c*15.+9
        if cz > z+1.2: cs.append(fig(s, n, sd*2.55, cz, 2.35, 2, .95, .55, -sd*.42, y=2.9))
    cs.sort(key=lambda c: c[1][2]); s.hall(t, g, [], cs, haze=.10+.2*p, fog=.018, gc=(0, 3.1), rimCol=(1, .08, .08), floorY=-.6, refl=.7)
    s.dust(t, n=int(300+900*p), size=2.4, vel=(0, .2, 0), focus=4)
    # flashes of faces, denser and denser
    st = B if p < .30 else B/2 if p < .86 else B/4; m = int(u/st+1e-6); v = u-m*st; on = (p > .30 and m % 2 == 1) or p > .72
    if on:
        n = ORD[(m*5+3) % 9]; s.begin()
        if m % 3 == 0 and p < .72: c = (('live', .6), ('club', 5.8), ('live', 4.0), ('eye', 2.))[(m//3) % 4]; s.plate(s.clip(c[0], c[1]+v), expo=.45, zoom=1.1, **clipkw(c[0], float((m//3) % 4 == 0)))
        else: s.plate(s.clip('liquid', .5+m*.31+v), con=1.2, expo=.35, zoom=1.3, tint=(1, .02, .04)); face(s, n, .5*(rnd(m)-.5), .02, 3.3+v, tone=.9 if m % 2 else .35, con=1.3, expo=.80, rimL=(2.4, .06, .1), rimR=(1.4, 1.2, 1.1), flip=bool(m % 2))
    return dict(expo=1.+.15*k, bloom=.55+.25*p, streak=.4+.3*p, zblur=.02+.22*p**2, ca=.004+.012*p, zoom=1+.02*k, barrel=.10*p, glitch=.35*p**3, seed=int(t*20), flash=.35*ss(.93, 1., p)**2, shake=shake(t, .0035*p**2))
def gap(s, t):
    u = t-T.GAP1; s.begin(); tx = s.cut('p12'); h = 4.9+.25*u; ar = tx.width/tx.height
    s.photo(tx, (-(.532-.5)*2*h*ar, (.2255-.5)*2*h), h, con=1.35, expo=.95, sat=.75, sweep=lerp(-1.6, 2.2, u/.8), sweepW=.25)
    o = lerp(.0, .30, eo((u-.05)*1.3, 7))*(1-ss(.70, .79, u)); return dict(lid=o+.0035, lidx=1.12, bloom=.45, streak=.5, vig=.4, expo=1.05, grain=.06)

# ---------------------------------------------------------------- E  drop one (28.8–41.6)
def beams(t, col, n=10, w=9, z=9, sw=.5, y=10.5): return [((x, y, z+abs(x)*.4), (x*-.22+sw*math.sin(t*2.6+i*.9), -1, -.55+.35*math.sin(t*1.7+i*1.7)), col) for i, x in enumerate(np.linspace(-w, w, n))]
def drop_logo(s, t, t0=T.DROP1, second=False):
    u = t-t0; k = kp(t, .10); n = int(u/B+1e-6); s.begin(); a = lerp(-.42, .34, u/(2*BAR)); R = lerp(6.0, 4.9, u/(2*BAR))+2.2*hit(u, 0, .10); hy = 2.35
    s.camera((R*math.sin(a), 1.15+.12*u, -R*math.cos(a)), (0, hy-.05, 0), .47, .05*math.sin(u)); w = n % 4 in (1, 3)
    g = [(j*3.6-1.4*0+2.4, 3.9, .16*j*math.sin(u*.8), .35+1.5*k*((j+n) % 3 == 0)+.25*k, WHT if (j+n) % 6 == 0 else RED) for j in range(12)]+[(-4-j*3.6, 3.9, 0, .4+.4*k, RED) for j in range(2)]
    bm = beams(t, tuple(c*(.30+.75*k) for c in (WHT if w else RED)), 10, 10, 11); s.hall(t, g, bm, [], haze=.10+.12*k, fog=.028, Bw=.12)
    per = lambda i: ((0, 0, -3.2*(1 if i % 2 else 1.7)*hit(u, 0, .07)), (0, (.9 if i % 2 else -.9)*hit(u, 0, .10)+.05*math.sin(t*2+i), 0), 1+.05*k)
    s.logo(t, lmat(s.centers, (0, hy, 0), 2.75, (0, 0, 0), per), face=.04+.9*hit(u % (2*B), 0, .14), edge=.7+1.8*k, gain=1.7, sweep=-1.4+3.2*((u/(2*B)) % 1), reflect=0., envB=(1, .5, .4), faceCol=(.95, .88, .84))
    s.dust(t, n=1500, size=4.2, col=(2, .9, .7), burst=.02+u*.55, org=(0, 2.4, 0), box=(9, 1, 1), focus=6)
    return dict(expo=1.05, bloom=.55+.2*k, streak=.5+.4*k, zoom=1+.028*k, flash=1.1*hit(u, 0, .09), zblur=.35*hit(u, 0, .09)+.03*k, ca=.005+.010*k, barrel=.08*k, shake=shake(t, .004*k), vig=.6, glitch=.5*hit(u, 0, .05), seed=int(t*30))
def rows(s, t, k, col=(1, .05, .06), al=.9):
    a = s.logo2d(7); f = s.logo2d(0)
    for r in range(5):
        y = .80-r*.40; o = ((1 if r % 2 else -1)*t*1.0) % 1.70
        for c in range(5): hot = (r*2+c+int(t/B)) % 7 == 0; s.text(f if hot else a, (-3.4+c*1.70+o, y), .165, col=OFF if hot else col, alpha=al*(1 if hot else .7))
def hero(s, t, name, t0, side=0., bg='rows'):
    u = t-t0; k = kp(t); s.begin()
    if bg == 'rows': rows(s, t, k); s.rays(t, (side, .15), n=30, rot=-t*1.2, amt=.25+.35*k, core=.5+.6*k)
    face(s, name, side, .24-.10*hit(u, 0, .08), 1.92+.10*u+.05*k, fadeB=.22, con=1.18, expo=1.08+.25*k, sat=.95, rimL=(4, .08, .12), rimR=(2.6, 2.2, 2.), sweep=lerp(-2, 2, (u/(2*B)) % 1), sweepW=.13, split=.010*hit(u, 0, .08), slice=.3*hit(u, 0, .04), seed=int(t*30))
    return dict(zoom=1+.03*k, bloom=.5, streak=.45, ca=.005+.008*k, flash=.7*hit(u, 0, .06), vig=.45, shake=shake(t, .003*k), zblur=.2*hit(u, 0, .07))
def footage(s, t, t0, hits, seqs, logo=False, ex=.55):
    u = t-t0; i = max([j for j, h in enumerate(hits) if h*S16 <= u+1e-6]); v = u-hits[i]*S16; n, st, con = seqs[i % len(seqs)]; s.begin()
    s.plate(s.clip(n, st+v), expo=.42 if logo else ex, zoom=1.08+.25*v, split=.006, **clipkw(n, 1. if i % 3 == (0 if logo else 2) else 0.), led=170. if i % 5 == 1 else 0., slice=.3*hit(v, 0, .04), seed=i)
    if logo: s.text(s.logo2d(0), (0, 0), .345+.05*v, slice=.35*hit(v, 0, .04), seed=i)
    return dict(zoom=1+.05*hit(v, 0, .07), bloom=.5, ca=.008, glitch=.55*hit(v, 0, .05), seed=i*3, zblur=.12*hit(v, 0, .07), vig=.5, grain=.06)
def slabs(s, t):
    t0 = T.DROP1+4*BAR; u = t-t0; k = kp(t); n = int(u/B+1e-6); s.begin(); a = lerp(-3.4, 3.0, ss(0, 1, u/(2*BAR)))
    s.camera((a, 1.35, -5.4+.9*math.sin(u*.9)), (a*.18, 2.55, 4), .56, -.03*a*.3); tri = [('p09', 'p12', 'p08'), ('p02', 'p09', 'p00'), ('p12', 'p08', 'p10'), ('p08', 'p12', 'p09')][(n//2) % 4]; fl = [1.05+1.1*k*((n+j) % 3 == 0) for j in range(3)]
    cs = [fig(s, tri[0], -3.7, 1.6, 2.55, 2, fl[0], .85 if n % 2 else .1, .42, y=2.75), fig(s, tri[2], 3.7, 1.6, 2.55, 2, fl[2], .1 if n % 2 else .85, -.42, y=2.75), fig(s, tri[1], 0, 3.6, 2.7, 2, fl[1], .1, 0, y=2.85)]
    cs.sort(key=lambda c: abs(c[1][0]-a)+c[1][2]); g = [(5.5+j*4, 4.6, .06*j*math.sin(t), .4+1.1*k*((j+n) % 2), WHT if (j+n) % 5 == 0 else RED) for j in range(11)]
    s.hall(t, g, beams(t, tuple(c*(.4+1.2*k) for c in (WHT if n % 2 else RED)), 8, 8, 8), cs, haze=.08+.1*k, rimCol=(1.2, .06, .08), Bw=.10); s.dust(t, n=500, size=2.4)
    return dict(zoom=1+.024*k, bloom=.5+.15*k, streak=.45, ca=.004+.007*k, flash=.6*hit(u, 0, .06), glitch=.4*hit(u % (2*B), 0, .05), seed=int(t*30), shake=shake(t, .003*k), vig=.6, expo=1.05)
def spell(s, t, t0):
    """five stabs, five letters: P-E-A-C-H"""
    u = t-t0; i = max(j for j, h in enumerate(T.STAB) if h*S16 <= u+1e-6); v = u-T.STAB[i]*S16; s.begin(); red = i % 2 == 0; nm = ('p12', 'p09', 'p08', 'p02', 'p12')[i]
    s.plate(s.clip('liquid', .5+i*.9+v), con=1.3, expo=.34 if red else .44, zoom=1.4, tint=(1, .02, .04)); s.camera((0, 0, -3.1), (0, 0, 0), .5); q = hit(v, 0, .06); c = s.centers[i]; sc = 3.9*(1+.12*v+.35*q); sd = (-1, 1, -1, 1, -1)[i]
    M = lmat(s.centers, (-c[0]*sc, -c[1]*sc, .3), sc, (0, 0, 0)); r = sd*(.42-.25*v)+sd*.6*q; Rm = np.eye(4); Rm[:3, :3] = rotm(.06, r, 0); Rm[0, 3] = -sd*.62; M = [Rm@m if j == i else np.diag([1e-5]*3+[1.]) for j, m in enumerate(M)]
    s.logo(t, M, face=.92, edge=.5+1.5*q, gain=1.3, faceCol=(1.2, .015, .035) if red else (1.1, 1.0, .95), sweep=-1.2+7*v)
    face(s, nm, sd*(.80+.05*v), .14, 1.95+.3*v, flip=sd < 0 and i != 0, fadeB=.2, con=1.2, expo=1.05, sat=.9, rimL=(4, .08, .12), rimR=(2.6, 2.2, 2.), split=.012*q, slice=.2*hit(v, 0, .03), seed=i)
    return dict(zoom=1+.06*q, flash=.12*hit(v, 0, .04), bloom=.42, streak=.3, ca=.005+.010*q, zblur=.12*q, vig=.45, shake=shake(t, .004*q))
def wall(s, t, t0):
    u = t-t0; k = kp(t); s.begin(); s.camera((.0, .25*math.sin(u*2), -4.2+.9*u), (0, 0, 0), .60, .10+.12*u)
    n = int(u/B+1e-6); tl = .16*math.sin(t*2.2)
    for r in range(-2, 3): st = (r+n) % 3; s.logo(t+r, lmat(s.centers, ((.55 if r % 2 else -.55)*(u*1.6-.8), r*.78, .30*math.sin(t*4+r*1.2)), 1.72, (-tl, .22*math.sin(t*3.1+r*.7), 0)), face=(.95, .0, .95)[st], edge=.5+1.4*k, gain=1.5, sweep=-1.2+2.6*((t*1.6+r*.2) % 1), faceCol=(1.15, .012, .03) if st == 0 else (1.05, .98, .94))
    return dict(zoom=1+.05*k, bloom=.40, streak=.35, ca=.004+.009*k, flash=.45*hit(u, 0, .05)+.8*ss(1.42, 1.6, u)**2, zblur=.02+.10*k+.22*ss(1.25, 1.6, u), glitch=.2*k, seed=int(t*24), shake=shake(t, .005*k), vig=.6)

# ---------------------------------------------------------------- F  break: only her (41.6–48.0)
def close(s, t):
    u = t-T.BREAK; i = 0 if u < 2*BAR else 1; v = u-i*2*BAR; n = ('p12', 'p09')[i]; s.begin(); s.camera((0, 0, -4), (0, 0, 4), .6)
    s.plate(s.clip('bokeh' if i else 'bulbs', .3+v*.45, 1.), con=1.25, expo=.20, zoom=1.6-.05*v, soft=3.5); s.rays(t, (-.5 if i else .5, .5), n=16, rot=t*.12, amt=.12, core=.30, hard=0.)
    s.dust(t, n=220, size=2.6, col=(1.1, .4, .28), vel=(0, .22, 0), box=(9, 5, 5), focus=3.)
    x = lerp(.62, .50, v/3.2)*(1 if i == 0 else -1); L = lerp(.10, 1., eo(v, 2.2)); face(s, n, x, .02-.015*v, lerp(3.05, 3.45, v/3.2), con=1.28, expo=(1.0 if i == 0 else .78)*L, sat=.92, rimL=(2.6*L, .05, .08), rimR=(1.8*L, 1.4*L, 1.3*L), sweep=lerp(-1.8, 2.2, v/2.6), sweepW=.30, sweepG=1.1)
    s.dust(t+40, n=16, size=9., col=(.35, .10, .07), vel=(0, .3, 0), box=(7, 4, 2), focus=4.)
    return dict(bloom=.6, streak=.4, vig=.75, ca=.004, flash=.8*hit(u, 0, .12) if i == 0 else .25*hit(v, 0, .1), grain=.055, fade=1)
def rise(s, t):
    t0 = T.BREAK+3*BAR; u = t-t0; p = u/(BAR-B); s.begin(); z = -12+16*p**1.6; s.camera((0, 1.3, z), (0, 2.9, z+20), lerp(.42, .7, p**2), .5*p**3); n = u/(B/2)
    g = [(z+3+j*3.1, 3.8, .5*p*p*j*.35, .35+1.3*((j+int(n)) % 4 == 0)+p, tuple(lerp(r, q, p*p) for r, q in zip(RED, WHT))) for j in range(16)]
    s.hall(t, g, [((0, 5.2, 42.), (math.cos(a), math.sin(a), -.3), tuple(c*p*.8 for c in WHT)) for a in np.linspace(.15, math.pi-.15, 9)+t*.15], [fig(s, 'p12', 0, 17.5, 2.75, 0, 1.9)], haze=.12+.3*p, rimCol=(1, .12, .10), Bw=.12)
    s.dust(t, n=900, size=2.6); return dict(bloom=.6+.3*p, streak=.5, zblur=.02+.15*p**2, ca=.004+.01*p, vig=.7, shake=shake(t, .003*p*p), flash=.45*ss(.88, 1, p)**2, expo=1.05)
def gap2(s, t): s.begin(); u = t-T.GAP2; s.plate(s.clip('eye', 5.), con=1.6, expo=1.4, zoom=1.2, pan=(.012, -.055)); return dict(lid=.16*math.exp(-u/.07)+.003, lidx=1.1, streak=.8, fade=1-ss(.3, .39, u))

# ---------------------------------------------------------------- G  drop two (48.0–57.6)
def finale(s, t):
    u = t-T.DROP2; k = kp(t, .10); n = int(u/B+1e-6); s.begin(); x = 1.1*math.sin(u*.75-.6); s.camera((x, 1.35, -7.4+.5*u-1.6*hit(u, 0, .12)*-1), (0, 2.65, 2), .50, .02*math.sin(u*1.3)); w = n % 2
    g = [(7+j*3.6, 4.4, 0, .45+1.4*k*((j+n) % 2), WHT if (j+n) % 3 == 0 else RED) for j in range(12)]+[(-3.5, 4.6, 0, .4+k, RED)]
    bk = (0, 3.0, 9.); bm = [(bk, (math.cos(a), math.sin(a), -.10), tuple(c*(.75+.75*k) for c in (WHT if i % 2 else RED))) for i, a in enumerate(np.linspace(.12, math.pi-.12, 12)+.05*math.sin(t*2))]
    s.hall(t, g, bm, [], haze=.13+.06*k, Bw=.13, fog=.026)
    s.dust(t, n=2200, size=5., col=(2.2, 1.0, .8), burst=.02+u*.42, org=(0, 2.2, 0), box=(9, 1, 1), focus=6)
    tx = s.cut('p12'); face(s, 'p12', -.07*x, .30-.02*k, 1.90+.03*u, fadeB=.26, con=1.18, expo=1.08+.3*k, rimL=(4.5, .08, .12), rimR=(4.5, .08, .12), sweep=lerp(-2, 2, (u/(2*B)) % 1), sweepW=.12)
    s.camera((x*.35, 0, -5), (0, 0, 0), .5); s.logo(t, lmat(s.centers, (0, -1.35, 0), 2.75*(1+.25*hit(u, 0, .08)), (0, -.05*x, 0), lambda i: ((0, 0, 0), (0, .04*math.sin(t*2+i), 0), 1+.02*k)), face=.96, edge=.6+1.5*k, gain=1.3, faceCol=(.92, .86, .82), sweep=-1.4+3.2*((u/(2*B)) % 1))
    return dict(zoom=1+.028*k, bloom=.42+.10*k, streak=.5+.4*k, flash=1.1*hit(u, 0, .09), zblur=.35*hit(u, 0, .09), ca=.004+.009*k, shake=shake(t, .004*k), vig=.55)
def duoshot(s, t, t0):
    u = t-t0; i = int(u/(2*B)+1e-6); v = u-i*2*B; k = kp(t); s.begin(); nm = ('p08', 'p00')[i % 2]; d = 1 if i % 2 else -1
    s.plate(s.clip('kalei', 1.+i*1.2+v), kal=(6., 4.)[i % 2], krot=t*.5*d, con=1.75, expo=.60+.18*k, zoom=1.1+.3*v)
    for o, al in ((-1.02, .8), (1.02, .8)): face(s, nm, o, .22, 1.55+.1*v, tone=1., con=1.3, expo=.8, alpha=al, fadeB=.25, rimL=(3, .06, .1), rimR=(3, .06, .1), flip=o > 0)
    face(s, nm, 0, .22, 1.95+.12*v+.04*k, fadeB=.22, con=1.2, expo=1.1+.2*k, sat=.95, rimL=(4, .08, .12), rimR=(2.6, 2.2, 2), split=.012*hit(v, 0, .07), slice=.3*hit(v, 0, .04), seed=i)
    return dict(zoom=1+.03*k, flash=.4*hit(v, 0, .05), bloom=.5, ca=.005+.008*k, zblur=.18*hit(v, 0, .07), vig=.5, shake=shake(t, .003*k))
def lineup(s, t, t0):
    u = t-t0; k = kp(t); n = int(u/B+1e-6); s.begin(); s.camera((lerp(-1.5, 1.5, u/BAR), 1.2, -4), (0, 2.6, 8), .55, 0); s.hall(t, [(3+j*3.4, 4.6, 0, .4+1.3*k*((j+n) % 2), WHT if (j+n) % 4 == 0 else RED) for j in range(13)], beams(t, tuple(c*(.65+.8*k) for c in WHT), 10, 10, 9), [], haze=.12+.1*k, Bw=.11)
    pr = lerp(.05, -.05, u/BAR)
    for nm, x, h, f, d in (('p10', -1.42, 1.36, 0, .35), ('p02', 1.42, 1.36, 0, .35), ('p08', -.80, 1.55, 0, .15), ('p09', .80, 1.55, 1, .15), ('p12', 0, 1.86, 0, 0)):
        on = 1. if n >= (3 if abs(x) > 1 else 2 if abs(x) > .5 else 1)-1 else 0.; face(s, nm, x+pr*(1+d*4), .30-.10*(d > .3)-.03*(d > .1), h+.04*u, flip=bool(f), fadeB=.24, con=1.2, expo=(1.1+.25*k)*on+.03, dark=d*.6, sat=.9, rimL=(4.5, .08, .12), rimR=(4.5, .08, .12) if x < 0 else (2.6, 2.2, 2))
    return dict(zoom=1+.03*k, flash=.6*hit(u, 0, .05), bloom=.5, streak=.5, ca=.004+.007*k, vig=.5, shake=shake(t, .003*k))
def frenzy(s, t, t0):
    u = t-t0; hs = (0, 2, 4, 6, 8, 10, 12, 13, 14, 15); i = max(j for j, h in enumerate(hs) if h*S16 <= u+1e-6); v = u-hs[i]*S16; q = hit(v, 0, .06); s.begin()
    if i % 3 == 1: return footage(s, t, t0, hs, [('live', .1, 1), ('club', 5.8, 1), ('club', 2.13, 1), ('live', 3.4, 1), ('live', 4.1, 1), ('live', 2.3, 1), ('eye', 2., 1), ('club', 6.2, 1), ('eye', 3., 1), ('live', .6, 1)], ex=.36)
    if i == 5: s.plate(s.clip('eye', 1.), lv=0., inv=1., expo=.32, tint=(1, .012, .03)); s.text(s.logo2d(0), (0, 0), .345*(1.0+.5*q), col=(.0, 0, 0)); return dict(zoom=1+.05*q, bloom=.1, streak=.1, vig=.2)
    if i % 3 == 2: s.text(s.logo2d(0), (0, 0), .345*(1.0+.9*q), col=OFF); s.rays(t, (0, 0), n=36, rot=t*2, amt=.8, core=.4); return dict(zoom=1+.05*q, glitch=.5*q, seed=i, ca=.01, bloom=.5, zblur=.2*q)
    n = ('p12', 'p09', 'p08', 'p12')[(i//3) % 4]; s.plate(s.clip('liquid', .8+i*.4+v), con=1.3, expo=.35, zoom=1.3, tint=(1, .02, .04)); face(s, n, 0, .03, 3.0+.8*v, tone=(i % 2)*1., con=1.25, expo=1.1, rimL=(4, .08, .12), rimR=(2.6, 2.2, 2), split=.012*q)
    return dict(zoom=1+.05*q, flash=.12*q, bloom=.5, ca=.01, zblur=.2*q, shake=shake(t, .005*q))

# ---------------------------------------------------------------- H  the mark, and the eye closes (57.6–60.0)
def end(s, t):
    u = t-T.END; s.begin(); s.camera((.0, 1.75, -6.0-.12*u), (0, 1.95, 0), .47); q = hit(u, 0, .35)
    s.hall(t, [(9, 3.1, 0, .30*q+.10, RED), (15, 3.1, 0, .22*q+.06, RED), (21, 3.1, 0, .16*q+.04, RED)], [], [], haze=.05+.4*q, glow=.6, gc=(0, 2.6))
    s.logo(t, lmat(s.centers, (0, 2.05, 0), 2.65*(1+.30*hit(u, 0, .06)), (0, 0, 0)), face=.92, edge=1.+4*q, gain=1.2, reflect=.0, sweep=lerp(-1.6, 2.4, ss(.35, 1.5, u)), faceCol=(.92, .86, .82))
    s.dust(t, n=1100, size=3.6, col=(1.8, .7, .5), burst=.05+u*.5, org=(0, 2.1, 0), box=(8, 1, 1), focus=6)
    return dict(flash=1.2*hit(u, 0, .12), zblur=.35*hit(u, 0, .10), bloom=.38, streak=.40, ca=.003+.01*q, vig=.65, lid=lerp(1.2, .003, ss(1.55, 2.12, u)), lidx=lerp(1.6, .9, ss(1.55, 2.12, u)), fade=1-ss(2.16, 2.32, u), shake=shake(t, .006*hit(u, 0, .12)))

LV = [('live', .55, 1), ('club', 5.75, 1), ('live', 2.0, 1), ('live', 1.6, 1), ('club', 2.17, 1), ('live', 4.1, 1), ('live', 3.55, 1)]
LV2 = [('live', 2.5, 1), ('club', 5.73, 1), ('live', 4.5, 1), ('club', 2.35, 1)]
D1, D2 = T.DROP1, T.DROP2
SHOTS = [  # (start, function)
 (0, eye), (T.HALL, hall), (T.GROOVE, cred), (T.GROOVE+3*BAR, places), (T.BUILD, build), (T.GAP1, gap), (D1, drop_logo), (D1+2*BAR, lambda s, t: hero(s, t, 'p12', D1+2*BAR)),
 (D1+3*BAR, lambda s, t: footage(s, t, D1+3*BAR, T.STAB_ALT, LV)), (D1+4*BAR, slabs), (D1+6*BAR, lambda s, t: spell(s, t, D1+6*BAR)), (D1+7*BAR, lambda s, t: wall(s, t, D1+7*BAR)),
 (T.BREAK, close), (T.BREAK+3*BAR, rise), (T.GAP2, gap2), (D2, finale), (D2+2*BAR, lambda s, t: duoshot(s, t, D2+2*BAR)), (D2+3*BAR, lambda s, t: footage(s, t, D2+3*BAR, (0, 4, 8, 12), LV2, True)),
 (D2+4*BAR, lambda s, t: lineup(s, t, D2+4*BAR)), (D2+5*BAR, lambda s, t: frenzy(s, t, D2+5*BAR)), (T.END, end)]
def frame(s, t):
    a, f = [x for x in SHOTS if x[0] <= t+1e-6][-1]; t = max(t, a)+1e-9; return s.finish(t, **f(s, t))
