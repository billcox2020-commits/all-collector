(()=>{
const section=document.querySelector('#restoration'), list=document.querySelector('#rest-list')
let rows
function add(parent,tag,value,cls){
 const el=document.createElement(tag)
 el.textContent=value
 if(cls)el.className=cls
 parent.append(el)
 return el
}
function render(){
 const filter=location.hash.split('restoration-')[1]||''
 for(const a of section.querySelectorAll('.rest-tabs a'))a.toggleAttribute('aria-current',a.hash===(filter?location.hash:'#restoration'))
 if(!rows)return
 list.replaceChildren()
 for(const item of rows.filter(x=>!filter||x.category===filter)){
 const card=add(list,'article','','rest-card')
 add(card,'small',item.category.toUpperCase()+'  /  작업일 · Date  '+item.date)
 add(card,'h3',item.title)
 add(card,'p','작업 유형 / Work · '+item.work)
 const pair=add(card,'div','','rest-pair')
 for(const side of ['before','after']){
 const fig=add(pair,'figure',''), label=side==='before'?'BEFORE · 복원 전':'AFTER · 복원 후'
 add(fig,'figcaption',label)
 const link=add(fig,'a',''),img=add(link,'img','')
 link.target='_blank';link.rel='noopener'
 img.loading='lazy'
 function show(i){
 img.src=link.href=item[side][i]
 img.alt=item.title+' '+label+' '+(i+1)
 Array.from(fig.querySelectorAll('button')).forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)))
 }
 if(item[side].length>1)item[side].forEach((_,i)=>add(fig,'button',String(i+1)).onclick=()=>show(i))
 show(0)
 }
 add(card,'p','복원 결과 / Result\n'+item.result)
 }
 if(!list.children.length)list.textContent='등록된 복원 사례가 없습니다. / No restorations yet.'
}
function route(){
 render()
 if(location.hash.startsWith('#restoration'))section.scrollIntoView()
}
window.addEventListener('hashchange',route)
route()
fetch('data/restoration.json',{cache:'no-cache'}).then(r=>r.json()).then(data=>{rows=data;render()}).catch(()=>list.textContent='기록을 불러오지 못했습니다. / Unable to load records.')
})()