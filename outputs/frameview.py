from library import storage
import io,json
from functools import lru_cache
from PIL import Image
import numpy as np
import library,identity,board,barhp
from bars import enemy_bars
from panel import attach_target
from replay import work,root

@lru_cache(12)
def history(key,version):
    folder=work/'replays'/key
    samples=storage/'samples'/key
    opts=samples/'choices.json'
    names=json.loads(opts.read_text('utf8')) if opts.exists() else []
    refs=[identity.vector(Image.open(samples/f'opt{i}.png')) for i in range(len(names))]
    frames=json.loads((folder/'frames.json').read_text('utf8'))['frames']
    names=[n or library.learned(x) for n,x in zip(names,refs)]
    if not names:
        for i,(_,b) in enumerate(frames):
            if b and b['kind']=='stats':
                refs=portraits(key,i)
                if len(refs):
                    names=[library.classify(x) for x in refs]
                    break
    return names,np.asarray(refs),[(t,i,b) for i,(t,b) in enumerate(frames) if b]

def match(x,names,refs,minimum):
    if len(names)<2:return None
    scores=refs@x
    i=int(scores.argmax())
    if scores[i]>minimum and scores[i]-np.partition(scores,-2)[-2]>.11:return names[i]

@lru_cache(256)
def portraits(key,i):
    path=work/'replays'/key/f'b{i}.png'
    if not path.exists():return []
    with Image.open(path) as im:return [identity.vector(a) for a in identity.roster(im)[10:]]

def focused_name(x,names,refs):
    # Match the selected portrait, never assign it to neighboring bars.
    special=('心魔六耳','机甲','其他非英雄')
    local=match(x,names,refs,.63)
    if local in special:return local
    learned=library.learned(x)
    complete=bool(names) and all(names)
    if learned and (not complete or learned in names):return learned
    if local:return local
    guess=library.classify(x)
    if guess and (not complete or guess in names):return guess
    if len(names)>1:
        scores=refs@x
        i=int(scores.argmax())
        if scores[i]>.53 and scores[i]-np.partition(scores,-2)[-2]>.13:return names[i]

def selfbar(im):
    a=np.asarray(im.resize((1200,540)),dtype='i2')
    r,g,b=a.transpose(2,0,1)
    green=(g>137)&(g-b>48)&(g-r>23)
    ys,xs=np.where(green & ~np.roll(green,1,1) & np.roll(green,-3,1) & np.roll(green,-2,0))
    found=[]
    for y,x in zip(ys.tolist(),xs.tolist()):
        if not (245<x<1010 and 22<y<445):continue
        badge=a[y-6:y+11,x-23:x-4]
        if (badge.max(2)<100).mean()<.32 or (badge.min(2)>145).sum()<9:continue
        if green[y:y+5,x:x+5].mean()<.66:continue
        if (a[y-5:y+1,x:x+88].max(2)<112).mean(1).max()<.56:continue
        col=green[y:y+7,x:x+94].sum(0)>=3
        end=next((i for i in range(94) if not col[i:i+5].any()),94)
        if end>=5:found.append((abs(x-559)+abs(y-177)*.6,y,x,end))
    if found:
        _,y,x,end=min(found)
        return dict(x=x+34,y=y+5,p=min(1,end/92))

@lru_cache(128)
def defense_at(key,version,count):
    import enemygear
    names,refs,boards=history(key,version)
    def identify(i):
        return [match(x,names,refs,.74) for x in portraits(key,i)]
    return enemygear.timeline(key,boards[:count],identify)

def inspect(key,t,data):
    opts=storage/'samples'/key/'choices.json'
    version=(opts.stat().st_mtime_ns if opts.exists() else 0,library.generation)
    names,refs,boards=history(key,version)
    with Image.open(io.BytesIO(data),formats=['JPEG']) as src:
        if src.width>2400 or src.height>1080:raise ValueError
        im=src.convert('RGB')
    enemies=[];me=None
    current=board.read_board(im)
    if not current:
        small=im.resize((1200,540))
        me=selfbar(small)
        enemies=enemy_bars(small)
        for entity in enemies+([me] if me else []):entity["level"]=level(small,entity)
        for entity in enemies:
            est=barhp.estimate(im,entity['x'],entity['y'],entity['p'])
            if est.get('ok'):entity['est']=dict(mx=est['mx'],hp=est['hp'],conf=est['conf'],n=est['n'])
            elif est.get('low'):entity['est']=dict(low=True)
        target=attach_target(im,enemies)
        if target:
            target['focus']=True
            face=identity.avatar(im)
            x=identity.vector(face)
            name=focused_name(x,names,refs)
            if name:target['hero']=name
        import body_live
        if enemies:
            import nameplate
            nameplate.assign(small,enemies,nameplate.build(key,version))
            body_live.safe_detect(small,enemies,names)
    stats={};gear=None;own=None
    for stamp,i,b in reversed(boards+([(t,-1,current)] if current else [])):
        if stamp>t:continue
        if b['kind']=='gear':
            if gear is None:gear=[stamp,b['slots']]
        elif own is None:
            own=[stamp,b['table'][b['me']]]
            faces=portraits(key,i) if i>=0 else [identity.vector(a) for a in identity.roster(im)[10:]]
            for j,x in enumerate(faces):
                name=match(x,names,refs,.74)
                if name:stats[name]=[stamp,b['table'][10+j]]
        if gear and own:break
    import shop
    gear=shop.at(work/"replays"/key,t) or gear
    path=work/'replays'/key/'shop-read.json'
    changes=[]
    if path.exists():
        for event in shop.timeline(path.parent,path.stat().st_mtime_ns):
            if event[0]>t:break
            if not changes or sorted(changes[-1][1])!=sorted(event[1]):changes.append(event)
    import skills
    ability=skills.state(None if current else small,work/"replays"/key,t,me and me.get("level"))
    return dict(defense=defense_at(key,version,sum(stamp<=t for stamp,_,_ in boards)),skills=ability,changes=changes,me=me,enemies=enemies,gear=gear,own=own,stats=stats,names=names,board=bool(current))
def badge(im,e):
    x,y=e['x']-34,e['y']-5
    return np.asarray(im.crop((x-26,y-7,x,y+18)).convert('RGB')).min(2).astype('f')
def level(im,e):
    a=badge(im,e)
    windows=np.lib.stride_tricks.sliding_window_view(a,(13,17))[3:11,1:7].reshape(-1,221)
    sims=(board.norm(windows)@digits.T/221).max(0)
    best=int(sims.argmax())
    if sims[best]>.76 and sims[best]-max(sims[levels!=levels[best]])>.055:return int(levels[best])
if __name__=='__main__':
    data=[];labels=[]
    for n,j in enumerate([0,5,11,24,35,44,54,63,70,78,88,96,110,122],2):
        for i in ([1240,1320,1340,1370,1390,1400] if n==15 else [k*10+15 for k in range(j,j+5)]):
            im=Image.open(work/'replays/example_game'/f'{i}.jpg')
            e=selfbar(im)
            if e:
                data.append(badge(im,e)[6:19,3:20]);labels.append(n)
    np.savez(root/'levels.npz',digits=board.norm(np.stack(data)),levels=labels)
with np.load(root/'levels.npz') as db:digits,levels=db['digits'],db['levels']
