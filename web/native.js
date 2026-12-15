const $=i=>document.getElementById(i)
const params=new URLSearchParams(location.search)
let en=params.get('lang')==='en',model=0,seed=0,version=0
const t=(a,b)=>en?b:a
const words=new Map([...document.querySelectorAll('[data-en]')].map(e=>[e,e.textContent]))
const names={frozen:['Base sin adaptar','Unadapted Base'],plain:['Base · ajuste simple','Base · plain adapter'],protected:['Base · ajuste protegido','Base · protected adapter'],fast:['Klein rápido','Fast Klein'],tiny:['Tiny-SD','Tiny-SD']}
const gates={matrix:['Matriz','Matrix'],star:['Estrella y cruz','Star and cross'],word:['Texto','Text'],edge:['Borde','Edge'],stripes:['Diagonales','Diagonals']}
const models=Object.keys(names)
const requested=models.indexOf(params.get('model'))
if(requested>=0)model=requested
const which=frames.frozen.findIndex(q=>String(q.seed)===params.get('seed'))
if(which>=0)seed=which
if(params.get('show')==='1'){
 for(const id of ['localView','fixedView','residual'])$(id).checked=true
}
const count=spec=>Object.keys(gates).filter(key=>spec.scores[key]).length
const pct=x=>(x*100/65536).toFixed(2).replace('.',en?'.':',')+' %'
function pixel(img){
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=256
  const ctx=canvas.getContext('2d')
  ctx.drawImage(img,0,0)
  return ctx.getImageData(0,0,256,256).data
}
function renderBoxes(){
 const svg=$("zones")
 svg.replaceChildren()
 const item=frames[Object.keys(names)[model]][seed].native.supp
 const line=(rect,color,dashed)=>{
   const box=document.createElementNS("http://www.w3.org/2000/svg","rect")
   const [x,y,r,b]=rect
   for(const [k,v] of Object.entries({x,y,width:r-x,height:b-y,fill:"none",stroke:color,"stroke-width":2}))box.setAttribute(k,v)
   if(dashed)box.setAttribute("stroke-dasharray","4,3")
   svg.append(box)
 }
 if($('fixedView').checked){
   line([9,139,122,183],"#3055ef",false)
   line([183,55,201,73],"#3055ef",false)
 }
 if($('localView').checked&&item){
   if(item.box)line(item.box,"#008664",true)
   if(item.plus){
     const {x,y,radius:r}=item.plus
     line([x-r-1,y-r-1,x+r+1,y+r+1],"#008664",true)
   }
 }
 $('ink').hidden=!$('residual').checked
}
function compare(){
  const a=pixel($('before')),b=pixel($('after')),ctx=$('diff').getContext('2d')
  const frame=ctx.createImageData(256,256),data=frame.data
  let n=0
  for(let k=0;k<a.length;k+=4){
    const avg=(Math.abs(a[k]-b[k])+Math.abs(a[k+1]-b[k+1])+Math.abs(a[k+2]-b[k+2]))/3
    n+=avg>0
    const u=Math.sqrt(avg/255)
    data[k]=17+236*u
    data[k+1]=31+173*u
    data[k+2]=76-21*u
    data[k+3]=255
  }
  ctx.putImageData(frame,0,0)
  const ink=$('ink').getContext('2d'), overlay=ink.createImageData(256,256)
  let total=0
  for(let k=0;k<65536;k++){
    const x=k%256,y=k>>8
    if([[12,12,116,116],[136,8,248,120],[9,139,122,183],[14,192,114,238],[132,140,250,236]].some(([l,t,r,b])=>x>=l&&x<r&&y>=t&&y<b))continue
    if(b[4*k]+b[4*k+1]+b[4*k+2]<192){
      overlay.data.set([218,37,20,230],4*k)
      total++
    }
  }
  ink.putImageData(overlay,0,0)
  $('ink').dataset.total=String(total)
  if(frames[Object.keys(names)[model]][seed].overlay.supp?.outside.dark!==total && frames[Object.keys(names)[model]][seed].overlay.supp)throw Error('Ink mismatch')
  $('diff').dataset.changed=String(n)
}
function row(label,x,y,flag=false){
 const tr=document.createElement('tr')
 for(const [i,s] of [label,x,y].entries()){
   const cell=document.createElement('td')
   if(i>0&&flag){
     cell.className=s?'pass':'fail'
     cell.textContent=s?t('Sí','Pass'):t('No','Fail')
   }else cell.textContent=s
   tr.append(cell)
 }
 $('checks').append(tr)
}
function update(){
  const stamp=++version
  const tag=models[model],q=frames[tag][seed],a=q.native,b=q.overlay
  $('model').value=String(model)
  $('seed').value=String(seed)
  $('step').textContent=(seed*models.length+model+1)+' / 30'
  $('case').textContent=t(...names[tag])+'  ·  '+q.seed
  $('selection').textContent=q.picked?t('Elegida en su terna por correlación','Picked by correlation within this triplet'):t('Sin seleccionar en su terna','Not picked in this triplet')
  $('before').alt=t('Salida nativa de ','Native output by ')+t(...names[tag])
  $('after').alt=t('Resultado del redibujo','Result after redraw')
  $('before').src='data:image/png;base64,'+a.png
  $('after').src='data:image/png;base64,'+b.png
  $('first').textContent=count(a)+t(' de 5 controles',' of 5 tests')
  $('last').textContent=count(b)+t(' de 5 controles',' of 5 tests')
  $('fraction').textContent=pct(b.changed)+t(' de píxeles cambiaron',' of pixels changed')
  $('diff').dataset.ready='no'
  Promise.all([$('before').decode(),$('after').decode()]).then(()=>{
   if(stamp!==version)return
   compare()
   $('diff').dataset.ready='yes'
  }).catch(e=>{if(stamp===version)throw e})
  $('explain').textContent=t('El código pudo sobrescribir el ','Code could overwrite ')+pct(b.allowed)+
    t(' de la imagen. Dibujó otra matriz y trazó los demás elementos conocidos. El amarillo señala más cambio. Es una intervención posterior a la generación.',
      ' of the picture. It drew a new grid and rendered the known shapes. Yellow means a larger change. This step runs after generation.')
  $('checks').replaceChildren()
  for(const [key,title] of Object.entries(gates))row(t(...title),a.scores[key],b.scores[key],true)
  row(t('Pares detectados','Detected pairs'),a.pairs||'—',b.pairs||'—')
  row(t('Cruz central','Central cross'),a.scores.cross,b.scores.cross,true)
  row(t('Estrella reubicada','Star after alignment'),a.scores.aligned_star,b.scores.aligned_star,true)
  row(t('Texto leído','Text read'),a.word||'—',b.word||'—')
  row(t('Repetición detectada','Periodicity detected'),a.scores.periodic?t('Sí','Yes'):'—',b.scores.periodic?t('Sí','Yes'):'—')
  if(a.supp){
    row(t('Segundo análisis · texto','Second analysis · text'),a.supp.transcription||'—',b.supp.transcription||'—')
    row(t('Segundo análisis · posible cruz','Second analysis · possible cross'),!!a.supp.plus,!!b.supp.plus,true)
    row(t('Píxeles oscuros exteriores','Outside dark pixels'),a.supp.outside.dark,b.supp.outside.dark)
  }
  renderBoxes()
  $('read').textContent=t('Las cinco primeras filas usan posiciones predefinidas. Un «No» puede indicar un desplazamiento o un fallo del lector. Las filas finales ayudan a entenderlo. El segundo análisis se diseñó tras ver los resultados. Detectar una cruz no confirma 72 pares.','The first five checks use preset positions. Failure can indicate a layout shift or reader error. The extra rows help interpret it. The second analysis followed inspection. Finding a cross does not confirm 72 pairs.')
}
for(const key of ['fixedView','localView','residual']) $(key).onchange=renderBoxes
function language(){
 document.documentElement.lang=t('es','en')
 document.title=t('La estrella de 72 pares','The 72-pair star')+' · V.I.D.A. Forge'
 words.forEach((v,n)=>n.textContent=t(v,n.dataset.en))
 $('lang').textContent=t('English','Español')
 $('lang').lang=t('en','es')
 $('prev').setAttribute('aria-label',t('Anterior','Previous'))
 $('next').setAttribute('aria-label',t('Siguiente','Next'))
 $('model').replaceChildren(...models.map((k,i)=>new Option(t(...names[k]),String(i))))
 $('seed').replaceChildren(...frames.frozen.map((r,i)=>new Option(r.seed,String(i))))
 update()
}
function move(offset){
 const next=(seed*5+model+offset+30)%30
 model=next%5
 seed=Math.floor(next/5)
 update()
}
$('model').onchange=e=>{model=Number(e.target.value);update()}
$('seed').onchange=e=>{seed=Number(e.target.value);update()}
$('lang').onclick=()=>{en=!en;language()}
$('prev').onclick=()=>move(-1)
$('next').onclick=()=>move(1)
language()
