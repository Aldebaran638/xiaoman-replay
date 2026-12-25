from library import storage
from combat import *
import economy,os,csv,webbrowser
from urllib.parse import quote
def url(p):
 try:return quote(os.path.relpath(p,root).replace(os.sep,'/'))
 except ValueError:return Path(p).as_uri()
def gold(folder,frames):
 manual=json.loads((root/'verified-gold.json').read_text('utf8')).get(folder.name)
 if manual:return manual
 rows=[]
 for i,(t,b) in enumerate(frames):
  if not b:continue
  a,e,p=economy.read(Image.open(folder/f'b{i}.png'),b)
  if not a or not e or min(a,e)<2000 or max(a,e)>400000:continue
  if rows:
   t0,x,y,*_=rows[-1]
   if a<x or e<y or max(a-x,e-y)>3500+500*(t-t0):continue
  if p and (p>a or p<max([r[3] or 0 for r in rows]+[0])):p=None
  if rows and t-t0<2 and not p:continue
  rows.append([t,a,e,p,None])
 return rows
def report(folder):
 d=json.loads((folder/'frames.json').read_text('utf8'))
 frames=d['frames'];combat=readcombat(folder)
 points=gold(folder,frames)
 events=[]
 for i,(e,a,p,me) in enumerate(combat):
  if e==0:continue
  t=frames[i][0]
  if not events or t-events[-1][-1][0]>6:events.append([])
  events[-1].append((t,i,e,a,p,me))
 fights=[]
 for ev in events:
  if len(ev)<2 and ev[0][2]<2:continue
  t0=ev[0][0];t1=ev[-1][0]
  peak=max(ev,key=lambda v:(v[2],v[4]!=None,v[3]))
  allies=max(v[3] for v in ev)
  multi=sum(v[2]>=2 for v in ev)
  team=multi>=2 and allies>=1 or peak[2]>=3
  near=[p for p in points if p[0]<=t0 and t0-p[0]<=100]
  after=[p for p in points if p[0]>=t1 and p[0]-t1<=100]
  fights.append(dict(start=max(0,t0-5),end=min(t1+5,d['duration']),first=t0,last=t1,peak=peak[0],enemies=peak[2],mates=peak[3],team=team,locks=sum(v[4]!=None for v in ev),hits=len(ev),still=url(folder/f'{peak[1]}.jpg'),before=near[-1] if near else None,after=after[0] if after else None))
 path=Path(d['path'])
 title=storage/'samples'/folder.name/'title.txt'
 name=title.read_text('utf8') if title.exists() else path.stem
 return dict(id=folder.name,name=name,src=url(path),duration=d['duration'],gold=points,events=fights,frames=len(frames),gap=max([b[0]-a[0] for a,b in zip(frames,frames[1:])]+[0]),modified=path.stat().st_mtime,checked=folder.name in json.loads((root/'verified-gold.json').read_text('utf8')))
def build(focus=None):
 games=[report(p.parent) for p in (work/'replays').glob('*/frames.json') if Path(json.loads(p.read_text('utf8'))['path']).exists()]
 games.sort(key=lambda g:g['modified'],reverse=True)
 for g in games:print(g['name'],len(g['events']),sum(x['team'] for x in g['events']),len(g['gold']))
 with (root/'对局经济.csv').open('w',encoding='utf-8-sig',newline='') as file:
  w=csv.writer(file);w.writerow(['对局','录像秒','我方','敌方','团队经济差','个人累计','击杀','死亡','助攻'])
  for g in games:
   for t,a,b,v,k in g['gold']:w.writerow([g['name'],t,a,b,a-b,v,*(k or [])])
 html=(root/'replay.template').read_text('utf8').replace('__DATA__',json.dumps(games,ensure_ascii=False).replace('<',r'\u003c'))
 html=html.replace('__INSPECT__',(root/'inspect.html').read_text('utf8')).replace('__DAMAGE__',(root/'damage.js').read_text('utf8'))
 target=root/'Replay.html'
 target.write_text(html,'utf8')
 return target
def run(paths,launch=True,progress=None):
 focus=None
 for p in paths:
  base=work/'replays'/tag(Path(p))
  already=(base/'combat.json').exists() and (base/'frames.json').exists() and Path(json.loads((base/'frames.json').read_text('utf8'))['path']).exists()
  folder=scan(Path(p).resolve(),(lambda x:progress('抽取画面',x)) if progress else None);focus=folder.name
  already=already and folder==base
  if not (folder/"shop-read.json").exists():
   import shop
   if progress:progress("核对购买记录",.8)
   shop.scan(folder)
  readcombat(folder,(lambda x:progress('识别交锋',x)) if progress else None)
  import re
  title=re.search(r'Screenrecording_[0-9]{4}([0-9]{2})([0-9]{2})_([0-9]{2})([0-9]{2})',Path(p).name)
  if title:
   loc=storage/'samples'/focus;loc.mkdir(parents=True,exist_ok=True)
   (loc/'title.txt').write_text('{}月{}日 · {}:{}'.format(*title.groups()),'utf8')
 if progress:progress('生成复盘',1)
 target=root/'Replay.html'
 if not (len(paths)==1 and target.exists() and already and ('"id": "'+focus+'"') in target.read_text('utf8')):
  target=build(focus)
 if launch:webbrowser.open(target.as_uri()+('#'+focus if focus else ''))
 return focus
if __name__=='__main__':run(sys.argv[1:])
