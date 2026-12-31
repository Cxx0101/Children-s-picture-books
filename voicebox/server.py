import json,re,os,uuid,sys,shutil,subprocess as sp,base64,wave,webbrowser,threading,tempfile,urllib.request as u
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
D=Path(__file__).resolve().parent
R=D.parent
T=D/'takes'
host='127.0.0.1:8765'
from platform_support import MAC, LOCAL_VOICES, media_tool
pw=shutil.which('powershell.exe') or str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe')
ff=media_tool('ffmpeg')
local=list(LOCAL_VOICES.values())
images=[];shots=[]
if (R/"谁把月亮踩碎了.srt").exists() and (R/"分镜1080p").exists():
 images=sorted((R/'分镜1080p').glob('*.png'))
 def seconds(t):
  h,m,s=re.split(':',t.replace(',','.'));return int(h)*3600+60*int(m)+float(s)
 cuts=[0,7,14,19,25,31,38,44,52,59,65,72,80,86,93,99,107]
 shots=[dict(name=p.stem[3:],lines=[],duration=b-a) for p,a,b in zip(images,cuts,cuts[1:])]
 for row in (R/'谁把月亮踩碎了.srt').read_text(encoding='utf-8-sig').strip().split('\n\n'):
  i,t,x=row.splitlines();a,b=map(seconds,t.split(' --> '));k=max(j for j,c in enumerate(cuts) if c<=a)
  role='米粒' if int(i) in [10,16,18,25,34,36,37,39] else '鹿婆婆' if int(i) in [20,21,26,27] else '旁白'
  if int(i)==24:role='旁白'
  if int(i)==25:role='米粒'
  ls=shots[k]['lines']
  if ls and ls[-1]['role']==role:ls[-1]['text']+=x;ls[-1]['end']=round(b-cuts[k],2)
  else:ls.append(dict(role=role,text=x,start=round(a-cuts[k],2),end=round(b-cuts[k],2)))
keys={'豆包':os.getenv('DOUBAO_API_KEY',''),'MiniMax':os.getenv('MINIMAX_API_KEY','')}
def configure(j):
 engine=j['engine']
 raw=j['value'].strip()
 if not raw:
  if not j.get('clear'):raise RuntimeError('请输入凭证')
  keys[engine]=''
  return
 raw=re.sub(r'^(?:x-api-key:\s*|authorization:\s*bearer\s+|bearer\s+)','',raw,flags=re.I).strip()
 if len(raw)>1 and raw[0]==raw[-1] and raw[0] in (chr(34),chr(39),chr(96)):raw=raw[1:-1].strip()
 if not raw or raw.startswith(('http://','https://','<','{')):raise RuntimeError('请只填写密钥值')
 if engine=='豆包' and j.get('mode')!='legacy' and (re.search(r'[*•]{3,}',raw) or re.fullmatch(r'api-key-\d{10,}|\d+',raw,re.I)):raise RuntimeError('请复制 API Key 列的完整密钥，不要复制名称、星号或 APP ID')
 if not re.fullmatch(r'[!-~]{1,4096}',raw):raise RuntimeError('请仅粘贴密钥，不要包含空格或换行')
 if engine=='豆包' and j.get('mode')=='legacy':
  app=j.get('app','').strip()
  if not re.fullmatch('[0-9]{1,32}',app):raise RuntimeError('旧版需要数字 APP ID 和对应的 Access Token')
  keys[engine]=(app,raw)
 else:keys[engine]=raw
def auth(key):
 if isinstance(key,tuple):return {'X-Api-App-Id':key[0],'X-Api-Access-Key':key[1]}
 return {'X-Api-Key':key}
resources=('doubao-seed-tts-3.0','seed-tts-2.0','seed-tts-1.0','seed-icl-2.0','seed-icl-1.0')
def select_resource(v,choice='auto'):
 if not re.fullmatch(r'[A-Za-z0-9_.-]+',v):raise RuntimeError('请输入完整英文音色 ID，不要包含引号、空格或反斜杠。')
 if v in ('.','..'):raise RuntimeError('无效音色 ID')
 if v.lower().endswith('_v3_uranus_bigtts'):
  if choice not in ('auto','doubao-seed-tts-3.0'):raise RuntimeError('该 ID 属于豆包 3.0，请选择自动识别或公共音色 3.0')
  return 'doubao-seed-tts-3.0'
 if choice=='auto':
  if v.startswith('S_'):return 'seed-icl-2.0'
  if '_mars_' in v.lower() or '_moon_' in v.lower():return 'seed-tts-1.0'
  return 'seed-tts-2.0'
 if choice not in resources:raise RuntimeError('不支持的资源类型')
 return choice
class Reply(str):pass
def post(url,h,data):
 req=u.Request(url,json.dumps(data).encode(),headers={'Content-Type':'application/json',**h})
 with u.build_opener(NoRedirect).open(req,timeout=75) as r:
  reply=Reply(r.read().decode())
  reply.logid=r.headers.get('X-Tt-Logid','')
  return reply
class NoRedirect(u.HTTPRedirectHandler):
 def redirect_request(self,*a):return None
def make(j,output=None):
 engine=j['engine'];credential=keys.get(engine);v=j['voice'].strip();x=j['text'].strip()
 speed=float(j['speed']);pitch=int(j['pitch'])
 if not(0<len(x)<=600 and 0.65<=speed<=1.4 and -5<=pitch<=5 and 0<len(v)<120):raise ValueError
 uid=uuid.uuid4().hex
 with tempfile.TemporaryDirectory(dir=output or T) as folder:
  w=Path(folder);src=w/'raw.wav'
  if engine=='本机':
   if v not in local:raise RuntimeError('此电脑没有该音色，请重新选择本机音色')
   (w/'input.txt').write_text(x,encoding='utf8')
   if MAC:
    src=w/'raw.aiff'
    try:sp.run(['/usr/bin/say','-v',v,'-f',str(w/'input.txt'),'-o',str(src)],check=True,timeout=90)
    except (OSError,sp.SubprocessError):raise RuntimeError('Mac 朗读失败，请在系统设置中下载所选音色')
   else:sp.run([pw,'-NoProfile','-NonInteractive','-File',str(D/'local.ps1'),str(w/'input.txt'),v,str(src)],check=True,timeout=90)
  else:
   if not credential:raise RuntimeError('请先配置这个平台的 API Key')
   if engine=='豆包':
    resource=select_resource(v,j.get('resource','auto'))
    if resource=='doubao-seed-tts-3.0':
     if isinstance(credential,tuple):raise RuntimeError('豆包 3.0 需要新版 API Key')
     url='https://voice.cn-beijing.volces.com/api/v3/text-to-speech/'+v+'/streaming'
     opt={'speed':speed,'pitch':pitch}
     if v=='multi_female_xiaoxue_v3_uranus_bigtts':opt['instructions']=['温柔自然，像妈妈给孩子讲睡前故事，语句连贯']
     res=post(url,{'X-Api-Key':credential,'X-Request-Id':uid},{'model_id':resource,'text':x,'voice_settings':opt,'output_format':{'format':'mp3','sample_rate':24000,'bit_rate':160000},'enable_subtitle':False})
     chunks=[];finished=False
     for line in res.splitlines():
      if not line.strip():continue
      event=json.loads(line)
      if event.get('event')=='audio':chunks.append(base64.b64decode(event['audio'],validate=True))
      elif event.get('event')=='error' or event.get('error'):
       err=event.get('error') or event
       if not isinstance(err,dict):err=event
       msg=str(err.get('message','请核对 3.0 开通状态及音色权限')).replace(credential,'***').replace(x,'…')[:180]
       raise RuntimeError(f"豆包 3.0 {err.get('code','')} · {msg} · 请求编号 {uid}")
      elif event.get('event')=='final':finished=event.get('is_final',True) and event.get('reason','TTS_STREAM_FINAL_REASON_CLOSED')=='TTS_STREAM_FINAL_REASON_CLOSED'
     data=b''.join(chunks)
     if not finished or not data:raise RuntimeError('豆包 3.0 音频流不完整 · 请求编号 '+uid)
     speed=1;pitch=0
    else:
     res=post('https://openspeech.bytedance.com/api/v3/tts/unidirectional',{**auth(credential),'X-Api-Resource-Id':resource,'X-Api-Request-Id':uid},{'user':{'uid':'localstudio'},'req_params':{'speaker':v,'text':x,'audio_params':{'format':'mp3','sample_rate':24000}}})
     logid=getattr(res,'logid','')
     trace=' · 请求编号 '+uid
     if re.fullmatch('[a-zA-Z0-9-]{8,90}',logid):trace+=' · 日志号 '+logid
     data=b''
     for ln in res.splitlines():
      if not ln.strip():continue
      a=json.loads(ln)
      code=str(a.get('code'))
      if code not in ('0','20000000'):
       hint='服务端通用错误。请核对音色所属模型，稍后再试。' if code=='55000000' else '请核对音色 ID、模型版本和项目权限。'
       msg=str(a.get('message') or a.get('msg') or '')
       for secret in auth(credential).values():msg=msg.replace(secret,'***')
       msg=msg.replace(x,'…')[:160]
       raise RuntimeError(f'豆包 {code} · {resource} · {hint} {msg}'+trace)
      if a.get('data'):data+=base64.b64decode(a['data'])
     if not data:raise RuntimeError("豆包未返回音频"+trace)
   else:
    a=json.loads(post('https://api.minimax.io/v1/t2a_v2',{'Authorization':'Bearer '+credential},{'model':'speech-2.8-hd','text':x,'voice_setting':{'voice_id':v},'stream':False,'output_format':'hex','audio_setting':{'format':'mp3','sample_rate':32000}}))
    if not (a.get('data') or {}).get('audio'):raise RuntimeError('MiniMax 返回错误 '+str(a.get('base_resp',{}).get('status_code')))
    data=bytes.fromhex(a['data']['audio'])
   src=w/'raw.mp3';src.write_bytes(data)
  ratio=2**(pitch/12)
  sp.run([ff,'-v','error','-i',str(src),'-af',f'aresample=48000,asetrate={round(48000*ratio)},aresample=48000,atempo={speed/ratio:.6f},apad=pad_dur=0.15','-ac','1',str(w/'out.wav')],check=True,timeout=60)
  with wave.open(str(w/'out.wav')) as f:dur=f.getnframes()/f.getframerate()
  if dur<.2:raise ValueError
  (w/'out.wav').replace((output or T)/(uid+'.wav'))
  return dict(id=uid,seconds=round(dur,2))
ERRORS={
 'invalid_api_key':'API Key 无效。请从豆包语音控制台复制完整且启用的密钥。',
 'missing_api_key':'服务端未收到 X-Api-Key，请检查请求头或代理配置。',
 'invalid_authorization_header':'鉴权头格式错误。请仅填写密钥值，不要加引号或前缀。',
 'unauthorized':'身份未通过验证，请确认密钥来自当前接入站点的豆包语音服务。',
 'voice_access_denied':'当前项目无权使用该音色。',
 'model_access_denied':'当前项目无权使用该模型。',
 'insufficient_permissions':'请检查该项目的语音合成权限。',
 'forbidden':'当前项目无权执行此操作。'}
def explain_http(e,engine):
 fallback={401:'鉴权失败，请核对凭证来源和格式',403:'访问被拒绝，请核对语音合成权限',429:'请求受限，请检查并发与配额'}
 code='';rid=''
 try:
  body=json.loads(e.read(16384))
  detail=body.get('error') or body
  if isinstance(detail,dict):
   code=str(detail.get('code',''))
   rid=detail.get('request_id') or body.get('request_id')
 except (ValueError,AttributeError,OSError,TypeError):pass
 headers=e.headers or {}
 rid=rid or headers.get('X-Request-Id') or headers.get('X-Tt-Logid','')
 msg=f'{engine} HTTP {e.code} · '
 msg+=code+' · '+ERRORS[code] if code in ERRORS else fallback.get(e.code,'云端请求失败')
 if isinstance(rid,str) and re.fullmatch('[a-zA-Z0-9_-]{8,100}',rid) and rid not in auth(keys.get(engine,'')).values():msg+=' · 请求编号 '+rid
 return msg
class Handler(BaseHTTPRequestHandler):
 def send(self,data,mime='application/json'):
  if mime=='application/json':data=json.dumps(data).encode()
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.headers.get('Host')!=host:return self.send_error(403)
  if self.path=='/':return self.send((D/'index.html').read_bytes(),'text/html; charset=utf-8')
  if self.path=='/data':return self.send(dict(shots=shots,resources=resources,authVersion=3,legacy=isinstance(keys['豆包'],tuple),ready={k:bool(v) for k,v in keys.items()}))
  if re.fullmatch('/img/([0-9]|1[0-5])',self.path):return self.send(images[int(self.path[5:])].read_bytes(),'image/png')
  if re.fullmatch('/[a-f0-9]{32}.wav',self.path) and (T/self.path[1:]).exists():return self.send((T/self.path[1:]).read_bytes(),'audio/wav')
  self.send_error(404)
 def do_POST(self):
  if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
  try:
   size=int(self.headers['Content-Length']);assert 0<size<16000
   j=json.loads(self.rfile.read(size))
   if self.path=='/key' and j['engine'] in keys:
    configure(j);return self.send({'ok':True})
   if self.path=='/render':return self.send(make(j))
   self.send_error(404)
  except u.HTTPError as e:
   self.send({'error':explain_http(e,j.get('engine',''))})
  except RuntimeError as e:self.send({'error':str(e)})
  except Exception:self.send({'error':'合成失败，请检查语音引擎、网络或文本长度'})
if __name__=='__main__':
 T.mkdir(exist_ok=True)
 server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
 import movie
 threading.Thread(target=movie.serve,args=(shots,),daemon=True).start()
 if '--open' in sys.argv:webbrowser.open('http://'+host)
 server.serve_forever()
