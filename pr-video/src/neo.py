"""Neo-Tokyo layer and procedural VJ loops (no third-party footage).

    city(canvas, t, W, H, amount)      skyline silhouettes with lit windows + vertical neon kanji signs
    vj(t, W, H, kick, section, amount)  additive VJ loop (float RGB) that changes pattern every bar
    rain(arr, t, amount)               diagonal rain streaks over the whole picture
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from fxlib import FXL

import timeline as tl

FONTS = Path(__file__).resolve().parent.parent / "assets/fonts"
CYAN, PINK, VIOLET, AMBER = (0, 205, 255), (255, 30, 205), (140, 95, 255), (255, 170, 60)
SIGNS = ["東京", "始動", "電脳", "二人", "舞台", "未来", "夜光", "覚醒", "ネオン", "ガンマ", "ピーチ"]


def _font(size, jp=True):
    return ImageFont.truetype(str(FONTS / ("NotoSansJP-Black.ttf" if jp else "Anton.ttf")), int(size))


def _hash(*a):
    h = 0
    for v in a:
        h = (h * 1000003) ^ int(v * 1000)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


@lru_cache(None)
def _skyline(W, H, layer):
    """One parallax layer of buildings (RGBA, twice the width for scrolling)."""
    rng = np.random.default_rng(7 + layer)
    w2 = W * 2
    hh = int(H * (0.42 if layer == 0 else 0.30))
    im = Image.new("RGBA", (w2, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 0
    body = (6, 8, 22, 255) if layer == 0 else (12, 14, 34, 255)
    while x < w2:
        bw = int(rng.uniform(0.03, 0.08) * W)
        bh = int(rng.uniform(0.35, 1.0) * hh)
        d.rectangle([x, hh - bh, x + bw, hh], fill=body)
        # windows
        for wy in range(hh - bh + 8, hh - 4, 10):
            for wx in range(x + 4, x + bw - 4, 8):
                if rng.random() < 0.28:
                    c = [CYAN, PINK, AMBER, (200, 220, 255)][int(rng.integers(0, 4))]
                    a = int(rng.uniform(80, 200) * (0.6 if layer else 1.0))
                    d.rectangle([wx, wy, wx + 3, wy + 4], fill=c + (a,))
        # antenna / rooftop light
        if rng.random() < 0.4:
            d.line([(x + bw // 2, hh - bh), (x + bw // 2, hh - bh - 18)], fill=(80, 90, 120, 255), width=2)
            d.ellipse([x + bw // 2 - 3, hh - bh - 22, x + bw // 2 + 3, hh - bh - 16], fill=PINK + (255,))
        x += bw + int(rng.uniform(0, 0.01) * W)
    return im


@lru_cache(None)
def _sign(text, size, color):
    """Vertical neon kanji/katakana sign (RGBA)."""
    f = _font(size)
    chars = list(text)
    pad = int(size * 0.5)
    w = int(size * 1.3) + pad * 2
    h = int(size * 1.15 * len(chars)) + pad * 2
    core = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(core)
    for i, ch in enumerate(chars):
        d.text((pad + size * 0.15, pad + i * size * 1.15), ch, font=f, fill=255)
    frame = Image.new("L", (w, h), 0)
    ImageDraw.Draw(frame).rounded_rectangle([pad * 0.5, pad * 0.5, w - pad * 0.5, h - pad * 0.5], radius=8, outline=200, width=3)
    a = Image.fromarray(np.maximum(np.asarray(core), np.asarray(frame)))
    glow = a.filter(ImageFilter.GaussianBlur(size / 5)).point(lambda v: min(255, int(v * 3.0)))
    out = Image.new("RGBA", (w, h), color + (0,))
    out.putalpha(glow)
    hot = Image.new("RGBA", (w, h), tuple(int(c * 0.4 + 255 * 0.6) for c in color) + (0,))
    hot.putalpha(a)
    out.alpha_composite(hot)
    return out


LOGOS = Path(__file__).resolve().parent.parent / "assets/logos"
BOARDS = ["ganma", "cross", "peach", "cross"]     # logos only (rounded icon boards read as pop)


def _tint(alpha, color):
    im = Image.new("RGBA", alpha.size, color + (0,))
    im.putalpha(alpha)
    return im


@lru_cache(None)
def _icon(kind, size):
    """Neon pictogram drawn with lines (L mask)."""
    S = int(size)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    w = max(3, S // 14)
    c = S / 2
    if kind == "headphones":
        d.arc([S * 0.2, S * 0.15, S * 0.8, S * 0.75], 180, 360, fill=255, width=w)
        d.rounded_rectangle([S * 0.15, S * 0.45, S * 0.32, S * 0.8], radius=S // 12, outline=255, width=w)
        d.rounded_rectangle([S * 0.68, S * 0.45, S * 0.85, S * 0.8], radius=S // 12, outline=255, width=w)
    elif kind == "vinyl":
        for r in (0.4, 0.28, 0.08):
            d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], outline=255, width=w)
    elif kind == "play":
        d.polygon([(S * 0.3, S * 0.2), (S * 0.8, c), (S * 0.3, S * 0.8)], outline=255, width=w)
    elif kind == "eq":
        for i, hgt in enumerate((0.35, 0.6, 0.45, 0.7, 0.3)):
            x = S * (0.18 + i * 0.16)
            d.line([(x, S * 0.85), (x, S * (0.85 - hgt))], fill=255, width=w * 2)
    elif kind == "bolt":
        d.polygon([(S * 0.55, S * 0.1), (S * 0.25, S * 0.55), (S * 0.48, S * 0.55), (S * 0.4, S * 0.9),
                   (S * 0.75, S * 0.42), (S * 0.52, S * 0.42)], outline=255, width=w)
    elif kind == "cross":
        d.line([(S * 0.25, S * 0.25), (S * 0.75, S * 0.75)], fill=255, width=w * 2)
        d.line([(S * 0.75, S * 0.25), (S * 0.25, S * 0.75)], fill=255, width=w * 2)
    return m


@lru_cache(None)
def _board(kind, h, color):
    """Holographic billboard: dark translucent panel, neon frame, logo or icon, scanlines."""
    h = int(h)
    if kind in ("ganma", "peach"):
        lg = Image.open(LOGOS / f"{kind}_logo_white.png").getchannel("A")
        ch = int(h * (0.55 if kind == "ganma" else 0.42))
        lg = lg.resize((int(lg.width * ch / lg.height), ch), Image.LANCZOS)
        w = int(lg.width + h * 0.5)
        content = lg
    else:
        w = h
        content = _icon(kind, int(h * 0.7))
    im = Image.new("RGBA", (w, h), (4, 8, 24, 150))
    cnt = _tint(content, tuple(int(c * 0.5 + 255 * 0.5) for c in color))
    glow = _tint(content.filter(ImageFilter.GaussianBlur(h / 25)).point(lambda v: min(255, int(v * 2.5))), color)
    ox, oy = (w - content.width) // 2, (h - content.height) // 2
    im.alpha_composite(glow, (ox, oy))
    im.alpha_composite(cnt, (ox, oy))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 4):                                  # scanlines
        d.line([(0, y), (w, y)], fill=(0, 0, 0, 60))
    d.rectangle([1, 1, w - 2, h - 2], outline=color + (255,), width=3)
    out = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    fr = Image.new("L", out.size, 0)
    ImageDraw.Draw(fr).rectangle([20, 20, 20 + w, 20 + h], outline=255, width=6)
    out.alpha_composite(_tint(fr.filter(ImageFilter.GaussianBlur(10)), color))
    out.alpha_composite(im, (20, 20))
    return out


SHOW_BOARDS = False


def city(canvas, t, W, H, amount=1.0):
    if amount <= 0.02:
        return
    for layer, speed, y_off, al in ((1, 6, 0.70, 0.7), (0, 14, 0.58, 1.0)):
        sk = _skyline(W, H, layer)
        x = int((t * speed) % W)
        part = sk.crop((x, 0, x + W, sk.height))
        if amount < 1:
            part = part.copy()
            part.putalpha(part.getchannel("A").point(lambda v: int(v * amount * al)))
        canvas.alpha_composite(part, (0, int(H * y_off)))
    # holographic billboards (logos / x icons) - retired: they read as UI buttons and looked pop
    if not SHOW_BOARDS:
        return
    n = len(BOARDS)
    for i, kind in enumerate(BOARDS):
        col = [CYAN, PINK, VIOLET][i % 3] if kind not in ("ganma", "peach") else (CYAN if kind == "ganma" else PINK)
        hgt = H * (0.11 if kind in ("ganma", "peach") else 0.085)
        bd = _board(kind, hgt, col)
        span = W + bd.width
        x = int(((i + 0.5) / n * span - t * 14) % span) - bd.width
        y = int(H * (0.47 + 0.1 * _hash(i, 3)))
        g = _hash(i, int(t * 15))
        flick = 0.2 if g < 0.06 else 1.0
        jitter = int((_hash(i, int(t * 30), 9) - 0.5) * 18) if g < 0.12 else 0   # hologram glitch
        a = amount * flick * 0.9
        _blit(canvas, _fade(bd, a) if a < 0.99 else bd, x + jitter, y)


def _blit(canvas, im, x, y):
    """alpha_composite that tolerates images hanging off any edge."""
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(im.width, canvas.width - x), min(im.height, canvas.height - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    canvas.alpha_composite(im, dest=(x + sx0, y + sy0), source=(sx0, sy0, sx1, sy1))


SHOW_AT = tl.T(15, 2)            # the final hit: "THE SHOW BEGINS"
BARCODE_TEXT = "GANMA x PEACH TOKYO"


@lru_cache(None)
def _barcode(h, module=3):
    """Code128 (python-barcode) on a light label so phones can scan it."""
    import barcode as _bc
    bits = _bc.get("code128", BARCODE_TEXT).build()[0]
    q = 10 * module
    w = len(bits) * module + 2 * q
    im = Image.new("RGBA", (w, h), (225, 238, 255, 235))
    d = ImageDraw.Draw(im)
    for i, b in enumerate(bits):
        if b == "1":
            d.rectangle([q + i * module, 4, q + (i + 1) * module - 1, h - 5], fill=(5, 10, 30, 255))
    return im


def barcode_post(arr, W, H, amount=1.0):
    """Paste the barcode crisply onto the finished frame (after blur/glitch/grain) so it stays scannable."""
    bc = _barcode(int(H * 0.05))
    m = int(H * 0.075)
    bx, by = int(W - m - bc.width), int(H - m - bc.height - H * 0.028)
    a = np.asarray(bc, np.float32)
    al = a[..., 3:4] / 255.0 * amount
    arr[by:by + bc.height, bx:bx + bc.width] = arr[by:by + bc.height, bx:bx + bc.width] * (1 - al) + a[..., :3] * al
    return arr


STATUS = [  # (start time in movie seconds, text) - follows the story
    (0.0, "SYSTEM BOOT..."),
    (tl.GANMA[0], "PLAYER  //  GANMA"),
    (tl.PEACH[0], "PLAYER  //  PEACH"),
    (tl.BUILD[0], "SYNCHRONIZING..."),
    (tl.DROP[0], "UPGRADE COMPLETE  //  ANDROID MODE"),
    (tl.T(10), "B2B MODE  //  FULL POWER"),
    (tl.OUTRO[0], "BROADCASTING TO THE WORLD"),
]
AUDIO_PATH = Path(__file__).resolve().parent.parent / "output/soundtrack_epic.wav"


@lru_cache(None)
def _audio():
    import wave
    with wave.open(str(AUDIO_PATH)) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = np.frombuffer(w.readframes(n), np.uint8)
    if sw == 3:
        r = raw.reshape(-1, ch, 3).astype(np.int32)
        v = r[..., 0] | (r[..., 1] << 8) | (r[..., 2] << 16)
        v = np.where(v >= 2 ** 23, v - 2 ** 24, v) / 2 ** 23
    else:
        v = raw.view(np.int16).reshape(-1, ch) / 32768
    return v.mean(1).astype(np.float32), sr


STATUS_SHORT = {"UPGRADE COMPLETE  //  ANDROID MODE": "ANDROID MODE"}   # narrow (portrait / square) frames


def _status(t, narrow=False):
    txt, t0 = STATUS[0][1], 0.0
    for ts, tx in STATUS:
        if t >= ts:
            txt, t0 = tx, ts
    if narrow:
        txt = STATUS_SHORT.get(txt, txt)
    return decode(txt, t - t0, t)


_GLYPHS = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#/<>=+*"


def decode(txt, dt, t):
    """Characters resolve left to right out of scrambling glyphs (sci-fi readout)."""
    out = []
    for i, ch in enumerate(txt):
        if ch == " " or dt > 0.12 + i * 0.018:
            out.append(ch)
        elif dt < 0:
            out.append(" ")
        else:
            out.append(_GLYPHS[int(_hash(i, int(t * 40), 5) * len(_GLYPHS))])
    return "".join(out)


def hud_palette(t):
    """(left colour, right colour, flash 0..1) - the corners tell the story with colour."""
    C, P, Wt = CYAN, PINK, (225, 238, 255)
    if t < tl.GANMA[0]:
        return Wt, Wt, 0.0
    if t < tl.PEACH[0]:
        return C, C, 0.0
    if t < tl.BUILD[0]:
        return P, P, 0.0
    if t < tl.DROP[0]:                                  # synchronising: the two colours trade every beat
        k = int((t - tl.BUILD[0]) / tl.BEAT)
        return (C, P, 0.0) if k % 2 == 0 else (P, C, 0.0)
    fl = max(0.0, 1 - (t - tl.DROP[0]) / 0.45)          # awakening: white-hot, then two-tone
    return C, P, fl


def hud(canvas, t, W, H, amount=1.0, bpm=None):
    """Corner overlay that follows the story: status (TL), live/BPM (TR), countdown (BL),
    live audio scope + GANMA/PEACH sync meter (BR)."""
    if amount <= 0.02:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = _font(int(H * 0.03), jp=False)
    fs = _font(int(H * 0.021), jp=False)
    a = int(255 * amount)
    beat = 0.0
    for k in tl.KICKS:
        if k <= t:
            beat = max(0.0, 1 - (t - k) / 0.15)
    c1, c2 = (120, 245, 255, a), (225, 238, 255, int(a * 0.9))
    m = int(H * 0.065)
    # dark glass plates behind each text block (readable on any background)
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    pad = H * 0.012
    for x0_, y0_, x1_, y1_ in ((m - pad, m - pad, m + W * 0.25, m + H * 0.085),
                               (W - m - W * 0.09, m - pad, W - m + pad, m + H * 0.085),
                               (m - pad, H - m - H * 0.045, m + W * 0.25, H - m + pad),
                               (W - m - W * 0.27, H - m - H * 0.115, W - m + pad, H - m + pad)):
        pass                       # no boxes: they drew attention away from the picture
    # instead: a soft dark shadow under the text only (readable without visible plates)
    # four corners share one template: big line, thin rule exactly as wide as it, small line
    bh, gap = H * 0.030, H * 0.012
    rule_w = max(1, int(H * 0.0015))

    cl, cr, flash = hud_palette(t)
    since_on = t - tl.DROP[0] if t >= tl.DROP[0] else t     # corners re-boot at the drop

    live = t >= tl.DROP[0]
    pulse = beat * (1.0 if live else 0.25)          # kick pulse: gentle before the drop, full after

    def tint(col):
        w = max(flash, pulse * 0.55)
        return tuple(int(c + (255 - c) * w) for c in col)

    def gtext(x, y, txt, font, c_a, c_b, alpha):
        """Text filled with a horizontal gradient c_a -> c_b."""
        bb = [int(v) for v in d.textbbox((x, y), txt, font=font)]
        bb = [max(0, bb[0]), max(0, bb[1]), min(W, bb[2] + 1), min(H, bb[3] + 1)]
        if bb[2] <= bb[0]:
            return
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).text((x, y), txt, font=font, fill=alpha)
        x0_, x1_ = bb[0], bb[2]
        ramp = np.clip((np.arange(W) - x0_) / max(1, x1_ - x0_), 0, 1)[None, :, None]
        rgb = (np.array(c_a, np.float32) * (1 - ramp) + np.array(c_b, np.float32) * ramp)
        sub = (slice(bb[1], bb[3]), slice(bb[0], bb[2]))
        layer = np.zeros((H, W, 4), np.uint8)
        layer[sub[0], sub[1], :3] = np.broadcast_to(rgb[:, bb[0]:bb[2]], (bb[3] - bb[1], bb[2] - bb[0], 3)).astype(np.uint8)
        layer[..., 3] = np.asarray(mask)
        lay.alpha_composite(Image.fromarray(layer, "RGBA"))

    def block(big, small, right, bottom, big_col=c1, small_draw=None):
        big = decode(big, since_on - 0.05, t) if since_on < 1.2 else big
        bw_ = d.textlength(big, font=f)
        total = bh + gap * 2 + H * 0.021
        y = (H - m - total) if bottom else m
        x = (W - m - bw_) if right else m
        if big_col is None:                               # story colour: gradient from this corner's side
            ca, cb = (tint(cl), tint(cr)) if t >= tl.DROP[0] else ((tint(cr), tint(cr)) if right else (tint(cl), tint(cl)))
            gtext(x, y, big, f, ca, cb, a)
        else:
            d.text((x, y), big, font=f, fill=big_col)
        ry = y + bh + gap * 0.6
        rc = tint(cr if right else cl)
        d.line([(x, ry), (x + bw_, ry)], fill=rc + (int(a * (0.6 + 0.4 * pulse)),), width=rule_w)
        if live:                                          # a spark runs along the rule once per beat (outer -> inner)
            ph = ((t - tl.DROP[0]) / tl.BEAT) % 1.0
            ph = ph * ph * (3 - 2 * ph)
            seg = bw_ * 0.14
            px = (x + bw_ - seg - (bw_ - seg) * ph) if right else (x + (bw_ - seg) * ph)
            d.line([(px, ry), (px + seg, ry)], fill=(255, 255, 255, a), width=rule_w + 1)
        sy = ry + gap * 0.6
        if small_draw is not None:
            small_draw(x, sy, bw_)
        else:
            sw2 = d.textlength(small, font=fs)
            d.text(((x + bw_ - sw2) if right else x, sy), small, font=fs, fill=c2)

    block(_status(t, narrow=W < H * 1.2), "35.68\u00b0N  139.69\u00b0E", False, False, big_col=None)
    block("ON AIR", f"{bpm or tl.BPM} BPM  //  WORLDWIDE", True, False, big_col=None)
    left = SHOW_AT - t
    if left > 0:
        cs = int(round(left * 100))
        tc, col = f"T-MINUS  {cs // 6000:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}", None
    else:
        tc, col = "THE SHOW IS LIVE", None
    if t < tl.DROP[0]:
        relay = "ORIGIN  //  TOKYO"
    elif t >= tl.OUTRO[0]:
        relay = "TOKYO  \u2192  WORLD"
    else:                                              # the signal hops around the world, one city per bar
        cities = ("LONDON", "NEW YORK", "BERLIN", "S\u00c3O PAULO", "SEOUL", "PARIS")
        k = int((t - tl.DROP[0]) / tl.BAR) % len(cities)
        relay = "RELAY  \u2192  " + cities[k]
        relay = decode(relay, (t - tl.DROP[0]) - k * tl.BAR, t)
    block(tc, relay, False, True, big_col=col)
    p = min(1.0, max(0.0, (t - tl.GANMA[0]) / (tl.DROP[0] - tl.GANMA[0])))
    label = ("SIGNAL 100%" if t >= tl.DROP[0] else "SYNC 100%") if p >= 1 else f"SYNC {int(p * 100):02d}%"

    def scope(x, y, w):
        """Before the drop: 10 segments light up with the sync level (cyan -> pink).
        From the drop: the same segments become a level meter bouncing to the music."""
        n = 10
        hh = H * 0.022
        gapx = w * 0.035
        cw = (w - gapx * (n - 1)) / n
        live = t >= tl.DROP[0]
        levels = None
        if live:
            try:
                xs, sr = _audio()
                i0 = int(t * sr)
                win = np.abs(xs[max(0, i0 - 1200): i0 + 1200])
                if len(win) > 100:
                    seg = np.array_split(win, n)
                    g = np.array([np.sqrt((s_ ** 2).mean()) for s_ in seg])
                    ref = np.sqrt((xs ** 2).mean()) * 2.2 + 1e-6
                    levels = np.clip(g / ref, 0.08, 1.0)
            except Exception:
                levels = None
        for k in range(n):
            kk = k / (n - 1)
            col = tuple(int(c0 * (1 - kk) + c1_ * kk) for c0, c1_ in zip(CYAN, PINK))
            x0_ = x + k * (cw + gapx)
            if live and levels is not None:
                hgt = hh * (0.25 + 0.75 * levels[k])
                d.rectangle([x0_, y + hh - hgt, x0_ + cw, y + hh], fill=col + (a,))
            else:
                on = (k + 1) / n <= p + 1e-6
                part = min(1.0, max(0.0, p * n - k))         # the segment currently filling glows in
                d.rectangle([x0_, y, x0_ + cw, y + hh], outline=col + (int(a * 0.45),), width=1)
                if on or part > 0:
                    d.rectangle([x0_, y, x0_ + cw, y + hh], fill=col + (int(a * (1.0 if on else 0.35 + 0.4 * part)),))

    block(label, "", True, True, big_col=None, small_draw=scope)
    # awakening: light runs from the four corners along the frame edges and meets in the middle
    dd = t - tl.DROP[0]
    if 0 <= dd < 1.1:
        q = min(1.0, dd / 0.45) ** 0.6
        fade = 1 - max(0.0, (dd - 0.45) / 0.65)
        e2 = m * 0.45
        lw2 = max(2, int(H * 0.003))
        for (cx_, cy_, sx, sy) in ((e2, e2, 1, 1), (W - e2, e2, -1, 1), (e2, H - e2, 1, -1), (W - e2, H - e2, -1, -1)):
            col = (CYAN if sx > 0 else PINK) + (int(255 * fade),)
            d.line([(cx_, cy_), (cx_ + sx * (W / 2 - e2) * q, cy_)], fill=col, width=lw2)
            d.line([(cx_, cy_), (cx_, cy_ + sy * (H / 2 - e2) * q)], fill=col, width=lw2)
    # viewfinder corner brackets
    br = beat if live else 0.0                      # the frame breathes with the kick after the drop
    L = H * 0.045 * (1 + 0.35 * br)
    lw = max(2, int(H * 0.0028))
    e = m * 0.45 - H * 0.006 * br
    for (cx_, cy_, sx, sy) in ((e, e, 1, 1), (W - e, e, -1, 1), (e, H - e, 1, -1), (W - e, H - e, -1, -1)):
        bc = tint(cl if sx > 0 else cr) + (a,)
        d.line([(cx_, cy_), (cx_ + sx * L, cy_)], fill=bc, width=lw)
        d.line([(cx_, cy_), (cx_, cy_ + sy * L)], fill=bc, width=lw)
    # soft dark shadow + neon glow under the crisp layer
    sh = Image.new("RGBA", (W, H), (0, 4, 14, 0))
    sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(H * 0.006)).point(lambda v: min(255, int(v * 1.3))))
    canvas.alpha_composite(sh)
    glow = lay.filter(ImageFilter.GaussianBlur(H * 0.004))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(lay)


def _fade(im, a):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def _half_to_full(a, color, W, H):
    if a.shape[:2] == (H, W):
        return a[..., None] / 255.0 * np.array(color, np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32)[..., None] / 255.0 * np.array(color, np.float32)


def vj(t, W, H, kick, amount=1.0):
    """Procedural VJ loop. In the drop the pattern changes on every beat; elsewhere every bar."""
    if amount <= 0.02:
        return None
    sw, sh = W // 2, H // 2
    in_drop = tl.DROP[0] <= t < tl.OUTRO[0]
    if in_drop:
        beat = int((t - tl.DROP[0]) // tl.BEAT)
        pat = beat % 6
    else:
        bar = int((t - tl.OFF) // tl.BAR) if t >= tl.OFF else -1
        pat = [0, 4, 0, 4][bar % 4] if bar >= 0 else 0
    if tl.BUILD[0] <= t < tl.COUNTDOWN[0][0]:
        pat = 6
    im = FXL(sw, sh)
    d = im.draw
    cx, cy = sw / 2, sh / 2
    if pat == 0:      # perspective grid floor + ceiling
        for sgn in (1, -1):
            hy = cy + sgn * sh * 0.05
            for i in range(-16, 17):
                d.line([(cx + i * sw * 0.015, hy), (cx + i * sw * 0.3, cy + sgn * sh * 0.55)], fill=110, width=1)
            off = (t * 2.4) % 1.0
            for k in range(12):
                z = (k + off) / 12
                y = hy + sgn * (sh * 0.5) * z ** 2.2
                d.line([(0, y), (sw, y)], fill=int(40 + 180 * z), width=1)
    elif pat == 1:    # line tunnel
        for k in range(16):
            z = ((k / 16) + t * 1.8) % 1.0
            r = (z ** 2.2) * sw * 0.9
            n = 6
            pts = [(cx + math.cos(j * math.tau / n + t * 0.5) * r, cy + math.sin(j * math.tau / n + t * 0.5) * r * 0.62) for j in range(n + 1)]
            d.line(pts, fill=int(255 * z), width=2)
    elif pat == 2:    # rotating 3D wireframe cube
        R = sh * 0.38 * (1 + 0.15 * kick)
        ax, ay = t * 1.3, t * 0.9
        V = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        def P(v):
            x, y, z = v
            y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
            x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
            k = 3.2 / (3.2 + z)
            return (cx + x * R * k, cy + y * R * k)
        for i, a in enumerate(V):
            for j, b in enumerate(V):
                if i < j and sum(p != q for p, q in zip(a, b)) == 1:
                    d.line([P(a), P(b)], fill=255, width=3)
    elif pat == 3:    # laser sheets sweeping
        for k in range(9):
            y = (math.sin(t * 3 + k * 0.7) * 0.5 + 0.5) * sh
            d.line([(0, y), (sw, y + (k - 4) * 6)], fill=200, width=2)
    elif pat == 4:    # particle field drifting towards camera
        for i in range(160):
            z = ((_hash(i, 1) + t * 0.6) % 1.0)
            x = cx + (_hash(i, 2) - 0.5) * sw * (0.2 + 2.2 * z ** 2)
            y = cy + (_hash(i, 3) - 0.5) * sh * (0.2 + 2.2 * z ** 2)
            r = 0.5 + 2.5 * z
            d.ellipse([x - r, y - r, x + r, y + r], fill=int(255 * z))
    elif pat == 5:    # concentric squares strobe
        for k in range(10):
            z = ((k / 10) + t * 2.0) % 1.0
            sz = (z ** 2) * sw * 0.8
            d.rectangle([cx - sz, cy - sz * 0.56, cx + sz, cy + sz * 0.56], outline=int(255 * z), width=2)
    else:             # build: scanning laser + vertical bars
        y = ((t - tl.BUILD[0]) * 1.6 % 1.0) * sh
        d.line([(0, y), (sw, y)], fill=255, width=3)
        for i in range(12):
            x = (i + 0.5) / 12 * sw
            d.line([(x, 0), (x, sh)], fill=60, width=1)
    a = im.blur(0.5).arr()
    glow = im.blur(6).arr() * 1.4
    return _half_to_full(a + glow, (170, 230, 255), W, H) * amount * (0.75 + 0.5 * kick)


def post_fx(arr, t, W, H, kick):
    """Beat-synced VJ post effects in the drop: mirror split, slit-scan, strobe, RGB tear."""
    if not (tl.DROP[0] <= t < tl.OUTRO[0]):
        return arr
    beat = int((t - tl.DROP[0]) // tl.BEAT)
    bt = (t - tl.DROP[0]) - beat * tl.BEAT
    kind = [None, "slices", None, "slit", "strobe", "tear"][beat % 6]
    if kind == "slices" and bt < 0.12:                     # horizontal bands shoved sideways (a flash, not a mess)
        arr = arr.copy()
        e = 1 - bt / 0.12
        for i in range(10):
            y0 = int(_hash(beat, i, 1) * H)
            hh = int(H * (0.02 + 0.06 * _hash(beat, i, 2)))
            dx = int((_hash(beat, i, 3) - 0.5) * W * 0.12 * e)
            arr[y0:y0 + hh] = np.roll(arr[y0:y0 + hh], dx, 1)
    elif kind == "slit" and bt < 0.10:                     # centre column stretched sideways: one short hit
        arr = arr.copy()
        w = int(W * 0.12 * (1 - bt / 0.10))
        x0 = W // 2
        arr[:, x0 - w:x0 + w] = arr[:, x0:x0 + 1]
    elif kind == "strobe" and bt < 0.06:                   # hard white strobe
        arr = arr * 0.3 + 255 * 0.7
    elif kind == "tear" and bt < 0.10:                     # RGB split tear: one short hit
        s = int(W / 1920 * 12 * (1 - bt / 0.10))
        arr = arr.copy()
        arr[..., 0] = np.roll(arr[..., 0], s, 1)
        arr[..., 2] = np.roll(arr[..., 2], -s, 1)
    return arr


_RAIN = np.random.default_rng(5).uniform(0, 1, (420, 4))


def rain(arr, t, W, H, amount=0.5):
    """Three depth layers of rain: far (short, faint, fast-thin), mid, near (long, soft, bright).
    Drops catch the neon: tinted cyan on the left of the frame, magenta on the right."""
    if amount <= 0.02:
        return arr
    sw, sh = W // 2, H // 2
    far, near = FXL(sw, sh), FXL(sw, sh)
    fd, nd = far.draw, near.draw
    for x0, y0, sp, z in _RAIN:
        layer = 0 if z < 0.55 else (1 if z < 0.88 else 2)
        speed = (1.1, 1.6, 2.4)[layer] + 0.4 * sp
        y = ((y0 + t * speed) % 1.2 - 0.1) * sh
        x = (x0 * sw + y * 0.16) % sw
        L = (7, 16, 34)[layer] * (0.7 + 0.6 * sp)
        v = (70, 140, 210)[layer]
        (fd if layer < 2 else nd).line([(x, y), (x + L * 0.16, y + L)], fill=v, width=(0.6, 1.0, 1.6)[layer])
    a = far.arr() + near.blur(1.2).arr() * 1.3
    k = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    tint = (np.array(CYAN, np.float32) * (1 - k) + np.array(PINK, np.float32) * k) * 0.35 + 150
    return arr + (a[..., None] / 255.0) * tint * amount
