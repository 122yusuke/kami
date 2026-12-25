"""flashcheck.py <video> : flashes per second (luminance and saturated red), whole frame and quarter-screen tiles, listed per shot when over 3."""
import subprocess,numpy as np,sys
import film
f=sys.argv[1]; W,H=240,135
b=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
v=np.frombuffer(b,'u1').reshape(-1,H,W,3); lin=((v/255.)**2.2).astype('f4'); Y=lin@np.array([.2126,.7152,.0722],'f4')
R,G,B=lin[...,0],lin[...,1],lin[...,2]; red=np.maximum(R-G-B,0)*(R/(R+G+B+1e-4)>=.8)
def ev(x,th,dark):
    ext=[0];d=0
    for i in range(1,len(x)):
        a=x[i]-x[ext[-1]]
        if d*a>0: ext[-1]=i
        elif abs(a)>=th and min(x[i],x[ext[-1]])<dark: ext.append(i);d=np.sign(a)
    return np.array(ext[1:])
tiles=[(a,c) for a in (0,34,67) for c in (0,60,120)]; n=len(v)
def curve(e): return np.array([np.sum((e>=i)&(e<i+60))//2 for i in range(0,n)])
def full(s,th,dk): return curve(ev(s.mean((1,2)),th,dk))
def tile(s,th,dk): return np.max([curve(ev(s[:,a:a+68,c:c+120].mean((1,2)),th,dk)) for a,c in tiles],0)
FL,TL,FR,TR=full(Y,.1,.8),tile(Y,.1,.8),full(red,.12,9),tile(red,.12,9)
print('whole-frame lum',FL.max(),'tile lum',TL.max(),'whole-frame red',FR.max(),'tile red',TR.max())
st=[x[0] for x in film.SHOTS]+[60.]
for a0,b0 in zip(st[:-1],st[1:]):
    a,b=int(a0*60),int(b0*60); w=slice(a,max(a+1,b-20)); m=[int(c[w].max()) for c in (FL,TL,FR,TR)]
    if max(m)>3: print(f'{a0:6.2f}-{b0:6.2f} lum full/tile',m[0],m[1],'red full/tile',m[2],m[3])
