"use strict";
const $ = id => document.getElementById(id);
const labels = {
  clock:["El reloj de las 10:37","The 10:37 clock"],
  poster:["La carta en el taller","The chart in the studio"],
  books:["Diez libros desde texto","Ten books from text"],
  shelf_edit:["Luz sobre diez códigos","Relighting ten codes"],
  cafe:["Café Miguel","Café Miguel"],
  water:["Agua y espejo","Water and mirror"],
  nature:["Texturas naturales","Natural textures"]
};
let english = new URLSearchParams(location.search).get("lang") === "en";
const lang = (es,en) => english ? en : es;
const nameOf = key => labels[key][english ? 1 : 0];
const data = window.gallery;
let scene = Object.hasOwn(data,location.hash.slice(1)) ? location.hash.slice(1) : "clock";
let pick = scene === "poster" ? 2 : scene === "cafe" ? 1 : 0;
let mode = "";
const num = (value, places=0) => value == null ? "—" : value.toLocaleString(english?"en-US":"es-MX", {minimumFractionDigits:places, maximumFractionDigits:places});
const before = () => lang("Generada","Generated");
const after = () => lang("Corregida","Corrected");
const file = id => "docs/figures/"+id+".png";
const msg = (key,body) => { $(key).textContent=body; };

function table(rows) {
  const tab = document.createElement("table");
  rows.forEach((row,j) => {
    const tr = (j === 0 ? tab.createTHead() : (tab.tBodies[0]||tab.createTBody())).insertRow();
    row.forEach((v,i) => {
      const cell = document.createElement(!i||!j?"th":"td");
      cell.textContent=v;
      if(!i||!j) cell.scope = j?"row":"col";
      tr.append(cell);
    });
  });
  $("results").replaceChildren(tab);
}
function notes(item) {
  const d=item.diagnosis, label=lang("Medida","Metric");
  const both=[label,lang("Antes","Before"),lang("Después","After")];
  const result=[label,lang("Resultado","Result")];
  let text, message, rows;
  switch(scene) {
    case "clock":
      text=lang("FLUX recibió la hora por escrito. Forge midió las dos agujas y las redibujó dentro de la esfera. Un segundo lector comprobó la dirección de cada una.","FLUX received the time in writing. Forge measured and redrew both hands. A second reader checked their directions.");
      rows=[both,[lang("Error de hora","Hour angle error"),num(d.check_before.errors[0],1)+"°",num(d.check_after.errors[0],1)+"°"],
        [lang("Error de minuto","Minute angle error"),num(d.check_before.errors[1],1)+"°",num(d.check_after.errors[1],1)+"°"],
        [lang("Hora objetivo","Target"),"10:37","10:37"]];
      message=lang("Mira el 2. La punta anterior se mezcló con el número. El anillo exterior permanece intacto y puede conservar restos de la aguja. Probamos tres dibujos del mismo encargo.","Look near 2. The old hand crossed the numeral. The unchanged outer ring may retain traces. Three drawings of the same request were tested.");
      break;
    case "poster": {
      const grid=mode==="align";
      text=grid?lang("La imagen no cambia. Usamos 112 celdas del borde para ubicar la cuadrícula y calificamos solo las 144 interiores. Las cruces rojas indican lecturas erróneas.","The image stays fixed. We locate the grid using 112 border cells and grade only the 144 inner cells. Red crosses mark wrong readings."):
        lang("El modelo recibió una carta visible. Esta corrección repone el recorte suministrado en su posición original. Todo el exterior queda idéntico a la generación.","The model was given a visible chart. This edit pastes the supplied patch at its original location. The generated surroundings stay unchanged.");
      rows=grid?[[label,lang("Fija","Fixed"),lang("Alineada","Aligned")],[lang("Errores","Errors"),item.original.length+" / 144",item.aligned.length+" / 144"],[lang("Aciertos","Correct"),144-item.original.length,144-item.aligned.length]]:
        [both,[lang("Píxeles distintos","Changed pixels"),num(d.before.wrong_pixels),num(d.after.wrong_pixels)],
        [lang("Bits erróneos","Wrong bits"),d.before.bits_wrong+" / 256",d.after.bits_wrong+" / 256"],
        [lang("Lectura","Reading"),d.before.code,d.after.code]];
      message=grid?lang("Cambia la semilla. Con 12645 el marco comprime el dibujo. Ajustar la posición ayuda, aunque quedan errores. Esta prueba se diseñó después de ver ese fallo.","Try a different seed. In 12645 the frame squeezes the chart. Alignment helps, but errors remain. This diagnostic was designed after seeing the failure."):
        lang("Conservar píxeles y conservar un mensaje son tareas distintas. Reponer una zona conocida exige tener el original y puede dejar una unión visible.","Preserving pixels and preserving a message are different tasks. Pasting a known region requires an original and can leave a visible seam.");
      break;
    }
    case "books":
      text=lang("Pedimos diez libros con códigos concretos. El corrector solo interviene si encuentra diez etiquetas claras y separadas. Prueba las otras semillas.","We requested ten books with specific codes. The correction requires ten separate light labels. Try other seeds.");
      rows=d.accepted?[both,[lang("Códigos leídos","Codes read"),d.before.exact_codes+" / 10",d.after.exact_codes+" / 10"],
        [lang("Error de caracteres","Character error"),num(100*d.before.cer)+" %",num(100*d.after.cer)+" %"]]:
        [result,[lang("Decisión","Decision"),lang("Abstenerse","Abstain")],[lang("Cambios","Changes"),"0"]];
      message=d.accepted?lang("La escritura usa los códigos pedidos. Tesseract, el lector automático, puede confundir 1 con I o 0 con O. También guio la elección del tamaño del texto.","The replacement uses the requested codes. Tesseract may confuse 1 with I and 0 with O. The same reader helped choose the type size."):
        lang("No se identificaron diez etiquetas aptas. Forge conserva la imagen y registra el fallo de recuento.","Ten suitable labels were not found. Forge keeps the image and reports a counting failure.");
      break;
    case "shelf_edit":
      text=lang("El encargo era cambiar la luz manteniendo diez códigos. Forge recupera los recortes suministrados y conserva la nueva iluminación fuera de las etiquetas.","The request was to relight ten books while keeping the codes. Forge restores supplied patches and keeps the new lighting elsewhere.");
      rows=[both,[lang("Códigos leídos","Codes read"),d.before.exact_codes+" / 10",d.after.exact_codes+" / 10"],
        [lang("Píxeles distintos","Changed pixels"),num(d.before.wrong_pixels),num(d.after.wrong_pixels)]];
      message=lang("El lector también se equivoca en una etiqueta original. Una copia exacta de los píxeles puede ser difícil de leer para un programa.","The reader also misreads one original label. A pixel-perfect copy can still be hard for a program to read.");
      break;
    case "cafe":
      text=lang("Encargo de texto libre. Tres tazas blancas, dos cucharas sobre madera y el letrero CAFÉ MIGUEL. Inspecciona por separado el acento y los cubiertos.","Text prompt. Three white cups, two spoons on wood and the words CAFÉ MIGUEL. Check the accent and cutlery separately.");
      rows=[result,[lang("Semilla","Seed"),item.seed],[lang("Lector del recorte","Crop reader"),d.fixed.text||"—"],[lang("Error de caracteres","Character error"),num(100*d.fixed.cer,1)+" %"]];
      message=lang("La ventana de lectura se fijó al mirar la primera imagen. El programa puede fallar aunque tú leas bien el texto. En la tercera imagen hay un mango adicional.","The reading window was set using the first image. OCR can fail even if the text looks clear to you. The third image has an extra handle.");
      break;
    case "water":
      text=lang("Se pidió una esfera roja parcialmente detrás de otra azul. El modelo colocó la roja delante. Alterna con la simulación geométrica para estudiar los reflejos.","The requested red sphere was partly behind the blue one. The model put red in front. Switch to the geometric simulation to study reflections.");
      rows=[result,[lang("Desfase rojo","Red offset"),"0.12 px"],[lang("Desfase azul","Blue offset"),"10.83 px"]];
      message=lang("Los números comparan centros de color encima y debajo del agua en la generación. La simulación usa otra cámara y planos lisos. Sirve para explorar geometría y no como original fotográfico.","The values compare color centers above and below the water in the generated image. The simulation uses a different camera and smooth planes. It is a geometry reference only.");
      break;
    case "nature":
      text=lang("Buscamos hojas, madera, ladrillo, lino y crin. Cuatro materiales son fáciles de distinguir. La crin queda sin confirmar.","We requested foliage, wood, brick, linen and horsehair. Four materials are easy to identify. The hair remains unconfirmed.");
      rows=[result,[lang("Correlación local","Local correlation"),num(d.repeat_proxy,3)],[lang("Referencia física","Physical reference"),lang("Ausente","None")]];
      message=lang("La correlación indica que se repiten rasgos a ciertas distancias. También sucede con una tela real. Esta señal sola no demuestra que el detalle sea ficticio.","Correlation reflects repetition at selected distances. Real cloth also repeats. This cue alone cannot establish that detail was invented.");
  }
  msg("method",text);msg("note",message);table(rows);
}


function grid(id,coords,marks){
  const el=$(id);
  el.hidden=!coords;
  if(!coords)return;
  const ctx=el.getContext("2d");
  ctx.setTransform(2,0,0,2,0,0);
  ctx.clearRect(0,0,384,384);
  const [x,y,sx,sy]=coords;
  ctx.strokeStyle="#15dfdc";
  ctx.lineWidth=.95;
  ctx.strokeRect(x+2*sx,y+2*sy,12*sx,12*sy);
  for(const [ax,ay] of marks){
    ctx.lineCap="round";
    for (const [weight,color] of [[2.8,"white"],[1.8,"#cc062f"]]){
      ctx.lineWidth=weight; ctx.strokeStyle=color;
      ctx.beginPath();ctx.moveTo(ax-1.2,ay-1.2);ctx.lineTo(ax+1.2,ay+1.2);
      ctx.moveTo(ax+1.2,ay-1.2);ctx.lineTo(ax-1.2,ay+1.2);ctx.stroke();
    }
  }
}
function slide(){
  $("frame").style.setProperty("--pos",$("split").value+"%");
  $("split").setAttribute("aria-valuetext",$("split").value+lang(" % a la izquierda","% on left"));
}
function render(){
  $("localCompare").textContent=english?"Compare":"Comparar";
  const list=data[scene], item=list[pick];
  document.documentElement.lang=english?"en":"es";
  msg("home",lang("Restauración","Restoration"));
  msg("title",lang("Experimentos con FLUX","FLUX experiments"));
  document.title=$("title").textContent+" · V.I.D.A. Forge";
  msg("lang",lang("EN","ES"));
  msg("choose",lang("Escena","Scene"));
  msg("seedLabel",lang("Semilla","Seed"));
  msg("name",nameOf(scene));msg("topic",lang("Qué observar","What to look for"));
  msg("meta","Klein 4B · 384 × 384 · "+num(item.s,1)+" s");
  msg("report",lang("Consultar mediciones ↗","Inspect measurements ↗"));
  $("example").setAttribute("aria-label",$("choose").textContent);
  $("seed").setAttribute("aria-label",$("seedLabel").textContent);
  $("lang").setAttribute("aria-label",lang("English","Español"));
  $("example").replaceChildren(...Object.keys(data).map(key=>new Option(nameOf(key),key,false,scene===key)));
  $("seed").replaceChildren(...list.map((entry,i)=>new Option(entry.seed,i,false,pick===i)));
  $("seed").disabled=list.length<2;
  const labelsByMode={pair:lang("Comparar","Compare"),raw:before(),fixed:after(),align:lang("Alinear","Align"),
     input:lang("Entrada","Input"),sim:lang("Simulación","Simulation")};
  const modes=[];
  if(scene==="poster")modes.push("align");
  if(item.after) modes.push("pair");
  modes.push("raw");
  if(item.after)modes.push("fixed");
  if(scene==="poster"||scene==="shelf_edit")modes.push("input");
  if(scene==="water")modes.push("sim");
  if(!modes.includes(mode))mode=modes[0];
  $("modes").replaceChildren(...modes.map(k=>{
    let button=document.createElement("button");
    button.textContent=labelsByMode[k];button.value=k;
    button.setAttribute("aria-pressed",k===mode);
    button.onclick=()=>{mode=k;render();$("modes").querySelector('[value="'+k+'"]').focus({preventScroll:true});};
    return button;
  }));
  $("modes").setAttribute("aria-label",lang("Vistas","Views"));
  const split=mode==="pair"||mode==="align";
  for(const k of ["split","divider","layer"])$(k).hidden=!split;
  $("split").setAttribute("aria-label",lang("Arrastra o usa las flechas","Drag or use the arrow keys"));
  $("left").src=file(item.id);
  $("right").src=file(mode==="input"?scene+"-source":mode==="sim"?"reflection-reference":item.id+(mode==="pair"||mode==="fixed"?"-after":""));
  $("left").alt=nameOf(scene)+" · "+before();
  $("right").alt=nameOf(scene)+" · "+(mode==="pair"?after():labelsByMode[mode]);
  const align=mode==="align";
  $("frame").classList.toggle("enlarge",align);
  grid("oldGrid",align?[96,96,6,6]:null,item.original);
  grid("newGrid",align?item.grid:null,item.aligned);
  msg("legend",align?lang("Fija ↔ Alineada","Fixed ↔ Aligned"):mode==="pair"?before()+" ↔ "+after():labelsByMode[mode]);
  notes(item);
  slide();
}
$("split").oninput=slide;
$("lang").onclick=()=>{english=!english;render();};
$("seed").onchange=()=>{pick=Number($("seed").value);$("split").value=scene==="clock"?21:48;render();};
function change(next) {
  if(!Object.hasOwn(data,next))return;
  scene=next;
  pick=scene==="poster"?2:scene==="cafe"?1:0;
  mode="";
  $("split").value=scene==="clock"?21:48;
  render();
}
$("example").onchange=()=>{const next=$("example").value;change(next);location.hash=next;};
window.addEventListener("hashchange",()=>{
  if(location.hash.slice(1)!==scene)change(location.hash.slice(1));
});
$("split").value=scene==="clock"?21:48;
render();
