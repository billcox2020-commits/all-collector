'use strict';
(()=>{
 const box=$('#restoration'), form=$('#rest-form'), select=$('#rest-select'), status=$('#rest-status')
 const path='data/restoration.json', fields=['category','title','work','date','result'], sides=['before','after']
 let rows=[],loaded=false,photos={},urls=[]
 function draw(side){
 const holder=$('#rest-'+side)
 holder.replaceChildren()
 photos[side].forEach((photo,i)=>{
 const button=document.createElement('button'), image=new Image()
 button.type='button'
 image.src=photo.url
 image.alt=side+' '+(i+1)+' 제외 / Remove'
 button.append(image)
 button.onclick=()=>{if(!busy){photos[side].splice(i,1);draw(side)}}
 holder.append(button)
 })
 }
 function edit(id){
 urls.forEach(url=>URL.revokeObjectURL(url));urls=[]
 form.reset();select.value=id
 const row=rows.find(x=>x.id===id)
 for(const key of fields)if(row)form.elements.namedItem(key).value=row[key]
 for(const side of sides){
 photos[side]=(row?.[side]||[]).map(src=>({src,url:'../'+src}))
 draw(side)
 }
 status.textContent=''
 }
 function populate(id){
 select.length=1
 rows.forEach(row=>select.add(new Option(row.date+' · '+row.title,row.id)))
 edit(id)
 }
 function lock(value){for(const e of form.elements)e.disabled=value}
 async function init(){
 if(loaded||!box.open||workspace.hidden)return
 lock(true);status.textContent='불러오는 중…'
 try{
 rows=(await getJsonFile(path)).data
 populate('');loaded=true;lock(false)
 }catch(e){status.textContent='다시 열어 주세요 / Reopen to retry · '+humanError(e)}
 }
 box.ontoggle=init
 new MutationObserver(()=>{
 if(workspace.hidden){loaded=false;box.open=false;rows=[];populate('')}
 else if(location.hash==='#restoration'){box.open=true;init()}
 }).observe(workspace,{attributes:true,attributeFilter:['hidden']})
 if(location.hash==='#restoration'&&!workspace.hidden)box.open=true
 select.onchange=()=>edit(select.value)
 for(const side of sides)form.elements.namedItem(side).onchange=function(){
 for(const file of this.files){
 const url=URL.createObjectURL(file)
 urls.push(url);photos[side].push({url,file})
 }
 this.value='';draw(side)
 }
 form.onsubmit=async event=>{
 event.preventDefault()
 if(busy||!loaded)return
 const id=select.value, row={id:id||crypto.randomUUID()}
 for(const key of fields){
 row[key]=form.elements.namedItem(key).value.trim()
 if(!row[key]){status.textContent='빈칸을 채워 주세요. / Required';return}
 }
 if(sides.some(s=>!photos[s].length||photos[s].length>12)){status.textContent='전후 사진 각각 1~12장 / 1–12 per side';return}
 lock(true);setBusy(true);status.textContent='저장 중… / Saving'
 try{
 const head=(await api('/repos/'+OWNER+'/'+REPO+'/git/ref/heads/'+BRANCH)).object.sha
 const latest=(await getJsonFile(path,head)).data
 if(id&&JSON.stringify(latest.find(x=>x.id===id))!==JSON.stringify(rows.find(x=>x.id===id))){
 status.textContent='다른 수정이 있습니다. 새로고침 후 확인하세요. / Reload to review changes';return
 }
 const entries=[]
 for(const side of sides){
 row[side]=[]
 for(const photo of photos[side]){
 if(photo.src){row[side].push(photo.src);continue}
 const src='assets/uploads/rest-'+crypto.randomUUID()+'.jpg'
 entries.push({path:src,content:bytesToBase64(await imageToJpeg(photo.file)),encoding:'base64'})
 row[side].push(src)
 }
 }
 const next=[row,...latest.filter(x=>x.id!==row.id)]
 entries.push(jsonEntry(path,next))
 await commitFiles(entries,'Publish restoration record',head)
 rows=next;populate(row.id)
 status.textContent='저장 완료 · 배포 후 표시됩니다. / Saved, awaiting deployment.'
 }catch(e){status.textContent=humanError(e)}
 finally{lock(false);setBusy(false)}
 }
})()