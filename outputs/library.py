import json,io,base64,threading
from identity import *
root=Path(__file__).resolve().parent
storage=Path('D:/XiaomanLab')
if not (storage/'samples').exists():storage=root
catalog=[h['cname'] for h in json.loads((root/'herolist.json').read_text('utf8'))]
lock=threading.Lock()
from functools import lru_cache
@lru_cache(maxsize=1500)
def imageuri(path):
    return 'data:image/'+('png' if path.suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(path.read_bytes()).decode()
def rows():
    for index in sorted((storage/'samples').glob('*/index.json')):
        for v in json.loads(index.read_text('utf8')):
            key=index.parent.name+'-'+v['id']
            yield key,index.parent/(v['id']+'a.png'),index.parent/(v['id']+'.jpg'),v
def body_rows():
    yield from rows()
    for p in (storage/'manual').glob('*.jpg'):
        key=p.stem
        yield key,None,p,dict(t=int(key.split('-')[2])/1000)

def teach(key,name,blob):
    import re,body_live
    if storage==root or not re.fullmatch(r'[a-f0-9]{12}-body-[0-9]{1,10}-[0-9]{1,4}-[0-9]{1,3}',key) or name not in catalog:raise ValueError
    with lock,Image.open(io.BytesIO(blob),formats=['JPEG']) as im:
        if im.size!=(148,178):raise ValueError
        folder=storage/'manual'
        folder.mkdir(exist_ok=True)
        path=folder/(key+'.jpg')
        if not path.exists():im.convert('RGB').save(path,quality=95)
        d=annotations()
        d[key]=name
        temp=storage/'labels.tmp'
        temp.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
        temp.replace(storage/'labels.json')
    body_live.start()
    body_live.update([key])

def annotations():
    f=storage/'labels.json'
    return json.loads(f.read_text('utf8')) if f.exists() else {}
@lru_cache(maxsize=3000)
def face_vector(path):
    with Image.open(path) as pic:return vector(pic)
def rebuild():
    global bank,generation
    kept=annotations()
    db={}
    for key,face,body,v in rows():
        name=kept.get(key)
        if name in catalog and name not in ('机甲','心魔六耳','其他非英雄'):db.setdefault(name,[]).append(face_vector(face))
    generation=globals().get("generation",0)+1
    bank={k:np.stack(v) for k,v in db.items()}
def learned(x):
    scores=sorted(((float((arr@x).max()),n) for n,arr in bank.items()),reverse=True)
    if scores and scores[0][0]>.81 and (len(scores)==1 or scores[0][0]-scores[1][0]>.15):return scores[0][1]
def predict(im):
    return classify(vector(im))
def classify(x):
    known=learned(x)
    if known:return known
    scores=templates@x
    i=scores.argmax()
    return str(labels[i]) if scores[i]>.66 and scores[i]-np.partition(scores,-2)[-2]>.15 else None
def predictions():
    return {k:classify(face_vector(f)) for k,f,_,_ in rows()}
def library():
    rebuild()
    kept=annotations()
    data=[]; groups={}
    for key,face,body,v in rows():
        group=key
        if not kept.get(key):
            x=face_vector(face)
            buckets=groups.setdefault('global',[])
            for anchor,members in buckets:
                if len(members)<6 and all(float(y@x)>.94 for y in members):
                    group=anchor;members.append(x);break
            else:buckets.append((key,[x]))
        data.append(dict(group=group,key=key,t=v['t'],guess=classify(face_vector(face)),label=kept.get(key,''),face=imageuri(face),body=imageuri(body)))
    choices={}
    for file in (storage/'samples').glob('*/choices.json'):
        choices[file.parent.name]=[dict(name=n or learned(face_vector(file.parent/("opt%d.png"%i))),src=imageuri(file.parent/('opt%d.png'%i))) for i,n in enumerate(json.loads(file.read_text('utf8')))]
    titles={p.parent.name:p.read_text('utf8') for p in (storage/'samples').glob('*/title.txt')}
    import body_live
    if body_live.version is not None:
        try:body_live.prioritize(data,choices)
        except Exception:
            import traceback
            traceback.print_exc()
    return dict(heroes=catalog,rows=data,choices=choices,titles=titles)
def save(key,value,expected=None):
    keys=key if isinstance(key,list) else [key]
    if not 1<=len(keys)<=6 or any(not isinstance(k,str) for k in keys):raise ValueError
    with lock:
        if not (value in catalog or value in ('','-','机甲','心魔六耳','其他非英雄')) or not set(keys)<={r[0] for r in rows()}:raise ValueError
        d=annotations()
        if expected is not None and any(d.get(k,'')!=expected for k in keys):raise ValueError
        for k in keys:d[k]=value
        temp=storage/'labels.tmp'
        temp.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
        temp.replace(storage/'labels.json')
        rebuild()
        if storage!=root:
            import body_live
            body_live.start()
            try:body_live.update(keys)
            except Exception:
                import traceback
                traceback.print_exc()
rebuild()
