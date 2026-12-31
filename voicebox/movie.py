"""Local video compositor. No credentials or network access needed."""
import sys, os, json, re, math, tempfile, time, wave, threading, uuid, shutil, subprocess as sp
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
D=Path(__file__).resolve().parent
R=D.parent
from platform_support import MAC, WINDOWS, media_tool
if WINDOWS and not getattr(sys,"frozen",False):sys.path.insert(0,str(R/'mix/lib'))
import numpy as np
FF=media_tool('ffmpeg')
PROBE=media_tool('ffprobe')
OUT=R/'绘本导出'
SR=48000
ORIGIN='http://127.0.0.1:8765'
LOCK=threading.Lock()
def run(*args,cwd=None):
    r=sp.run([FF,'-nostdin','-v','error','-y',*map(str,args)],stdout=sp.PIPE,stderr=sp.PIPE,cwd=cwd,timeout=600)
    if r.returncode:raise RuntimeError('音视频处理失败 '+r.stderr.decode('utf8','replace')[-350:])
    return r.stdout
def floats(src,fx='anull',music=False):
    args=['-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0'] if isinstance(src,np.ndarray) else ['-i',str(src)]
    b=sp.check_output([FF,'-v','error',*args,'-af',fx,'-ar',str(SR),'-ac','2' if music else '1','-f','f32le','pipe:1'],input=src.tobytes() if isinstance(src,np.ndarray) else None,timeout=75)
    return np.frombuffer(b,'<f4').copy()
def take(uid):
    if not re.fullmatch('[a-f0-9]{32}',uid):raise RuntimeError('无效录音编号')
    return D/'takes'/(uid+'.wav')
def sources():
    files=sorted((R/'成片分镜').glob('*.mp4'))
    if [p.name[:3] for p in files]!=[f'{k:02}-' for k in range(1,17)]:raise RuntimeError('请检查成片分镜目录的 01 至 16 号视频')
    music=R/'mix/music-107s-5faa034cea56.wav'
    if not music.exists() or not (R/'mix/story.ass').exists():raise RuntimeError('缺少原配乐或字幕模板')
    if not Path(FF).is_file() or not Path(PROBE).is_file():raise RuntimeError('找不到 FFmpeg 或 FFprobe')
    return files,music
def speech(uid,find=take):
    x=floats(find(uid),'highpass=f=65')
    idx=np.flatnonzero(abs(x)>.003)
    if not len(idx):raise RuntimeError('录音无有效人声，请重新生成')
    x=x[max(0,idx[0]-2400):idx[-1]+4800]
    active=x[abs(x)>.008]
    if not len(active):raise RuntimeError('音量过低，请检查录音')
    x*=min(.82/max(abs(x)),.122/np.sqrt(np.mean(active**2)))
    return x
def stamp(t,srt=False):
    a=round(t*100)
    return (f'00:{a//6000:02}:{a//100%60:02},{a%100:02}0' if srt else f'0:{a//6000:02}:{a//100%60:02}.{a%100:02}')
def captions(x,t,text):
    text=re.sub(r'\s+',' ',text).strip().translate(str.maketrans({'{':'｛','}':'｝',chr(92):'＼'}))
    parts=[]
    while len(text)>17:
        k=max([i+1 for i,c in enumerate(text[:16]) if i>=5 and c in '，。！？、…；'] or [15])
        parts.append(text[:k]);text=text[k:]
    parts.append(text)
    dur=len(x)/SR
    env=np.mean(abs(np.pad(x,(0,480-len(x)%480))).reshape(-1,480),axis=1)
    total=sum(map(len,parts));start=0;cnt=0
    for i,p in enumerate(parts):
        cnt+=len(p)
        end=dur
        if i+1<len(parts):
            center=dur*cnt/total
            window=min(.42,dur/len(parts)*.23)
            a,b=int(max(center-window,start+.3)*100),int((center+window)*100)
            end=(a+np.argmin(env[a:b]+.002*abs(np.arange(a,b)/100-center)))/100 if b>a else center
        yield t+start,t+end,p
        start=end
def compose(j,shots,*,project=None):
    if project:
        files,music,OUT,find,title=project
    else:
        files,music=sources()
        OUT,find,title=globals()['OUT'],take,'谁把月亮踩碎了？'
    nshots=len(shots)
    if len(j['scenes'])!=nshots:raise RuntimeError('台本不完整，请刷新页面')
    OUT.mkdir(exist_ok=True)
    name=time.strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:5]
    head=(D/'template.ass').read_text(encoding='utf-8-sig').split('Dialogue:')[:2]
    if MAC:head=[part.replace('Microsoft YaHei','PingFang SC').replace(r'\fnKaiTi',r'\fnPingFang SC') for part in head]
    ass='Dialogue:'.join(head).replace('谁把月亮踩碎了？',title.replace('{','｛').replace('}','｝').replace(chr(92),'＼'));srt='';count=0;track=[];frames=[];extensions=[]
    for i,(scene,shot) in enumerate(zip(j['scenes'],shots),1):
        if len(scene)!=len(shot['lines']):raise RuntimeError(f'第 {i} 镜台词数量不符')
        duration=shot['duration'];cursor=.08;voices=[]
        for l,slot in zip(scene,shot['lines']):
            if not l['text'].strip() or l['role']!=slot['role']:raise RuntimeError(f'第 {i} 镜角色或文案不符')
            try:x=speech(l['id'],find)
            except Exception as e:raise RuntimeError(f'第 {i} 镜录音读取失败，检查录音后重试') from e
            voices.append(x)
        available=duration-.16-.12*(len(voices)-1)
        ratio=min(1.20,max(1,sum(map(len,voices))/SR/available))
        if ratio>1:voices=[floats(x,f'atempo={ratio:.6f}') for x in voices]
        lengths=[len(x)/SR for x in voices]
        for k,(l,x,slot) in enumerate(zip(scene,voices,shot['lines'])):
            last=duration-.08-sum(lengths[k:])-.12*(len(scene)-k-1)
            # Keep user-placed cues. If a voice overruns the cut, extend the shot.
            requested=slot['start'] if slot.get('manualCue') else min(slot['start'],last)
            pos=max(cursor,requested);cursor=pos+lengths[k]+.12
            t=sum(frames)/24+pos
            track.append((round(SR*t),x))
            col={'米粒':'97E4FF','鹿婆婆':'E8FFD5','旁白':'EDF9FF'}.get(slot['role'],'97E4FF')
            for a,b,txt in captions(x,t,l['text']):
                count+=1
                ass+=f'Dialogue: 0,{stamp(a)},{stamp(b)},Story,,0,0,0,,{{\\fad(50,65)\\c&H{col}&}}{txt}\n'
                srt+=f'{count}\n{stamp(a,True)} --> {stamp(b,True)}\n{txt}\n\n'
        # Round the speech boundary to a sample before rounding up to frames.
        frames.append(max(round(duration*24),math.ceil(round((cursor-.04)*SR)/(SR//24))))
        if frames[-1]>duration*24:extensions.append(i)
    duration=sum(frames)/24
    samples=sum(frames)*(SR//24)
    voice=np.zeros(samples,dtype='f')
    for offset,x in track:voice[offset:offset+len(x)]=x
    bg=floats(music,music=True).reshape(-1,2) if music else np.zeros((samples,2),dtype="f")
    # Stretch the score without pitch change only for longer exports.
    if not len(bg):raise RuntimeError("配乐文件为空")
    if samples>len(bg)*1.3:
        bg=np.tile(bg,(math.ceil(samples/len(bg)),1))
    if samples>len(bg):
        fx=[];rate=len(bg)/samples
        while rate<.5:fx.append('atempo=0.5');rate*=2
        bg=floats(music,','.join(fx+[f'atempo={rate:.9f}']),True).reshape(-1,2)
    bg=np.pad(bg,((0,max(0,samples-len(bg))),(0,0)))[:samples]
    env=np.maximum.reduceat(abs(voice),np.arange(0,samples,2400))
    duck=np.convolve(np.clip(env*12,0,1),np.ones(13)/13,'same')
    bg*=((.40-.21*np.interp(np.arange(samples),np.arange(len(env))*2400,duck))*float(j.get('music',1)))[:,None]
    bg[-SR:]*=np.linspace(1,0,SR)[:,None]
    bg+=voice[:,None]
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        w=Path(temp)
        (w/'story.ass').write_text(ass,encoding='utf-8-sig')
        (w/'story.srt').write_text(srt,encoding='utf-8-sig')
        with wave.open(str(w/'mix.wav'),'wb') as f:
            f.setparams((2,2,SR,0,'NONE',''));f.writeframes((np.clip(bg,-.99,.99)*32767).astype('<i2').tobytes())
        args=[];filters=[]
        for k,(file,n) in enumerate(zip(files,frames)):
            args+=['-threads','2','-i',file]
            filters.append(f'[{k}:v]fps=24,scale=1536:864:force_original_aspect_ratio=decrease,pad=1536:864:(ow-iw)/2:(oh-ih)/2,format=yuv420p,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={n},trim=end_frame={n},setsar=1[v{k}]')
        filters.append(''.join(f'[v{k}]' for k in range(nshots))+f'concat=n={nshots}:v=1:a=0,settb=1/24,setpts=N,ass=story.ass,fade=in:d=0.4,fade=out:st={duration-.55}:d=0.55,scale=1920:1080:flags=lanczos[v]')
        # loudnorm can flush a partial 100 ms block. Align after resampling.
        audio_fx=(f'loudnorm=I=-17:TP=-1.8:LRA=9,aresample={SR}:ochl=stereo,aformat=channel_layouts=stereo,'
                  f'apad=whole_len={samples},atrim=end_sample={samples},asetpts=N/SR/TB')
        run(*args,'-i','mix.wav','-filter_complex_threads',3,'-filter_complex',';'.join(filters),'-map','[v]','-map',f'{nshots}:a','-af',audio_fx,'-ar',SR,'-c:a','aac','-b:a','192k','-r','24','-c:v','libx264','-threads',6,'-preset','veryfast','-crf',17,'-pix_fmt','yuv420p','-movflags','+faststart','story.mp4',cwd=w)
        meta=json.loads(sp.check_output([PROBE,'-v','error','-show_streams','-of','json',str(w/'story.mp4')]))['streams']
        if (meta[0]['width'],meta[0]['height'],int(meta[0]['nb_frames']))!=(1920,1080,sum(frames)):
            raise RuntimeError(f"画面校验失败，预期 1920×1080 共 {sum(frames)} 帧，实际 {meta[0]['width']}×{meta[0]['height']} 共 {meta[0]['nb_frames']} 帧")
        if abs(float(meta[1]['duration'])-duration)>.05:
            raise RuntimeError(f"音轨时长校验失败，预期 {duration:.3f} 秒，实际 {float(meta[1]['duration']):.3f} 秒")
        for ext in ('srt','mp4'):(w/('story.'+ext)).replace(OUT/(name+'.'+ext))
    return dict(name=name,duration=round(duration,2),extended=extensions)
class MovieHandler(BaseHTTPRequestHandler):
    def allowed(self):
        return self.headers.get('Host')=='127.0.0.1:8766' and self.headers.get('Origin')==ORIGIN
    def headers_out(self):
        self.send_header('Access-Control-Allow-Origin',ORIGIN)
        self.send_header('Cache-Control','no-store')
    def do_OPTIONS(self):
        if not self.allowed():return self.send_error(403)
        self.send_response(204);self.headers_out()
        self.send_header('Access-Control-Allow-Methods','POST')
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.end_headers()
    def do_GET(self):
        if self.headers.get('Host')!='127.0.0.1:8766' or not re.fullmatch(r'/[0-9]{8}-[0-9]{6}-[a-f0-9]{5}\.(mp4|srt)',self.path):return self.send_error(404)
        path=OUT/self.path[1:]
        if not path.is_file():return self.send_error(404)
        self.send_response(200);self.headers_out()
        self.send_header('Content-Type','video/mp4' if path.suffix=='.mp4' else 'application/x-subrip')
        self.send_header('Content-Disposition','attachment; filename="story-'+path.name+'"')
        self.send_header('Content-Length',str(path.stat().st_size));self.end_headers()
        with path.open('rb') as f:shutil.copyfileobj(f,self.wfile)
    def do_POST(self):
        if not self.allowed() or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<180000:return self.send_error(413)
            j=json.loads(self.rfile.read(size))
            if self.path=='/plan':
                sources()
                result={'ids':[i for i in j['ids'] if take(i).is_file()]}
            elif self.path=='/movie':
                if not LOCK.acquire(False):raise RuntimeError('已有成片正在导出')
                try:result=compose(j,self.server.shots)
                finally:LOCK.release()
            else:return self.send_error(404)
        except RuntimeError as e:result={'error':str(e)}
        except Exception as e:result={'error':'合成失败，请检查素材与本机磁盘空间。'+type(e).__name__}
        raw=json.dumps(result).encode()
        self.send_response(200);self.headers_out();self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
def serve(shots):
    http=ThreadingHTTPServer(('127.0.0.1',8766),MovieHandler)
    http.shots=shots
    http.serve_forever()
if __name__=='__main__':
    import server
    serve(server.shots)
