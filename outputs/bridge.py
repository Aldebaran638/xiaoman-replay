import os
os.environ.setdefault('MKL_THREADING_LAYER','SEQUENTIAL')
os.environ['OPENBLAS_NUM_THREADS']='1'
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from live import grab
import library,body_live
from board import BoardReader
from panel import attach_target
from bars import enemy_bars,Confirm
import secrets,json,io,webbrowser,time,threading
root=Path(__file__).resolve().parent
key='/'+secrets.token_hex(18)+'/'
clock=time.perf_counter
deadline=0
source=picture=result=None
def loop(fn):
    while True:
        if clock()>deadline:
            time.sleep(.1)
            continue
        try:fn()
        except Exception as ex:
            print(ex)
            time.sleep(.08)
def capture():
    global source
    start=clock()
    im=grab()
    source=(clock(),im)
    time.sleep(max(.001,(1/60 if im else .2)-(clock()-start)))
def consume(encode):
    global picture,result
    confirm=Confirm()
    reader=BoardReader()
    last=0
    def step():
        global result,picture
        nonlocal last
        snap=source
        if not snap or snap[0]<=last or snap[1] is None:
            time.sleep(.002 if encode else .006);return
        last,im=snap
        if encode:
            buf=io.BytesIO()
            if im.width>=1600:im=im.reduce(2)
            im.save(buf,'JPEG',quality=78)
            picture=(last,buf.getvalue())
        else:
            board=reader.push(last,im)
            bars=[] if reader.prev else enemy_bars(im)
            if board and board['kind']=='stats':
                board['names']=[library.identify(pic) for pic in library.roster(im)]
            target=attach_target(im,bars)
            if target is not None:
                target['hero']=library.predict(library.avatar(im))
                if target['hero'] is None:target.pop('hero')
            if bars:body_live.safe_detect(im.resize((1200,540)),bars,[])
            enemies=confirm.push(last,bars)
            result=(last,enemies,board)
    loop(step)
def start():
    for fn in (lambda:loop(capture),lambda:consume(True),lambda:consume(False)):
        threading.Thread(target=fn,daemon=True).start()
class Handler(BaseHTTPRequestHandler):
    disable_nagle_algorithm=True
    def log_message(self,*a):pass
    def do_GET(self):
        global deadline
        if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or self.path not in (key,key+'frame',key+'stream',key+'library'):
            return self.send_error(404)
        video=self.path==key+'stream'
        if self.path==key:
            data=(root/'Jixiaoman.html').read_bytes()
            mime='text/html; charset=utf-8'
        elif self.path==key+'library':
            data=json.dumps(library.library()).encode()
            mime='application/json'
        elif video:mime='multipart/x-mixed-replace; boundary=live'
        else:
            deadline=clock()+2
            snap=result
            ok=source and source[1] is not None and snap and clock()-snap[0]<.6
            data=json.dumps(dict(board=snap[2],enemies=snap[1],stamp=snap[0],fps=fps) if ok else {}).encode()
            mime='application/json'
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        if not video:self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        try:
            if video:self.stream()
            else:self.wfile.write(data)
        except OSError:pass
    def do_POST(self):
        host=f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host')!=host or self.path!=key+'label' or self.headers.get('Origin')!='http://'+host:
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=512:raise ValueError
            data=json.loads(self.rfile.read(size))
            library.save(data['key'],data['label'],data.get('expected'))
        except (ValueError,KeyError,TypeError):
            return self.send_error(400)
        payload=json.dumps(library.predictions()).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
    def stream(self):
        global fps,deadline
        last=count=0
        begin=clock()
        deadline=begin+2
        self.connection.settimeout(2)
        while clock()<deadline:
            pic=picture
            if not pic or pic[0]<=last or clock()-pic[0]>.5:
                time.sleep(.002);continue
            last,raw=pic
            self.wfile.write(b'--live\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n'%len(raw)+raw+b'\r\n')
            count+=1
            if clock()-begin>=1:
                fps=round(count/(clock()-begin));begin=clock();count=0
fps=0
if __name__=='__main__':
    body_live.start()
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        import sys
        review_only='--library' in sys.argv
        if not review_only: start()
        url=f'http://127.0.0.1:{srv.server_port}'+key
        print('Close this window to stop.',url,flush=True)
        webbrowser.open(url+('#review' if review_only else ''))
        srv.serve_forever()




