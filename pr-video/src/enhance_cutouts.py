"""Studio-grade cutouts for big LED screens.
  1. edge decontamination: colours near the silhouette are rebuilt from the solid interior
     (removes the grey/white fringe left by the original background)
  2. upscale: Real-ESRGAN x4 (ONNX, tiled) for low-res sources, Lanczos for big ones; alpha via Lanczos
  3. grade: gentle white balance + per-channel levels + local contrast, so every photo matches
Originals are kept in assets/cutouts/_orig and are always the input (re-runnable)."""
import shutil, sys
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUT = ROOT / "assets/cutouts"
ORIG = CUT / "_orig"
MODEL = ROOT / "assets/models/realesrgan_x4plus_128.onnx"
TARGET_H = 3200           # enough for a full-height figure on a 3840x2160 frame
NAMES = ["ganma", "peach", "ganma_alt", "peach_alt", "duo1", "duo2", "duo3",
         "ganma_android", "peach_android", "duo2_android", "duo3_android"]
_sess = None


def esrgan(rgb):
    """rgb float32 HxWx3 in 0..1 -> 4x, tiled 128 px with 16 px overlap."""
    global _sess
    import onnxruntime as ort
    if _sess is None:
        _sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    h, w, _ = rgb.shape
    T, O = 128, 16
    S = T - 2 * O
    pad = np.pad(rgb, ((O, O + T), (O, O + T), (0, 0)), mode="reflect")
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, S):
        for x in range(0, w, S):
            tile = pad[y:y + T, x:x + T].transpose(2, 0, 1)[None]
            up = _sess.run(None, {"image": np.ascontiguousarray(tile)})[0][0].transpose(1, 2, 0)
            core = up[O * 4:(O + S) * 4, O * 4:(O + S) * 4]
            hh, ww = min(S, h - y) * 4, min(S, w - x) * 4
            out[y * 4:y * 4 + hh, x * 4:x * 4 + ww] = core[:hh, :ww]
    return np.clip(out, 0, 1)


def decontaminate(rgb, a):
    """Replace edge colours by the average colour of nearby solid pixels."""
    solid = (a > 0.92).astype(np.float32)
    out = rgb.copy()
    for sig in (2, 6, 16):
        num = np.dstack([np.asarray(Image.fromarray((rgb[..., c] * solid * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(sig)), np.float32) for c in range(3)]) / 255
        den = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sig)),
                         np.float32)[..., None] / 255
        est = num / np.maximum(den, 1e-3)
        m = ((a < 0.92) & (den[..., 0] > 0.05) & (out.sum(-1) >= 0))[..., None]
        out = np.where(m & (den > 0.05), est, out)
        if sig == 2:
            first = out.copy()
    w = np.clip((0.92 - a) / 0.6, 0, 1)[..., None]                 # blend: more replacement where more transparent
    return rgb * (1 - w) + out * w


def grade(rgb, a, wb=0.3):
    m = a > 0.5
    px = rgb[m]
    if len(px) < 100:
        return rgb
    mean = px.mean(0)
    gain = (mean.mean() / np.maximum(mean, 1e-3)) ** wb                 # partial grey-world white balance
    rgb = rgb * gain
    lo, hi = np.percentile(rgb[m], 0.3, 0), np.percentile(rgb[m], 99.7, 0)
    lev = (rgb - lo) / np.maximum(hi - lo, 1e-3)
    rgb = rgb * 0.7 + np.clip(lev, 0, 1) * 0.3                           # gentle levels
    # local contrast (clarity)
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    r = max(2, int(rgb.shape[0] / 400))
    sharp = np.asarray(img.filter(ImageFilter.UnsharpMask(radius=r, percent=18, threshold=3)), np.float32) / 255
    fine = np.asarray(Image.fromarray((sharp * 255).astype(np.uint8)).filter(
        ImageFilter.UnsharpMask(radius=1, percent=20, threshold=2)), np.float32) / 255
    return np.clip(fine, 0, 1)


def process(name):
    src = CUT / f"{name}.png"
    ORIG.mkdir(exist_ok=True)
    o = ORIG / f"{name}.png"
    if not o.exists():
        shutil.copy2(src, o)
    im = np.asarray(Image.open(o).convert("RGBA"), np.float32) / 255
    rgb, a = im[..., :3], im[..., 3]
    h, w = a.shape
    rgb = decontaminate(rgb, a)
    if h < TARGET_H * 0.6 and MODEL.exists():
        cache = ORIG / f"{name}_esrgan.png"            # ESRGAN is slow: keep its raw result
        if cache.exists():
            up = np.asarray(Image.open(cache).convert("RGB"), np.float32) / 255
        else:
            up = esrgan(rgb)
            Image.fromarray((up * 255).round().astype(np.uint8)).save(cache)
        # keep real photo texture: ESRGAN alone looks painted, so mix it with a plain Lanczos upscale
        lz = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((up.shape[1], up.shape[0]),
                        Image.LANCZOS), np.float32) / 255
        up = up * 0.45 + lz * 0.55
        how = "ESRGAN x4 (45%) + Lanczos"
    else:
        up = None
        how = "Lanczos"
    th = max(h, TARGET_H) if h < TARGET_H else h
    th = min(th, 4200)
    tw = round(w * th / h)
    if up is None:
        up = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS), np.float32) / 255
    else:
        up = np.asarray(Image.fromarray((up * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS), np.float32) / 255
    al = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS), np.float32) / 255
    up = grade(up, al, wb=0.05 if "android" in name else 0.12)
    out = np.dstack([up, al])
    Image.fromarray((out * 255).round().astype(np.uint8), "RGBA").save(src)
    print(f"{name}: {w}x{h} -> {tw}x{th} ({how})", flush=True)


if __name__ == "__main__":
    for n in sys.argv[1:] or NAMES:
        process(n)
