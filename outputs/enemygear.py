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
# Supplement catalog artwork with actual in-game shop templates.
by_name=dict(zip(names,armor))
icons=np.vstack((icons,board.icons))
armor=np.concatenate((armor,[by_name[n] for n in board.names]))
names=np.concatenate((names,board.names))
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
  else:
   x,y=1069+45*(j%6),110+62*(j//6)
   variants=np.array([board.icon(im.crop((x+dx-z,y+dy-z,x+dx+z,y+dy+z)))
                      for z in (16,19,22) for dx in (-2,0,2) for dy in (-2,0,2)])
   best=(board.norm(variants)@icons.T/300).max(0)
   k=int(best.argmax())
   if best[k]>.65 and best[k]-max(best[armor!=armor[k]])>.08:
    rows[j//6].append((str(names[k]),int(armor[k])))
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


# S36 formal update https://www.wangyoushe.com/info/Ej6wc
catalog=json.loads((root/'hero_armor.json').read_text('utf8'))
observed={'元流之子(射手)':13,'孙权':13.5,'刀锋宝贝':15.5,'心魔六耳':15.5}
roles={h['cname']:h['hero_type'] for h in json.loads((root/'herolist.json').read_text('utf8'))}
typical={r:float(np.median([v[1] for n,v in catalog.items() if roles[n]==r])) for r in set(roles.values())}

def resolve(n,events):
    gear=None
    attrs=[]
    pairs=[]
    last_level=None
    # Pair in either order, using only events already visible at this timestamp.
    equips=[e for e in events if e[2] is not None]
    for t,l,row,a in events:
        if l:last_level=l
        if row is not None:
            gear=(t,l,row)
            continue
        if a is None or not 50<=a<=3000:continue
        near=[e for e in equips if abs(e[0]-t)<=6 and (not l or not e[1] or e[1]==l)]
        match=min(near,key=lambda e:abs(e[0]-t),default=None)
        old=total(match[2]) if match else None
        level=l or (match and match[1])
        attrs.append((t,a,level,old))
        if level and old is not None:pairs.append((t,level,a,old))
    if not gear and not attrs:return
    gt,gl,items=gear or (None,None,None)
    t,a,l,_=attrs[-1] if attrs else (None,None,None,None)
    base,g=catalog.get(n,(150,observed.get(n,typical.get(roles.get(n)))))
    source='S36公告' if n in catalog else '录像拟合' if n in observed else '同职业中位数'
    return dict(t=t,base=a,level=l,current=last_level,gearTime=gt,gearLevel=gl,
                items=[k for k,_ in items or []],equipment=total(items),initial=base,
                growth=g,source=source,pairs=pairs[-24:])

def timeline(key,boards,identify):
    events={}
    for t,i,b in boards:
        isgear=b['kind']=='gear'
        labels=identify(i)
        if not labels:continue
        levels,rows=board_data(key,i,isgear)
        for j,n in enumerate(labels):
            if not n or labels.count(n)!=1:continue
            events.setdefault(n,[]).append((t,levels[j],rows[j] if isgear else None,
                                            None if isgear else b['table'][10+j][2]))
    return {n:d for n,v in events.items() if (d:=resolve(n,v))}
