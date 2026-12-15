// Solo dos enteros pasan al decodificador. El bloque original sirve después para calificar.
(() => {
"use strict"
const $ = id => document.getElementById(id)
const dictionary = {
  ticket: ["Ficha", "Ticket"], home: ["Laboratorio", "Lab"],
  title: ["Cuatro píxeles. Dos lecturas.", "Four pixels. Two readings."],
  levels: ["Niveles", "Levels"],
  intro: ["El sensor suma los cuatro píxeles. Luego multiplica cada uno por un peso y vuelve a sumar. Cambia una sola unidad del último peso para ver cuándo dos originales distintos se vuelven indistinguibles.",
          "The sensor adds four pixels. Then it multiplies each by a weight and adds them again. Change the last weight by one to see when two different originals become indistinguishable."],
  less:["Un peso menos", "One unit short"], good:["Peso mínimo", "Minimum weight"],
  noise:["Ruido ±1", "Noise ±1"], sum:["Suma alterada", "Wrong sum"],
  dual:["Ambas ±1","Both ±1"], sumLabel:["Error añadido a la suma de A","Error added to the sum of A"],
  first:["Suma", "Sum"], next:["Ponderada", "Weighted"], source:["Original", "Original"],
  weights:["Pesos por filas", "Weights in row order"], noiseLabel:["Error añadido a la segunda lectura de A", "Error added to the second reading of A"],
  try:["Prueba tú", "Try it"], how:["¿Por qué funciona?", "Why does it work?"],
  howText:["Los pesos separan los resultados que comparten suma. Si el error permitido es una unidad, hacen falta tres unidades de distancia para que los intervalos no se toquen. En «Ambas ±1» se guarda además información sobre la suma.",
    "The weights separate results sharing the same sum. If a one-unit error is allowed, a gap of three keeps the possible readings apart. In “Both ±1” we also encode information about the sum."],
  case:["Sin lectura extra  /  64 bloques", "No extra reading  /  64 blocks"],
  cardTitle:["Dos luces encendidas", "Two lights on"],
  count:["originales compatibles", "compatible originals"], limit:["de ficha para distinguirlos", "of side information to tell them apart"],
  mix:["Otra disposición", "Another arrangement"],
  bitsNote:["Si ya conoces la suma 2 en cada bloque, guardar las opciones juntas cuesta 166 bits. Guardarlas por separado cuesta 192. La ficha conjunta ocupa 21 bytes con el relleno final.",
            "If sum 2 is already known for every block, storing choices together needs 166 bits. Separate indices need 192. The joint ticket occupies 21 bytes after padding."],
  scope:["Simulación entera con rango suficiente. Ninguna cámara física se ha probado aquí.",
         "Integer simulation with enough range. No physical camera was tested here."],
  proof:["Leer la demostración ↗", "Read the proof ↗"],
  returned:["Bloque que devuelve el inversor para A","Decoder output for A"],
  caption:["Lecturas posibles", "Possible readings"]
}
let en = 0, mode = "less", pattern = 2
const say = (es,eng) => en ? eng : es
const t = key => dictionary[key][en]
const show = n => n.toLocaleString(en ? "en-US" : "es-MX")
const showBlock = x => "[" + x.join(", ") + "]"
const sum = x => x.reduce((a,b)=>a+b,0)
const dot = (x,w) => sum(x.map((v,i)=>v*w[i]))
const mix = [[0,0,1,1],[0,1,0,1],[0,1,1,0],[1,0,0,1],[1,0,1,0],[1,1,0,0]]

// Para los dos tamaños del ejemplo, p es su propio inverso módulo n.
function recover(total, reading, m, e) {
  const p = m === 1 ? 1 : 127, n = m+1, q = n*n - p*(m-p)
  const y = Math.floor((reading+e)/(2*e+1))
  const lo = Math.max(0, Math.ceil((y-p*total-(n-p)*m)/(q-p)))
  const hi = Math.min(m, Math.floor((y-p*total+p*m)/(q-p)))
  for (let d=lo; d<=hi; d++) {
    const r = y-q*d
    const b = ((p*r)%n+n)%n, c = (r-p*b)/n, a=total-b-c-d
    if ([a,b,c,d].every(v=>Number.isInteger(v)&&v>=0&&v<=m)) return [a,b,c,d]
  }
  return null
}
function twoReadings(total,reading,m){
  if(m===1){
    const choices=[]
    for(let i=0;i<16;i++){
      const x=[i>>3,(i>>2)&1,(i>>1)&1,i&1]
      if(Math.abs(sum(x)-total)<=1 && Math.abs(dot(x,[9,15,18,21])-reading)<=1)choices.push(x)
    }
    return choices.length===1?choices[0]:null
  }
  const combined=Math.floor((reading+1)/3)
  const v=Math.floor((combined-total+1)/3)
  return recover(combined-3*v,v,m,0)
}
function tile(id, block, m) {
  $(id).replaceChildren(...block.map(v => {
    const cell = document.createElement("div"), gray = v*255/m
    cell.style.backgroundColor = "rgb("+[gray,gray,gray].join(",")+")"
    cell.style.color = gray>=128 ? "#111" : "#fff"
    cell.textContent = v
    return cell
  }))
}
function lights() {
  $("lights").setAttribute("aria-label", say("Las seis disposiciones","Six arrangements"))
  $("lights").replaceChildren(...mix.map((x,i) => {
    const b = document.createElement("button")
    b.setAttribute("aria-label",showBlock(x))
    b.setAttribute("aria-pressed", i===pattern)
    b.title = showBlock(x)
    x.forEach(v=>{
      const pixel = document.createElement("i")
      if (!v) pixel.className="dark"
      b.append(pixel)
    })
    b.onclick=()=>{pattern=i;lights();$("lights").children[i].focus({preventScroll:true})}
    return b
  }))
  $("cardIntro").textContent = say("Elige una cuadrícula. ","Pick a grid. ")+showBlock(mix[pattern])+
    say(" suma 2. Las seis opciones dan la misma suma y cada bloque puede elegir cualquiera.",
        " sums to 2. All six options give the same sum, and each block may take any one of them.")
}
function draw() {
  const m=Number($("level").value), A=m===1 ? [0,1,1,0] : [0,1,192,0]
  const B=m===1 ? [1,0,0,1] : [192,0,0,1]
  const dual=mode==="dual", e=mode==="noise"||dual?1:0
  const jitter=e ? Number($("delta").value):0
  const first=dual?Number($("offset").value):mode==="sum"?1:0
  const weights=dual?(m===1?[9,15,18,21]:[3,1146,2307,443523]):(m===1 ? [0,1,2,4]:[0,127,256,49280]).map(v=>v*(2*e+1))
  if(mode==="less") weights[3]--
  const sA=sum(A)+first, sB=sum(B)
  const zA=dot(A,weights)+jitter, zB=dot(B,weights)
  const same=sA===sB && zA===zB
  const result=mode==="less"?null:dual?twoReadings(sA,zA,m):recover(sA,zA,m,e)
  const exact=result!==null && result.every((v,i)=>v===A[i])
  for(const b of $("choices").children) b.setAttribute("aria-pressed",b.value===mode)
  tile("gridA", A,m);tile("gridB",B,m)
  $("aTitle").textContent=$("bTitle").textContent=t("source")
  for (const [k,v] of Object.entries({sA,sB,zA,zB})) $(k).textContent=show(v)
  $("equal").textContent=same?"=":"≠"
  $("equal").className=same?"":"separate"
  $("noiseBar").hidden=!e
  $("sumBar").hidden=!dual
  $("fault").textContent=(first>0?"+":"")+first
  $("perturb").textContent=(jitter>0?"+":"")+jitter
  $("mask").textContent=showBlock(weights)
  $("formula").textContent="A → "+A.map((v,i)=>v+"×"+show(weights[i])).join(" + ")+
    (jitter ? (jitter>0?" + ":" − ")+Math.abs(jitter):"")+" = "+show(zA)
  const text = (label,title,why,tryText) => {
    $("badge").textContent=label
    $("finding").textContent=title
    $("why").textContent=why
    $("tryText").textContent=tryText
  }
  $("outcome").dataset.state=mode==="less"?"collision":(exact?"success":"error")
  if(mode==="less"){
    text(say("Dos respuestas posibles","Two possible answers"),
      say("El sensor ve lo mismo","The readings match"),
      say("Los dos bloques dan ","Both blocks give ")+show(sA)+say(" y "," and ")+show(zA)+
      say(". Con esos datos, elegir A o B sería adivinar.",". Given those data, selecting A or B would be a guess."),
      say("Pulsa «Peso mínimo». Solo cambia el último peso.","Select “Minimum weight”. Only the last weight changes."))
  } else if(mode==="good"){
    text(say("Recuperación exacta","Exact recovery"),
      say("Una unidad los separa","One unit sets them apart"),
      say("Ahora las segundas lecturas difieren en uno. Estos pesos permiten distinguir los ","The weighted readings now differ by one. These weights distinguish all ")+show((m+1)**4)+
      say(" bloques posibles si ambas lecturas son exactas."," possible blocks if both readings are exact."),
      say("Activa «Ruido ±1» para ver cuánto cuesta dar margen al error.","Select “Noise ±1” to see the cost of tolerating error."))
  } else if(dual){
    const allowed=Math.abs(jitter)<=1
    const range=m===255
      ? say("El segundo canal codifica también la suma. Pagar ese margen requiere 37 bits en dos campos. Esta máscara es suficiente, aunque podría haber otra con pesos menores.",
            "The second reading also encodes the sum. That margin needs 37 bits in two fields. This mask is sufficient, though smaller weights may exist.")
      : say("En dos niveles bastan los pesos 9, 15, 18 y 21. Se probaron todas las combinaciones de peso máximo inferior y todas admiten alguna confusión.",
            "At two levels, weights 9, 15, 18 and 21 suffice. Every smaller maximum weight was ruled out by a collision.")
    text(allowed?say("Dos errores protegidos","Two errors covered"):say("Fuera de la garantía","Outside the bound"),
      exact?say("Regresó el original","The original came back"):result?say("Otro bloque","Different block"):say("Lectura incompatible","Incompatible reading"),
      range,
      say("Varía las dos lecturas entre −1 y +1. El resultado seguirá siendo A.","Vary both readings between −1 and +1. The result stays A."))
  } else if(mode==="noise"){
    const allowed=Math.abs(jitter)<=1
    text(allowed ? say("Dentro de la garantía","Within the bound") : say("Fuera de la garantía","Outside the bound"),
      allowed ? say("Tres unidades de margen","A three-unit gap") :
          exact ? say("Acertó sin garantía","Correct, without a guarantee") :
          result ? say("Devolvió otro bloque","A different block came back") : say("Lectura imposible","Impossible measurement"),
      say("Para A se permiten ","A can give ")+show(dot(A,weights)-1)+"–"+show(dot(A,weights)+1)+
      say(". Para B se permiten ",". B can give ")+show(zB-1)+"–"+show(zB+1)+
      say(". La suma sigue siendo exacta.",". The sum is still exact."),
      say("Lleva el error a +2. La lectura de A entra en la zona reservada a B.","Set the error to +2. The reading from A falls inside the range for B."))
  } else {
    text(say("Fallo silencioso","Silent failure"),say("La suma también importa","The sum matters too"),
      say("La suma real de A es ","The true sum of A is ")+show(sum(A))+say(" y enviamos "," and we sent ")+show(sA)+
      say(". La segunda lectura es correcta. El inversor devuelve otro bloque válido.",". The second reading is correct. The decoder returns another valid block."),
      say("Pulsa «Ambas ±1» para proteger también la suma.","Select “Both ±1” to protect the sum too."))
  }
  const caption=document.createElement("span"),value=document.createElement("b")
  caption.textContent=mode==="less"?say("Respuesta honesta","Honest answer"):t("returned")
  value.textContent=mode==="less"?say("Indeterminada","Undetermined"):result?showBlock(result):"—"
  $("recap").replaceChildren(caption,value)
}
function translate(){
  document.documentElement.lang=en?"en":"es"
  document.title=t("title")+" · V.I.D.A. Forge"
  $("lang").textContent=en?"ES":"EN"
  document.querySelectorAll("[data-t]").forEach(x=>x.textContent=t(x.dataset.t))
  $("proof").href="https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/"+(en?"MEASUREMENTS":"MEDICIONES")+".md"
  lights();draw()
}
$("lang").onclick=()=>{en=1-en;translate()}
$("level").onchange=draw
$("delta").oninput=draw
$("offset").oninput=draw
$("mix").onclick=()=>{pattern=(pattern+1)%6;lights()}
for(const b of $("choices").children) b.onclick=()=>{mode=b.value;$("delta").value="1";$("offset").value="1";draw()}
translate()
})()
