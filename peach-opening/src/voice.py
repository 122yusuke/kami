"""voice.py : run inside the voice folder that holds lj.onnx. Synthesises candidate sentences and keeps the one a speech recogniser hears best.
audio.py cuts single words out of the two results by fixed times, so check those times again if the sentences change."""
import subprocess,numpy as np,wave,sys
from piper import PiperVoice,SynthesisConfig
from faster_whisper import WhisperModel
v=PiperVoice.load('lj.onnx'); m=WhisperModel('base.en',device='cpu',compute_type='int8')
def syn(txt,ls,ns=.6,nw=.7):
    return np.concatenate([c.audio_float_array for c in v.synthesize(txt,SynthesisConfig(length_scale=ls,noise_scale=ns,noise_w_scale=nw))])
def asr(x):
    from scipy.signal import resample_poly
    y=resample_poly(x,320,441).astype('f4'); y=np.pad(y,8000); r,_=m.transcribe(y,beam_size=5,word_timestamps=True)
    return [(w.word.strip(),w.start-.5,w.end-.5,round(w.probability,2)) for s in r for w in s.words]
def save(n,x):
    w=wave.open(n,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes((np.clip(x/np.abs(x).max()*.95,-1,1)*32767).astype('<i2').tobytes());w.close()
best={}
for key,cands,tgt in (('peach',['I want to eat a peach.','She gave me a ripe peach.','The color is peach.','They call her peach!','A sweet, juicy, peach!'],'peach'),('open',['Now, open your eyes.','Open your eyes!','It is time to open your eyes.','Please, open your eyes.'],'eyes')):
    for c in cands:
        for ls in (1.15,1.45):
            x=syn(c,ls); W=asr(x); hit=[w for w in W if w[0].lower().strip('.,!')==tgt]; print(key,ls,c,'→',' '.join(w[0] for w in W),hit)
            if hit:
                if key=='open':
                    ow=[w for w in W if w[0].lower().strip('.,!')=='open'];
                    if not ow: continue
                    p=min(hit[0][3],ow[0][3])
                else: p=hit[-1][3]
                p+= .02*(ls>1.3)
                if key not in best or p>best[key][0]: best[key]=(p,c,ls,x,W)
for k,(p,c,ls,x,W) in best.items():
    save(k+'_full.wav',x); print('BEST',k,p,c,ls,W); np.save(k+'_words.npy',np.array([(w[0],w[1],w[2]) for w in W],dtype=object),allow_pickle=True)
