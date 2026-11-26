"""Register an AI-generated android image onto the human cutout so they overlay exactly.
1) resize onto the 2x human canvas  2) ECC affine on the face (sub-pixel)
3) smooth optical-flow warp of the body so the silhouette matches  4) take the human alpha.
usage: python3 src/align_android.py <human_name> <android_image> [face_box x0,y0,x1,y1 on 2x canvas]"""
import sys
import numpy as np, cv2
from PIL import Image
from pathlib import Path

CUT = Path(__file__).resolve().parents[1] / "assets/cutouts"
name, src = sys.argv[1], sys.argv[2]
hum = Image.open(CUT / f"{name}.png").convert("RGBA")
BIG = hum.width > 1500                       # already-enhanced cutouts: work on their own canvas
W, H = (hum.width, hum.height) if BIG else (hum.width * 2, hum.height * 2)
hr = np.asarray(hum.resize((W, H), Image.LANCZOS))
a = np.asarray(Image.open(src).convert("RGBA").resize((W, H), Image.LANCZOS)).copy()
args = [x for x in sys.argv[3:] if not x.startswith("--")]
fx0, fy0, fx1, fy1 = map(int, args[0].split(",")) if args else (300, 250, 850, 800)


def gray(rgba):
    bg = Image.new("RGBA", (W, H), (128, 128, 128, 255))
    bg.alpha_composite(Image.fromarray(rgba, "RGBA"))
    return np.asarray(bg.convert("L"), np.float32) / 255


def ecc(A, Hh):
    w = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-7)
    _, w = cv2.findTransformECC(cv2.GaussianBlur(Hh[fy0:fy1, fx0:fx1], (0, 0), 1.5),
                                cv2.GaussianBlur(A[fy0:fy1, fx0:fx1], (0, 0), 1.5), w, cv2.MOTION_AFFINE, crit, None, 5)
    o = np.array([[1, 0, fx0], [0, 1, fy0], [0, 0, 1]], np.float64)
    return (o @ np.vstack([w, [0, 0, 1]]) @ np.linalg.inv(o))[:2].astype(np.float32)


Hg = gray(hr)
M = ecc(gray(a), Hg)
a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderValue=(0, 0, 0, 0))
print("face affine\n", M.round(4))
if "--face-only" in sys.argv:      # outfit silhouette differs a lot: keep the android's own outline
    Image.fromarray(a, "RGBA").save(CUT / f"{name}_android.png")
    print("residual face affine (identity = perfect)\n", ecc(gray(a), Hg).round(4))
    sys.exit(0)
# body: smooth flow between silhouettes, face left untouched
ma = cv2.GaussianBlur(a[..., 3], (0, 0), 3)
mh = cv2.GaussianBlur(hr[..., 3], (0, 0), 3)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST)
dis.setFinestScale(1); dis.setPatchSize(16); dis.setGradientDescentIterations(50)
flow = cv2.GaussianBlur(dis.calc(mh, ma, None), (0, 0), 25)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx, cy, rx, ry = (fx0 + fx1) / 2, (fy0 + fy1) / 2, (fx1 - fx0) / 2, (fy1 - fy0) / 2
flow *= np.clip((((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 - 1) / 0.8, 0, 1)[..., None]
iou = lambda p: ((p > 128) & (hr[..., 3] > 128)).sum() / ((p > 128) | (hr[..., 3] > 128)).sum()
b = cv2.remap(a, xx + flow[..., 0], yy + flow[..., 1], cv2.INTER_CUBIC, borderValue=(0, 0, 0, 0))
print("silhouette IoU: after face fit %.4f  after body warp %.4f" % (iou(a[..., 3]), iou(b[..., 3])))
hole = ((b[..., 3] < 200) & (hr[..., 3] > 0)).astype(np.uint8)
rgb = cv2.inpaint(np.ascontiguousarray(b[..., :3]), hole, 5, cv2.INPAINT_TELEA)
out = np.dstack([rgb, hr[..., 3]])
Image.fromarray(out, "RGBA").save(CUT / f"{name}_android.png")
# residual check on the face
w2 = ecc(gray(out), Hg)
print("residual face affine (identity = perfect)\n", w2.round(4))
