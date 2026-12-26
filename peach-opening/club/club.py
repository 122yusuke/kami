"""Shared by the club films: full-frame effects over the glam kit. Stills and the logo only."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'glam'))
from glam import *
mul = lambda c, k: tuple(x*k for x in c)
class Club(Glam):
    def fx(s, name, **k): s.c.copy_framebuffer(s.fb, s.fa); s.b.build_mipmaps(); s.fa.use(); s.b.use(0); s.go(name, a=0, **k)      # redraw the whole frame through an effect
    def black(s, w, x, y, h, **k): return s.type(w, x, y, h, f='ArchivoExpBlack', tr=0, **k)
    def fit(s, w, W, H, f='ArchivoExpBlack', tr=0): return min(H, W/s.tt(w, f, tr)[1])
    @lru_cache(None)
    def rim(s, w='LOGO', n=900):                                          # points along the outline of the logo: x, y in units of its height, ordered left to right
        im = s.logoim(); im = im.crop(im.getbbox()); a = np.asarray(im.resize((round(im.width*200/im.height), 200))) > 127; e = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)); y, x = np.nonzero(e); o = np.argsort(x, kind='stable'); return np.stack([x[o]-a.shape[1]/2, 100-y[o]], 1)/200.
