"""cutout.py <kit> <outdir> <index...> : background removal for the artist photos (BiRefNet + foreground estimation).
Run one photo per process: the model needs several GB of memory."""
import glob, os, sys, numpy as np
from PIL import Image, ImageOps
from rembg import new_session, remove
from pymatting import estimate_foreground_ml
fs = sorted(glob.glob(sys.argv[1]+'/Artist pic_PEACH/**/*.*', recursive=True)); ses = new_session('birefnet-general'); os.makedirs(sys.argv[2], exist_ok=True)
for k in map(int, sys.argv[3:]):
    im = ImageOps.exif_transpose(Image.open(fs[k])).convert('RGB')
    if im.height > 2600: im = im.resize((round(im.width*2600/im.height), 2600), Image.LANCZOS)
    a = np.asarray(remove(im, session=ses, only_mask=True)).astype(np.float64)/255; fg = estimate_foreground_ml(np.asarray(im).astype(np.float64)/255, a)
    Image.fromarray((np.dstack([np.clip(fg, 0, 1), a])*255+.5).astype(np.uint8), 'RGBA').save(f'{sys.argv[2]}/p{k:02d}.png'); print(k, os.path.basename(fs[k]), im.size)
