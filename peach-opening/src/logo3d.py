"""Turn the official vector logo (PEACH_logo.ai) into bevelled, extruded 3D letters."""
import sys, numpy as np, pymupdf, mapbox_earcut as earcut
from shapely.geometry import Polygon

def bez(p0, p1, p2, p3, n=6):
    t = np.linspace(0, 1, n + 1)[1:, None]
    return (1-t)**3*p0 + 3*(1-t)**2*t*p1 + 3*(1-t)*t*t*p2 + t**3*p3

def letters(ai):
    page = pymupdf.open(ai, filetype='pdf')[0]; out = []
    for g in page.get_drawings():
        rings, cur = [], []
        for it in g['items']:
            pts = [np.array([q.x, q.y]) for q in it[1:]]
            if not cur or np.linalg.norm(cur[-1] - pts[0]) > .3:
                if cur: rings.append(cur)
                cur = [pts[0]]
            cur += [pts[1]] if it[0] == 'l' else list(bez(*pts))
        rings.append(cur)
        polys = [Polygon(r).buffer(0).simplify(.9) for r in rings if len(r) > 3]
        polys.sort(key=lambda p: -p.area); p = polys[0]
        for h in polys[1:]: p = p.difference(h)
        out.append(p)
    out.sort(key=lambda p: p.bounds[0]); return out

def clean(r):
    """drop the tiny rounded corners and snap almost-axis-aligned edges"""
    r = [np.array(p, float) for p in r]
    i = 0
    while i < len(r) and len(r) > 4:
        n = len(r); a, b, c, d = r[i-1], r[i], r[(i+1) % n], r[(i+2) % n]
        if np.linalg.norm(c-b) < 5:
            M = np.array([b-a, -(d-c)]).T
            q = a + (b-a)*np.linalg.solve(M, c-a)[0] if abs(np.linalg.det(M)) > 1 else (b+c)/2
            r[i] = q; r.pop((i+1) % n); i = 0; continue
        i += 1
    for _ in range(4):
        for i in range(len(r)):
            a, b = r[i-1], r[i]; dx, dy = abs(a-b)
            if dy < 2.5 and dx > 8: a[1] = b[1] = (a[1]+b[1])/2
            if dx < 2.5 and dy > 8: a[0] = b[0] = (a[0]+b[0])/2
    return np.array(r)

def inset(r, b, sign):
    """per-vertex mitre offset, keeps a 1:1 vertex mapping so bevel quads are trivial"""
    n = len(r); o = np.zeros_like(r)
    for i in range(n):
        a, c, d = r[i-1], r[i], r[(i+1) % n]
        e1 = (c-a)/np.linalg.norm(c-a); e2 = (d-c)/np.linalg.norm(d-c)
        n1 = np.array([-e1[1], e1[0]])*sign; n2 = np.array([-e2[1], e2[0]])*sign
        m = n1+n2; m /= max(np.linalg.norm(m), 1e-6); o[i] = c + m*b/max(m@n1, .35)
    return o

def build(ai, depth=.17, bevel=.0085):
    L = letters(ai); xs = [p.bounds for p in L]
    x0, x1 = min(b[0] for b in xs), max(b[2] for b in xs); y0, y1 = min(b[1] for b in xs), max(b[3] for b in xs)
    s = 2/(x1-x0); cx, cy = (x0+x1)/2, (y0+y1)/2; V = []; flat = []; centers = []
    for li, p in enumerate(L):
        rings = [clean(np.array(p.exterior.coords)[:-1])] + [clean(np.array(h.coords)[:-1]) for h in p.interiors]
        rings = [np.c_[(r[:, 0]-cx)*s, -(r[:, 1]-cy)*s] for r in rings]; ins = []
        b = rings[0]; centers.append([(b[:, 0].min()+b[:, 0].max())/2, (b[:, 1].min()+b[:, 1].max())/2, 0])
        for k, r in enumerate(rings):
            A = np.sum(r[:, 0]*np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1)*r[:, 1])
            if (A < 0) != (k > 0): r = r[::-1]            # outer CCW, holes CW → material on the left
            rings[k] = r; ins.append(inset(r, bevel, 1))
        flat.append(rings)
        for face, z in ((1, depth/2), (-1, -depth/2)):
            v = np.concatenate(ins); ends = np.cumsum([len(r) for r in ins]).astype(np.uint32)
            idx = earcut.triangulate_float64(v, ends).reshape(-1, 3)
            for tri in idx:
                for i in tri: V.append([*v[i], z, 0, 0, face, li, 1.])
        for r, q in zip(rings, ins):
            n = len(r)
            for i in range(n):
                j = (i+1) % n; e = r[j]-r[i]; e = e/np.linalg.norm(e); nx, ny = e[1], -e[0]
                def quad(a, b_, c, d, nn, em):
                    for u in (a, b_, c, a, c, d): V.append([*u, *nn, li, em])
                zf, zb = depth/2, depth/2-bevel
                k = 2**-.5
                quad([*q[i], zf], [*q[j], zf], [*r[j], zb], [*r[i], zb], (nx*k, ny*k, k), .5)
                quad([*q[i], -zf], [*q[j], -zf], [*r[j], -zb], [*r[i], -zb], (nx*k, ny*k, -k), .5)
                quad([*r[i], zb], [*r[j], zb], [*r[j], -zb], [*r[i], -zb], (nx, ny, 0), 0.)
    return np.array(V, 'f4'), np.array(centers, 'f4'), flat, (y1-y0)*s

if __name__ == '__main__':
    V, C, flat, h = build(sys.argv[1]); np.savez(sys.argv[2], V=V, C=C, h=h)
    # flat logo: rasterised straight from the untouched vector artwork
    from PIL import Image
    pg = pymupdf.open(sys.argv[1], filetype='pdf')[0]; r = pymupdf.Rect()
    for g in pg.get_drawings(): r |= g['rect']
    k = 4096/r.width; px = pg.get_pixmap(matrix=pymupdf.Matrix(k, k), clip=r, colorspace='gray', alpha=False)
    im = 255-np.frombuffer(px.samples, 'u1').reshape(px.height, px.stride)[:, :px.width]
    im = np.pad(im, 24); Image.fromarray(im).save(sys.argv[3])
    print(len(V)//3, 'tris', 'h', round(float(h), 4), im.shape, [len(x[0]) for x in flat])
