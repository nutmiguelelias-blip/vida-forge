// No se envían bytes ni nombres. El navegador solo descarga al tocar un enlace.
(() => {
"use strict"
const $=id=>document.getElementById(id)
let lang=0, mode="make", status="ready", answer=null, error="", cycle=0
const texts={
  title:["Ficha reversible","Reversible ticket"],
  intro:["Conserva la edición y una ficha para volver al archivo original. Comprueba la recuperación byte por byte antes de guardar nada.",
         "Keep the edit and a ticket to recover the original file. Check the round trip byte by byte before saving anything."],
  measure:["Medir","Measure"],compare:["Comparar","Compare"],
  private:["Solo en este dispositivo","On this device only"],
  make:["Crear ficha","Create ticket"],restore:["Recuperar original","Restore original"],
  makeHint:["Necesitas las dos versiones. Puedes usar fotos o cualquier otro archivo de hasta 64 MiB por versión.",
            "Use both versions. You can choose photos or any other file up to 64 MiB each."],
  restoreHint:["Elige la misma edición que usaste al crear la ficha portátil. Guardarla de nuevo, incluso sin cambios visibles, puede alterar los bytes.",
               "Choose the exact edit used to make the portable ticket. Even saving it again without visible changes may change the bytes."],
  one:["1. Original","1. Original file"],two:["2. Archivo editado","2. Edited file"],
  edit:["1. Archivo editado","1. Edited file"],file2:["2. Ficha portátil .vft","2. Portable .vft ticket"],
  busy:["Verificando…","Verifying…"],run:["Crear y verificar","Create and verify"],undo:["Verificar y recuperar","Verify and restore"],
  clear:["Limpiar","Clear"],warn:["La ficha es privada.","Keep the ticket private."],
  warnText:["Puede contener todo el original, incluidos datos que hayas ocultado. No está cifrada. Conserva una copia de seguridad.",
            "It can contain the entire original, including anything you redacted. It is unencrypted. Keep a backup."],
  exampleText:["Prueba con este reloj generado y su edición. El ejemplo usa los archivos de la galería.",
               "Try this generated clock and its edit. The demo uses the actual gallery files."],
  demo:["Probar con el reloj","Try the clock"],before:["Original","Original"],after:["Edición","Edit"],file:["Ficha","Ticket"],
  hash:["Huella SHA-256 del original","Original SHA-256 digest"],
  demoEdit:["Descargar la edición del ejemplo","Download the example edit"],
  footer:["La versión portátil trabaja con bytes y añade 112 bytes de estructura. Puede ocupar más que el original. Las huellas ayudan a detectar cambios. Para probar la procedencia, conserva una huella externa de confianza.",
          "The portable version works on bytes and adds 112 bytes of overhead. It may be larger than the original. Digests help detect changes. Retain an external trusted digest to check provenance."],
  instructions:["Formato y versión experimental de Python ↗","Format and experimental Python version ↗"],
  ready:["VFT1  /  Modo portátil","VFT1  /  Portable mode"],
  waiting:["Aún sin archivos","No files yet"],selected:["Listo para verificar","Ready to verify"],
  prepare:["Elige ambos archivos o prueba con el reloj. Verás cuánto ocupa cada versión y si la ficha permite recuperar el original completo.",
           "Choose both files or try the clock. Compare storage and check whether the ticket can recover the entire original."],
  prompt:["Al pulsar el botón comprobaremos las dos versiones aquí mismo.","Press the button to check both files locally."],
  partial:["Falta un archivo","One file missing"],working:["Comprobando los bytes","Checking file bytes"],
  patience:["Esta operación se procesa localmente y puede tardar unos segundos.","This runs locally and may take a few seconds."],
  ok:["Verificación superada","Verification passed"],okTitle:["Original recuperado","Original recovered"],
  okMsg:["El archivo recuperado coincide con la longitud y la huella de la ficha. Descarga los bytes verificados.",
         "The recovered file matches the ticket length and digest. Download the verified bytes."],
  made:["La ficha funciona","The ticket works"],
  madeMsg:["Descodificamos la ficha y comparamos todos los bytes con el original. Conserva la edición exacta junto a la ficha.",
           "We decoded the ticket and compared every byte to the original. Keep the exact edit alongside the ticket."],
  demoOk:["Reloj verificado","Clock verified"],
  demoInfo:["Recuperamos el reloj original con la ficha y la edición. Para repetir la prueba descarga ambas y selecciona «Recuperar original».",
            "The ticket and edit restored the clock. Download both and choose “Restore original” to repeat the test."],
  cost:["Tamaño total con edición y ficha","Total size with edit and ticket"],
  save:["Descargar ficha .vft","Download .vft ticket"],download:["Descargar original","Download original"],
  same:["Las versiones son idénticas.","The files are identical."],
  error:["Verificación interrumpida","Verification stopped"],
  errorTitle:["Sin descarga","No download"],
  wrong:["La edición no corresponde a esta ficha. Comprueba que sea el archivo exacto.",
         "This edit does not match the ticket. Choose the exact edited file."],
  damaged:["La ficha es incompatible, está incompleta o cambió algún byte. Prueba con la copia original de la ficha.",
           "This ticket is incompatible, incomplete or altered. Try an original copy of the ticket."],
  size:["Elige archivos de hasta 64 MiB. Para versiones mayores, la herramienta Python admite 128 MiB.",
        "Choose files up to 64 MiB. The Python tool supports up to 128 MiB."],
  pillow:["Esta ficha usa la codificación experimental de PNG. Recupérala en el entorno Python que la creó.",
          "This ticket uses the experimental PNG encoder. Restore it in the Python environment used to create it."],
  crypto:["Este navegador no ofrece SHA-256 aquí. Usa la versión HTTPS o la herramienta de Python.",
          "SHA-256 is unavailable here. Use the HTTPS version or the Python tool."],
  codec:["Este navegador no puede abrir datos zlib. Usa una versión reciente o la herramienta de Python.",
         "The browser cannot open zlib data. Use a current browser or the Python tool."],
  unknown:["No se pudo completar la operación. Verifica que aún tengas acceso a los archivos.",
           "The operation could not complete. Check that the files are still available."],
  bin:["Si termina en .bin, puedes restituir la extensión original. No abras archivos de procedencia dudosa.",
       "If saved as .bin, you may restore the original file extension. Only open files you trust."]
}
const t=k=>texts[k][lang]
const format=n=>n.toLocaleString(lang?"en-US":"es-MX")+" bytes"
const methods=["same","original","deflate","xor-deflate","splice"]
const demo=VFT_EXAMPLE.map(base=>Uint8Array.from(atob(base),x=>x.charCodeAt(0)))
$("before").src="data:image/png;base64,"+VFT_EXAMPLE[0]
$("after").src="data:image/png;base64,"+VFT_EXAMPLE[1]
function link(id,raw,name){
  const a=$(id)
  a.href=URL.createObjectURL(new Blob([raw],{type:"application/octet-stream"}))
  a.download=name
  a.hidden=false
}
function revoke(){
  for(const id of ["save","saveEdit"]){
    const a=$(id)
    if(a.hasAttribute("href"))URL.revokeObjectURL(a.href)
    a.removeAttribute("href")
    a.removeAttribute("download")
    a.hidden=true
  }
}
function update(){
  const creating=mode==="make", busy=status==="working", ok=answer!==null
  const count=$("one").files.length+$("two").files.length
  document.documentElement.lang=lang?"en":"es"
  document.title=t("title")+" · V.I.D.A. Forge"
  $("lang").textContent=lang?"ES":"EN"
  $("help").href="https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/"+(lang?"TICKET":"FICHA")+".md"
  document.querySelectorAll("[data-t]").forEach(node=>node.textContent=t(node.dataset.t))
  $("make").setAttribute("aria-pressed",creating)
  $("restore").setAttribute("aria-pressed",!creating)
  $("labelOne").textContent=t(creating?"one":"edit")
  $("labelTwo").textContent=t(creating?"two":"file2")
  $("instruction").textContent=t(creating?"makeHint":"restoreHint")
  $("run").textContent=t(busy?"busy":creating?"run":"undo")
  $("run").disabled=busy||count!==2
  for(const item of ["demo","restore","make","one","two"]) $(item).disabled=busy
  document.querySelector("aside").dataset.alert=status
  $("state").textContent=t(status)
  $("outTitle").textContent=t(ok ? answer.demo?"demoOk":creating?"made":"okTitle":
      busy?"working":error?"errorTitle":["waiting","partial","selected"][count])
  $("outText").textContent=t(ok ? answer.demo?"demoInfo":creating?"madeMsg":"okMsg":
      busy?"patience":error|| (count===2?"prompt":"prepare"))
  $("sizes").hidden=!ok
  if(!ok)return
  const {info}=answer
  const max=Math.max(info.n,info.m,info.size)
  for(const [id,n,bar] of [["n",info.n,"nbar"],["m",info.m,"mbar"],["cost",info.size,"cbar"]]){
    $(id).textContent=format(n); $(bar).style.width=100*n/max+"%"
  }
  const before=info.n+info.m, after=info.size+info.m
  const delta=before-after
  const perc=before===0?"": " ("+(100*Math.abs(delta)/before).toFixed(2)+" %)"
  const word=delta>=0?(lang?" smaller":" menos"):(lang?" larger":" más")
  $("balance").textContent=(info.method===0?t("same")+" ":"")+t("cost")+" · "+format(after)+". "+
      format(Math.abs(delta))+word+perc+(lang?" than both versions.":" que ambas versiones.")
  $("digest").textContent=info.source
  $("method").textContent="VFT1 / "+methods[info.method]+" · SHA-256"
  $("save").textContent=t(creating?"save":"download")
  if(!creating&&$("save").download.endsWith(".bin"))$("outText").textContent+=" "+t("bin")
}
function reset(clear){
  cycle++;revoke();error="";answer=null;status="ready"
  if(clear){$("one").value="";$("two").value=""}
  if(mode==="restore")$("two").accept=".vft"
  else $("two").removeAttribute("accept")
  update()
}
async function load(input, ticket=false){
  const file=input.files[0]
  if(file.size>VFT.LIMIT+(ticket?VFT.EXTRA:0))throw Error("size")
  const bytes=new Uint8Array(await file.arrayBuffer())
  if(bytes.length!==file.size)throw Error("unknown")
  return bytes
}
function suffix(raw){
  if(raw[0]===137&&raw[1]===80&&raw[2]===78&&raw[3]===71)return ".png"
  if(raw[0]===255&&raw[1]===216&&raw[2]===255)return ".jpg"
  if(String.fromCharCode(...raw.subarray(0,4))==="RIFF"&&String.fromCharCode(...raw.subarray(8,12))==="WEBP")return ".webp"
  return ".bin"
}
async function start(isDemo=false){
  if(status==="working")return
  if(isDemo)mode="make"
  reset(isDemo)
  const run=cycle, creating=mode==="make"
  status="working";update()
  try{
    const [x,y]=isDemo?demo:await Promise.all([load($("one")),load($("two"),!creating)])
    const ticket=creating?await VFT.create(x,y):y
    const data=creating?ticket:await VFT.restore(x,ticket)
    const info=await VFT.inspect(ticket)
    if(run!==cycle)return
    link("save",data,creating?"ficha.vft":"original"+suffix(data))
    if(isDemo)link("saveEdit",y,"edicion.png")
    answer={info,demo:isDemo}
    status="ok"
  }catch(err){
    if(cycle!==run)return
    revoke();status="error"
    error=["size","wrong","damaged","pillow","crypto","codec"].includes(err.message)?err.message:"unknown"
  }
  update()
  if(matchMedia("(max-width:840px)").matches)document.querySelector("aside").scrollIntoView({block:"nearest"})
}
$("lang").onclick=()=>{lang=1-lang;update()}
for(const id of ["one","two"])$(id).onchange=()=>reset(false)
for(const id of ["make","restore"])$(id).onclick=()=>{mode=id;reset(true)}
$("clear").onclick=()=>reset(true)
$("run").onclick=()=>start(false)
$("demo").onclick=()=>start(true)
window.addEventListener("pagehide",()=>reset(true))
reset(true)
})()
