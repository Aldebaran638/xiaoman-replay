import numpy as np
from PIL import Image
centers=[(829,469),(894,377),(985,306)]
def coords(x,y,n):
    a=(np.arange(n)[:,None,None]+np.linspace(.1,.9,17)[None,:,None])*2*np.pi/n
    return (np.rint(y-np.cos(a)*np.arange(45,49)).astype(int),np.rint(x+np.sin(a)*np.arange(45,49)).astype(int))
rings=[coords(x,y,n) for (x,y),n in zip(centers,[6,6,3])]
def scores(im):
    a=np.asarray(im,dtype='i2')
    for coords_ in rings:
        r,g,b=a[coords_].transpose(3,0,1,2)
        gold=(r>150)&(g>127)&(r-b>38)&(g-b>18)&(r>=g)
        yield gold.mean((1,2))
from functools import lru_cache
import json,bisect
from pathlib import Path
root=Path(__file__).parent
def charge_tile(im,k):
    x,y=centers[k]
    a=np.asarray(im.crop((x-48,y+18,x-28,y+45)),dtype='f').min(2)
    a=np.clip(a-100,0,120)
    return a/(np.linalg.norm(a)+1e-5)
if __name__=='__main__':
    folder=root.parent/'work/replays/example_game'
    tiles=[charge_tile(Image.open(folder/f'{i}.jpg'),k) for i,k in [(740,1),(505,0),(505,1),(219,0),(219,1)]]
    np.save(root/'charge.npy',tiles)
    np.save(root/'locked.npy',np.asarray(Image.open(folder/'145.jpg').crop((954,275,1016,337)).convert('L'),dtype='f'))
locked=np.load(root/'locked.npy')
tiles=np.load(root/'charge.npy')
# Tight digit masks exclude the flashing skill rim and the label beside it.
digits=np.clip((np.load(root/'charge_digits.npy').astype('f')-116)/90,0,1)
digits/=np.linalg.norm(digits,axis=(2,3),keepdims=True)
def charge(im,k):
    x,y=centers[k]
    raw=np.asarray(im.crop((x-45,y+20,x-30,y+42)),dtype='f').min(2)
    if raw.max()<120:return 0
    tile=np.clip((raw-100)/90,0,1)
    patches=np.lib.stride_tricks.sliding_window_view(tile,(20,13)).reshape(9,-1)
    patches=patches/(np.linalg.norm(patches,axis=1,keepdims=True)+1e-6)
    rank=(digits[k].reshape(5,-1)@patches.T).max(1)
    if rank.max()>.77 and rank.max()-np.partition(rank,-2)[1]>.075:
        return (1,2,3,0,0)[rank.argmax()]
    # Some frames show an actual zero, distinguish it from a missing digit.
    if (raw[4:16,2:5]>160).mean()>.65 and (raw[4:16,10:13]>160).mean()>.65 and raw[7:14,6:9].mean()<125:return 0

def decode(im):
    result=[]
    for j,s in enumerate(scores(im)):
        n=int((s>.50).sum())
        ok=n and min(s[:n])>.50 and max(s[n:],default=0)<.26 and s[:n].mean()>.69
        result.append(n if ok else None)
    if result[2] is None and any(result[:2]):
        patch=np.asarray(im.crop((954,275,1016,337)).convert('L'),dtype='f')
        if patch.std()>10 and np.corrcoef(locked.flatten(),patch.flatten())[0,1]>.82:result[2]=0
    return result
@lru_cache(12)
def stamps(folder):
    return [v[0] for v in json.loads((folder/'frames.json').read_text('utf8'))['frames']]
@lru_cache(800)
def previous(folder,i):
    with Image.open(folder/f'{i}.jpg') as im:return decode(im)
def ult_lit(im):
    # Only the bright gold icon indicates readiness. Ignore the outer rank ring.
    if im is None:return False
    r,g,b=np.asarray(im.crop((958,279,1012,330)),dtype='i2').transpose(2,0,1)
    return bool(((r>180)&(g>130)&(r-b>45)).mean()>.32)

def state(im,folder,t,level=None):
    times=stamps(folder)
    last=bisect.bisect_right(times,t)-1
    ranks=decode(im) if im else [None]*3
    src=['本帧' if v is not None else '未读到' for v in ranks]
    counts=[charge(im,k) if im and ranks[k]!=0 else None for k in range(2)]
    votes=[{} for _ in ranks]
    for i in range(last,max(last-16,-1),-1):
        if times[i]<t-12 or None not in ranks:break
        try:past=previous(folder,i)
        except OSError:continue
        for k,n in enumerate(past):
            if ranks[k] is None and n is not None:
                votes[k][n]=votes[k].get(n,0)+1
                if votes[k][n]>=2:
                    ranks[k]=n;src[k]='近期推测'
    if level and sum(v or 0 for v in ranks)>level:
        for k in range(3):
            if src[k]=='近期推测':ranks[k]=None;src[k]='待核对'
    return dict(ranks=ranks,sources=src,charges=counts,ultReady=bool(ranks[2] and 3 not in counts and ult_lit(im)))
