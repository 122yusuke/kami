"""Cut the press photos out (BiRefNet). One photo per process: the model needs ~12 GB RAM.  matte.py SRC.jpeg OUT.png"""
import sys
from rembg import new_session,remove
from PIL import Image,ImageOps
i=ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB'); i.thumbnail((2400,2700))
remove(i,session=new_session('birefnet-portrait')).save(sys.argv[2])
