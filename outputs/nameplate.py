"""Match the white lettering above a bar only within its own recording."""
from functools import lru_cache
import numpy as np
from PIL import Image
import library

def crop(im,x,y):
    return im.crop((x-47,y-29,x+73,y-9))

def ink(pic):
    rgb=np.asarray(pic.convert('RGB'),dtype='f')
    a=rgb.min(2)
    # Remove smooth scenery and isolate neutral high contrast strokes.
    bg=np.asarray(pic.convert('L').resize((24,4),Image.Resampling.BOX).resize(pic.size),dtype='f')
    return np.maximum(0,a-np.maximum(102,bg+8))

def whiten(a):
    return a-.19*(np.roll(a,3,-1)+np.roll(a,-3,-1)+np.roll(a,2,-2)+np.roll(a,-2,-2))

def scores(pic,bank):
    a=ink(pic)
    windows=np.lib.stride_tricks.sliding_window_view(a,(15,96))[1:,9:16].reshape(-1,1440)
    windows=whiten(windows.reshape(-1,15,96)).reshape(-1,1440)
    windows/=np.maximum(1,np.linalg.norm(windows,axis=1,keepdims=True))
    return (windows@bank.T).max(0)

def from_board(im,scale=.74):
    out=[]
    for i in range(10):
        y=88+i*62
        a=np.asarray(im.crop((933,y-10,1060,y+10)),dtype='f')
        band=np.maximum(a[:,:,0]-60,a[:,:,2]-91)
        band=np.maximum(0,band)
        cols=np.where(band.max(0)>19)[0]
        if not len(cols) or cols[0]>16:
            out.append(np.zeros(1440,'f'));continue
        end=cols[-1]+2
        tile=Image.fromarray(band[:,:end])
        tile=tile.resize((round(tile.width*scale),15),Image.Resampling.BILINEAR)
        canvas=Image.new('F',(96,15));canvas.paste(tile,((96-tile.width)//2,0))
        x=whiten(np.array(canvas)).ravel()
        out.append(x/max(1,np.linalg.norm(x)))
    return np.stack(out)

@lru_cache(20)
def build(key,version):
    import frameview as f
    if not (f.work/'replays'/key/'frames.json').exists():return
    names,refs,boards=f.history(key,version)
    if len(names)!=10:return
    # Rows change order between snapshots. Bind each line to its own portrait.
    best=None
    count=0
    for _,i,b in boards:
        if b['kind']!='stats':continue
        identified=[f.match(x,names,refs,.61) for x in f.portraits(key,i)]
        if len(identified)!=10:continue
        identified=[n if n and identified.count(n)==1 else None for n in identified]
        if sum(map(bool,identified))<=count:continue
        with Image.open(f.work/'replays'/key/f'b{i}.png') as im:
            bank=np.stack([from_board(im,s) for s in (.715,.74,.765)])
        count=sum(map(bool,identified))
        best=(bank.reshape(-1,1440),identified)
        if count==10:break
    return best

def lookup(pic,db):
    if db is None:return
    bank,labels=db
    sc=scores(pic,bank).reshape(-1,10).max(0)
    i=sc.argmax()
    s=float(sc[i])
    if labels[i] and s>=.35 and s-np.partition(sc,-2)[-2]>.105:
        return labels[i],s

def assign(im,bars,db):
    if not db or not bars:return
    claimed={e['hero'] for e in bars if e.get('hero')}
    votes={}
    for e in bars:
        if e.get('hero') or e['y']<29:continue
        # A neighboring bar or its resource strip can sit over this name.
        if any(0<e['y']-o['y']<38 and abs(e['x']-o['x'])<90 for o in bars):continue
        result=lookup(crop(im,e['x'],e['y']),db)
        if result and result[0] not in claimed:
            votes.setdefault(result[0],[]).append((e,result[1]))
    for name,hits in votes.items():
        if len(hits)!=1:continue
        e,s=hits[0]
        e.update(hero=name,inferred=True,plateScore=round(s,3))

def conflicts():
    tags=library.annotations()
    for k,_,path,_ in library.rows():
        name=tags.get(k)
        pic=path.with_name(path.stem+'n.png')
        if not pic.exists() or name not in library.catalog:continue
        db=build(k.split('-')[0],library.generation)
        with Image.open(pic) as im:result=lookup(im,db)
        if result and name!=result[0] and result[1]>.45:
            yield k
