"""Stills for the renderer.   prep.py live WORK PROFILE.pdf   |   prep.py hires WORK NAME PHOTO
live : DJ photos and gig flyers out of the profile PDF      hires : full-resolution cutout (needs WORK/mat/NAME.png)"""
import sys,os,glob,subprocess,shutil
import cv2,numpy as np
from PIL import Image,ImageOps
W=sys.argv[2]
for d in('live','fly','hi','pdf'): os.makedirs(f'{W}/{d}',exist_ok=True)
if sys.argv[1]=='live':
    subprocess.run(['pdfimages','-j',sys.argv[3],f'{W}/pdf/j'],check=True); n=0
    for a,b in((92,1),(93,2),(94,3),(99,4)): shutil.copy(f'{W}/pdf/j-{a:03d}.jpg',f'{W}/live/L{b}.jpg')
    for f in sorted(glob.glob(f'{W}/pdf/j-*.jpg')):
        k=int(f[-7:-4])
        if 22<=k<=29 or 58<=k<=68 or 82<=k<=87:
            i=Image.open(f).convert('RGB'); w,h=i.size; s=min(w,h); i.crop(((w-s)//2,0,(w-s)//2+s,s)).resize((448,448),Image.LANCZOS).save(f'{W}/fly/{n:02d}.png'); n+=1
else:
    n=sys.argv[3]; im=np.array(ImageOps.exif_transpose(Image.open(sys.argv[4])).convert('RGB')); a=np.array(Image.open(f'{W}/mat/{n}.png'))[...,3]; k=.72
    a=cv2.resize(a,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); a=cv2.resize(a,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_AREA)
    Image.fromarray(np.dstack([im,a])).save(f'{W}/hi/{n}.png',compress_level=1)
