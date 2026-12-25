import os
os.environ.setdefault('MKL_THREADING_LAYER','SEQUENTIAL')
os.environ['OPENBLAS_NUM_THREADS']='1'
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import unquote
import secrets,json,threading,webbrowser,sys,subprocess,re,traceback
import replay,library,body_live
from replay import root,work,Path
prefix='/'+secrets.token_hex(18)+'/'
state={}
lock=threading.Lock()
def progress(text,value):
 global state
 state=dict(busy=True,text=text,pct=int(value*100))
def choose():
 result=subprocess.run([sys.executable,'-X','utf8',str(root/'pick_video.py')],capture_output=True,check=True)
 return json.loads(result.stdout)
def analyze():
 global state
 try:
  name=choose()
  if not name:
   state=dict(cancelled=True);return
  path=Path(name).resolve()
  if path.suffix.lower()!='.mp4' or not path.is_file():raise ValueError
  progress('检查历史对局',0)
  key=replay.tag(path)
  cached=(work/'replays'/key/'combat.json').exists()
  focus=replay.run([path],False,progress)
  if not (library.storage/'samples'/focus/'index.json').exists():
   from collect import extract
   threading.Thread(target=extract,args=(path,),daemon=True).start()
  cached=cached and focus==key
  state=dict(id=focus,cached=cached,key=secrets.token_hex(8))
 except Exception:
  traceback.print_exc()
  state=dict(error='解析失败，请检查 MP4 是否为完整的横屏游戏录像及磁盘空间。')
 finally:lock.release()
def dashboard():
 html=(root/'Replay.html').read_text('utf8')
 a=html.index('const games=')+len('const games=')
 games,n=json.JSONDecoder().raw_decode(html[a:])
 for g in games:
  g['src']='movie/'+g['id']
  for e in g['events']:e['still']='image/'+g['id']+'/'+e['still'].split('/')[-1]
 return (html[:a]+json.dumps(games,ensure_ascii=False).replace('<',r'\u003c')+html[a+n:]).encode()
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def valid(self):
  return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port) and self.path.startswith(prefix)
 def reply(self,code,data,mime='text/plain; charset=utf-8'):
  if isinstance(data,str):data=data.encode()
  self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)))
  self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if not self.valid():return self.send_error(404)
  path=unquote(self.path[len(prefix):])
  try:
   if not path:return self.reply(200,dashboard(),'text/html; charset=utf-8')
   m=re.fullmatch('burst/([0-9a-f]{12})/([0-9]{1,9})',path)
   if m:
    import burst
    if not burst.gate.acquire(False):return self.reply(409,'busy')
    try:return self.reply(200,json.dumps(burst.scan(m[1],int(m[2]))),'application/json')
    except (ValueError,OSError):return self.send_error(400)
    finally:burst.gate.release()
   if path=='learning':return self.reply(200,json.dumps(body_live.status()),'application/json')
   if path=='status':return self.reply(200,json.dumps(state),'application/json')
   if path=='library':return self.reply(200,json.dumps(library.library()),'application/json')
   if path=='Jixiaoman.html':
    page=(root/path).read_text('utf8')
    return self.reply(200,page,'text/html; charset=utf-8')
   if path=='Replay.html':return self.reply(200,dashboard(),'text/html; charset=utf-8')
   if path=='对局经济.csv':return self.reply(200,(root/path).read_bytes(),'text/csv')
   m=re.fullmatch(r'image/([0-9a-f]{12})/([0-9]+\.jpg)',path)
   if m:return self.reply(200,(work/'replays'/m[1]/m[2]).read_bytes(),'image/jpeg')
   m=re.fullmatch('movie/([0-9a-f]{12})',path)
   if not m:return self.send_error(404)
   path=Path(json.loads((work/'replays'/m[1]/'frames.json').read_text('utf8'))['path'])
   size=path.stat().st_size;lo,hi=0,size-1
   span=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
   if span:lo=int(span[1]);hi=min(hi,int(span[2] or hi))
   if lo>hi:return self.send_error(416)
   self.send_response(206 if span else 200)
   if span:self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}')
   self.send_header('Accept-Ranges','bytes');self.send_header('Content-Type','video/mp4')
   self.send_header('Content-Length',str(hi-lo+1));self.end_headers()
   with path.open('rb') as src:
    src.seek(lo)
    while lo<=hi:
     buf=src.read(min(512*1024,hi-lo+1))
     if not buf:break
     self.wfile.write(buf);lo+=len(buf)
  except FileNotFoundError:self.send_error(404)
  except (ConnectionError,TimeoutError):pass
 def do_POST(self):
  if not self.valid() or self.headers.get('Origin')!='http://'+self.headers['Host']:return self.send_error(403)
  if self.path==prefix+'teach':
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=150000:raise ValueError
    library.teach(self.headers['X-Sample'] or '',unquote(self.headers['X-Hero'] or ''),self.rfile.read(n))
    return self.reply(200,'OK')
   except (ValueError,OSError,TypeError):return self.send_error(400)
  m=re.fullmatch(r'frame/([0-9a-f]{12})/([0-9]{1,10})',self.path[len(prefix):])
  if m:
   try:
    import frameview
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=3000000:raise ValueError
    result=frameview.inspect(m[1],int(m[2])/1000,self.rfile.read(n))
    return self.reply(200,json.dumps(result),'application/json')
   except (ValueError,OSError,TypeError):return self.send_error(400)
  if self.path==prefix+'label':
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=1024:raise ValueError
    req=json.loads(self.rfile.read(n))
    library.save(req['key'],req['label'],req['expected'])
    return self.reply(200,json.dumps(library.predictions()),'application/json')
   except (ValueError,TypeError,KeyError):return self.send_error(400)
   return self.reply(200,'OK')
  if self.path!=prefix+'choose':return self.send_error(404)
  if self.headers.get('Content-Length','0')!='0':return self.send_error(400)
  if not lock.acquire(False):return self.reply(409,'已有任务正在运行。')
  progress('请在电脑上选择录像',0)
  threading.Thread(target=analyze,daemon=True).start()
  self.reply(202,'OK')
if __name__=='__main__':
 body_live.start()
 with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
  address='http://127.0.0.1:'+str(server.server_port)+prefix
  print('本地复盘操作台，关闭此窗口停止服务。',address,flush=True)
  focus=sys.argv[1] if len(sys.argv)>1 else ''
  if re.fullmatch(r'[0-9a-f]{12}@[0-9]+(?:[.][0-9]+)?',focus):address+='#'+focus
  webbrowser.open(address);server.serve_forever()
