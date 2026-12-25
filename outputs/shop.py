from pathlib import Path
import numpy as np,json
from PIL import Image
import board
root=Path(__file__).parent
recipes=json.loads((root/'jixiaoman-items.json').read_text('utf8'))['items']
def buy(slots,name):
    left=list(slots)
    def consume(part):
        if part in left:left.remove(part)
        else:
            for sub in recipes[part]['parts']:consume(sub)
    for part in recipes[name]['parts']:consume(part)
    return left+[name]

def glyphs(a):
    a=a[232:246,65:120,1]
    cols=np.where((a>151).sum(0)>=2)[0]
    if not len(cols):return
    n=round((cols[-1]-cols[0]+3)/9.5)
    if not 1<=n<=5:return
    xs=[round(27+(i-(n-1)/2)*9.6) for i in range(n)]
    return board.norm(np.array([a[:,x-4:x+5] for x in xs],dtype='f'))
def read(im):
    a=np.array(im)
    g=glyphs(a)
    gold=None
    if g is not None:
        scores=g@bank.T/g.shape[1]
        if scores.max(1).min()>.68:gold=int(''.join(labels[scores.argmax(1)]))
    opts={}
    for y in (218,285):
        tile=a[y-28:y+27,134:190]
        if (tile[:,:,1]>186).sum()<56:continue
        vec=board.norm(board.icon(im.crop((138,y-24,186,y+24)))[None])[0]
        s=board.icons@vec/300
        if s.max()>.49 and s.max()-np.partition(s,-2)[-2]>.07:opts[str(board.names[s.argmax()])]=round(float(s.max()),2)
    return gold,opts
def scan(folder):
    frames=json.loads((folder/'frames.json').read_text('utf8'))['frames']
    observations=[]
    for i,(t,b) in enumerate(frames):
        if b:continue
        with Image.open(folder/f'{i}.jpg') as im:gold,opts=read(im)
        if gold!=None:observations.append([round(t,2),gold,opts])
    (folder/'shop-read.json').write_text(json.dumps(observations,ensure_ascii=False),'utf8')
if __name__=='__main__':
    folder=root.parent/'work/replays/example_game'
    data=[];digits=[]
    for j,n in enumerate('300 90 90 127 145 209 249 269 285 5 21 188 208 224 244 10 26 56 72 246 262 278 298 14 169 25 41 105 121 172'.split()):
        g=glyphs(np.array(Image.open(folder/f'{20+j*9}.jpg')))
        if g is not None and len(g)==len(n):data.extend(g);digits.extend(n)
    for i,n in [(0,'300'),(15,'300'),(25,'390'),(28,'390')]:
        g=glyphs(np.array(Image.open(folder/f'{i}.jpg')))
        if g is not None and len(g)==len(n):data.extend(g);digits.extend(n)
    np.savez(root/'shop.npz',bank=data,labels=digits)
with np.load(root/'shop.npz') as db:bank,labels=db['bank'],db['labels']
if __name__=='__main__':
    for folder in sorted((root.parent/'work/replays').iterdir(),key=lambda x:x.name!='example_game'):
        if (folder/'frames.json').exists():scan(folder)
route='铁剑 铁剑 神速之靴 陨星 暗影战斧 冷静之靴 陨星 强者破军 纯净苍穹 抵抗之靴 碎星锤 名刀·司命'.split()
from functools import lru_cache
@lru_cache(16)
def timeline(folder,version):
    obs=json.loads((folder/'shop-read.json').read_text('utf8'))
    frames=json.loads((folder/'frames.json').read_text('utf8'))['frames']
    events=[]
    for t,b in frames:
        if b and b['kind']=='gear':
            slots=[v for v in b['slots'] if v]
            if '名刀·司命' in slots and '暗影战斧' not in slots:slots[slots.index('名刀·司命')]='?'
            events.append((t,'战绩页',slots))
    for j,((t,g,opts),(u,h,nxt)) in enumerate(zip(obs,obs[1:])):
        diff=g-h
        if not 100<=diff<=2700 or u-t>2.1:continue
        candidates=[k for k in opts if k not in nxt and diff<=recipes[k]['gold']+70 and (opts[k]>.56 or k in route and diff>=500)]
        if len(candidates)>1:
            candidates=[k for k in candidates if abs(recipes[k]['gold']-diff)<50]
        if len(candidates)==1:
            events.append((u,'购买推测',candidates[0]))
        elif not opts and t<70 and 256<=diff<=305 and h<55:
            events.append((u,'路径推测','铁剑'))
    slots=[];result=[]
    for t,source,val in sorted(events,key=lambda e:e[0]):
        if source=='战绩页':slots=val
        else:
            if val in ('冷静之靴','抵抗之靴'):
                slots=[n for n in slots if n not in ('抵抗之靴','冷静之靴')]
            if val in route[4:] and val in slots:continue
            if val=='名刀·司命' and '暗影战斧' not in slots:continue
            if val=='陨星' and '?' in slots and '暗影战斧' not in slots:slots=[n for n in slots if n!='?']
            new=buy(slots,val)
            if len(new)>6:continue
            slots=new
            source+=' · '+val
        result.append([t,slots,source])
    return result
def at(folder,t):
    path=folder/'shop-read.json'
    if path.exists():return next((a for a in reversed(timeline(folder,path.stat().st_mtime_ns)) if a[0]<=t),None)
