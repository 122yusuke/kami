"""Android / cyborg treatment for the remaining press cutouts (procedural, no AI):
  <name>_cyber.png : cool chrome grade + glowing circuit traces on skin + neon rim
  <name>_wire.png  : neon wireframe (x-ray)
  <name>_holo.png  : scan-line hologram
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path

CUT = Path(__file__).resolve().parents[1] / "assets/cutouts"
CYAN = np.array([0, 229, 255], np.float32)
PINK = np.array([255, 46, 166], np.float32)
# face ellipses (cx, cy, rx, ry as fractions of the cutout): circuits stay off eyes / nose / mouth
FACES = {"ganma_alt": [(0.65, 0.145, 0.12, 0.05)], "peach_alt": [(0.55, 0.16, 0.15, 0.05)],
         "duo1": [(0.21, 0.28, 0.08, 0.09), (0.67, 0.31, 0.08, 0.09)],
         "duo2": [(0.49, 0.34, 0.06, 0.04), (0.70, 0.095, 0.06, 0.04)],
         "duo3": [(0.21, 0.095, 0.07, 0.04), (0.35, 0.30, 0.07, 0.04)]}
TINT = {"ganma_alt": (CYAN, CYAN), "peach_alt": (PINK, PINK)}      # duo shots: cyan + pink traces


def hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.maximum(mx - mn, 1e-4)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, (mx - mn) / np.maximum(mx, 1e-4), mx / 255


def edges(rgb, k=3.5):
    g = Image.fromarray(rgb.astype(np.uint8)).convert("L").filter(ImageFilter.GaussianBlur(1.2))
    return np.clip(np.asarray(g.filter(ImageFilter.FIND_EDGES), np.float32) * k, 0, 255)


def circuit(w, h, seed, scale):
    """Random PCB-style traces (orthogonal + 45 deg runs ending in pads)."""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    lw = max(1, int(scale * 0.0035))
    step = scale * 0.035
    for _ in range(int(w * h / (scale * scale) * 130)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        pts = [(x, y)]
        ang = rng.choice([0, 90, 180, 270])
        for _ in range(rng.integers(2, 6)):
            L = step * rng.uniform(0.5, 2.5)
            a = np.radians(ang)
            x, y = x + np.cos(a) * L, y + np.sin(a) * L
            pts.append((x, y))
            ang = (ang + rng.choice([-45, 45, 0])) % 360
        d.line(pts, fill=255, width=lw)
        r = lw * 2.2
        for px, py in (pts[0], pts[-1]):
            d.ellipse([px - r, py - r, px + r, py + r], outline=255, width=lw)
    return np.asarray(im, np.float32) / 255


def cyber(name, rgb, al):
    h_, w_ = al.shape
    hue, sat, val = hsv(rgb)
    skin = ((hue > 3) & (hue < 32) & (sat > 0.15) & (sat < 0.65) & (val > 0.35)).astype(np.float32)
    skin = np.asarray(Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    # cool chrome grade: everything except skin turns steel/blue-black, skin gets a pale synthetic tone
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    steel = np.clip((lum - 128) * 1.3 + 128, 0, 255)[..., None] * np.array([0.86, 0.96, 1.08])
    synth = rgb * np.array([0.92, 0.97, 1.05]) * 1.04
    out = steel * (1 - skin[..., None]) + synth * skin[..., None]
    c1, c2 = TINT.get(name, (CYAN, PINK))
    yy, xx = np.mgrid[0:h_, 0:w_]
    keep = np.ones((h_, w_), np.float32)
    for fx, fy, rx, ry in FACES.get(name, []):
        dd = ((xx / w_ - fx) / rx) ** 2 + ((yy / h_ - fy) / ry) ** 2
        keep *= np.clip((dd - 0.75) / 0.6, 0, 1)
    tr = circuit(w_, h_, sum(map(ord, name)), h_) * skin * (al / 255) * keep
    split = (np.arange(w_)[None, :] / w_)[..., None]
    col = c1 * (1 - split) + c2 * split
    glow = np.asarray(Image.fromarray((tr * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(h_ * 0.004)), np.float32) / 255
    out = out * (1 - 0.55 * tr[..., None]) + col * np.clip(tr * 0.9 + glow * 1.4, 0, 1)[..., None] + 255 * tr[..., None] * 0.35
    # neon rim along the silhouette
    a8 = Image.fromarray(al.astype(np.uint8))
    rim = np.clip(np.asarray(a8.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(h_ * 0.003)), np.float32) * 4, 0, 255) / 255
    out = out + col * rim[..., None] * 0.9
    # cool neon glints on bright clothing edges
    e = edges(rgb, 2.0) / 255 * (1 - skin)
    out = out + col * (e ** 2)[..., None] * 0.6
    return np.dstack([np.clip(out, 0, 255), al])


def wire(name, rgb, al):
    c1, c2 = TINT.get(name, (CYAN, PINK))
    split = (np.arange(al.shape[1])[None, :] / al.shape[1])[..., None]
    col = c1 * (1 - split) + c2 * split
    e = edges(rgb, 1.0)
    e = np.clip(e * 255 / max(8, np.percentile(e[al > 128], 97)), 0, 255)     # dark photos too
    glow = np.asarray(Image.fromarray(e.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) * 1.6
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    out = col * (np.clip(e + glow, 0, 255)[..., None] / 255) + 255 * (e[..., None] / 255) ** 2 * 0.8
    out += ((lum / 255) ** 2.2 * 60)[..., None] * np.array([0.3, 0.6, 1.0])
    alpha = np.clip(al * 0.25 + np.clip(e + glow, 0, 255) * (al / 255), 0, 255)
    return np.dstack([np.clip(out, 0, 255), alpha])


def holo(name, rgb, al):
    c1, c2 = TINT.get(name, (CYAN, PINK))
    split = (np.arange(al.shape[1])[None, :] / al.shape[1])[..., None]
    col = (c1 * (1 - split) + c2 * split) * 0.55 + np.array([120, 200, 255]) * 0.45
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    e = edges(rgb)
    out = (lum[..., None] / 255) ** 0.8 * col * 1.25 + e[..., None] * 0.9
    scan = 0.62 + 0.38 * (np.sin(np.arange(al.shape[0])[:, None] * 2 * np.pi / 5) > 0)
    alpha = np.maximum(al * (0.35 + 0.65 * lum / 255) * scan, al * e / 255)
    return np.dstack([np.clip(out, 0, 255), alpha])


if __name__ == "__main__":
    for n in sys.argv[1:] or ["ganma_alt", "peach_alt", "duo1", "duo2", "duo3"]:
        a = np.asarray(Image.open(CUT / f"{n}.png").convert("RGBA"), np.float32)
        rgb, al = a[..., :3], a[..., 3]
        for v, f in (("cyber", cyber), ("wire", wire), ("holo", holo)):
            Image.fromarray(f(n, rgb, al).astype(np.uint8), "RGBA").save(CUT / f"{n}_{v}.png")
        print("done", n)
