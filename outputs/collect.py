from library import storage
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'work/decoder'))
import av,json,hashlib
from PIL import Image
from bars import enemy_bars
from panel import attach_target
def extract(path):
    with path.open('rb') as file:
        tag=hashlib.sha256(file.read(1048576)+str(path.stat().st_size).encode()).hexdigest()[:12]
    dest=storage/'samples'/tag
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'index.json').exists():print('Already imported:',path.name);return
    import re
    title=re.search(r'Screenrecording_\d{4}(\d\d)(\d\d)_(\d\d)(\d\d)',path.name)
    if title:(dest/'title.txt').write_text('{}月{}日 · {}:{}'.format(*title.groups()),'utf8')
    rows=[]
    from board import read_board
    from identity import roster,identify
    best=-1
    with av.open(str(path)) as c:
        st=c.streams.video[0];st.codec_context.thread_count=4;st.codec_context.thread_type='AUTO'
        due=0;last=-1;report=0
        for f in c.decode(st):
            t=f.time
            if t is None or t<due:continue
            due=t+.23
            if t>=report:
                print(path.name,round(t),"seconds",len(rows),"samples",flush=True)
                report=t+30
            im=f.to_image()
            if f.rotation:im=im.rotate(f.rotation,expand=True)
            if im.width<im.height:continue
            if best<10:
                info=read_board(im)
                if info and info['kind']=='stats':
                    pics=roster(im)[10:]
                    names=[identify(pic) for pic in pics]
                    names=[n if n and names.count(n)==1 else None for n in names]
                    score=sum(bool(n) for n in names)
                    if score>best:
                        best=score
                        for i,pic in enumerate(pics):pic.save(dest/('opt%d.png'%i))
                        (dest/'choices.json').write_text(json.dumps(names,ensure_ascii=False),'utf8')
            # sample only frames with the red target portrait ring
            w,h=im.size
            im=im.resize((1200,540),Image.Resampling.BILINEAR)
            import numpy as np
            r,g,b=np.array(im.crop((811,4,847,40)),dtype='i2').transpose(2,0,1)
            if ((r-g>55)&(r>110)).sum()<45:continue
            bars=enemy_bars(im)
            e=attach_target(im,bars)
            if e is None or t-last<.46:continue
            x,y=e['x'],e['y']
            if y>400:continue
            last=t;key=str(int(t*1000))
            import nameplate
            nameplate.crop(im,x,y).save(dest/(key+'n.png'))
            im.crop((x-74,y-18,x+74,y+160)).save(dest/(key+'.jpg'),quality=94)
            im.crop((812,5,846,39)).save(dest/(key+'a.png'))
            rows.append(dict(id=key,t=round(t,2),**e))
            if len(rows)%10==0:print(len(rows),round(t),flush=True)
    (dest/'index.tmp').write_text(json.dumps(rows),'utf8')
    (dest/'index.tmp').replace(dest/'index.json')
    print('samples',len(rows))
if __name__=='__main__':
    for p in sys.argv[1:]:extract(Path(p))

