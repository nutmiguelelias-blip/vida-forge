/* Sensor didáctico. Solo viajan datos en memoria dentro de esta pestaña. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const N = 256, blocks = N*N/4, seed = 870341;
  const labels = {
    title:["¿Dónde volverías a medir?","Where would you measure again?"],
    example:["Carta de 72 pares","72-pair chart"], photo:["Usar mi foto","Use my photo"],
    jump:["Probar una segunda lectura en una imagen ↓","Try a second reading on an image ↓"],
    intro:["La primera lectura mezcla cuatro píxeles. Decide dónde pedir otra pista y compara seis estrategias con el mismo presupuesto.",
           "One reading mixes four pixels. Choose where to ask for another clue and compare six strategies at the same cost."],
    local:["La imagen se recorta al centro a 256 × 256. Todo se calcula en este dispositivo.",
           "The image is center-cropped to 256 × 256. All processing stays on this device."],
    start:["Primera lectura","First reading"],after:["Resultado","Result"],mask:["Consultas","Queries"],
    volume:["Ambigüedad","Ambiguity"],error:["Error","Error"],original:["Original","Original"],
    budget:["Bloques consultados","Queried blocks"],choose:["Elige una estrategia","Choose a strategy"],
    policy:["Estrategia","Strategy"],real:["Error real","Actual error"],worst:["Cota","Bound"],
    how:["¿De dónde salen estos números?","How do the numbers work?"],
    math:["Cada lectura suma 2 × 2 píxeles por color y puede errar en una unidad. La primera imagen repite la media redondeada. Una segunda lectura usa un índice circular protegido contra el mismo margen de error. La simulación guarda el original para producir esas mediciones y calificar, nunca para elegir dónde medir.",
          "Each reading adds 2 × 2 pixels per color with up to one unit of error. The first image repeats the rounded average. A second reading uses a circular index protected against the same error bound. The simulator keeps the original to supply measurements and check accuracy, never to pick locations."],
    price:["El error es el promedio de las diferencias al cuadrado de los canales de 0 a 255. La cota es el mayor error que permiten las lecturas. Menos es mejor. Cada posición paga 30 bits por tres sumas. Al preguntar se añaden un bit por posición y 81 por respuesta, sin cabeceras ni relleno. Es una simulación digital.",
           "Error is the mean squared difference across channels from 0 to 255. The bound is the largest error compatible with the readings. Lower is better. Three sums cost 30 bits at each position. Queries add one bit per position plus 81 bits per reply, excluding headers and padding. This is a digital simulation."],
    proof:["Ver la demostración ↗","Read the proof ↗"],
    invalid:["No pude leer esa imagen. Prueba con un JPEG, PNG o WebP de hasta 24 MB.","Could not read this image. Try a JPEG, PNG or WebP up to 24 MB."],
    maskLegend:["En amarillo, los bloques que reciben una segunda lectura.","Yellow marks blocks that get a second reading."],
    volumeLegend:["Más claro significa más originales compatibles con la primera suma.","Lighter areas have more originals compatible with the first sum."],
    errorLegend:["El naranja intenso señala mayor diferencia con el original.","Stronger orange means a larger difference from the original."],
    originalLegend:["El original se reserva para simular las lecturas y comprobar el resultado.","The original is reserved for simulating readings and checking the result."],
    afterLegend:["Solo cambian los bloques consultados. Los demás conservan la primera estimación.","Only queried blocks may change. All others keep the first estimate."],
    views:["Vista de comparación","Comparison view"]
  };
  const policies = {
    random:[["Al azar","Random"],["Sortea las posiciones con una semilla fija. Repite la misma elección a igual presupuesto.","Samples positions with a fixed seed. The same budget gives the same selection."]],
    spread:[["Reparto regular","Even spacing"],["Distribuye las consultas a intervalos regulares al recorrer la imagen por filas.","Spreads queries at regular intervals along rows of the image."]],
    volume:[["Más opciones","Most options"],["Busca sumas que admitan más originales. Un gris uniforme puede admitir millones.","Favors sums that allow more originals. A flat gray can allow millions."]],
    edge:[["Bordes","Edges"],["Busca cambios grandes entre bloques vecinos. A veces son el rastro de un detalle fino.","Looks for big changes between neighbors. These can be traces of fine detail."]],
    edge_volume:[["Bordes y opciones","Edges + options"],["Da prioridad a los bordes que también admiten muchos originales distintos.","Favors edges that also have many possible originals."]],
    minimax:[["Peor caso","Worst case"],["Elige los bloques con mayor daño posible. Minimiza la cota y puede perder en error real.","Picks the blocks with the greatest possible loss. It minimizes the bound but can lose on actual error."]]
  };
  let lang=0, method="volume", mode="recovered", source, sim, baseline, report, example=true, request=0;
  const t = k => labels[k][lang];
  const format = (v,d=0) => v.toLocaleString(lang?"en-US":"es-MX",{maximumFractionDigits:d,minimumFractionDigits:d});
  const display = v => v>0 && v<.005 ? "<0.01" : format(v,2);
  const options=Object.keys(policies), items={};
  for (const key of options) {
    const row=$("askScores").tBodies[0].insertRow();
    const button=document.createElement("button");
    button.value=key;
    button.addEventListener("click",()=>{method=key; render();});
    const heading=document.createElement("th");
    heading.scope="row";
    heading.append(button);
    row.append(heading);
    items[key]={row,button,mse:row.insertCell(),worst:row.insertCell()};
  }
  function paint(canvas,rgb) {
    const ctx=canvas.getContext("2d"),pixels=ctx.createImageData(N,N);
    for(let p=0,i=0; p<rgb.length; p+=3,i+=4) {
      pixels.data[i]=rgb[p]; pixels.data[i+1]=rgb[p+1]; pixels.data[i+2]=rgb[p+2];
      pixels.data[i+3]=255;
    }
    ctx.putImageData(pixels,0,0);
  }
  const rates=VIDARatePanel(paint);
  function preview(q){
    if(mode==="original")return source;
    if(mode==="recovered")return q.rgb;
    const pixels=new Uint8Array(source.length);
    for(let j=0,p=0;j<N*N;j++,p+=3){
      const i=(j%N>>1)+(j>>9)*(N/2);
      if(mode==="mask"){
        const u=Math.round((sim.initial[p]+sim.initial[p+1]+sim.initial[p+2])*.16);
        pixels.set(q.mask[i]?[255,215,66]:[u+8,u+14,u+27],p);
      }else if(mode==="volume"){
        const h=sim.maps.volume[i]/(3*Math.log2(33554176));
        pixels.set([16+Math.round(199*h*h),27+Math.round(209*h),60+Math.round(195*h)],p);
      }else{
        const d=(Math.abs(q.rgb[p]-source[p])+Math.abs(q.rgb[p+1]-source[p+1])+Math.abs(q.rgb[p+2]-source[p+2]))/3;
        const a=Math.sqrt(d/255);
        pixels.set([17+Math.round(238*a),30+Math.round(75*a),54-Math.round(16*a)],p);
      }
    }
    return pixels;
  }
  const budget=() => Math.floor(blocks*Number($("budget").value)/100);
  function render(){
    if(!report)return;
    const k=budget(), q=report[method],d=Number($("budget").value);
    $("budgetReadout").textContent=d+" %";
    $("askCount").textContent=format(k)+(lang?" of ":" de ")+format(blocks)+(lang?" blocks":" bloques");
    $("askBits").textContent=format(q.bits)+" bits";
    $("askName").textContent=policies[method][0][lang];
    $("askWhy").textContent=policies[method][1][lang];
    for(const key of options){
      const {row,button,mse,worst}=items[key];
      button.textContent=policies[key][0][lang];
      button.setAttribute("aria-pressed",String(method===key));
      row.classList.toggle("chosen",method===key);
      mse.textContent=display(report[key].mse);
      worst.textContent=display(report[key].worst);
    }
    const change=baseline.mse>0 ? 100*(1-q.mse/baseline.mse):0;
    const exact=k===blocks;
    const recovered=exact?(lang?"All blocks measured":"Todos los bloques medidos"):
      (q.mse===0?(lang?"This image matches exactly":"Esta imagen coincide"):
      change<.005?(lang?"No measurable reduction":"Sin reducción medible"):
      (lang?"Actual error fell by ":"El error real bajó un ")+format(change,1)+" %");
    $("askDiff").textContent=recovered;
    $("askResult").textContent=lang?
      "The first estimate scored "+display(baseline.mse)+". Now "+format(q.exact)+" blocks match the original, including any that matched by chance.":
      "El error inicial era "+display(baseline.mse)+". Ahora "+format(q.exact)+" bloques coinciden con el original, incluidos los aciertos por azar.";
    for(const b of $("askViews").children)b.setAttribute("aria-pressed",String(mode===b.value));
    const key=mode==="recovered"?"after":mode;
    $("askCaption").textContent=t(key);
    $("askLegend").textContent=t(key+"Legend");
    $("askLeft").setAttribute("aria-label",t("start"));
    $("askRight").setAttribute("aria-label",t(key)+" · "+t(key+"Legend"));
    $("example72").setAttribute("aria-pressed",String(example));
    $("localLoad").setAttribute("aria-pressed",String(!example));
    paint($("askRight"),preview(q));
  }
  function compute(){
    if(!sim)return;
    const k=budget();
    report=Object.fromEntries(options.map(key=>[key,sim.ask(key,k)]));
    render();
  }
  function translate(){
    lang=Number(document.documentElement.lang==="en");
    for(const el of document.querySelectorAll("[data-ask]"))el.textContent=t(el.dataset.ask);
    $("askViews").setAttribute("aria-label",t("views"));
    $("askLang").textContent=lang?"ES":"EN";
    if(!$("askMessage").hidden)$("askMessage").textContent=t("invalid");
    render();
    rates.translate();
  }
  function setImage(img,isExample){
    const canvas=document.createElement("canvas");
    canvas.width=canvas.height=N;
    const w=img.naturalWidth||img.width, h=img.naturalHeight||img.height;
    const side=Math.min(w,h),ctx=canvas.getContext("2d");
    ctx.fillStyle="white"; ctx.fillRect(0,0,N,N);
    ctx.drawImage(img,(w-side)/2,(h-side)/2,side,side,0,0,N,N);
    const pixels=ctx.getImageData(0,0,N,N).data;
    const rgb=new Uint8Array(N*N*3);
    for(let i=0,j=0;i<pixels.length;i+=4,j+=3)rgb.set(pixels.subarray(i,i+3),j);
    const next=VIDAAsk.simulate(rgb,N,seed);
    sim=next; source=rgb; example=isExample;
    $("askMessage").hidden=true;
    baseline=sim.ask("random",0);
    paint($("askLeft"),sim.initial);
    compute();
    rates.load(rgb,sim,example,seed);
  }
  async function load(file){
    const serial=++request;
    let img;
    try{
      if(file){
        if(!/^image\/(jpeg|png|webp)$/.test(file.type)||file.size>24*1000*1000)throw Error("invalid");
        img=await createImageBitmap(file);
      }else{
        img=$("askChart");await img.decode();
      }
      if(serial===request)setImage(img,!file);
    }catch(e){
      if(serial===request){
        $("askMessage").textContent=t("invalid");
        $("askMessage").hidden=false;
      }
    }finally{
      if(img&&img.close)img.close();
    }
  }
  $("localLoad").addEventListener("click",()=>$("askFile").click());
  $("askFile").addEventListener("change",e=>{
    const file=e.target.files[0];e.target.value="";
    if(file)load(file);
  });
  $("example72").addEventListener("click",()=>load(null));
  $("budget").addEventListener("input",compute);
  $("lang").addEventListener("click",translate);
  $("askLang").addEventListener("click",()=>$("lang").click());
  for(const b of $("askViews").children)b.addEventListener("click",()=>{mode=b.value;render();});
  translate();
  load(null);
})();
