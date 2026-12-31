"""Theme collections and immutable copies for individual books."""
from books import *
import subprocess
import movie

KINDS={'cast':('角色定妆图',{'.png','.jpg','.jpeg','.webp'}),'music':('音乐',{'.wav','.mp3','.m4a'})}

def probe(f,kind):
    stream='a:0' if kind=='music' else 'v:0'
    r=subprocess.run([movie.PROBE,'-v','error','-protocol_whitelist','file','-select_streams',stream,
        '-show_entries','stream=codec_name,width,height:format=duration','-of','json',str(f)],capture_output=True,timeout=12)
    if r.returncode:raise RuntimeError('无法读取素材，请检查格式')
    info=json.loads(r.stdout)
    if not info['streams']:raise RuntimeError('素材类型不匹配')
    if kind=='music':
        duration=float(info['format'].get('duration',0))
        if not 0<duration<=1800:raise RuntimeError('请选择 30 分钟以内的有效音频')
        return round(duration,2)
    if not info['streams'][0].get('width'):raise RuntimeError('图片无效')
    return 0

def index(t):
    return t/'主题公共素材'/'素材档案.json'

def shelf(t):
    f=index(t)
    entries=read(f) if f.exists() else {}
    known={item['path'] for item in entries.values()}
    candidates=[]
    for kind,(directory,extensions) in KINDS.items():
        root=t/'主题公共素材'/directory
        for src in sorted(root.iterdir()):
            if src.is_file() and src.suffix.lower() in extensions:
                candidates.append((kind,src,src.stem.removesuffix('定妆')))
    for b in folders(t,CONFIG):
        p=read(b/CONFIG)
        path=p['assets'].get('music')
        if path and not p['state'].get('musicRef'):
            candidates.append(('music',resolve(b,path),p['title']+' · 配乐'))
    changed=False
    for kind,src,title in candidates:
        path=src.relative_to(t).as_posix()
        if path in known or not src.is_file() or not src.resolve().is_relative_to(t):continue
        try:duration=probe(src,kind)
        except (RuntimeError,ValueError,subprocess.TimeoutExpired):continue
        uid=uuid.uuid4().hex
        entries[uid]=dict(id=uid,kind=kind,path=path,name=title,notes='',duration=duration)
        changed=True
    if changed:save(f,entries)
    return entries

def public(t):
    with LOCK:
        entries=shelf(t)
        return [{k:v for k,v in item.items() if k!='path'} for item in entries.values() if resolve(t,item['path']).is_file()]

def upload(t,kind,src,name):
    directory,extensions=KINDS[kind]
    if src.suffix.lower() not in extensions:raise RuntimeError('请选择支持的素材格式')
    title=clean(name)
    duration=probe(src,kind)
    entries=shelf(t)
    uid=uuid.uuid4().hex
    target=t/'主题公共素材'/directory/(title+'-'+uid[:8]+src.suffix.lower())
    shutil.copy2(src,target)
    entries[uid]=dict(id=uid,kind=kind,path=target.relative_to(t).as_posix(),name=title,notes='',duration=duration)
    save(index(t),entries)
    return dict(id=uid)

def file(t,uid):
    item=read(index(t))[uid]
    src=resolve(t,item['path'])
    if src.suffix.lower() not in KINDS[item['kind']][1]:raise ValueError
    return src

def change(x,checkprefs):
    t=lookup(x['theme'],True)
    entries=shelf(t)
    item=entries[x['id']]
    if x['op']=='edit':
        item['name']=clean(x['name'])
        item['notes']=x['notes'].strip()[:3000]
        if item['kind']=='cast':
            v=x.get('voice')
            item['voice']=checkprefs({'角色':v})['角色'] if v and v.get('engine')!='原版' else None
        item['favorite']=bool(x.get('favorite'))
        save(index(t),entries)
        return dict(ok=True)
    if x['op']=='archive':
        item['archived']=not item.get('archived')
        save(index(t),entries)
        return dict(ok=True)
    if x['op']!='apply':raise ValueError
    b=lookup(x['book'])
    p=read(b/CONFIG)
    if x['rev']!=p['rev']:raise RuntimeError('请刷新后重试，避免覆盖其他窗口的修改')
    state=p['state']
    src=file(t,item['id'])
    snapshot={k:v for k,v in item.items() if k not in ('path','archived','favorite')}
    if item['kind']=='music':
        attach(b,p,'music',src)
        state['musicRef']=snapshot
        if state['music']==0:state['music']=100
    else:
        role=clean(x['role'])
        if role not in state['prefs']:raise RuntimeError('请先选择本书角色')
        dst=b/F[2]/(role+'-'+uuid.uuid4().hex[:10]+src.suffix)
        shutil.copy2(src,dst)
        snapshot['image']=dst.relative_to(b).as_posix()
        state.setdefault('characters',{})[role]=snapshot
        if item.get('voice') and x.get('useVoice'):state['prefs'][role]=item['voice']
    commit(b,p)
    return dict(rev=p['rev'],assets=p['assets'],state=state)

def move(b,p,x):
    if x['rev']!=p['rev']:raise RuntimeError('版本已更新，请先刷新')
    s=p['state']
    order=list(range(1,len(s['shots'])))
    src,dst=x['src'],x['dst']
    if src not in order or dst not in order:raise ValueError
    order.insert(dst-1,order.pop(src-1))
    mapping={prev:n for n,prev in enumerate(order,1)}
    for t in s['takes']:
        t['i']=mapping.get(t['i'],t['i'])
    for n,shot in enumerate(s['shots'][1:],1):shot.setdefault('source',n)
    s['shots']=[s['shots'][k] for k in [0,*order]]
    old=p['assets']
    new={k:v for k,v in old.items() if not re.fullmatch(r'(image|video)\d+',k)}
    for prev,n in mapping.items():
        for kind in ('image','video'):
            if kind+str(prev) in old:new[kind+str(n)]=old[kind+str(prev)]
    p['assets']=new
    commit(b,p)
    return dict(rev=p['rev'],assets=new,state=s)
