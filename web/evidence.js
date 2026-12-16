'use strict'
// Las únicas entradas son los resultados públicos. Ninguna imagen viaja con el visor.
const $=id=>document.getElementById(id)
const params=new URLSearchParams(location.search)
let english=params.get('lang')==='en'
const tr=(a,b)=>english?b:a
const original=new Map([...document.querySelectorAll('[data-en]')].map(e=>[e,e.textContent]))
const attributes=new Map([...document.querySelectorAll('[data-aria]')].map(e=>[e,e.getAttribute('aria-label')]))
const data=EXPERIMENTS
const sets={
  main:['16 fotos · Presupuesto','16 photos · Budget'],
  guided:['16 fotos · FLUX Base','16 photos · FLUX Base'],
  charts:['4 cartas · Presupuesto','4 charts · Budget'],
  repeat:['20 objetos · Réplica','20 objects · Replication'],
  sequence:['20 objetos · Preguntas','20 objects · Questions'],
  wave:['80 fotos · Dos rondas','80 photos · Two rounds'],
  digital:['80 fotos · Código digital','80 photos · Digital coding']
}
const methods={
  matched:['Bordes con presupuesto reducido','Reduced-budget edges'],
  field:['Un campo por bloque','One field per block'],group:['Por grupos','Groups'],sparse:['Pistas dispersas','Sparse readings'],
  packet:['Paquete de 16','Packet of 16'],ideal:['Bit sin ruido','Noiseless bit'],none:['Sin pista','No hint'],
  adaptive:['Adaptativo','Adaptive'],fixed_one:['Un corte fijo','One fixed cut'],fixed_two:['Hasta dos cortes fijos','Up to two fixed cuts'],
  ctx_group:['Grupos con contexto','Context + groups'],plain_adaptive:['Sin opuestos','Unpaired'],
  random:['Al azar','Random'],paid:['Retorno explícito','Explicit return'],same_sum:['Relectura','Repeat reading'],
  edge:['Bordes','Edges'],ctx_edge:['Bordes con contexto','Edges with context'],
  gray:['Solo intensidad','Intensity only'],full:['Digital','Digital'],wave:['Dos rondas','Two rounds'],classic:['Contador directo','Direct counts'],
  sign:['Solo signos','Signs only'],pair:['Pares fijos','Fixed pairs'],oracle:['Lectura sin ruido','Noiseless reading'],
  paid_wave:['Con retorno','Paid queries'],paid_equal_light:['Retorno a igual luz','Return at equal light'],
  raster:['En orden de filas','Raster order'],sort:['Por amplitud','By amplitude'],one:['Umbral único','Single threshold'],
  initial:['Primer intento','Initial attempt'],jpeg:['Residuo JPEG','JPEG residual'],webp:['Residuo WebP','WebP residual']
}
const groups={mountains:'Montañas',forests:'Bosques',waterfalls:'Cascadas',flowers:'Flores',fruit:'Frutas',bridges:'Puentes',ships:'Barcos',buildings:'Edificios',synthetic:'Cartas',gb82:'GB82',bowl:'Cuencos',seashell:'Conchas',basket:'Cestas',mineral:'Minerales',teapot:'Teteras',orchid:'Orquídeas',quilt:'Colchas'}
const docs={main:'RATES.md',guided:'RATES.md',charts:'RATES.md',repeat:'RATE-TRANSFER.md',sequence:'SEQUENCE-RESULTS.md',wave:'WAVE-TEST.md',digital:'DIGITAL-TEST.md'}
const explanations={
  main:['G31 y G32. Media repetida más la pista. Las mismas 16 fotos y un control de 1 638 bloques exactos elegidos por bordes.','G31 and G32. Repeated mean plus the hint. The same 16 photos against 1,638 exact blocks selected by edges.'],
  guided:['G32. La pista se aplica a una salida ya generada por FLUX Base. Las dos semillas se promedian por foto.','G32. The hint is applied to existing FLUX Base outputs. Its two seeds are averaged per photo.'],
  charts:['G32. Cuatro patrones con respuesta conocida. Los intervalos son orientativos por el tamaño del grupo.','G32. Four charts with known answers. Intervals are descriptive given the small set.'],
  repeat:['G32R. Otras 20 fotos de objetos del Smithsonian. Se usa el mismo canal con la media repetida.','G32R. Another 20 Smithsonian objects. The channel and repeated mean are unchanged.'],
  sequence:['G33. Veinte objetos distintos. El receptor elige la siguiente pregunta a partir de las respuestas anteriores.','G33. Twenty different objects. The receiver chooses the next question from earlier replies.'],
  wave:['G34. Conteos simulados a partir de colores conocidos por el emisor. Cada foto cuenta una vez. La visibilidad y las detecciones son supuestos del modelo.','G34. Counts are simulated from colours known to the sender. Each photo counts once. Visibility and detection rates are model assumptions.'],
  digital:['G35. El emisor usa el original y elige un código digital. Se reutilizan las entradas de G34. El precio en bits no iguala las condiciones físicas.','G35. The sender has full access to the original. This test reuses G34 inputs. Matching bytes does not equate the sensing conditions.']
}
for(const study of ['wave','digital']){
  const entry=data[study],n=entry.choices[entry.initial].rows.length
  sets[study]=sets[study].map(v=>v.replace('80 ',String(n)+' '))
}
const fmt=(v,n=2)=>Number(v).toLocaleString(english?'en-US':'es-ES',{minimumFractionDigits:n,maximumFractionDigits:n})
const integer=v=>String(v).replace(/\B(?=(\d{3})+(?!\d))/g,'\u202f')
const pct=(v,n=2)=>(v>0?'+':'')+fmt(v,n)+' %'
const mean=arr=>arr.reduce((s,t)=>s+t,0)/arr.length
const classFor=v=>v>0?'good':v<0?'bad':''
function name(k){
  if(methods[k])return tr(...methods[k])
  if(k.startsWith('count'))return k.slice(5)+tr(' detecciones',' detections')
  if(k.startsWith('v'))return 'V = '+fmt(Number('0.'+k.slice(1)),k.length-1)
  return k
}
function node(tag,text='',cls=''){
  const x=document.createElement(tag)
  x.textContent=text
  if(cls)x.className=cls
  return x
}
function opts(select,items,value){
  select.replaceChildren(...items.map(([v,label])=>new Option(label,v,false,v===value)))
}
function color(id,text,cls){
  const field=$(id)
  field.textContent=text
  field.className=cls
}
function picture(lo,hi,v){
  const a=Math.min(lo,0),b=Math.max(hi,20)
  const pos=x=>38+440*(x-a)/(b-a)
  const f=x=>fmt(x,0)
  const c=v>=0?'#016450':'#aa371d'
  $('lineChart').innerHTML='<svg viewBox="0 0 518 68" role="img" aria-label="'+tr('Intervalo respecto a cero y a la meta del veinte por ciento','Interval relative to zero and the twenty percent target')+'">'+
    '<path d="M38 24 H478" stroke="#d8e1ed" stroke-width="4"/>'+
    [0,20].map(n=>'<path d="M'+pos(n)+' 5 V42" stroke="'+(n===0?'#51627c':'#04795e')+'" stroke-dasharray="4 3" stroke-width="2"/>'+
       '<text x="'+pos(n)+'" y="'+(n===20?65:48)+'" fill="#37516d" text-anchor="middle" font-size="17">'+f(n)+'%</text>').join('')+
    '<path d="M'+pos(lo)+' 24 H'+pos(hi)+'" stroke="'+c+'" stroke-width="6" stroke-linecap="round"/>'+
    '<circle cx="'+pos(v)+'" cy="24" r="8" fill="'+c+'" stroke="#fff" stroke-width="2"/></svg>'
}
function namesFor(record){return name(record.method)+' / '+name(record.control)}
const ids=Object.keys(sets)
let current=ids.includes(params.get('study'))?params.get('study'):'main'
let selected=data[current].initial
if(Object.hasOwn(data[current].choices,params.get('case')))selected=params.get('case')
let individual=[]

$('useMatch').checked=params.get('control')==='matched'
const active=c=>$('useMatch').checked&&c.matched?c.matched:c
function modeList(){
  const entry=data[current],choices=entry.choices,rec=choices[selected]
  const multi=entry.type==='rates'
  $('bitControl').hidden=!multi
  if(!multi){
    opts($('mode'),Object.entries(choices).map(([k,q])=>[k,namesFor(q)]),selected)
  } else {
    opts($('mode'),['field','group','sparse','packet','ideal','none'].map(k=>[k,name(k)]),rec.method)
    const keys=Object.keys(choices).filter(k=>choices[k].method===rec.method)
    const label=k=>k.endsWith('1')?'1 bit':Number(k.slice(-1))+' bits'
    opts($('bits'),keys.sort((x,y)=>Number(x.slice(-1))-Number(y.slice(-1))).map(k=>[k,label(k)]),selected)
  }
}
function curves(entry,record){
  const many=entry.type==='rates'&&['field','sparse','group'].includes(record.method)
  $('curve').hidden=!many
  if(!many)return
  let minimum=null,protectedMin=null,down=[]
  const all=entry.choices,m=record.method
  $('rates').replaceChildren()
  for(let j=1;j<=9;j++){
    let k=m+j,o=all[k]
    const b=node('button')
    b.append(node('span',j+' '+(j===1?'bit':'bits')))
    if(!o){
      b.append(node('strong',tr('No cabe','No fit')))
      b.disabled=true
    }else{
      let [v,lo]=active(o).interval
      if(v>=20&&minimum===null)minimum=j
      if(active(o).sim&&lo>=20&&protectedMin===null)protectedMin=j
      if(all[m+(j-1)] && v<active(all[m+(j-1)]).interval[0]-1e-9)down.push(j)
      b.append(node('strong',pct(v,1),classFor(v)))
      b.setAttribute('aria-pressed',String(k===selected))
      b.onclick=()=>{selected=k;draw();$('rates').children[j-1].focus({preventScroll:true})}
    }
    $('rates').append(b)
  }
  const bit=v=>v===null?tr('ninguno','none'):v+' '+(v===1?'bit':'bits')
  $('threshold').textContent=tr('Primer cruce','First crossing')+' · '+bit(minimum)
  let msg=tr('Primer cruce con banda simultánea','First crossing with simultaneous band')+' · '+bit(protectedMin)+'. '
  if(record.control==='matched')msg=tr('Intervalos individuales sin ajuste por buscar el mejor coste. ','Individual intervals do not adjust for scanning multiple costs. ')
  msg+=m==='field'?tr('Con un bit individual no caben las tres posibles lecturas. ','One field bit cannot cover three possible readings. '):
    tr('Los bits son un promedio por bloque. ','Rates are averages per block. ')
  if(down.length)msg+=tr('El resultado retrocede al pasar a ','It gets worse when moving to ')+down.join(', ')+tr(' bits.',' bits.')
  $('rateNote').textContent=msg
}
function draw(){
  modeList()
  const entry=data[current],primary=entry.choices[selected],c=active(primary)
  $('alternate').hidden=!primary.matched
  $('controlNote').textContent=c.control==='matched'?
    tr('Con un bit por bloque la máscara ocuparía todo el presupuesto. El control no recibe pistas. A nueve bits el control reducido ya no incluye la reserva original.','At one bit per block the mask would use the entire budget. The control gets no hints. At nine bits the reduced control omits the original reservation.') :
    tr('El control principal siempre lee 1 638 bloques exactos y cuesta 18 633 bytes adicionales.','The main control always reads 1,638 exact blocks and costs 18,633 extra bytes.')
  const [v,lo,hi]=c.interval
  individual=c.rows.map(([id,label,group,x,y])=>({id,label,group,x,y,value:100*(y-x)/y}))
  const n=individual.length
  const reductions=individual.map(x=>x.value).sort((a,b)=>a-b)
  const median=(reductions[(n-1)>>1]+reductions[n>>1])/2
  const better=reductions.filter(k=>k>0).length
  const tied=reductions.filter(k=>k===0).length
  $('explain').textContent=c.control==='matched'?
    tr('El control de bordes reduce sus preguntas según el presupuesto de cada fila. La banda simultánea se reserva para la comparación principal.','The edge baseline reduces queries to fit the budget of each row. The simultaneous band applies to the main comparison only.') : tr(...explanations[current])
  color('amount',pct(v),classFor(v))
  $('formula').textContent=tr('MSE de ','MSE from ')+fmt(mean(individual.map(r=>r.y)))+tr(' a ',' to ')+fmt(mean(individual.map(r=>r.x)))
  color('median',pct(median),classFor(median))
  $('byImage').textContent=tr('Media de porcentajes','Mean of percentages')+' · '+pct(mean(reductions))
  $('wins').textContent=better+' / '+n
  const reached=individual.filter(r=>5*r.x<=4*r.y).length
  $('cross').textContent=tr(reached+' alcanzan el 20 % · '+tied+' empates',reached+' reach 20% · '+tied+' ties')
  $('confidence').textContent=c.sim?tr('Banda simultánea aproximada del 95 %','Approximate 95% simultaneous band'):tr('Intervalo emparejado del 95 %','Paired 95% interval')
  $('range').textContent=pct(lo)+tr(' a ',' to ')+pct(hi)
  picture(lo,hi,v)
  const d=$('decision')
  let head,body
  if(lo>=20){
    head=tr('El límite inferior alcanza el 20 %.','The lower bound reaches 20%.')
    body=tr('La evidencia sostiene la meta en esta comparación. Aún puede haber pérdidas por foto.','The data support the target for this comparison. Some photos may still lose detail.')
  }else if(hi<20){
    head=tr('La meta queda por encima del intervalo.','The target is above the interval.')
    body=tr('Esta prueba aporta evidencia en contra de alcanzar el 20 % en esta comparación.','This comparison provides evidence against a 20% reduction.')
  }else{
    head=v>=20?tr('Cruza en la media, con incertidumbre.','The mean crosses, with uncertainty.'):tr('La media no alcanza el 20 %.','The mean falls short of 20%.')
    body=tr('El intervalo incluye el 20 %. La muestra no permite decidir si se sostiene.','The interval includes 20%. This sample cannot settle whether the target holds.')
  }
  if(c.control==='matched')body+=tr(' Este intervalo solo cubre el ajuste elegido.',' This interval only covers the selected setting.')
  if(entry.sensitivity && c.control==='edge' && ['wave','full'].includes(c.method)){
    const q=entry.sensitivity[c.method+'_vs_edge']
    if(q){
      body+=tr(' Al agrupar por crédito de autor, el intervalo exploratorio es ',' An exploratory interval by author credit is ')+pct(q.low,3)+tr(' a ',' to ')+pct(q.high,3)+'.'
      if(q.low<20&&lo>=20){
        head=tr('Supera el 20 % por foto, con un límite sensible al agrupamiento.','The image-based bound reaches 20%, but grouping matters.')
        body=tr('El análisis registrado por foto supera la meta. Al agrupar fotos del mismo crédito, el intervalo exploratorio va de ','The registered image-level analysis meets the target. Grouping images under the same credit gives an exploratory interval of ')+pct(q.low,3)+tr(' a ',' to ')+pct(q.high,3)+'.'
      }
    }
  }
  const fragile=entry.sensitivity?.[c.method+'_vs_edge']?.low<20&&c.control==='edge'
  d.className=lo>=20&&!fragile?'good':hi<20?'bad':''
  d.replaceChildren(node('strong',head),document.createTextNode(body))
  const pp=$('price')
  pp.replaceChildren(node('span',tr('Primera lectura común · 61 440 B','Common observation · 61,440 B')),
    node('strong',name(c.method)+' · +'+integer(c.cost)+' B'),node('strong',name(c.control)+' · +'+integer(c.other)+' B'))
  if(c.method==='ideal')pp.append(node('span',tr('Este canal omite el ruido de transmisión.','This channel assumes no transmission noise.')))
  if(current==='wave'){
    let physical={paid_wave:3440640,paid_equal_light:58720256,oracle:0}[c.method]
    if(physical===undefined)physical=14336*(c.method.startsWith('count')?Number(c.method.slice(5)):4096)
    pp.append(node('span',physical?integer(physical)+tr(' detecciones esperadas por realización.',' expected detections per run.'):tr('Proporciones exactas disponibles.','Exact proportions available.')))
  }
  if(current==='digital'&&['wave','classic'].includes(c.control))pp.append(node('span',tr('El control simula 58 720 256 detecciones por realización.','The control simulates 58,720,256 detections per run.')))
  if(primary.allocation){
    const a=primary.allocation
    pp.append(node('small',
      tr('Método en bits extra. Mensaje ','Method in extra bits. Payload ')+integer(a.payload_bits)+
      tr(' · relleno transmitido ',' · transmitted padding ')+integer(a.transmitted_reserve)+
      tr(' · alineación ',' · alignment ')+integer(a.alignment_bits)+
      tr(' · presupuesto ',' · budget ')+integer(a.reserved_bits)+
      tr(' · espacio sin datos ',' · space without data ')+integer(a.unused_bits)))
  }
  curves(entry,c)
  $('lineInfo').textContent=namesFor(c)+'. '+tr('Las barras usan la misma escala a ambos lados del cero. El orden no cambia la media.','Bars use the same scale either side of zero. Sorting does not change the mean.')
  if(entry.links)$('lineInfo').textContent+=tr(' Cada identificador abre la ficha de la imagen en Wikimedia Commons.',' Each identifier opens the image record on Wikimedia Commons.')
  const more=node('a',tr('Método y criterios de refutación','Method and falsification criteria'))
  more.href='https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/'+docs[current]+(english?'#english':'')
  $('source').replaceChildren(more,document.createTextNode(' · '+tr('El MSE es el promedio de errores al cuadrado en RGB de 8 bits.','MSE averages squared differences in 8-bit RGB.')))
  sortTable()
}
function sortTable(){
  const sort=$('order').value
  individual.sort((a,b)=>sort==='source'?(a.group+a.label).localeCompare(b.group+b.label):
    sort==='points'?(b.y-b.x)-(a.y-a.x):sort==='harm'?(a.y-a.x)-(b.y-b.x):
    (a.value-b.value)*(sort==='asc'?1:-1)||a.label.localeCompare(b.label))
  const top=Math.max(1,...individual.map(r=>Math.abs(r.value)))
  $('individual').replaceChildren(...individual.map(({id,label,group,x,y,value})=>{
    const row=node('tr'),cls=classFor(value)
    const track=node('div','','track '+cls),bar=node('i')
    const w=Math.abs(value)/top*50
    bar.style.width=w+'%'
    bar.style.left=(value<0?50-w:50)+'%'
    track.append(bar)
    const cell=node('td')
    cell.append(track)
    const cells=[node('td',label),node('td',english?group==='gb82'?'GB82':group:groups[group]||group),
      node('td',fmt(y)),node('td',fmt(x)),node('td',pct(value),cls),cell]
    cells[2].dataset.short=tr('Control','Control')
    cells[3].dataset.short=tr('Método','Method')
    cells[4].dataset.short=tr('Reducción','Reduction')
    const link=data[current].links?.[id]
    if(link){
      const anchor=node('a',label)
      anchor.href=link;anchor.target='_blank';anchor.rel='noopener noreferrer'
      anchor.title=tr('Abrir crédito y licencia en Wikimedia Commons','View the credit and licence on Wikimedia Commons')
      cells[0].replaceChildren(anchor)
    }
    row.append(...cells)
    return row
  }))
  const region=document.querySelector('.sheet')
  region.scrollTop=0
}
function csv(){
  const c=active(data[current].choices[selected])
  const lines=['study,comparison,id,scene,category,method,control,mse_method,mse_control,reduction_pct,initial_bytes,extra_method,extra_control,interval_low_pct,interval_high_pct,simultaneous']
  for(const r of individual){
    const v=[current,selected,r.id,r.label,r.group,c.method,c.control,r.x,r.y,r.value,61440,c.cost,c.other,c.interval[1],c.interval[2],c.sim]
    lines.push(v.map(s=>'"'+String(s).replaceAll('"','""')+'"').join(','))
  }
  const url=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/csv;charset=utf-8'}))
  const a=node('a')
  a.href=url;a.download='VIDA-'+current+'-'+selected+'-'+c.control+'.csv';a.click()
  setTimeout(()=>URL.revokeObjectURL(url),5000)
}
function translate(){
  document.documentElement.lang=english?'en':'es'
  document.title=tr('Resultados','Results')+' · V.I.D.A. Forge'
  $('lang').textContent=tr('English','Español')
  $('lang').lang=tr('en','es')
  original.forEach((v,k)=>k.textContent=tr(v,k.dataset.en))
  attributes.forEach((v,k)=>k.setAttribute('aria-label',tr(v,k.dataset.aria)))
  opts($('study'),ids.map(i=>[i,tr(...sets[i])]),current)
  draw()
}
$('lang').onclick=()=>{english=!english;translate()}
$('useMatch').onchange=draw
$('study').onchange=e=>{$('useMatch').checked=false;current=e.target.value;selected=data[current].initial;draw()}
$('mode').onchange=e=>{
  const entry=data[current],m=e.target.value
  if(entry.type==='rates'){
    const bit=Number(selected.slice(-1))
    selected=m==='none'?'none0':m==='packet'||m==='ideal'?m+'1':m+Math.max(bit,m==='field'?2:1)
  }else selected=m
  draw()
}
$('bits').onchange=e=>{selected=e.target.value;draw()}
$('order').onchange=sortTable
$('export').onclick=csv
translate()
