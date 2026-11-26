"""Procedural sci-fi variants of the android cutouts (same geometry, so they share the
landmark alignment): hologram, neon wireframe (x-ray), liquid chrome.
Writes assets/cutouts/<char>_android_<variant>.png"""
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path

CUT = Path(__file__).resolve().parents[1] / "assets/cutouts"
COL = {"ganma": np.array([0, 229, 255], np.float32), "peach": np.array([255, 46, 166], np.float32)}


def load(n):
    return np.asarray(Image.open(CUT / f"{n}_android_chrome.png").convert("RGBA"), np.float32)


def edges(rgb):
    g = Image.fromarray(rgb.astype(np.uint8)).convert("L").filter(ImageFilter.GaussianBlur(1.2))
    e = np.asarray(g.filter(ImageFilter.FIND_EDGES), np.float32)
    return np.clip(e * 3.5, 0, 255)


def save(a, n, v):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(CUT / f"{n}_android_{v}.png")


def hologram(n):
    a = load(n); rgb, al = a[..., :3], a[..., 3]
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    c = COL[n] * 0.55 + np.array([120, 200, 255], np.float32) * 0.45
    out = (lum[..., None] / 255) ** 0.8 * c * 1.25 + edges(rgb)[..., None] * 0.9
    yy = np.arange(a.shape[0])[:, None]
    scan = 0.62 + 0.38 * (np.sin(yy * 2 * np.pi / 5) > 0)
    alpha = al * (0.35 + 0.65 * lum / 255) * scan
    alpha = np.maximum(alpha, al * edges(rgb) / 255)
    save(np.dstack([out, alpha]), n, "holo")


def wire(n):
    a = load(n); rgb, al = a[..., :3], a[..., 3]
    e = edges(rgb)
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    body = (lum / 255) ** 2.2 * 60
    glow = np.asarray(Image.fromarray(e.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) * 1.6
    out = COL[n][None, None] * (np.clip(e + glow, 0, 255)[..., None] / 255) + np.array([255, 255, 255]) * (e[..., None] / 255) ** 2 * 0.8
    out += body[..., None] * np.array([0.3, 0.6, 1.0])
    alpha = np.clip(al * 0.25 + np.clip(e + glow, 0, 255) * (al / 255), 0, 255)
    save(np.dstack([out, alpha]), n, "wire")


def liquid(n):
    a = load(n); rgb, al = a[..., :3], a[..., 3]
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32) / 255
    # metallic tone curve: banded reflections
    m = 0.5 + 0.5 * np.sin(lum * np.pi * 2.6 - 0.6)
    m = np.clip(m * 0.75 + lum * 0.45, 0, 1) ** 1.1
    out = m[..., None] * np.array([215, 232, 255], np.float32)
    # keep neon accents (cyan / magenta light) glowing
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1)
    neon = np.clip((sat - 0.45) * 3, 0, 1) * (mx > 150) * ((rgb[..., 2] > rgb[..., 0]) | (rgb[..., 0] > 200) & (rgb[..., 2] > 120))
    out = out * (1 - neon[..., None]) + rgb * neon[..., None] * 1.15
    save(np.dstack([out, al]), n, "liquid")


for n in ("ganma", "peach"):
    hologram(n); wire(n)
