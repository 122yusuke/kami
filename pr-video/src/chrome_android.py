"""Recolour the gold parts of the android cutouts to cool chrome (client: no yellow/gold).
Writes assets/cutouts/<name>_chrome.png. Skin and blonde hair are kept: only strongly
saturated yellow-orange (metallic gold) is converted."""
import colorsys, sys
import numpy as np
from PIL import Image
from pathlib import Path

CUT = Path(__file__).resolve().parents[1] / "assets/cutouts"


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


def chrome(name):
    im = np.asarray(Image.open(CUT / f"{name}.png").convert("RGBA"), np.float32) / 255
    rgb, a = im[..., :3], im[..., 3:]
    mx, mn = rgb.max(-1), rgb.min(-1)
    s = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = np.maximum(mx - mn, 1e-4)
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    lo = np.full(hue.shape, 22.0, np.float32)
    if name.startswith("peach"):            # blonde hair shares the gold hue: stricter up top
        yy = np.arange(hue.shape[0])[:, None] / hue.shape[0]
        lo = np.broadcast_to(np.where(yy < 0.30, 29.0, 23.0), hue.shape).astype(np.float32)
    m = np.clip((hue - lo) / 4, 0, 1) * (1 - ramp(hue, 48, 58)) * ramp(s, 0.28, 0.42) * ramp(mx, 0.12, 0.25)
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    lum = np.clip((lum - 0.5) * 1.25 + 0.55, 0, 1)            # bright metallic contrast
    steel = lum[..., None] * np.array([0.90, 0.97, 1.06], np.float32)
    out = rgb * (1 - m[..., None]) + np.clip(steel, 0, 1) * m[..., None]
    Image.fromarray((np.concatenate([out, a], -1) * 255).astype(np.uint8), "RGBA").save(CUT / f"{name}_chrome.png")
    Image.fromarray((m * 255).astype(np.uint8)).save(sys.argv[1] + f"/{name}_mask.png") if len(sys.argv) > 1 else None


for n in ("ganma_android", "peach_android", "duo2_android", "duo3_android"):
    chrome(n)
