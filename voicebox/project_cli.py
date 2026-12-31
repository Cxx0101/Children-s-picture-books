"""Local project helper used by the picturebook-studio skill."""
import argparse, json, urllib.request as web, uuid, shutil
from books import *
URL='http://127.0.0.1:8770'
def post(path,data):
    req=web.Request(URL+'/'+path,json.dumps(data).encode(),{'Origin':URL,'Content-Type':'application/json'})
    result=json.load(web.urlopen(req,timeout=900))
    if result.get('error'):raise SystemExit(result['error'])
    return result
def main():
    a=argparse.ArgumentParser()
    commands=a.add_subparsers(dest='action',required=True)
    commands.add_parser('list')
    t=commands.add_parser('theme')
    t.add_argument('title');t.add_argument('--style',default='')
    n=commands.add_parser('create')
    n.add_argument('theme');n.add_argument('file',type=Path)
    for name in ['status','attach','export','backup']:
        sub=commands.add_parser(name)
        sub.add_argument('book')
        if name=='attach':
            sub.add_argument('slot');sub.add_argument('file',type=Path)
        if name=='backup':sub.add_argument('destination',type=Path)
    x=a.parse_args()
    if x.action=='list':return catalog()
    if x.action=='theme':return post('theme',vars(x))
    if x.action=='create':
        src=read(x.file)
        return post('create',dict(theme=x.theme,title=src['title'],shots=src['shots']))
    b=lookup(x.book)
    p=read(b/CONFIG)
    if x.action=='backup':
        target=x.destination.resolve()
        if target.is_relative_to(HOME) or target.with_suffix('.zip').exists() or Path(str(target)+'.zip').exists():raise SystemExit('请选择作品库外未使用的备份名，不带扩展名')
        return shutil.make_archive(str(target),'zip',b.parent,b.name)
    if x.action=='status':
        return dict(path=str(b),revision=p['rev'],url=URL+'/editor.html?book='+x.book,
                    shots=len(p['state']['shots'])-1,missingVideos=[i for i,f in enumerate(assets(b,p),1) if not f.exists()],
                    missingImages=[i for i in range(1,len(p['state']['shots'])) if not resolve(b,p['assets'].get('image'+str(i),'missing')).exists()],
                    takes=len(p['state']['takes']),exports=p['exports'])
    if x.action=='attach':
        if not re.fullmatch('(image|video)[1-9][0-9]*|music',x.slot):raise SystemExit('素材位置应为 image1、video1 或 music')
        with x.file.open('rb') as src:
            req=web.Request(URL+f'/upload/{x.book}/{x.slot}/{x.file.suffix[1:]}',src,
              {'Origin':URL,'Content-Length':str(x.file.stat().st_size),'Content-Type':'application/octet-stream'})
            r=json.load(web.urlopen(req,timeout=300))
            if r.get('error'):raise SystemExit(r['error'])
            return r
    if x.action=='export':
        s=p['state']
        scenes=[]
        for i,shot in enumerate(s['shots'][1:],1):
            scene=[]
            for j,l in enumerate(shot['lines']):
                v=s['prefs'][l['role']]
                voice=v['id'] if v['voice']=='自定义 ID' else v['voice']
                expected=dict(i=i,j=j,text=l['text'],role=l['role'],voice=voice,engine=v['engine'],speed=v['speed']/100,pitch=v['pitch'])
                found=next((t for t in s['takes'] if all(t.get(k)==z for k,z in expected.items()) and (v.get('resource','auto')=='auto' or v['resource']==t.get('resource')) and take(b,t['id']).is_file()),None)
                if not found:raise SystemExit(f"第 {i} 镜第 {j+1} 句需在工作室确认配音")
                scene.append(dict(id=found['id'],text=l['text'],role=l['role']))
            scenes.append(scene)
        return post('movie',dict(book=x.book,scenes=scenes,rev=p['rev'],music=s['music']/100))
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))
