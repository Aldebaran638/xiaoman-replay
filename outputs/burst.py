"""Decode only the short interval around a paused frame, including non-keyframes."""
import json,threading,math
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from replayscan import av, work, Path
from bars import enemy_bars
from panel import attach_target
from board import read_board
pool=ThreadPoolExecutor(max_workers=4)
gate=threading.Lock()

def analyze(frame,roster=None,plates=None):
    im=frame.to_image()
    if frame.rotation:im=im.rotate(frame.rotation,expand=True)
    if im.width<im.height or read_board(im):return []
    small=im.resize((1200,540))
    bars=enemy_bars(small)
    target=attach_target(im,bars) if bars else None
    if target and roster is not None:
        import frameview,identity
        target['hero']=frameview.focused_name(identity.vector(identity.avatar(im)),*roster)
    if plates and bars:
        import nameplate
        nameplate.assign(small,bars,plates)
    return bars

def near(a,b):
    return abs(a['p']-b['p'])<.045 and math.hypot(a['x']-b['x'],a['y']-b['y'])<32

def scan(key,ms):
    import library
    return cached_scan(key,ms,library.generation)

@lru_cache(48)
def cached_scan(key,ms,version):
    import frameview
    names,refs,_=frameview.history(key,version)
    import nameplate
    plates=nameplate.build(key,version)
    folder=work/'replays'/key
    path=Path(json.loads((folder/'frames.json').read_text('utf8'))['path'])
    center=ms/1000
    todo=[]
    with av.open(str(path)) as video:
        stream=video.streams.video[0]
        stream.codec_context.thread_count=3
        video.seek(int(max(0,center-.85)/stream.time_base),stream=stream)
        for frame in video.decode(stream):
            t=frame.time
            if t is None or t<center-.85:continue
            if t>center+1.55 or len(todo)>=320:break
            todo.append((t,pool.submit(analyze,frame,(names,refs),plates)))
            if len(todo)>10:todo[-11][1].result()
        rows=[(t,f.result()) for t,f in todo]
    hits=[]
    for i,(t,bars) in enumerate(rows):
        adjacent=[bs for u,bs in rows[max(0,i-2):i+3] if 0<abs(u-t)<.12]
        stable=[b for b in bars if any(sum(near(b,a) for a in bs)==1 for bs in adjacent)]
        precise=[b for b in bars if b.get('panel')]
        if not stable and not precise:continue
        score=(bool(precise),len(stable),-abs(t-center))
        # Seek inside the display interval instead of exactly at a rounded boundary.
        dt=rows[i+1][0]-t if i+1<len(rows) else .002
        hits.append((score,dict(t=round(t+min(.005,dt/2),5),count=len(stable),panel=precise[0]['panel'] if precise else None)))
    picks=[]
    for _,hit in sorted(hits,key=lambda v:v[0],reverse=True):
        if all(abs(hit['t']-p['t'])>.18 for p in picks):picks.append(hit)
        if len(picks)==4:break
    tracks=[]
    if rows:
        middle=min(range(len(rows)),key=lambda i:abs(rows[i][0]-center))
        for start in rows[middle][1]:
            evidence=[]
            for step in (-1,1):
                last=start
                at=rows[middle][0]
                for j in range(middle+step,len(rows) if step>0 else -1,step):
                    t,bars=rows[j]
                    dt=abs(t-at)
                    if dt>.31:break
                    found=[b for b in bars if math.hypot(b['x']-last['x'],b['y']-last['y'])<min(240,16+1850*dt) and step*(b['p']-last['p'])<.045 and abs(b['p']-last['p'])<(.045 if dt>.032 else .24)]
                    if len(found)>1:break
                    if not found:continue
                    last=found[0];at=t
                    if last.get('hero'):evidence.append(last)
            if len(evidence)>=3 and len({b['hero'] for b in evidence})==1:
                from collections import Counter
                panels=Counter((b['panel']['mx'],b['panel']['armor']) for b in evidence if b.get('panel'))
                pair=panels.most_common(1)
                tracks.append(dict(x=start['x'],y=start['y'],p=start['p'],hero=evidence[0]['hero'],
                                   stats=pair[0][0] if pair and pair[0][1]>=3 and len(panels)==1 else None))
    return dict(frames=len(rows),hits=len(hits),picks=picks,tracks=tracks)
