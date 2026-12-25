"""Collect neighboring locked frames. Each crop inherits its parent ID, never a permanent prediction."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, os
import library, identity
from bars import enemy_bars
from panel import highlighted
from replayscan import av,work
from PIL import Image
import numpy as np

lab=Path('D:/XiaomanLab')
def augment(entry):
    key,face,body,row=entry
    base=lab/'neighbors'/key
    index=base/'done.json'
    if index.exists():return
    folder=work/'replays'/key.split('-')[0]
    if not (folder/'frames.json').exists():return
    video=json.loads((folder/'frames.json').read_text('utf8'))['path']
    if not Path(video).exists():return
    base.mkdir(exist_ok=True,parents=True)
    center=row['t']
    ref=library.face_vector(face)
    saved=[]
    with av.open(video) as stream:
        st=stream.streams.video[0]
        st.codec_context.thread_count=3
        stream.seek(int(max(0,center-.48)/st.time_base),stream=st)
        due=center-.48
        for fr in stream.decode(st):
            t=fr.time
            if t is None or t<due:continue
            if t>center+.48:break
            due=t+.055
            if abs(t-center)<.045:continue
            im=fr.to_image()
            if fr.rotation:im=im.rotate(fr.rotation,expand=True)
            im=im.resize((1200,540),Image.Resampling.BILINEAR)
            if identity.vector(identity.avatar(im))@ref<.86:continue
            bars=enemy_bars(im)
            e=highlighted(im,bars)
            if not e:continue
            x,y=e['x'],e['y']
            if not(55<x<1145 and 15<y<395):continue
            if any(b!=e and abs(b['x']-x)<58 and abs(b['y']-y)<70 for b in bars):continue
            fn=str(round(t*1000))+'.jpg'
            im.crop((x-74,y-18,x+74,y+160)).save(base/fn,quality=94)
            saved.append(fn)
    index.write_text(json.dumps(saved),'utf8')

def expand():
    tags=library.annotations()
    entries=[e for e in library.rows() if tags.get(e[0]) in library.catalog]
    with ThreadPoolExecutor(4) as pool:
        for i,_ in enumerate(pool.map(augment,entries)):
            if i%25==0:print(i,len(entries),flush=True)
if __name__=='__main__':expand()
