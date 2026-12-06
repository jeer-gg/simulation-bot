"""Original synthesized impacts and optional Spanish speech, no copyrighted samples."""
import json, wave, subprocess, tempfile, pathlib
import numpy as np
RATE=24000

def build(d):
 n=round(d['duration']*RATE); mix=np.zeros(n,dtype=np.float32); rng=np.random.default_rng(d['seed'])
 def hit(f,force):
  start=round(f/d['fps']*RATE); size=min(int(.15*RATE),n-start)
  if size<=0:return
  t=np.arange(size)/RATE; freq=400+min(force,300)*2
  mix[start:start+size]+=(np.sin(2*np.pi*freq*t)+.18*rng.normal(size=size))*np.exp(-t*35)*min(.12,force/1500)
 for f,force in d['impacts']:hit(f,force)
 for f in d['crossings'].values():hit(f,150)
 with wave.open('effects.wav','wb') as w:w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes((np.clip(mix,-.7,.7)*32767).astype('<i2').tobytes())
 script=d.get('creative',{}).get('script','').strip()
 if script:
  # Bound script length to avoid a truncated sentence; remove entire trailing sentences if necessary.
  import re
  sentences=re.split(r'(?<=[.!?])\s+',script); limit=int((d['duration']-.8)*2.5); chosen=[]
  for sentence in sentences:
   if len((' '.join(chosen+[sentence])).split())>limit:break
   chosen.append(sentence)
  script=' '.join(chosen) or '¿Qué alternativa elegirías?'
  pathlib.Path('narration.txt').write_text(script,encoding='utf-8')
  subprocess.run(['espeak-ng','-v','es','-s','165','-w','voice.wav','-f','narration.txt'],check=True)
  with wave.open('voice.wav') as w: length=w.getnframes()/w.getframerate()
  tempo=max(1,length/max(1,d['duration']-.5))
  if tempo>2: raise RuntimeError('Narration too long')
  subprocess.run(['ffmpeg','-loglevel','error','-y','-i','effects.wav','-i','voice.wav','-filter_complex',f'[1:a]atempo={tempo:.5f},adelay=200,apad[v];[0:a]volume=0.65[e];[e][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]','-map','[a]','-ar',str(RATE),'audio.wav'],check=True)
 else: pathlib.Path('audio.wav').write_bytes(pathlib.Path('effects.wav').read_bytes())
if __name__=='__main__':build(json.load(open('race.json')))
