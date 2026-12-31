(()=>{
 const editor=!!$('extras')
 const dialog=el('dialog','');dialog.id='shelf'
 dialog.innerHTML='<footer><h2>主题素材</h2><button id="doneShelf">完成</button></footer><nav><button id="castTab">角色库</button><button id="musicTab">音乐库</button><select id="pickTheme" aria-label="素材主题"></select><input id="findMedia" type="search" placeholder="搜索名称、标签或描述"><select id="filterMedia"><option value="active">全部</option><option value="fav">收藏</option><option value="archived">已归档</option></select><button class="solid" id="collect">＋ 导入</button></nav><div id="shelfInfo"></div><div id="libraryGrid"></div>'
 document.body.append(dialog)
 const form=el('dialog','');form.id='profile'
 form.innerHTML='<footer><h2 id="cardTitle"></h2><button id="cancelCard">取消</button></footer><label>名称<input type="text" id="cardName" maxlength="54"></label><label id="noteTitle"></label><textarea id="cardNotes" maxlength="3000"></textarea><label id="voiceRow">关联音色<select id="cardVoice"></select></label><label><input type="checkbox" id="starCard"> 加入收藏</label><button id="saveCard" class="solid">保存档案</button>'
 document.body.append(form)
 let mode,theme,records=[],voices,serial=0
 const message=t=>$('shelfInfo').textContent=t
 const call=(op,o,extra={})=>post('material',{op,id:o.id,theme,...extra})
 function stop(){dialog.querySelectorAll('audio').forEach(a=>a.pause())}
 dialog.onclose=stop
 $('doneShelf').onclick=()=>dialog.close()
 $('cancelCard').onclick=()=>form.close()
 const button=(text,fn)=>{let b=el('button',text);b.onclick=fn;return b}
 async function open(kind){
  if(editor){if(!data)return;await flush()}
  const all=editor?(await (await fetch('/library')).json()).themes:db.themes
  if(!all.length)return alert('请先创建主题')
  $('pickTheme').replaceChildren(...all.map(t=>new Option(t.title,t.id)))
  $('pickTheme').value=editor?data.theme.id:current.id
  dialog.showModal();await select(kind)
 }
 async function select(kind){
  mode=kind
  $('castTab').classList.toggle('on',kind==='cast')
  $('musicTab').classList.toggle('on',kind==='music')
  $('filterMedia').value='active';$('findMedia').value=''
  $('collect').textContent=mode==='cast'?'＋ 导入定妆图':'＋ 导入音乐'
  await reload()
 }
 async function reload(){
  stop();let n=++serial
  theme=$('pickTheme').value
  message('正在读取素材…');$('libraryGrid').replaceChildren()
  let r=await (await fetch('/shelf/'+theme)).json()
  if(n!==serial)return
  records=r.items;voices=r.presets;draw()
 }
 function edit(o){
  $('cardTitle').textContent=mode==='cast'?'角色档案':'音乐资料'
  $('cardName').value=o.name;$('cardNotes').value=o.notes
  $('noteTitle').textContent=mode==='cast'?'外貌、性格与角色提示词':'情绪、使用场景及授权备注'
  $('starCard').checked=!!o.favorite
  $('voiceRow').hidden=mode!=='cast'
  let vals=[['不关联音色',null]]
  if(o.voice)vals.push(['已关联 · '+(o.voice.id||o.voice.voice),o.voice])
  if(editor)for(let [k,v] of Object.entries(S.prefs))if(v.engine!=='原版')vals.push(['本书 · '+k+' / '+v.voice,v])
  for(let [k,v] of Object.entries(voices))vals.push(['音色库 · '+k,v])
  $('cardVoice').replaceChildren(...vals.map(([name],k)=>new Option(name,k)))
  $('cardVoice').value=o.voice?'1':'0'
  $('saveCard').onclick=async()=>{
   await call('edit',o,{name:$('cardName').value,notes:$('cardNotes').value,favorite:$('starCard').checked,voice:vals[+$('cardVoice').value][1]})
   form.close();await reload()
  }
  form.showModal()
 }
 async function apply(o,role,voice){
  await flush()
  let r=await call('apply',o,{book,rev,role,useVoice:voice})
  installState(r)
  dialog.close()
  $('msg').textContent=role?'已为「'+role+'」保存定妆档案'+(voice?'和音色':''):'本书配乐已更新为「'+o.name+'」'
 }
 function draw(){
  stop()
  let grid=$('libraryGrid'),query=$('findMedia').value.trim().toLowerCase(),filter=$('filterMedia').value
  grid.replaceChildren()
  let rows=records.filter(o=>o.kind===mode&&!!o.archived===(filter==='archived')&&(filter!=='fav'||o.favorite)&&(o.name+' '+o.notes).toLowerCase().includes(query)).sort((a,b)=>Number(!!b.favorite)-Number(!!a.favorite))
  message(rows.length+' 项　·　'+(editor?'选用的素材将独立保存到本书。':'在绘本编辑页打开素材库，即可将素材用于本书。'))
  if(!rows.length)grid.append(el('p',query||filter!=='active'?'没有符合条件的素材。':mode==='cast'?'导入 PNG、JPG 或 WebP 定妆图，建立第一份角色档案。':'导入有使用权的 WAV、MP3 或 M4A 配乐，即可试听。'))
  for(let o of rows){
   let card=el('div','');card.className='mediaCard'
   let src='/material/'+theme+'/'+o.id
   if(mode==='cast'){
    let img=el('img','');img.src=src;img.alt=o.name;img.loading='lazy'
    img.onclick=()=>window.open(src,'_blank','noopener')
    card.append(img)
   }else{
    let audio=el('audio','');audio.controls=true;audio.preload='none';audio.src=src
    audio.onplay=()=>document.querySelectorAll('audio').forEach(a=>{if(a!==audio)a.pause()})
    card.append(audio)
   }
   card.append(el('b',(o.favorite?'★ ':'')+o.name),el('small',mode==='cast'?(o.voice?o.voice.engine+' · '+(o.voice.id||o.voice.voice):'未关联音色'):o.duration.toFixed(1)+' 秒'))
   let notes=el('p',o.notes||'暂无备注');card.append(notes)
   let actions=el('nav','')
   actions.append(button('编辑',()=>edit(o)),button(o.archived?'恢复':'归档',async()=>{await call('archive',o);await reload()}))
   card.append(actions)
   if(editor&&!o.archived){
    if(mode==='cast'){
     let sel=el('select','');sel.setAttribute('aria-label','应用到本书角色')
     sel.replaceChildren(...Object.keys(S.prefs).map(r=>new Option('本书角色 · '+r,r)))
     sel.value=S.prefs[o.name]?o.name:line().role
     let cb=el('input','');cb.type='checkbox'
     card.append(sel)
     if(o.voice){let l=el('label',' 同时使用关联音色');l.prepend(cb);card.append(l)}
     card.append(button('应用到角色',()=>apply(o,sel.value,cb.checked)))
    }else card.append(button('设为本书配乐',()=>apply(o,null,false)))
    card.lastChild.className='solid'
   }
   grid.append(card)
  }
 }
 $('collect').onclick=()=>{
  let input=el('input','');input.type='file';input.multiple=true
  let kind=mode,target=theme
  input.accept=kind==='cast'?'.png,.jpg,.jpeg,.webp':'.wav,.mp3,.m4a'
  input.onchange=async()=>{
   $('collect').disabled=true
   try{
    for(let f of input.files){
     message('导入中 · '+f.name)
     let name=f.name.replace(/\.[^.]+$/,'').slice(0,54)
     let out=await (await fetch('/collect/'+target+'/'+kind+'/'+f.name.split('.').pop(),{method:'POST',headers:{'X-Title':encodeURIComponent(name)},body:f})).json()
     if(out.error)throw Error(out.error)
    }
   }finally{$('collect').disabled=false;await select(kind)}
  };input.click()
 }
 $('castTab').onclick=()=>select('cast');$('musicTab').onclick=()=>select('music')
 $('findMedia').oninput=draw;$('filterMedia').onchange=draw;$('pickTheme').onchange=reload
 const nav=editor?$('extras'):document.querySelector('header nav')
 for(let [kind,name] of [['music','音乐库'],['cast','角色库']]){
  let b=button(name,()=>open(kind));b.id='open'+kind;nav.prepend(b)
 }
 if(editor){
  const box=el('div','');box.id='assigned';$('roles').after(box)
  window.paintAssigned=()=>{
   box.replaceChildren()
   const r=line().role,c=S.characters?.[r]
   if(c){
    let img=el('img','');img.src='/portrait/'+book+'/'+Object.keys(S.prefs).indexOf(r)+'?v='+rev
    img.onclick=()=>window.open(img.src,'_blank','noopener')
    box.append(img,el('small',c.name+'　'+c.notes))
   }
  }
 }
})()