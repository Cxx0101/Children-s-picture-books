"""Local studio. One loopback endpoint for the library, editor and export."""
from books import *
from platform_support import open_folder, LOCAL_VOICES
import server as tts, movie, vault, gallery
import mimetypes, tempfile, webbrowser, sys, urllib.request as http
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,unquote
HOST='127.0.0.1:8770'
ORIGIN='http://'+HOST
def presets(name=None,value=None):
    db=sqlite3.connect(HOME/'工作室.sqlite3')
    try:
        with db:
            db.execute('create table if not exists voices(name text primary key, value text)')
            if name:db.execute('insert or replace into voices values(?,?)',(clean(name),json.dumps(value)))
            return {k:json.loads(v) for k,v in db.execute('select * from voices order by name')}
    finally:db.close()
def info():
    return dict(desktop=getattr(sys,'frozen',False),localVoices=LOCAL_VOICES,authVersion=4,legacy=isinstance(tts.keys['豆包'],tuple),resources=tts.resources,ready={k:bool(v) for k,v in tts.keys.items()})
def configure(x):
    old=tts.keys.copy()
    try:
        if x['engine'] not in old:raise ValueError
        tts.configure(x)
        saved=vault.load()
        saved[x['engine']]=tts.keys[x['engine']]
        vault.write(saved)
    except Exception:
        tts.keys.update(old)
        raise
    return info()
def checkprefs(prefs):
    allowed={}
    for role,p in prefs.items():
        clean(role)
        if p['engine'] not in ('原版','本机','豆包','MiniMax') or not (65<=p['speed']<=140 and -5<=p['pitch']<=5):raise RuntimeError('音色参数不正确')
        allowed[role]={k:p[k] for k in ('engine','speed','pitch','id','voice','resource') if k in p}
    return allowed
def import_old(b,p,x):
    if not p.get('legacy'):raise RuntimeError('只支持迁移首部作品')
    s=p['state']
    prefs=checkprefs(x['prefs'])
    old=[v for v in x.get('takes',[]) if take(b,v['id']).is_file()]
    positions={shot.get('source',i):i for i,shot in enumerate(s['shots'])}
    for v in old:v['i']=positions.get(v['i'],v['i'])
    if not old:raise RuntimeError('未找到此作品的录音，请在原浏览器中打开')
    for r in s['prefs']:
        if r in prefs:s['prefs'][r]=prefs[r]
    known={v['id'] for v in old}
    s['takes']=old+[v for v in s['takes'] if v['id'] not in known]
    s['stars']=x.get('stars',[])
    p['imported']=True
    commit(b,p)
    apply_theme(b,p)
    return dict(ok=True)
def apply_theme(b,p):
    c=read(b.parent/THEME)
    c['prefs'].update({r:v for r,v in p['state']['prefs'].items() if v['engine']!='原版'})
    c['music']=p['state']['music']
    save(b.parent/THEME,c)
    save(b.parent/'主题公共素材/角色音色/默认.json',c['prefs'])
def save_state(b,p,x):
    old=p['state']
    s=x['state']
    if len(old['shots'])!=len(s['shots']):raise RuntimeError('分镜数发生变化，请刷新')
    s['prefs']=checkprefs(s['prefs'])
    if not 0<=s['music']<=150:raise ValueError
    for a,z in zip(old['shots'],s['shots']):
        if [l['role'] for l in a['lines']]!=[l['role'] for l in z['lines']]:raise RuntimeError('角色发生变化，请刷新')
        if not 1<=z['duration']<=120 or any(not 0<=l['start']<l['end']<=z['duration']+.03 for l in z['lines']):raise RuntimeError('时间轴范围不正确')
    if s!=old:
        if x['rev']!=p['rev']:raise RuntimeError('另一窗口已更新，请导出配音方案后刷新')
        p['state']=s
        commit(b,p)
    return dict(rev=p['rev'])
def runfilm(b,x):
    if not movie.LOCK.acquire(False):raise RuntimeError('已有导出任务运行中')
    try:
        with LOCK:
            p=read(b/CONFIG)
            if p['rev']!=x['rev']:raise RuntimeError('项目已更新，请重新打开')
            clips=assets(b,p)
            score=resolve(b,p['assets']['music']) if p['assets'].get('music') and x['music'] else None
            shots=p['state']['shots'][1:]
            validate(shots)
        result=movie.compose(x,shots,project=(clips,score,b/F[13],lambda uid:take(b,uid),p['title']))
        name=result['name']
        save(b/F[12]/(name+'.json'),dict(project=p,plan=x))
        shutil.copy2(b/F[13]/(name+'.srt'),b/F[11])
        with LOCK:
            current=read(b/CONFIG)
            current['exports'].append(name)
            current['state']['lastMovie']=result
            commit(b,current)
            result['rev']=current['rev'] if current['rev']==p['rev']+1 else p['rev']
        return result
    finally:movie.LOCK.release()
def action(path,x,upload=None):
    if path=='material':return gallery.change(x,checkprefs)
    if path=='bridge':bridge();return dict(ok=True)
    if path=='backup':
        root=lookup(x['id'],x.get('theme',False))
        dest=HOME.parent/'绘本备份'
        dest.mkdir(exist_ok=True)
        name=root.name+'-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:5]
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            archive=shutil.make_archive(str(Path(tmp)/'copy'),'zip',root.parent,root.name)
            Path(archive).replace(dest/(name+'.zip'))
        return dict(file=str(dest/(name+'.zip')))
    if path=='style':
        t=lookup(x['id'],True)
        c=read(t/THEME)
        c['style']=x['style'].strip()
        save(t/THEME,c)
        return dict(ok=True)
    if path=='theme':return dict(id=read(theme(x['title'],x.get('style',''))/THEME)['id'])
    if path=='create':
        b=create(lookup(x['theme'],True),x['title'],x['shots'])
        return dict(id=read(b/CONFIG)['id'])
    if path=='key':return configure(x)
    if path=='open':
        open_folder(lookup(x['id'],x.get('theme',False)) if x.get('id') else HOME)
        return dict(ok=True)
    b=lookup(x['book'])
    p=read(b/CONFIG)
    if path=='move':return gallery.move(b,p,x)
    if path=='save':return save_state(b,p,x)
    if path=='preset':return presets(x['name'],checkprefs({'角色':x['value']})['角色'])
    if path=='defaults':apply_theme(b,p);return dict(ok=True)
    if path=='import':return import_old(b,p,x)
    if path=='upload':
        attach(b,p,x['slot'],upload)
        if x['slot']=='music':p['state'].pop('musicRef',None)
        commit(b,p)
        return dict(rev=p['rev'])
    if path=='restore':
        prev=read(b/F[15]/('v%06d.json'%int(x['version'])))
        for k in ['state','assets','style']:p[k]=prev[k]
        commit(b,p)
        return dict(ok=True)
    if path=='plan':
        missing=[i for i,f in enumerate(assets(b,p),1) if not f.is_file()]
        ids={f.stem for f in (b/F[9]).glob('*/*.wav')}
        return dict(ids=[i for i in x['ids'] if i in ids],missing=missing)
    raise RuntimeError('未知操作')
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def handle(self):
        try:super().handle()
        except ConnectionError:pass
    def send(self,obj,kind='application/json; charset=utf-8'):
        file=isinstance(obj,Path)
        if file:
            if not obj.is_file():return self.send_error(404)
            size=obj.stat().st_size
            kind=mimetypes.guess_type(obj.name)[0] or 'application/octet-stream'
        else:
            obj=json.dumps(obj,ensure_ascii=False).encode('utf8')
            size=len(obj)
        span=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range','')) if file else None
        if span:
            start=int(span[1]);end=min(size-1,int(span[2]) if span[2] else size-1)
            if start>end:return self.send_error(416)
            self.send_response(206)
            self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
            size=end-start+1
        else:self.send_response(200)
        if file:self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(size))
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        if file:
            with obj.open('rb') as f:
                if span:f.seek(start)
                while size:
                    block=f.read(min(1024*256,size))
                    if not block:break
                    try:self.wfile.write(block)
                    except (ConnectionError,OSError):break
                    size-=len(block)
        else:self.wfile.write(obj)
    def do_GET(self):
        if self.headers.get('Host')!=HOST:return self.send_error(403)
        try:
            path=urlsplit(self.path).path.strip('/')
            if path in ('','editor.html','home.js','edit.js','work.css','shelf.js','timeline.js','studio.css'):return self.send(D/(path or 'home.html'))
            if path=='data':return self.send(info())
            if path=='library':return self.send(dict(themes=catalog(),**info()))
            route,uid,*args=path.split('/')
            if route=='shelf':return self.send(dict(items=gallery.public(lookup(uid,True)),presets=presets()))
            if route=='material':return self.send(gallery.file(lookup(uid,True),args[0]))
            b=lookup(uid)
            p=read(b/CONFIG)
            if route=='score':return self.send(resolve(b,p['assets']['music']))
            if route=='portrait':
                role=list(p['state']['prefs'])[int(args[0])]
                image=resolve(b,p['state']['characters'][role]['image'])
                if image.suffix.lower() not in gallery.KINDS['cast'][1]:raise ValueError
                return self.send(image)
            if route=='book':
                return self.send(dict(**info(),project=p,theme=read(b.parent/THEME),presets=presets(),orig=read(b/F[4]/'初始分镜.json'),history=[f.stem[1:] for f in sorted((b/F[15]).glob('v*.json'),reverse=True)]))
            name=args[0]
            if route=='img' and name.isdigit():
                f=p['assets'].get('image'+str(int(name)+1))
                return self.send(resolve(b,f) if f else D/'empty.svg')
            if route=='take':return self.send(take(b,name.removesuffix('.wav')))
            if route=='clip' and name.isdigit() and 0<int(name)<len(p['state']['shots']):
                return self.send(assets(b,p)[int(name)-1])
            if route=='file' and Path(name).stem in p['exports'] and name.endswith(('.mp4','.srt')):return self.send(resolve(b/F[13],name))
        except ConnectionError:return
        except Exception:pass
        self.send_error(404)
    def do_POST(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin')!=ORIGIN:return self.send_error(403)
        path=self.path.strip('/')
        x={}
        try:
            size=int(self.headers['Content-Length'])
            if path.startswith(('upload/','collect/')):
                _,book,slot,ext=path.split('/')
                if not 0<size<=512*1024**2 or not re.fullmatch('[A-Za-z0-9]{2,4}',ext):raise RuntimeError('文件格式错误或超过 512 MB')
                with tempfile.TemporaryDirectory(dir=HOME) as tmp:
                    f=Path(tmp)/('upload.'+ext)
                    with f.open('wb') as out:
                        while size:
                            data=self.rfile.read(min(1024**2,size))
                            if not data:raise ValueError
                            out.write(data)
                            size-=len(data)
                    with LOCK:
                        if path.startswith('collect/'):
                            result=gallery.upload(lookup(book,True),slot,f,unquote(self.headers['X-Title']))
                        else:result=action('upload',dict(book=book,slot=slot),f)
            else:
                if self.headers.get('Content-Type')!='application/json' or not 0<size<16000000:return self.send_error(400)
                x=json.loads(self.rfile.read(size))
                if path=='quit' and getattr(sys,'frozen',False):
                    if movie.LOCK.locked():raise RuntimeError('正在导出，请稍后退出')
                    self.send(dict(ok=True))
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                    return
                if path=='movie':result=runfilm(lookup(x['book']),x)
                elif path=='render':
                    b=lookup(x['book'])
                    role=clean(x['role'])
                    if role not in read(b/CONFIG)['state']['prefs'] or x['engine'] not in ('本机','豆包','MiniMax'):raise RuntimeError('请先选择新音色')
                    result=tts.make(x,b/F[9]/role)
                else:
                    with LOCK:result=action(path,x)
            return self.send(result)
        except http.HTTPError as e:return self.send(dict(error=tts.explain_http(e,x.get('engine',''))))
        except RuntimeError as e:return self.send(dict(error=str(e)))
        except Exception as e:return self.send(dict(error='本地操作失败，请检查输入和素材。'+type(e).__name__))
class LegacyBridge(Handler):
    def do_GET(self):
        if self.headers.get('Host')!='127.0.0.1:8765' or self.path!='/':return self.send_error(404)
        return self.send(D/'migration.html')
    def do_POST(self):self.send_error(403)

def bridge():
    try:server=ThreadingHTTPServer(('127.0.0.1',8765),LegacyBridge)
    except OSError:return
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def stop():
        server.shutdown()
        server.server_close()
    timer=threading.Timer(30,stop)
    timer.daemon=True
    timer.start()

def main():
    try:app=ThreadingHTTPServer(('127.0.0.1',8770),Handler)
    except OSError:
        with http.urlopen(ORIGIN+'/data',timeout=3) as r:
            if json.load(r).get('authVersion')!=4:raise
        if '--open' in sys.argv:webbrowser.open(ORIGIN)
        sys.exit()
    if not HOME.exists() and (D/'recovered.json').is_file():migrate(tts)
    HOME.mkdir(exist_ok=True)
    try:tts.keys.update(vault.load())
    except RuntimeError as exc:print(exc,flush=True)
    if '--open' in sys.argv or getattr(sys,'frozen',False):webbrowser.open(ORIGIN)
    print('绘本工作室 '+ORIGIN,flush=True)
    with app:app.serve_forever()

if __name__=='__main__':main()
