"""Project storage. Manifest paths are relative to the book root."""
import json, re, os, uuid, shutil, time, threading, wave, sqlite3, math
from pathlib import Path
from copy import deepcopy
D=Path(__file__).resolve().parent
ROOT=D.parent
HOME=Path(os.getenv("BOOK_HOME", ROOT/"绘本作品库")).resolve()
F=['']+[f'{i:02}-{name}' for i,name in enumerate('故事文案 角色定妆 场景设计 分镜脚本 生图提示词 分镜图片 视频提示词 分镜视频 角色配音 背景音乐 字幕文件 剪辑工程 最终成片 发布素材 历史版本'.split(),1)]
LOCK=threading.RLock()
CONFIG='项目配置.json'
THEME='主题配置.json'
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def save(f,obj):
    tmp=f.with_name('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(f)
def clean(s):
    s=s.strip()
    if not s or len(s)>54 or re.search(r'[<>:"/\\|?*\x00-\x1f]|[. ]$',s) or re.fullmatch(r'(?i:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?',s) or s in ('__proto__','constructor','prototype','toString','valueOf'):
        raise RuntimeError('名称请使用 1～54 个字符，避开路径符号和系统保留名')
    return s
def folders(root,kind):
    return [f.parent for f in sorted(root.glob('*/'+kind)) if f.resolve().is_relative_to(HOME)]
def lookup(uid,theme=False):
    for t in folders(HOME,THEME):
        if theme:
            if read(t/THEME)['id']==uid:return t
        else:
            for b in folders(t,CONFIG):
                if read(b/CONFIG)['id']==uid:return b
    raise RuntimeError('作品或主题不存在')
def newdir(root,title,width):
    title=clean(title)
    if any(p.name.partition('-')[2].casefold()==title.casefold() for p in root.iterdir()):raise RuntimeError('已有同名目录，请换一个名称')
    n=max([int(p.name.split('-')[0]) for p in root.iterdir() if re.match(r'^\d+-',p.name)]+[0])+1
    p=root/f'{n:0{width}}-{title}'
    p.mkdir()
    return p
def theme(name,style=''):
    HOME.mkdir(exist_ok=True,parents=True)
    t=newdir(HOME,name,2)
    for k in ['角色定妆图','场景参考图','画风参考图','角色音色','音乐']:
        (t/'主题公共素材'/k).mkdir(parents=True)
    save(t/THEME,dict(id=uuid.uuid4().hex,title=clean(name),style=style,prefs={},music=100))
    return t
def validate(shots):
    if not 1<=len(shots)<=80:raise RuntimeError('每本绘本支持 1～80 镜')
    for s in shots:
        d=float(s['duration'])
        if not 1<=d<=120 or not s['lines']:raise RuntimeError('每镜请填 1～120 秒及至少一句台词')
        s['duration']=round(d*24)/24
        for n,l in enumerate(s['lines']):
            l['role']=clean(l['role'])
            if not 1<=len(l['text'].strip())<=600:raise RuntimeError('每句台词需 1～600 字')
            l.setdefault('start',round(n*d/len(s['lines']),3))
            l.setdefault('end',round((n+1)*d/len(s['lines']),3))
            if not 0<=l['start']<l['end']<=s['duration']+.03:raise RuntimeError('请检查台词时间')
        if s['duration']<len(s['lines'])*.18:raise RuntimeError('分镜太短，请延长时长')
from platform_support import LOCAL_VOICES
def default():return dict(engine='本机',voice=next(iter(LOCAL_VOICES),'未安装音色'),speed=95,pitch=0)
def create(t,name,shots):
    validate(shots)
    cfg=read(t/THEME)
    b=newdir(t,name,3)
    for k in F[1:]:(b/k).mkdir()
    for k in ('角色定妆图','场景参考图','画风参考图'):
        shutil.copytree(t/'主题公共素材'/k,b/F[2 if k=='角色定妆图' else 3]/k)
    roles=dict.fromkeys(l['role'] for s in shots for l in s['lines'])
    for r in roles:(b/F[9]/r).mkdir(exist_ok=True)
    demo=dict(name='自由试听',duration=20,lines=[dict(role=r,start=0,end=20,text=''.join(l['text'] for s in shots for l in s['lines'] if l['role']==r)[:65]) for r in roles])
    state=dict(shots=[demo,*shots],prefs={r:cfg['prefs'].get(r,default()) for r in roles},takes=[],stars=[],music=cfg['music'])
    p=dict(id=uuid.uuid4().hex,title=clean(name),style=cfg['style'],rev=0,state=state,assets={},created=time.time(),exports=[])
    save(b/F[4]/'初始分镜.json',shots)
    for tag,i in [('imagePrompt',5),('videoPrompt',7)]:
        (b/F[i]/'提示词.md').write_text('\n\n'.join(f"## {n:02} {s['name']}\n\n"+s.get(tag,'') for n,s in enumerate(shots,1)),encoding='utf8')
    commit(b,p)
    return b
def commit(b,p):
    f=b/CONFIG
    if f.exists():
        old=read(f)
        if old['rev']!=p['rev']:raise RuntimeError('项目已在另一窗口更新，请先备份当前方案再刷新')
        save(b/F[15]/f"v{old['rev']:06}.json",old)
    p['rev']+=1
    p['updated']=time.time()
    save(f,p)
    (b/F[1]/'当前台本.txt').write_text('\n\n'.join(f"{n:02} {s['name']}\n"+'\n'.join(l['role']+'：'+l['text'] for l in s['lines']) for n,s in enumerate(p['state']['shots'][1:],1)),encoding='utf8')
def resolve(b,path):
    f=(b/path).resolve()
    if not f.is_relative_to(b.resolve()):raise RuntimeError('素材必须在项目内')
    return f
def take(b,uid):
    if not re.fullmatch('[a-f0-9]{32}',uid):raise RuntimeError('录音编号无效')
    return next((b/F[9]).glob('*/'+uid+'.wav'),b/F[9]/(uid+'.wav'))
def assets(b,p):
    return [resolve(b,p['assets'].get(f'video{i}','missing')) for i in range(1,len(p['state']['shots']))]
def attach(b,p,key,f):
    match=re.fullmatch(r'(image|video)([1-9]\d*)',key)
    if key=='music':i=10
    elif match and int(match[2])<len(p['state']['shots']):i=6 if match[1]=='image' else 8
    else:raise RuntimeError('素材位置无效')
    ext=f.suffix.lower()
    if ext not in {6:['.png','.jpg','.jpeg','.webp'],8:['.mp4'],10:['.wav','.mp3','.m4a']}[i]:raise RuntimeError('素材格式不支持')
    target=b/F[i]/(('%02d'%int(match[2]) if match else '配乐')+'-'+uuid.uuid4().hex[:10]+ext)
    shutil.copy2(f,target)
    p['assets'][key]=target.relative_to(b).as_posix()
def catalog():
    res=[]
    for t in folders(HOME,THEME):
        c=read(t/THEME)
        c['books']=[]
        for b in folders(t,CONFIG):
            p=read(b/CONFIG)
            shots=p['state']['shots'][1:]
            c['books'].append(dict(id=p['id'],title=p['title'],count=len(shots),duration=round(sum(s['duration'] for s in shots),2),videos=sum(f.is_file() for f in assets(b,p)),takes=len(p['state']['takes']),exports=len(p['exports']),updated=p['updated']))
        res.append(c)
    return res
def migrate(legacy):
    if HOME.exists() and folders(HOME,THEME):return
    t=theme('小兔米粒系列','Frame Atlas 216 · 逆光绘本奇幻风')
    for f in ROOT.glob('*定妆.png'):shutil.copy2(f,t/'主题公共素材/角色定妆图')
    pics=sorted((ROOT/'分镜1080p').glob('*.png'))
    shutil.copy2(pics[7],t/'主题公共素材/画风参考图')
    story=ROOT/'谁把月亮踩碎了.md'
    md=story.read_text(encoding='utf-8-sig')
    shots=deepcopy(legacy.shots)
    for key,label in [('imagePrompt','生图提示词'),('videoPrompt','视频提示词')]:
        for s,text in zip(shots,re.findall(r'\*\*'+label+r'\*\*\s*([^\n]+)',md)):s[key]=text
    b=create(t,'谁把月亮踩碎了？',shots)
    p=read(b/CONFIG)
    shutil.copy2(story,b/F[1])
    shutil.copy2(pics[0],b/'项目封面.png')
    for i,f in enumerate(pics,1):attach(b,p,'image'+str(i),f)
    for i,f in enumerate(sorted((ROOT/'成片分镜').glob('*.mp4')),1):attach(b,p,'video'+str(i),f)
    attach(b,p,'music',ROOT/'mix/music-107s-5faa034cea56.wav')
    for folder,k in [('绘本分镜',6),('分镜视频',8)]:shutil.copytree(ROOT/folder,b/F[k]/'原始素材')
    for f in ROOT.glob('*.srt'):shutil.copy2(f,b/F[11])
    for f in ROOT.glob('*.mp4'):shutil.copy2(f,b/F[13])
    for f in (ROOT/'绘本导出').glob('*.*'):
        if f.suffix in ['.mp4','.srt']:
            shutil.copy2(f,b/F[13])
            if f.suffix=='.mp4':p['exports'].append(f.stem)
    if p['exports']:p['state']['lastMovie']=dict(name=p['exports'][-1])
    for scene in read(D/'recovered.json')['scenes']:
        for l in scene:
            f=legacy.T/(l['id']+'.wav')
            shutil.copy2(f,b/F[9]/l['role'])
    (b/F[9]/'其他试听').mkdir()
    for f in legacy.T.glob('*.wav'):
        if not take(b,f.stem).exists():shutil.copy2(f,b/F[9]/'其他试听')
    for f in ROOT.glob('妈妈讲故事*'):shutil.copy2(f,b/F[9]/'其他试听')
    p['legacy']=True
    for i,scene in enumerate(read(D/'recovered.json')['scenes'],1):
        for j,l in enumerate(scene):
            with wave.open(str(take(b,l['id']))) as w:seconds=round(w.getnframes()/w.getframerate(),2)
            p['state']['takes'].append(dict(**l,i=i,j=j,voice='原版录音',engine='原版',seconds=seconds,speed=1,pitch=0,limit=l['end']-l['start']))
            p['state']['prefs'][l['role']]=dict(engine='原版',voice='原版录音',speed=100,pitch=0)
    shutil.copy2(D/'recovered.json',b/F[12])
    commit(b,p)
