const $=id=>document.getElementById(id)
const el=(tag,str)=>{let e=document.createElement(tag);e.textContent=str;return e}
let db,current
window.onunhandledrejection=e=>alert(e.reason.message)
async function post(route,body){
 let r=await fetch('/'+route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 let x=await r.json();if(x.error)throw Error(x.error);return x
}
function show(t){
 current=t;location.hash=t.id
 $('topics').replaceChildren(...db.themes.map(item=>{
  let b=el('button',item.title+'　'+item.books.length);b.onclick=()=>show(item)
  if(t===item)b.className='on';return b
 }))
 $('name').textContent=t.title
 $('meta').textContent=(t.style||'自由画风')+'　·　'+t.books.length+' 本绘本'
 $('cards').replaceChildren(...t.books.map(p=>{
  let a=el('a',''),img=el('img',''),div=el('div','')
  a.href='/editor.html?book='+p.id;img.src='/img/'+p.id+'/0'
  div.append(el('b',p.title),el('small',p.count+' 镜 · '+p.duration+' 秒 · '+p.takes+' 段录音'),el('br',''),el('small','视频 '+p.videos+'/'+p.count+'　导出 '+p.exports+' 版　'+new Date(p.updated*1000).toLocaleDateString()))
  a.append(img,div);return a
 }))
 if(!t.books.length)$('cards').append(el('p','从一份分镜台本开始，创建本主题的第一本绘本。'))
 $('voices').replaceChildren(...Object.entries(t.prefs).map(([k,v])=>el('span',k+' · '+(v.voice=='自定义 ID'?v.id:v.voice))))
 if(!Object.keys(t.prefs).length)$('voices').textContent='在绘本中选择「设为主题默认」，后续新书会沿用相同角色的音色。'
}
async function load(id=location.hash.slice(1)){
 db=await (await fetch('/library')).json()
 $('quit').hidden=!db.desktop
 if(db.themes.length)show(db.themes.find(t=>t.id===id)||db.themes[0])
 else $('theme').showModal()
}
$('open').onclick=()=>post('open',{})
$('folder').onclick=()=>post('open',{id:current.id,theme:true})
$('newTheme').onclick=()=>$('theme').showModal()
$('add').onclick=async()=>{let r=await post('theme',{title:$('topic').value,style:$('style').value});$('theme').close();await load(r.id)}
$('create').onclick=()=>$(current?'book':'theme').showModal()
$('make').onclick=async()=>{
 let shots=$('text').value.trim().split(/\n+/).map((line,i)=>{
  let [d,name,...parts]=line.split(/[|｜]/).map(s=>s.trim())
  if(!name||!parts.length||!(+d>=1))throw Error('请检查第 '+(i+1)+' 镜')
  return {duration:+d,name,lines:parts.map(t=>{let m=t.match(/^(.+?)[：:](.+)$/);if(!m)throw Error('每句请填角色和台词');return {role:m[1].trim(),text:m[2].trim()}})}
 })
 let r=await post('create',{theme:current.id,title:$('title').value,shots})
 location.href='/editor.html?book='+r.id
}
function statusKey(){$('secret').value='';$('status').textContent=db.ready[$('engine').value]?'已配置 · 留空关闭可保留现有凭证':'未配置'}
$('engine').onchange=statusKey
$('settings').onclick=()=>{statusKey();$('keys').showModal()}
$('keys').onclose=()=>{$('secret').value=''}
async function key(clear){
 let engine=$('engine').value
 if(clear&&!confirm('清除 '+engine+' 的本地凭证？'))return
 db.ready=(await post('key',{engine,clear,value:clear?'':$('secret').value})).ready
 statusKey();$('status').textContent=clear?'已清除':'已加密保存 · 重启自动加载'
}
$('save').onclick=()=>key(false);$('clear').onclick=()=>key(true)
$('changeStyle').onclick=async()=>{
 const style=prompt('主题画风只对新建绘本生效',current.style)
 if(style===null)return
 await post('style',{id:current.id,style});await load(current.id)
}
$('copy').onclick=async()=>{
 if(!confirm('将整个主题和所有历史素材打包到绘本备份目录？'))return
 $('copy').disabled=true;$('copy').textContent='备份中…'
 try{alert('已备份到 '+(await post('backup',{id:current.id,theme:true})).file)}
 finally{$('copy').disabled=false;$('copy').textContent='备份主题'}
}
$('quit').onclick=async()=>{
 if(!confirm('请先确认其他页面已保存，并等待配音、导入和备份结束。现在退出工作室？'))return
 await post('quit',{})
 document.body.replaceChildren(el('h2','工作室已退出，可以关闭本页。'))
}
window.onpageshow=()=>load()