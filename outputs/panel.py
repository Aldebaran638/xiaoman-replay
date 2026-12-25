from pathlib import Path
import numpy as np
with np.load(Path(__file__).with_name('digits.npz')) as net:
    W,V,B,C=net.values()
def read(a,x,y):
    pieces=np.stack([a[y-9:y+9,j-6:j+6] for j in x]).reshape(-1,216).astype('f')
    if pieces.std(1).min()<20:return '',0
    z=(pieces-pieces.mean(1,keepdims=True))/(pieces.std(1,keepdims=True)+1)
    scores=np.maximum(z@W+B,0)@V+C
    p=1/np.exp(scores-scores.max(1,keepdims=True)).sum(1)
    return ''.join(map(str,scores.argmax(1))),round(float(p.min()),3)
def panel(im,debug=False):
    w,h=im.size
    a=np.asarray(im.crop((round(w*.55),0,round(w*.72),round(h/12))).convert('RGB').resize((408,90)),dtype='i2')
    shield=a[55:68,101:116]
    if (shield[:,:,0]-shield[:,:,1]>60).mean()<.35:return
    a=a.min(2)

    # Three-digit physical defense only. Reject clipped and ambiguous text.
    armor,conf=read(a,[127,139,151],63)
    if conf<.85 or not 90<=int(armor)<=999:return
    if (a[55:70,157:164]>120).sum()>5:return
    matches=[]
    for n in range(5,11):
        if (a[26:42,110:int(182-6*n-4)]>125).sum()>3:continue
        if (a[26:42,int(182+6*n+4):255]>125).sum()>3:continue
        for m in (4,5):
            if not 1<=n-m<=m:continue
            x=[182+12*i-6*(n-1)+(-3 if i<n-m else 3) for i in range(n)]
            num,q=read(a,x,34)
            if q<.78 or num.startswith('0') or num[-m]=='0':continue
            hp,mx=int(num[:-m]),int(num[-m:])
            if 2000<=mx<=40000 and hp<=mx:
                matches.append(dict(hp=hp,mx=mx,armor=int(armor)))
    if len(matches)==1:return matches[0]

def attach_target(im,bars):
    target=highlighted(im,bars)
    if target is None:return
    info=panel(im)
    if info and abs(info['hp']/info['mx']-target['p'])<.035:
        target['panel']=info
    return target
def highlighted(im,bars):
    matches=[]
    for e in bars:
        x,y=e['x'],e['y']
        w,h=im.size
        crop=im.crop((round((x-30)*w/1200),round((y-14)*h/540),
                      round((x+55)*w/1200),round((y+17)*h/540)))
        r,g,b=np.asarray(crop.convert('RGB').resize((85,31)),dtype='i2').transpose(2,0,1)
        amber=((r>175)&(g>75)&(g<192)&(g-b>40)).sum(1)
        if amber[:10].max()>48 and amber[20:].max()>48:matches.append(e)
    if len(matches)==1:return matches[0]
