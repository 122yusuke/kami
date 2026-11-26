"""Recolour the finished film: the cyan / magenta neon language -> another pair of colours.
Only saturated cyan/magenta pixels move (skin, hair, black and white stay as they are)."""
import sys, subprocess, numpy as np, cv2
src, out, mode = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1920, 1080, 30
def band(h, c, w):
    d = np.abs((h - c + 180) % 360 - 180)
    return np.clip(1 - d / w, 0, 1) ** 0.8
def remap(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32)
    h = hsv[..., 0] * 360 / 256; s = hsv[..., 1] / 255; v = hsv[..., 2] / 255
    sat = np.clip((s - 0.18) / 0.25, 0, 1)
    wc = band(h, 190, 38) * sat            # cyan family
    wm = band(h, 312, 40) * sat            # magenta family
    wv = band(h, 255, 25) * sat            # violet in between
    if mode == "green":                    # cyan -> acid green, magenta -> purple
        h2 = h + wc * (128 - 190) + wm * (262 - 312) + wv * (258 - 255)
        s2, v2 = s, v
    else:                                  # "red": cyan -> white, magenta -> red
        h2 = h + wm * (356 - 312) + wv * (340 - 255) * 0.0
        # cyan glow -> cool steel (keeps a little blue and is dimmed) so the white letters keep a visible edge
        s2 = s * (1 - 0.62 * wc) * (1 + 0.15 * wm)
        v2 = np.clip(v * (1 - 0.30 * wc), 0, 1)
        h2 = h2 + wc * (212 - 190)
        s2 = s2 * (1 - 0.6 * wv)
    hsv2 = np.dstack([(h2 % 360) * 256 / 360, np.clip(s2, 0, 1) * 255, np.clip(v2, 0, 1) * 255])
    return cv2.cvtColor(np.clip(hsv2, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB_FULL)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-tune", "film",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    enc.stdin.write(remap(np.frombuffer(buf, np.uint8).reshape(H, W, 3)).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print("frames", n, out)
