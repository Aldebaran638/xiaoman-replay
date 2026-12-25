from pathlib import Path
import json,re
import numpy as np
from PIL import Image
import board
root=Path(__file__).resolve().parent
work=root.parent/'work'
def lvpatch(im,j):
 y=117+j*62
 a=np.array(im.crop((872,y-7,890,y+7))).min(2).astype('f')
 return np.maximum(0,a-100)
if __name__=='__main__':
 xs=[];ys=[]
 for i,seq in [(5,'2222222222'),(232,'5544444454'),(320,'6665556555'),(631,'a999899988'),(689,'ba99999988'),(915,'dc cccccbbb'.replace(' ','')),(962,'edcccccbcc'),(1055,'fddddddddc'),(1147,'feeededddd'),(1283,'ffffffffff')]:
  if len(seq)!=10:continue
  im=Image.open(work/'replays/example_game'/f'b{i}.png')
  for j,v in enumerate(seq):
   xs.append(lvpatch(im,j));ys.append(int(v,16))
 icons=[];armor=[];names=[]
 for item in json.loads((root/'item.json').read_text('utf8')):
  p=work/'icons'/f"{item['item_id']}.jpg"
  if not p.exists():continue
  m=re.search(r'([0-9]+)物理防御',item.get('des1',''))
  icons.append(board.icon(Image.open(p)));armor.append(int(m[1]) if m else 0);names.append(item['item_name'])
 np.savez_compressed(root/'enemygear.npz',lv=board.norm(np.array(xs)),rank=ys,icons=board.norm(np.array(icons)),armor=armor,names=names)
with np.load(root/'enemygear.npz') as db:
 lv,rank,icons,armor,names=[db[k] for k in ['lv','rank','icons','armor','names']]
def read(im,gear):
 levels=[]
 for j in range(10):
  s=lv@board.norm(lvpatch(im,j)[None])[0]/252
  k=int(s.argmax())
  levels.append(int(rank[k]) if s[k]>.73 and s[k]-max(s[rank!=rank[k]])>.055 else None)
 if not gear:return levels,None
 patches=[]
 for j in range(10):
  for k in range(6):
   x,y=1069+45*k,110+62*j
   patches.append(board.icon(im.crop((x-15,y-15,x+15,y+15))))
 scores=board.norm(np.array(patches))@icons.T/300
 rows=[[] for _ in range(10)]
 for j,(tile,s) in enumerate(zip(patches,scores)):
  if tile.reshape(-1,3).std(0).max()<13:continue
  k=int(s.argmax())
  if s[k]>.55 and s[k]-max(s[armor!=armor[k]])>.065:rows[j//6].append((str(names[k]),int(armor[k])))
  else:rows[j//6].append(('?',None))
 return levels,rows

from functools import lru_cache
@lru_cache(512)
def board_data(key,i,gear):
    with Image.open(work/'replays'/key/f'b{i}.png') as im:
        return read(im,gear)

def total(row):
    if row is None or any(v is None for _,v in row):return None
    return sum(v for _,v in row)

def estimate(samples,latest):
    t,base,level,old=samples[-1]
    gt,current,items=latest or (None,None,None)
    result=dict(t=t,base=base,level=level,current=current,gearTime=gt,
                items=[n for n,_ in items or []],delta=None,growth=None)
    if old is None or total(items) is None or gt<t-6:return result
    result['delta']=total(items)-old
    if not level:return result
    slopes=[(base-old-a+g)/(level-l) for _,a,l,g in samples[:-1]
            if g is not None and l and level-l>=2]
    if slopes and min(slopes)>=0 and max(slopes)<=60 and max(slopes)-min(slopes)<=2:
        result['growth']=round(float(np.median(slopes)),2)
    return result

def timeline(key,boards,identify):
    gear={};samples={}
    for t,i,b in boards:
        isgear=b['kind']=='gear'
        labels=identify(i)
        if not labels:continue
        levels,rows=board_data(key,i,isgear)
        for j,n in enumerate(labels):
            if not n or labels.count(n)!=1:continue
            l=levels[j]
            if isgear:
                gear[n]=(t,l,rows[j])
            else:
                a=b['table'][10+j][2]
                if a is None:continue
                gt,gl,row=gear.get(n,(-100,None,None))
                paired=t-gt<=6 and (not l or not gl or l==gl)
                samples.setdefault(n,[]).append((t,a,l or (gl if paired else None),total(row) if paired else None))
    return {n:estimate(s,gear.get(n)) for n,s in samples.items()}
