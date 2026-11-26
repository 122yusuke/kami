"""Prepend a 2.5 s Tokyo -> world lead-in to the finished opening movie.

    python3 src/add_flourish.py [main_nosound.mp4] [main_soundtrack.wav] [out.mp4]

A rising harp/bell run plays over darkness while a point of light grows in the centre;
it lands exactly where the main movie begins (bell chord + soft thump on the landing).
"""
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import json
import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.signal import resample_poly

import audio as A
import fxlib
import music as M
import timeline as tl
from audio import SR, note, place, tt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
LEAD = 2.5                       # Tokyo -> globe -> world, then the movie begins
W, H, FPS = 1920, 1080, tl.FPS


def read_wav24(path):
    with wave.open(str(path)) as w:
        n, ch = w.getnframes(), w.getnchannels()
        raw = np.frombuffer(w.readframes(n), np.uint8).reshape(n, ch, 3).astype(np.int32)
    v = raw[..., 0] | (raw[..., 1] << 8) | (raw[..., 2] << 16)
    v = np.where(v >= 2 ** 23, v - 2 ** 24, v)
    return v.astype(np.float64) / (2 ** 23 - 1)


def write_wav24(path, st):
    pcm = (np.clip(st, -1, 1) * (2 ** 23 - 1)).astype(np.int32)
    raw = np.zeros((len(st), 2, 3), np.uint8)
    for b in range(3):
        raw[..., b] = (pcm >> (8 * b)) & 0xFF
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(raw.tobytes())


NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _first_chord():
    """First chord of the movie's music (epic track: the prelude starts on D minor).
    The voicing's second note is taken as the root by _arp_names."""
    bar0 = -int(round(tl.OFF / tl.BAR))
    ch = M.EPIC_PROG[bar0 % 4]
    root = M.EPIC_V[ch][0][:-1]
    v = [n for n in M.EPIC_V[ch]]
    return [v[1], root + "3"] + v[2:]


def _arp_names(chord, start_oct=4, count=12):
    pcs = sorted({NAMES.index(n[:-1]) for n in chord})
    root = NAMES.index(chord[1][:-1]) if len(chord) > 1 else pcs[0]
    pcs = sorted(pcs, key=lambda p: (p - root) % 12)        # root, third, fifth ...
    out, octv = [], start_oct
    while len(out) < count:
        for p in pcs:
            o = octv + (1 if p < pcs[0] else 0)
            out.append(f"{NAMES[p]}{o}")
            if len(out) == count:
                break
        octv += 1
    return out, NAMES[root]


def flourish_audio(total):
    """Lead-in: a reversed bell-chord shimmer swelling up from silence ('fuwaaa'),
    landing on a glassy chime in the movie's first chord."""
    buf = np.zeros(int(total * SR))
    chord = _first_chord()
    names, root = _arp_names(chord)
    n = int(LEAD * SR)
    sw = np.zeros(n)
    for nm in names[2:8]:                       # bell chord, played backwards
        bl = M.bell(note(nm), LEAD, 1.0)[:n]
        sw[: len(bl)] += bl
    sw = sw[::-1] * np.linspace(0, 1, n) ** 1.5
    air = M.hp(np.random.default_rng(3).standard_normal(n), 3000)
    air = A.sweep_filter(air, 2000, 12000, "high") * np.linspace(0, 1, n) ** 3 * 0.25
    place(buf, sw + air, 0.0, 1.0)
    pad = M.lp(M.chord_saw(M.chord_notes(chord, 1), LEAD + 0.3, voices=5, detune=0.15, cutoff=1200), 1200)
    pad *= np.linspace(0, 1, len(pad)) ** 2.5
    place(buf, pad, 0.0, 0.3)
    place(buf, M.bell(note(f"{root}6"), 1.6, 0.8), SHOCK)                    # Tokyo lights up
    mb = int(1.2 * SR)
    boom = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-tt(mb) * 7)) / SR) * np.exp(-tt(mb) * 3.0)
    place(buf, boom, SHOCK, 0.9)                                               # shockwave
    place(buf, M.hp(np.random.default_rng(4).standard_normal(int(0.5 * SR)), 2500) * np.exp(-tt(int(0.5 * SR)) * 8) * 0.25, SHOCK)
    for i, ta in enumerate(ARRIVE):                                            # 'kin, kin' as the world lights up
        f = note(names[2 + (i % 6)]) * 2
        place(buf, M.fm_bell(f, 0.5, 0.25), ta, 0.6 + 0.3 * (i / len(ARRIVE)))
    wn = int(1.0 * SR)
    wh = A.sweep_filter(np.random.default_rng(9).standard_normal(wn), 300, 6000, "band" if False else "high")
    place(buf, wh * np.sin(np.linspace(0, math.pi, wn)) * 0.18, 0.85)       # camera pulls back
    # landing: glassy chime + soft harp chord + low thump, all in the first chord
    for nm in (f"{root}6", names[7]):
        place(buf, M.bell(note(nm), 2.2, 0.9), LEAD)
        place(buf, M.fm_bell(note(nm) * 2, 1.2, 0.6), LEAD)
    for nm in M.chord_notes(chord, 1):
        place(buf, M.harp(note(nm), 1.4, 0.7), LEAD)
    m = int(0.9 * SR)
    thump = np.sin(2 * np.pi * np.cumsum(45 + 60 * np.exp(-tt(m) * 9)) / SR) * np.exp(-tt(m) * 4.5)
    place(buf, thump, LEAD, 0.5)
    wet = A.reverb(buf, seed=5)
    return buf * 2.2 + wet * 0.8


# ------------------------------------------------------------- Tokyo -> world (map data: Natural Earth, public domain)
GEO = ROOT / "assets/geo"
TOKYO = (139.69, 35.69)
DEST = [(-0.13, 51.5), (-74.0, 40.7), (-118.2, 34.0), (2.35, 48.85), (13.4, 52.5), (1.43, 38.9),
        (151.2, -33.9), (126.98, 37.57), (103.8, 1.35), (55.3, 25.2), (-46.6, -23.5), (-99.1, 19.4),
        (77.2, 28.6), (100.5, 13.75), (-123.1, 49.3)]   # directions only (no labels)
CYAN, PINK, VIOLET, GOLD = (0, 205, 255), (255, 30, 205), (140, 95, 255), (255, 196, 90)


def _rings(path):
    d = json.load(open(path))
    feats = d["features"] if "features" in d else [d]
    out = []
    for f in feats:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            out.append(np.array(poly[0], np.float64))
    return out


JAPAN = _rings(GEO / "japan_50m.geojson")
WORLD = _rings(GEO / "ne_110m_land.geojson")


def _xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def _proj(pts_xyz, lon0, lat0, R, cx, cy):
    """Orthographic projection centred on (lon0, lat0)."""
    lo, la = math.radians(lon0), math.radians(lat0)
    e = np.array([-math.sin(lo), math.cos(lo), 0.0])
    n = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    c = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    x = pts_xyz @ e
    y = pts_xyz @ n
    z = pts_xyz @ c
    return np.stack([cx + x * R, cy - y * R], -1), z > 0


def _polyline(d, xy, vis, fill, width):
    seg = []
    for p, v in zip(xy, vis):
        if v:
            seg.append(tuple(p))
        elif len(seg) > 1:
            d.line(seg, fill=fill, width=width)
            seg = []
        else:
            seg = []
    if len(seg) > 1:
        d.line(seg, fill=fill, width=width)


def _great_circle(a, b, n=80):
    pa, pb = _xyz(*a), _xyz(*b)
    om = math.acos(np.clip(pa @ pb, -1, 1))
    ts = np.linspace(0, 1, n)
    pts = (np.sin((1 - ts) * om)[:, None] * pa + np.sin(ts * om)[:, None] * pb) / math.sin(om)
    lift = 1 + 0.12 * np.sin(ts * math.pi)          # arcs rise above the surface
    return pts * lift[:, None]


ARCS = [_great_circle(TOKYO, d_) for d_ in DEST]
ARRIVE = [1.0 + 0.04 * i + 0.8 for i in range(len(ARCS))]      # when each arc reaches its destination
_rs = np.random.default_rng(21)
STARS = np.stack([_rs.uniform(-1, 1, 420), _rs.uniform(-1, 1, 420), _rs.uniform(0.25, 1.0, 420)], -1)
def _tri(d, x, y, r, rot, col, w):
    """Triangle outline (the cut's shockwave shape)."""
    pts = [(x + r * math.cos(rot + k * math.tau / 3), y + r * math.sin(rot + k * math.tau / 3)) for k in range(3)]
    d.line(pts + [pts[0]], fill=col, width=w, joint="curve")


def ease_out(x, p=3):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** p


SHOCK = 0.2
BURST_AT = [0.0, 0.0]                                                       # Tokyo lights up / shockwave


def _font(size):
    return ImageFont.truetype(str(ROOT / "assets/fonts/Anton.ttf"), int(size))


def lead_frame(t):
    p = t / LEAD
    zoom_p = min(1.0, max(0.0, (t - 0.9) / 0.9))          # 0.9 -> 1.8 s camera pulls back
    zp = zoom_p * zoom_p * (3 - 2 * zoom_p)
    R = math.exp(math.log(2400) * (1 - zp) + math.log(430) * zp)
    lon0 = TOKYO[0] - 12 * zp - 6 * max(0.0, t - 1.8)      # slow spin once we're out
    lat0 = TOKYO[1] - 12 * zp
    cx, cy = W / 2, H / 2
    img = Image.new("RGB", (W, H), (2, 4, 14))
    sd = ImageDraw.Draw(img)
    dzp = 0.0 if not (0.9 < t < 1.8) else 6 * zoom_p * (1 - zoom_p) / 0.9      # pull-back speed
    sc = 1.0 - 0.35 * zp                                                       # stars drift inwards as we pull back
    for sx, sy, sb in STARS:
        x = cx + sx * W * 0.62 * sc
        y = cy + sy * H * 0.62 * sc
        b = int(230 * sb * min(1.0, t / 0.3))
        tw = 0.6 + 0.4 * math.sin(t * 7 + sx * 40)
        if dzp > 0.05:                                                         # streaks while the camera moves
            L = 1 + dzp * 40 * sb
            ux, uy = (x - cx), (y - cy)
            n = math.hypot(ux, uy) + 1e-6
            sd.line([(x, y), (x + ux / n * L, y + uy / n * L)], fill=(b, b, min(255, b + 40)), width=1)
        else:
            r_ = 1.6 if sb > 0.75 else 0.9
            sd.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(int(b * tw), int(b * tw), min(255, int(b * tw) + 40)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # globe disc + graticule (fades in while pulling back)
    if zp > 0.02:
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(8, 14, 40, int(200 * zp)), outline=VIOLET + (int(160 * zp),), width=2)
        for lat in range(-60, 90, 30):
            pts = _xyz(np.linspace(-180, 180, 120), np.full(120, lat))
            xy, vis = _proj(pts, lon0, lat0, R, cx, cy)
            _polyline(d, xy, vis, VIOLET + (int(70 * zp),), 1)
        for lon in range(-180, 180, 30):
            pts = _xyz(np.full(90, lon), np.linspace(-90, 90, 90))
            xy, vis = _proj(pts, lon0, lat0, R, cx, cy)
            _polyline(d, xy, vis, VIOLET + (int(70 * zp),), 1)
        for ring in WORLD:
            xy, vis = _proj(_xyz(ring[:, 0], ring[:, 1]), lon0, lat0, R, cx, cy)
            _polyline(d, xy, vis, CYAN + (int(150 * zp),), 2)
    # Japan, drawing itself in neon
    draw_p = min(1.0, t / 0.7)
    for ring in JAPAN:
        k = max(2, int(len(ring) * draw_p))
        xy, vis = _proj(_xyz(ring[:k, 0], ring[:k, 1]), lon0, lat0, R, cx, cy)
        flash = max(0.0, 1 - abs(t - SHOCK) / 0.25) if t >= SHOCK - 0.05 else 0.0
        col = tuple(int(c * (1 + 0.15 * flash)) if c < 222 else c for c in CYAN)   # brightens, never turns white
        _polyline(d, xy, vis, col + (255,), (3 if zp < 0.5 else 2) + int(3 * flash))
    # arcs from Tokyo to the world
    if t > 1.0:
        for i, arc in enumerate(ARCS):
            q = min(1.0, max(0.0, (t - 1.0 - 0.04 * i) / 0.8))
            if q <= 0:
                continue
            k = max(2, int(len(arc) * q))
            xy, vis = _proj(arc[:k], lon0, lat0, R, cx, cy)
            col = PINK if i % 2 else CYAN
            _polyline(d, xy, vis, col + (230,), 3)
            if vis[k - 1]:
                x, y = xy[k - 1]
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255, 255))
                da = t - ARRIVE[i]
                if 0 <= da < 0.6:                                # light bursts where the arc lands
                    e = 1 - da / 0.6
                    L2 = 14 + 70 * min(1.0, da / 0.08) * e
                    cc = col + (int(255 * e),)
                    d.line([(x - L2, y), (x + L2, y)], fill=(255, 255, 255, int(255 * e)), width=2)
                    d.line([(x, y - L2), (x, y + L2)], fill=(255, 255, 255, int(255 * e)), width=2)
                    rr = 8 + 90 * (da / 0.6) ** 0.6
                    d.line(fxlib.tri_stroke(x, y, rr, 1.0), fill=cc, width=3)   # same triangle language
                    rc = 10 * e
                    d.ellipse([x - rc, y - rc, x + rc, y + rc], fill=(255, 255, 255, int(255 * e)))
    # Tokyo glint
    txy, tv = _proj(_xyz(*TOKYO)[None, :], lon0, lat0, R, cx, cy)
    tx, ty = txy[0]
    g = min(1.0, max(0.0, (t - 0.2) / 0.3))
    L = (30 + 160 * g) * (1 - 0.4 * zp)
    d.line([(tx - L, ty), (tx + L, ty)], fill=(225, 240, 255, int(255 * g)), width=3)
    d.line([(tx, ty - L * 0.7), (tx, ty + L * 0.7)], fill=(225, 240, 255, int(255 * g)), width=3)
    r = 6 + 6 * g
    d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(255, 255, 255, int(255 * g)))
    ds = t - SHOCK
    BURST_AT[:] = [tx, ty]
    glow = lay.filter(ImageFilter.GaussianBlur(10))
    img.paste(glow, (0, 0), glow)
    img.paste(lay, (0, 0), lay)
    # labels
    dt = ImageDraw.Draw(img)
    la = min(1.0, max(0.0, (t - 0.35) / 0.3)) * (1 - min(1.0, max(0.0, (t - 1.1) / 0.3)))
    if la > 0:
        f = _font(30)
        dt.text((tx + 22, ty + 14), "TOKYO", font=f, fill=tuple(int(v * la) for v in (220, 240, 255)))
    # story status in the HUD position: ORIGIN -> DESTINATION
    st = "ORIGIN: TOKYO" if t < 1.0 else "DESTINATION: WORLD"
    k = int(((t - (0.2 if t < 1.0 else 1.0)) / 0.035))
    if k > 0:
        hf = _font(int(H * 0.03))
        dt.text((int(H * 0.075), int(H * 0.075)), st[:k] + ("_" if int(t * 3) % 2 == 0 else ""), font=hf, fill=(0, 205, 255))
    fa = min(1.0, max(0.0, (t - 0.45) / 0.35))
    if fa > 0:
        f = _font(46)
        txt = "F R O M   J A P A N"
        w = dt.textlength(txt, font=f)
        dt.text((W / 2 - w / 2, H * 0.86), txt, font=f, fill=tuple(int(v * fa) for v in (235, 245, 255)))
    a = np.asarray(img, np.float32)
    nb = fxlib.neon_cross_set(BURST_AT[0] / 2, BURST_AT[1] / 2, W // 2, H // 2, t - SHOCK + 0.10)
    if nb is not None:                               # neon triangles blast out of Tokyo
        a = a + nb
    a *= min(1.0, t / 0.2)
    a += 255 * 0.5 * max(0.0, 1 - (LEAD - t) / 0.12) ** 2     # flash into the movie
    lbh = int(round(H * 0.055))                       # same cinemascope bars as the movie until the drop
    a[:lbh] = 0
    a[H - lbh:] = 0
    return np.clip(a, 0, 255).astype(np.uint8)


def main():
    main_v = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "GANMA_PEACH_opening_1920x1080_sacred_nosound_mandala-hex12_neo.mp4"
    main_a = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / "soundtrack_epic.wav"
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / "GANMA_PEACH_opening_1920x1080_final.mp4"

    # audio: lead-in + main, flourish mixed on top, true-peak safe
    st = read_wav24(main_a)
    total = LEAD + len(st) / SR
    fl = flourish_audio(total)
    mix = np.zeros((int(total * SR), 2))
    k = int(LEAD * SR)
    mix[k:k + len(st)] = st[: len(mix) - k]
    lim = 10 ** (-1.5 / 20)
    fl *= 0.55 / np.max(np.abs(fl))                  # flourish sits at the main movie's level
    for _ in range(12):                              # only the flourish is turned down if peaks collide
        tp = np.max(np.abs(resample_poly(mix + fl[:, None], 4, 1, axis=0)))
        if tp <= lim:
            break
        fl *= 0.9
    mix += fl[:, None]
    wav = OUT / "soundtrack_final.wav"
    write_wav24(wav, mix)

    # picture: lead-in frames, then the main movie
    global W, H
    mw, mh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height", "-of", "csv=p=0", str(main_v)],
                                     capture_output=True, text=True).stdout.strip().split(","))
    if abs(mw / mh - W / H) > 0.01:                  # portrait / square: draw the lead-in in that shape
        W, H = mw, mh
        fxlib.configure(W, H)
    lead_mp4 = OUT / "_lead.mp4"
    proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                             "-pix_fmt", "yuv420p", str(lead_mp4)], stdin=subprocess.PIPE)
    for i in range(int(round(LEAD * FPS))):
        proc.stdin.write(lead_frame(i / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    uhd = mw > 1920
    rate = ["-maxrate", "100M", "-bufsize", "200M"] if uhd else ["-maxrate", "40M", "-bufsize", "80M"]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(lead_mp4), "-i", str(main_v), "-i", str(wav),
                    "-filter_complex", f"[0:v]scale={mw}:{mh}:flags=lanczos[l];[l][1:v]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-tune", "film", "-profile:v", "high",
                    "-x264-params", "aq-mode=3:deblock=-1,-1", *rate,
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print("wrote", out)
    if os.environ.get("PR_PRORES") == "1":           # near-lossless master for LED playback systems
        mov = out.with_suffix(".mov")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(lead_mp4), "-i", str(main_v),
                        "-i", str(wav), "-filter_complex", f"[0:v]scale={mw}:{mh}:flags=lanczos[l];[l][1:v]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]", "-map", "2:a", "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
                        "-c:a", "pcm_s24le", "-shortest", str(mov)], check=True)
        print("wrote", mov)
    lead_mp4.unlink()


if __name__ == "__main__":
    main()
