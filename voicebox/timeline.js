// Draft playback uses source media. The export engine performs final speech fitting.
function installState(result){
 rev=result.rev;S=result.state;last=JSON.stringify(S);dirty=false
 data.project.state=S;data.project.assets=result.assets
 orig=[structuredClone(S.shots[0]),...S.shots.slice(1).map((s,n)=>data.orig[(s.source||n+1)-1])]
 $('saved').textContent='已保存 · v'+rev
 $('music').value=S.music;$('mv').textContent=S.music+'%';show()
}
;(()=>{
 const ui=el('dialog','');ui.id='cut'
 ui.innerHTML='<footer><h2>时间轴</h2><nav><small id="cutSave"></small><button id="cutClose">完成</button></nav></footer>'+
 '<div id="upper"><div id="monitor"><img id="still"><video muted playsinline id="rush"></video><span id="sub"></span></div>'+
 '<div id="adjust"><b id="cutTitle"></b><nav><button id="prevCut">← 前移</button><button id="nextCut">后移 →</button><button id="toShot">编辑台词</button></nav>'+
 '<label>镜头时长（秒）<input id="len" type="number" step="0.25" min="1" max="120"></label>'+
 '<select id="speechLine" aria-label="选择台词"></select><label>镜内开口时间（秒）<input id="cue" type="number" step="0.05" min="0"></label>'+
 '<label>配乐音量 <output id="gainText"></output><input id="gain" type="range" min="0" max="150"></label><small id="cutHint"></small></div></div>'+
 '<footer><nav><button id="rewind">回到开头</button><button id="playCut" class="solid">▶ 连续播放</button><b id="clock"></b></nav><nav><small>缩放</small><input id="zoom" aria-label="缩放" type="range" min="12" max="100" value="28"></nav></footer>'+
 '<div id="timeline"><div id="trackNames"><span>时间</span><span>画面</span><span>配音</span><span>字幕</span><span>音乐</span></div><div id="scrollTracks"><div id="strips"><div id="ruler"></div><div id="pictures"></div><div id="voicesTrack"></div><div id="titlesTrack"></div><div id="scoreTrack"></div><div id="needle"></div></div></div></div>'+
 '<small>点击定位，拖动画面右边缘调时长，拖动配音块调开口时间。虚线表示待配音。预览使用原始录音，成片按实际朗读长度调整字幕与镜头。</small>'
 document.body.append(ui)
 const opener=btn('时间轴',open);opener.id='timelineBtn';opener.className='solid'
 $('movie').before(opener)
 let rows=[],total=0,position=0,scale=28,playing=false,start=0,frame=0,selected=1,which=0,displayed=0,voiceId='',moving=false
 const bg=new Audio(),speech=new Audio(),video=$('rush')
 bg.loop=true;video.muted=true
 const time=x=>String(Math.floor(x/60)).padStart(2,'0')+':'+(x%60).toFixed(2).padStart(5,'0')
 const play=media=>media.play().catch(e=>{if(e.name!=='AbortError')$('cutHint').textContent='部分素材无法播放，请检查格式或浏览器权限。'})
 function pause(){
  playing=false;cancelAnimationFrame(frame)
  for(let m of [video,bg,speech])m.pause()
  $('playCut').textContent='▶ 连续播放'
 }
 async function open(){
  if(!data||!S||running)return
  await flush()
  document.querySelectorAll('audio,video').forEach(a=>a.pause())
  ui.showModal()
  displayed=0;selected=i||1;which=i?j:0
  if(data.project.assets.music)bg.src='/score/'+book+'?v='+rev
  else bg.removeAttribute('src')
  $('gain').value=S.music;volume();draw();seek(rows[selected-1].start,true,which)
 }
 function volume(){
  $('gainText').textContent=S.music+'%'
  bg.volume=Math.min(1,S.music/100*(voiceId ? .19 : .4))
 }
 function block(id,label,at,seconds,cls=''){
  let b=el('div',label);b.className='piece '+cls;b.title=label
  b.style.left=at*scale+'px';b.style.width=Math.max(2,seconds*scale-2)+'px'
  $(id).append(b);return b
 }
 function draw(){
  for(let k of ['ruler','pictures','voicesTrack','titlesTrack','scoreTrack'])$(k).replaceChildren()
  total=0;scale=+$('zoom').value
  const lines=filmLines()
  rows=S.shots.slice(1).map((s,n)=>{
   let no=n+1,start=total;total+=s.duration
   let v=block('pictures','',start,s.duration,'picPiece')
   v.classList.toggle('current',selected===no)
   let img=el('img','');img.src='/img/'+book+'/'+n+'?v='+rev;img.loading='lazy'
   let edge=el('i','');edge.title='拖动调整镜头时长';v.append(img,el('span',no+' · '+s.name),edge)
   v.title=s.name+' '+s.duration.toFixed(2)+' 秒'
   edge.onpointerdown=e=>drag(e,no,-1,v,s.duration)
   let parts=s.lines.map((l,h)=>{
    const a=lines.find(x=>x.i===no&&x.j===h),t=S.takes.find(x=>x.id===a.matches[0])
    let len=Math.min(s.duration-l.start,t?.seconds||l.end-l.start)
    let piece=block('voicesTrack',l.role,start+l.start,len,t?'spoken':'pending')
    piece.onpointerdown=e=>drag(e,no,h,piece,l.start)
    let caption=block('titlesTrack',l.text,start+l.start,len)
    caption.onclick=e=>{e.stopPropagation();pause();seek(start+l.start,true,h)}
    return {l,t,h,len}
   })
   return {no,s,start,parts}
  })
  $('strips').style.width=total*scale+'px'
  for(let sec=0;sec<total;sec+=scale<22?5:scale<50?3:1){
   let tick=el('span',time(sec).split('.')[0]);tick.style.left=sec*scale+'px';$('ruler').append(tick)
  }
  block('scoreTrack',data.project.assets.music?(S.musicRef?.name||'本书配乐')+' · '+S.music+'%':'尚未添加配乐',0,total,data.project.assets.music?'':'pending')
  $('cutSave').textContent=$('saved').textContent
 }
 function drag(e,no,h,bar,initial){
  e.preventDefault();e.stopPropagation();pause()
  const x=e.clientX,s=rows[no-1].s
  bar.setPointerCapture(e.pointerId);moving=true
  let value=initial
  bar.onpointermove=ev=>{
   const delta=(ev.clientX-x)/scale
   value=h<0?Math.max(1,Math.min(120,Math.round((initial+delta)*24)/24)):limit(s,h,initial+delta)
   if(h<0)bar.style.width=(value*scale-2)+'px'
   else bar.style.left=(rows[no-1].start+value)*scale+'px'
   $('cutHint').textContent=(h<0?'时长 ':'开口 ')+value.toFixed(2)+' 秒'
  }
  bar.onpointerup=ev=>{
   bar.onpointermove=null;bar.onpointerup=null
   setTimeout(()=>moving=false,0)
   if(Math.abs(ev.clientX-x)<3){draw();seek(h<0?rows[no-1].start:rows[no-1].start+initial,true,Math.max(0,h));return}
   change(no,h,value)
  }
  bar.onpointercancel=()=>{moving=false;draw()}
 }
 function limit(s,h,value){
  const lo=h?s.lines[h-1].start+.01:0,hi=(s.lines[h+1]?.start??s.duration)-.01
  return Math.max(lo,Math.min(hi,Math.round(value*100)/100))
 }
 function change(no,h,value){
  pause()
  let s=rows[no-1].s
  if(h<0){
   const next=Math.max(1,Math.ceil(s.lines.length*.18),Math.min(120,Math.round(value*24)/24))
   let ratio=next/s.duration
   for(let l of s.lines){l.start*=ratio;l.end*=ratio}
   s.duration=next
  }else{
   let l=s.lines[h],duration=l.end-l.start
   l.start=limit(s,h,value);l.end=Math.min(s.duration,l.start+duration);l.manualCue=true
  }
  selected=no;which=h<0?0:h
  draw();seek(rows[no-1].start+s.lines[which].start,true,which)
  persist();flush().then(()=>{$('cutSave').textContent='已保存 · v'+rev})
 }
 function panel(){
  let r=rows[selected-1],s=r.s
  $('cutTitle').textContent=selected+' / '+rows.length+'　'+s.name
  $('prevCut').disabled=selected===1;$('nextCut').disabled=selected===rows.length
  $('len').value=+s.duration.toFixed(3)
  $('speechLine').replaceChildren(...s.lines.map((l,n)=>new Option(l.role+' · '+l.text,n)))
  $('speechLine').value=which;$('cue').value=+s.lines[which].start.toFixed(3)
  $('cue').max=s.duration
  $('cutHint').textContent=(!data.project.assets['video'+selected]?'缺视频，预览使用静帧。':'')+(r.parts[which].t?'已关联录音。':'这句尚未配音。')
  Array.from($('pictures').children).forEach((b,n)=>b.classList.toggle('current',n===selected-1))
 }
 function sync(t,force=false,h=null){
  position=Math.max(0,Math.min(total,t))
  const r=rows.find(r=>position<r.start+r.s.duration)||rows.at(-1)
  const offset=position-r.start
  const part=r.parts.filter(({l,len})=>offset>=l.start&&offset<l.start+len).at(-1)
  if(force||selected!==r.no){
   selected=r.no;which=h??part?.h??0;panel()
  }
  if(displayed!==r.no){
   displayed=r.no;video.pause()
   $('still').src='/img/'+book+'/'+(r.no-1)+'?v='+rev
   video.hidden=!data.project.assets['video'+r.no]
   if(!video.hidden){video.src='/clip/'+book+'/'+r.no+'?v='+rev;video.currentTime=Math.max(0,offset);if(playing)play(video)}
  }else if(!video.hidden&&force){video.currentTime=Math.max(0,offset);if(playing)play(video)}
  $('sub').textContent=part?.l.text||''
  let id=part?.t?.id||''
  if(voiceId!==id||force){
   speech.pause()
   if(id){
    if(id!==voiceId)speech.src='/take/'+book+'/'+id+'.wav'
    speech.currentTime=Math.max(0,offset-part.l.start)
    if(playing)play(speech)
   }
   voiceId=id;volume()
  }
  if(force&&bg.hasAttribute('src')){
   const align=()=>{bg.currentTime=position%(bg.duration||total)}
   if(bg.readyState)align();else bg.onloadedmetadata=align
   if(playing)play(bg)
  }
  $('clock').textContent=time(position)+' / '+time(total)
  $('needle').style.left=position*scale+'px'
 }
 function seek(t,follow,h){
  sync(t,true,h)
  if(follow)$('scrollTracks').scrollLeft=Math.max(0,position*scale-120)
 }
 function tick(){
  if(!playing)return
  sync((performance.now()-start)/1000)
  let sc=$('scrollTracks')
  if(position*scale>sc.scrollLeft+sc.clientWidth-30)sc.scrollLeft=position*scale-80
  if(position>=total)return pause()
  frame=requestAnimationFrame(tick)
 }
 $('playCut').onclick=()=>{
  if(playing)return pause()
  playing=true;if(position>=total)position=0
  start=performance.now()-position*1000;sync(position,true)
  $('playCut').textContent='Ⅱ 暂停';tick()
 }
 $('rewind').onclick=()=>{pause();seek(0,true)}
 $('strips').onclick=e=>{if(!moving){pause();seek((e.clientX-$('strips').getBoundingClientRect().left)/scale,false)}}
 $('zoom').oninput=()=>{pause();draw();seek(position,true,which)}
 $('len').onchange=e=>change(selected,-1,+e.target.value||1)
 $('cue').onchange=e=>change(selected,which,+e.target.value||0)
 $('speechLine').onchange=e=>{pause();let n=+e.target.value;seek(rows[selected-1].start+rows[selected-1].s.lines[n].start,true,n)}
 $('gain').oninput=e=>{
  S.music=+e.target.value;volume();$('music').value=S.music;$('mv').textContent=S.music+'%'
  if(data.project.assets.music)$('scoreTrack').firstChild.textContent=(S.musicRef?.name||'配乐')+' · '+S.music+'%'
  persist()
 }
 async function move(delta){
  pause();const dst=selected+delta
  $('prevCut').disabled=$('nextCut').disabled=true
  try{
   await flush()
   const response=await post('move',{src:selected,dst,rev})
   i=selected=dst;j=which;displayed=0;installState(response);draw();seek(rows[dst-1].start,true,which)
  }finally{panel()}
 }
 $('prevCut').onclick=()=>move(-1);$('nextCut').onclick=()=>move(1)
 $('cutClose').onclick=$('toShot').onclick=()=>ui.close()
 new MutationObserver(()=>{$('cutSave').textContent=$('saved').textContent}).observe($('saved'),{childList:true})
 ui.onclose=()=>{pause();i=selected;j=which;show();flush();video.removeAttribute('src');video.load();bg.removeAttribute('src');bg.load();voiceId=''}
})()
