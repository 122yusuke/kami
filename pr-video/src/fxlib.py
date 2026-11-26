"""Supersampled effect layers.
Effects are authored in 'half-resolution units' (the coordinates/widths/blur radii the code was tuned
with), but drawn on a canvas at SS x the output resolution and box-downsampled: lines are
anti-aliased and thin, glows are smooth, nothing is upscaled from a blurry half-res buffer."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 2            # supersampling factor over the output resolution (set lower for 4K)
OUT = [1920, 1080]


def configure(W, H):
    OUT[:] = [W, H]
    global SS
    SS = 2 if W <= 2000 else 1


class _Draw:
    def __init__(self, img, k):
        self.d, self.k = ImageDraw.Draw(img), k

    def _p(self, xy):
        k = self.k
        if xy and isinstance(xy[0], (tuple, list)):
            return [(x * k, y * k) for x, y in xy]
        return [v * k for v in xy]

    def _w(self, w):
        return max(1, int(round((w or 1) * self.k * 0.75)))     # a touch finer than the half-res original

    def line(self, xy, fill=None, width=1, joint=None):
        self.d.line(self._p(list(xy)), fill=fill, width=self._w(width), joint=joint)

    def polygon(self, xy, fill=None, outline=None, width=1):
        self.d.polygon(self._p(list(xy)), fill=fill, outline=outline, width=self._w(width))

    def ellipse(self, xy, fill=None, outline=None, width=1):
        self.d.ellipse(self._p(list(xy)), fill=fill, outline=outline, width=self._w(width))

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self.d.rectangle(self._p(list(xy)), fill=fill, outline=outline, width=self._w(width))

    def arc(self, xy, start, end, fill=None, width=1):
        self.d.arc(self._p(list(xy)), start, end, fill=fill, width=self._w(width))


class FXL:
    """'L' layer addressed in half-res units (sw, sh) but stored at SS x output resolution."""

    def __init__(self, sw, sh, img=None):
        self.sw, self.sh = sw, sh
        self.k = OUT[0] * SS / sw
        self.img = img if img is not None else Image.new("L", (int(round(sw * self.k)), int(round(sh * self.k))), 0)

    @property
    def draw(self):
        return _Draw(self.img, self.k)

    def blur(self, r):
        return FXL(self.sw, self.sh, self.img.filter(ImageFilter.GaussianBlur(r * self.k)))

    def arr(self):
        """float32 (H, W) at output resolution, 0..255 (anti-aliased box downsample)."""
        return np.asarray(self.img.resize(tuple(OUT), Image.BOX if SS > 1 else Image.BILINEAR), np.float32)


def colorize(a, color):
    """(H, W) 0..255 -> (H, W, 3) additive light of the given colour."""
    return a[..., None] / 255.0 * np.asarray(color, np.float32)


# ------------------------------------------------------------- the film's triangle language
# One rule everywhere: upward equilateral, concentric, cyan -> pink -> white (inside -> out),
# drawn as a single stroke from the top vertex, always inside the frame.
TRI_COLS = ((0, 205, 255), (255, 30, 205), (235, 245, 255))


def tri_vertices(cx, cy, r):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (-90, 30, 150)]


def tri_rmax(cx, cy, w, h, margin=0.05):
    m = h * margin
    return max(1.0, min(cy - m, 2 * (h - m - cy), (cx - m) / 0.866, (w - m - cx) / 0.866))


def tri_stroke(cx, cy, r, p):
    """Polyline of the triangle outline drawn up to fraction p (0..1), clockwise from the top."""
    v = tri_vertices(cx, cy, r)
    pts = [v[0]]
    p = max(0.0, min(1.0, p)) * 3
    for k in range(3):
        a, b = v[k], v[(k + 1) % 3]
        f = max(0.0, min(1.0, p - k))
        if f <= 0:
            break
        pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return pts


def tri_vertices_rot(cx, cy, r, deg):
    """Upward triangle rotated clockwise by deg (120 deg brings it back to the same shape)."""
    return [(cx + r * math.cos(math.radians(a + deg)), cy + r * math.sin(math.radians(a + deg))) for a in (-90, 30, 150)]


def tri_closed(cx, cy, r, deg=0.0):
    v = tri_vertices_rot(cx, cy, r, deg)
    return v + [v[0]]


def twist(q):
    """0..1 -> rotation in degrees: one clean third-turn, fast start, soft landing."""
    q = max(0.0, min(1.0, q))
    return 120.0 * (1 - (1 - q) ** 3)


def neon_tri_burst(cx, cy, sw, sh, u, color, delay=0.0, r_start=None, charge=0.10, life=0.6, spin=1.0, core=None, ang0=0.0):
    """One neon triangle: a short charge (it pinches and flares), then it spins a third-turn and
    blasts out of the frame, leaving a smooth motion-blurred light trail. Coordinates in half-res
    units (sw, sh). Returns additive float RGB at output resolution, or None."""
    u = u - delay
    if u < 0:
        return None
    rs = sh * 0.06 if r_start is None else r_start
    rout = math.hypot(sw, sh) * 1.15

    def state(v):
        if charge > 0 and v < charge:                  # pinch: shrink a little, no spin
            c = v / charge
            return rs * (1 - 0.45 * c * c), 0.0, (0.6 if core is not None else 1.0)
        q = min(1.0, max(0.0, v - charge) / life)
        return rs * 0.55 + rout * q ** 2.3, ang0 + spin * twist(q), (1 - q) ** 0.5   # accelerating blast

    if u > charge + life:
        return None
    r, ang, fade = state(u)
    head = FXL(sw, sh)
    trail = FXL(sw, sh)
    hd, td = head.draw, trail.draw
    wn = max(2.0, sh * 0.009)
    hd.line(tri_closed(cx, cy, r, ang), fill=int(255 * fade), width=wn, joint="curve")
    for j in range(1, 22):                             # motion blur: dense sub-frames back in time
        rj, aj, fj = state(max(0.0, u - j * 0.0045))
        td.line(tri_closed(cx, cy, rj, aj), fill=int(95 * fj * (1 - j / 22) ** 1.6), width=wn * 0.9, joint="curve")
    for vx, vy in tri_vertices_rot(cx, cy, r, ang):    # star points on the vertices
        s = wn * 0.7                                   # small, crisp star points
        hd.ellipse([vx - s, vy - s, vx + s, vy + s], fill=int(255 * fade))
    flare = 0.0 if core is not None else math.exp(-((u - charge) / 0.05) ** 2)   # release flash
    core_l = head.arr()
    out = colorize(head.blur(sh * 0.012).arr() * (1.6 + 2.5 * flare), color)
    out += colorize(head.blur(sh * 0.04).arr() * (0.9 + 1.5 * flare), color)
    out += colorize(trail.blur(sh * 0.010).arr() * 1.5, color)
    out += colorize(core_l, core or (255, 255, 255)) * 0.9      # hot core
    return out


def neon_burst_set(cx, cy, sw, sh, u, r_start=None):
    """The film's three nested neon triangles (cyan / pink / white) bursting in a tight stagger."""
    acc = None
    for k, col in enumerate(TRI_COLS):
        o = neon_tri_burst(cx, cy, sw, sh, u, col, delay=0.05 * k,
                           r_start=None if r_start is None else r_start * (0.55, 0.78, 1.0)[k])
        if o is not None:
            acc = o if acc is None else acc + o
    return acc


def neon_cross_set(cx, cy, sw, sh, u, life=0.6):
    """Lead-in version: no white. Cyan and pink triangles spin in OPPOSITE directions so they keep
    crossing each other as they fly out (two pairs, the second a beat smaller and later)."""
    acc = None
    for k, (col, sp, dl, rs) in enumerate(((TRI_COLS[0], 1.0, 0.0, 1.0), (TRI_COLS[1], -1.0, 0.0, 1.0),
                                           (TRI_COLS[0], 1.0, 0.09, 0.6), (TRI_COLS[1], -1.0, 0.09, 0.6))):
        hot = tuple(int(c * 0.8 + 40) for c in col)            # core stays cyan / pink, never white
        o = neon_tri_burst(cx, cy, sw, sh, u, col, delay=dl + (0.025 if sp < 0 else 0.0),
                           r_start=sh * 0.10 * rs * (1.25 if sp < 0 else 1.0), spin=sp, core=hot,
                           charge=0.0, ang0=(-35.0 if sp < 0 else 0.0), life=life)     # never stacked on the cyan one
        if o is not None:                                       # max, not sum: overlaps never blow out to white
            acc = o * 0.7 if acc is None else np.maximum(acc, o * 0.7)
    return acc


def neon_cross_drop(cx, cy, sw, sh, u):
    """The drop's answer to the lead-in: the same crossing language, stronger. Three cyan/pink pairs
    spin in opposite directions as they fly out (bigger, faster), then a triangle shockwave (no spin)
    rolls out behind them. No white anywhere; overlaps take the max so nothing blows out."""
    acc = None
    sets = ((0.0, 1.0), (0.07, 0.72), (0.14, 0.48))
    for dl0, rs in sets:
        for col, sp in ((TRI_COLS[0], 1.0), (TRI_COLS[1], -1.0)):
            hot = tuple(int(c * 0.8 + 40) for c in col)
            o = neon_tri_burst(cx, cy, sw, sh, u, col, delay=dl0 + (0.025 if sp < 0 else 0.0),
                               r_start=sh * 0.13 * rs * (1.5 if sp < 0 else 1.0), spin=sp, core=hot,
                               charge=0.0, ang0=(-35.0 if sp < 0 else 0.0), life=0.5)   # sizes differ: never a star
            if o is not None:
                acc = o * 0.75 if acc is None else np.maximum(acc, o * 0.75)
    for col, dl in ((TRI_COLS[0], 0.18), (TRI_COLS[1], 0.21)):          # shockwave: straight, no spin
        hot = tuple(int(c * 0.8 + 40) for c in col)
        o = neon_tri_burst(cx, cy, sw, sh, u, col, delay=dl, r_start=sh * 0.2, spin=0.0, core=hot,
                           charge=0.0, life=0.38)
        if o is not None:
            acc = o * 0.6 if acc is None else np.maximum(acc, o * 0.6)
    return acc
