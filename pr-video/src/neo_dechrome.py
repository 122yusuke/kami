"""Gold -> chrome for the 'neo' android costume set (keeps blonde hair and skin).
Gold trim is a saturated, bright yellow-orange; hair is paler, so a saturation floor separates them."""
import numpy as np, cv2


def dechrome(rgba, hair_guard_top=0.0, smin_body=0.42):
    a = rgba.astype(np.float32) / 255
    bgr = a[..., [2, 1, 0]]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    h = a.shape[0]
    yy = np.arange(h, dtype=np.float32)[:, None] / h
    smin = np.where(yy < hair_guard_top, 0.62, smin_body)
    m = np.clip((H - 18) / 6, 0, 1) * np.clip((60 - H) / 6, 0, 1) * np.clip((S - smin) / 0.12, 0, 1) * np.clip((V - 0.12) / 0.15, 0, 1)
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    lum = bgr @ np.array([0.11, 0.59, 0.3], np.float32)
    steel = np.clip((lum - 0.5) * 1.35 + 0.55, 0, 1)[..., None] * np.array([1.06, 0.98, 0.9], np.float32)  # BGR, cool
    out = bgr * (1 - m[..., None]) + steel * m[..., None]
    res = np.dstack([out[..., [2, 1, 0]], a[..., 3:]])
    return (np.clip(res, 0, 1) * 255).astype(np.uint8)
