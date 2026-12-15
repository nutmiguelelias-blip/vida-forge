'use strict'
const byId = id => document.getElementById(id)
let en=new URLSearchParams(location.search).get('lang')==='en'
const t=(es,english)=>en?english:es
const format=(x,n=2)=>x.toLocaleString(en?'en-US':'es-MX',{maximumFractionDigits:n,minimumFractionDigits:0,useGrouping:false}).replace('.',en?'.':',')
const original=new Map([...document.querySelectorAll('[data-en]')].map(el=>[el,el.textContent]))
const aria=new Map([...document.querySelectorAll('[data-aria]')].map(el=>[el,el.getAttribute('aria-label')]))
const letters='ABCD'
const D=Decide
let answer='int',position=0
let scene=3,plan='adaptive',chosen=0,steps=[]

function pressed(el,x){el.setAttribute('aria-pressed',String(x))}
function el(tag,css,text){
  const node=document.createElement(tag)
  node.className=css
  if(text!=null)node.textContent=text
  return node
}
function paint(cell,x){
  // Oscuro significa cero. Escala visual común para cada juego.
  const mix=Math.max(0,Math.min(1,x))
  const dark=[17,37,85],light=[230,239,255]
  const v=dark.map((k,i)=>Math.round(k+(light[i]-k)*mix))
  cell.style.backgroundColor='rgb('+v.join(',')+')'
  cell.style.color=mix<.48?'white':'#081835'
}
function board(target,pixels,ratio=2){
  target.replaceChildren(...pixels.map(n=>{
    const cell=el('div','square',format(n))
    paint(cell,ratio===1?n:Math.sqrt(n/5))
    return cell
  }))
}
function notify(target,kind,title,detail,mark){
  target.className='note '+kind
  const glyph=el('span','icon',mark)
  glyph.setAttribute('aria-hidden','true')
  const body=el('div','')
  body.append(el('strong','',title),el('span','',detail))
  target.replaceChildren(glyph,body)
}
function initWitnesses(){
  D.four.forEach((x,i)=>{
    const root=el('div','witness')
    const plot=el('div','grid')
    board(plot,x)
    const value=el('div','error')
    const label=el('div','line')
    label.append(el('strong',''),el('span','status'))
    const track=el('div','track')
    track.append(el('i',''))
    value.append(label,track)
    const button=el('button','')
    button.addEventListener('click',()=>{
      selectInteger(D.integers.findIndex(v=>D.equals(v,x)))
    })
    root.append(el('b','',letters[i]),plot,value,button)
    byId('trials').append(root)
  })
}
function selectInteger(k){
  position=(k+D.integers.length)%D.integers.length
  answer='int'
  showRound()
}
function showRound(){
  const x=answer==='int'?D.integers[position]:answer==='base'?D.base:D.projection
  const s=D.stats(x)
  document.querySelectorAll('[data-mode]').forEach(bt=>pressed(bt,bt.dataset.mode===answer))
  board(byId('board'),x)
  byId('sum').textContent=format(s.total)
  const op=s.upper<s.lower?' < ':s.upper===s.lower?' = ':' > '
  const row=byId('cmp')
  row.textContent=format(s.upper)+op+format(s.lower)
  row.append(el('small',s.valid?'good':'bad',s.valid?t('Cumple','Pass'):t('Hay empate','Tied')))
  byId('worst').textContent=format(s.worst)
  byId('valid').textContent=s.valid?t('2 de 2 pistas','2 of 2 clues'):t('1 de 2 pistas','1 of 2 clues')
  byId('valid').className='status '+(s.valid?'good':'bad')
  byId('sample').value=String(position+1)
  const message=answer==='int'?t('Respuesta entera '+(position+1)+' de 51','Integer answer '+(position+1)+' of 51'):
    t('Mueve el control para probar los 51 enteros','Move the slider to try all 51 answers')
  byId('counter').textContent=message
  byId('sample').setAttribute('aria-valuetext',message)
  for(const [i,line] of [...byId('trials').children].entries()){
    const error=s.errors[i],kind=error>1?'bad':error===1?'even':'good'
    const val=line.querySelector('.error')
    val.className='error '+kind
    val.querySelector('strong').textContent=format(error)
    val.querySelector('.status').textContent=error>1?t('Sube','Higher'):error===1?t('Igual','Same'):t('Baja','Lower')
    val.querySelector('i').style.width=(100*error/Math.max(s.worst,2))+'%'
    const button=line.querySelector('button')
    button.textContent=t('Usar','Use')+' '+letters[i]
    pressed(button,D.equals(x,D.four[i]))
  }
  if(answer==='base'){
    notify(byId('outcome'),'',t('La primera propuesta empata las filas.','The starting picture ties both rows.'),
      t('Pulsa Decimales para que la fila de abajo sume más.','Try Decimals to make the bottom row add up to more.'),'=')
  }else if(answer==='float'){
    notify(byId('outcome'),'good',t('El error baja de 1 a 0,75 en los cuatro.','Error falls from 1 to 0.75 for all four.'),
      t('Si redondeas al entero más cercano pierdes la segunda pista.','Rounding to the nearest integer loses the second clue.'),'✓')
  }else{
    notify(byId('outcome'),'bad',t('Cumple las pistas. El error sube en '+s.harmed+' de 4.','Both clues fit. Error rises for '+s.harmed+' of 4.'),
      t('Prueba Decimales y compara los cuatro errores.','Try Decimals and compare the four errors.'),'↗')
  }
}

// El historial contiene únicamente la pregunta elegida y la respuesta del sensor.
function reset(){
  chosen=0
  steps=[]
  showGame()
}
function makeLabels(){
  const name=trial=>{
    const q=trial.T
    const error=t('error ','error ')+trial.error
    const change=trial.cut==='0'?'':t('recambio ','reset ')+trial.cut
    const turn=trial.turn_if_no_cut==='0'?'':t('giro ','turn ')+trial.turn_if_no_cut
    const mode=[change,turn].filter(Boolean).join(' + ')||t('sin cambio','static')
    return [String(q)+' '+(q===1?t('turno','step'):t('turnos','steps')),error,mode].join(' · ')
  }
  byId('scenario').replaceChildren(...D.questions.map((trial,i)=>{
    const option=el('option','',name(trial))
    option.value=i
    return option
  }))
  byId('scenario').value=String(scene)
}
function act(y){
  const next=D.inspect(D.questions[scene],steps,plan,chosen).next
  if(next===null)return
  steps.push({index:next,answer:y})
  showGame()
}
function showGame(){
  const trial=D.questions[scene]
  const state=D.inspect(trial,steps,plan,chosen)
  const finish=state.next===null
  const i=steps.length
  for(const b of document.querySelectorAll('[data-plan]'))pressed(b,b.dataset.plan===plan)
  const places=t(['arriba a la izquierda','arriba a la derecha','abajo a la izquierda','abajo a la derecha'],
    ['top left','top right','bottom left','bottom right'])
  byId('step').textContent=finish?t('Fin','Done'):t('Turno ','Step ')+(i+1)+' / '+trial.T
  byId('question').textContent=finish?t('Ya no quedan preguntas.','All questions used.'):
    t('¿Está encendida la casilla ','Is tile ')+letters[state.next]+t('?',' on?')
  byId('gameHelp').textContent=finish?t('Puedes deshacer la última lectura.','You can undo the last reading.'):
    plan==='manual'?t('Toca una casilla y da una lectura.','Pick a tile, then a reading.'):t('Elige una lectura posible.','Choose a possible reading.')
  byId('no').disabled=finish
  byId('yes').disabled=finish
  byId('undo').disabled=!steps.length
  for(let j=0;j<4;j++){
    const on=j===state.next,p=state.marginal[j],pct=format(100*p,1)+' %'
    const tile=byId('tile'+j)
    tile.className='square tile'+(on?' target':'')
    tile.disabled=plan!=='manual'||finish
    pressed(tile,on)
    tile.setAttribute('aria-label',letters[j]+', '+places[j]+', '+pct)
    tile.replaceChildren(el('small','',letters[j]),document.createTextNode(pct))
    paint(tile,p)
  }
  byId('history').replaceChildren(...steps.map(s=>el('span','',letters[s.index]+' → '+s.answer)))
  if(!steps.length)byId('history').append(el('small','sub',t('Todavía sin lecturas','No readings yet')))
  byId('path').textContent=finish?t('Después de la última lectura','After the final reading'):
    t('Antes de la pregunta ','Before question ')+(i+1)
  const top=Math.max(...state.prob)
  byId('prob').replaceChildren(...D.draws.map((d,k)=>{
    const v=state.prob[k]
    const item=el('div','state'+(top>1/6+1e-8&&Math.abs(top-v)<1e-10?' leader':''))
    const matrix=el('div','grid')
    board(matrix,d,1)
    const bar=el('div','track')
    const fill=el('i','')
    fill.style.width=100*v+'%'
    bar.append(fill)
    item.append(matrix,el('strong','',format(v*100,2)+' %'),bar)
    return item
  }))
  byId('stepRisk').textContent=t('Error esperado ahora · ','Expected error now · ')+format(state.risk,6)
  const a=D.fraction(trial.fixed),b=D.fraction(trial.adaptive)
  byId('fixedRisk').textContent=format(a,6)
  byId('adaptRisk').textContent=format(b,6)
  const pct=format(100*(a-b)/a,3)
  byId('advantage').textContent=a===b?t('Empatan al promediar todas las respuestas posibles.','The plans tie across all possible responses.'):
    t('El plan adaptativo reduce el error esperado un '+pct+' % al promediar todos los casos.',
      'The adaptive plan reduces expected error by '+pct+'% across all cases.')
  const T=trial.T
  const cap=T+' '+(T===1?t('bit de respuesta','answer bit'):t('bits de respuesta','answer bits'))
  notify(byId('bud'),'',cap+t(' por bloque',' per block'),
    t('Si hay que indicar también las casillas, el total sube a '+3*T+' bits. La foto de un bit medio usa otro protocolo.',
      'Sending the tile addresses too takes the total to '+3*T+' bits. The one-bit photo test uses a separate protocol.'),'↔')
}
function tab(){
  const game=location.hash==='#preguntar'
  byId('game').hidden=!game
  byId('cut').hidden=game
  pressed(byId('tCut'),!game)
  pressed(byId('tGame'),game)
}
function translate(){
  document.documentElement.lang=en?'en':'es'
  document.title=t('Cuatro casillas','Four tiles')+' · V.I.D.A. Forge'
  byId('language').textContent=t('English','Español')
  byId('language').lang=t('en','es')
  original.forEach((s,e)=>e.textContent=t(s,e.dataset.en))
  aria.forEach((s,e)=>e.setAttribute('aria-label',t(s,e.dataset.aria)))
  makeLabels()
  showRound()
  showGame()
}
byId('language').onclick=()=>{en=!en;translate()}
byId('next').onclick=()=>selectInteger(position+(answer==='int'?1:0))
byId('prev').onclick=()=>selectInteger(position-1)
byId('sample').oninput=e=>selectInteger(Number(e.target.value)-1)
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>{answer=b.dataset.mode;showRound()}
for(const b of document.querySelectorAll('[data-plan]'))b.onclick=()=>{if(plan!==b.dataset.plan){plan=b.dataset.plan;reset()}}
for(let j=0;j<4;j++){
  const tile=el('button','square tile')
  tile.id='tile'+j
  tile.onclick=()=>{chosen=j;showGame()}
  byId('playing').append(tile)
}
byId('no').onclick=()=>act(0)
byId('yes').onclick=()=>act(1)
byId('clear').onclick=reset
byId('undo').onclick=()=>{steps.pop();showGame()}
byId('scenario').onchange=e=>{scene=Number(e.target.value);reset()}
byId('tGame').onclick=()=>{location.hash='preguntar';tab()}
byId('tCut').onclick=()=>{location.hash='redondear';tab()}
addEventListener('hashchange',tab)
initWitnesses()
translate()
tab()
