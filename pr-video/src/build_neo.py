"""Install the 'neo' android costume set (GANMA_PEACH_Created_Images) as the film's android looks.
Sources (assets/neo_src) share the canvas of the original press cutouts (assets/cutouts/_orig), so they
are resized onto the current enhanced cutouts' canvas (pixel-aligned), gold -> chrome, low-res ones
upscaled with the same ESRGAN+Lanczos mix as the humans."""
import sys
import numpy as np
from PIL import Image
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo_dechrome import dechrome
import enhance_cutouts as EC

ROOT = Path(__file__).resolve().parents[1]
SRC, CUT = ROOT / "assets/neo_src", ROOT / "assets/cutouts"
# neo source -> (target file(s), human canvas, hair guard, body sat floor)
JOBS = [
    # GANMA hood: keeps the original pose-matched android (black down jacket) - seamless human<->android swaps
    ("duo2", ["duo2_android_chrome.png", "duo2_android.png"], "duo2", 0.0, 0.42),
    ("duo3", ["duo3_android_chrome.png", "duo3_android.png"], "duo3", 0.0, 0.42),
    ("duo1", ["duo1_cyber.png"], "duo1", 0.0, 0.42),
    ("ganma_alt", ["ganma_alt_cyber.png"], "ganma_alt", 0.0, 0.25),
    ("peach_alt", ["peach_alt_cyber.png"], "peach_alt", 0.22, 0.42),
]


def upscale(rgba, tw, th, name):
    a = rgba.astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    if th > rgba.shape[0] * 1.6 and EC.MODEL.exists():
        cache = SRC / f"_{name}_esrgan.png"
        if cache.exists():
            up = np.asarray(Image.open(cache).convert("RGB"), np.float32) / 255
        else:
            up = EC.esrgan(EC.decontaminate(rgb, al))
            Image.fromarray((up * 255).round().astype(np.uint8)).save(cache)
        lz = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((up.shape[1], up.shape[0]), Image.LANCZOS), np.float32) / 255
        rgb = up * 0.45 + lz * 0.55
    rgb_i = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)
    al_i = Image.fromarray((al * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)
    rgb_i.putalpha(al_i)
    return rgb_i


for src, outs, human, guard, smin in JOBS:
    im = np.asarray(Image.open(SRC / f"{src}.png").convert("RGBA"))
    im = dechrome(im, guard, smin)
    hw, hh = Image.open(CUT / f"{human}.png").size
    res = upscale(im, hw, hh, src)
    for o in outs:
        res.save(CUT / o)
    print(src, "->", outs, res.size, flush=True)
