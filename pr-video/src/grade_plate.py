"""Pre-grade the Night Transit V3 plate (once): frames_v3 -> frames_v3g
  A. no yellow/orange: warm window lights and road streaks are re-hued into violet / cyan
  D. windows glow: bright saturated lights get a soft bloom; a few windows flicker
  C. sky depth: neon-lit cloud haze and a distant city glow in the dark sky above the street"""
import sys
import numpy as np, cv2
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC, DST = ROOT / "assets/bg/frames_v3", ROOT / "assets/bg/frames_v3g"
DST.mkdir(exist_ok=True)
rng = np.random.default_rng(4)
h, w = 1440, 2560
# static cloud texture (two octaves of smooth noise), drifted per frame
n1 = cv2.resize(rng.random((9, 16)).astype(np.float32), (w * 2, h), interpolation=cv2.INTER_CUBIC)
n2 = cv2.resize(rng.random((27, 48)).astype(np.float32), (w * 2, h), interpolation=cv2.INTER_CUBIC)
clouds = np.clip(n1 * 0.7 + n2 * 0.3, 0, 1)
yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
sky_band = np.clip((0.55 - yy) / 0.35, 0, 1)                           # upper half only
horizon_glow = np.exp(-((yy - 0.36) / 0.07) ** 2) * np.exp(-((xx - 0.5) / 0.18) ** 2)
sky_col = np.dstack([np.full((h, w), 0.5), np.full((h, w), 0.35), np.full((h, w), 0.9)]).astype(np.float32)
sky_col = sky_col * (1 - xx[..., None]) * np.array([0.3, 0.9, 1.0]) + sky_col * xx[..., None] * np.array([1.4, 0.5, 1.0])
flick = rng.random((40, 4))                                           # flickering windows: x, y, phase, rate

files = sorted(SRC.glob("f_*.jpg"))
for fi, f in enumerate(files):
    bgr = cv2.imread(str(f)).astype(np.float32) / 255
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)                          # H 0..360, S 0..1, V 0..1
    H_, S_, V_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    # A. warm hues (orange..yellow, 15-70 deg) -> violet (265) on the left half, cyan-blue (200) on the right
    warm = np.clip((H_ - 8) / 6, 0, 1) * np.clip((78 - H_) / 8, 0, 1) * np.clip((S_ - 0.05) / 0.07, 0, 1)
    b_, g_, r_ = bgr[..., 0], bgr[..., 1], bgr[..., 2]
    cream = np.clip(((r_ - b_) - 0.03) / 0.05, 0, 1) * (g_ > b_) * np.clip((V_ - 0.25) / 0.2, 0, 1)
    warm = np.maximum(warm, cream)                                      # pale cream / beige lights too
    target = 265 - 70 * (xx > 0.5)
    hsv[..., 0] = H_ * (1 - warm) + target * warm
    hsv[..., 1] = S_ * (1 - warm) + np.maximum(S_, 0.5) * warm
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    # D. window glow: bloom from bright lights + a few flickering windows
    lum = out.max(-1)
    lights = out * np.clip((lum - 0.45) / 0.3, 0, 1)[..., None]
    bloom = cv2.GaussianBlur(lights, (0, 0), 9) * 0.40 + cv2.GaussianBlur(lights, (0, 0), 30) * 0.30
    out = out + bloom
    # C. sky: only where it is dark (sky), in the upper part of the frame
    dark = np.clip((0.16 - lum) / 0.12, 0, 1)
    sh = int(fi * 2) % w
    cl = clouds[:, sh:sh + w]
    sky = (cl ** 1.8 * 0.30 + horizon_glow * 0.45)[..., None] * sky_col
    out = out + sky * (dark * sky_band)[..., None]
    cv2.imwrite(str(DST / f.name), np.clip(out * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if fi % 90 == 0:
        print(fi, flush=True)
print("done", len(files))
