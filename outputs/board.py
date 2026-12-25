import numpy as np
from PIL import Image
from pathlib import Path
def glyph(a,x,y,n):
    return np.stack([a[y-7:y+7,j-5:j+5] for j in [round(x+(k-(n-1)/2)*9.25) for k in range(n)]]).astype('f')
def norm(t):
    t=t.reshape(len(t),-1)
    return (t-t.mean(1,keepdims=True))/(t.std(1,keepdims=True)+1e-5)
def icon(im):
    a=np.asarray(im.resize((12,12)).convert('RGB'),dtype='f')[1:-1,1:-1]
    return a.reshape(-1)
def header(im):
    return np.asarray(im.crop((174,45,215,315)).resize((12,90)).convert('L'),dtype='f').flatten()
with np.load(Path(__file__).with_name('board.npz')) as d:
    names,icons,heads=d['names'],d['icons'],d['heads']
with np.load(Path(__file__).with_name('boardnet.npz')) as d:
    W,V,B,C=d.values()
def number(a,x,y,n):
    z=glyph(a,x,y,n)
    if z.std((1,2)).min()<7:return None
    pred=np.maximum(norm(z)@W+B,0)@V+C
    val=pred.argmax(1)
    if np.exp(pred-pred.max(1,keepdims=True)).sum(1).max()>1.12 or not val[0]:return None
    return int(''.join(map(str,val)))
with np.load(Path(__file__).with_name('immune.npz')) as d:
    masks,values=norm(d['a']),d['v']
def immunity(a,x,y):
    tile=a[y-9:y+9,x-20:x+20,1].astype('f')
    if tile.std()<8:return None
    scores=masks@norm(tile[None])[0]/tile.size
    i=int(scores.argmax())
    if scores[i]>.83 and scores[i]-scores[values!=values[i]].max()>.14:return int(values[i])
def read_board(im):
    w,h=im.size
    if np.asarray(im.crop((int(w*.85),int(h*.012),int(w*.873),int(h*.058))).convert('L')).mean()<105:return
    im=im.resize((1600,720)).convert('RGB')
    hs=heads@norm(header(im)[None,:])[0]/1080
    if max(hs)<.75 or abs(hs[0]-hs[1])<.07:return
    a=np.asarray(im)
    bands=[int(a[y-18:y+7,782:804,2].mean()) for y in range(114,674,62)]
    me=int(np.argmax(bands))
    if sorted(bands)[-1]-sorted(bands)[-2]<22:
        # Gold player name on the red side
        pixels=a[:,320:445].astype(int)
        gold=(pixels[:,:,0]-pixels[:,:,2]>45)&(pixels[:,:,1]>100)
        counts=[gold[y-19:y+1].sum() for y in range(98,658,62)]
        me=int(np.argmax(counts))
        if max(counts)<90 or sorted(counts)[-2]>max(counts)*.65:return
    if hs[0]>hs[1]:
        slots=[]
        for j in range(6):
            x,y=490+j*45,110+62*me
            t=icon(im.crop((x-15,y-15,x+15,y+15)))
            sim=icons@norm(t[None,:])[0]/300
            k=int(sim.argmax())
            slots.append('' if t.reshape(-1,3).std(0).max()<13 else str(names[k]) if sim[k]>.54 and sim[k]-np.partition(sim,-2)[-2]>.06 else '?')
        return dict(kind='gear',me=me,slots=slots)
    table=[]
    for side in range(2):
        channel=a[:,:,0 if side else 2]
        for i in range(10):
            row=[]
            for x,n in [(525,4),(589,3),(717,3),(781,2)]:
                x+=608*side;y=114+i*62
                strip=channel[y-7:y+7,x-28:x+28].astype(int)
                active=np.where(strip.max(0)>np.percentile(strip,15)+44)[0]
                if not len(active):row.append(None);continue
                count=n+int(active[-1]-active[0]>n*9.25+3)
                row.append(number(channel,x,y,count) if n<=count<=n+1 else None)
            row.append(immunity(a,965 if side else 359,114+i*62))
            table.append(row)
    return dict(kind='stats',me=me,table=table)
class BoardReader:
    def __init__(self):
        self.prev=None
        self.last=0
    def push(self,stamp,im):
        d=read_board(im)
        old=self.prev if stamp-self.last<.45 else None
        self.prev,self.last=d,stamp
        if not d or not old or d['kind']!=old['kind'] or d['me']!=old['me']:return
        if d['kind']=='gear':
            if old==d:return d
            return
        table=[[v if v==u else None for v,u in zip(r,s)] for r,s in zip(d['table'],old['table'])]
        if sum(r[0]!=None and r[2]!=None for r in table)>=10:
            return dict(kind='stats',me=d['me'],table=table)
