/* Modo de coste del medidor. La imagen, el resultado y el CSV se quedan en esta página. */
function VIDARatePanel(paint) {
  "use strict";
  const $=id=>document.getElementById(id);
  const titles={
    jump:["Probar de 9 a 1 bit ↓","Try 9 bits down to 1 ↓"],
    title:["¿Cuánto ayuda un bit?","How much does one bit help?"],
    position:["Dónde medir","Where to measure"], rates:["De 9 a 1 bit","From 9 bits to 1"],
    intro:["A mide por completo 1 638 bloques junto a los bordes. En B eliges cómo repartir las pistas. Prueba cuánto cambia el error de esta imagen.",
           "A measures 1,638 edge blocks exactly. B distributes shorter clues. Move the slider to see how many bits lower the error on this image."],
    output:["Resultado","Result"], changed:["Cambios","Changes"], error:["Error","Error"],
    first:["Sin pistas","No clues"],truth:["Original","Original"],budget:["Bits extra por bloque en promedio","Average extra bits per block"],
    swap:["Dos diagonales","Two diagonals"],csv:["Guardar tabla CSV","Save CSV table"],
    local:["Tu imagen se procesa aquí a 256 × 256. El CSV solo contiene números y métodos.",
           "Your image stays on this device at 256 × 256. The CSV only includes numbers and methods."],
    choose:["Elige una estrategia","Choose a strategy"],method:["Método","Method"],
    mse:["Error","Error"],bytes:["Bytes extra","Extra bytes"],
    how:["¿Qué estamos midiendo?","What are we measuring?"],
    note:["El error es la media de las diferencias al cuadrado frente al original, en RGB de 8 bits. Cuanto menor, mejor. La primera medición cuesta 61 440 bytes. Los bytes extra incluyen la máscara y el relleno cuando corresponden. El sensor simulado conoce el original. La reconstrucción usa su mensaje y las sumas. Esta demostración tiene su propia semilla y no ejecuta un modelo generativo.",
          "Error is the mean squared difference from the original in 8-bit RGB. Lower is better. The first reading takes 61,440 bytes. Extra bytes include any mask and padding. The simulated sensor knows the original. Reconstruction uses its message and the sums. This demo has its own seed and runs no generative model."],
    proof:["Método y costes ↗","Method and costs ↗"],
    field:["Por bloque","Per block"],sparse:["Dispersa","Sparse"],group:["Por grupos","Groups"],
    packet:["Paquete de 16","Packet of 16"],ideal:["Bit sin ruido","Noiseless bit"],
    fixed:["Bordes fijos","Fixed edges"],matched:["Bordes con tope","Budget edges"],
    none:["Sin pistas","No clues"],
    thresholds:["¿Cuántos bits reducen el error un 20 %?","How many bits cut error by 20%?"],
    chartNote:["Reducción del error frente a A. El primer cruce se calcula sin redondear. Un número negativo indica más error. Solo cuenta esta imagen.",
               "Error reduction against A. The first crossing uses unrounded values. Negative numbers mean more error. This applies to just this image."],
    views:["Vista de la medición","Measurement view"],experiment:["Experimento","Experiment"],
    showFixed:["Bordes fijos","Fixed edges"],
    diagonalA:["Diagonal A","Diagonal A"],diagonalB:["Diagonal B","Diagonal B"],
    restore:["Volver a mi imagen","Back to my image"],
    fail:["No cabe","No fit"],ref:["Referencia de coste","Fixed comparator"],
    equal:["Mismo error que A","Same error as A"],exact:["A ya coincide con el original","A already matches the original"],
    outputLegend:["Compara los bordes y las letras. Un trazo nítido también puede ser incorrecto.",
                  "Compare the edges and letters. A sharp stroke can also be wrong."],
    changedLegend:["Amarillo marca los bloques que cambiaron frente a usar solo las sumas.",
                   "Yellow marks blocks changed from the sums-only estimate."],
    errorLegend:["Cuanto más naranja, mayor error absoluto. La escala es la misma en A y B.",
                 "More orange means greater absolute error. Both images use the same scale."],
    firstLegend:["B repite la media de cada bloque y la ajusta a la suma medida.",
                 "B repeats the mean in each block and adjusts it to the measured sum."],
    truthLegend:["B muestra el original para que puedas comprobar las diferencias.",
                 "B shows the original so you can spot differences."],
    twins:["Ampliación de un bloque. Las diagonales se ven distintas, pero cada color suma 480 y ambas pistas de intensidad valen cero.",
           "One enlarged block. The diagonals differ, yet each color sums to 480 and both intensity clues are zero."],
  };
  let lang=0, active=false, diag=false, method="group", mode="output";
  let source, sensor, selected, model, seed, current;
  const t=k=>titles[k][lang];
  const fmt=(n,d=0)=>n.toLocaleString(lang?"en-US":"es-MX",{maximumFractionDigits:d,minimumFractionDigits:d});
  const bits=()=>Number($("rateBits").value);
  const set=(k,s)=>{$(k).textContent=s;};
  function help(key,b,q) {
    const fields=Math.floor(16384*b/9),exact=Math.floor(16384*(b-1)/81);
    const n=Math.min(169,Math.floor(2**b/3));
    if (key==="field"&&b===2) return lang?"Only one protected symbol fits here. It adds no detail.":"Solo cabe un símbolo protegido. No añade detalle.";
    const info={
      group:["Cada mensaje de 9 bits elige un lugar dentro de un grupo y una forma para ese lugar.",
             "Each 9-bit message identifies a position in a group and one pattern for that position."],
      sparse:["Mandamos "+fmt(fields)+" pistas de 9 bits en posiciones fijadas de antemano.",
              "We send "+fmt(fields)+" nine-bit clues at predefined positions."],
      field:["Cada bloque recibe un número de "+b+" bits. El margen de error deja "+fmt(n)+" formas en el catálogo usado.",
             "Each block gets a "+b+"-bit value. Given the noise margin, the catalog uses "+fmt(n)+" patterns."],
      packet:["Una lectura de 16 bits lleva 16 decisiones. Se omitieron "+fmt(q.dropped)+" correcciones para resistir el ruido.",
              "One 16-bit reading carries 16 decisions. We omitted "+fmt(q.dropped)+" corrections to withstand noise."],
      ideal:["Un sí o un no por bloque, suponiendo que esa decisión se transmite sin ruido.",
             "A yes or no per block, assuming a noiseless binary decision."],
      matched:["Con este límite caben "+fmt(exact)+" consultas exactas después de pagar la máscara. Si no cabe ninguna, no se envía nada.",
               "After paying for the mask, "+fmt(exact)+" exact queries fit. If none fit, nothing is sent."],
      fixed:["El control de A pide 1 638 posiciones completas y paga la máscara que indica dónde medir.",
             "Control A requests 1,638 complete positions and pays for the mask specifying their locations."],
      none:["La estimación solo conoce las sumas de color con un error máximo de una unidad.",
            "The estimate uses only color sums with a maximum error of one unit."]
    };
    return info[key][lang];
  }
  function comparison(a,b){
    if(a===0)return b===0?t("equal"):t("exact");
    const gain=100*(1-b/a);
    if(Math.abs(gain)<.05)return t("equal");
    return lang?fmt(Math.abs(gain),1)+(gain>0?"% less error than A":"% more error than A"):
      fmt(Math.abs(gain),1)+(gain>0?" % menos error que A":" % más error que A");
  }
  function map(q,kind) {
    if(kind==="output")return q.rgb;
    const rgb=new Uint8Array(q.rgb.length);
    for(let i=0,p=0;i<65536;i++,p+=3){
      const b=(i%256>>1)+(i>>9)*128;
      if(kind==="changed"){
        const v=Math.round((q.rgb[p]+q.rgb[p+1]+q.rgb[p+2])*.16);
        rgb.set(q.mask[b]?[255,215,66]:[v+8,v+14,v+27],p);
      }else{
        const d=(Math.abs(q.rgb[p]-selected[p])+Math.abs(q.rgb[p+1]-selected[p+1])+Math.abs(q.rgb[p+2]-selected[p+2]))/3;
        const a=Math.sqrt(d/255);
        rgb.set([17+Math.round(238*a),30+Math.round(75*a),54-Math.round(16*a)],p);
      }
    }
    return rgb;
  }
  function enlarged(twin){
    const rgb=new Uint8Array(twin.length);
    for(let i=0;i<65536;i++){
      const j=((i%256>=128?1:0)+(i>=32768?256:0))*3;
      rgb.set(twin.subarray(j,j+3),i*3);
    }
    return rgb;
  }
  function draw(){
    const a=current.fixed, b=current[method];
    let left=a.rgb, right=b.rgb, titleA=t("showFixed"), titleB=t(method), legend=t(mode+"Legend");
    if(mode==="truth"&&diag) {
      left=enlarged(selected); right=enlarged(VIDARates.colorTest(true));
      titleA=t("diagonalA"); titleB=t("diagonalB"); legend=t("twins");
    }else if(mode==="truth"||mode==="first"){
      right=mode==="truth"?selected:current.none.rgb;
      titleB=t(mode);
    }else if(mode!=="output"){
      left=map(a,mode);right=map(b,mode);
    }
    set("rateLeftTitle",titleA); set("rateRightTitle",titleB); set("rateLegend",legend);
    $("rateLeft").setAttribute("aria-label",titleA+" · "+legend);
    $("rateRight").setAttribute("aria-label",titleB+" · "+legend);
    paint($("rateLeft"),left);paint($("rateRight"),right);
    for(const el of $("rateViews").children)el.setAttribute("aria-pressed",String(mode===el.value));
  }
  const entries={};
  for(const key of ["field","sparse","group","packet","ideal","matched","fixed","none"]){
    const row=$("rateScores").tBodies[0].insertRow(), btn=document.createElement("button");
    btn.value=key;
    btn.addEventListener("click",()=>{method=key; if(["truth","first"].includes(mode))mode="output";render();});
    const header=document.createElement("th");header.scope="row";header.append(btn);row.append(header);
    entries[key]={row,btn,error:row.insertCell(),bytes:row.insertCell()};
  }
  function render(){
    if(!active||!source)return;
    if(!model) {
      selected=diag?VIDARates.colorTest():source;
      model=VIDARates.lab(selected,diag?VIDAAsk.simulate(selected,256,seed):sensor,seed);
    }
    const b=bits();
    const keys=["sparse","group","matched","fixed","none",...(b===1?["packet","ideal"]:["field"])];
    if(!keys.includes(method))method="group";
    current=Object.fromEntries(keys.map(key=>[key,model.trial(key,b)]));
    const q=current[method], control=current.fixed;
    for(const [key,item] of Object.entries(entries)){
      item.row.hidden=!current[key]&&key!=="field";
      item.btn.disabled=!current[key];
      item.btn.textContent=t(key);
      item.btn.setAttribute("aria-pressed",String(method===key));
      item.row.classList.toggle("chosen",method===key);
      item.error.textContent=current[key]?fmt(current[key].mse,2):t("fail");
      item.bytes.textContent=current[key]?fmt(current[key].bytes):"—";
    }
    set("rateReadout",b+(b===1?" bit":" bits"));
    set("rateBlocks",fmt(q.changed)+(lang?" changed blocks":" bloques con cambios"));
    set("rateCost",fmt(q.extra+q.reserve+491520)+" bits");
    set("rateWire",(lang?"Total on wire incl. alignment":"Total con alineación")+" · "+fmt(61440+q.bytes)+" bytes");
    set("rateName",t(method));set("rateWhy",help(method,b,q));
    set("rateDiff",method==="fixed"?t("ref"):comparison(control.mse,q.mse));
    const same=lang?" blocks match the original.":" bloques coinciden con el original.";
    const note=b===1?(lang?" A one-bit integer cannot fit ±1 noise. Groups share the cost.":" Un entero de un bit no admite ruido de ±1. Los grupos comparten el coste."):"";
    set("rateResult",(lang?"MSE of A is ":"El error de A es ")+fmt(control.mse,2)+". "+fmt(q.exact)+same+note);
    set("rateDetail",lang?"Extra signal in bits "+fmt(q.extra)+". Reserved zeros "+fmt(q.reserve)+". Byte alignment "+(q.bytes*8-q.extra-q.reserve)+" bits.":
      "Señal adicional de "+fmt(q.extra)+" bits, "+fmt(q.reserve)+" ceros de reserva y "+(q.bytes*8-q.extra-q.reserve)+" bits para cerrar el último byte.");
    $("rateSwap").setAttribute("aria-pressed",String(diag));set("rateSwap",t(diag?"restore":"swap"));
    $("example72").setAttribute("aria-pressed",String(!diag&&sourceIsChart));
    $("localLoad").setAttribute("aria-pressed",String(!diag&&!sourceIsChart));
    draw();
    summary();
  }
  function summary(){
    if(!active||!model||!$("rateSweep").open)return;
    const table=$("rateSteps").tBodies[0];
    table.replaceChildren();
    const keys=["field","sparse","group"], fixed=model.trial("fixed").mse;
    const found={};
    for(let b=1;b<=9;b++){
      const tr=table.insertRow(),th=document.createElement("th");
      th.scope="row";th.textContent=b;tr.append(th);
      for(const family of keys){
        const cell=tr.insertCell();
        if(family==="field"&&b===1){cell.textContent=t("fail");continue;}
        if(!fixed){cell.textContent="—";continue;}
        const err=model.trial(family,b).mse, value=100*(1-err/fixed);
        const btn=document.createElement("button");
        btn.textContent=fmt(value,1)+" %";
        btn.setAttribute("aria-label",t(family)+" · "+b+" bits · "+btn.textContent);
        if(5*err<=4*fixed&&!found[family]){found[family]=b;btn.className="firstPass";}
        btn.addEventListener("click",()=>{
          method=family;$("rateBits").value=String(b);mode="output";render();
          $("rateSweep").open=false;
          $("rateViews").scrollIntoView({block:"nearest"});
          $("rateBits").focus({preventScroll:true});
        });
        cell.append(btn);
      }
    }
    const label=keys.map(f=>t(f)+" · "+(found[f]?found[f]+(found[f]===1?" bit":" bits"):(lang?"no crossing":"sin cruce")));
    set("rateMinimum",fixed?label.join("  /  "):t("exact"));
  }
  $("rateSweep").addEventListener("toggle",summary);
  let sourceIsChart=true;
  function choose(){
    active=location.hash==="#pistas";
    for(const id of ["rateLab","rateIntro","bitsTitle"])$(id).hidden=!active;
    for(const id of ["askLab","askIntro","whereTitle"])$(id).hidden=active;
    for(const a of $("rateTabs").children){
      if((a.hash==="#pistas")===active)a.setAttribute("aria-current","page");
      else a.removeAttribute("aria-current");
    }
    if(!active){
      $("example72").setAttribute("aria-pressed",String(sourceIsChart));
      $("localLoad").setAttribute("aria-pressed",String(!sourceIsChart));
    }
    render();
  }
  $("rateBits").addEventListener("input",()=>{mode="output";render();});
  $("rateSwap").addEventListener("click",()=>{diag=!diag;model=null;mode=diag?"truth":"output";render();});
  for(const b of $("rateViews").children)b.addEventListener("click",()=>{mode=b.value;draw();});
  $("rateExport").addEventListener("click",()=>{
    if(!model)return;
    const rows=["method,b,seed,mse,blocks_exact,blocks_changed,omissions,initial_bits,payload_bits,reserved_zeros,alignment_bits,extra_bytes"];
    const add=(key,b)=>{
      const q=model.trial(key,b);
      rows.push([key,key==="fixed"?"":b,seed,q.mse,q.exact,q.changed,q.dropped,491520,q.extra,q.reserve,q.bytes*8-q.extra-q.reserve,q.bytes].join(","));
    };
    for(const key of ["none","fixed"])add(key,0);
    for(const key of ["packet","ideal"])add(key,1);
    for(let b=1;b<=9;b++){
      for(const key of ["sparse","group","matched"])add(key,b);
      if(b>1)add("field",b);
    }
    const link=document.createElement("a");
    link.download="vida-pistas.csv";link.href=URL.createObjectURL(new Blob([rows.join("\n")+"\n"],{type:"text/csv"}));
    document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),1500);
  });
  addEventListener("hashchange",choose);
  function translate(){
    lang=Number(document.documentElement.lang==="en");
    for(const item of document.querySelectorAll("[data-rate]"))item.textContent=t(item.dataset.rate);
    $("rateTabs").setAttribute("aria-label",t("experiment"));
    $("rateViews").setAttribute("aria-label",t("views"));
    choose();
  }
  function load(rgb,sim,chart,s){
    source=rgb;sensor=sim;sourceIsChart=chart;seed=s;
    diag=false;mode="output";model=null;
    choose();
  }
  return {translate,load};
}
