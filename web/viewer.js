"use strict";
const $ = id => document.getElementById(id);
const scenes = ["blur", "noise", "down2", "missing", "pair"];
const words = {
  newTitle:["La prueba de 144 fotos","The 144-photo test"],
  newSub:["Ganó 144 veces frente al filtro anterior. El ahorro fue del 3,87 %.","The rule won all 144 comparisons with the old filter, saving 3.87% in MSE."],
  channelTitle:["Protección y ruido","Protection and noise"],
  channelSub:["Separa el efecto de la red y el del aviso en 16 escenas conocidas.","Isolate the network and feedback effects on 16 known scenes."],
  sevenTitle:["Una suma de siete","A reading of seven"],
  sevenSub:["Comprueba los 369 casos y cambia una decisión con un bit.","Test 369 cases and change a decision with one bit."],
  playTitle:["Juega con cuatro casillas","Try four tiles"],
  playSub:["Decide qué preguntar con la información que tienes.","Choose the next question using what you know."],
  inspectTitle:["Examina 30 generaciones","Inspect 30 generations"],
  inspectSub:["Compara cada dibujo y la corrección hecha por código.","Compare each drawing with its scripted correction."],
  proofTitle:["Consulta los resultados","Check the results"],
  proofSub:["Cambia el presupuesto y revisa qué fotos perdieron.","Vary the budget and find the images that lost detail."],
  safeTitle:["¿Es seguro corregir?","Is it safe to correct?"],
  safeSub:["Prueba los 240 originales que admiten la misma lectura.","Test the 240 originals consistent with a single reading."],
  maskTitle:["Una unidad rompe el empate","One unit breaks the tie"],
  maskSub:["Mira el punto exacto donde se confunden dos dibujos y prueba 25 contraejemplos.","Find the exact reading where two drawings become indistinguishable and try 25 counterexamples."],
  jointTitle:["Abre un archivo de 36 bits","Open a 36-bit archive"],
  jointSub:["Recupera cuatro píxeles y las dos lecturas que tomó el instrumento, con su ruido.","Recover four pixels and the two noisy readings recorded by the instrument."],
  packetTitle:["Paquete fotográfico en Python ↗","Python image packet ↗"],
  articles:["Estudios en PDF ↗","Research papers ↗"],
  thanks:["Quién participó ↗","Contributors ↗"],
  generation:["Generación","Generation"],
  measure:["Medir","Measure"],ticket:["Ficha","Ticket"],
  guide:["Guía","Guide"], title:["Laboratorio de restauración","Restoration lab"],
  experiment:["Experimento","Experiment"], compare:["Comparar","Compare"],
  before:["Antes","Before"], after:["Después","After"], chart:["Referencia","Reference"],
  error:["Error","Error"], spread:["Incertidumbre","Uncertainty"],
  a:["Original A","Original A"], b:["Original B","Original B"], observed:["Observación común","Shared observation"],
  blur:["Desenfoque","Blur"], noise:["Ruido","Noise"], down2:["Reducción a la mitad","Half resolution"],
  missing:["Zona oculta","Missing area"], pair:["Dos originales","Two originals"],
  blurMethod:["Desenfocamos la carta y aplicamos un filtro inverso que limita la amplificación de ruido.","We blurred the chart and applied an inverse filter that limits noise amplification."],
  noiseMethod:["Añadimos ruido gaussiano. El filtro de Wiener suaviza más las regiones uniformes que los bordes.","We added Gaussian noise. The Wiener filter smooths flat areas more than edges."],
  down2Method:["Promediamos bloques de 2 × 2. Comparamos repetir cada píxel con interpolar a partir de sus vecinos mediante una curva cúbica.","We averaged 2 × 2 blocks. Compare repeating each pixel with cubic interpolation from nearby pixels."],
  missingMethod:["Borramos el centro. La reconstrucción combina colores de los bordes, en horizontal y vertical.","We erased the centre. The reconstruction blends colours from the edges horizontally and vertically."],
  pairMethod:["Cada bloque de 2 × 2 contiene colores distintos en A y B, pero conserva exactamente el mismo promedio RGB.","Each 2 × 2 block has different colours in A and B, yet exactly the same RGB average."],
  blurNote:["La estrella vuelve a verse más definida. Mira el centro en el mapa de error para encontrar trazos que aún difieren del original.","The star looks sharper again. Check its centre in the error map for lines that still differ from the original."],
  noiseNote:["El filtro mejora las tres medidas globales. Acércate a la estrella para ver dónde sigue habiendo ruido.","The filter improves all three overall measures. Zoom in on the star to see where noise remains."],
  down2Note:["En esta carta, la interpolación empeora las tres medidas. Suavizar un escalón puede alejarlo del borde original.","Interpolation makes all three measures worse here. Smoothing a step can move it away from the original edge."],
  missingNote:["El error medio baja, pero el relleno no reproduce la textura aleatoria oculta. Los píxeles intactos también cuentan en la media.","Average error drops, but the fill misses the hidden random texture. Unchanged pixels also count towards the average."],
  pairNote:["Solo con la observación de 64 × 64 es imposible distinguir A de B. Acertar por azar no demuestra que se haya recuperado el detalle.","The 64 × 64 observation alone cannot distinguish A from B. A lucky guess does not prove detail recovery."],
  errorNote:["Promedio por píxel de las diferencias absolutas entre el resultado y la referencia en rojo, verde y azul. El amarillo indica 0,25 o más en una escala de 0 a 1.","Mean absolute difference across red, green and blue between result and reference per pixel. Yellow means 0.25 or more on a 0–1 scale."],
  spreadNote:["Rango entre tres ajustes del restaurador, promediado en RGB. El amarillo indica mayor desacuerdo. Los tres pueden coincidir y fallar. No es una probabilidad.","Range across three restoration settings, averaged over RGB. Yellow indicates more disagreement. All three can agree and still be wrong. This is not a probability."],
  spreadTitle:["Desacuerdo entre ajustes","Disagreement across settings"],
  errorTitle:["Error tras restaurar","Error after restoration"],
  insight:["Qué observar","What to look for"], how:["Cómo se midió","How we measured"],
  detail:["Comparamos la imagen completa con la referencia antes de redondear a PNG. MAE mide el error absoluto medio, PSNR compara la señal máxima con el error en decibelios y SSIM mide semejanza estructural. Las flechas indican la dirección favorable. Es un solo ejemplo sintético.","We compared the full image with the reference before PNG rounding. MAE measures mean absolute error, PSNR compares peak signal with error in decibels and SSIM measures structural similarity. Arrows show which direction is better. This is one synthetic example."],
  pairDetail:["Comprobamos igualdad exacta en los tres canales antes del redondeo a PNG. La diferencia máxima se calcula entre las dos observaciones. No interviene un modelo.","All three channels were checked for exact equality before PNG rounding. Maximum difference is computed between the two observations. No model is involved."],
  diff:["Píxeles distintos en A y B","Different pixels in A and B"],delta:["Diferencia máxima al reducir","Max difference after reduction"],
  metric:["Medida","Measure"],seed:["Semilla","Seed"],synthetic:["Sintética","Synthetic"],
  move:["Arrastra o usa las flechas para mover la división","Drag or use arrow keys to move the divider"],
  zoom:["Detalle ×2","Detail ×2"],full:["Ver todo","Full view"],corner:["Cuadrante superior derecho","Top right quadrant"],
  modes:["Vistas","Views"],pct:["a la izquierda","on the left"]
};
let language = 0, scene = "blur", mode = "compare", zoomed = false;
const t = key => words[key][language];
const number = (n,d) => n.toFixed(d).replace(".", language ? "." : ",");
function row(table, cells, heading=false) {
  const tr = table.insertRow();
  cells.forEach((value,i) => {
    const cell = document.createElement(!i || heading ? "th" : "td");
    if (cell.tagName === "TH") cell.scope = heading ? "col" : "row";
    cell.textContent = value;
    tr.append(cell);
  });
}
function measure(pair) {
  const table = document.createElement("table");
  const data = window.demo[scene];
  if (pair) {
    row(table,[t("diff"), data.different * 100 + "%"]);
    row(table,[t("delta"), data.delta]);
  } else {
    row(table.createTHead(),[t("metric"), t("before"), t("after")],true);
    const body = table.createTBody();
    for(const [key,label,digits] of [["mae","MAE ↓",4],["psnr","PSNR (dB) ↑",2],["ssim","SSIM ↑",3]]) {
      row(body,[label,number(data.before[key],digits),number(data.after[key],digits)]);
    }
  }
  $("results").replaceChildren(table);
}
function slide() {
  const pct = $("split").value + "%";
  $("frame").style.setProperty("--pos", pct);
  $("split").setAttribute("aria-valuetext",pct + " " + t("pct"));
}
function show() {
  const pair = scene === "pair";
  const compare = mode === "compare";
  const map = ["error","spread"].includes(mode);
  const left = pair ? "a" : "before";
  const right = compare ? (pair ? "b" : "after") : mode;
  for (const button of $("modes").children)
    button.setAttribute("aria-pressed", button.value === mode);
  for(const id of ["split","divider","layer"]) $(id).hidden = !compare;
  for(const [id,key] of [["left",left],["right",right]]) {
    const file = pair || key === "chart" ? key : scene + "-" + key;
    $(id).src = "web/demo/" + file + ".png";
    $(id).alt = t(scene) + " · " + t(key) + (zoomed ? " · " + t("corner") : "");
  }
  $("frame").classList.toggle("closeup",zoomed);
  $("split").setAttribute("aria-label",t("move"));
  slide();
  $("zoom").textContent = t(zoomed ? "full" : "zoom");
  $("zoom").title = t("corner");
  $("zoom").setAttribute("aria-pressed",zoomed);
  $("legend").textContent = compare ? t(left) + "  ↔  " + t(right) : t(mode);
  if(map) {
    const scale = document.createElement("i");
    scale.style.background = "linear-gradient(to right," + window.demo.palette.join(",") + ")";
    const key = document.createElement("small");
    key.textContent = t(mode+"Title");
    $("legend").replaceChildren(key,"0",scale,"≥ " + number(.25,2));
  }
  $("insight").textContent = t(map ? mode + "Title" : "insight");
  $("note").textContent = t((map ? mode : scene) + "Note");
}
function render(){
  $("localCompare").textContent=language?"Compare":"Comparar";
  const pair = scene === "pair";
  document.documentElement.lang = language ? "en" : "es";
  for (const id of ["mask", "joint"]) {
    const link = $(id);
    link.href = link.getAttribute("href").split("#")[0] + (language ? "#en" : "");
  }
  for (const id of ["play","inspect","proof","safe","newPhotos","channel","seven"]) {
    const link = $(id)
    link.href = link.getAttribute("href").split("?")[0] + (language ? "?lang=en" : "")
  }
  document.title = t("title") + " · V.I.D.A. Forge";
  document.querySelectorAll("[data-i]").forEach(el => el.textContent = t(el.dataset.i));
  $("lang").textContent = language ? "ES" : "EN";
  $("lang").setAttribute("aria-label",language ? "Español" : "English");
  $("experiment").setAttribute("aria-label",t("experiment"));
  $("experiment").replaceChildren(...scenes.map(s => new Option(t(s),s,false,s===scene)));
  $("modes").setAttribute("aria-label", t("modes"));
  const modes = pair ? ["compare","a","b","observed"] : ["compare","before","after","chart","error","spread"];
  $("modes").replaceChildren(...modes.map(key => {
    const btn = document.createElement("button");
    btn.textContent = t(key);
    btn.value = key;
    btn.onclick = () => { mode = key; show(); };
    return btn;
  }));
  $("meta").textContent = [t("synthetic"),pair ? "128 × 128" : "256 × 256",t("seed")+" "+window.demo.seed].join(" · ");
  $("name").textContent = t(scene);
  $("method").textContent = t(scene+"Method");
  $("detail").textContent = t(pair ? "pairDetail" : "detail");
  measure(pair);
  show();
}
$("split").oninput = slide;
$("zoom").onclick = () => { zoomed = !zoomed; show(); };
$("lang").onclick = () => { language = 1 - language; render(); };
$("experiment").onchange = event => {
  scene = event.target.value;
  mode = "compare";
  zoomed = false;
  $("split").value = 48;
  render();
};
render();
