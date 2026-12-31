let timer,queue=Promise.resolve(),last='',dirty=false
window.onunhandledrejection=e=>alert(e.reason.message)
function persist(){
 if(!S||JSON.stringify(S)===last&&!dirty)return
 dirty=true;$('saved').textContent='保存中…'
 clearTimeout(timer);timer=setTimeout(()=>flush().catch(()=>{}),320)
}
function flush(){
 clearTimeout(timer)
 const next=JSON.stringify(S)
 queue=queue.catch(()=>{}).then(async()=>{
  if(next!==last){
   let r=await post('save',{state:JSON.parse(next),rev})
   rev=r.rev;last=next
  }
  dirty=JSON.stringify(S)!==last
  $('saved').textContent=dirty?'保存中…':'已保存 · v'+rev
 }).catch(e=>{$('saved').textContent='未保存 · '+e.message;throw e})
 return queue
}
window.addEventListener('beforeunload',e=>{if(dirty||running){e.preventDefault();e.returnValue=true}})
document.addEventListener('visibilitychange',()=>{if(document.hidden&&dirty)flush().catch(()=>{})})
$('back').onclick=async()=>{await flush();location.href='/#'+data.theme.id}
$('folder').onclick=()=>post('open',{id:book})
function refreshAssets(){
 let a=data.project.assets
 $('preview').disabled=!i||!a['video'+i];$('image').disabled=$('video').disabled=!i
 $('assets').textContent=(i?(a['image'+i]?'已配图':'缺图片')+' · '+(a['video'+i]?'已配视频':'缺视频')+' · ':'')+(a.music?S.musicRef?.name||'已配乐':'未配乐')
}
for(let [id,accept] of [['image','.jpg,.jpeg,.png,.webp'],['video','.mp4'],['score','.wav,.mp3,.m4a']]){
 $(id).onclick=()=>{
  const file=el('input','');file.type='file';file.accept=accept
  const slot=id==='score'?'music':id+i
  file.onchange=async()=>{
   const f=file.files[0];if(!f)return
   await flush()
   document.querySelector('body').inert=true
   try{
    let r=await (await fetch('/upload/'+book+'/'+slot+'/'+f.name.split('.').pop(),{method:'POST',body:f})).json()
    if(r.error)throw Error(r.error)
    rev=r.rev;data.project.assets[slot]=true;if(slot==='music'){delete S.musicRef;last=JSON.stringify(S)}show();$('saved').textContent='已保存 · v'+rev
    if(id==='image')$('pic').src+='?v='+rev
   }finally{document.querySelector('body').inert=false}
  }
  file.click()
 }
}
$('defaults').onclick=async()=>{
 await flush();await post('defaults',{});alert('新书将沿用本书的角色音色和音乐音量。原版录音仅限本书使用。')
}
function listPresets(){
 $('libSelect').replaceChildren(new Option('从音色库选用…',''),...Object.keys(data.presets).map(k=>new Option(k,k)))
}
$('preset').onclick=async()=>{
 if(pref().engine==='原版')return alert('请先选择可生成新台词的音色')
 let name=prompt('音色预设名称',line().role+' · '+pref().voice)
 if(!name||data.presets[name]&&!confirm('覆盖同名预设？'))return
 data.presets=await post('preset',{name,value:pref()});listPresets()
}
$('libSelect').onchange=e=>{
 if(!e.target.value)return
 S.prefs[line().role]=structuredClone(data.presets[e.target.value]);settings();listPresets()
}
$('versions').onclick=async()=>{
 await flush()
 const x=await (await fetch('/book/'+book)).json()
 $('exports').replaceChildren()
 for(let name of [...x.project.exports].reverse()){
  for(let ext of ['mp4','srt']){
   let link=el('a',name+'.'+ext);link.href='/file/'+book+'/'+name+'.'+ext;link.download=name+'.'+ext;$('exports').append(link)
  }
 }
 $('revisions').replaceChildren(...x.history.map(n=>new Option('v'+Number(n),n)))
 $('restore').disabled=!x.history.length;$('history').showModal()
}
$('restore').onclick=async()=>{
 if(!confirm('恢复该版本的台本、音色和素材？当前版本也会保留。'))return
 await post('restore',{version:$('revisions').value});location.reload()
}
$('preview').onclick=()=>{$('clip').src='/clip/'+book+'/'+i;$('player').showModal()}
$('player').onclose=()=>{$('clip').pause();$('clip').removeAttribute('src');$('clip').load()}
$('zip').onclick=async()=>{
 $('zip').disabled=true
 try{await flush();alert('已备份到 '+(await post('backup',{id:book})).file)}
 finally{$('zip').disabled=false}
}
let pop
$('importOld').onclick=async()=>{
 await flush()
 await post('bridge',{});pop=window.open('http://127.0.0.1:8765/#migrate','oldStudio','height=400,width=580')
 $('msg').textContent='请使用原浏览器并保持旧工作台开启，允许弹窗以导入旧版音色。'
}
window.addEventListener('message',async e=>{
 if(!pop||e.source!==pop||e.origin!=='http://127.0.0.1:8765'||!e.data.migration)return
 pop=null
 if(!e.data.prefs)return alert('这个浏览器没有旧版数据，请用原浏览器打开工作室。')
 if(!confirm('导入原浏览器里的音色、收藏、试听记录，并设为主题默认？当前版本会保留。'))return
 await post('import',e.data);location.reload()
})
async function init(){
 data=await (await fetch('/book/'+book)).json()
 lib['本机']=data.localVoices
 const p=data.project;rev=p.rev;S=p.state;last=JSON.stringify(S)
 orig=[structuredClone(S.shots[0]),...S.shots.slice(1).map((s,n)=>data.orig[(s.source||n+1)-1])]
 if(p.legacy)lib['原版']={'原版录音':'reuse'}
 $('importOld').hidden=!p.legacy||p.imported
 $('booktitle').textContent=p.title+'　·　'+data.orig.length+' 镜'
 $('saved').textContent='已保存 · v'+rev
 $('music').value=S.music;$('mv').textContent=S.music+'%'
 listPresets();i=1;show()
}
window.addEventListener('DOMContentLoaded',init)
