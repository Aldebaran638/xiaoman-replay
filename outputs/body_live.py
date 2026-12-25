"""Live body retrieval. The portrait path remains usable during cold start."""
import threading,time,json,traceback,subprocess,sys
import numpy as np
from pathlib import Path
from PIL import Image
import library
lab=library.storage
lock=threading.RLock()
encoder=None
version=None
state='加载中'
event=threading.Event()
training=False
started=False

def load():
    global version,encoder,weights,labels,vectors,state,vision,train_body,keys,raw
    with lock:
        import vision,train_body
        if encoder is None:
            encoder=vision.Encoder()
            encoder([Image.new('RGB',(88,88))])
        bank=lab/'bank.npz'
        stamp=(bank.stat().st_mtime_ns,(lab/'labels.json').stat().st_mtime_ns)
        if version==stamp:return
        tags=library.annotations()
        with np.load(bank) as d:
            weights=d['w']
            keys=d['keys']
            x=d['x']
        labels=np.array([tags.get(k,'') for k in keys])
        import nameplate
        excluded=set(nameplate.conflicts())
        ok=np.isin(labels,library.catalog)&~np.isin(keys,list(excluded))
        keys,labels=keys[ok],labels[ok]
        raw=x[ok]
        missing={k for k,n in tags.items() if n in library.catalog}-set(keys)-excluded
        if missing:
            pending=[r for r in library.body_rows() if r[0] in missing]
            for i in range(0,len(pending),12):
                batch=pending[i:i+12]
                ims=[]
                for k,_,path,_ in batch:
                    with Image.open(path) as pic:ims.append(vision.body(pic))
                raw=np.concatenate([raw,encoder(ims)])
                labels=np.append(labels,[tags[r[0]] for r in batch])
                keys=np.append(keys,[r[0] for r in batch])
        vectors=train_body.project(raw,weights)
        version=stamp
        state=vision.device.upper()+' · '+str(len(set(labels)))+' 类 · '+str(len(labels))+' 帧'

def match(ims,names):
    with lock:
        load()
        features=encoder(ims)
        z=train_body.project(features,weights)
        return [train_body.candidates(q,raw,v,vectors,labels,names) for q,v in zip(features,z)]

def detect(im,enemies,names):
    todo=[e for e in enemies if not e.get('hero') and 48<e['x']<1152 and 12<e['y']<407]
    if not todo or version is None:return
    guesses=match([vision.body(im,e['x'],e['y']) for e in todo],names)
    taken={e['hero'] for e in enemies if e.get('hero')}
    for e,g in sorted(zip(todo,guesses),key=lambda z:z[1][1] if z[1] else 0,reverse=True):
        if not g:continue
        n,score,gap,accept=g
        if n in taken:continue
        if accept:
            e.update(hero=n,inferred=True,bodyScore=round(score,3))
            taken.add(n)

def update(keys):
    event.set()
    if version is not None:load()

def worker():
    global state,training
    try:
        load()
        if version[1]>version[0]:event.set()
    except Exception:
        state='外观库未载入'
        traceback.print_exc()
    while True:
        event.wait()
        while event.is_set():
            event.clear()
            time.sleep(8)
        training=True
        try:
            import expand_body
            expand_body.expand()
            with (lab/'auto.log').open('a',encoding='utf8') as log:
                subprocess.run([str(lab/'env/Scripts/python.exe'),'-X','utf8',str(library.root/'train_body.py')],stdout=log,stderr=log,check=True)
            load()
        except Exception:
            state='更新失败，保留上版'
            traceback.print_exc()
        finally:training=False

def start():
    global started
    with lock:
        if started or lab==library.root:return
        started=True
        threading.Thread(target=worker,daemon=True).start()


def status():
    return dict(text='训练中 · '+state if training else '等待更新 · '+state if event.is_set() else state,
                labels=sum(n in library.catalog for n in library.annotations().values()))

def safe_detect(im,enemies,names):
    global state
    try:detect(im,enemies,names)
    except Exception:
        state='外观识别异常，使用头像'
        traceback.print_exc()

def prioritize(rows,choices):
    paths={k:b for k,_,b,_ in library.rows()}
    pending=[r for r in rows if not r['label']]
    for i in range(0,len(pending),12):
        batch=pending[i:i+12]
        ims=[]
        for r in batch:
            with Image.open(paths[r['key']]) as pic:ims.append(vision.body(pic))
        for r,g in zip(batch,match(ims,[])):
            if not g:continue
            n,score,gap,accepted=g
            roster=[item['name'] for item in choices.get(r['key'].split('-')[0],[])]
            if roster and all(roster) and n not in roster:continue
            r['confident']=accepted and r['guess']==n
            r['priority']=0 if r['guess'] and r['guess']!=n else 1 if not r['guess'] else 2
            if accepted and not r['guess']:r['guess']=n
