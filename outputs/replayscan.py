from pathlib import Path
import sys,json,hashlib
root=Path(__file__).resolve().parent
work=root.parent/'work'
sys.path.insert(0,str(work/'decoder'))
import av
from recordings import digest,remember
from board import read_board
def tag(path):
 with path.open('rb') as f:return hashlib.sha256(f.read(1048576)+str(path.stat().st_size).encode()).hexdigest()[:12]
def scan(path,progress=None,dense=False):
 key=tag(path)
 folder=work/'replays'/key
 known=folder/'source.json'
 if known.exists():
  record=json.loads(known.read_text('utf8'))
  from recordings import identity
  if record['path']!=str(path) or record['info']!=identity(path):
   sha=digest(path)
   if record['sha']!=sha:folder=work/'replays'/sha[:12]
 folder.mkdir(exist_ok=True,parents=True)
 idx=folder/'frames.json'
 if idx.exists():
  data=json.loads(idx.read_text('utf8'))
  old=Path(data['path'])
  changed=not old.is_file()
  if not changed and (folder/'source.json').exists():
   from recordings import identity
   changed=json.loads((folder/'source.json').read_text('utf8'))['info']!=identity(old)
  if changed:
   data['path']=str(path.resolve());idx.write_text(json.dumps(data),'utf8')
  remember(folder,Path(data["path"]))
  return folder
 frames=[]
 with av.open(str(path)) as c:
  st=c.streams.video[0];st.codec_context.thread_count=3
  if not dense and c.duration and st.frames and st.frames>c.duration/1e6*12:
   st.codec_context.skip_frame='NONKEY'
  last=-1
  for f in c.decode(st):
   t=f.time
   if t is None or t-last<.39:continue
   im=f.to_image()
   if f.rotation:im=im.rotate(f.rotation,expand=True)
   if im.width<im.height:continue
   last=t
   if progress and c.duration:progress(min(1,t*1e6/c.duration))
   b=read_board(im)
   if b:im.resize((1600,720)).save(folder/f'b{len(frames)}.png',compress_level=1)
   im.resize((1200,540),2).save(folder/f'{len(frames)}.jpg',quality=86)
   frames.append([round(t,3),b])
   if len(frames)%300==0:print(path.name,len(frames),round(t),flush=True)
  if not dense and frames and c.duration and (len(frames)<c.duration/1e6*.7 or max([v[0]-u[0] for u,v in zip(frames,frames[1:])]+[0])>8):
   return scan(path,progress,True)
  if not frames:raise ValueError('没有找到横屏游戏画面')
  idx.write_text(json.dumps(dict(path=str(path.resolve()),duration=c.duration/1e6,frames=frames),ensure_ascii=False),'utf8')
 remember(folder,path)
 print(folder,len(frames),flush=True)
 return folder
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(2) as pool:list(pool.map(scan,sorted(work.glob('*.mp4'))))
