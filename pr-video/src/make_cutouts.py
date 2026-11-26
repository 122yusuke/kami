"""Cut the artists out of source photos (background removal with rembg).

Usage:
    python3 src/make_cutouts.py            # press-kit photos (assets/source/presskit/)
    python3 src/make_cutouts.py duo1 duo2  # only (re)make the named cutouts
    python3 src/make_cutouts.py --poster   # fallback: crop both artists from the flyer

Output: assets/cutouts/<name>.png (RGBA, cropped to the subject).
    ganma / peach          main shots (reveals, hero, outro)
    ganma_alt / peach_alt  second looks (rapid cuts in the drop)
    duo1 / duo2 / duo3     GANMA & PEACH press-kit two-shots

Background removal uses BiRefNet (birefnet-general, ~1 GB model, downloaded on first
run) for clean hair edges; pass --fast to use the lighter isnet-general-use model.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from rembg import new_session, remove
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/source"
OUT = ROOT / "assets/cutouts"

# name: (file in assets/source/presskit, fraction of the subject height to keep from the top)
# Full-body press shots are trimmed to roughly knees-up so faces read big on screen.
PRESSKIT = {
    # name: (file, keep, fade)
    "ganma": ("ganma_main.jpg", 0.60, 0.18),
    "ganma_alt": ("ganma_alt.jpg", 0.60, 0.18),
    "peach": ("peach_main.jpg", 1.00, 0.12),     # photo is already thigh-up: keep it all
    "peach_alt": ("peach_alt.jpg", 1.00, 0.12),
    "duo1": ("duo1.jpg", 0.70, 0.18),   # standing together
    "duo2": ("duo2.jpg", 1.00, 0.04),   # GANMA in the chair, PEACH leaning (full body)
    "duo3": ("duo3.jpg", 1.00, 0.04),   # PEACH in the chair, GANMA behind (full body)
}

# Flyer crops (x0, y0, x1, y1); bottom stops above the flyer's own typography.
POSTER = SRC / "poster_club19_20261113.jpg"
POSTER_CROPS = {
    "ganma": (0, 150, 620, 850),
    "peach": (548, 200, 1010, 820),
}


def cut(img: Image.Image, session, keep: float = 1.0, fade: float = 0.18) -> Image.Image:
    rgba = remove(img, session=session, post_process_mask=True)
    a = np.asarray(rgba.getchannel("A")).astype(np.float32)
    # keep only the largest connected blob(s) (drops flares / props / neighbouring bits)
    lab, n = ndimage.label(a > 40)
    if n > 1:
        sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
        big = [i + 1 for i, s in enumerate(sizes) if s >= sizes.max() * 0.25]
        keepmask = ndimage.binary_dilation(np.isin(lab, big), iterations=3)
        a *= keepmask
    rows = np.where((a > 40).any(1))[0]
    top, bottom = rows[0], rows[-1]
    cut_y = int(top + (bottom - top) * keep)
    a[cut_y:] = 0
    h = cut_y - top
    n_f = int(h * fade)
    if n_f > 0:
        ramp = np.linspace(1, 0, n_f) ** 1.5
        a[cut_y - n_f:cut_y] *= ramp[:, None]
    rgba.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
    bbox = rgba.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return rgba.crop(bbox) if bbox else rgba


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    session = new_session("isnet-general-use" if "--fast" in sys.argv else "birefnet-general")
    if "--poster" in sys.argv:
        poster = Image.open(POSTER).convert("RGB")
        for name, box in POSTER_CROPS.items():
            cut(poster.crop(box), session).save(OUT / f"{name}.png")
            print("wrote", OUT / f"{name}.png")
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]   # optional: names to (re)make
    for name, (fname, keep, fade) in PRESSKIT.items():
        if only and name not in only:
            continue
        img = Image.open(SRC / "presskit" / fname).convert("RGB")
        cut(img, session, keep=keep, fade=fade).save(OUT / f"{name}.png")
        print("wrote", OUT / f"{name}.png")


if __name__ == "__main__":
    main()
