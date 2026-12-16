/* Todo el cálculo se queda en el navegador. El descodificador solo recibe el código. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const text = (id, s) => { $(id).textContent = s; };
  const presets = {diagA:[232,38,38,232],diagB:[38,232,232,38],zeros:[0,0,0,0]};
  const x = [...presets.diagA], errors = [1,-1];
  const labels = [...document.querySelectorAll("[data-en]")];
  for (const label of labels) label.dataset.es = label.textContent;
  let en = location.hash === "#en", from = 0, readings = [];
  const tr = (a,b) => en ? b : a;
  const number = n => n.toLocaleString(en ? "en-US" : "es-MX");
  const hex = n => n.toString(16).padStart(9,"0").toUpperCase();
  function pixels(id, values) {
    const grid = $(id);
    grid.replaceChildren();
    for (let i=0;i<4;i++) {
      const n = values?.[i], b = document.createElement("b");
      b.textContent = n ?? "·";
      b.style.backgroundColor = n === undefined ? "#fff" : "rgb("+n+","+n+","+n+")";
      b.style.color = n < 118 ? "white" : "#0b1834";
      b.setAttribute("aria-label", "ABCD"[i]+" = "+(n??"?"));
      grid.append(b);
    }
  }
  function bits(id, n, width, compared=n) {
    const field = $(id);
    field.replaceChildren();
    const other = compared.toString(2).padStart(width,"0");
    const digits = n===null ? " ".repeat(width) : n.toString(2).padStart(width,"0");
    [...digits].forEach((digit,i) => {
      const b = document.createElement("i");
      b.textContent = digit;
      b.classList.toggle("on",digit==="1");
      b.classList.toggle("altered",n!==null && digit!==other[i]);
      field.append(b);
    });
  }
  function read() {
    const input = $("code").value.trim();
    const value = /^[0-9a-f]{9}$/i.test(input) ? parseInt(input,16) : null;
    const valid = value !== null && value < Joint.size;
    $("code").setAttribute("aria-invalid",String(!valid));
    $("flip").disabled = !valid;
    $("reset").disabled = value===from;
    bits("bothbits",value,36,from);
    $("target").parentElement.classList.toggle("problem",value!==from);
    if (!valid) {
      pixels("target",null);
      text("state",value===null ? tr("Faltan nueve dígitos válidos","Nine valid digits needed") : tr("Código reservado","Reserved code"));
      text("readout","");
      text("why",tr("Usa nueve cifras del 0 al 9 o letras de la A a la F. El último código válido es 8FFFFFFFF.","Use nine digits from 0 to 9 or letters A to F. The last valid code is 8FFFFFFFF."));
      return;
    }
    const pair = Joint.unpack(value);
    const output = Joint.recover(...pair);
    pixels("target",output);
    text("readout",tr("Suma ","Sum ")+number(pair[0])+tr(" · Índice "," · Index ")+number(pair[1]));
    const same = output.every((v,i)=>v===x[i]);
    const ok = pair.every((v,i)=>v===readings[i]);
    text("state",ok ? tr("Todo coincide","Exact match") : same ?
      tr("Mismos píxeles, otra lectura","Same pixels, new reading") : tr("Otro bloque válido","Another valid block"));
    text("why",ok ? tr("Se recuperaron ambas mediciones y los cuatro píxeles.","Both readings and all four pixels were recovered.") :
        tr("La comparación detectó el cambio. El código por sí solo parece válido.","The comparison caught the change. The code alone looks valid."));
  }
  function update(keep=false) {
    pixels("source",x);
    for (let j=0;j<4;j++) {
      $("p"+j).value = x[j];
      $("p"+j).setAttribute("aria-label",tr("Píxel ","Pixel ")+"ABCD"[j]);
    }
    for (const [id,pattern] of Object.entries(presets))
      $(id).setAttribute("aria-pressed",String(x.every((v,i)=>pattern[i]===v)));
    for (let j=0;j<2;j++) {
      const field = $("e"+(j+1));
      field.setAttribute("aria-label",j ? tr("Error del índice","Index error") : tr("Error de suma","Sum error"));
      for (const button of field.children)
        button.setAttribute("aria-pressed",String(Number(button.value)===errors[j]));
    }
    readings = Joint.measure(x,...errors);
    text("sum",number(readings[0])); text("idx",number(readings[1]));
    bits("sumbits",readings[0]+1,10); bits("idxbits",readings[1]+1,27);
    from = Joint.pack(...readings);
    if (!keep) $("code").value = hex(from);
    read();
  }
  for (let i=0;i<4;i++) {
    const label = document.createElement("label");
    const p = document.createElement("input");
    p.type="range"; p.min="0"; p.max="255"; p.id="p"+i;
    p.addEventListener("input",()=>{x[i]=Number(p.value);update();});
    label.append("ABCD"[i],p);
    $("controls").append(label);
  }
  for (let i=0;i<2;i++) for (const v of [-1,0,1]) {
    const b = document.createElement("button");
    b.type="button"; b.value=String(v); b.textContent=["−1","0","+1"][v+1];
    b.addEventListener("click",()=>{errors[i]=v;update();});
    $("e"+(i+1)).append(b);
  }
  for (const [id,p] of Object.entries(presets))
    $(id).addEventListener("click",()=>{x.splice(0,4,...p);update();});
  $("mix").addEventListener("click",()=>{x.splice(0,4,...crypto.getRandomValues(new Uint8Array(4)));update();});
  $("code").addEventListener("input",read);
  $("reset").addEventListener("click",()=>update());
  $("flip").addEventListener("click",()=>{
    const current = parseInt($("code").value.trim(),16);
    // Cambiar solo el bit 12. Los operadores binarios de JS truncan los enteros largos.
    $("code").value = hex(current + (Math.floor(current/4096)%2 ? -4096 : 4096));
    read();
  });
  function language() {
    document.documentElement.lang = en?"en":"es";
    document.title = tr("Dos lecturas","Two readings")+" · V.I.D.A. Forge";
    text("language",tr("English","Español"));
    $("language").lang=en?"es":"en";
    for (const e of labels) e.textContent = e.dataset[en?"en":"es"];
  }
  $("language").addEventListener("click",()=>{en=!en;language();update(true);});
  language();update();
})();
