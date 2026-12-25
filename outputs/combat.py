from replayscan import *
from bars import enemy_bars
from panel import attach_target
from PIL import Image
import numpy as np
def readcombat(folder,progress=None):
 out=folder/'combat.json'
 if out.exists():return json.loads(out.read_text())
 frames=json.loads((folder/'frames.json').read_text('utf8'))['frames']
 data=[]
 for i,(t,b) in enumerate(frames):
  if progress:progress(i/len(frames))
  if b:data.append([0,0,None,False]);continue
  im=Image.open(folder/f'{i}.jpg')
  es=enemy_bars(im)
  target=attach_target(im,es)
  a=np.asarray(im,dtype='i2')
  # Friendly blue bars and self green bar require a dark circular badge with bright level digits.
  cut=a[12:480:2,215:1080]
  r,g,b=cut.transpose(2,0,1)
  counts=[]
  for mask in [(b>155)&(b-r>75)&(b-g>26)&(g>90),(g>145)&(g-b>56)&(g-r>25)]:
   y,x=np.where(mask[:,:-28]&~np.roll(mask,1,1)[:,:-28]&mask[:,5:-23]&mask[:,13:-15]&mask[:,23:-5]&np.roll(mask,-1,0)[:,:-28])
   found=[]
   for j,k in zip((y*2+12).tolist(),(x+215).tolist()):
    if any(abs(j-h)<15 and abs(k-w)<70 for h,w in found):continue
    badge=a[j-6:j+10,k-23:k-4]
    if (badge.max(2)<90).mean()<.32 or (badge.min(2)>145).sum()<10:continue
    if mask[(j-12)//2,k-215:k-215+25].mean()<.68:continue
    found.append((j,k))
   counts.append(len(found))
  data.append([len(es),counts[0],target and round(target['p'],2),bool(counts[1])])
 out.write_text(json.dumps(data))
 print(folder,len(data),flush=True)
 return data
if __name__=='__main__':
 import time
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:
  seen={}
  for i in range(90):
   for p in (work/'replays').glob('*/frames.json'):
    if p not in seen:seen[p]=pool.submit(readcombat,p.parent)
   if len(seen)>=4:break
   time.sleep(4)
  for f in seen.values():f.result()
