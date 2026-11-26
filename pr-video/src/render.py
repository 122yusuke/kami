"""Render the GANMA x PEACH opening movie (30 s).

    python3 src/render.py                 # 1920x1080 (festival LED / YouTube)
    python3 src/render.py --vertical      # 1080x1920 (Reels / TikTok / Stories)
    python3 src/render.py --preview 15.2  # write a single frame PNG for checking

Outputs (in output/):
    GANMA_PEACH_opening_<WxH>_sound.mp4    with soundtrack
    GANMA_PEACH_opening_<WxH>_nosound.mp4  picture only (no audio track)
"""
import argparse
import math
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import timeline as tl
import neo
import fxlib
from fxlib import FXL
import os
NEO = os.environ.get("PR_NEO") == "1"

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets/fonts"
CUT = ROOT / "assets/cutouts"
LOGOS = ROOT / "assets/logos"
OUT = ROOT / "output"

# ------------------------------------------------------------- copy / colours
TXT_INTRO = ("TWO ENERGIES", "ONE STAGE")
TXT_SUB = "SPECIAL DJ SET"
NAME_A, NAME_B = "GANMA", "PEACH"
CYAN = (0, 205, 255)
PINK = (255, 30, 205)
WHITE = (255, 255, 255)
GOLD = (255, 196, 90)
VIOLET = (140, 95, 255)   # halfway between CYAN and PINK on the colour wheel (for the ×)
SACRED = False        # --sacred: god rays, rose window, halos, gold dust (for the Canon version)

W, H = 1920, 1080
VERTICAL = False


MANDALA = "glass"     # --mandala: glass (original) | neon | gold | prism
COUNTDOWN = "plain"   # --countdown: plain | neon | hud | sacred
SEAL_VARIANT = None   # set from --mandala seal-lotus / seal-star / seal-circle


def setup(vertical: bool, sacred: bool = False, mandala: str = "glass", countdown: str = "plain"):
    global W, H, VERTICAL, SACRED, MANDALA, COUNTDOWN
    COUNTDOWN = countdown
    global SEAL_VARIANT
    SEAL_VARIANT = mandala.split("-", 1)[1] if mandala.startswith("seal-") else None
    VERTICAL = vertical
    SACRED = sacred
    MANDALA = mandala
    W, H = (1080, 1920) if vertical else (1920, 1080)
    if vertical and os.environ.get("PR_SQUARE") != "1":   # 9:16: room between the two, one size for solo + pair
        global PAIR_DX, PAIR_FACE, PAIR_EYE
        PAIR_DX, PAIR_FACE, PAIR_EYE = 0.21, 0.048, 0.33
    if os.environ.get("PR_SQUARE") == "1":    # 1:1 for feed posts (layout family chosen by --vertical)
        W, H = 1080, 1080
        PAIR_DX = 0.22                        # the narrow frame: give the two people room (0.14 overlapped them)
        PAIR_FACE, PAIR_EYE = 0.056, 0.29     # ...a little smaller; solo and pair shots share this exact size
    if os.environ.get("PR_UHD") == "1":       # 4K UHD for festival LED walls
        W, H = W * 2, H * 2
    fxlib.configure(W, H)


# ------------------------------------------------------------- easing / env
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=3):
    return clamp(x) ** p


def back_out(x, s=1.9):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def decay(dt, k):
    return 0.0 if dt == float("inf") or dt < 0 else math.exp(-dt / k)


def in_range(t, r):
    return r[0] <= t < r[1]


def hashf(*a):
    """Deterministic pseudo random in [0,1) from ints/floats."""
    h = 0
    for v in a:
        h = (h * 1000003) ^ int(v * 1000)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


# ------------------------------------------------------------- cached assets
@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), int(size))


@lru_cache(None)
def artist(name):
    im = Image.open(CUT / f"{name}.png").convert("RGBA")
    if "android" in name and name.split("_")[0] not in PIXEL_ALIGNED | {"duo2", "duo3"}:   # mid-leg crop: dissolve the hard bottom edge
        a = np.asarray(im).copy()
        h = a.shape[0]
        f = np.clip((h - np.arange(h)) / (h * 0.14), 0, 1) ** 1.5
        a[..., 3] = (a[..., 3] * f[:, None]).astype(np.uint8)
        im = Image.fromarray(a, "RGBA")
    return im


@lru_cache(24)
def artist_scaled(name, height):
    im = artist(name)
    w = int(im.width * height / im.height)
    im = im.resize((w, int(height)), Image.LANCZOS)
    return im


@lru_cache(24)
def artist_glow(name, height, color):
    """Coloured rim glow behind the cutout."""
    im = artist_scaled(name, height)
    pad = int(height * 0.08)
    a = im.getchannel("A")
    big = Image.new("L", (im.width + pad * 2, im.height + pad * 2), 0)
    big.paste(a, (pad, pad))
    small = big.resize((big.width // 4, big.height // 4), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(height / 120)).resize(big.size, Image.BILINEAR)
    small = small.point(lambda v: min(255, int(v * 1.6)))
    g = Image.new("RGBA", big.size, color + (0,))
    g.putalpha(small)
    return g, pad


@lru_cache(24)
def text_img(text, fname, size, color, glow=None, spacing=0.0, stroke=0, outline_only=False):
    f = font(fname, size)
    # measure with letter spacing
    widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else size * 0.3 for ch in text]
    adv = [f.getlength(ch) for ch in text]
    sp = size * spacing
    tw = int(sum(adv) + sp * (len(text) - 1)) + stroke * 2
    asc, desc = f.getmetrics()
    th = asc + desc + stroke * 2
    pad = int(size * 0.5) if glow else int(size * 0.1) + stroke
    im = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = pad + stroke
    for ch, a in zip(text, adv):
        if outline_only:
            d.text((x, pad + stroke), ch, font=f, fill=(0, 0, 0, 0), stroke_width=stroke, stroke_fill=color + (255,))
        else:
            d.text((x, pad + stroke), ch, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=color + (255,))
        x += a + sp
    del widths
    if outline_only:
        # punch out the interior so only the stroke remains
        inner = Image.new("L", im.size, 0)
        di = ImageDraw.Draw(inner)
        x = pad + stroke
        for ch, a in zip(text, adv):
            di.text((x, pad + stroke), ch, font=f, fill=255)
            x += a + sp
        al = ImageChops.subtract(im.getchannel("A"), inner)
        im.putalpha(al)
    if glow:
        a = im.getchannel("A")
        s = a.resize((im.width // 3, im.height // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(size / 14))
        s = s.resize(im.size, Image.BILINEAR).point(lambda v: min(255, int(v * 2.2)))
        g = Image.new("RGBA", im.size, glow + (0,))
        g.putalpha(s)
        g.alpha_composite(im)
        im = g
    return im


# visual weight balance between the two official logos (PEACH's is much wider)
LOGO_SCALE = {"ganma": 1.0, "peach": 0.62}


@lru_cache(None)
def logo_img(name, height, glow=None):
    """Official artist logo (white) at a given height, with optional coloured glow."""
    src = Image.open(LOGOS / f"{name}_logo_white.png").convert("RGBA")
    h = max(1, int(height * LOGO_SCALE[name]))
    im = src.resize((max(1, int(src.width * h / src.height)), h), Image.LANCZOS)
    pad = int(height * 0.35)
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    out.alpha_composite(im, (pad, pad))
    if glow:
        a = out.getchannel("A")
        sm = a.resize((out.width // 3, out.height // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(height / 16))
        sm = sm.resize(out.size, Image.BILINEAR).point(lambda v: min(255, int(v * 2.4)))
        g = Image.new("RGBA", out.size, glow + (0,))
        g.putalpha(sm)
        g.alpha_composite(out)
        out = g
    return out


@lru_cache(None)
def cross_img(size, color):
    """A bold, glowing × mark (font glyphs are too thin at this size)."""
    pad = size
    im = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = max(3, int(size * 0.2))
    core = tuple(int(c * 0.55 + 255 * 0.45) for c in color)    # light tint of the colour, not plain white
    d.line([(pad, pad), (pad + size, pad + size)], fill=core + (255,), width=w)
    d.line([(pad + size, pad), (pad, pad + size)], fill=core + (255,), width=w)
    a = im.getchannel("A")
    g = a.filter(ImageFilter.GaussianBlur(size * 0.18)).point(lambda v: min(255, int(v * 2.5)))
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(g)
    out.alpha_composite(im)
    return out


@lru_cache(None)
def logo(size):
    """GANMA × PEACH lock-up."""
    a = logo_img("ganma", int(size * 1.15), CYAN)
    x = cross_img(int(size * 0.5), VIOLET)
    b = logo_img("peach", int(size * 1.15), PINK)
    gap = -int(size * 0.62)
    w = a.width + x.width + b.width + gap * 2
    h = max(a.height, x.height, b.height)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(a, (0, (h - a.height) // 2))
    im.alpha_composite(x, (a.width + gap, (h - x.height) // 2 + int(size * 0.04)))
    im.alpha_composite(b, (a.width + x.width + gap * 2, (h - b.height) // 2))
    return im


@lru_cache(None)
def static_layers():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2, H * 0.45
    r = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / W) ** 2)
    grad = np.stack([
        4 + 10 * (yy / H),
        8 + 24 * (yy / H),
        22 + 40 * (yy / H)], -1)
    grad += (np.exp(-r * 4)[..., None] * np.array([10, 40, 80]))
    if VERTICAL:  # tall frame: measure distance relative to each axis so the bottom text isn't crushed
        r = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / H) ** 2) * 0.75
    vign = np.clip(1.25 - r * 1.25, 0.25, 1.0)[..., None]
    rng = np.random.default_rng(3)
    grain = rng.normal(0, 1, (H, W)).astype(np.float32) * 0.8
    # fog texture (smooth noise) twice the width for scrolling
    fog = Image.fromarray((rng.random((18, 64)) * 255).astype(np.uint8)).resize((W * 2, H), Image.BICUBIC)
    fog = np.asarray(fog.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255.0
    scan = (1 - 0.03 * (np.arange(H) % 3 == 0)).astype(np.float32)[:, None, None]
    return grad.astype(np.float32), vign.astype(np.float32), grain, fog, scan


@lru_cache(None)
def polar_small():
    sw, sh = W // 4, H // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    cx, cy = sw / 2, sh * 0.45
    dx, dy = (xx - cx) / sh, (yy - cy) / sh
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    th = np.arctan2(dy, dx)
    return r, th


# ------------------------------------------------------------- background
def tunnel(t, speed, bright, hue_mix):
    """Warp-tunnel rings (quarter res), returns float HxWx3 at full res."""
    r, th = polar_small()
    depth = 0.35 / r + t * speed
    rings = np.abs(((depth * 2.0) % 1.0) - 0.5) * 2         # 0..1 triangle
    rings = np.clip((rings - 0.82) / 0.18, 0, 1) ** 2
    seg = (np.sin(th * 12 + t * 0.6 + depth * 0.5) > 0.2).astype(np.float32)
    panels = np.clip((np.abs(((depth * 0.5) % 1.0) - 0.5) - 0.42) * 12, 0, 1) * seg
    fall = np.clip(r * 1.2, 0, 1) * np.exp(-np.maximum(r - 1.2, 0))
    core = np.exp(-r * 9) * 1.4
    v = (rings * 0.9 + panels * 0.5) * fall
    c1 = np.array(CYAN, np.float32) / 255
    c2 = np.array(PINK, np.float32) / 255
    col = c1 * (1 - hue_mix) + c2 * hue_mix
    img = v[..., None] * col * 255 * bright + core[..., None] * np.array([120, 200, 255]) * bright
    small = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return np.asarray(small.resize((W, H), Image.BILINEAR), np.float32)


def lasers(t, intensity, hue_mix, count=6):
    """Sweeping laser beams from the bottom corners + top centre (half res glow)."""
    if intensity <= 0.01:
        return None
    sw, sh = W // 2, H // 2
    core = FXL(sw, sh)
    d = core.draw
    L = max(sw, sh) * 2.5
    origins = [(-0.02 * sw, sh * 1.02), (sw * 1.02, sh * 1.02), (sw * 0.5, -0.02 * sh)]
    for oi, (ox, oy) in enumerate(origins):
        base = [-50, -130, 90][oi]
        for k in range(count):
            spread = (k - (count - 1) / 2) * 9
            ang = math.radians(base + spread + 22 * math.sin(t * 1.9 + oi * 2.1 + k * 0.35))
            ex, ey = ox + L * math.cos(ang), oy + L * math.sin(ang)
            d.line([(ox, oy), (ex, ey)], fill=255, width=1.4)
    for ox, oy in origins:                               # emitter flares
        d.ellipse([ox - 6, oy - 6, ox + 6, oy + 6], fill=255)
    c_ = core.arr() / 255
    mid = core.blur(4).arr() / 255
    haze = core.blur(28).arr() / 255                     # light scattering in the smoke
    col = np.array(CYAN, np.float32) * (1 - hue_mix) + np.array(PINK, np.float32) * hue_mix
    out = c_[..., None] * (col * 0.3 + 180) + mid[..., None] * (col * 0.9 + 30) * 2.0 + haze[..., None] * col * 3.5
    return np.clip(out * intensity, 0, 255)


def sparks(t, n, intensity):
    if intensity <= 0.01:
        return None
    sw, sh = W // 2, H // 2
    im = FXL(sw, sh)
    d = im.draw
    for i in range(n):
        life = 1.6 + hashf(i, 1) * 1.4
        ph = ((t + hashf(i, 2) * life) % life) / life
        ang = hashf(i, 3) * math.tau
        sp = 0.2 + hashf(i, 4) * 0.9
        dist = (ph ** 1.6) * sp * max(sw, sh) * 0.9
        x = sw / 2 + math.cos(ang) * dist
        y = sh * 0.45 + math.sin(ang) * dist
        s = 1 + ph * 2.5
        tail = 0.08 * dist
        d.line([(x, y), (x - math.cos(ang) * tail, y - math.sin(ang) * tail)], fill=int(255 * (1 - ph)), width=int(s))
    a = im.blur(0.6).arr()[..., None] / 255
    return a * np.array([200, 240, 255], np.float32) * intensity


# ------------------------------------------------------------- composition helpers
def paste_center(canvas: Image.Image, im: Image.Image, cx, cy, scale=1.0, alpha=1.0, fit=False):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if fit:  # never let the visible part exceed ~92% of the frame width
        visible = im.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
        vw = (visible[2] - visible[0]) if visible else im.width
        scale *= min(1.0, 0.92 * W / max(1, vw))
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))),
                       Image.LANCZOS if scale < 1 else Image.BICUBIC, reducing_gap=3.0 if scale < 0.5 else None)
    if alpha < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    blit(canvas, im, x, y)


def blit(canvas, im, x, y):
    """alpha_composite that tolerates images hanging off any edge."""
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(im.width, canvas.width - x), min(im.height, canvas.height - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    canvas.alpha_composite(im, dest=(x + sx0, y + sy0), source=(sx0, sy0, sx1, sy1))


FIT = None        # when a list: artist/halo draws are queued so the group can be fitted to the frame
FIT_MARGIN = 0.08      # breathing room between people and the frame edge


def fit_begin():
    global FIT
    FIT = []


PAIR_EYE, PAIR_FACE = 0.27, 0.062   # NEO: ONE face size + eye line for every GANMA/PEACH shot (solo, pair, countdown)
PAIR_DX = 0.14          # NEO: every two-person shot uses the same face size, eye line AND spacing


def fit_end(canvas, allow_dx=True, margin=FIT_MARGIN, lock=False):
    """Scale/shift the queued group (uniformly, so relative sizes stay equal) until every
    cutout lies completely inside the frame, then draw it. lock=True draws as placed."""
    global FIT
    items, FIT = FIT or [], None
    if lock:
        # draw the pair on its own layer, then fade both out on ONE common line just above the
        # shorter figure's lower edge, so their feet / lower edges always sit at the same height
        bases = [it[4] for it in items if it[0] == "a"]
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0)) if len(bases) >= 2 else canvas
        for it in items:
            if it[0] == "a":
                _, name, color, cx, base, h, kw = it
                place_artist(layer, name, color, cx, base, h, **kw)
            else:
                _, cx, cy, radius, alpha, t = it
                draw_halo(layer, cx, cy, radius, alpha, t)
        if layer is not canvas:
            cut = min(min(bases), H * 0.97) - H * 0.03
            band = H * 0.10
            f = np.clip((cut - np.arange(H, dtype=np.float32)) / band, 0, 1) ** 1.2
            a = np.asarray(layer).copy()
            a[..., 3] = (a[..., 3] * f[:, None]).astype(np.uint8)
            canvas.alpha_composite(Image.fromarray(a, "RGBA"))
        return
    rects = []
    for it in items:
        if it[0] == "a":
            _, name, color, cx, base, h, kw = it
            w = artist(name).width * h / artist(name).height
            rects.append((cx - w / 2, base - h, cx + w / 2, base))
    s = 1.0
    ux = uy = nx = ny = 0.0
    if rects:
        l = min(r[0] for r in rects)
        tp = min(r[1] for r in rects)
        r_ = max(r[2] for r in rects)
        b = max(r[3] for r in rects)
        mx, my = W * margin, H * margin
        s = min(1.0, (W - 2 * mx) / max(1, r_ - l), (H - 2 * my) / max(1, b - tp))
        ux, uy = (l + r_) / 2, (tp + b) / 2
        hw, hh = (r_ - l) / 2 * s, (b - tp) / 2 * s
        nx = clamp(ux, mx + hw, W - mx - hw) if allow_dx else ux
        ny = clamp(uy, my + hh, H - my - hh)
    tx = lambda x: nx + (x - ux) * s
    ty = lambda y: ny + (y - uy) * s
    for it in items:
        if it[0] == "a":
            _, name, color, cx, base, h, kw = it
            place_artist(canvas, name, color, tx(cx), ty(base), h * s, **kw)
        else:
            _, cx, cy, radius, alpha, t = it
            draw_halo(canvas, tx(cx), ty(cy), radius * s, alpha, t)


MONO_TINT = np.array([0.82, 0.95, 1.08], np.float32)     # cold cyan-tinted monochrome
MONO = False      # colour restored at the client's request (set True for the monochrome look)


def mono_amount(t):
    """1 = full monochrome; colour flashes in only right at the drop."""
    if not (NEO and MONO):
        return 0.0
    if t >= tl.DROP[0]:
        return 1.0 - 0.9 * decay(t - tl.DROP[0], 0.45)
    return 1.0


@lru_cache(24)
def artist_mono(name, height):
    im = artist_scaled(name, height)
    a = np.asarray(im, np.float32)
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    lum = np.clip((lum - 128) * 1.35 + 128, 0, 255)                     # punchy contrast
    rgb = np.clip(lum[..., None] * MONO_TINT, 0, 255)
    out = np.concatenate([rgb, a[..., 3:]], -1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def place_artist(canvas, name, color, cx, base_y, height, alpha=1.0, glow=1.0, echo=0.0):
    """Draw a cutout with its feet at base_y, centred at cx."""
    if FIT is not None:
        FIT.append(("a", name, color, cx, base_y, height, dict(alpha=alpha, glow=glow, echo=echo)))
        return
    height = int(height)
    im = artist_scaled(name, height)
    if NEO and mono_amount(CUR_T[0]) > 0.5:
        im = artist_mono(name, height)
    g, pad = artist_glow(name, height, CYAN if (NEO and MONO) else color)
    sw0 = SWAP.get(name)
    if sw0 is not None and sw0[0] == "var":          # same-geometry cyber variant (cyber / wire / holo)
        im = artist_scaled(f"{name}_{sw0[1]}", height)
        if sw0[2] > 0.02:
            im = _glitch_img(im, sw0[2])
        if sw0[1] != "cyber":
            glow *= 0.2
    top = base_y - im.height
    if echo > 0.01:
        # coloured ghost copies offset sideways (motion trail)
        for k, off in enumerate((-1, 1)):
            ghost = Image.new("RGBA", im.size, (PINK if k else CYAN) + (0,))
            ghost.putalpha(im.getchannel("A").point(lambda v: int(v * 0.45 * min(1, echo))))
            paste_center(canvas, ghost, cx + off * echo * height * 0.05, top + im.height / 2)
    sw = SWAP.get(name)
    if sw is not None and sw[0] == "vsplit" and name.split("_")[0] in PIXEL_ALIGNED:
        # left of the line: human / right: android (pixel-aligned images share the canvas)
        an = artist_scaled(f"{name.split('_')[0]}_android_chrome", height)
        if an.size != im.size:
            an = an.resize(im.size, Image.LANCZOS)
        c = int(clamp(sw[1]) * im.width)
        a_h, a_a = np.asarray(im), np.asarray(an)
        comb = a_a.copy()
        comb[:, :c] = a_h[:, :c]
        im = Image.fromarray(comb, "RGBA")
        if glow > 0.01:
            paste_center(canvas, g, cx, top + im.height / 2, alpha=clamp(glow) * alpha)
        paste_center(canvas, im, cx, top + im.height / 2, alpha=alpha)
        if 0 < c < im.width:          # thin glowing seam
            x = cx - im.width / 2 + c
            th = max(2, int(W * 0.0015))
            seam = Image.new("RGBA", (th * 12, im.height), color + (0,))
            sl = Image.new("L", seam.size, 0)
            ImageDraw.Draw(sl).rectangle([th * 5, 0, th * 7, im.height], fill=255)
            sl = sl.filter(ImageFilter.GaussianBlur(th * 1.8))
            sl = Image.fromarray((np.asarray(sl, np.float32) * np.asarray(im.getchannel("A"), np.float32)[:, :1] / 255
                                  * 2.5).clip(0, 255).astype(np.uint8))
            seam.putalpha(sl)
            paste_center(canvas, seam, x, top + im.height / 2, alpha=alpha)
        return
    if sw is not None and sw[0] == "full":
        _draw_android(canvas, name, color, cx, base_y, height, alpha, glow, echo, sw[1],
                      variant=sw[2] if len(sw) > 2 else "chrome")
        return
    if sw is not None and sw[0] in ("scan", "wscan"):   # human (or white energy) below the line, android above
        p = clamp(sw[1])
        cut = int(im.height * p)
        if sw[0] == "wscan":
            im = _whiten(name, height)
        im = _rows(im, cut, below=True)
        g = _rows(g, cut + pad, below=True)
    if NEO and (sw0 is None or sw0[0] != "var"):
        im = with_rim(im, color)
    if glow > 0.01:
        paste_center(canvas, g, cx, top + im.height / 2, alpha=clamp(glow) * alpha)
    paste_center(canvas, im, cx, top + im.height / 2, alpha=alpha)
    if sw is not None and sw[0] in ("scan", "wscan") and 0 < sw[1]:
        ytop = top + im.height * clamp(sw[1])
        _draw_android(canvas, name, color, cx, base_y, height, alpha, glow, 0.0, 0.0, clip_y=ytop)
        if sw[1] < 1:                               # glowing scan beam across the figure
            w_ = int(im.width * 1.5)
            th = max(3, int(H * 0.004))
            beam = Image.new("RGBA", (w_, th * 14), color + (0,))
            bl = Image.new("L", beam.size, 0)
            ImageDraw.Draw(bl).rectangle([0, th * 6, w_, th * 8], fill=255)
            bl = bl.filter(ImageFilter.GaussianBlur(th * 2.2)).point(lambda v: min(255, v * 3))
            beam.putalpha(bl)
            paste_center(canvas, beam, cx, ytop, alpha=alpha)
            core = Image.new("RGBA", (w_, th), (255, 255, 255, 230))
            paste_center(canvas, core, cx, ytop, alpha=alpha)


# ------------------------------------------------------------- android alter egos
# Same eye-line / face size / head position as the human cutout they replace.
ANDROID = {"ganma": "ganma_android_chrome", "peach": "peach_android_chrome"}
# Landmarks (left eye, right eye, mouth) in source pixels: human cutout vs android cutout.
# The android is drawn with the least-squares similarity transform (scale + rotation + shift)
# that lands its eyes and mouth exactly on the human's (residual < 2.5 px at source scale).
LMK = {"ganma": (((225.5, 182.3), (296.5, 168.0), (276.0, 227.0)),
                 ((402.5, 306.6), (497.9, 273.1), (479.9, 386.6))),
       "peach": (((793.3, 366.1), (927.3, 472.0), (754.3, 594.9)),
                 ((461.9, 220.5), (533.2, 278.7), (438.1, 347.3)))}


@lru_cache(None)
def _a_xform(key):
    h, a = (np.array(v, np.float64) for v in LMK[key])
    hc, ac = h.mean(0), a.mean(0)
    zh = (h - hc) @ np.array([1, 1j])
    za = (a - ac) @ np.array([1, 1j])
    c = (np.conj(za) @ zh) / (np.conj(za) @ za)
    return abs(c), math.degrees(np.angle(c)), hc, ac


@lru_cache(24)
def _a_img(an, ah, color, ang):
    im = artist_scaled(an, ah)
    g, pad = artist_glow(an, ah, color)
    if abs(ang) > 0.05:          # PIL rotates counter-clockwise; our angle is clockwise (y down)
        im = im.rotate(-ang, resample=Image.BICUBIC, expand=True)
        g = g.rotate(-ang, resample=Image.BICUBIC, expand=True)
    return im, g


PIXEL_ALIGNED = {"ganma", "peach", "duo2", "duo3"}   # android image registered pixel-for-pixel to the human cutout (2x canvas)
SWAP = {}          # name -> ("full", glitch 0..1) | ("scan", progress 0..1); set per frame


@lru_cache(24)
def _whiten(name, height):
    """White-hot energy version of a cutout (the merged light before the androids emerge)."""
    a = np.asarray(artist_scaled(name, height), np.float32)
    lum = (a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)) / 255
    rgb = 205 + 50 * lum[..., None] * np.array([0.9, 0.97, 1.0])
    return Image.fromarray(np.dstack([rgb, a[..., 3]]).astype(np.uint8), "RGBA")


def _rows(im, cut, below):
    """Keep only the rows at/after `cut` (below=True) or before it."""
    a = np.asarray(im).copy()
    cut = int(clamp(cut, 0, a.shape[0]))
    if below:
        a[:cut, :, 3] = 0
    else:
        a[cut:, :, 3] = 0
    return Image.fromarray(a, "RGBA")


def _glitch_img(im, gl):
    """Digital glitch: horizontal bands torn sideways + RGB split."""
    seed = int(CUR_T[0] * 60)
    a = np.asarray(im).copy()
    hh = a.shape[0]
    for i in range(int(4 + 8 * gl)):
        y0 = int(hashf(seed, i, 11) * hh)
        bh = int(hh * (0.01 + 0.06 * hashf(seed, i, 12)))
        dx = int((hashf(seed, i, 13) - 0.5) * im.width * 0.35 * gl)
        a[y0:y0 + bh] = np.roll(a[y0:y0 + bh], dx, axis=1)
    sh = int(im.width * 0.025 * gl)
    if sh:
        a[..., 0] = np.roll(a[..., 0], sh, axis=1)
        a[..., 2] = np.roll(a[..., 2], -sh, axis=1)
    return Image.fromarray(a, "RGBA")


def cyber_on(name, dt):
    """Switch a press cutout to its cyborg variant, dt seconds after the switch (wire flash first)."""
    if NEO and CUR_T[0] >= tl.DROP[0] and name in ("ganma_alt", "peach_alt", "duo1"):
        # the new costume set: android look by default, a brief human flashback on the switch
        if not (0 <= dt < 0.08):
            SWAP[name] = ("var", "cyber", 0.0)
        return
    if NEO and name in ("duo2", "duo3") and CUR_T[0] >= tl.DROP[0]:
        # the duo has real android versions: android by default, a human flashback right on the switch
        if not (0 <= dt < 0.08):
            SWAP[name] = ("full", decay(max(dt, 0) - 0.08, 0.06) if dt >= 0 else 0.0, "chrome")
        return
    if NEO and dt >= 0:
        SWAP[name] = ("var", "wire" if dt < 0.06 else "cyber", decay(dt, 0.07))


def _draw_android(canvas, name, color, cx, base_y, height, alpha, glow, echo, gl, clip_y=None, variant="chrome"):
    key = name.split("_")[0]
    an = f"{key}_android_{variant}"
    if key in PIXEL_ALIGNED and name == key:      # generated on the human photo's own canvas: exact overlay
        im = artist_scaled(an, int(height))
        g, pad = artist_glow(an, int(height), color)
        if variant != "chrome":
            glow *= 0.2
        if clip_y is not None:
            im = _rows(im, int(clip_y - (base_y - im.height)), below=False)
            g = _rows(g, int(clip_y - (base_y - im.height)) + pad, below=False)
        if glow > 0.01:
            paste_center(canvas, g, cx, base_y - im.height / 2, alpha=clamp(glow) * alpha)
        if variant == "chrome":
            im = with_rim(im, color)
        if gl > 0.02:
            im = _glitch_img(im, gl)
        paste_center(canvas, im, cx, base_y - im.height / 2, alpha=alpha)
        return
    if variant != "chrome":
        glow *= 0.2              # see-through variants: a solid rim glow would read as a blob
    sc, ang, hc, ac = _a_xform(key)
    k = height / artist(name).height                       # human source px -> canvas px
    left, top = cx - artist(name).width * k / 2, base_y - height
    ah = int(round(artist(an).height * k * sc))
    im0 = artist_scaled(an, ah)
    f = im0.height / artist(an).height
    v = complex(ac[0] * f - im0.width / 2, ac[1] * f - im0.height / 2)   # centroid offset from image centre
    v *= complex(math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    tx, ty = left + hc[0] * k, top + hc[1] * k                           # where the centroid must land
    acx, ccy = tx - v.real, ty - v.imag
    im, g = _a_img(an, ah, color, round(ang, 2))
    if clip_y is not None:
        y_img = clip_y - (ccy - im.height / 2)
        im = _rows(im, int(y_img), below=False)
        g = _rows(g, int(y_img + (g.height - im.height) / 2), below=False)
    ah = im.height
    if echo > 0.01:
        for k, off in enumerate((-1, 1)):
            ghost = Image.new("RGBA", im.size, (PINK if k else CYAN) + (0,))
            ghost.putalpha(im.getchannel("A").point(lambda v: int(v * 0.45 * min(1, echo))))
            paste_center(canvas, ghost, acx + off * echo * ah * 0.05, ccy)
    if glow > 0.01:
        paste_center(canvas, g, acx, ccy, alpha=clamp(glow) * alpha)
    if gl > 0.02:
        im = _glitch_img(im, gl)
    paste_center(canvas, im, acx, ccy, alpha=alpha)


_RIM = {}


def with_rim(im, color, strength=0.55):
    """Neon rim light: a thin band of the scene colour just inside the silhouette, brighter on the
    top / outer edges - makes the cutout look lit by the city instead of pasted on."""
    key = (id(im), im.size, color)
    hit = _RIM.get(key)
    if hit is not None and hit[0] is im:       # the source is kept alive, so its id cannot be reused
        return hit[1]
    a = im.getchannel("A")
    k = 4
    sm = a.resize((max(1, im.width // k), max(1, im.height // k)), Image.BILINEAR)
    er = sm.filter(ImageFilter.MinFilter(5))
    band = np.clip(np.asarray(sm, np.float32) - np.asarray(er, np.float32), 0, 255)
    band = np.asarray(Image.fromarray(band.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    yy = np.linspace(1.0, 0.45, band.shape[0])[:, None]                 # light comes from above
    band = Image.fromarray(np.clip(band * yy * 1.6, 0, 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)
    band = np.minimum(np.asarray(band, np.float32), np.asarray(a, np.float32)) * strength
    rim = Image.new("RGBA", im.size, tuple(int(c * 0.6 + 100) for c in color) + (0,))
    rim.putalpha(Image.fromarray(band.astype(np.uint8)))
    out = im.copy()
    out.alpha_composite(rim)
    if len(_RIM) > 64:
        _RIM.clear()
    _RIM[key] = (im, out)
    return out


def chroma(arr, px):
    px = int(px)
    if px <= 0:
        return arr
    out = arr.copy()
    out[..., 0] = np.roll(arr[..., 0], px, axis=1)
    out[..., 2] = np.roll(arr[..., 2], -px, axis=1)
    return out


def glitch(arr, t, amount):
    if amount <= 0.02:
        return arr
    out = arr.copy()
    seed = int(t * 30)
    nb = int(3 + amount * 10)
    for i in range(nb):
        y0 = int(hashf(seed, i, 1) * H)
        hh = int(4 + hashf(seed, i, 2) * H * 0.07 * amount)
        dx = int((hashf(seed, i, 3) - 0.5) * W * 0.18 * amount)
        out[y0:y0 + hh] = np.roll(arr[y0:y0 + hh], dx, axis=1)
        if hashf(seed, i, 4) > 0.6:
            out[y0:y0 + hh, :, 1] *= 0.3  # colour dropout band
    return out


def zoom_shake(img: Image.Image, z, sx, sy, rot=0.0):
    if abs(z - 1) < 1e-3 and abs(sx) < 0.5 and abs(sy) < 0.5 and abs(rot) < 1e-3:
        return img
    if abs(rot) > 1e-3:
        img = img.rotate(rot, resample=Image.BICUBIC, center=(W / 2 + sx, H / 2 + sy))
    cw, ch = W / z, H / z
    x0 = (W - cw) / 2 + sx
    y0 = (H - ch) / 2 + sy
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)


# ------------------------------------------------------------- two-shot helpers
PANEL_SRC = {  # framed photos (original backgrounds) used for the photo wall / side panels
    "duo1": "presskit/duo1.jpg", "duo2": "presskit/duo2.jpg", "duo3": "presskit/duo3.jpg",
    "ganma_alt": "presskit/ganma_alt.jpg", "peach_alt": "presskit/peach_alt.jpg",
    "flyer": "poster_club19_20261113.jpg",
}
PANEL_CROP = {"flyer": (0, 120, 1080, 860)}   # flyer without its typography


# Eye line and chin of each solo cutout, as % of the cutout height (measured by hand on a grid).
# Solo shots are sized by eye-to-chin distance so GANMA and PEACH read at the same scale even
# though the press photos are framed differently (knees-up vs thigh-up).
FACE = {"ganma": (20.5, 28.5), "ganma_alt": (12.0, 19.5), "peach": (17.69, 26.27), "peach_alt": (11.75, 20.5),
        "peach_ex": (14.3, 22.5)}
FACE_X = {"ganma": 0.42, "ganma_alt": 0.65, "peach": 0.45, "peach_alt": 0.55, "peach_ex": 0.52}   # head centre, fraction of width
FACE_SCALE = {"ganma": 1.0, "peach": 0.97}   # slight natural head-size difference
# per-photo visual correction on top of the measurement (head tilt / hair volume skew eye-to-chin)
FACE_ADJ = {"ganma": 1.0, "ganma_alt": 0.80, "peach": 1.10, "peach_alt": 1.10, "peach_ex": 1.10}


def place_face(canvas, name, color, cx, eye_y, face_px, halo=0.0, t=0.0, **kw):
    """Draw a solo cutout so its eye line sits at eye_y and eye-to-chin spans face_px."""
    eye, chin = FACE[name]
    face_px *= FACE_SCALE[name.split("_")[0]] * FACE_ADJ[name]
    h = face_px / ((chin - eye) / 100)
    top = eye_y - eye / 100 * h
    # halo just behind and above the head (only with --sacred)
    w = artist(name).width * h / artist(name).height
    big = name.startswith("ganma")          # hood / cap: the halo has to clear a bigger silhouette
    draw_halo(canvas, cx + (FACE_X[name] - 0.5) * w, eye_y - face_px * (1.15 if big else 0.75),
              face_px * (2.5 if big else 1.7),
              halo * kw.get("alpha", 1.0), t)
    place_artist(canvas, name, color, cx, top + h, h, **kw)


def fit_h(name, max_w, max_h):
    """Height at which cutout `name` fits inside max_w x max_h."""
    im = artist(name)
    return min(max_h, max_w * im.height / im.width)


@lru_cache(None)
def photo_panel(key, height, color, angle=0.0):
    if NEO:
        angle, color = 0.0, (200, 230, 255)
    src = Image.open(ROOT / "assets/source" / PANEL_SRC[key]).convert("RGB")
    if NEO and MONO:
        g_ = np.asarray(src.convert("L"), np.float32)
        g_ = np.clip((g_ - 128) * 1.35 + 128, 0, 255)
        src = Image.fromarray(np.clip(g_[..., None] * MONO_TINT, 0, 255).astype(np.uint8))
    if key in PANEL_CROP:
        src = src.crop(PANEL_CROP[key])
    h = int(height)
    w = int(src.width * h / src.height)
    ph = src.resize((w, h), Image.LANCZOS).convert("RGBA")
    b = max(3, int(h * 0.012))
    pad = int(h * 0.12)
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    # neon border glow
    frame_l = Image.new("L", out.size, 0)
    ImageDraw.Draw(frame_l).rectangle([pad - b, pad - b, pad + w + b, pad + h + b], outline=255, width=b * 2)
    glow = frame_l.filter(ImageFilter.GaussianBlur(h * 0.03)).point(lambda v: min(255, int(v * 3)))
    g = Image.new("RGBA", out.size, color + (0,))
    g.putalpha(glow)
    out.alpha_composite(g)
    out.alpha_composite(ph, (pad, pad))
    wl = Image.new("RGBA", out.size, (255, 255, 255, 0))
    wl.putalpha(frame_l)
    out.alpha_composite(wl)
    if abs(angle) > 0.01:
        out = out.rotate(angle, resample=Image.BICUBIC, expand=True)
    return out


SIDE_EYE, SIDE_FACE, SIDE_CUT = 0.28, 0.055, (0.66, 0.80)    # eye line, eye-to-chin, fade band (x H)


@lru_cache(24)
def _side_img(name, variant, h):
    """Variant cutout scaled so its face matches SIDE_FACE, cropped head-to-thigh with a soft fade."""
    eye = FACE[name][0]
    im = np.asarray(artist_scaled(f"{name}_{variant}", h)).copy()
    top = H * SIDE_EYE - eye / 100 * h
    y = top + np.arange(im.shape[0])
    f = 1 - np.clip((y - H * SIDE_CUT[0]) / (H * (SIDE_CUT[1] - SIDE_CUT[0])), 0, 1)
    im[..., 3] = (im[..., 3] * f[:, None]).astype(np.uint8)
    return Image.fromarray(im, "RGBA")


def side_holo(canvas, name, variant, face_x, gl):
    """Flanking hologram: both sides share eye line, face size and visible range (head to thigh)."""
    eye, chin = FACE[name]
    h = int(H * SIDE_FACE * FACE_SCALE[name.split("_")[0]] * FACE_ADJ[name] / ((chin - eye) / 100))
    im = _side_img(name, variant, h)
    if gl > 0.02:
        im = _glitch_img(im, gl)
    w = im.width
    cxi = face_x - (FACE_X[name] - 0.5) * w
    top = H * SIDE_EYE - eye / 100 * h
    paste_center(canvas, im, cxi, top + h / 2)


# ------------------------------------------------------------- holograms after the sync
# Order: (1) the merged pair beams its energy into the sky -> giant holograms build there,
# (2) next bar they flip human <-> android on the beat, (3) rapid cuts: left / right flash in turn,
# (4) hero bar: floor projectors fire GANMA then PEACH, (5) last hero bar: clones + colour swap per beat,
# (6) outro: the holograms shatter into triangles and only the humans remain.
HOLO_GAMMA = {"ganma_alt_human": 0.45}
HOLO_TINT = {"ganma": CYAN, "peach": PINK}
SKY_HOLO = (("ganma", 0.10, CYAN), ("peach", 0.90, PINK))


def _sky_on():
    return tl.DROP[0] + 0.5


HOLO_SRC = {"ganma_android": "ganma_android_chrome", "peach_android": "peach_android_chrome",
            "ganma_alt": "ganma_alt_cyber", "peach_alt": "peach_alt_cyber"}


@lru_cache(12)
def _holo_layer(name, h):
    """Clean hologram from the sharp photo: tinted, translucent (brightness carries the opacity),
    fine scanlines and a soft halo. Returns premultiplied float RGB, alpha and a 0..1 outline map."""
    src = name[:-6] if name.endswith("_human") else HOLO_SRC.get(name, name)
    im = Image.open(ROOT / "assets/cutouts" / f"{src}.png").convert("RGBA")
    im = im.resize((max(1, int(im.width * h / im.height)), int(h)), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    A = a[..., 3] / 255
    lum = (a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)) / 255
    lo_, hi_ = np.percentile(lum[A > 0.5], (4, 97)) if (A > 0.5).any() else (0.0, 1.0)
    lum = np.clip((lum - lo_) / max(1e-3, hi_ - lo_), 0, 1)          # same contrast for every source photo
    lum = lum ** HOLO_GAMMA.get(name, 1.0)                              # lift dark clothing so it still projects
    tint = np.asarray(HOLO_TINT[name.split("_")[0]], np.float32)
    rgb = tint * (0.35 + 0.9 * lum[..., None]) + a[..., :3] * 0.15 + 40 * lum[..., None] ** 2
    al = A * (0.30 + 0.55 * lum)                                     # see-through, brighter parts denser
    sl = np.where(np.arange(a.shape[0]) % 3 == 0, 0.7, 1.0).astype(np.float32)[:, None]   # fine scanlines
    al = al * sl
    halo = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(h / 60)), np.float32) / 255
    Ab = Image.fromarray((A > 0.35).astype(np.uint8) * 255)
    k = max(3, int(h / 300)) | 1
    edge = np.asarray(ImageChops.subtract(Ab, Ab.filter(ImageFilter.MinFilter(k))).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    pre = rgb * al[..., None] + tint * (halo * (1 - A) * 0.25)[..., None]
    return np.clip(pre, 0, 255).astype(np.float32), al, edge.astype(np.float32)


def holo_blit(arr, name, h, x0, y0, k, rows=None, dark=0.0, edge_col=None, split=0.0):
    """Screen-blend hologram `name` (height h) into arr (float HxWx3) at (x0, y0) with strength k.
    dark dims what is behind so it reads on a bright plate; edge_col adds a neon outline; split = beat RGB split (px)."""
    rgb, al, edge = _holo_layer(name, h)
    hh, ww = rgb.shape[:2]
    ix, iy = int(x0), int(y0)
    X0, Y0, X1, Y1 = max(0, ix), max(0, iy), min(W, ix + ww), min(H, iy + hh)
    if X1 <= X0 or Y1 <= Y0 or k <= 0.003:
        return
    sy, sx = slice(Y0 - iy, Y1 - iy), slice(X0 - ix, X1 - ix)
    src = rgb[sy, sx] * k
    if split >= 1:
        s = int(split)
        src = src.copy()
        src[..., 0] = np.roll(src[..., 0], s, 1); src[..., 2] = np.roll(src[..., 2], -s, 1)
    if edge_col is not None:
        src = src + edge[sy, sx, None] * np.asarray(edge_col, np.float32) * (1.5 * min(1.0, k))
    r_ = None
    if rows is not None:
        r_ = rows[sy, None, None]
        src = src * r_
    dst = arr[Y0:Y1, X0:X1]
    if dark > 0:
        m = al[sy, sx] * min(1.0, k)
        if r_ is not None:
            m = m * np.clip(r_[..., 0], 0, 1)
        dst = dst * (1 - dark * m[..., None])
    src = np.minimum(src * 1.25, 255)
    arr[Y0:Y1, X0:X1] = 255 - (255 - dst) * (255 - src) / 255


def sky_holo_alpha(t):
    """Distant holograms: only at the awakening and the flip bar that follows, then they hand over."""
    on = _sky_on()
    if t < on:
        return 0.0
    if t < tl.T(9):
        return 0.85 * ease_out((t - on) / 0.4, 3)
    end = tl.T(9) + 3 * tl.BEAT
    if t < end:
        return 0.85
    return 0.85 * max(0.0, 1 - (t - end) / tl.BEAT)


@lru_cache(4)
def _shards(name, h):
    """Triangle shards sampled from the hologram silhouette: position, velocity, size, spin."""
    _, al, _ = _holo_layer(name, h)
    st = max(6, int(h / 110))
    ys, xs = np.nonzero(al[::st, ::st] > 0.2)
    rng = np.random.default_rng(len(name) * 7 + h)
    pick = rng.choice(len(xs), min(900, len(xs)), replace=False)
    p = np.stack([xs[pick] * st, ys[pick] * st], 1).astype(np.float32)
    c = p.mean(0)
    d = p - c
    v = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-3) * rng.uniform(0.15, 0.6, (len(p), 1)) * h
    v[:, 1] -= rng.uniform(0.05, 0.35, len(p)) * h                 # light rises as it breaks
    return p, v, rng.uniform(0.004, 0.011, len(p)) * h, rng.uniform(-6, 6, len(p)), rng.uniform(0, 6.28, len(p))


def _shatter(arr, name, h, x0, y0, col, u):
    """Hologram breaking into neon triangles that fly out and fade (u: 0..1)."""
    if not 0 <= u < 1:
        return
    p, v, s, w, a0 = _shards(name, h)
    q = ease_out(u, 2)
    pos = p + v * q + np.array([x0, y0], np.float32)
    lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    fade = int(255 * (1 - u) ** 1.4)
    ang = a0 + w * u
    sz = s * (1 - 0.5 * u)
    for (px_, py_), r, an in zip(pos, sz, ang):
        if -20 < px_ < W + 20 and -20 < py_ < H + 20:
            d.polygon([(px_ + r * math.cos(an + j * 2.094), py_ + r * math.sin(an + j * 2.094)) for j in range(3)], fill=fade)
    m = np.asarray(lay, np.float32)
    g = np.asarray(lay.filter(ImageFilter.GaussianBlur(H / 220)), np.float32)
    add = fxlib.colorize(m * 0.9 + g * 1.6, col)
    arr += add


def _uplink(arr, t):
    """(1) Two beams of light shoot from the merged pair up into the sky where the holograms will appear."""
    t0 = tl.DROP[0] + 0.18
    lt = t - t0
    if not 0 <= lt < 0.9:
        return
    reach = ease_out(lt / 0.32, 3)
    fade = 1 - ease_in(clamp((lt - 0.45) / 0.45), 2)
    lay_c = Image.new("L", (W, H), 0); lay_p = Image.new("L", (W, H), 0)
    for (nm, fx, col), lay, sgn in zip(SKY_HOLO, (lay_c, lay_p), (-1, 1)):
        d = ImageDraw.Draw(lay)
        x1, y1 = W / 2 + sgn * W * PAIR_DX, H * 0.36            # from the pair
        x2, y2 = W * fx, H * (SKY_FOOT - SKY_H * 0.86)            # to the distant hologram's head
        xe, ye = x1 + (x2 - x1) * reach, y1 + (y2 - y1) * reach
        for wdt, val in ((H * 0.028, 70), (H * 0.010, 200), (H * 0.004, 255)):
            d.line([(x1, y1), (xe, ye)], fill=int(val * fade), width=max(1, int(wdt)))
        r = H * 0.02 * (1 + 2 * decay(lt - 0.32, 0.12)) if reach > 0.98 else H * 0.012
        d.ellipse([xe - r, ye - r, xe + r, ye + r], fill=int(255 * fade))
    for lay, col in ((lay_c, CYAN), (lay_p, PINK)):
        m = np.asarray(lay, np.float32)
        g = np.asarray(lay.filter(ImageFilter.GaussianBlur(H / 60)), np.float32)
        arr += fxlib.colorize(m * 0.8 + g * 1.4, col)


def _tri_platform(d, cx, fy, r, ang, col, alpha, width):
    """Flat triangle platform on the floor (perspective-squashed), drawn as a closed neon outline."""
    pts = [(cx + r * math.cos(math.radians(a + ang)), fy + r * 0.18 * math.sin(math.radians(a + ang))) for a in (-90, 30, 150)]
    d.line(pts + [pts[0]], fill=col + (int(alpha),), width=width, joint="curve")
    return pts


@lru_cache(None)
def _particles(seed):
    rng = np.random.default_rng(seed)
    return rng.uniform(-0.5, 0.5, 70), rng.uniform(0, 1, 70), rng.uniform(0.35, 1.0, 70), rng.uniform(0.5, 1.6, 70)


# ------------------------------------------------------------- hologram stage (after the sync)
# Two triangle floor projectors left and right. One size, one eye line, one floor line for every
# hologram (face-matched like the pair shots). At the sync light runs along the floor from the two
# to the projectors, they boot and the androids build. The projectors stay; only what they show
# changes, with a rising light curtain. Hidden during the rapid cuts. Outro: shatter into triangles.
STAGE_X = (0.13, 0.87)
STAGE_EYE, STAGE_FACE, STAGE_FLOOR = 0.30, 0.040, 0.78
STAGE_ON = 0.18                      # after the drop: floor light starts
STAGE_SEGS = None


def _stage_key(name):
    base = name.split("_")[0]
    return (base + "_alt") if "_alt" in name else base


STAGE_TOP = 0.21          # every hologram: head top at this line, lower edge on the platform


@lru_cache(16)
def _fig_box(name):
    """Visible figure box of a hologram source at a reference height: top, bottom (fractions of the
    image height) and the x centre of head+torso (fraction of the width)."""
    ref = 1000
    al = _holo_layer(name, ref)[1]
    m = al > 0.08
    rows = np.nonzero(m.any(1))[0]
    top, bot = rows[0] / ref, (rows[-1] + 1) / ref
    upper = m[rows[0]:rows[0] + int((rows[-1] - rows[0]) * 0.45)]
    xs = np.nonzero(upper)[1]
    return top, bot, (xs.mean() / m.shape[1]) if len(xs) else 0.5


def _stage_geom(name, side_x):
    """Height and top-left of the hologram: the same visible height for every figure (head top on
    STAGE_TOP, lower edge on the platform) and its head/torso centred on the platform."""
    top, bot, cxf = _fig_box(name)
    h = int(H * (STAGE_FLOOR - STAGE_TOP) / max(0.05, bot - top))
    w = _holo_layer(name, h)[0].shape[1]
    x0 = W * side_x - cxf * w
    y0 = H * STAGE_FLOOR - bot * h
    return h, x0, y0


@lru_cache(16)
def _holo_bottom(name, h):
    """Lowest row of the figure (photos are cropped at different heights)."""
    al = _holo_layer(name, h)[1]
    rows = np.nonzero(al.max(1) > 0.08)[0]
    return int(rows[-1]) if len(rows) else h


def _stage_fade(name, h):
    """Every hologram dissolves over the lowest 25% of its figure into the light column."""
    b = _holo_bottom(name, h)
    i = np.arange(h, dtype=np.float32)
    return np.clip((b - i) / (0.25 * b), 0, 1) ** 1.3


def _stage_content(t, k):
    """What projector k shows at time t (None = stage hidden)."""
    base = ("ganma", "peach")[k]
    if t < tl.T(9):
        return f"{base}_android"
    if t < tl.T(10):                                  # flip human <-> android on the beat, opposite phase
        kb = int((t - tl.T(9)) / tl.BEAT)
        return f"{base}_human" if (kb + k) % 2 else f"{base}_android"
    if t < tl.T(12):
        return None
    # hero bars: every 2 beats the projection flips android <-> human (the film's crossing theme)
    human = (int((t - tl.T(12)) / tl.BEAT) + k) % 2 == 1          # every beat, left/right in opposite phase
    if human:      # GANMA's human side: the black/white rider-jacket look (same pose as his bar-13 android)
        return "ganma_alt_human" if base == "ganma" else f"{base}_human"
    if t < tl.T(13):
        return f"{base}_android"
    return "peach_ex" if base == "peach" else f"{base}_alt"        # PEACH's second look: holographic DJ bodysuit


def _stage_switch(t):
    """Time of the last content change (for the light curtain), or None."""
    cands = [tl.T(12) + tl.BEAT * j for j in range(1, 8)]           # flips every beat
    past = [c for c in cands if c <= t]
    return max(past) if past else None


def _floor_run(arr, t):
    """At the sync: light races along the floor from the two to the projectors."""
    lt = t - tl.T(12)
    if not 0 <= lt < 0.6:
        return
    reach = ease_out(lt / 0.09, 3)                   # centre -> both platforms in ~2 frames
    fade = 1 - ease_in(clamp((lt - 0.25) / 0.35), 2)
    fy = H * STAGE_FLOOR
    for sgn, fx, col in ((-1, STAGE_X[0], CYAN), (1, STAGE_X[1], PINK)):
        lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
        x1 = W / 2 + sgn * W * 0.06
        xe = x1 + (W * fx - x1) * reach
        for wdt, val in ((H * 0.020, 60), (H * 0.006, 200), (H * 0.0025, 255)):
            d.line([(x1, fy), (xe, fy)], fill=int(val * fade), width=max(1, int(wdt)))
        r = H * 0.012
        d.ellipse([xe - r * 2, fy - r * 0.5, xe + r * 2, fy + r * 0.5], fill=int(255 * fade))
        m = np.asarray(lay, np.float32)
        g = np.asarray(lay.filter(ImageFilter.GaussianBlur(H / 70)), np.float32)
        arr += fxlib.colorize(m * 0.8 + g * 1.4, col)


def _stage_platform(t, kick, strength, lasers, col, col2, cx, lt, beam_top, beam_k):
    """Triangle platform (+ light column, rising triangle rings, optional laser fan) as an RGBA layer."""
    fy = H * STAGE_FLOOR
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    disc = ease_out(lt / 0.15, 3)
    pump = 1 + 0.5 * kick
    if beam_k > 0:
        top = fy - (fy - beam_top) * beam_k
        cone = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cone).polygon([(cx - W * 0.026, fy), (cx + W * 0.026, fy), (cx + W * 0.085, top), (cx - W * 0.085, top)],
                                     fill=255)
        cone = cone.filter(ImageFilter.GaussianBlur(H / 36))
        gy = np.clip((np.arange(H, dtype=np.float32) - top) / max(1.0, fy - top), 0, 1) ** 1.6    # brightest at the platform
        cone = Image.fromarray((np.asarray(cone, np.float32) * (0.30 + 0.70 * gy)[:, None] * min(1.0, strength * pump)).astype(np.uint8))
        c = Image.new("RGBA", (W, H), col + (0,)); c.putalpha(cone); lay.alpha_composite(c)
        for j in range(3):
            u = ((t * 0.55 + j / 3) % 1.0)
            yy = fy - (fy - top) * u; rr = W * (0.026 + 0.06 * u)
            _tri_platform(d, cx, yy, rr, t * 50 + j * 40, col, 130 * (1 - u) * strength, 2)
    if lasers:
        sweep = math.sin(t * 2.6) * 14
        for j in range(6):
            ang = math.radians(-90 + sweep + (j - 2.5) * 9)
            L_ = H * 0.95
            d.line([(cx, fy), (cx + L_ * math.cos(ang), fy + L_ * math.sin(ang))],
                   fill=(col if j % 2 else col2) + (int(min(255, 190 * strength * pump)),), width=max(2, H // 360))
    r = W * 0.075 * disc
    if r > 1:
        spin = t * 25                                                 # slow idle rotation
        _tri_platform(d, cx, fy, r, spin, col, min(255, 255 * strength * pump), max(2, H // 200))
        _tri_platform(d, cx, fy, r * 0.62, spin, col2, 200 * strength, max(1, H // 360))
    return lay


def sky_holo(canvas, t, kick):
    """Hologram stage, drawn behind the people (name kept for the call site)."""
    t_on = tl.T(12)                                   # the stage boots with the hero bars (androids own bars 8-9)
    if t < t_on or t >= tl.OUTRO[0] + 1.3:
        return canvas
    arr = np.asarray(canvas.convert("RGB"), np.float32).copy()
    _floor_run(arr, t)
    fy = H * STAGE_FLOOR
    if t >= tl.OUTRO[0]:                              # shatter into triangles, platforms fade out
        u = (t - tl.OUTRO[0]) / 1.2
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        for k, (fx, col) in enumerate(zip(STAGE_X, (CYAN, PINK))):
            out.alpha_composite(_stage_platform(t, 0, max(0.0, 1 - u * 2), False, col, PINK if col == CYAN else CYAN,
                                                W * fx, 1.0, fy, 0.0))
        arr = np.asarray(out.convert("RGB"), np.float32).copy()
        for k, (fx, col) in enumerate(zip(STAGE_X, (CYAN, PINK))):
            nm = ("ganma_alt", "peach_ex")[k]
            h, x0, y0 = _stage_geom(nm, fx)
            _shatter(arr, nm, h, x0, y0, col, u)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    seg0 = t_on + 0.08                                # boot time: right after the floor light arrives
    lt = t - seg0
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    hero = t >= tl.T(12)
    climax = t >= tl.T(13)
    kb = int((t - (tl.T(13) if climax else seg0)) / tl.BEAT)
    geo = []
    for k, (fx, col0) in enumerate(zip(STAGE_X, (CYAN, PINK))):
        col = ((CYAN, PINK)[(kb + k) % 2]) if climax else col0          # climax: colours swap per beat
        col2 = PINK if col == CYAN else CYAN
        nm = _stage_content(t, k)
        h, x0, y0 = _stage_geom(nm, fx)
        lt_k = lt                                       # both projectors fire together on the downbeat (mirror)
        if lt_k < 0:
            continue
        beam = ease_out((lt_k - 0.05) / 0.2, 3)
        out.alpha_composite(_stage_platform(t, kick, 1.0, hero, col, col2, W * fx, lt_k, y0 - H * 0.03, beam))
        bf = decay(lt_k, 0.10) if lt_k >= 0 else 0.0     # boot flash: a light pillar shoots up on the downbeat
        if bf > 0.02:
            pil = Image.new("L", (W, H), 0)
            ImageDraw.Draw(pil).rectangle([W * fx - W * 0.012, 0, W * fx + W * 0.012, H * STAGE_FLOOR], fill=255)
            pil = pil.filter(ImageFilter.GaussianBlur(W * 0.012))
            pa = np.asarray(pil, np.float32) * bf * np.clip(np.arange(H, dtype=np.float32) / (H * STAGE_FLOOR), 0, 1)[:, None] ** 0.7
            pc = Image.new("RGBA", (W, H), tuple(int(c * 0.6 + 100) for c in col) + (0,)); pc.putalpha(Image.fromarray(np.clip(pa, 0, 255).astype(np.uint8)))
            out.alpha_composite(pc)
        geo.append((k, nm, h, x0, y0, col, lt_k))
    arr = np.asarray(out.convert("RGB"), np.float32).copy()
    sw_t = _stage_switch(t)
    for k, nm, h, x0, y0, col, lt_k in geo:
        yy = (y0 + np.arange(h, dtype=np.float32)) / H                 # frame-relative rows
        rows = _stage_fade(nm, h)                                       # dissolve into the light column
        build = ease_out((lt_k - 0.15) / 0.3, 2)
        edge = STAGE_FLOOR - build * (STAGE_FLOOR - y0 / H + 0.03)      # build from the floor up
        if build < 1:
            rows = rows * np.clip((yy - edge) / 0.03, 0, 1) + 1.6 * np.exp(-((yy - edge) / 0.006) ** 2)
            holo_blit(arr, nm, h, x0, y0, 1.0 + 0.2 * kick, rows.astype(np.float32), 0.35, col, 0.0)
            continue
        old = None
        if sw_t is not None and 0 <= t - sw_t < 0.08 and t - sw_t < lt_k:   # light curtain: new below, old above
            q = ease_out((t - sw_t) / 0.08, 2)
            ce = STAGE_FLOOR - q * (STAGE_FLOOR - y0 / H + 0.03)
            old = _stage_content(sw_t - 1e-3, k)
            line = 1.8 * np.exp(-((yy - ce) / 0.006) ** 2)
            new_rows = rows * np.clip((yy - ce) / 0.02, 0, 1) + line
            holo_blit(arr, nm, h, x0, y0, 1.0 + 0.2 * kick, new_rows.astype(np.float32), 0.35, col, 0.0)
            if old:
                ho, xo, yo = _stage_geom(old, STAGE_X[k])
                yyo = (yo + np.arange(ho, dtype=np.float32)) / H
                ro = _stage_fade(old, ho) * np.clip((ce - yyo) / 0.02, 0, 1)
                holo_blit(arr, old, ho, xo, yo, 1.0, ro.astype(np.float32), 0.35, col, 0.0)
            continue
        # beat call-and-response: the accented side (left on even beats, right on odd) gets a light
        # scan that races from the platform to the head and lights the figure up; the other side rests
        kb_ = int((t - tl.T(12)) / tl.BEAT); lb_ = (t - tl.T(12)) - kb_ * tl.BEAT
        acc = (kb_ % 2) == k or kb_ % 4 == 0             # bar downbeat: both sides scan together
        gain = (1.0 + 0.45 * decay(lb_, 0.16)) if acc else 0.82
        if acc and lb_ < 0.22:
            se = STAGE_FLOOR - ease_out(lb_ / 0.18, 2) * (STAGE_FLOOR - y0 / H + 0.02)
            rows = rows * (1 + 0.6 * np.clip((yy - se) / 0.05, 0, 1) * (1 - lb_ / 0.22)) + 2.0 * np.exp(-((yy - se) / 0.007) ** 2)
        holo_blit(arr, nm, h, x0, y0, gain + 0.2 * kick, rows.astype(np.float32), 0.35, col,
                  W * (0.004 * kick + (0.006 * decay(lb_, 0.06) if acc else 0.0)))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


PROJ_H, PROJ_FOOT = 0.55, 0.80


def projector_holo(canvas, name, cx, col, lt, strength=1.0, gl=0.0, kick=0.0, h_frac=PROJ_H, lasers=True, col2=None):
    """Triangle floor projector: platform lights up, lasers fan out, a light column rises and the
    life-size hologram builds bottom -> top inside it, with rising data particles and a neon outline."""
    if lt < 0:
        return
    col2 = col2 or (PINK if col == CYAN else CYAN)
    fy = H * PROJ_FOOT
    disc = ease_out(lt / 0.12, 3)
    beam = ease_out((lt - 0.05) / 0.2, 3)
    build = ease_out((lt - 0.15) / 0.3, 2)
    hh = int(H * h_frac)
    sc = h_frac / 0.70 * 0.85
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    top = fy - (fy - (fy - hh * 1.05)) * beam
    pump = 1 + 0.6 * kick
    if beam > 0:
        cone = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cone).polygon([(cx - W * 0.03 * sc, fy), (cx + W * 0.03 * sc, fy), (cx + W * 0.115 * sc, top), (cx - W * 0.115 * sc, top)],
                                     fill=int(min(255, 85 * strength * pump)))
        cone = cone.filter(ImageFilter.GaussianBlur(H / 36))
        c = Image.new("RGBA", (W, H), col + (0,)); c.putalpha(cone); lay.alpha_composite(c)
        for k in range(3):                                          # rising triangle rings inside the column
            u = ((lt * 0.9 + k / 3) % 1.0)
            yy = fy - (fy - top) * u; rr = W * (0.03 + 0.085 * u) * sc
            _tri_platform(d, cx, yy, rr, lt * 60 + k * 40, col, 150 * (1 - u) * strength, 2)
        if lasers and strength > 0.6:                               # laser fan sweeping from the platform
            sweep = math.sin(lt * 2.6) * 14
            for j in range(6):
                ang = math.radians(-90 + sweep + (j - 2.5) * 9)
                L_ = H * 0.95 * beam
                d.line([(cx, fy), (cx + L_ * math.cos(ang), fy + L_ * math.sin(ang))],
                       fill=(col if j % 2 else col2) + (int(min(255, 210 * strength * pump)),), width=max(2, H // 360))
    r = W * 0.088 * disc * sc
    if r > 1:
        spin = lt * 45
        _tri_platform(d, cx, fy, r, spin, col, min(255, 255 * strength * pump), max(2, H // 200))
        _tri_platform(d, cx, fy, r * 0.62, spin, col2, 210 * strength, max(1, H // 360))
    if build > 0:                                                    # data particles rising through the figure
        ox, oy, sp, ln = _particles(hash(name) % 1000)
        w_ = _holo_layer(name, hh)[0].shape[1] * 0.5
        for x_, y_, s_, l_ in zip(ox, oy, sp, ln):
            yy = (y_ + lt * s_ * 0.6) % 1.0
            py_ = fy - hh * yy * build
            px_ = cx + x_ * w_
            al_ = int(200 * strength * (1 - yy) * build)
            d.line([(px_, py_), (px_, py_ + H * 0.012 * l_)], fill=(col if s_ > 0.6 else col2) + (al_,), width=max(1, H // 540))
    g = lay.filter(ImageFilter.GaussianBlur(H / 200))
    canvas.alpha_composite(g); canvas.alpha_composite(lay)
    if build <= 0:
        return
    rgb_w = _holo_layer(name, hh)[0].shape[1]
    x0, y0 = cx - rgb_w / 2, fy - hh + H * 0.01
    yy = np.arange(hh, dtype=np.float32) / hh
    edge = 1 - build * 1.08                                          # reveal from the feet up
    rows = np.clip((yy - edge) / 0.04, 0, 1) + 1.8 * np.exp(-((yy - edge) / 0.008) ** 2) * (build < 1)
    if gl > 0.02:                                                    # beat tear: a few rows jump sideways
        rows = rows * (1 - 0.5 * gl * (np.sin(yy * 90) > 0.6))
    arr = np.asarray(canvas, np.float32).copy()
    sub = arr[..., :3].copy()
    holo_blit(sub, name, hh, x0 + gl * W * 0.006 * math.sin(lt * 50), y0, strength * (1 + 0.25 * kick), rows.astype(np.float32),
              0.35 * strength, col, W * (0.004 * kick + 0.006 * gl))      # colour split only on the kick
    arr[..., :3] = sub
    canvas.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


@lru_cache(None)
def led_wall(key):
    """Picture shown as a stage LED wall: coarse square pixels with dark gaps, full frame, no border."""
    src = Image.open(ROOT / "assets/source" / PANEL_SRC[key]).convert("RGB")
    if key in PANEL_CROP:
        src = src.crop(PANEL_CROP[key])
    cell = max(6, H // 90)
    gw, gh = W // cell, H // cell
    s_ = max(gw / src.width, gh / src.height)                       # cover the frame
    sm = src.resize((int(src.width * s_) + 1, int(src.height * s_) + 1), Image.BILINEAR)
    l_, t_ = (sm.width - gw) // 2, (sm.height - gh) // 2
    sm = np.asarray(sm.crop((l_, t_, l_ + gw, t_ + gh)), np.float32)
    sm = np.clip((sm - 20) * 1.25, 0, 255) * np.array([0.85, 0.95, 1.08])          # cool, punchy
    big = np.repeat(np.repeat(sm, cell, 0), cell, 1)
    m = np.zeros((cell, cell), np.float32); g = max(1, cell // 4)
    m[g:, g:] = 1.0                                                  # dark gap between LEDs
    mask = np.tile(m, (gh, gw))[..., None]
    img = big * mask
    glow = np.asarray(Image.fromarray(np.clip(big, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(cell)), np.float32) * 0.35
    out = np.clip(img + glow, 0, 255).astype(np.uint8)
    a = np.full(out.shape[:2] + (1,), 255, np.uint8)
    return Image.fromarray(np.concatenate([out, a], -1), "RGBA")


# photo wall: (panel, x, y as fraction of frame, tilt deg, colour) — one panel per build snare hit
WALL_169 = [("duo1", 0.22, 0.27, -3, CYAN), ("ganma_alt", 0.50, 0.27, 2, CYAN), ("duo2", 0.78, 0.27, -2, PINK),
            ("peach_alt", 0.22, 0.74, 2, PINK), ("flyer", 0.50, 0.74, -2, CYAN), ("duo3", 0.78, 0.74, 3, PINK)]
WALL_916 = [("duo1", 0.30, 0.17, -6, CYAN), ("ganma_alt", 0.72, 0.20, 5, CYAN), ("duo2", 0.28, 0.47, 4, PINK),
            ("peach_alt", 0.73, 0.50, -5, PINK), ("flyer", 0.32, 0.79, 3, CYAN), ("duo3", 0.72, 0.80, -4, PINK)]


def photo_wall(canvas, t, n_shown, lay, zoom=1.0):
    wall = WALL_916 if VERTICAL else WALL_169
    ph = lay["panel_h"] * zoom
    hits = tl.SNARE_ROLL
    for k, (key, fx, fy, ang, col) in enumerate(wall[:n_shown]):
        lt = t - hits[k]
        s = 1.0 + 0.5 * (1 - back_out(lt / 0.16))
        x = W / 2 + (fx * W - W / 2) * zoom
        y = H / 2 + (fy * H - H / 2) * zoom
        paste_center(canvas, photo_panel(key, int(ph), col, ang), x, y, s)


# ------------------------------------------------------------- sacred layers (--sacred)
@lru_cache(None)
def rose_window(size):
    """Stained-glass rose window (RGBA), drawn once and rotated per frame."""
    S = int(size)
    c = S / 2
    glass = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(glass)
    cols = [CYAN, PINK, GOLD, (150, 90, 255)]
    # outer ring of 24 cells
    for ring, (r0, r1, n, rot) in enumerate(((0.36, 0.48, 24, 0), (0.22, 0.34, 12, 0.5), (0.10, 0.20, 8, 0.25))):
        for i in range(n):
            a0 = (i + rot) * math.tau / n
            a1 = (i + 1 + rot) * math.tau / n
            pts = []
            for k in range(7):
                a = a0 + (a1 - a0) * k / 6
                pts.append((c + math.cos(a) * r1 * S, c + math.sin(a) * r1 * S))
            for k in range(7):
                a = a1 - (a1 - a0) * k / 6
                pts.append((c + math.cos(a) * r0 * S, c + math.sin(a) * r0 * S))
            col = cols[(i + ring) % len(cols)]
            d.polygon(pts, fill=col + (70,), outline=GOLD + (230,))
    # 12 petals
    for i in range(12):
        a = i * math.tau / 12
        px, py = c + math.cos(a) * 0.28 * S, c + math.sin(a) * 0.28 * S
        r = 0.055 * S
        d.ellipse([px - r, py - r, px + r, py + r], fill=WHITE + (40,), outline=GOLD + (255,), width=max(2, S // 300))
    # spokes and rims
    for i in range(24):
        a = i * math.tau / 24
        d.line([(c + math.cos(a) * 0.1 * S, c + math.sin(a) * 0.1 * S),
                (c + math.cos(a) * 0.48 * S, c + math.sin(a) * 0.48 * S)], fill=GOLD + (200,), width=max(2, S // 400))
    for r in (0.1, 0.2, 0.22, 0.34, 0.36, 0.48):
        d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], outline=GOLD + (255,), width=max(2, S // 250))
    d.ellipse([c - 0.06 * S, c - 0.06 * S, c + 0.06 * S, c + 0.06 * S], fill=WHITE + (160,))
    # glow
    a = glass.getchannel("A").filter(ImageFilter.GaussianBlur(S / 90)).point(lambda v: min(255, int(v * 1.5)))
    g = Image.new("RGBA", (S, S), GOLD + (0,))
    g.putalpha(a)
    g.alpha_composite(glass)
    return g


# ------------------------------------------------------------- mandala designs (--mandala)
SS = 2   # supersampling for crisp lines


def _glow_layer(line_img, color_glow, radius, boost=1.6):
    """Add a soft glow under an RGBA line drawing."""
    a = line_img.getchannel("A").filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * boost)))
    g = Image.new("RGBA", line_img.size, color_glow + (0,))
    g.putalpha(a)
    g.alpha_composite(line_img)
    return g


def _finish(img, S, glow_col, glow_r):
    img = img.resize((S, S), Image.LANCZOS)
    return _glow_layer(img, glow_col, glow_r)


def _ring(d, c, r, col, w):
    d.ellipse([c - r, c - r, c + r, c + r], outline=col, width=w)


@lru_cache(None)
def mandala_layers(style, size):
    """List of (RGBA image, degrees per second) layers; each layer rotates on its own."""
    S = int(size)
    B = S * SS
    c = B / 2
    lw = max(3, B // 320)
    layers = []

    if style == "neon":
        # outer HUD ring: double circle, 72 ticks, 12 nodes
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r in (0.485, 0.465):
            _ring(d, c, r * B, CYAN + (255,), lw)
        for i in range(72):
            a = i * math.tau / 72
            r0, r1 = (0.43, 0.465) if i % 6 == 0 else (0.448, 0.465)
            d.line([(c + math.cos(a) * r0 * B, c + math.sin(a) * r0 * B),
                    (c + math.cos(a) * r1 * B, c + math.sin(a) * r1 * B)], fill=CYAN + (230,), width=lw)
        for i in range(12):
            a = i * math.tau / 12
            x, y = c + math.cos(a) * 0.475 * B, c + math.sin(a) * 0.475 * B
            rr = 0.012 * B
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 250, 255, 255))
        layers.append((_finish(im, S, CYAN, S / 120), 5.0))
        # sacred geometry: flower of life + hexagram + vesica petals (pink)
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rf = 0.13 * B
        _ring(d, c, rf, PINK + (255,), lw)
        for i in range(6):
            a = i * math.tau / 6
            _ring(d, c + math.cos(a) * rf, rf, PINK + (230,), lw)
        _ring(d, c, rf * 2, PINK + (255,), lw)
        for k in (0, 1):
            pts = [(c + math.cos(k * math.pi / 3 + i * math.tau / 3 - math.pi / 2) * 0.36 * B,
                    c + math.sin(k * math.pi / 3 + i * math.tau / 3 - math.pi / 2) * 0.36 * B) for i in range(3)]
            d.polygon(pts, outline=VIOLET + (255,), width=lw)
        for i in range(12):   # vesica petals between r=0.27 and 0.41
            a = i * math.tau / 12
            pts = []
            for k in range(13):
                u = k / 12
                rr = 0.27 + 0.14 * u
                off = math.sin(u * math.pi) * 0.11
                pts.append((c + math.cos(a + off) * rr * B, c + math.sin(a + off) * rr * B))
            for k in range(13):
                u = 1 - k / 12
                rr = 0.27 + 0.14 * u
                off = -math.sin(u * math.pi) * 0.11
                pts.append((c + math.cos(a + off) * rr * B, c + math.sin(a + off) * rr * B))
            d.polygon(pts, outline=PINK + (220,), width=lw)
        layers.append((_finish(im, S, PINK, S / 140), -8.0))
        # inner segmented HUD arcs (violet / white), fast
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r, n, col in ((0.085, 6, VIOLET), (0.06, 12, WHITE), (0.205, 24, CYAN)):
            for i in range(n):
                a0 = i * 360 / n
                d.arc([c - r * B, c - r * B, c + r * B, c + r * B], a0, a0 + 360 / n * 0.6, fill=col + (255,), width=lw * 2)
        rr = 0.02 * B
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=WHITE + (255,))
        layers.append((_finish(im, S, VIOLET, S / 100), 18.0))

    elif style == "gold":
        G2 = (255, 228, 150)
        # sun rays
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(48):
            a = i * math.tau / 48
            r1 = (0.49 if i % 2 == 0 else 0.44) * B
            wa = 0.018 if i % 2 == 0 else 0.012
            pts = [(c + math.cos(a - wa) * 0.33 * B, c + math.sin(a - wa) * 0.33 * B),
                   (c + math.cos(a) * r1, c + math.sin(a) * r1),
                   (c + math.cos(a + wa) * 0.33 * B, c + math.sin(a + wa) * 0.33 * B)]
            d.polygon(pts, fill=GOLD + (150 if i % 2 == 0 else 100,))
        layers.append((_finish(im, S, GOLD, S / 90), -3.0))
        # lotus petals (two rows)
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for row, (n, r0, r1, wid, rot) in enumerate(((16, 0.2, 0.36, 0.17, 0.5), (8, 0.1, 0.26, 0.32, 0.0))):
            for i in range(n):
                a = (i + rot) * math.tau / n
                pts = []
                for k in range(15):
                    u = k / 14
                    rr = r0 + (r1 - r0) * u
                    off = math.sin(u * math.pi) ** 0.8 * wid * (1 - u * 0.6)
                    pts.append((c + math.cos(a + off) * rr * B, c + math.sin(a + off) * rr * B))
                for k in range(15):
                    u = 1 - k / 14
                    rr = r0 + (r1 - r0) * u
                    off = -math.sin(u * math.pi) ** 0.8 * wid * (1 - u * 0.6)
                    pts.append((c + math.cos(a + off) * rr * B, c + math.sin(a + off) * rr * B))
                d.polygon(pts, fill=(255, 190, 110, 45 if row == 0 else 70), outline=G2 + (255,), width=lw)
                d.line([(c + math.cos(a) * r0 * B, c + math.sin(a) * r0 * B),
                        (c + math.cos(a) * (r1 - 0.02) * B, c + math.sin(a) * (r1 - 0.02) * B)], fill=GOLD + (200,), width=lw)
        layers.append((_finish(im, S, GOLD, S / 110), 4.0))
        # bead rings + star + core
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r, n in ((0.385, 40), (0.075, 12)):
            _ring(d, c, (r + 0.012) * B, G2 + (255,), lw)
            for i in range(n):
                a = i * math.tau / n
                x, y = c + math.cos(a) * r * B, c + math.sin(a) * r * B
                rr = 0.007 * B
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 245, 220, 255))
        pts = []
        for i in range(16):
            a = i * math.tau / 16
            rr = (0.06 if i % 2 == 0 else 0.03) * B
            pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
        d.polygon(pts, fill=(255, 240, 200, 230))
        layers.append((_finish(im, S, (255, 220, 140), S / 80), -10.0))

    else:  # "prism" - refined stained glass with gothic arches
        jewels = [(40, 90, 255), (230, 40, 150), (140, 60, 255), (255, 185, 60), (0, 200, 230)]
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # glass cells, two rings, with lighter centres (light shining through)
        for ring, (r0, r1, n, rot) in enumerate(((0.33, 0.47, 16, 0), (0.17, 0.31, 8, 0.5))):
            for i in range(n):
                a0 = (i + rot) * math.tau / n
                a1 = (i + 1 + rot) * math.tau / n
                col = jewels[(i + ring * 2) % len(jewels)]
                for shade, (q0, q1, al) in enumerate(((0.0, 1.0, 120), (0.25, 0.75, 170))):
                    rr0 = r0 + (r1 - r0) * q0 * 0.5
                    rr1 = r1 - (r1 - r0) * (1 - q1) * 0.5
                    pts = [(c + math.cos(a0 + (a1 - a0) * k / 8) * rr1 * B, c + math.sin(a0 + (a1 - a0) * k / 8) * rr1 * B) for k in range(9)]
                    pts += [(c + math.cos(a1 - (a1 - a0) * k / 8) * rr0 * B, c + math.sin(a1 - (a1 - a0) * k / 8) * rr0 * B) for k in range(9)]
                    lighter = tuple(min(255, int(v + (255 - v) * 0.35 * shade)) for v in col)
                    d.polygon(pts, fill=lighter + (al,))
        layers.append((_finish(im, S, (120, 100, 255), S / 70), 3.0))
        # tracery: gothic pointed arches, rims, rosette (gold lead lines)
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r in (0.17, 0.31, 0.33, 0.47, 0.485):
            _ring(d, c, r * B, GOLD + (255,), lw * 2)
        for i in range(16):
            a = i * math.tau / 16
            half = math.tau / 32 * 0.9
            pts = []
            for k in range(11):   # pointed arch
                u = k / 10
                aa = a - half + 2 * half * u
                rr = 0.35 + 0.1 * (1 - abs(2 * u - 1)) ** 0.6
                pts.append((c + math.cos(aa) * rr * B, c + math.sin(aa) * rr * B))
            d.line(pts, fill=GOLD + (255,), width=lw * 2)
            d.line([(c + math.cos(a - half) * 0.33 * B, c + math.sin(a - half) * 0.33 * B),
                    (c + math.cos(a - half) * 0.47 * B, c + math.sin(a - half) * 0.47 * B)], fill=GOLD + (230,), width=lw * 2)
        for i in range(8):
            a = (i + 0.5) * math.tau / 8
            x, y = c + math.cos(a) * 0.24 * B, c + math.sin(a) * 0.24 * B
            rr = 0.045 * B
            _ring(d, x, rr, (255, 230, 170, 255), lw * 2) if False else d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 230, 170, 255), width=lw * 2)
        for i in range(6):
            a = i * math.tau / 6
            x, y = c + math.cos(a) * 0.075 * B, c + math.sin(a) * 0.075 * B
            rr = 0.075 * B
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 240, 200, 230), width=lw)
        rr = 0.03 * B
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(255, 250, 235, 255))
        layers.append((_finish(im, S, GOLD, S / 140), -5.0))
    return layers



# ------------------------------------------------------------- "seal" mandala: clockwork + hidden emblem
SEAL_ALIGN = [tl.T(8), tl.T(12)]           # moments when the three rings line up and the emblem forms
SEAL_STEP = [15.0, -30.0, 45.0]            # degrees per beat-tick, per layer (outer, middle, inner)



def _petal(cx, cy, a, r0, r1, wid, B):
    pts = []
    for k in range(17):
        u = k / 16
        rr = r0 + (r1 - r0) * u
        off = math.sin(u * math.pi) ** 0.9 * wid * (1 - 0.5 * u)
        pts.append((cx + math.cos(a + off) * rr * B, cy + math.sin(a + off) * rr * B))
    for k in range(17):
        u = 1 - k / 16
        rr = r0 + (r1 - r0) * u
        off = -math.sin(u * math.pi) ** 0.9 * wid * (1 - 0.5 * u)
        pts.append((cx + math.cos(a + off) * rr * B, cy + math.sin(a + off) * rr * B))
    return pts


def _star(cx, cy, r_out, r_in, n, rot):
    pts = []
    for k in range(n * 2):
        a = rot + k * math.pi / n
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


@lru_cache(None)
def seal_variant_layers(variant, size):
    """Three rings (outer cyan, middle pink, inner violet) built from ONE repeated motif, 12-fold."""
    S = int(size)
    B = S * SS
    c = B / 2
    lw = max(3, B // 300)
    cols = [CYAN, PINK, VIOLET]
    layers = []
    for ring in range(3):
        im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        col = cols[ring]
        fill = col + (55,)
        line = tuple(int(v * 0.5 + 127) for v in col) + (255,)
        if ring == 0:   # common outer frame: double rim + 72 ticks + 12 nodes
            for r in (0.49, 0.47):
                d.ellipse([c - r * B, c - r * B, c + r * B, c + r * B], outline=line, width=lw)
            for i in range(72):
                a = i * math.tau / 72
                r0 = 0.44 if i % 6 == 0 else 0.455
                d.line([(c + math.cos(a) * r0 * B, c + math.sin(a) * r0 * B),
                        (c + math.cos(a) * 0.47 * B, c + math.sin(a) * 0.47 * B)], fill=line, width=lw)
        if variant == "lotus":
            n, r0, r1, wid, rot = ((12, 0.27, 0.43, 0.16, 0.5), (12, 0.15, 0.30, 0.2, 0.0), (6, 0.05, 0.17, 0.42, 0.5))[ring]
            for i in range(n):
                a = (i + rot) * math.tau / n
                d.polygon(_petal(c, c, a, r0, r1, wid, B), fill=fill, outline=line, width=lw)
                d.line([(c + math.cos(a) * r0 * B, c + math.sin(a) * r0 * B),
                        (c + math.cos(a) * (r1 - 0.03) * B, c + math.sin(a) * (r1 - 0.03) * B)], fill=line, width=max(2, lw // 2))
        elif variant == "star":
            if ring == 0:
                for i in range(12):
                    a = (i + 0.5) * math.tau / 12
                    x, y = c + math.cos(a) * 0.36 * B, c + math.sin(a) * 0.36 * B
                    d.polygon(_star(x, y, 0.055 * B, 0.025 * B, 6, a), fill=fill, outline=line, width=lw)
            elif ring == 1:
                d.polygon(_star(c, c, 0.31 * B, 0.2 * B, 12, -math.pi / 2), fill=fill, outline=line, width=lw)
                d.polygon(_star(c, c, 0.26 * B, 0.15 * B, 12, -math.pi / 2 + math.pi / 12), outline=line, width=lw)
            else:
                d.polygon(_star(c, c, 0.17 * B, 0.098 * B, 6, -math.pi / 2), fill=fill, outline=line, width=lw)
                d.polygon(_star(c, c, 0.1 * B, 0.058 * B, 6, -math.pi / 2 + math.pi / 6), outline=line, width=lw)
        else:  # circle
            if ring == 0:
                for i in range(12):
                    a = (i + 0.5) * math.tau / 12
                    x, y = c + math.cos(a) * 0.37 * B, c + math.sin(a) * 0.37 * B
                    r = 0.05 * B
                    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=line, width=lw)
                    r2 = 0.025 * B
                    d.ellipse([x - r2, y - r2, x + r2, y + r2], outline=line, width=lw)
            elif ring == 1:
                rf = 0.12 * B
                for i in range(12):
                    a = i * math.tau / 12
                    x, y = c + math.cos(a) * rf * 1.35, c + math.sin(a) * rf * 1.35
                    d.ellipse([x - rf, y - rf, x + rf, y + rf], fill=col + (22,), outline=line, width=lw)
                d.ellipse([c - 0.3 * B, c - 0.3 * B, c + 0.3 * B, c + 0.3 * B], outline=line, width=lw)
            else:
                for r in (0.17, 0.13, 0.09):
                    d.ellipse([c - r * B, c - r * B, c + r * B, c + r * B], fill=col + (30,), outline=line, width=lw)
                for i in range(12):
                    a = i * math.tau / 12
                    d.line([(c + math.cos(a) * 0.09 * B, c + math.sin(a) * 0.09 * B),
                            (c + math.cos(a) * 0.17 * B, c + math.sin(a) * 0.17 * B)], fill=line, width=lw)
        # sparkle nodes on every 12-fold axis (shared language for all rings)
        nr = (0.47, 0.30, 0.17)[ring]
        for i in range(12):
            a = i * math.tau / 12
            x, y = c + math.cos(a) * nr * B, c + math.sin(a) * nr * B
            r = (0.013, 0.009, 0.007)[ring] * B
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255))
        if ring == 2:
            r = 0.022 * B
            d.ellipse([c - r, c - r, c + r, c + r], fill=(255, 255, 255, 255))
        P = int(B * 1.14)                                   # breathing room so rotation/glow never clips
        padded = Image.new("RGBA", (P, P), (0, 0, 0, 0))
        padded.alpha_composite(im, ((P - B) // 2, (P - B) // 2))
        im = padded.resize((S, S), Image.LANCZOS)
        g = _glow_layer(im, col, S / 70, 2.2)          # flashier: stronger double glow
        g = _glow_layer(g, col, S / 200, 1.4)
        layers.append(g)
    return layers


@lru_cache(None)
def seal_layers(size, variant=None):
    """Neon mandala layers + rune ticks on the outer ring + the GANMA x PEACH emblem cut into
    three 120-degree sectors, one per layer. Only when all layers sit at angle 0 is it whole."""
    S = int(size)
    base = mandala_layers("neon", S) if variant is None else [(l, 0) for l in seal_variant_layers(variant, S)]
    out = []
    # emblem, centred
    em_full = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    lg = logo(int(S * 0.075))
    k = S * 0.56 / lg.width
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    em_full.alpha_composite(lg, (int(S / 2 - lg.width / 2), int(S / 2 - lg.height / 2)))
    for i, (layer, _) in enumerate(base):
        im = layer.copy()
        if i == 0:   # rune-like glyphs engraved on the outer ring
            d = ImageDraw.Draw(im)
            c = S / 2
            r = 0.415 * S
            g = max(2, S // 260)
            for j in range(24):
                a = j * math.tau / 24 + math.tau / 48
                x, y = c + math.cos(a) * r, c + math.sin(a) * r
                u, v = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
                h = S * 0.012
                kind = j % 4
                pts = [(x - u * h, y - v * h), (x + u * h, y + v * h)]
                d.line(pts, fill=CYAN + (230,), width=g)
                if kind == 0:
                    d.line([(x, y), (x + math.cos(a) * h, y + math.sin(a) * h)], fill=CYAN + (230,), width=g)
                elif kind == 1:
                    d.ellipse([x - h * 0.4, y - h * 0.4, x + h * 0.4, y + h * 0.4], outline=CYAN + (230,), width=g)
                elif kind == 2:
                    d.line([(x - u * h, y - v * h), (x + math.cos(a) * h, y + math.sin(a) * h)], fill=CYAN + (230,), width=g)
        out.append(im)                 # emblem pieces are drawn on top separately (see draw_rose)
    return out


@lru_cache(None)
def seal_pieces(size):
    """The emblem alone, cut into the same three sectors (for the front-of-frame lock-up)."""
    S = int(size)
    em_full = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    lg = logo(int(S * 0.075))
    k = S * 0.56 / lg.width
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    em_full.alpha_composite(lg, (int(S / 2 - lg.width / 2), int(S / 2 - lg.height / 2)))
    out = []
    for i in range(3):
        sector = Image.new("L", (S, S), 0)
        ImageDraw.Draw(sector).pieslice([0, 0, S, S], -90 + i * 120, -90 + (i + 1) * 120, fill=255)
        piece = em_full.copy()
        piece.putalpha(ImageChops.multiply(piece.getchannel("A"), sector))
        out.append(piece)
    return out


def seal_front(canvas, t):
    """Around each lock-up the emblem pieces come to the front, spin together, click and flash."""
    for A in SEAL_ALIGN:
        dt = t - A
        if -tl.BEAT <= dt <= 0.45:
            if dt < 0:
                al = ease_in(1 + dt / tl.BEAT, 2)
            else:
                al = 1 - ease_in(dt / 0.45, 2)
            S = int(min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX * (0.877 if SEAL_VARIANT else 1.0))
            pieces = seal_pieces(S)
            sc = 1.0 + 0.08 * decay(dt, 0.12) if dt >= 0 else 1.0 + 0.25 * (-dt / tl.BEAT)
            for i, pc in enumerate(pieces):
                ang = 0.0 if dt >= 0 else (-dt / tl.BEAT) ** 1.5 * (90 + 60 * i) * (1 if i % 2 == 0 else -1)
                im = pc.rotate(ang, resample=Image.BICUBIC)
                paste_center(canvas, im, W / 2, H / 2, sc, clamp(al))
            if dt >= 0:   # lock flash
                g = decay(dt, 0.1)
                full = Image.new("RGBA", (S, S), (0, 0, 0, 0))
                for pc in pieces:
                    full.alpha_composite(pc)
                halo = full.getchannel("A").filter(ImageFilter.GaussianBlur(S / 50))
                gl = Image.new("RGBA", (S, S), (255, 255, 255, 0))
                gl.putalpha(halo.point(lambda v: int(min(255, v * 2) * g)))
                paste_center(canvas, gl, W / 2, H / 2, sc, 1.0)


def seal_angle(t, i):
    """Clockwork angle: one quick tick right after every beat, landing exactly on 0 at each SEAL_ALIGN."""
    nxt = next((a for a in SEAL_ALIGN if a >= t - 1e-6), None)
    prev = max([a for a in SEAL_ALIGN if a <= t] or [-1e9])
    hold = tl.BAR                                  # stay aligned for one bar after a lock-up
    if t - prev < hold:
        return 0.0
    if nxt is None:                                # after the last lock-up: keep ticking forward
        b = (t - prev - hold) / tl.BEAT
        k = math.floor(b)
        f = b - k
        return SEAL_STEP[i] * (k + ease_out(clamp(f / 0.25), 3))
    b = (nxt - t) / tl.BEAT                        # beats remaining
    k = math.floor(b)
    f = b - k
    v = k + 1 - ease_out(clamp((1 - f) / 0.25), 3)
    return SEAL_STEP[i] * v


def seal_glow(t):
    """Flash when the emblem locks."""
    return max(decay(t - a, 0.35) if t >= a else 0.0 for a in SEAL_ALIGN)


# ------------------------------------------------------------- merkaba (star tetrahedron) mandala
MERKABA_LOCK = [tl.T(8), tl.T(12)]       # the two tetrahedra line up into a hexagram
_CUBE_A = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], np.float64)   # GANMA (cyan)
_CUBE_B = -_CUBE_A                                                                  # PEACH (pink)
_E3 = np.array([1, 1, 1]) / math.sqrt(3)
_E1 = np.array([1, -1, 0]) / math.sqrt(2)
_E2 = np.cross(_E3, _E1)
_VIEW = np.stack([_E1, _E2, _E3])        # looks straight down the 3-fold axis -> hexagram


def _rot(axis, ang):
    a = np.asarray(axis, np.float64)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * (K @ K)


def merkaba_angle(t, turns):
    """Whole turns between lock-ups (continuous, identity exactly at each lock)."""
    pts = [0.0] + MERKABA_LOCK
    hold = tl.BAR
    for a, b in zip(pts, pts[1:]):
        start = a + (hold if a > 0 else 0)
        if a <= t < b:
            if t < start:
                return 0.0
            u = (t - start) / (b - start)
            return math.tau * turns * (u * u * (3 - 2 * u))     # smoothstep: eases into the lock
    last = MERKABA_LOCK[-1]
    if t < last + hold:
        return 0.0
    return math.tau * turns * 0.25 * (t - last - hold) / tl.BAR


def merkaba_points(t, R):
    """Projected 2D points + depth for both tetrahedra."""
    out = []
    for verts, axis, turns in ((_CUBE_A, (1, 0.3, 0.2), 1), (_CUBE_B, (0.2, -1, 0.4), -1)):
        rot = _rot(axis, merkaba_angle(t, turns))
        p = (verts @ rot.T) @ _VIEW.T
        k = R / math.sqrt(8 / 3)
        persp = 6.0 / (6.0 - p[:, 2] * 0.6)
        xy = p[:, :2] * k * persp[:, None]
        xy = xy @ _UPRIGHT.T                         # turn so a cyan apex points straight up
        out.append((xy, p[:, 2]))
    return out


def _upright():
    p = _CUBE_A[1] @ _VIEW.T
    ang = math.atan2(p[1], p[0])
    rot = -math.pi / 2 - ang                         # image y grows downwards: -90 deg = up
    return np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]])


_UPRIGHT = _upright()


def draw_merkaba(canvas, t, alpha, scale=1.0):
    if alpha <= 0.01:
        return
    base = min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX
    S = int(base)
    # outer HUD ring from the original neon mandala keeps the family look
    ring = mandala_layers("neon", S)[0][0].rotate((t * 5) % 360, resample=Image.BILINEAR)
    paste_center(canvas, ring, W / 2, H / 2, min(scale, ROSE_MAX), alpha * 0.9)
    lock = max(decay(t - a, 0.35) if t >= a else 0.0 for a in MERKABA_LOCK)
    SSc = 2
    B = S * SSc
    c = B / 2
    R = B * 0.37
    im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(4, B // 150)
    (pa, za), (pb, zb) = merkaba_points(t, R)
    # faint circumscribed circles (sacred-geometry frame, not a lone star)
    for rr in (R * 1.03, R * 0.58):
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(170, 150, 255, 120), width=max(2, lw // 2))
    faces = [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    items = []
    for pts, z, col in ((pa, za, CYAN), (pb, zb, PINK)):
        for f in faces:
            items.append((z[list(f)].mean(), "f", [tuple(pts[i] + c) for i in f], col))
        for e in edges:
            items.append((z[list(e)].mean(), "s" if 0 in e else "e", [tuple(pts[i] + c) for i in e], col))
    # how close to the hexagram pose (1 = locked): spokes and fills fade, the two outlines take over
    aligned = clamp(1 - abs(math.sin(merkaba_angle(t, 1) / 2)) * 4)
    for zz, kind, poly, col in sorted(items, key=lambda x: x[0]):
        depth = 0.45 + 0.55 * (zz + 1.8) / 3.6
        if kind == "f":
            d.polygon(poly, fill=col + (int((14 * depth + 10 * lock) * (1 - 0.75 * aligned)),))
        else:
            lc = tuple(int(v * 0.7 + 255 * 0.3) for v in col)
            is_spoke = kind == "s"
            al = min(1.0, depth + 0.25)
            wdt = lw * (1 + 0.8 * lock)
            if is_spoke:
                al *= 1 - 0.75 * aligned
            else:
                al = al * (1 - aligned) + aligned          # outlines: full brightness when aligned
                wdt *= 1 + 0.6 * aligned
            d.line(poly, fill=lc + (int(255 * al),), width=int(wdt))
    # vertex beacons: small until the countdown, two light up per count, all lit from the '0' on
    if t < tl.COUNTDOWN[0][0]:
        n_lit = 0
    elif t < tl.DROP[0]:
        n_lit = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t)
    else:
        n_lit = 3
    for k in range(3):
        for pts, col in ((pa, CYAN), (pb, PINK)):
            x, y = pts[k + 1] + c
            on = k < n_lit
            rr = (0.028 if on else 0.012) * B * (1 + 0.4 * lock)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, 255) if on else col + (200,))
    im = im.resize((S, S), Image.LANCZOS)
    im = _glow_layer(im, VIOLET, S / 60, 2.4 + 2.0 * lock)
    im = _glow_layer(im, (200, 230, 255), S / 220, 1.6)          # tight bright halo on the lines
    paste_center(canvas, im, W / 2, H / 2, min(scale * (1 + 0.06 * lock), ROSE_MAX), clamp(alpha * 1.15 + 0.4 * lock))


def merkaba_trace(canvas, lt, length):
    """The '0': the six beacons connect with light and the hexagram draws itself."""
    S = int(min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX)
    R = S * 0.37
    (pa, _), (pb, _) = merkaba_points(MERKABA_LOCK[0], R)       # the locked (hexagram) pose
    p = ease_out(clamp(lt / (length * 0.8)), 2)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    for pts, col in ((pa, CYAN), (pb, PINK)):
        tri = [pts[1] + c, pts[2] + c, pts[3] + c]
        for k in range(3):
            a, b = np.array(tri[k]), np.array(tri[(k + 1) % 3])
            e = a + (b - a) * p
            d.line([tuple(a), tuple(e)], fill=col + (255,), width=max(3, S // 200))
        for x, y in tri:
            r = S * 0.016
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255))
    im = _glow_layer(im, VIOLET, S / 70, 2.4)
    paste_center(canvas, im, W / 2, H / 2, 1.0, 1.0)


# ------------------------------------------------------------- twin mandalas: hex12 / infinity / vesica
def _twin_shapes(kind):
    """Each artist's half as 3D polylines in local coords + the pivot it turns around.
    Units: 1.0 = mandala radius. Returns [(polylines, pivot, beacons), (..)] for GANMA, PEACH."""
    out = []
    if kind == "hex12":
        for k, rot in enumerate((0.0, math.pi / 6)):
            pts = [(math.cos(rot - math.pi / 2 + i * math.tau / 6) * 0.8,
                    math.sin(rot - math.pi / 2 + i * math.tau / 6) * 0.8, 0.0) for i in range(6)]
            lines = [pts + [pts[0]]]
            inner = [(x * 0.55, y * 0.55, 0.0) for x, y, _ in pts]
            lines.append(inner + [inner[0]])
            for (x, y, _), (xi, yi, _) in zip(pts, inner):          # spokes + light spikes
                lines.append([(xi, yi, 0), (x, y, 0)])
                lines.append([(x, y, 0), (x * 1.32, y * 1.32, 0)])
            out.append((lines, (0.0, 0.0, 0.0), pts))
    elif kind == "infinity":
        for k, sgn in enumerate((-1, 1)):
            cx = sgn * 0.42
            lobe = []
            for i in range(73):                                   # one lobe of a lemniscate of Bernoulli
                a = i / 72 * math.tau
                d = 1 + math.sin(a) ** 2
                x = 0.84 * math.cos(a) / d
                y = 0.84 * math.sin(a) * math.cos(a) / d
                if (x >= 0) == (sgn > 0):
                    lobe.append((x, y, 0.0))
            lobe.sort(key=lambda p: math.atan2(p[1], p[0] - cx))
            lobe.append(lobe[0])
            inner = [((x - cx) * 0.6 + cx, y * 0.6, 0) for x, y, _ in lobe]
            beacons = [lobe[int(j * (len(lobe) - 1) / 6)] for j in range(6)]
            out.append(([lobe, inner], (cx, 0.0, 0.0), beacons))
    else:  # vesica
        r = 0.5
        for k, sgn in enumerate((-1, 1)):
            cx = sgn * r / 2
            circ = [(cx + math.cos(i / 96 * math.tau) * r, math.sin(i / 96 * math.tau) * r, 0.0) for i in range(97)]
            inner = [(cx + math.cos(i / 96 * math.tau) * r * 0.7, math.sin(i / 96 * math.tau) * r * 0.7, 0.0) for i in range(97)]
            beacons = [(cx + math.cos(j * math.tau / 6) * r, math.sin(j * math.tau / 6) * r, 0.0) for j in range(6)]
            out.append(([circ, inner], (cx, 0.0, 0.0), beacons))
    return out


TWIN = {k: _twin_shapes(k) for k in ("hex12", "infinity", "vesica")}


def _sparkle(d, x, y, r, col, core=(255, 255, 255)):
    """Four-point light glint (thin cross with a bright core)."""
    w = r * 0.18
    d.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w), (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
              fill=col + (255,))
    r2 = r * 0.55
    w2 = r2 * 0.22
    d.polygon([(x, y - r2), (x + w2, y - w2), (x + r2, y), (x + w2, y + w2), (x, y + r2), (x - w2, y + w2), (x - r2, y), (x - w2, y - w2)],
              fill=core + (255,))
    c = r * 0.12
    d.ellipse([x - c, y - c, x + c, y + c], fill=core + (255,))


TWIN_SPIN = 14.0    # degrees per second of in-plane rotation for the twin mandalas


def draw_twin(canvas, t, alpha, scale, kind):
    base = min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX
    S = int(base)
    ring = mandala_layers("neon", S)[0][0].rotate((t * 5) % 360, resample=Image.BILINEAR)
    paste_center(canvas, ring, W / 2, H / 2, min(scale, ROSE_MAX), alpha * 0.9)
    lock = max(decay(t - a, 0.35) if t >= a else 0.0 for a in MERKABA_LOCK)
    SSc = 2
    B = S * SSc
    c = B / 2
    R = B * 0.40
    im = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(4, B // 150)
    aligned = clamp(1 - abs(math.sin(merkaba_angle(t, 1) / 2)) * 4)
    if t < tl.COUNTDOWN[0][0]:
        n_lit = 0
    elif t < tl.DROP[0]:
        n_lit = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t) * 2
    else:
        n_lit = 6
    for (lines, piv, beacons), axis, turns, col in zip(TWIN[kind], ((1, 0.3, 0.2), (0.2, -1, 0.4)), (1, -1), (CYAN, PINK)):
        rot = _rot(axis, merkaba_angle(t, turns))
        pv = np.array(piv)
        sep = 0.0 if kind == "hex12" else 0.18 * (1 - aligned)   # halves drift apart while turning
        off = np.array([math.copysign(sep, piv[0]) if piv[0] else 0.0, 0, 0])

        def proj(p):
            q = (np.array(p) - pv) @ rot.T + pv + off
            persp = 6.0 / (6.0 - q[2] * 1.2)
            return (c + q[0] * R * persp, c + q[1] * R * persp)
        lc = tuple(int(v * 0.7 + 255 * 0.3) for v in col)
        for li, pl in enumerate(lines):
            pts = [proj(p) for p in pl]
            if li == 0 and kind != "hex12" and len(pts) > 2:
                d.polygon(pts, fill=col + (int(20 + 50 * lock),))
            d.line(pts, fill=lc + (255 if li == 0 else 150,), width=int(lw * (1 + 0.6 * aligned) if li == 0 else lw * 0.6))
        twinkle = 0.8 + 0.6 * decay(tl.last_event(t, tl.KICKS), 0.12)     # glints flash on the kick
        for j, bpt in enumerate(beacons):
            x, y = proj(bpt)
            on = j < n_lit
            rr = (0.030 if on else 0.018) * B * twinkle * (1 + 0.3 * lock)
            _sparkle(d, x, y, rr, lc if on else col, (255, 255, 255) if on else lc)
    if kind == "vesica" and aligned > 0.5:   # the "eye" between the circles glows when they meet
        eye = Image.new("L", (B, B), 0)
        m1 = Image.new("L", (B, B), 0)
        m2 = Image.new("L", (B, B), 0)
        r = 0.5 * R
        ImageDraw.Draw(m1).ellipse([c - r / 2 - r, c - r, c - r / 2 + r, c + r], fill=255)
        ImageDraw.Draw(m2).ellipse([c + r / 2 - r, c - r, c + r / 2 + r, c + r], fill=255)
        eye = ImageChops.multiply(m1, m2).point(lambda v: int(v * (0.35 + 0.5 * lock) * (aligned - 0.5) * 2))
        im.alpha_composite(_colorize(eye, (255, 240, 220)))
    im = im.resize((S, S), Image.LANCZOS)
    im = _glow_layer(im, VIOLET, S / 60, 2.4 + 2.0 * lock)
    im = _glow_layer(im, (200, 230, 255), S / 220, 1.6)
    im = im.rotate(-(t * TWIN_SPIN) % 360, resample=Image.BICUBIC)   # never stands still, even when locked
    paste_center(canvas, im, W / 2, H / 2, min(scale * (1 + 0.06 * lock), ROSE_MAX), clamp(alpha * 1.15 + 0.4 * lock))


def twin_trace(canvas, lt, length, kind):
    """The '0' for the twin mandalas: the outlines draw themselves in light between the beacons."""
    S = int(min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX)
    R = S * 0.40
    c = S / 2
    p = ease_out(clamp(lt / (length * 0.8)), 2)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for (lines, piv, beacons), col in zip(TWIN[kind], (CYAN, PINK)):
        pts = [(c + x * R, c + y * R) for x, y, _ in lines[0]]
        n = len(pts) - 1
        upto = p * n
        k = int(upto)
        seg = pts[:k + 1]
        if k < n:
            a, b = np.array(pts[k]), np.array(pts[k + 1])
            seg.append(tuple(a + (b - a) * (upto - k)))
        if len(seg) > 1:
            d.line(seg, fill=col + (255,), width=max(3, S // 200))
        lc = tuple(int(v * 0.7 + 255 * 0.3) for v in col)
        for x, y, _ in beacons:
            _sparkle(d, c + x * R, c + y * R, S * 0.022, lc)
    im = _glow_layer(im, VIOLET, S / 70, 2.4)
    im = im.rotate(-((tl.BLACKOUT[0] + lt) * TWIN_SPIN) % 360, resample=Image.BICUBIC)
    paste_center(canvas, im, W / 2, H / 2, 1.0, 1.0)


ROSE_MAX = 1.10          # largest pulse scale used below; the window stays inside the frame even then


def draw_rose(canvas, t, alpha, scale=1.0):
    """Rose window (mandala) centred in frame; at ROSE_MAX it still leaves an 8% margin."""
    if alpha <= 0.01:
        return
    base = min(W, H) * (1 - 2 * FIT_MARGIN) / ROSE_MAX
    if MANDALA == "glass":
        rw = rose_window(base)
        im = rw.rotate((t * 6) % 360, resample=Image.BILINEAR)
        paste_center(canvas, im, W / 2, H / 2, min(scale, ROSE_MAX), clamp(alpha))
        return
    a = clamp(alpha * 1.6, 0, 0.95)       # line art needs more presence than filled glass
    spin = max(0.0, t - tl.OUTRO[0]) ** 2 * 6.0      # accelerate through the finale
    if MANDALA == "merkaba":
        draw_merkaba(canvas, t, a, scale)
        return
    if MANDALA in TWIN:
        draw_twin(canvas, t, a, scale, MANDALA)
        return
    if MANDALA.startswith("seal"):
        imgs = seal_layers(int(base), SEAL_VARIANT)
        n_off = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t) if in_range(t, tl.BUILD) else 0
        g = seal_glow(t)
        aa = clamp(a + 0.5 * g, 0, 1)
        for i, im0 in enumerate(imgs):
            if i < n_off:      # the seal opens one ring per count
                continue
            im = im0.rotate(seal_angle(t, i), resample=Image.BICUBIC)
            paste_center(canvas, im, W / 2, H / 2, min(scale * (1 + 0.05 * g), ROSE_MAX), aa)
        pcs = seal_pieces(int(base * (0.877 if SEAL_VARIANT else 1.0)))   # match the padded variant scale
        for i, pc in enumerate(pcs):  # emblem always on top of the rings
            if i < n_off:
                continue
            paste_center(canvas, pc.rotate(seal_angle(t, i), resample=Image.BICUBIC), W / 2, H / 2,
                         min(scale * (1 + 0.05 * g), ROSE_MAX), aa)
        if g > 0.02:           # the locked emblem glows
            full = Image.new("RGBA", pcs[0].size, (0, 0, 0, 0))
            for pc in pcs:
                full.alpha_composite(pc)
            halo = full.getchannel("A").filter(ImageFilter.GaussianBlur(base / 60))
            gl = Image.new("RGBA", halo.size, (255, 255, 255, 0))
            gl.putalpha(halo.point(lambda v: int(min(255, v * 1.5) * g)))
            paste_center(canvas, gl, W / 2, H / 2, min(scale, ROSE_MAX), 1.0)
        return
    layers = mandala_layers(MANDALA, int(base))
    if in_range(t, tl.BUILD):   # one layer switches off on every count: 3 -> outer, 2 -> middle, 1 -> centre
        n_count = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t)
        layers = layers[n_count:]
    for layer, speed in layers:
        im = layer.rotate((t * speed + spin * speed) % 360, resample=Image.BILINEAR)
        paste_center(canvas, im, W / 2, H / 2, min(scale, ROSE_MAX), a)


def god_rays(t, intensity):
    """Golden light shafts pouring down from above (half res, additive)."""
    if intensity <= 0.01:
        return None
    sw, sh = W // 2, H // 2
    im = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(im)
    ox, oy = sw * 0.5, -sh * 0.25
    for i in range(9):
        base = (i - 4) * 0.16 + 0.05 * math.sin(t * 0.5 + i * 1.3)
        wdt = 0.035 + 0.025 * (0.5 + 0.5 * math.sin(t * 0.8 + i * 2.1))
        L = sh * 1.6
        a0, a1 = math.pi / 2 + base - wdt, math.pi / 2 + base + wdt
        lum = int(150 + 100 * math.sin(t * 1.1 + i))
        d.polygon([(ox, oy), (ox + math.cos(a0) * L, oy + math.sin(a0) * L), (ox + math.cos(a1) * L, oy + math.sin(a1) * L)],
                  fill=max(0, lum))
    im = im.filter(ImageFilter.GaussianBlur(sh * 0.03))
    fall = np.linspace(1.0, 0.25, sh, dtype=np.float32)[:, None]   # brighter at the top
    a = np.asarray(im, np.float32) * fall
    full = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
    return full[..., None] / 255.0 * np.array(WARM((255, 215, 150)), np.float32) * intensity


def gold_dust(t, intensity, n=110):
    if intensity <= 0.01:
        return None
    sw, sh = W // 2, H // 2
    im = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(im)
    for i in range(n):
        speed = 0.04 + hashf(i, 31) * 0.08
        y = (1.1 - ((t * speed + hashf(i, 32)) % 1.2)) * sh
        x = (hashf(i, 33) + 0.03 * math.sin(t * (0.6 + hashf(i, 34)) + i)) * sw
        r = 0.6 + hashf(i, 35) * 1.8
        tw = 0.5 + 0.5 * math.sin(t * (2 + 3 * hashf(i, 36)) + i)
        d.ellipse([x - r, y - r, x + r, y + r], fill=int(255 * tw))
    im = im.filter(ImageFilter.GaussianBlur(1.0))
    full = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32)
    return full[..., None] / 255.0 * np.array([255, 210, 130], np.float32) * intensity


@lru_cache(24)
def halo_img(radius):
    R = int(radius)
    S = R * 3
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    c = S / 2
    w = max(3, R // 14)
    d.ellipse([c - R, c - R * 0.92, c + R, c + R * 0.92], outline=255, width=w)
    glow = im.filter(ImageFilter.GaussianBlur(R * 0.12)).point(lambda v: min(255, int(v * 2.2)))
    disk = Image.new("L", (S, S), 0)
    ImageDraw.Draw(disk).ellipse([c - R * 0.95, c - R * 0.87, c + R * 0.95, c + R * 0.87], fill=60)
    disk = disk.filter(ImageFilter.GaussianBlur(R * 0.3))
    a = ImageChops.add(ImageChops.add(im, glow), disk)
    out = Image.new("RGBA", (S, S), GOLD + (0,))
    out.putalpha(a)
    core = Image.new("RGBA", (S, S), (255, 245, 220, 0))
    core.putalpha(im)
    out.alpha_composite(core)
    return out


HALOS = False     # head halos switched off (client preference); the rest of --sacred stays


def draw_halo(canvas, cx, cy, radius, alpha=1.0, t=0.0):
    if not (SACRED and HALOS) or alpha <= 0.01:
        return
    if FIT is not None:
        FIT.append(("h", cx, cy, radius, alpha, t))
        return
    pulse = 1.0 + 0.03 * math.sin(t * 3)
    paste_center(canvas, halo_img(int(radius)), cx, cy, pulse, alpha)


# ------------------------------------------------------------- layout
def L():
    """Layout numbers that differ between 16:9 and 9:16."""
    if VERTICAL:
        return dict(
            solo_h=H * 0.66, solo_base=H * 0.78, duo_h=H * 0.58, duo_base=H * 0.70,
            duo_dx=W * 0.24, name=W * 0.20, logo=W * 0.095, big_bg=W * 0.42,
            close_h=H * 1.25, close_top=H * 0.06, cnt=W * 0.7, panel_h=H * 0.24,
            face_solo=W * 0.095, eye_solo=H * 0.26, face_pair=W * 0.085, eye_pair=H * 0.33,
            face_close=W * 0.17, eye_close=H * 0.22) if H > W * 1.2 else dict(
            # square 1:1 (portrait family, but titles and logos smaller so the bottom HUD stays clear)
            solo_h=H * 0.66, solo_base=H * 0.78, duo_h=H * 0.74, duo_base=H * 0.86,
            duo_dx=W * 0.24, name=W * 0.15, logo=W * 0.072, big_bg=W * 0.42,
            close_h=H * 1.25, close_top=H * 0.06, cnt=W * 0.6, panel_h=H * 0.24,
            face_solo=W * 0.095, eye_solo=H * 0.26, face_pair=W * 0.056, eye_pair=H * 0.29,
            face_close=W * 0.17, eye_close=H * 0.22)
    return dict(
        solo_h=H * 1.25, solo_base=H * 1.29, duo_h=H * 1.12, duo_base=H * 1.18,
        duo_dx=W * 0.17, name=H * 0.17, logo=H * 0.105, big_bg=H * 0.42,
        close_h=H * 2.0, close_top=H * 0.03, cnt=H * 0.62, panel_h=H * 0.26,
        face_solo=H * 0.105, eye_solo=H * 0.32,
        # NEO: ONE scale for every two-person shot (build, countdown, awakening, drop, outro)
        face_pair=H * (PAIR_FACE if NEO else 0.10), eye_pair=H * (PAIR_EYE if NEO else 0.33),
        face_close=H * 0.15, eye_close=H * 0.30)



# ------------------------------------------------------------- countdown numerals (--countdown)
CD_COL = {"3": CYAN, "2": PINK, "1": VIOLET, "0": GOLD}


def WARM(c):
    """Warm/gold colours read as pop: in the --neo cut they become cool white-cyan."""
    return (180, 220, 255) if NEO else c


@lru_cache(None)
def _glyph_mask(label, size, font_name="RussoOne.ttf", stroke=0):
    f = font(font_name, size)
    pad = int(size * 0.6)
    bb = f.getbbox(label, stroke_width=stroke)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), label, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    return m


def _outline(mask, width):
    grow = mask.filter(ImageFilter.MaxFilter(width * 2 + 1))
    shrink = mask.filter(ImageFilter.MinFilter(3))
    return ImageChops.subtract(grow, shrink)


def _colorize(alpha, color):
    im = Image.new("RGBA", alpha.size, color + (0,))
    im.putalpha(alpha)
    return im


def _glow(alpha, color, r, boost=2.0):
    a = alpha.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * boost)))
    return _colorize(a, color)


@lru_cache(None)
def countdown_glyph(label, size, style):
    """Static artwork for one countdown numeral (cached); animation is applied by the caller."""
    size = int(size)
    col = CD_COL[label]
    if style == "neon":
        m = _glyph_mask(label, size)
        o1 = _outline(m, max(2, size // 70))
        inner = _outline(m.filter(ImageFilter.MinFilter(max(3, size // 18) | 1)), max(1, size // 120))
        out = _glow(o1, col, size / 18, 2.6)
        out.alpha_composite(_glow(o1, col, size / 60, 2.0))
        out.alpha_composite(_colorize(o1, tuple(int(c * 0.4 + 255 * 0.6) for c in col)))
        out.alpha_composite(_colorize(inner.point(lambda v: v * 0.8), WHITE))
        return out
    if style == "hud":
        m = _glyph_mask(label, int(size * 0.62))
        S = int(size * 1.5)
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        c = S / 2
        ring = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(ring)
        lw = max(2, S // 160)
        for r in (0.46, 0.40):
            d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], outline=255, width=lw)
        for i in range(60):
            a = i * math.tau / 60
            r0, r1 = (0.36, 0.40) if i % 5 == 0 else (0.38, 0.40)
            d.line([(c + math.cos(a) * r0 * S, c + math.sin(a) * r0 * S),
                    (c + math.cos(a) * r1 * S, c + math.sin(a) * r1 * S)], fill=255, width=lw)
        for k in range(4):   # corner brackets
            a = k * math.pi / 2 + math.pi / 4
            x, y = c + math.cos(a) * 0.49 * S, c + math.sin(a) * 0.49 * S
            sx, sy = (1 if math.cos(a) < 0 else -1), (1 if math.sin(a) < 0 else -1)
            d.line([(x, y), (x + sx * 0.08 * S, y)], fill=255, width=lw * 2)
            d.line([(x, y), (x, y + sy * 0.08 * S)], fill=255, width=lw * 2)
        out.alpha_composite(_glow(ring, col, S / 120, 2.0))
        out.alpha_composite(_colorize(ring, tuple(int(v * 0.5 + 127) for v in col)))
        g = Image.new("L", (S, S), 0)
        g.paste(m, (int(c - m.width / 2), int(c - m.height / 2)))
        num = _glow(g, col, S / 50, 2.2)
        num.alpha_composite(_colorize(g, WHITE))
        return out, num
    if style == "sacred":
        m = _glyph_mask(label, int(size * 0.8), "Anton.ttf")
        S = int(size * 1.6)
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        c = S / 2
        geo = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(geo)
        lw = max(2, S // 220)
        rf = 0.13 * S
        for i in range(6):   # flower-of-life petals
            a = i * math.tau / 6
            x, y = c + math.cos(a) * rf, c + math.sin(a) * rf
            d.ellipse([x - rf, y - rf, x + rf, y + rf], outline=150, width=lw)
        for r in (0.27, 0.30, 0.44):
            d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], outline=220, width=lw)
        for i in range(24):  # rays
            a = i * math.tau / 24
            r0, r1 = 0.31, (0.43 if i % 2 == 0 else 0.38)
            d.line([(c + math.cos(a) * r0 * S, c + math.sin(a) * r0 * S),
                    (c + math.cos(a) * r1 * S, c + math.sin(a) * r1 * S)], fill=200, width=lw)
        out.alpha_composite(_glow(geo, GOLD, S / 140, 1.6))
        out.alpha_composite(_colorize(geo, WARM((255, 225, 160))))
        g = Image.new("L", (S, S), 0)
        g.paste(m, (int(c - m.width / 2), int(c - m.height / 2)))
        edge = _outline(g, max(2, size // 60))
        num = _glow(g, GOLD, S / 40, 1.8)
        num.alpha_composite(_colorize(g, (255, 248, 230)))
        num.alpha_composite(_colorize(edge, GOLD))
        return out, num
    return text_img(label, "Anton.ttf", size, WHITE, GOLD if SACRED else (PINK if label == "1" else CYAN))


def draw_countdown(canvas, label, size, x, y, lt, alpha=1.0):
    """Animated numeral: slam-in for every style, plus a per-style flourish."""
    style = COUNTDOWN
    im = countdown_glyph(label, int(size), style)
    sc = 1.5 - 0.5 * back_out(lt / 0.18)
    if style == "neon":
        flick = 1.0 if lt > 0.12 else (1.0 if hashf(int(lt * 90), 3) > 0.35 else 0.25)   # tube flicker on
        paste_center(canvas, im, x, y, 1.0 + 0.15 * (1 - back_out(lt / 0.12)), alpha * flick)
    elif style == "hud":
        ring, num = im
        sc_h = 1.25 - 0.25 * back_out(lt / 0.15)
        paste_center(canvas, ring.rotate(-lt * 220, resample=Image.BILINEAR), x, y, sc_h, alpha)
        paste_center(canvas, num, x, y, sc_h, alpha)
        im = ring
        # lock-on sweep arc that shrinks each count
        n = {"3": 0.75, "2": 0.5, "1": 0.25, "0": 1.0}[label]
        S = im.width
        arc = Image.new("L", (S, S), 0)
        ImageDraw.Draw(arc).arc([S * 0.06, S * 0.06, S * 0.94, S * 0.94], -90, -90 + 360 * n * clamp(lt / 0.2),
                                fill=255, width=max(4, S // 60))
        a_im = _glow(arc, CD_COL[label], S / 90, 2.4)
        a_im.alpha_composite(_colorize(arc, WHITE))
        paste_center(canvas, a_im, x, y, 1.25 - 0.25 * back_out(lt / 0.15), alpha)
    elif style == "sacred":
        geo, num = im
        paste_center(canvas, geo.rotate(lt * 25, resample=Image.BILINEAR), x, y, sc * (1 + 0.04 * lt), alpha)
        paste_center(canvas, num, x, y, sc * (1 + 0.04 * lt), alpha)
    else:
        paste_center(canvas, im, x, y, sc, alpha)


# ------------------------------------------------------------- finale (outro)
_b, _s16 = tl.BEAT, tl.BEAT / 4
BELL_TIMES = [tl.OUTRO[0] + x for x in (_b, 2 * _b, 2 * _b + _s16, 2 * _b + 2 * _s16,
                                         4 * _b, 4 * _b + _s16, 4 * _b + 2 * _s16)]   # matches music.sacred_ending
FINAL_NOTE = BELL_TIMES[-1]
FINAL_HIT = tl.T(15, 2)                            # bright "ta-da" (matches music.FINAL_HIT)
IRIS = (FINAL_NOTE + 0.45, FINAL_NOTE + 1.15)     # (old closing iris, no longer used by --sacred)
TXT_FINAL = "THE SHOW BEGINS"


def confetti(arr, t):
    """Colourful confetti bursting from the centre on the final hit, then fluttering down."""
    dt = t - FINAL_HIT
    if dt < 0:
        return arr
    sw, sh = W // 2, H // 2
    im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = [CYAN, PINK, GOLD, VIOLET, WHITE, (120, 255, 170)]
    for i in range(220):
        ang = hashf(i, 51) * math.tau
        v = (0.35 + hashf(i, 52) * 0.9) * sh * 1.6
        drag = 1 - math.exp(-dt * 3.2)
        x = sw / 2 + math.cos(ang) * v * drag / 3.2
        y = sh * 0.45 + math.sin(ang) * v * drag / 3.2 + 0.5 * sh * 0.9 * dt * dt
        x += math.sin(dt * 6 + i) * 6
        sz = 4 + hashf(i, 53) * 6
        rot = dt * (4 + 8 * hashf(i, 54)) + i
        flip = abs(math.cos(dt * (5 + 6 * hashf(i, 55)) + i))      # paper turning over
        dx, dy = math.cos(rot) * sz, math.sin(rot) * sz * 0.55 * (0.3 + 0.7 * flip)
        col = cols[i % len(cols)]
        d.polygon([(x - dx, y - dy), (x + dy, y - dx * 0.4), (x + dx, y + dy), (x - dy, y + dx * 0.4)],
                  fill=col + (int(255 * (0.55 + 0.45 * flip)),))
    full = im.resize((W, H), Image.BILINEAR)
    a = np.asarray(full, np.float32)
    al = a[..., 3:4] / 255.0
    return arr * (1 - al) + a[..., :3] * al


@lru_cache(None)
def _title_band():
    """Soft horizontal band covering the logo + 'THE SHOW BEGINS' (1 = protect)."""
    lsz = L()["logo"] * 1.35
    y0, y1 = H / 2 - lsz * 0.75, H / 2 + lsz * 1.45
    yy = np.arange(H, dtype=np.float32)
    soft = lsz * 0.5
    band = np.clip((yy - (y0 - soft)) / soft, 0, 1) * np.clip(((y1 + soft) - yy) / soft, 0, 1)
    return band[:, None, None]


def hope_light(arr, t):
    """Light of hope after the final hit: a slowly turning sunburst, a horizontal lens flare and
    warm orbs of light drifting upwards (replaces the confetti)."""
    dt = t - FINAL_HIT
    if dt < 0:
        return arr
    p = clamp(dt / (tl.DURATION - FINAL_HIT))
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh / 2
    # sunburst rays from the centre
    rays = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(rays)
    Rr = math.hypot(sw, sh)
    rot = dt * 0.35
    n = 24
    for i in range(n):
        a0 = rot + i * math.tau / n
        wa = math.tau / n * (0.18 + 0.12 * (i % 2))
        d.polygon([(cx, cy), (cx + math.cos(a0 - wa) * Rr, cy + math.sin(a0 - wa) * Rr),
                   (cx + math.cos(a0 + wa) * Rr, cy + math.sin(a0 + wa) * Rr)], fill=255 if i % 2 == 0 else 150)
    rays = rays.filter(ImageFilter.GaussianBlur(sh * 0.025))
    yy, xx = np.ogrid[:sh, :sw]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / sh
    reach = 0.15 + 1.1 * ease_out(clamp(dt / 0.6), 2)
    fall = np.clip(1 - dist / reach, 0, 1) ** 1.5
    a = np.asarray(rays, np.float32) * fall * (0.55 + 0.25 * p)
    # horizontal anamorphic flare through the centre
    flare = np.exp(-((yy - cy) / (2.5 + 2 * p)) ** 2) * np.exp(-np.abs(xx - cx) / (sw * (0.15 + 0.35 * ease_out(clamp(dt / 0.4)))))
    a = a + flare * 255 * 0.9
    out = arr + _half_to_full(a, (255, 228, 175))
    # warm orbs of light (bokeh) rising gently
    orb = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(orb)
    for i in range(60):
        r0 = hashf(i, 61) * sh * 0.45
        ang = hashf(i, 62) * math.tau
        x = cx + math.cos(ang) * r0 + math.sin(dt * 1.5 + i) * 6
        y = cy + math.sin(ang) * r0 * 0.7 - dt * (20 + 40 * hashf(i, 63))
        rr = 3 + hashf(i, 64) * 9
        al = clamp(dt / 0.3) * (0.4 + 0.6 * hashf(i, 65)) * (0.6 + 0.4 * math.sin(dt * 4 + i))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=int(200 * al))
    orb = orb.filter(ImageFilter.GaussianBlur(2.5))
    light = out - arr + _half_to_full(np.asarray(orb, np.float32), (255, 215, 160))
    band = _title_band()
    arr = arr * (1 - 0.35 * band * clamp(dt / 0.3))        # gently darken behind the title for contrast
    return arr + light * (1 - 0.75 * band)


def hope_glow(arr, t):
    """Warm light blooming from the centre after the hit (the doors of the show opening)."""
    dt = t - FINAL_HIT
    if dt < 0:
        return arr
    p = clamp(dt / (tl.DURATION - FINAL_HIT))
    yy, xx = np.ogrid[:H, :W]
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
    glow = np.exp(-(d / (0.12 + 0.35 * ease_out(p, 2))) ** 2)[..., None]
    col = np.array([255, 225, 170], np.float32)
    return arr + glow * col * (0.22 + 0.22 * p) * (1 - 0.7 * _title_band()) + 255 * 0.45 * decay(dt, 0.12)


def _tri_pts(cx, cy, r, rot, sx=1.25):
    return [(cx + r * sx * math.cos(rot + k * math.tau / 3), cy + r * math.sin(rot + k * math.tau / 3)) for k in range(3)]


CALM_OUTRO = True


def finale_neo(t):
    """Cool ending: angular triangle shockwaves on the bell notes (rotated / offset so two never
    lock into a star), then one big triangle punching through the logo + laser blades."""
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh / 2
    out = np.zeros((H, W, 3), np.float32)
    cols = [CYAN, PINK, VIOLET, CYAN, PINK, VIOLET, CYAN]
    cyc, Rm = cy, fxlib.tri_rmax(cx, cy, sw, sh)
    Rout = math.hypot(sw, sh) * 1.2
    T_COL = BELL_TIMES[-1] - 0.32                     # collapse starts ~a third of a second before the last note
    dt = t - FINAL_NOTE
    for g, fr in enumerate((0.5, 0.75, 1.0)):     # bells 1-3: each triangle flies back in and lands upright
        tb = BELL_TIMES[g]
        q = (t - tb) / 0.55
        if q <= 0:
            continue
        L = FXL(sw, sh)
        if dt >= 0:                                  # BURST: the charged point releases the neon triangles
            if g == 0:
                nb = fxlib.neon_cross_drop(cx, cyc, sw, sh, dt + 0.02)      # same crossing burst as the drop
                if nb is not None:
                    out += nb
            continue
        if t >= T_COL:                               # COLLAPSE: shrink to a point behind the logo, charging
            c = ease_in(clamp((t - T_COL) / (FINAL_NOTE - T_COL)), 3)
            r = Rm * fr * (1 - c) + sh * 0.012
            L.draw.line(fxlib.tri_closed(cx, cyc, r, 0.0), fill=int(150 + 105 * c), width=2, joint="curve")
            out += _half_to_full(L.arr() * (1.0 + 1.5 * c) + L.blur(4).arr() * (1.2 + 2.5 * c), fxlib.TRI_COLS[g])
            continue
        for tr_ in range(4):
            qq = clamp(q - 0.05 * tr_)
            if qq <= 0:
                continue
            e = 1 - (1 - qq) ** 3
            r = Rout + (Rm * fr - Rout) * e
            ang = -240 * (1 - e)                        # two thirds of a turn, landing exactly upright
            al = (1.0, 0.4, 0.2, 0.1)[tr_] * (0.65 if qq >= 1 else 1.0)
            if tr_ and qq >= 1:
                continue
            L.draw.line(fxlib.tri_closed(cx, cyc, r, ang), fill=int(230 * al), width=2, joint="curve")
        pulse = sum(decay(t - b, 0.12) for b in BELL_TIMES[3:-1] if t >= b)
        out += _half_to_full(L.arr() * (1.0 + 0.8 * pulse) + L.blur(4).arr() * (1.2 + pulse), fxlib.TRI_COLS[g])
    if T_COL <= t < FINAL_NOTE:                      # the charged point of light
        c = ease_in(clamp((t - T_COL) / (FINAL_NOTE - T_COL)), 2)
        P = FXL(sw, sh)
        rr = sh * (0.004 + 0.012 * c)
        P.draw.ellipse([cx - rr, cyc - rr, cx + rr, cyc + rr], fill=255)
        out += _half_to_full(P.blur(1).arr() + P.blur(8).arr() * 2.5 * c, (235, 245, 255))
    if 0 <= dt:
        # laser blades: an X and a vertical blade shoot out from the logo to the frame edges
        fade = 1 - clamp((dt - 0.2) / 1.2)
        reach = ease_out(clamp(dt / 0.12), 2) * math.hypot(sw, sh)
        for ang, col in ((math.radians(-27), CYAN), (math.radians(27), PINK), (math.radians(90), (235, 245, 255))):
            B = FXL(sw, sh)
            db = B.draw
            dx, dy = math.cos(ang) * reach, math.sin(ang) * reach
            db.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=255, width=3)
            for o in (-6, 6):
                ox, oy = -math.sin(ang) * o, math.cos(ang) * o
                db.line([(cx - dx + ox, cy - dy + oy), (cx + dx + ox, cy + dy + oy)], fill=110, width=1)
            b = B.arr()
            bg = B.blur(6).arr()
            out += _half_to_full((b * 1.2 + bg * 2.0) * fade, col)
    return out


def finale_fx(t):
    """Light ripples on every bell note, then a pillar of light on the final note (additive)."""
    if t < tl.OUTRO[0] or not SACRED:
        return None
    if NEO:
        return finale_neo(t)                              # triangle finale (restored)
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh / 2
    out = np.zeros((H, W, 3), np.float32)
    cols = [CYAN, PINK, GOLD, VIOLET, CYAN, PINK, GOLD]
    for k, tb in enumerate(BELL_TIMES):
        q = (t - tb) / 0.9
        if 0 < q < 1:
            ring = Image.new("L", (sw, sh), 0)
            r = sh * 0.12 + sh * 0.75 * ease_out(q, 2)
            ImageDraw.Draw(ring).ellipse([cx - r, cy - r, cx + r, cy + r], outline=int(230 * (1 - q)),
                                         width=max(2, int(sh * 0.012 * (1 - q) + 2)))
            ring = ring.filter(ImageFilter.GaussianBlur(2 + 4 * q))
            out += _half_to_full(np.asarray(ring, np.float32) * 1.5, cols[k])
    dt = t - FINAL_NOTE
    if 0 <= dt < 1.4:
        # pillar of light from the heavens onto the logo
        col = np.zeros((sh, sw), np.float32)
        xs = np.arange(sw) - cx
        width = sw * (0.02 + 0.06 * ease_out(dt / 0.25)) * (1 - 0.5 * clamp(dt / 1.4))
        prof = np.exp(-(xs / max(1.0, width)) ** 2)
        reach = clamp(dt / 0.18)                         # beam drops from the top in ~0.2 s
        ys = np.arange(sh)[:, None]
        mask = (ys <= cy + sh * 0.1 + (sh * 0.6) * (reach - 1) + sh * 0.0).astype(np.float32)
        col = prof[None, :] * mask * 255 * (1 - clamp((dt - 0.3) / 1.1)) * 1.2
        out += _half_to_full(col, WARM((255, 235, 190)))
        # golden sparks rising from the logo
        sp = Image.new("L", (sw, sh), 0)
        d = ImageDraw.Draw(sp)
        for i in range(120):
            life = 0.7 + hashf(i, 41) * 0.9
            q = dt / life
            if q >= 1:
                continue
            ang = -math.pi / 2 + (hashf(i, 42) - 0.5) * 2.2
            v = (0.2 + hashf(i, 43) * 0.6) * sh
            x = cx + math.cos(ang) * v * q * 1.2
            y = cy + math.sin(ang) * v * q * 1.4 - q * q * sh * 0.1
            rr = 1 + 2.5 * (1 - q)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=int(255 * (1 - q)))
        out += _half_to_full(np.asarray(sp.filter(ImageFilter.GaussianBlur(1.2)), np.float32) * 1.3, WARM((255, 215, 140)))
    return out


def iris(arr, t):
    """Close the picture down to a glowing circle, then to a single point of light."""
    p = clamp((t - IRIS[0]) / (IRIS[1] - IRIS[0]))
    if p <= 0:
        return arr
    R0 = math.hypot(W, H) / 2
    r = R0 * (1 - ease_in(p, 2))
    yy, xx = np.ogrid[:H, :W]
    d = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2)
    mask = np.clip((r - d) / 6 + 0.5, 0, 1)[..., None]
    edge = np.exp(-((d - r) / (6 + 14 * (1 - p))) ** 2)[..., None]
    col = np.array(GOLD, np.float32) * 0.6 + np.array(CYAN, np.float32) * 0.4
    out = arr * mask + edge * col * 1.4
    # the last point of light: a 4-point star that twinkles out
    if p >= 1:
        q = clamp((t - IRIS[1]) / (tl.DURATION - IRIS[1]))
        star = np.exp(-(np.abs(xx - W / 2) / 3.0)) * np.exp(-np.abs(yy - H / 2) / (60 * (1 - q) + 2)) \
             + np.exp(-(np.abs(yy - H / 2) / 3.0)) * np.exp(-np.abs(xx - W / 2) / (90 * (1 - q) + 2)) \
             + np.exp(-(d / (10 * (1 - q) + 1)) ** 2) * 2
        out = out + star[..., None] * np.array([255, 240, 210], np.float32) * (1 - q) * 1.2
    return out


# ------------------------------------------------------------- drop explosion
def _half_to_full(a_half, color):
    if a_half.shape[:2] == (H, W):          # already full resolution (supersampled FX layer)
        return fxlib.colorize(a_half, color)
    im = Image.fromarray(np.clip(a_half, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32)[..., None] / 255.0 * np.array(color, np.float32)


def charge_fx(lt, length):
    """Blackout beat (the countdown '0'): streaks burst OUT of the 0 instantly, in time with the hit,
    then the core of light swells towards the drop."""
    p = clamp(lt / length)
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh / 2
    streak = FXL(sw, sh)
    d = streak.draw
    R = math.hypot(sw, sh) * 0.62
    for i in range(110):
        ang = hashf(i, 11) * math.tau
        speed = 2.2 + 2.0 * hashf(i, 12)
        q = ease_out(clamp(lt * speed / 0.45), 2)             # 0 = at the 0, 1 = off screen
        if q >= 1:
            continue
        r1 = R * q
        r0 = max(0.0, r1 - R * (0.10 + 0.25 * (1 - q)))
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        d.line([(x0, y0), (x1, y1)], fill=int(255 * (1 - q * 0.6)), width=2 + int(2 * (1 - q)))
    core = FXL(sw, sh)
    rad = 6 + sh * 0.18 * p ** 2
    if NEO:     # a sharp vertical diamond of light instead of a round orb
        core.draw.polygon([(cx, cy - rad * 1.6), (cx + rad * 0.55, cy), (cx, cy + rad * 1.6), (cx - rad * 0.55, cy)], fill=255)
    else:
        core.draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=255)
    core = core.blur(rad * (0.22 if NEO else 0.6) + 4)
    a = streak.blur(1.2).arr()
    c = core.arr() * (0.5 + 0.8 * p)
    col = (np.array(CYAN, np.float32) * (1 - p) + np.array(PINK, np.float32) * p)
    flash = 255 * 0.55 * decay(lt, 0.05)                       # bright pop exactly on the '0'
    return _half_to_full(a, (210, 235, 255)) + _half_to_full(c, tuple(col * 0.4 + 150)) + flash


def tri_tunnel(t):
    """Triangle gates rush from the vanishing point toward the camera, one per kick, each spinning a
    third-turn on its way out of the frame (drawn behind the people)."""
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh * 0.45
    L = FXL(sw, sh)
    d = L.draw
    Rout = math.hypot(sw, sh) * 1.2
    drew = False
    for i, k in enumerate(tl.KICKS):
        q = (t - k) / (tl.BEAT * 2.2)                 # each gate lives a little over two beats
        if not 0 <= q < 1 or k < tl.DROP[0]:
            continue
        r = sh * 0.03 + Rout * q ** 2.2              # accelerates toward the viewer
        a = int(200 * min(1.0, q * 6) * (1 - q) ** 0.6)
        d.line(fxlib.tri_closed(cx, cy, r, fxlib.twist(q)), fill=a, width=2, joint="curve")
        drew = True
    if not drew:
        return None
    col = fxlib.TRI_COLS[int((t - tl.DROP[0]) / tl.BEAT) % 3]
    return _half_to_full(L.arr() * 0.9 + L.blur(4).arr() * 1.2, col) * 0.75


def drop_fx(dt):
    """Explosion at the drop: shockwave rings, rotating light burst, spark spray."""
    if dt < 0 or dt > 1.6:
        return None
    sw, sh = W // 2, H // 2
    cx, cy = sw / 2, sh * 0.48
    Rmax = math.hypot(sw, sh) * 0.75
    out = np.zeros((H, W, 3), np.float32)
    # shockwave rings (cyan, white, pink, staggered)
    rings = ((0.0, WHITE), (0.03, GOLD if SACRED else CYAN), (0.06, PINK), (0.09, CYAN))
    if NEO:
        rings = ((0.0, fxlib.TRI_COLS[0]), (0.04, fxlib.TRI_COLS[1]), (0.08, fxlib.TRI_COLS[2]))
    if NEO:                                           # neon triangle burst (charge -> spin -> blast + trails)
        nb = fxlib.neon_cross_drop(cx, cy, sw, sh, dt + 0.02)      # the lead-in's crossing, stronger
        if nb is not None:
            out += nb
        rings = ()
    for k, (delay, col) in enumerate(rings if (SACRED and not NEO) else rings[:3]):
        q = (dt - delay) / 0.32          # rings fly out fast (was 0.75 s)
        if delay == 0.0 and dt >= 0:
            q = max(q, 0.0)
        if 0 <= q < 1:
            ring = FXL(sw, sh)
            r = Rmax * (0.22 + 0.78 * ease_out(q, 3))   # born already big: visible on the very first frame
            wdt = max(2, int(sh * 0.05 * (1 - q)))
            if NEO:     # twist burst: spin a third-turn while blasting out of the frame, with a light trail
                Rout = math.hypot(sw, sh) * 1.15
                for tr_ in range(4):
                    qq = clamp(q - 0.06 * tr_)
                    if qq <= 0:
                        continue
                    rr = sh * 0.06 + Rout * qq ** 1.5
                    ring.draw.line(fxlib.tri_closed(cx, cy, rr, fxlib.twist(qq)),
                                   fill=int(255 * (1 - qq) ** 0.8 * (1.0, 0.45, 0.25, 0.12)[tr_]),
                                   width=max(2, wdt * (0.5 if tr_ == 0 else 0.25)), joint="curve")
            else:
                ring.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=int(255 * (1 - q)), width=wdt)
            ring = ring.blur(3 + 6 * q)
            out += _half_to_full(ring.arr() * 1.6, col)
    # radial light burst
    if dt < 1.1:
        rays = FXL(sw, sh)
        d = rays.draw
        rot = dt * 0.8
        n = 18
        for i in range(n):
            a0 = rot + i * math.tau / n
            a1 = a0 + math.tau / n * 0.35
            d.polygon([(cx, cy), (cx + math.cos(a0) * Rmax * 1.5, cy + math.sin(a0) * Rmax * 1.5),
                       (cx + math.cos(a1) * Rmax * 1.5, cy + math.sin(a1) * Rmax * 1.5)], fill=255)
        rays = rays.blur(8)
        out += _half_to_full(rays.arr() * 0.55 * (1 - dt / 1.1) ** 2, (180, 220, 255))
    # spark spray
    sp = FXL(sw, sh)
    d = sp.draw
    for i in range(220):
        ang = hashf(i, 21) * math.tau
        v = (0.35 + hashf(i, 22) * 1.1) * Rmax
        life = 0.6 + hashf(i, 23) * 0.9
        q = dt / life
        if q >= 1:
            continue
        dist = v * (1 - (1 - q) ** 3) * 0.9
        x, y = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist + 60 * q * q
        tail = 0.06 * v * (1 - q)
        d.line([(x, y), (x - math.cos(ang) * tail, y - math.sin(ang) * tail)],
               fill=int(255 * (1 - q)), width=1 + int(2 * (1 - q)))
    out += _half_to_full(sp.blur(0.8).arr() * 1.4, (255, 235, 200))
    return out


# ------------------------------------------------------------- frame
CUR_T = [0.0]


# ------------------------------------------------------------- Night Transit V3 background plate
TRANSIT_SRC = ROOT / "assets/bg/night_transit_v3.mp4"
TRANSIT_DIR = ROOT / "assets/bg/frames_v3g"         # graded by src/grade_plate.py (no yellow, glowing windows, sky), git-ignored
TR_FPS, TR_LOOP, TR_XF = 30, 14.5, 0.5             # loop period with a 0.5 s crossfade at the seam


def _transit_speed(t):
    """Playback speed of the plate: cruise -> accelerate with the snare roll -> freeze -> rush."""
    if t < tl.BUILD[0]:
        burst = sum(math.exp(-((t - c) / 0.22) ** 2) for c in (8 * tl.BEAT, tl.GANMA[0], tl.PEACH[0]))
        return 0.55 + 5.5 * burst          # rush through an arch on each section change, then settle
    if t < tl.BLACKOUT[0]:
        p = (t - tl.BUILD[0]) / (tl.BLACKOUT[0] - tl.BUILD[0])
        return 0.55 + 3.2 * p ** 2
    if t < tl.DROP[0]:
        return 0.0
    if t < tl.OUTRO[0]:
        return 1.6 + 1.6 * decay(tl.last_event(t, tl.KICKS), 0.12) + 2.0 * decay(t - tl.DROP[0], 0.5)
    p = (t - tl.OUTRO[0]) / (tl.DURATION - tl.OUTRO[0])
    return max(0.0, 0.8 * (1 - p) ** 2)


@lru_cache(None)
def _transit_table():
    dt = 1 / 600
    n = int(tl.DURATION / dt) + 2
    s = np.zeros(n)
    for i in range(1, n):
        s[i] = s[i - 1] + _transit_speed(i * dt) * dt
    return s, dt


@lru_cache(4)        # small: source frames are big and each worker has its own cache
def _transit_frame(i):
    i = int(i) % int(15 * TR_FPS)
    f = TRANSIT_DIR / f"f_{i + 1:04d}.jpg"
    return np.asarray(Image.open(f).convert("RGB"), np.uint8)      # native 2560x1440


def _plate_grade(fa):
    """Make the plate glow: soft bloom from the lit windows / arches + a gentle S-curve."""
    small = Image.fromarray(np.clip((fa - 120) * 1.6, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    bloom = np.asarray(small.filter(ImageFilter.GaussianBlur(W / 4 / 90)).resize((W, H), Image.BILINEAR), np.float32)
    x = np.clip(fa / 255.0, 0, 1)
    x = x + 0.12 * (x - x * x) * (2 * x - 1) * -1 + 0.0                # slight S-curve (deeper blacks, brighter lights)
    x = np.clip(x * 1.04 - 0.015, 0, 1)
    return x * 255 + bloom * 0.45


def transit_bg(t):
    if not TRANSIT_SRC.exists():
        return None
    if not TRANSIT_DIR.exists() or len(list(TRANSIT_DIR.glob("*.jpg"))) < 450:
        raw = ROOT / "assets/bg/frames_v3"
        if len(list(raw.glob("*.jpg"))) < 450:
            raw.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(TRANSIT_SRC), "-vf", "hflip", "-q:v", "2",
                            str(raw / "f_%04d.jpg")], check=True)
        subprocess.run([sys.executable, str(ROOT / "src/grade_plate.py")], check=True)
    tab, dt = _transit_table()
    src = 3.0 + tab[min(len(tab) - 1, int(t / dt))]      # start a little into the clip (arches in view)
    x = src % TR_LOOP
    fa = _transit_frame(round(x * TR_FPS))
    if x < TR_XF:                                        # seamless loop: blend with the clip's tail
        w = x / TR_XF
        fa = (fa.astype(np.float32) * w + _transit_frame(round((x + TR_LOOP) * TR_FPS)) * (1 - w)).astype(np.uint8)
    lvl = 0.85 if t < tl.BUILD[0] else (1.12 if t >= tl.DROP[0] else 0.95)
    im = Image.fromarray(fa)
    sw_, sh_ = im.size
    k = sw_ / W                                          # source px per output px
    z, ox, oy, rot, tint = _transit_look(t) or (1.0, 0.0, 0.0, 0.0, (1.0, 1.0, 1.0))
    if abs(rot) > 0.01:
        im = im.rotate(rot, resample=Image.BICUBIC)
    cw, ch = sw_ / z, sh_ / z
    x0, y0 = (sw_ - cw) / 2 + ox * k, (sh_ - ch) / 2 + oy * k
    if z < 1.4:                                          # downscaling source -> output: pre-shrink for clean detail
        im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS)
    else:
        im = im.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)
    fa = np.asarray(im, np.float32)
    # A. warp: when the plate rushes (drop / kicks), the lights stretch into streaks toward the viewer
    sp = _transit_speed(t)
    if t >= tl.DROP[0] and sp > 1.8:
        fa = warp_streaks(fa, min(1.0, (sp - 1.8) / 3.0))
    fa = _plate_grade(fa) * np.array(tint, np.float32)
    fa = city_pulse(fa, t)
    fa = wet_street(fa, t)
    fa = plate_depth(fa)
    fa = anamorphic(fa, 0.55 if t >= tl.DROP[0] else 0.35)   # flares from the city lights only (never the people)
    fa = fa + searchlights(t) + sky_traffic(t)
    # C. the countdown freezes the city and drains its colour; the drop slams it back oversaturated
    if tl.COUNTDOWN[0][0] <= t < tl.DROP[0]:
        n_hit = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t)
        sat = (0.55, 0.25, 0.0)[n_hit - 1]
        fa = _saturate(fa, sat)
    elif tl.DROP[0] <= t < tl.DROP[0] + 0.6:
        fa = _saturate(fa, 1.0 + 0.6 * decay(t - tl.DROP[0], 0.18))
    return fa * lvl


def city_pulse(fa, t):
    """The city breathes with the kick: lit windows and the light arches flare up on every beat."""
    k = decay(tl.last_event(t, tl.KICKS), 0.16)
    if t < tl.DROP[0]:
        k *= 0.35
    if k < 0.02:
        return fa
    lum = fa.max(-1, keepdims=True)
    hi = np.clip((lum - 120) / 110, 0, 1) ** 1.5
    return fa + fa * hi * 0.9 * k


def wet_street(fa, t):
    """Wet road: the lower part of the frame reflects the city (mirrored, rippled by rain, darkened)."""
    hz = int(H * 0.62)                                   # where the road starts reflecting
    n = H - hz
    src = fa[max(0, hz - n):hz][::-1]                    # mirror the band just above the horizon line
    if src.shape[0] < n:
        src = np.pad(src, ((0, n - src.shape[0]), (0, 0), (0, 0)), mode="edge")
    yy = np.arange(n, dtype=np.float32)
    shift = (np.sin(yy * 0.35 + t * 9.0) * (1.5 + yy * 0.025)
             + np.sin(yy * 0.11 - t * 5.0) * 2.0).astype(np.int32)   # rain ripples, stronger nearer
    xs = (np.arange(W)[None, :] + shift[:, None]) % W
    refl = src[np.arange(n)[:, None], xs]
    refl = np.asarray(Image.fromarray(np.clip(refl, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(H * 0.003)), np.float32)
    w = (0.45 * (1 - yy / n) ** 0.7)[:, None, None]      # strongest at the horizon, fading toward us
    out = fa.copy()
    out[hz:] = fa[hz:] * (1 - w * 0.6) + refl * w
    return out


def searchlights(t):
    """Festival searchlights from the distant city, slowly sweeping the sky (soft cones)."""
    sw, sh = W // 4, H // 4
    L = FXL(sw, sh)
    d = L.draw
    for i in range(5):
        ox = sw * (0.18 + 0.16 * i)
        oy = sh * 0.50
        a = math.radians(-90 + 28 * math.sin(t * (0.35 + 0.07 * i) + i * 1.7))
        wdt = math.radians(1.6)
        r = sh * 1.2
        d.polygon([(ox, oy), (ox + math.cos(a - wdt) * r, oy + math.sin(a - wdt) * r),
                   (ox + math.cos(a + wdt) * r, oy + math.sin(a + wdt) * r)], fill=90)
    a = L.blur(3).arr()
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a *= np.clip((0.55 - yy) / 0.3, 0, 1)                             # only in the sky, fading upward
    return a[..., None] / 255 * np.array([150, 190, 255], np.float32) * 0.55


_TRAFFIC = np.random.default_rng(31).uniform(0, 1, (22, 5))


def sky_traffic(t):
    """Flying vehicles weaving between the towers: small bright heads with light trails."""
    sw, sh = W // 2, H // 2
    L, C = FXL(sw, sh), FXL(sw, sh)
    for i, (y0, sp, ph, dirn, c) in enumerate(_TRAFFIC):
        v = 0.06 + 0.16 * sp
        x = ((ph + t * v) % 1.3 - 0.15)
        if dirn < 0.5:
            x = 1 - x
        y = 0.08 + 0.30 * y0 + 0.01 * math.sin(t * 2 + i)
        trail = 0.03 + 0.06 * sp
        x1 = x + (trail if dirn < 0.5 else -trail)
        (L if c < 0.5 else C).draw.line([(x * sw, y * sh), (x1 * sw, y * sh)], fill=150, width=1)
        (L if c < 0.5 else C).draw.ellipse([x * sw - 1.6, y * sh - 1.6, x * sw + 1.6, y * sh + 1.6], fill=255)
    out = (L.arr() + L.blur(2).arr() * 1.5)[..., None] / 255 * np.array(CYAN, np.float32)
    out += (C.arr() + C.blur(2).arr() * 1.5)[..., None] / 255 * np.array(PINK, np.float32)
    return out * 0.8


def plate_depth(fa):
    """Depth of field: the street is slightly out of focus (people read as the focal plane),
    with a cool haze layer that thickens toward the horizon."""
    im = Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8))
    small = im.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(H / 2 / 260))
    soft = np.asarray(small.resize((W, H), Image.BICUBIC), np.float32)
    out = fa * 0.72 + soft * 0.28                                         # light DOF: keep the city detail
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    haze = np.exp(-((yy - 0.48) / 0.22) ** 2) * 0.18                   # haze band at the horizon
    return out * (1 - haze) + np.array([60, 95, 140], np.float32) * haze


def anamorphic(arr, strength=1.0):
    """Anamorphic lens flare: bright highlights bleed into long thin horizontal blue streaks."""
    if strength <= 0.02:
        return arr
    lum = arr.max(-1)
    hi = np.clip((lum - 200) / 55, 0, 1)
    sm = Image.fromarray((hi * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    st = np.asarray(sm, np.float32)
    k = np.exp(-np.abs(np.arange(-int(W / 4 * 0.35), int(W / 4 * 0.35) + 1)) / (W / 4 * 0.07))
    k /= k.sum()
    from scipy.ndimage import convolve1d
    st = convolve1d(st, k, axis=1, mode="constant")
    st = np.asarray(Image.fromarray(np.clip(st * 6, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                    np.float32) / 255
    return arr + st[..., None] * np.array([70, 150, 255], np.float32) * 0.9 * strength


@lru_cache(8)
def _bokeh_disc(r):
    """Soft out-of-focus light disc with a slightly brighter rim (lens bokeh)."""
    n = int(r * 2 + 4)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2
    d = np.sqrt(xx * xx + yy * yy) / r
    a = np.clip((1 - d) * 6, 0, 1) * (0.55 + 0.45 * np.clip((d - 0.6) * 3, 0, 1))
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * 0.08)),
                      np.float32) / 255


_BOKEH = np.random.default_rng(21).uniform(0, 1, (34, 6))


def bokeh(arr, t):
    """Out-of-focus cyan / magenta light orbs drifting slowly (far: small and faint, near: large and soft)."""
    out = arr
    for i, (x0, y0, z, c, ph, sp) in enumerate(_BOKEH):
        r = H * (0.012 + 0.05 * z ** 2)
        x = (x0 * 1.2 - 0.1 + t * (0.004 + 0.012 * z) * (1 if i % 2 else -1)) % 1.2 - 0.1
        y = y0 * 0.9 + 0.03 * math.sin(t * (0.3 + sp) + ph * 6)
        al = (0.10 + 0.22 * (1 - z)) * (0.6 + 0.4 * math.sin(t * (0.8 + sp) + ph * 9))
        disc = _bokeh_disc(int(r))
        h_, w_ = disc.shape
        cx, cy = int(x * W - w_ / 2), int(y * H - h_ / 2)
        x0_, y0_, x1_, y1_ = max(0, cx), max(0, cy), min(W, cx + w_), min(H, cy + h_)
        if x1_ <= x0_ or y1_ <= y0_:
            continue
        col = np.array(CYAN if c < 0.5 else PINK, np.float32) * 0.8 + 50
        out[y0_:y1_, x0_:x1_] += disc[y0_ - cy:y1_ - cy, x0_ - cx:x1_ - cx, None] * col * al
    return out


def film_grade(arr):
    """Unified teal/magenta cinematic grade: deep blacks, cool shadows, warm-magenta highlights."""
    x = np.clip(arr / 255.0, 0, 1)
    lum = x @ np.array([0.3, 0.59, 0.11], np.float32)
    sh = np.clip(1 - lum * 2.2, 0, 1)[..., None]                       # shadow weight
    hl = np.clip((lum - 0.6) * 2.5, 0, 1)[..., None]                   # highlight weight
    x = x + sh * np.array([-0.02, 0.008, 0.035]) + hl * np.array([0.012, -0.006, 0.008])
    x = np.clip((x - 0.025) / 0.975, 0, 1)                             # crush the blacks a touch
    x = x * x * (3 - 2 * x) * 0.25 + x * 0.75                          # gentle S-curve
    return x * 255


def _saturate(fa, s):
    lum = fa @ np.array([0.3, 0.59, 0.11], np.float32)
    return lum[..., None] + (fa - lum[..., None]) * s


def warp_streaks(fa, amt):
    """Zoom blur toward the vanishing point: bright windows smear into light streaks."""
    if amt <= 0.02:
        return fa
    im = Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8))
    vx, vy = W / 2, H * 0.45
    acc = fa.copy()
    n = 6
    for i in range(1, n + 1):
        z = 1 + 0.035 * amt * i
        cw, ch = W / z, H / z
        x0, y0 = vx - vx / z, vy - vy / z
        layer = np.asarray(im.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR), np.float32)
        acc += layer
    blur = acc / (n + 1)
    bright = np.clip((fa.max(-1, keepdims=True) - 90) / 120, 0, 1)
    return fa * (1 - 0.65 * amt) + blur * 0.65 * amt + np.maximum(blur - fa, 0) * bright * 0.8 * amt


def _transit_look(t):
    """Same plate, different shot per section: (zoom, offset x, offset y, roll deg, rgb tint)."""
    c1 = 8 * tl.BEAT
    if t < c1:                                    # TWO ENERGIES: straight down the street
        return None
    if t < tl.INTRO[1]:                           # ONE STAGE: looking up at the towers
        q = (t - c1) / (tl.INTRO[1] - c1)
        return 1.35, 0.0, -H * 0.17, 0.0, (1.0, 1.0, 1.0)
    if t < tl.PEACH[0]:                           # GANMA: cyan street, dutch tilt, drifting left
        q = (t - tl.GANMA[0]) / (tl.PEACH[0] - tl.GANMA[0])
        return 1.25, -W * 0.06 * q, H * 0.02, -5.0, (0.75, 1.0, 1.15)
    if t < tl.BUILD[0]:                           # PEACH: pink street, opposite tilt, drifting right
        q = (t - tl.PEACH[0]) / (tl.BUILD[0] - tl.PEACH[0])
        return 1.25, W * 0.06 * q, H * 0.02, 5.0, (1.15, 0.8, 1.05)
    return None


CAM = [0.0, 0.0]     # extra camera pan (px) for gentle moves before the drop


def ease_in_out_s(x):
    return x * x * (3 - 2 * x)


FREEZE = (tl.DROP[0] + tl.BEAT + 0.13, tl.DROP[0] + 2 * tl.BEAT)   # held between two kicks after the awakening
NO_HUD = [False]
FREEZE_ON = False     # bullet-time freeze retired: it read as a playback glitch
LETTERBOX = 0.055                                          # bar height (x H) before the drop: 2:1 'cinemascope'


def frame(t: float) -> np.ndarray:
    if NEO and FREEZE_ON and FREEZE[0] <= t < FREEZE[1]:
        # bullet-time: the world stops on the awakened duo (rain, streaks, lasers frozen), camera creeps in
        q = (t - FREEZE[0]) / (FREEZE[1] - FREEZE[0])
        NO_HUD[0] = True
        try:
            arr = _frame(FREEZE[0]).astype(np.float32)
        finally:
            NO_HUD[0] = False
        z = 1.0 + 0.035 * (q * q * (3 - 2 * q))
        im = Image.fromarray(arr.astype(np.uint8))
        cw, ch = W / z, H / z
        im = im.transform((W, H), Image.EXTENT, ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2), Image.BICUBIC)
        arr = np.asarray(im, np.float32)
        lum = arr @ np.array([0.3, 0.59, 0.11], np.float32)
        arr = lum[..., None] + (arr - lum[..., None]) * (1 - 0.35 * q)      # colour slowly drains while time stands
        hi = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        neo.hud(hi, t, W, H, 1.0, tl.BPM)                                    # the HUD keeps running
        return np.asarray(hi.convert("RGB"))
    return _frame(t)


def _frame(t: float) -> np.ndarray:
    CUR_T[0] = t
    CAM[:] = [0.0, 0.0]
    SWAP.clear()
    lay = L()
    grad, vign, grain, fog, scan = static_layers()

    kick = decay(tl.last_event(t, tl.KICKS), 0.11)
    imp = decay(tl.last_event(t, tl.IMPACTS), 0.35)
    snr = decay(tl.last_event(t, tl.SNARE_ROLL), 0.06) if in_range(t, tl.BUILD) else 0
    in_drop = in_range(t, tl.DROP)
    zoom_extra = [0.0]
    blackout = in_range(t, tl.BLACKOUT)

    # ---- section-driven parameters
    if t < tl.INTRO[1]:
        hue, tun_b, tun_s, las = 0.2, (0.06 + 0.2 * (t / tl.INTRO[1]) ** 3) if SACRED else 0.15 + 0.35 * (t / tl.INTRO[1]) ** 2, 0.4, 0.0
    elif t < tl.PEACH[0]:
        hue, tun_b, tun_s, las = 0.0, 0.55 + 0.4 * kick, 0.9, 0.35 + 0.5 * kick
    elif t < tl.BUILD[0]:
        hue, tun_b, tun_s, las = 1.0, 0.55 + 0.4 * kick, 0.9, 0.35 + 0.5 * kick
    elif t < tl.DROP[0]:
        p = (t - tl.BUILD[0]) / (tl.BLACKOUT[0] - tl.BUILD[0])
        hue = 0.5 + 0.5 * math.sin(t * 9)
        tun_b, tun_s, las = 0.5 + 0.6 * p + 0.5 * snr, 0.9 + 4 * p ** 2, 0.2 + 0.6 * p
    elif t < tl.OUTRO[0]:
        hue = 0.5 + 0.5 * math.sin(t * 2.2)
        tun_b, tun_s, las = 0.75 + 0.6 * kick, 2.2, 0.7 + 0.6 * kick
    else:
        p = (t - tl.OUTRO[0]) / (tl.DURATION - tl.OUTRO[0])
        hue, tun_b, tun_s, las = 0.5, (0.9 * (1 - p)) + 0.6 * imp, 1.0 - 0.6 * p, 0.6 * (1 - p) + imp

    if SACRED:   # let the rose window and god rays carry the background
        tun_b *= 0.6
        las *= 0.7
    # calm before the storm: hold back from the photo wall on, darker with every count
    n_count = sum(1 for ct, _ in tl.COUNTDOWN if ct <= t) if in_range(t, tl.BUILD) else 0
    if SACRED and in_range(t, tl.BUILD):
        calm = 0.5 if n_count == 0 else (0.38, 0.22, 0.1)[n_count - 1]
        tun_b *= calm
        las *= calm
    else:
        calm = 1.0

    # ---- background (float)
    tr = transit_bg(t) if NEO else None
    if tr is not None:            # Night Transit V3 plate (time-remapped to the music) replaces the tunnel
        bg = tr
    else:
        bg = grad.copy()
        bg += tunnel(t, tun_s, tun_b, hue)
    off = int((t * 60) % W)
    bg += fog[:, off:off + W, None] * np.array([30, 55, 90], np.float32) * (0.35 + 0.4 * tun_b)
    if NEO and in_drop and t >= tl.DROP[0] + 2 * tl.BEAT:
        tg = tri_tunnel(t)
        if tg is not None:
            bg += tg
    lz = lasers(t, las, hue, 7 if in_drop else 5)
    if lz is not None:
        bg += lz
    if in_drop or in_range(t, tl.OUTRO):
        sp = sparks(t, 70, 0.8 + kick)
        if sp is not None:
            bg += sp
    if SACRED:
        if t < tl.INTRO[1]:
            ray_i, rose_a = 0.22 + 0.25 * (t / tl.INTRO[1]) ** 2, 0.12 + 0.25 * (t / tl.INTRO[1]) ** 2   # dim, calm opening
        elif t < tl.BUILD[0]:
            ray_i, rose_a = 0.55 + 0.2 * kick, 0.5 + 0.15 * kick
        elif t < tl.DROP[0]:
            ray_i, rose_a = (0.3 + 0.5 * snr) * calm, (0.2 + 0.25 * snr) * (0.6 if n_count == 0 else 1.0)
        elif t < tl.OUTRO[0]:
            ray_i, rose_a = 0.55 + 0.35 * kick + 0.8 * decay(t - tl.DROP[0], 0.4), \
                0.55 + 0.25 * kick + 0.45 * decay(t - tl.DROP[0], 0.5)      # all layers light up at once
        else:
            ray_i, rose_a = 1.0, 0.75
        gr = god_rays(t, ray_i)
        if gr is not None:
            bg += gr
        gd = None if NEO else gold_dust(t, 0.9)
        if gd is not None:
            bg += gd
    if SACRED and t < tl.INTRO[1]:      # lights down for the opening
        calm = min(calm, 0.45 + 0.4 * (t / tl.INTRO[1]) ** 3)
    if NEO and not in_range(t, tl.BLACKOUT):
        if in_range(t, tl.DROP):
            vj_a = 0.45 if TRANSIT_SRC.exists() else 0.9     # the city is the star: VJ grid only as an accent
        elif in_range(t, (tl.GANMA[0], tl.BUILD[0])):
            vj_a = 0.3 if TRANSIT_SRC.exists() else 0.55
        elif in_range(t, tl.OUTRO):
            vj_a = 0.3
        else:
            vj_a = 0.12 if t > 0.5 else 0.0
        vl = neo.vj(t, W, H, kick, vj_a)
        if vl is not None:
            bg += vl
    if NEO and MONO:  # cold monochrome background, colour only at the drop
        mo = mono_amount(t)
        lum = bg @ np.array([0.3, 0.59, 0.11], np.float32)
        bg = bg * (1 - mo) + (lum[..., None] * MONO_TINT) * mo
    if calm < 1.0:   # darker and less saturated background while holding back
        lum = bg.mean(axis=2, keepdims=True)
        bg = (bg * 0.6 + lum * 0.4) * (0.35 + 0.65 * calm)
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    if NEO and not in_range(t, tl.BLACKOUT):
        city_a = (0.85 if t < tl.INTRO[1] else 0.7) * (calm if calm < 1 else 1.0)
        if not TRANSIT_SRC.exists():          # the photoreal plate replaces the pixel skyline
            neo.city(canvas, t, W, H, city_a)
    if SACRED and not in_range(t, tl.BLACKOUT):
        draw_rose(canvas, t, rose_a * (0.6 if NEO and TRANSIT_SRC.exists() else 1.0), 1.0 + 0.03 * kick + (0.07 * decay(t - tl.DROP[0], 0.3) if t >= tl.DROP[0] else 0))
    if NEO and (not VERTICAL or H < W * 1.2) and t >= tl.DROP[0]:     # landscape + square: holograms at the sides
        canvas = sky_holo(canvas, t, kick)
    if NEO and tl.DROP[0] <= t < tl.T(10):
        # the androids own these two bars: background a touch darker, backlight behind them,
        # and the first drop bar's beat colour flash lights the background only (never the people)
        dd_ = t - tl.DROP[0]
        bgarr = np.asarray(canvas, np.float32).copy()
        dim = 0.84 if t >= tl.DROP[0] + 0.3 else 1 - 0.16 * (dd_ / 0.3)
        bgarr[..., :3] *= dim
        if dd_ < tl.BAR:
            kb_s = int(dd_ / tl.BEAT); sdt_ = dd_ - kb_s * tl.BEAT
            if kb_s > 0 and sdt_ < 0.09:
                bgarr[..., :3] = bgarr[..., :3] * 0.7 + np.array(CYAN if kb_s % 2 == 0 else PINK, np.float32) * 0.3
        canvas = Image.fromarray(np.clip(bgarr, 0, 255).astype(np.uint8), "RGBA")
        canvas.alpha_composite(backlight_mix())             # giant holograms behind the city, after the sync

    # ---- foreground by section
    cx, cy = W / 2, H / 2
    zoom, shake, rot = 1.0, 0.0, 0.0
    flash = imp * (0.25 if abs(t - tl.DROP[0]) < 1.0 else 0.85)  # the drop explosion brings its own light
    chrom = 2 + 10 * imp + 6 * kick * (1 if in_drop else 0.4)
    glt = imp * 0.9
    if NEO and (in_range(t, tl.GANMA) or in_range(t, tl.PEACH)) and not VERTICAL:
        flash, glt = flash * 0.3, glt * 0.25          # calm live-action reveals: a soft light, no slam

    if t < tl.INTRO[1]:
        # opening: short dark pause -> TWO ENERGIES -> ONE STAGE (6 beats each) -> 1-beat suck-in
        c0, c1, c2 = 0.0, 8 * tl.BEAT, 16 * tl.BEAT     # titles from the lead-in landing, 8 beats each
        clen = c1 - c0
        if t < c0:
            p0 = t / c0
            dh = fit_h("duo1", W * 0.8, H * 0.8) * (1.0 + 0.03 * p0)
            fit_begin()
            place_artist(canvas, "duo1", VIOLET, cx, H * 0.5 + dh / 2, dh, alpha=0.18 + 0.3 * p0, glow=0.3 + 0.3 * p0)
            fit_end(canvas)
            canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 4, 20, 160)))
            glt, chrom, zoom = 0.0, 1.5, 1.0 + 0.02 * p0
        else:
            idx = 0 if t < c1 else 1
            lt = t - (c0 if idx == 0 else c1)
            dn = ("duo2", "duo3")[idx]
            dh = fit_h(dn, W * 0.85, H * 0.86)
            out = clen if idx == 0 else (c2 - c1)
            sil_a = clamp(lt / 0.5) * (1 - ease_in((lt - (out - 0.35)) / 0.35)) * 0.75
            if NEO:
                # starts small with generous margins and grows, but the whole picture always stays
                # inside the frame (end size leaves a margin even after the camera zoom ~1.1x)
                h_end = fit_h(dn, W * 0.90 / 1.1, H * 0.90 / 1.1)
                pz = clamp(lt / out)
                g = 0.80 * (1 - (1 - pz) ** 2) + 0.20 * ease_in(clamp((lt - (out - 0.3)) / 0.3), 2)
                dh = h_end * (0.60 + 0.40 * g)
                # brighter intro: dim the background first, then a coloured backlight, then the people on top
                canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 4, 20, 110)))
                if sil_a > 0:
                    # 2nd card: cyan + pink mixed (the two energies becoming one)
                    canvas.alpha_composite(backlight(CYAN) if idx == 0 else backlight_mix())
                    canvas.alpha_composite(light_shafts(idx, int(lt * 6) % 12), (0, 0))
                # people on their own layer, drawn IN FRONT of the title (depth, magazine-cover look);
                # thin rim light only, so skin and clothes keep their natural colour
                ppl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                nudge = W * (-0.05, 0.06)[idx] if VERTICAL and H < W * 1.2 else 0.0   # square: optical centring
                place_artist(ppl, dn, CYAN if idx == 0 else PINK, cx + nudge, H * 0.5 + dh / 2, dh,
                             alpha=min(1.0, sil_a * 1.25), glow=0.35)
            else:
                dh *= 1.0 + 0.025 * lt
                fit_begin()
                place_artist(canvas, dn, CYAN if idx == 0 else PINK, cx, H * 0.5 + dh / 2, dh, alpha=sil_a, glow=0.9)
                fit_end(canvas)
            if not NEO:
                canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 4, 20, 140)))
            txt = TXT_INTRO[idx]
            size = lay["name"] * 0.62
            flick = 1.0 if lt > 0.25 else (1.0 if hashf(int(lt * 60)) > 0.45 else 0.15)
            a_txt = clamp(lt / 0.12) * flick * (1 - ease_in((lt - (out - 0.3)) / 0.3))
            if H >= W:   # portrait / square: keep the title (at its largest, ~1.45x) inside the frame
                probe = text_img(txt, "Anton.ttf", size, WHITE, CYAN if idx == 0 else PINK, 0.18)
                size *= min(1.0, 0.86 * W / (probe.width * (1 + 0.14 * out)))
            if NEO:   # original reveal (flicker on, slow growth ~1.45x), then a fast punch-out in the last 0.3 s
                ti = text_img(txt, "Anton.ttf", size, WHITE, CYAN if idx == 0 else PINK, 0.18)
                sc = 1.0 + 0.14 * lt
                ty_ = cy                 # title in front of the people, centred (original treatment)
                canvas.alpha_composite(ppl)
                al = clamp(lt / 0.12) * flick
                e = clamp((lt - (out - 0.30)) / 0.30)
                if e > 0:   # exit: the words burst into light particles + neon triangles spin out
                    title_shatter(canvas, ti, cx, ty_, sc / (1 + 0.14 * lt) * (1 + 0.14 * (out - 0.30)), e,
                                  CYAN if idx == 0 else PINK, idx)
                    al *= 1 - clamp(e / 0.12)
                paste_center(canvas, ti, cx, ty_, sc, al)
            else:
                ti = text_img(txt, "Anton.ttf", size, WHITE, CYAN if idx == 0 else PINK, 0.18)
                paste_center(canvas, ti, cx, cy, 1.0 + 0.14 * lt, a_txt)     # grows to ~1.45x over the card
            glt = max(glt, 0.6 * decay(lt, 0.12))
            chrom = 3 + 14 * decay(lt, 0.15)
            zoom = 1.0 + 0.012 * lt + 0.05 * ease_in(clamp((t - (tl.INTRO[1] - tl.BEAT)) / tl.BEAT), 2)
        flash = max(flash, 0.25 * ease_in((t - (tl.INTRO[1] - 0.47)) / 0.47))

    elif t < tl.PEACH[0]:
        lt = t - tl.GANMA[0]
        _solo(canvas, t, lt, "ganma", NAME_A, CYAN, side=-1, lay=lay, kick=kick)
        shake = 18 * imp
        zoom = 1.0 + (0.0 if NEO else 0.025 * kick) + 0.03 * lt / tl.BAR
        if NEO:   # low-angle push: start looking up from below, rise and close in
            zoom, CAM[:] = 1.0, [0.0, 0.0]          # no push-in: the figure stays fully inside the frame
            if True:                                # slow creep in + a slight arc around him
                zoom, CAM[:] = 1.0 + 0.04 * lt / tl.BAR, [-W * 0.012 * lt / tl.BAR, 0.0]

    elif t < tl.BUILD[0]:
        lt = t - tl.PEACH[0]
        _solo(canvas, t, lt, "peach", NAME_B, PINK, side=1, lay=lay, kick=kick)
        shake = 18 * imp
        zoom = 1.0 + (0.0 if NEO else 0.025 * kick) + 0.03 * lt / tl.BAR
        if NEO:   # high-angle push (no sideways drift: PEACH stays on her side, balanced against the name)
            zoom, CAM[:] = 1.0, [0.0, 0.0]
            if True:
                zoom, CAM[:] = 1.0 + 0.04 * lt / tl.BAR, [W * 0.012 * lt / tl.BAR, 0.0]

    elif t < tl.DROP[0]:
        lt = t - tl.BUILD[0]
        p = clamp(lt / (tl.BLACKOUT[0] - tl.BUILD[0]))
        if not blackout:
            n_hit = sum(1 for s_ in tl.SNARE_ROLL if s_ <= t)
            in_count = t >= tl.COUNTDOWN[0][0]
            if not in_count:
                # photo wall: a new two-shot / look slams in on every snare hit
                if NEO:
                    # human <-> android, flipping on every snare hit (the roll accelerates)
                    lh = t - tl.SNARE_ROLL[max(0, n_hit - 1)]
                    # cycle: human -> android -> neon wireframe -> hologram -> ...
                    # story: still human - the android only flickers through for 2 frames on a few hits
                    if n_hit in (4, 7, 10, 13, 15, 17) and lh < 2.0 / tl.FPS:
                        SWAP["ganma"] = SWAP["peach"] = ("full", 0.6, "chrome" if n_hit % 2 else "wire")
                    zp = 1.0 + 0.1 * p
                    # (A) they step closer on every beat, (C) the energy between them grows
                    kb = min(3, int(lt / tl.BEAT)); lb = lt - kb * tl.BEAT
                    g_prev = BUILD_GAPS[max(0, kb - 1)]
                    gap_ = g_prev + (BUILD_GAPS[kb] - g_prev) * (back_out(clamp(lb / 0.12)) if kb else 1.0)
                    gap_ *= PAIR_DX / 0.14          # square frame: same steps, scaled to its wider pair spacing
                    fit_begin()
                    live = video_ok("ganma") and video_ok("peach")
                    if live:
                        SWAP.pop("ganma", None); SWAP.pop("peach", None)
                    for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
                        if live:       # the same takes keep walking: real motion while they close in
                            place_video(canvas, nm, col, tl.BAR + lt, cx + sgn * W * gap_, H * PAIR_EYE, H * PAIR_FACE,
                                        glow=0.7 + 0.5 * snr)
                        else:
                            place_face(canvas, nm, col, cx + sgn * W * gap_, lay["eye_pair"],
                                       lay["face_pair"], glow=0.8 + 0.8 * snr, echo=1.4 * decay(lh, 0.07))
                    fit_end(canvas, lock=True)
                    sync_link(canvas, gap_, 0.15 + kb / 3 * 0.55, lb, lay["eye_pair"])
                    lg = logo(int(lay["logo"] * 0.9))
                    paste_center(canvas, lg, cx, H * 0.84, 1.0 + 0.15 * snr, clamp(p * 1.5), fit=True)
                else:
                    photo_wall(canvas, t, min(n_hit, 6), lay, zoom=1.0 + 0.02 * p)
                    lg = logo(int(lay["logo"] * 0.9))
                    if n_hit >= 6:
                        paste_center(canvas, lg, cx, cy, 1.3 - 0.3 * back_out((t - tl.SNARE_ROLL[5]) / 0.2), fit=True)
            else:
                # NEO: no numbers - the two energies slam closer on each hit while SYNC climbs
                if NEO:
                    k_ = max(i for i, (ct, _) in enumerate(tl.COUNTDOWN) if ct <= t)
                    ltc = t - tl.COUNTDOWN[k_][0]
                    sync_collide(canvas, k_, ltc)
                    flash = max(flash, 0.35 * decay(ltc, 0.07))
                    shake = 16 * decay(ltc, 0.1)
                for (ct, label), dn in zip(tl.COUNTDOWN, ("duo1", "duo2", "duo3")):
                    if NEO:
                        break
                    if ct <= t < ct + tl.BEAT:
                        ltc = t - ct
                        cyber_on(dn, ltc - tl.BEAT / 2)
                        # anchor the top (faces) and let the bodies run off the bottom
                        dh = (fit_h(dn, W * 1.0, H * 10) if dn == "duo1" else H * (1.35 if not VERTICAL else 0.95))
                        dh *= 1.0 + 0.08 * ltc / tl.BEAT
                        top = H * (0.06 if not VERTICAL else 0.12)
                        fit_begin()
                        place_artist(canvas, dn, PINK if label == "1" else CYAN, cx, top + dh, dh,
                                     glow=1.0, echo=1.2 * decay(ltc, 0.1))
                        fit_end(canvas)
                        canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 70)))
                        draw_countdown(canvas, label, lay["cnt"], cx, cy, ltc, clamp(1.2 - ltc / tl.BEAT))
                        flash = max(flash, 0.45 * decay(ltc, 0.08))
                        shake = 14 * decay(ltc, 0.1)
            zoom = 1.0 + 0.08 * p ** 2 + (0.0 if NEO else 0.02 * snr)
            shake = max(shake, 6 * p * snr)
            flash = max(flash, 0.3 * snr * p)
            glt = max(glt, 0.5 * snr * p)
            chrom = 2 + 12 * p * snr + chrom * 0.3

    elif t < tl.OUTRO[0]:
        lt = t - tl.DROP[0]
        if in_range(t, (tl.CUTS[0], tl.CUTS[-1] + tl.BEAT)):
            _rapid_cuts(canvas, t, lay)
            glt = max(glt, 0.8 * decay(tl.last_event(t, tl.CUTS), 0.07))
        else:
            hero2 = t >= tl.T(12)
            half2 = t >= (tl.T(13) if hero2 else tl.T(9))      # new picture every 4 beats (bar)
            t0 = (tl.T(13) if half2 else tl.T(12)) if hero2 else (tl.T(9) if half2 else tl.DROP[0])
            ent = ease_out((t - t0) / (0.15 if hero2 else 0.35), 3)     # hero2 panels snap in on the beat
            if hero2:
                # side panels slide in from the edges (16:9 only — vertical has no spare width)
                # 8 beats, no picture twice: [duo3 + flyer/duo1 panels] then [duo2 + GANMA/PEACH panels]
                panels = (("ganma_alt", -1, -3, CYAN, 0.40), ("peach_alt", 1, 3, PINK, 0.40)) if half2 else \
                         (("flyer", -1, -3, CYAN, 0.30), ("duo1", 1, 3, PINK, 0.30))
                if NEO and not VERTICAL:
                    # no framed photos: hologram / wireframe cutouts flank the centre, flipping per beat
                    pass          # holograms live on the stage projectors (drawn in the background layer)
                elif not VERTICAL:
                    for key, sgn, ang, col, hh in panels:
                        pnl = photo_panel(key, int(H * hh), col, ang)
                        vb = pnl.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
                        vw = (vb[2] - vb[0]) if vb else pnl.width
                        # resting position: the visible photo sits fully inside the frame (6% margin)
                        rest = W * 0.06 + vw / 2 + 4
                        x_rest = rest if sgn < 0 else W - rest
                        off = rest + vw / 2 + pnl.width * 0.1          # fully outside the frame at the start
                        x = x_rest + sgn * off * (1 - ent)             # comes in from nowhere, fast (0.15 s)
                        paste_center(canvas, pnl, x, H * 0.46, 1.0)
                dn = ("duo3" if half2 else "duo2") if NEO else ("duo2" if half2 else "duo3")
                kb_ = int((t - t0) / tl.BEAT)
                cyber_on(dn, (t - t0) - kb_ * tl.BEAT)
                dh = fit_h(dn, W * (0.9 if VERTICAL else 0.50), H * (0.55 if VERTICAL else (0.80 if NEO else 0.66)))
                top = H * (0.17 if VERTICAL else (0.09 if NEO else 0.18))   # well clear of the marquee band
                if VERTICAL and H < W * 1.2:   # square: bigger, between the side holograms
                    dh = fit_h(dn, W * 0.62, H * 0.72)
                    top = H * 0.10
                base = top + dh + (1 - ent) * H * 0.12
                fit_begin()
                place_artist(canvas, dn, WHITE, cx + (W * 0.02 if VERTICAL and H < W * 1.2 else 0.0), base, dh,
                             glow=0.6 + 0.7 * kick, echo=kick * 1.2)
                fit_end(canvas)
            elif half2 and NEO:
                # second bar of the first hero: a new picture after 4 beats - the duo as androids
                dn = "duo3"
                kb_ = int((t - t0) / tl.BEAT)
                cyber_on(dn, (t - t0) - kb_ * tl.BEAT)
                dh = fit_h(dn, W * 0.60, H * 0.80)            # closer to the pair-shot scale
                top = H * (LETTERBOX + 0.04)
                base = top + dh + (1 - ent) * H * 0.10
                fit_begin()
                place_artist(canvas, dn, PINK, cx, base, dh, glow=0.7 + 0.7 * kick, echo=1.2 * decay(t - t0, 0.15))
                fit_end(canvas)
            elif half2:
                # second bar of the first hero: GANMA & PEACH side by side (main press photos)
                if NEO:   # one-beat swaps, the two flip in opposite phase
                    kb = int((t - t0) / tl.BEAT)
                    gl_ = decay((t - t0) - kb * tl.BEAT, 0.07)
                    for nm_ in ("ganma", "peach"):
                        SWAP[nm_] = ("full", gl_ * 0.6, "chrome")
                    if (t - t0) - kb * tl.BEAT < 0.09:          # human flashback on the beat, alternating
                        SWAP.pop("ganma" if kb % 2 == 0 else "peach", None)
                fit_begin()
                for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
                    place_face(canvas, nm, col, cx + sgn * W * PAIR_DX * (1 + 0.4 * (1 - ent)),
                               lay["eye_pair"], lay["face_pair"],
                               glow=0.8 + 0.7 * kick, echo=1.2 * decay(t - t0, 0.15))
                fit_end(canvas, lock=NEO)
            elif NEO:
                # AWAKENING: the merged white silhouette splits into two androids; a scan line
                # sweeps top -> bottom (white energy below the line, android above it)
                dd0 = t - tl.DROP[0]
                sp = ease_out(clamp(dd0 / 0.22), 3)
                scan = clamp((dd0 - 0.05) / 0.35)
                tgt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                fit_begin()
                for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
                    SWAP[nm] = ("wscan", scan) if scan < 1 else ("full", 0.5 * decay(dd0 - 0.4, 0.08))
                    place_face(tgt, nm, col, cx + sgn * W * PAIR_DX * sp, lay["eye_pair"],
                               lay["face_pair"], glow=0.9 + 0.8 * kick,
                               echo=1.5 * decay(dd0, 0.2))
                fit_end(tgt, lock=NEO)
                canvas.alpha_composite(chrome_sweep(tgt, (dd0 - 0.55) / 0.55))
                # slow push-in on the two (the drop punch-out settles into a creep)
                zoom_extra[0] = 0.035 * clamp(dd0 / (2 * tl.BAR))
            else:
                dn = "duo1"
                kb_ = int((t - t0) / tl.BEAT)
                if kb_ % 2 == 1:
                    cyber_on(dn, (t - t0) - kb_ * tl.BEAT)
                dh = fit_h(dn, W * (1.0 if VERTICAL else 0.82), lay["duo_h"] * 0.95) * (1 + 0.02 * kick) * (1.15 - 0.15 * ent)
                base = lay["duo_base"] - (lay["duo_h"] * 0.95 - dh) * 0.1
                fit_begin()
                place_artist(canvas, dn, WHITE, cx + (W * 0.09 if VERTICAL and H < W * 1.2 else 0.0), base, dh,
                             glow=0.6 + 0.7 * kick, echo=imp * 2 + kick * 0.6)
                fit_end(canvas)
            lsz = int(lay["logo"] * (1.3 if VERTICAL and H < W * 1.2 else 1.0))   # square: bigger title
            ls = 1.0 + 0.6 * (1 - back_out((t - (tl.T(12) if hero2 else tl.DROP[0])) / 0.3)) + 0.03 * kick
            ly = H * (0.84 if not VERTICAL else (0.79 if H > W * 1.2 else 0.74))
            paste_center(canvas, logo(lsz), cx, ly, ls, fit=True)
            sub = text_img(TXT_SUB, "Anton.ttf", lsz * 0.42, WHITE, None, 0.5)
            paste_center(canvas, sub, cx, ly + lsz * 0.85, 1.0, clamp((t - tl.DROP[0] - 0.4) / 0.3))
            if hero2:
                if not NEO:
                    _marquee(canvas, t, lay)
        dd = t - tl.DROP[0]
        zoom = 1.0 + 0.035 * kick + 0.22 * decay(dd, 0.22) + zoom_extra[0]   # punch out of the explosion (+ awakening creep)
        shake = 22 * imp + 5 * kick + 20 * decay(dd, 0.3)
        rot = 0.6 * imp * (1 if int(t / tl.BAR) % 2 else -1)
        flash = max(flash, 0.22 * kick * (1 if tl.last_event(t, [tl.T(b) for b in range(8, 14)]) < 0.2 else 0.4))

    else:  # outro lock-up
        lt = t - tl.OUTRO[0]
        p = lt / (tl.DURATION - tl.OUTRO[0])
        if NEO:
            # faces clearly visible: the city sinks into a deep navy night, light fans open behind them
            canvas.alpha_composite(outro_depth(ease_out(clamp(lt / 0.6), 2)))
            canvas.alpha_composite(outro_rays(lt, 1.0 + (1.6 * decay(t - FINAL_HIT, 0.5) if t >= FINAL_HIT else 0.0)))
            canvas.alpha_composite(backlight_mix())
            # one light curtain right at the start turns both back into humans; then they stay human
            q = ease_out(clamp(lt / 0.40), 3)
            if q < 1:
                for nm_ in ("ganma", "peach"):
                    SWAP[nm_] = ("vsplit", q * 1.02)
            fit_begin()
            for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
                place_face(canvas, nm, col, cx + sgn * W * PAIR_DX + (W * 0.035 if VERTICAL and H < W * 1.2 else 0.0),
                           lay["eye_pair"], lay["face_pair"], glow=0.9)
            fit_end(canvas, lock=True)
            lsz = int(lay["logo"] * (1.3 if VERTICAL and H < W * 1.2 else 1.1))   # square: same size as the B2B title
            ly = H * (0.74 if VERTICAL and H < W * 1.2 else 0.71)
        else:
            fit_begin()
            for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
                place_face(canvas, nm, col, cx + sgn * lay["duo_dx"] * 1.05, lay["eye_pair"], lay["face_pair"] * (1 + 0.06 * p),
                           halo=1.0, t=t,
                           alpha=0.6 + 0.4 * decay(lt, 0.6), glow=0.8)
            fit_end(canvas)
            dim = Image.new("RGBA", (W, H), (0, 0, 0, int(110 * ease_out(lt / 0.8))))
            canvas.alpha_composite(dim)
            lsz = int(lay["logo"] * 1.35)
            ly = cy
        ls = 1.0 + 0.5 * (1 - back_out(lt / 0.35)) + 0.04 * p
        paste_center(canvas, logo(lsz), cx, ly, ls, fit=True)
        sub = text_img(TXT_SUB, "Anton.ttf", lsz * 0.36, WHITE, None, 0.6)
        if not (SACRED and t >= FINAL_HIT):   # after the hit the subtitle hands over to TXT_FINAL (drawn in post)
            paste_center(canvas, sub, cx, ly + lsz * 0.95, 1.0, clamp((lt - 0.45) / 0.4))
        # light sweep across the logo
        sw_x = (lt - 0.6) / 1.0
        if 0 < sw_x < 1:
            band = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(band)
            x = -W * 0.2 + sw_x * W * 1.4
            d.polygon([(x, 0), (x + W * 0.06, 0), (x - W * 0.1, H), (x - W * 0.16, H)], fill=60)
            band = band.filter(ImageFilter.GaussianBlur(30))
            wl = Image.new("RGBA", (W, H), ((255, 225, 160) if (SACRED and not NEO) else (255, 255, 255)) + (0,))
            wl.putalpha(band)
            canvas.alpha_composite(wl)
        shake = 26 * imp
        zoom = 1.0 + 0.02 * p
        glt = imp * 0.9 + (0 if SACRED else ease_in((lt - 3.0) / 0.6) * 0.8)
        if NEO and CALM_OUTRO:      # slow push that settles on the final hit (glitch / colour tear as before)
            zoom = 1.0 + 0.045 * ease_out(clamp((t - tl.OUTRO[0]) / max(0.1, FINAL_HIT - tl.OUTRO[0])), 2)

    if MANDALA.startswith("seal"):
        seal_front(canvas, t)

    if NEO and t < tl.DROP[0]:      # still and tense until the drop: no beat shake / tilt before it
        shake, rot = 0.0, 0.0
    # ---- post
    img = canvas.convert("RGB")
    sx = shake * (hashf(int(t * 30), 7) - 0.5) * 2 * (W / 1920)
    sy = shake * (hashf(int(t * 30), 8) - 0.5) * 2 * (W / 1920)
    if NEO:
        lim = (W - W / max(zoom, 1.0)) / 2
        sx, sy = sx + clamp(CAM[0], -lim, lim), sy + clamp(CAM[1], -lim * H / W, lim * H / W)
    img = zoom_shake(img, zoom, sx, sy, rot)
    arr = np.asarray(img, np.float32)
    if NEO:   # clean by default: colour fringing only on hits / cuts, not on every frame
        chrom = max(0.0, chrom * 0.75 - 1.8)
    arr = chroma(arr, chrom * W / 1920)
    in_cd = NEO and tl.COUNTDOWN[0][0] <= t < tl.BLACKOUT[0]
    arr = glitch(arr, t, 0.0 if (NO_HUD[0] or in_cd) else glt)   # countdown: no random bands, one centre line instead
    if in_cd:
        k_ = max(i for i, (ct, _) in enumerate(tl.COUNTDOWN) if ct <= t)
        arr = sync_line(arr, k_, t - tl.COUNTDOWN[k_][0])
    arr *= vign * scan
    arr = 255.0 * (arr / 255.0) ** 1.18 * 1.1          # punchier contrast
    sh_ = (int(t * 30) * 37) % 64
    arr += np.roll(grain, (sh_, sh_ * 3), (0, 1))[..., None] * (3.5 if NEO else 7)   # fine, full-res film grain
    fe = finale_fx(t)
    if fe is not None:
        arr += fe
    ex = drop_fx(t - tl.DROP[0])
    if ex is not None:
        arr += ex
    # (the first drop bar's beat colour flash now tints the background only - see the awakening block)
    if flash > 0.01:
        arr = arr * (1 - flash) + 255 * flash
    if blackout:
        lt = t - tl.BLACKOUT[0]
        length = tl.BLACKOUT[1] - tl.BLACKOUT[0]
        # black; energy rushes into the centre, a thin line of light stretches across
        arr = charge_fx(lt, length)
        # the "0" of the countdown, dissolving into the charge-up
        za = clamp(1.0 - lt / (length * 0.75))
        zc = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        if MANDALA == "merkaba":            # the light trace stays until the drop
            merkaba_trace(zc, lt, length)
        elif MANDALA in TWIN:
            twin_trace(zc, lt, length, MANDALA)
        if NEO:
            sync_collide(zc, 3, lt)          # the two meet: one white silhouette + SYNC COMPLETE
        elif za > 0.01:
            draw_countdown(zc, "0", L()["cnt"], W / 2, H / 2, lt, za)
        arr = np.asarray(zc.convert("RGB"), np.float32)
        wline = int(W * ease_out(clamp(lt / 0.15), 3))   # shoots out to both edges in 0.15 s
        th = max(2, int(H * 0.003))
        if NEO:      # the countdown's cyan | magenta line merges into one white line
            x0_, x1_ = (W - wline) // 2, (W + wline) // 2
            for half, col in ((slice(x0_, W // 2), CYAN), (slice(W // 2, x1_), PINK)):
                arr[H // 2 - th * 4: H // 2 + th * 4, half] += np.array(col, np.float32) * 0.35
        arr[H // 2 - th: H // 2 + th, (W - wline) // 2:(W + wline) // 2] += 200
    if NEO and not blackout:
        if t < tl.DROP[0]:          # the rain is blown away at the drop (awakening): clear skies after
            arr = neo.rain(arr, t, W, H, 0.55 if t < tl.INTRO[1] else 0.35)
        blade_cut = tl.CUTS[-1] <= t < tl.CUTS[-1] + tl.BEAT     # the blade shot stays clean (no slit / strobe)
        arr = bokeh(arr, t)
        arr = film_grade(arr)
        if not NO_HUD[0] and not blade_cut:   # (the frozen frame is held clean, without beat glitches)
            arr = neo.post_fx(arr, t, W, H, kick)
        lb = LETTERBOX * (1 - ease_out(clamp((t - tl.DROP[0]) / 0.22), 3)) if t >= tl.DROP[0] else LETTERBOX
        bh_ = int(round(H * lb))
        if bh_ > 0:
            arr[:bh_] *= 0.0
            arr[H - bh_:] *= 0.0
        # HUD is screen-space and drawn last: never cropped, shaken, colour-split or glitched
        if (not in_range(t, tl.BUILD) or t < tl.COUNTDOWN[0][0]) and not NO_HUD[0]:
            hi = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
            neo.hud(hi, t, W, H, 1.0, tl.BPM)
            arr = np.asarray(hi.convert("RGB"), np.float32)
    # fade in at very start / fade out at the very end
    fin = clamp(t / 0.25)
    if SACRED:
        arr *= fin
        if NEO:                             # cool ending: white flash -> dark -> logo
            if t >= FINAL_HIT:
                fh = t - FINAL_HIT
                arr = arr * (1 - 0.30 * ease_out(clamp(fh / 0.35))) + 255 * 0.9 * decay(fh, 0.08)
        else:
            arr = hope_glow(arr, t)         # ends bright and open: the show starts here
            arr = hope_light(arr, t)        # light of hope (confetti retired)
        if t >= FINAL_HIT:                  # opening line, on top of light and confetti so it stays legible
            fh = t - FINAL_HIT
            lsz = int(L()["logo"] * 1.35)
            zc = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
            shadow = text_img(TXT_FINAL, "Anton.ttf", lsz * 0.5, (20, 10, 40), (0, 0, 0), 0.45)
            fin_t = text_img(TXT_FINAL, "Anton.ttf", lsz * 0.5, (255, 236, 180), GOLD, 0.45) if not NEO else \
                text_img(TXT_FINAL, "Anton.ttf", lsz * 0.5, WHITE, CYAN, 0.6)
            fy = H / 2 + lsz * 1.05
            if NEO:   # faces stay visible above; logo + line sit in the lower third
                sq_ = VERTICAL and H < W * 1.2
                lsz2 = int(L()["logo"] * (1.3 if sq_ else 1.1))
                ly2 = H * (0.74 if sq_ else 0.71)
                paste_center(zc, logo(lsz2), W / 2, ly2, 1.0 + 0.25 * decay(fh, 0.12), 1.0, fit=True)
                fy = H * 0.74 + lsz2 * 0.95
                shadow = text_img(TXT_FINAL, "Anton.ttf", lsz2 * 0.56, (20, 10, 40), (0, 0, 0), 0.5)
                fin_t = text_img(TXT_FINAL, "Anton.ttf", lsz2 * 0.56, WHITE, CYAN, 0.5)
                fy = ly2 + lsz2 * 0.98
            sc_ = 1.35 - 0.35 * back_out(fh / 0.25)
            if NEO:          # bigger line: lands large, settles, light sweeps once
                sc_ = 1.25 - 0.25 * back_out(fh / 0.30)
            al = clamp(fh / 0.08)
            paste_center(zc, shadow, W / 2 + 4, fy + 5, sc_, al * 0.8, fit=True)
            paste_center(zc, fin_t, W / 2, fy, sc_, al, fit=True)
            arr = np.asarray(zc.convert("RGB"), np.float32)
    else:
        fout = 1 - ease_in((t - (tl.DURATION - 0.6)) / 0.6, 2)
        arr *= fin * fout
    return np.clip(arr, 0, 255).astype(np.uint8)


# ------------------------------------------------------------- live-action cutout clips (reveals)
# name -> (folder under assets/video, fps, first frame, speed). Frames are background-removed RGBA;
# track.json holds the smoothed face centre / eye line / chin per frame, so the clip is drawn with
# the SAME face size and eye line as every still (PAIR_FACE / PAIR_EYE).
VIDEO_CUT = {"ganma": ("ganma_walk", 24.0, 18, 0.55), "peach": ("peach_walk", 24.0, 10, 0.55)}   # slow motion
VIDEO_TRIM = {"ganma_walk": (1.12, 0.0), "peach_walk": (1.15, 0.0)}   # (face scale, eye-line shift x H) measured vs the stills
VIDEO_LIFT = {"ganma_walk": (0.85, 1.08, 6), "peach_walk": (1.12, 0.94, 0)}   # gamma, gain, offset: match the stills


@lru_cache(None)
def _vid_track(d):
    import json
    return json.load(open(ROOT / "assets/video" / d / "track.json"))


@lru_cache(6)
def _vid_src(d, i):
    """Source frame as premultiplied float RGBA."""
    a = np.asarray(Image.open(ROOT / "assets/video" / d / f"f{i + 1:03d}.png").convert("RGBA"), np.float32)
    a[..., :3] *= a[..., 3:] / 255
    return a


@lru_cache(6)
def _vid_flow(d, i):
    """Dense optical flow frame i -> i+1 (for motion-compensated slow motion)."""
    import cv2
    ga = cv2.cvtColor(_vid_src(d, i)[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
    gb = cv2.cvtColor(_vid_src(d, i + 1)[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    fl = dis.calc(ga, gb, None)
    return cv2.GaussianBlur(fl, (0, 0), 3)


def _vid_interp(d, i, q):
    """Frame at i + q/4: real in-between frames from optical flow (no double-exposure ghosting)."""
    if q == 0:
        return _vid_src(d, i)
    import cv2
    f = q / 4.0
    A, B, fl = _vid_src(d, i), _vid_src(d, i + 1), _vid_flow(d, i)
    hh, ww = fl.shape[:2]
    gx, gy = np.meshgrid(np.arange(ww, dtype=np.float32), np.arange(hh, dtype=np.float32))
    wa = cv2.remap(A, gx - f * fl[..., 0], gy - f * fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    wb = cv2.remap(B, gx + (1 - f) * fl[..., 0], gy + (1 - f) * fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return wa * (1 - f) + wb * f


@lru_cache(8)
def _vid_frame(d, i, q, h, color):
    a = _vid_interp(d, i, q)
    al = np.maximum(a[..., 3:], 1e-3) / 255
    rgba = np.concatenate([np.clip(a[..., :3] / al, 0, 255), a[..., 3:]], -1).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
    rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=max(1.0, h / 900), percent=55, threshold=2))   # photo-like crispness
    a_ = np.asarray(rgb, np.float32).copy()                    # studio footage: tone-match the stills
    gm, gn, of = VIDEO_LIFT.get(d, (1.0, 1.0, 0))
    a_ = np.clip((a_ / 255) ** gm * 255 * gn + of, 0, 255)
    rng = np.random.default_rng(i * 4 + q)                     # fine film grain so skin is not plastic-smooth
    a_ = np.clip(a_ + rng.normal(0, 3.2, a_.shape[:2])[..., None].astype(np.float32), 0, 255)
    im = Image.fromarray(np.dstack([a_, np.asarray(im.getchannel("A"), np.float32)]).astype(np.uint8), "RGBA")
    im = with_rim(im, color)
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(h / 70))
    g = Image.new("RGBA", im.size, color + (0,)); g.putalpha(a.point(lambda v: int(v * 0.9)))
    return im, g


@lru_cache(None)
def _vid_src_h(d):
    return Image.open(ROOT / "assets/video" / d / "f001.png").height


VIDEO_FADE = (0.79, 0.87)      # fade band (x H) shared with the still cutouts' lower edge


def _fade_rows(im, f):
    a = np.asarray(im).copy()
    a[..., 3] = (a[..., 3] * f[:, None]).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


VIDEO_ON = False          # live-action AI clips retired for the reveals: the press photos are used (code kept)


def video_ok(name):
    return NEO and VIDEO_ON and name in VIDEO_CUT and (ROOT / "assets/video" / VIDEO_CUT[name][0] / "track.json").exists()


def place_video(canvas, name, color, lt, x, eye_y, face_px, glow=1.0):
    """Draw the live-action clip of `name` at local time lt with its face at (x, eye_y), eye-to-chin face_px."""
    d, fps, f0, sp = VIDEO_CUT[name]
    tr = _vid_track(d)
    ff = clamp(f0 + lt * fps * sp, 0, len(tr) - 1.001)
    ff = round(ff * 4) / 4                         # slow motion on quarter-frame steps (flow-interpolated)
    fi = int(ff); fb = ff - fi
    ra, rb = tr[fi], tr[min(fi + 1, len(tr) - 1)]
    r = {k_: ra[k_] * (1 - fb) + rb[k_] * fb for k_ in ("cx", "eye", "chin")}
    src_h = _vid_src_h(d)
    ts, tdy = VIDEO_TRIM.get(d, (1.0, 0.0))
    eye_y = eye_y + tdy * H
    k = face_px * ts / max(1.0, r["chin"] - r["eye"])
    h = int(src_h * k)
    im, g = _vid_frame(d, fi, int(round(fb * 4)), h, color)
    cx_ = x - r["cx"] * k + im.width / 2
    cy_ = eye_y - r["eye"] * k + im.height / 2
    # end at the same line as the stills (PEACH's reveal ends ~0.85 H): soft fade, no feet
    top_ = cy_ - im.height / 2
    yy = top_ + np.arange(im.height, dtype=np.float32)
    f = np.clip((VIDEO_FADE[1] * H - yy) / ((VIDEO_FADE[1] - VIDEO_FADE[0]) * H), 0, 1) ** 1.4
    im = _fade_rows(im, f); g = _fade_rows(g, f)
    if glow > 0.01:
        paste_center(canvas, g, cx_, cy_, alpha=clamp(glow))
    paste_center(canvas, im, cx_, cy_)


CLOSE_UP = 1.6          # reveal close-up: face size relative to the shared pair size
CU_TOP = 0.14           # close-up: head top line (x H), clear of the HUD
CU_EYE = [0.0]
CLOSE_UP = 1.45


@lru_cache(None)
def _head_top_frac(name):
    a = np.asarray(artist(name).getchannel("A"))
    rows = np.nonzero((a > 128).sum(1) > a.shape[1] * 0.02)[0]
    return rows[0] / a.shape[0] if len(rows) else 0.0


GLINT_DX = {"ganma": 0.035, "peach": 0.0}     # eye glint x offset (x H) from the face anchor


def closeup_fx(canvas, cu, color, ex, ey, side, name="ganma"):
    """Close-up accents: a light blade slices across on the cut, then a glint flares on the eyes."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    b = decay(cu, 0.07)
    if b > 0.02:                                   # (B) horizontal light blade at eye height
        y = ey + H * 0.03
        for wdt, a_ in ((H * 0.03, 70), (H * 0.008, 200), (H * 0.002, 255)):
            d.line([(0, y), (W, y)], fill=color + (int(a_ * b),), width=max(1, int(wdt)))
    g = 0.0                                        # (eye glint retired: it read as unnatural)
    if g > 0.02:                                   # (C) star glint on the eyes
        gx = ex + H * GLINT_DX.get(name, 0.0)
        r = H * (0.05 + 0.03 * g)
        col = tuple(int(c * 0.4 + 150) for c in color)
        d.line([(gx - r, ey), (gx + r, ey)], fill=col + (int(255 * g),), width=max(2, H // 400))
        d.line([(gx, ey - r * 0.6), (gx, ey + r * 0.6)], fill=col + (int(220 * g),), width=max(2, H // 500))
        d.ellipse([gx - H * 0.006, ey - H * 0.006, gx + H * 0.006, ey + H * 0.006], fill=(255, 255, 255, int(255 * g)))
    if b > 0.02 or g > 0.02:
        canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(H / 300)))
        canvas.alpha_composite(lay)


@lru_cache(4)
def backdrop_name(label, color):
    """The original outlined background name, scaled so the whole word fits ~90% of the frame width."""
    size = L()["big_bg"]
    for _ in range(6):
        probe = text_img(label, "Orbitron.ttf", size, color, None, 0.05, stroke=3, outline_only=True)
        size *= (W * 0.90) / probe.width
    return text_img(label, "Orbitron.ttf", size, color, None, 0.05, stroke=3, outline_only=True)


def _solo(canvas, t, lt, name, label, color, side, lay, kick):
    cx = W / 2
    # giant outlined name scrolling behind
    if NEO:   # original outlined name, just sized so the whole word sits inside the frame (gentle drift)
        bg_name = backdrop_name(label, color)
        drift = side * W * 0.025 * (lt / tl.BAR - 0.5)
        paste_center(canvas, bg_name, cx - drift, H * 0.42, 1.0, 0.55 + 0.35 * kick)
    else:
        big = text_img(label, "Orbitron.ttf", lay["big_bg"], color, None, 0.05, stroke=3, outline_only=True)
        scroll = (lt * 160 * side) % (big.width * 0.5)
        for k in (-1, 0, 1):
            paste_center(canvas, big, cx + side * (k * big.width) - scroll * side, H * 0.42, 1.0, 0.55 + 0.35 * kick)
    # slam-in
    ent = ease_out(lt / 0.32, 4)
    x0 = cx + side * W * 0.7
    xt = cx + side * (W * 0.14 if not VERTICAL else 0)
    x = x0 + (xt - x0) * ent
    calm_in = NEO and not VERTICAL
    if calm_in:   # calm reveal: no slam - a slow drift in while it rises out of the light
        ent = ease_out(lt / 0.6, 2)
        x = xt + side * W * 0.03 * (1 - ent)
    grow = 1.0 if NEO else 1.0 + 0.04 * lt / tl.BAR * 2
    if NEO and False:   # (story: the transformation is saved for the drop)
        sp = (lt - tl.BAR * 1.0) / (tl.BEAT * 2)
        if sp > 0:
            SWAP[name] = ("scan", clamp(sp) ** 2 * (3 - 2 * clamp(sp))) if sp < 1 else \
                ("full", 0.8 * decay(lt - tl.BAR * 1.0 - tl.BEAT * 2, 0.1))
    fit_begin()
    if video_ok(name):   # live-action clip, background removed, same face size / eye line as the stills
        vl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cu = lt - (tl.BAR - tl.BEAT)                 # last beat: cut to a close-up of the same take
        if cu >= 0:
            zc = CLOSE_UP * (1 + 0.03 * cu / tl.BEAT)
            place_video(vl, name, color, lt, cx + side * W * 0.13, H * 0.32, H * PAIR_FACE * zc, glow=0.7 + 0.5 * decay(cu, 0.1))
        else:
            place_video(vl, name, color, lt, x, H * PAIR_EYE, H * PAIR_FACE, glow=0.7 + 0.3 * kick)
        if ent < 1:
            va = np.asarray(vl).copy(); va[..., 3] = (va[..., 3] * ent).astype(np.uint8)
            vl = Image.fromarray(va, "RGBA")
        canvas.alpha_composite(vl)
        fit_end(canvas, lock=True)        # nothing queued: just closes the fit group
    elif NEO:   # GANMA and PEACH reveals: the SAME on-screen face size and eye line (no per-person auto-fit)
        # photo reveal: rises out of the light with a slow push-in, a light glint crosses the figure,
        # and on the last beat it cuts to a close-up of the same photo
        cu = lt - (tl.BAR - tl.BEAT)
        pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fs_ = H * PAIR_FACE / (FACE_SCALE[name] * FACE_ADJ[name])
        if cu >= 0:
            # close-up: sized so the head (hood / hair) clears the HUD; lens-style focus pull into place
            ex_, ey_ = cx + side * W * (0 if VERTICAL else 0.13), H * 0.32   # portrait/square: centred
            zfs = fs_ * CLOSE_UP * (1 + 0.03 * cu / tl.BEAT)
            eye_, chin_ = FACE[name]
            h_ = zfs * FACE_SCALE[name] * FACE_ADJ[name] / ((chin_ - eye_) / 100)
            above = (eye_ / 100 - _head_top_frac(name)) * h_           # head top distance above the eye line
            ey_ = H * CU_TOP + above                                      # every close-up: head top on the same line
            CU_EYE[0] = ey_
            pull = 1 - ease_out(clamp(cu / 0.16), 3)
            fit_begin()
            place_face(pl, name, color, ex_, ey_, zfs * (1 + 0.10 * pull), glow=0.6 + 0.5 * decay(cu, 0.1))
            fit_end(pl, lock=True)
            if pull > 0.02:
                pl = pl.filter(ImageFilter.GaussianBlur(H * 0.008 * pull))
        else:
            place_face(pl, name, color, x, H * PAIR_EYE, fs_ * (1 + 0.035 * lt / tl.BAR),
                       halo=ent, t=t, glow=0.6 + 0.4 * kick)
        fit_end(pl, lock=True)
        if VERTICAL and cu < 0:   # portrait / square: centre the whole figure, not just the face
            al_ = np.asarray(pl)[..., 3]
            cols_ = np.where(al_.max(0) > 60)[0]
            if len(cols_):
                d_ = int(round(x - (cols_[0] + cols_[-1]) / 2))
                if H < W * 1.2 and name == "peach":     # square: her pose reads left-heavy - nudge right
                    d_ += int(W * 0.09)
                if d_:
                    moved = Image.new("RGBA", (W, H), (0, 0, 0, 0)); moved.paste(pl, (d_, 0)); pl = moved
        yy_ = np.arange(H, dtype=np.float32)
        f_ = np.clip((VIDEO_FADE[1] * H - yy_) / ((VIDEO_FADE[1] - VIDEO_FADE[0]) * H), 0, 1) ** 1.4
        pl = _fade_rows(pl, f_)
        if cu < 0:
            pl = chrome_sweep(pl, (lt - 0.35) / 0.7)
        else:
            pl = chrome_sweep(pl, cu / 0.35)
        if ent < 1:
            pa = np.asarray(pl).copy(); pa[..., 3] = (pa[..., 3] * ent).astype(np.uint8)
            pl = Image.fromarray(pa, "RGBA")
        canvas.alpha_composite(pl)
        if cu >= 0:
            closeup_fx(canvas, cu, color, cx + side * W * (0 if VERTICAL else 0.13), CU_EYE[0], side, name)
    else:
        place_face(canvas, name, color, x, lay["eye_solo"], lay["face_solo"] * grow, halo=ent, t=t,
                   glow=0.9 + 0.6 * kick, echo=1.5 * (1 - ent))
        fit_end(canvas, allow_dx=False, margin=FIT_MARGIN)
    # front name
    ns = lay["name"]
    nm = logo_img(name, int(ns * 1.25), color)
    if VERTICAL:
        nx, ny = cx, H * (0.75 if H > W * 1.2 else 0.70)   # clear of the bottom HUD (T-MINUS / SYNC) line
    else:
        nx, ny = cx - side * W * 0.22, H * 0.48
    if calm_in:   # the name glows in slowly instead of slamming
        s = 1.06 - 0.06 * ease_out(clamp((lt - 0.2) / 0.6), 2)
        paste_center(canvas, nm, nx, ny, s, clamp((lt - 0.2) / 0.45))
    else:
        s = 1.0 + 0.8 * (1 - back_out((lt - 0.15) / 0.28))
        paste_center(canvas, nm, nx, ny, s, clamp((lt - 0.15) / 0.08))
    tag = text_img("DJ", "Anton.ttf", ns * 0.32, color, None, 0.8)
    paste_center(canvas, tag, nx, ny + ns * 0.78, 1.0, clamp((lt - 0.45) / 0.2))


# one shot per beat in bars 10-11; two-shots alternate with solo close-ups
SPLIT_CLOSE = False   # the giant split face close-up broke the scale of the cuts: standing two-shot instead
CUT_SEQ = ["duo2", "ganma_alt", "duo3", "peach_alt", "ganma", "peach", "duo1_close", "flyer"]   # 8 beats, no repeats


@lru_cache(None)
def backlight(color):
    """Soft stage backlight behind the intro duo: a tall haze of colour plus a white core."""
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    cx_, cy_ = W / 8, H / 8 * 0.95
    d = np.sqrt(((xx - cx_) / (W * 0.11)) ** 2 + ((yy - cy_) / (H * 0.17)) ** 2)
    a = np.exp(-d ** 2 * 1.2)
    rgb = np.array(color, np.float32) * 0.8 + 50
    img = np.dstack([np.broadcast_to(rgb, a.shape + (3,)), (a * 75)[..., None]]).astype(np.uint8)
    return Image.fromarray(img, "RGBA").resize((W, H), Image.BILINEAR)


@lru_cache(4)
def _depth_layer(k):
    """Deep navy night: darker at the top and edges (k = 0..10 strength step)."""
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    v = 0.55 * (1 - yy / (H / 4)) ** 1.5 + 0.35 * (np.abs(xx - W / 8) / (W / 8)) ** 2
    a = np.clip(0.25 + v, 0, 0.85) * (k / 10) * 255
    img = np.dstack([np.full_like(a, 2), np.full_like(a, 4), np.full_like(a, 22), a]).astype(np.uint8)
    return Image.fromarray(img, "RGBA").resize((W, H), Image.BILINEAR)


def outro_depth(q):
    return _depth_layer(int(round(clamp(q) * 10)))


@lru_cache(24)
def _ray_fan(step):
    """Two fans of light from behind the logo: cyan sweeping left, magenta sweeping right."""
    sw, sh = W // 2, H // 2
    ox, oy = sw / 2, sh * 0.74
    ang0 = step * 0.6
    out = np.zeros((H, W, 3), np.float32)
    for side, col in ((-1, CYAN), (1, PINK)):
        L = FXL(sw, sh); d = L.draw
        for i in range(9):
            a = math.radians(180 + 90 * (side < 0) * 0 + (i * 9 + ang0 % 9)) if side < 0 else math.radians(-(i * 9 + ang0 % 9))
            a = math.radians((180 + 12 + i * 9 + (ang0 % 9)) if side < 0 else (-12 - i * 9 - (ang0 % 9)))
            w_ = math.radians(1.4 + 0.6 * (i % 3))
            R = math.hypot(sw, sh) * 1.2
            d.polygon([(ox, oy), (ox + R * math.cos(a - w_), oy + R * math.sin(a - w_)),
                       (ox + R * math.cos(a + w_), oy + R * math.sin(a + w_))], fill=int(255 * (1 - i / 11)))
        L = L.blur(sh * 0.012)
        out += fxlib.colorize(L.arr(), col)
    return out


def outro_rays(lt, gain):
    """RGBA layer of the light fans, opening over the first 0.8 s of the outro."""
    q = ease_out(clamp(lt / 0.8), 3)
    if q <= 0.01:
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rgb = _ray_fan(int(lt * 10) % 24) * (0.22 * q * gain)
    a = np.clip(rgb.max(-1), 0, 255)
    col = np.clip(rgb / np.maximum(a[..., None], 1) * 255, 0, 255)
    return Image.fromarray(np.dstack([col, a]).astype(np.uint8), "RGBA")


def chrome_sweep(layer, u):
    """A mirror glint that crosses the figures once (diagonal band), strongest on bright chrome."""
    if not 0 <= u < 1:
        return layer
    a = np.asarray(layer, np.float32).copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pos = -0.3 * W + u * 1.9 * W
    band = np.exp(-(((xx + 0.45 * yy) - pos) / (W * 0.035)) ** 2)
    lum = a[..., :3].mean(-1) / 255
    k = band * (a[..., 3] / 255) * (0.25 + lum ** 1.5) * 0.9
    a[..., :3] = np.minimum(255, a[..., :3] + k[..., None] * np.array([215, 240, 255], np.float32))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


@lru_cache(None)
def backlight_mix():
    """Backlight that is cyan on the left and pink on the right, blending in the middle."""
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    cx_, cy_ = W / 8, H / 8 * 0.95
    d = np.sqrt(((xx - cx_) / (W * 0.13)) ** 2 + ((yy - cy_) / (H * 0.17)) ** 2)
    a = np.exp(-d ** 2 * 1.2)
    k = np.clip((xx - cx_) / (W * 0.10) * 0.5 + 0.5, 0, 1)[..., None]
    rgb = (np.array(CYAN, np.float32) * (1 - k) + np.array(PINK, np.float32) * k) * 0.8 + 50
    img = np.dstack([rgb, (a * 80)[..., None]]).astype(np.uint8)
    return Image.fromarray(img, "RGBA").resize((W, H), Image.BILINEAR)


@lru_cache(16)
def light_shafts(idx, phase):
    """Volumetric stage-light shafts fanning down from behind the duo: soft-edged beams with a
    bright core, drawn supersampled, plus haze and floating dust (crisp at full resolution)."""
    sw, sh = W // 2, H // 2
    ox, oy = sw / 2, -sh * 0.12
    beam, core = FXL(sw, sh), FXL(sw, sh)
    bd, cd = beam.draw, core.draw
    r = sh * 1.7
    for i in range(9):
        a = math.radians(-44 + i * 11 + 2.2 * math.sin(phase / 12 * math.tau + i * 1.3))
        w = math.radians(1.3 + 0.9 * hashf(i, 91))
        lv = int(60 + 60 * hashf(i, 92))
        bd.polygon([(ox, oy), (ox + math.sin(a - w) * r, oy + math.cos(a - w) * r),
                    (ox + math.sin(a + w) * r, oy + math.cos(a + w) * r)], fill=lv)
        cd.line([(ox, oy), (ox + math.sin(a) * r, oy + math.cos(a) * r)], fill=lv + 60, width=1)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    fade = 1.0 - 0.85 * yy ** 0.8                                         # beams thin out toward the floor
    a = (beam.blur(sh * 0.012).arr() * 0.9 + core.blur(sh * 0.003).arr() * 0.7) * fade
    haze = beam.blur(sh * 0.06).arr() * 0.5 * fade                       # light scattering in the smoke
    rng_ = np.random.default_rng(int(phase) + 7 * idx)
    dust = np.zeros((H, W), np.float32)
    n = 260
    xs = rng_.integers(0, W, n); ys = rng_.integers(0, int(H * 0.8), n)
    dust[ys, xs] = rng_.uniform(80, 255, n)
    dust = np.asarray(Image.fromarray(dust.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), np.float32) * 2.2
    dust *= np.clip(beam.blur(sh * 0.02).arr() / 60, 0, 1)                # only visible inside the beams
    alpha = np.clip(a + haze + dust, 0, 255) * (1.0 if idx == 0 else 1.3)
    if idx == 0:
        rgb = np.broadcast_to(np.array(CYAN, np.float32) * 0.55 + 105, (H, W, 3))
    else:
        k = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
        rgb = np.broadcast_to((np.array(CYAN, np.float32) * (1 - k) + np.array(PINK, np.float32) * k) * 0.55 + 105, (H, W, 3))
    return Image.fromarray(np.dstack([rgb, np.clip(alpha, 0, 255)[..., None]]).astype(np.uint8), "RGBA")


@lru_cache(24)
def energy_sil(name, height, color):
    """Duotone glowing silhouette of a cutout (colour * luminance) with a soft outer glow."""
    im = artist_scaled(name, height)
    a = np.asarray(im, np.float32)
    lum = (a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)) / 255
    rgb = np.clip(np.array(color, np.float32) * (0.25 + 0.95 * lum[..., None]) + 255 * lum[..., None] ** 3 * 0.5, 0, 255)
    sil = Image.fromarray(np.dstack([rgb, a[..., 3]]).astype(np.uint8), "RGBA")
    g, pad = artist_glow(name, height, color)
    out = Image.new("RGBA", g.size, (0, 0, 0, 0))
    out.alpha_composite(g); out.alpha_composite(g)
    out.alpha_composite(sil, (pad, pad))
    return out


SYNC_STEPS = ("SYNC 97%", "SYNC 99%", "SYNC 100%", "SYNC COMPLETE")


def _fade_below(im, top, h, cut, band):
    """Fade an energy silhouette (glow pad included) to nothing at screen y = cut."""
    a = np.asarray(im).copy()
    pad = (im.height - h) / 2
    ys = top - pad + np.arange(im.height)
    f = np.clip((cut - ys) / band, 0, 1) ** 1.3
    a[..., 3] = (a[..., 3] * f[:, None]).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


BUILD_GAPS = (0.14, 0.13, 0.12, 0.11)              # face offset (x W) per beat of the build bar: they close in


def sync_link(canvas, gap, power, lt, eye_y):
    """Energy between the two: cyan from GANMA, pink from PEACH, meeting in the middle. Several thin
    jittering strands that multiply and thicken with `power` (0..1), pulsing on the beat."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, x1 = W / 2 - gap * W * 0.55, W / 2 + gap * W * 0.55     # between the two heads, drawn in front
    yc = eye_y + H * 0.02
    n = 2 + int(power * 5)
    pulse = 0.6 + 0.4 * decay(lt, 0.12)
    rng = np.random.default_rng(int(CUR_T[0] * 30))
    for j in range(n):
        amp = H * (0.02 + 0.06 * (j / max(1, n - 1))) * (0.6 + 0.6 * power)
        xs = np.linspace(x0, x1, 18)
        ys = yc + (rng.standard_normal(18) * amp * 0.35) * np.sin(np.linspace(0, math.pi, 18)) + (j - n / 2) * H * 0.004
        pts = list(zip(xs, ys))
        for a_, b_ in zip(pts[:-1], pts[1:]):
            u = (a_[0] - x0) / max(1.0, x1 - x0)
            col = tuple(int(c1 * (1 - u) + c2 * u) for c1, c2 in zip(CYAN, PINK))
            d.line([a_, b_], fill=col + (int(255 * pulse * (0.5 + 0.5 * power)),), width=max(2, int(H * (0.002 + 0.003 * power))))
    core = Image.new("L", (W, H), 0)
    rr = H * 0.035 * (1 + 1.5 * power)
    ImageDraw.Draw(core).ellipse([W / 2 - rr, yc - rr, W / 2 + rr, yc + rr], fill=int(230 * pulse * (0.3 + 0.7 * power)))
    core = core.filter(ImageFilter.GaussianBlur(H * 0.025))
    cl = Image.new("RGBA", (W, H), (200, 160, 255, 0)); cl.putalpha(core)
    g = lay.filter(ImageFilter.GaussianBlur(H * 0.008))
    g2 = lay.filter(ImageFilter.GaussianBlur(H * 0.025))
    canvas.alpha_composite(cl); canvas.alpha_composite(g2); canvas.alpha_composite(g2)
    canvas.alpha_composite(g); canvas.alpha_composite(g); canvas.alpha_composite(lay)


def sync_line(arr, k, lt):
    """Countdown: one horizontal line at the frame centre - cyan from the left, magenta from the
    right - that grows longer and thicker on every hit (97 -> 98 -> 99 %), flashing on the beat."""
    reach = (0.30, 0.42, 0.50)[k] * ease_out(clamp(lt / 0.10), 3) + (0.0, 0.30, 0.42)[k] * (1 - ease_out(clamp(lt / 0.10), 3))
    th = max(1, int(H * (0.0015 + 0.0012 * k)))
    flash = 1.0 + 1.2 * decay(lt, 0.08)
    y = H // 2
    xs = np.arange(W, dtype=np.float32)
    fall = np.clip(1 - np.abs(xs - W / 2) / (W * reach + 1), 0, 1) ** 0.6          # bright centre, fading ends
    out = arr.copy()
    for side, col in ((xs < W / 2, CYAN), (xs >= W / 2, PINK)):
        m = (fall * side)[None, :, None]
        c = np.array(col, np.float32)
        out[y - th * 5: y + th * 5] += m * c * 0.25 * flash                         # soft glow
        out[y - th: y + th] += m * (c * 0.6 + 120) * flash                          # bright core
    return out


def sync_collide(canvas, k, lt):
    """Countdown without numbers: GANMA (cyan) and PEACH (pink) close in on each hit (k = 0,1,2)
    and merge at k = 3 (the silent beat). A small HUD line reports the sync level."""
    gaps = (0.09, 0.065, 0.035, 0.0)               # continues the build bar's beat-by-beat approach
    g0 = gaps[max(0, k - 1)] if k else BUILD_GAPS[-1]
    q = back_out(clamp(lt / 0.13)) if k < 3 else ease_out(clamp(lt / 0.10), 3)
    gap = (g0 + (gaps[k] - g0) * q) * W
    eye_y, face = (H * PAIR_EYE, H * PAIR_FACE) if NEO else (H * 0.30, H * (0.052 + 0.004 * k))   # same scale as every pair shot
    merge = 1.0 if k < 3 else 1 - clamp(lt / 0.35)
    # both figures end on the same line: fade them out together just above the shorter one's edge
    bottoms = []
    for nm in ("ganma", "peach"):
        eye, chin = FACE[nm]
        h = face * FACE_SCALE[nm] * FACE_ADJ[nm] / ((chin - eye) / 100)
        bottoms.append(eye_y - eye / 100 * h + h)
    cut = min(bottoms) - H * 0.02
    for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
        if merge <= 0.01:
            break
        eye, chin = FACE[nm]
        h = int(face * FACE_SCALE[nm] * FACE_ADJ[nm] / ((chin - eye) / 100))
        im = _fade_below(energy_sil(nm, h, col if k < 3 else (235, 245, 255)), eye_y - eye / 100 * h, h, cut, H * 0.10)
        w = artist(nm).width * h / artist(nm).height
        fx = W / 2 + sgn * gap
        icx = fx - (FACE_X[nm] - 0.5) * w
        top = eye_y - eye / 100 * h
        paste_center(canvas, im, icx, top + h / 2, alpha=merge * (0.9 if k < 3 else 1.0))
    # (countdown: the energy between them is now the single centre line - see sync_line)
    # HUD sync line (small, bottom centre) with a thin progress bar
    txt = SYNC_STEPS[k]
    a_ = clamp(lt / 0.06) * (1 if k < 3 else 1 - clamp((lt - 0.3) / 0.15))
    if a_ > 0.01:
        ti = text_img(txt, "Orbitron.ttf", H * 0.032, WHITE, CYAN if k < 3 else PINK, 0.25)
        paste_center(canvas, ti, W / 2, H * 0.80, 1.0, a_)      # well inside the bars and the build zoom
        d = ImageDraw.Draw(canvas)
        bw = W * 0.22
        val = (0.97, 0.99, 1.0, 1.0)[k]
        y = H * 0.83
        d.rectangle([W / 2 - bw / 2, y, W / 2 + bw / 2, y + 2], fill=(120, 140, 180, int(120 * a_)))
        d.rectangle([W / 2 - bw / 2, y - 1, W / 2 - bw / 2 + bw * val, y + 3], fill=(CYAN if k < 3 else PINK) + (int(255 * a_),))


@lru_cache(8)
def _title_words(txt, color):
    """Word images sized so the whole title is ~62% of the frame width, plus their x offsets."""
    words = txt.split()
    base = H * 0.105
    imgs = [text_img(w_, "Anton.ttf", int(base), WHITE, color, 0.18) for w_ in words]
    def vis(im):
        bb = im.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
        return (bb[2] - bb[0]) if bb else im.width
    gap = base * 0.55
    total = sum(vis(i) for i in imgs) + gap * (len(imgs) - 1)
    k = W * 0.62 / total
    size = int(base * k / 2) * 2
    imgs = [text_img(w_, "Anton.ttf", size, WHITE, color, 0.18) for w_ in words]
    vws = [vis(i) for i in imgs]
    gap *= k
    total = sum(vws) + gap * (len(imgs) - 1)
    xs, x = [], -total / 2
    for vw in vws:
        xs.append(x + vw / 2)
        x += vw + gap
    return imgs, xs


def title_slam(canvas, txt, lt, out, color, cx, cy):
    """Intro card title: each word flies in from deep space onto a beat (0.14 s) and lands hard,
    a blade of light sweeps across once both have landed, the title creeps forward, and in the
    last ~0.2 s it punches out past the camera into the next card."""
    imgs, xs = _title_words(txt, color)
    lands = [k * 2 * tl.BEAT for k in range(len(imgs))]            # one word every two beats
    exit_t = out - 0.20
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    creep = 1.0 + 0.05 * clamp(lt / out)
    for im, x, t0 in zip(imgs, xs, lands):
        dt = lt - t0
        if dt < -0.14:
            continue
        q = clamp((dt + 0.14) / 0.14)
        sc = (4.0 - 3.0 * ease_out(q, 3)) * creep                    # from 4x to 1x: arrives fast
        al = clamp(q * 1.6)
        if lt >= exit_t:                                               # punch out toward the viewer
            e = clamp((lt - exit_t) / 0.20)
            sc *= 1 + 5.0 * e ** 2
            al *= 1 - e ** 1.5
        jitter = (hashf(int(lt * 60), 3) - 0.5) * H * 0.012 * decay(dt, 0.06) if dt >= 0 else 0
        paste_center(layer, im, cx + x * sc, cy + jitter, sc, al)
    # light sweep across the letters once all words have landed
    ds = lt - lands[-1] - 0.05
    if 0 <= ds < 0.45 and lt < exit_t:
        a = np.asarray(layer.getchannel("A"), np.float32)
        xx = np.arange(W, dtype=np.float32)[None, :]
        yy = np.arange(H, dtype=np.float32)[:, None]
        pos = -0.2 * W + 1.4 * W * ease_in_out_s(ds / 0.45)
        band = np.exp(-(((xx + (yy - cy) * 0.35) - pos) / (W * 0.03)) ** 2)
        hl = np.clip(band * a, 0, 255)
        sweep = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        sweep.putalpha(Image.fromarray(hl.astype(np.uint8)))
        layer.alpha_composite(sweep)
    canvas.alpha_composite(layer)


_SHARD_CACHE = {}


def _title_particles(ti, key):
    """Sample glowing points from the title's letter shapes (relative to the image centre)."""
    if key in _SHARD_CACHE:
        return _SHARD_CACHE[key]
    a = np.asarray(ti.getchannel("A"))
    ys, xs = np.nonzero(a[::5, ::5] > 170)
    rng_ = np.random.default_rng(len(xs))
    pick = rng_.choice(len(xs), min(1800, len(xs)), replace=False)
    pts = np.stack([xs[pick] * 5 - ti.width / 2, ys[pick] * 5 - ti.height / 2], 1).astype(np.float32)
    d = pts / (np.linalg.norm(pts, axis=1, keepdims=True) + 1e-3)
    d += rng_.normal(0, 0.35, d.shape)
    spd = rng_.uniform(0.5, 1.6, len(pts))[:, None]
    mix = rng_.uniform(0, 1, len(pts))
    _SHARD_CACHE[key] = (pts, d, spd, mix)
    return _SHARD_CACHE[key]


def title_shatter(canvas, ti, cx, cy, sc0, e, color, idx):
    """The title explodes into light particles flying toward the camera, while the film's two neon
    triangles (cyan / magenta) spin out of the frame behind them."""
    nb = fxlib.neon_cross_set(cx / 2, cy / 2, W // 2, H // 2, e * 0.30 + 0.02, life=0.36)
    if nb is not None:
        a = np.clip(nb, 0, 255)
        lay = Image.fromarray(np.dstack([a, a.max(-1, keepdims=True)]).astype(np.uint8), "RGBA")
        canvas.alpha_composite(lay)
    pts, d, spd, mix = _title_particles(ti, (id(ti), ti.size))
    zoom = sc0 * (1 + 2.2 * e ** 1.4)                                  # rushing toward the camera
    pos = pts * zoom + d * spd * (e ** 1.3) * W * 0.55
    rad = (1.2 + 3.5 * e * spd[:, 0]) * (W / 1920)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(L)
    fade = (1 - e) ** 1.2
    for (x, y), r, m in zip(pos, rad, mix):
        c = tuple(int(color[i] * (1 - m) + 255 * m) for i in range(3))
        dr.ellipse([cx + x - r, cy + y - r, cx + x + r, cy + y + r], fill=c + (int(255 * fade),))
    glow = L.filter(ImageFilter.GaussianBlur(H * 0.006))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(glow)
    canvas.alpha_composite(L)


def pair_emblem(lt):
    """The film's nested triangles as a halo of light BEHIND the duo: big and low, so the base hides
    behind their bodies and only the apex and sides frame the heads. Drawn in fast as crisp lines,
    then it settles into soft, dim light with a small pulse on each beat and a slow drift."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    R = H * 0.62
    cx, cy = W / 2, H * 0.06 + R                     # apex near the top, base below the bodies
    settle = 1 - 0.30 * ease_out(clamp((lt - 0.18) / 0.3), 2)   # crisp while drawing, then soft
    pulse = 0.25 * decay(lt % tl.BEAT, 0.10)
    rot = 4.0 * math.sin(lt * 1.3)                   # slow drift, never far from upright
    for g, fr in enumerate((0.62, 0.81, 1.0)):
        q = ease_out(clamp((lt - 0.03 * g) / 0.16), 2)
        pts = fxlib.tri_stroke(cx, cy, R * fr, q)
        if len(pts) > 1:
            if rot:
                c_, s_ = math.cos(math.radians(rot * (1 if g % 2 else -1))), math.sin(math.radians(rot * (1 if g % 2 else -1)))
                pts = [(cx + (x - cx) * c_ - (y - cy) * s_, cy + (x - cx) * s_ + (y - cy) * c_) for x, y in pts]
            a = int(255 * min(1.0, (0.85 * settle + pulse)))
            d.line(pts, fill=fxlib.TRI_COLS[g] + (a,), width=max(2, int(H * 0.0025)), joint="curve")
    soft = L.filter(ImageFilter.GaussianBlur(H * 0.018))
    glow = L.filter(ImageFilter.GaussianBlur(H * 0.006))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(soft); out.alpha_composite(soft); out.alpha_composite(soft)
    out.alpha_composite(glow); out.alpha_composite(glow)
    lines = np.asarray(L).copy()
    lines[..., 3] = (lines[..., 3] * (0.5 + 0.5 * (1 - (1 - settle) / 0.30))).astype(np.uint8)   # thin core fades most
    out.alpha_composite(Image.fromarray(lines, "RGBA"))
    return out


def light_blade(lt):
    """A vertical blade of white light slashes down through the centre: cyan spill left, pink right."""
    q = ease_out(clamp(lt / 0.08), 3)                 # slices top -> bottom in 80 ms
    fade = 0.45 + 0.55 * decay(lt, 0.15)
    yb = int(H * q)
    xs = np.arange(W, dtype=np.float32) - W / 2
    core = np.exp(-(xs / (W * 0.0018)) ** 2)
    halo = np.exp(-(np.abs(xs) / (W * 0.010)))
    a = np.zeros((H, W), np.float32)
    a[:yb] = np.clip(core * 255 + halo * 70, 0, 255)[None, :]
    rgb = np.zeros((H, W, 3), np.float32)
    side = (xs < 0)[None, :, None]
    spill = np.where(side, np.array(CYAN, np.float32), np.array(PINK, np.float32))
    w = core[None, :, None]
    rgb[:] = spill * (1 - w) + 255 * w
    a *= fade
    tip = np.exp(-((np.arange(H) - yb) / (H * 0.02)) ** 2)[:, None] * core[None, :] * 255 * (q < 1)
    a = np.clip(a + tip, 0, 255)
    return Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA")


# android costume shots: (face-size trim, extra x offset toward the centre) measured on screen
SOLO_TRIM = {"ganma_alt": (1.08, -0.04, 0.0), "peach_alt": (1.45, 0.0, -0.035)}   # (scale, dx, dy) x W/H


def _rapid_cuts(canvas, t, lay):
    i = max(0, sum(1 for c in tl.CUTS if c <= t) - 1)
    lt = t - tl.CUTS[i]
    cx, cy = W / 2, H / 2
    shot = CUT_SEQ[i]
    if NEO and shot == "flyer":       # the flyer LED wall broke the world (no lasers): the two androids instead
        shot = "pair"
    pop = 1.25 - 0.25 * back_out(lt / 0.15)
    if shot in ("ganma_alt", "peach_alt", "duo2", "duo3") or (shot == "duo1_close" and not NEO):
        cyber_on("duo1" if shot == "duo1_close" else shot, lt - tl.BEAT / 2)
    if shot == "flyer" and NEO:
        # the flyer as a giant LED wall: coarse glowing pixels, no frame
        paste_center(canvas, led_wall("flyer"), cx, cy, 1.0 + 0.12 * (pop - 1), alpha=0.95)
    elif shot == "flyer":
        # the original flyer as a big framed photo
        pnl = photo_panel("flyer", int(H * 0.66), VIOLET, -2)
        paste_center(canvas, pnl, cx, cy, pop, fit=True)
    elif shot in ("ganma_alt", "peach_alt", "ganma", "peach"):
        close = False
        if NEO and shot == "peach_alt":
            # PEACH's second android look: the holographic DJ bodysuit (the long-coat second look had
            # doll-like proportions); her main android follows two beats later as a close-up
            shot = "peach_ex"
        elif NEO and shot == "peach":
            close = True
        nm, col = ("ganma", CYAN) if shot.startswith("ganma") else ("peach", PINK)
        off = (-1 if nm == "ganma" else 1) * W * (0.12 if not VERTICAL else 0.0)
        if NEO and shot in ("ganma", "peach") and not (tl.BEAT / 2 <= lt < tl.BEAT / 2 + 0.08):
            SWAP[shot] = ("full", decay(lt, 0.06), "wire" if lt < 0.05 else "chrome")      # android; human flash on the "and"
        if NEO and not VERTICAL:
            # same face size / eye line / x / lower fade / name placement as the reveals
            side = -1 if nm == "ganma" else 1
            tgt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fit_begin()
            trim, dx_, dy_ = SOLO_TRIM.get(shot, (1.0, 0.0, 0.0))
            if close:
                trim, dy_ = CLOSE_UP, 0.40 - PAIR_EYE
            place_face(tgt, shot, col, cx + side * W * (0.14 + dx_), H * (PAIR_EYE + dy_),
                       H * PAIR_FACE * trim * (1 + 0.03 * lt / tl.BEAT) / (FACE_SCALE[nm] * FACE_ADJ[shot]),
                       glow=1.2, echo=1.4 * decay(lt, 0.12))
            fit_end(tgt, lock=True)
            yy = np.arange(H, dtype=np.float32)
            f = np.clip((VIDEO_FADE[1] * H - yy) / ((VIDEO_FADE[1] - VIDEO_FADE[0]) * H), 0, 1) ** 1.4
            canvas.alpha_composite(_fade_rows(tgt, f))
            nm_img = logo_img(nm, int(lay["name"] * 1.25), col)
            paste_center(canvas, nm_img, cx - side * W * 0.22, H * 0.48, pop)
            return
        fit_begin()
        place_face(canvas, shot, col, cx + off + (W * (0.06 if nm == "peach" else -0.02) if VERTICAL and H < W * 1.2 else 0.0),
                   lay["eye_close"], lay["face_close"] * (1 + 0.05 * lt / tl.BEAT),
                   glow=1.2, echo=1.4 * decay(lt, 0.12))
        fit_end(canvas)
        big = logo_img(nm, int(lay["name"] * 1.35), col)
        if VERTICAL:
            paste_center(canvas, big, cx, H * (0.76 if H > W * 1.2 else 0.70), pop)
        else:
            paste_center(canvas, big, cx - off * 2.0, H * 0.78, pop)
    elif shot in ("pair", "pair_alt"):
        # the two press-kit portraits side by side (main looks / second looks)
        sfx = "_alt" if shot == "pair_alt" else ""
        if NEO and not sfx:
            for nm_ in ("ganma", "peach"):
                if not (tl.BEAT / 2 <= lt < tl.BEAT / 2 + 0.08):      # human flash on the "and"
                    SWAP[nm_] = ("full", 0.0, "chrome")
        if NEO and not sfx:
            # the triangle emblem draws itself behind them, a blade of light splits the frame between them
            canvas.alpha_composite(pair_emblem(lt))
        fit_begin()
        for nm, col, sgn in (("ganma", CYAN, -1), ("peach", PINK, 1)):
            dx = W * PAIR_DX if NEO and not sfx else lay["duo_dx"] * 0.95
            place_face(canvas, nm + sfx, col, cx + sgn * dx, lay["eye_pair"], lay["face_pair"],
                       halo=1.0, t=t,
                       glow=1.2, echo=1.0 * decay(lt, 0.15))
        fit_end(canvas, margin=FIT_MARGIN, lock=NEO and not sfx)
        if NEO and not sfx:
            canvas.alpha_composite(light_blade(lt))
        else:
            paste_center(canvas, cross_img(int(lay["cnt"] * 0.32), VIOLET), cx, cy * 0.95, pop)
    elif shot == "duo1_close" and NEO and SPLIT_CLOSE:
        # split close-up: GANMA left (cyan), PEACH right (magenta), a blade of light between them
        flash = tl.BEAT / 2 <= lt < tl.BEAT / 2 + 0.08            # human flashback on the "and"
        push = 1.0 + 0.05 * lt / tl.BEAT
        for nm, col, side in (("ganma", CYAN, -1), ("peach", PINK, 1)):
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            wash = Image.new("RGBA", (W, H), col + (38,))
            layer.alpha_composite(wash)
            if not flash:
                SWAP[nm] = ("full", 0.0, "chrome")
            place_face(layer, nm, col, W / 2 + side * W * 0.24, H * 0.40, H * 0.17 * push / (FACE_SCALE[nm] * FACE_ADJ[nm]),
                       glow=0.6, echo=0.8 * decay(lt, 0.12))
            SWAP.pop(nm, None)
            a = np.asarray(layer).copy()
            if side < 0:
                a[:, W // 2:, 3] = 0
            else:
                a[:, :W // 2, 3] = 0
            canvas.alpha_composite(Image.fromarray(a, "RGBA"))
        canvas.alpha_composite(light_blade(lt))
    elif shot == "duo1_close":
        # faces: the standing two-shot pushed in close
        ltb = t - tl.CUTS[6]
        # push in, but keep both heads (hat + hair) inside the frame
        h = fit_h("duo1", W * 0.92, H * 10) * (1.0 if not VERTICAL else 1.05) * (1 + 0.04 * ltb)
        top_ = H * (0.05 if not VERTICAL else 0.22)
        if NEO:      # same scale as the other two-shots, spotlit inside the triangle emblem, cyborg look (human flash on the "and")
            h = fit_h("duo1", W * 0.60, H * 0.80) * 0.74 * (1 + 0.02 * ltb)   # near the pair-shot face size, more body
            top_ = H * 0.13
            if VERTICAL:   # portrait / square: the width limit made them tiny at the top - fill the frame instead
                h = fit_h("duo1", W * 0.96, H * (0.60 if H > W * 1.2 else 0.66)) * (1 + 0.02 * ltb)
                top_ = H * (0.25 if H > W * 1.2 else 0.10)
            canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 2, 10, 110)))
            canvas.alpha_composite(backlight_mix())
            canvas.alpha_composite(pair_emblem(lt))
            if not (tl.BEAT / 2 <= lt < tl.BEAT / 2 + 0.08):
                SWAP["duo1"] = ("var", "cyber", 0.0)
        tgt = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if NEO else canvas
        fit_begin()
        place_artist(tgt, "duo1", VIOLET if NEO else WHITE, cx + (W * 0.05 if VERTICAL and H < W * 1.2 else 0.0), top_ + h, h,
                     glow=0.45 if NEO else 1.0,
                     echo=1.2 * decay(lt, 0.12))
        fit_end(tgt, margin=(LETTERBOX + 0.04) if NEO else FIT_MARGIN)
        if NEO:      # waist-up photo: its lower edge melts away instead of a hard cut
            a_ = np.asarray(tgt).copy()
            yy = np.arange(H, dtype=np.float32)
            f = np.clip((top_ + h * 0.995 - yy) / (h * 0.09), 0, 1) ** 1.2   # only the photo's very bottom edge
            a_[..., 3] = (a_[..., 3] * f[:, None]).astype(np.uint8)
            canvas.alpha_composite(Image.fromarray(a_, "RGBA"))
        sq_ = VERTICAL and H < W * 1.2         # square: same title size and height as the other lock-ups
        paste_center(canvas, logo(int(lay["logo"] * (1.3 if sq_ else 1.1))), cx, H * (0.84 if not VERTICAL else (0.74 if sq_ else 0.80)),
                     1.3 - 0.3 * back_out(ltb / 0.2), fit=True)
    else:  # full-figure two-shots
        full = shot in ("duo2", "duo3")
        h = fit_h(shot, W * 0.98, H * (1.0 if full else 0.9)) * (1.06 + 0.06 * lt / tl.BEAT)
        base = H * 0.5 + h / 2 if full else H * 0.98
        if VERTICAL and not full:
            base = H * 0.5 + h / 2
        fit_begin()
        place_artist(canvas, shot, PINK if shot == "duo3" else CYAN, cx, base, h, glow=1.1,
                     echo=1.4 * decay(lt, 0.12))
        fit_end(canvas)


def _marquee(canvas, t, lay):
    txt = f"  {NAME_A} × {NAME_B}  ·  {TXT_SUB}  ·"
    size = int(lay["logo"] * 0.34)
    im = text_img(txt, "Anton.ttf", size, WHITE, None, 0.35)
    bar_h = int(size * 1.6)
    y = int(H * (0.06 if not VERTICAL else 0.10))
    band = Image.new("RGBA", (W, bar_h), PINK + (210,))
    canvas.alpha_composite(band, (0, y))
    off = int((t * 300) % im.width)
    for k in range(-1, W // im.width + 2):
        blit(canvas, im, k * im.width - off, y + (bar_h - im.height) // 2)


# ------------------------------------------------------------- driver
def _worker_init(vertical, sacred=False, mandala="glass", countdown="plain"):
    setup(vertical, sacred, mandala, countdown)


def _render(i):
    return frame(i / tl.FPS).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--preview", type=float, nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--sacred", action="store_true", help="god rays, rose window, halos, gold dust")
    ap.add_argument("--audio", default=None, help="soundtrack name, e.g. canon -> output/soundtrack_canon.wav")
    ap.add_argument("--mandala", default="glass", choices=["glass", "neon", "gold", "prism", "seal", "seal-lotus", "seal-star", "seal-circle", "merkaba", "hex12", "infinity", "vesica"],
                    help="neon = chosen design for the final cut")
    ap.add_argument("--countdown", default="plain", choices=["plain", "neon", "hud", "sacred"])
    ap.add_argument("--neo", action="store_true", help="Neo-Tokyo city, rain and procedural VJ loops")
    ap.add_argument("--uhd", action="store_true", help="render 3840x2160 (4K)")
    args = ap.parse_args()
    if args.uhd:
        os.environ["PR_UHD"] = "1"
    setup(args.vertical, args.sacred, args.mandala, args.countdown)
    mtag = "" if args.mandala == "glass" else f"_mandala-{args.mandala}"
    global NEO, GOLD
    if args.neo:
        os.environ["PR_NEO"] = "1"
        NEO = True
        GOLD = VIOLET                      # no yellow / gold in the cool cut
        CD_COL["0"] = VIOLET
        mtag += "_neo"
    OUT.mkdir(exist_ok=True)
    tag = f"{W}x{H}"

    if args.preview is not None:
        for t in args.preview:
            p = OUT / f"preview_{tag}{mtag}_{t:05.2f}.png"
            Image.fromarray(frame(t)).save(p)
            print("wrote", p)
        return

    nframes = int(round(tl.DURATION * tl.FPS))
    silent = OUT / f"GANMA_PEACH_opening_{tag}_{'sacred_' if args.sacred else ''}nosound{mtag}.mp4"
    f0, f1 = 0, nframes
    if os.environ.get("PR_RANGE"):        # render only frames a:b into a numbered part (long 4K renders in chunks)
        f0, f1 = (int(v) for v in os.environ["PR_RANGE"].split(":"))
        f1 = min(f1, nframes)
        silent = silent.with_name(silent.stem + f"_part{f0:04d}.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(tl.FPS), "-i", "-",
           "-c:v", "libx264", "-preset", os.environ.get("PR_X264_PRESET", "slow"), "-crf", "12", "-tune", "film",
           "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-movflags", "+faststart", str(silent)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(args.jobs, initializer=_worker_init, initargs=(args.vertical, args.sacred, args.mandala, args.countdown)) as pool:
        for k, buf in enumerate(pool.imap(_render, range(f0, f1), chunksize=4), start=f0):
            proc.stdin.write(buf)
            if k % 60 == 0:
                print(f"  frame {k}/{nframes}", file=sys.stderr, flush=True)
    proc.stdin.close()
    proc.wait()
    print("wrote", silent)

    wav = OUT / (f"soundtrack_{args.audio}.wav" if args.audio else "soundtrack.wav")
    if wav.exists() and not NEO:          # (NEO: add_flourish.py makes the final with sound; skip the extra copy)
        suffix = (args.audio + ("_sacred" if args.sacred else "") + mtag) if args.audio else "sound"
        withsound = OUT / f"GANMA_PEACH_opening_{tag}_{suffix}.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                        "-shortest", "-movflags", "+faststart", str(withsound)], check=True)
        print("wrote", withsound)


if __name__ == "__main__":
    main()
