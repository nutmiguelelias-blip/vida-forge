"use strict";
// Esta demostración no recibe imágenes. Recorre todos los originales del caso visible.
(() => {
  const $ = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  let en = params.get("lang") === "en" || location.hash === "#en";
  let preset = Number(params.get("example") ?? 14);
  if (![0, 14, 18].includes(preset)) preset = 14;
  let p, y, m, plan, list, scoreA, scoreB, chosen;
  const tr = (es, english) => en ? english : es;
  const number = n => n.toLocaleString(en ? "en-US" : "es-MX");
  const signed = n => n === 0 ? "0" : (n > 0 ? "+" : "−") + number(Math.abs(n));
  const labels = Array.from(document.querySelectorAll("[data-en]")).map(node => [node,node.textContent]);

  function setLanguage() {
    document.documentElement.lang = en ? "en" : "es";
    for (const [el,es] of labels) el.textContent = tr(es,el.dataset.en);
    $("lang").textContent = tr("English","Español");
    $("lang").lang = tr("en","es");
    $("choices").setAttribute("aria-label",tr("Ejemplos","Examples"));
    $("prev").setAttribute("aria-label",tr("Anterior","Previous"));
    $("next").setAttribute("aria-label",tr("Siguiente","Next"));
    $("proof").href = "https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/REPARACION" + tr(".md",".en.md");
    $("proofBottom").href = $("proof").href;
    document.title = tr("¿Es seguro corregir?","Is it safe to correct?") + " · V.I.D.A. Forge";
  }
  function tiles(id, a) {
    const parent = $(id);
    const edit = id === "before" && m === 5;
    parent.replaceChildren();
    a.forEach((v,i) => {
      const el = document.createElement(edit ? "button" : "b");
      const level = Math.round(255*v/m);
      el.style.backgroundColor = "rgb("+[level,level,level].join(",")+")";
      el.style.color = level < 121 ? "#fff" : "#09121b";
      el.textContent = v;
      if (edit) {
        el.type="button";
        el.setAttribute("aria-label",tr("Casilla ","Cell ")+(i+1)+", "+v+tr(". Sumar uno y volver a cero después de cinco.",". Add one, back to zero after five."));
        el.addEventListener("click",()=>{
          p[i]=(p[i]+1)%(m+1);
          render(true);
          parent.children[i].focus({preventScroll:true});
        });
      }
      parent.append(el);
    });
  }
  function summary(key,score) {
    const q = plan[key];
    tiles(key,q);
    $(key+"Sum").textContent = tr("Suma ","Sum ")+RoundLab.sum(q);
    $(key+"Cap").textContent = signed(score.hi);
    $(key+"Cap").className = "cap "+(score.hi > 0 ? "danger" : "safe");
    $(key+"Count").textContent = score.worse === 0 ?
      tr("Ningún original perjudicado","No original harmed") :
      tr("Empeora ","Worse on ")+number(score.worse)+tr(" de "," of ")+number(list.length);
  }
  function updateChoice(i) {
    chosen = i;
    $("pick").value=i+1;
    $("index").textContent=tr("Caso ","Case ")+number(i+1)+tr(" de "," of ")+number(list.length);
    tiles("chosen",list[i]);
    $("prev").disabled=i===0;
    $("next").disabled=i===list.length-1;
    const scores=[plan.p,plan.balanced,plan.forced,plan.prudent].map(x=>RoundLab.loss(x,list[i]));
    const max = Math.max(1,...scores);
    const descriptions=[tr("Inicio","Initial"),tr("Suma cercana","Nearest sum"),
      tr("Menor riesgo","Best match"),tr("Opción prudente","Cautious choice")];
    $("bars").replaceChildren();
    for (let j=0;j<4;j++) {
      const line=document.createElement("div");
      line.className="bar";
      const label=document.createElement("span");
      label.textContent=descriptions[j];
      const track=document.createElement("div"), amount=document.createElement("span");
      track.className="track";
      amount.style.width=(100*scores[j]/max)+"%";
      track.append(amount);
      const n=document.createElement("b");
      n.textContent=number(scores[j]);
      line.append(label,track,n);
      $("bars").append(line);
    }
    const val=scores[3]-scores[0];
    $("explainer").textContent=tr("Para este original, el error de la opción prudente ","For this original the cautious choice ") +
      (val===0 ? tr("es igual al inicial.","leaves the initial error unchanged.") :
        tr("baja de ","reduces error from ")+number(scores[0])+tr(" a "," to ")+number(scores[3])+".")+
      tr(" Al cambiar el original, la corrección permanece igual."," Changing the original leaves the proposed correction unchanged.");
  }
  function render(restart) {
    plan = RoundLab.plan(p,y,m);
    list = RoundLab.truths(m,y);
    scoreA = RoundLab.assess(p,plan.balanced,list);
    scoreB = RoundLab.assess(p,plan.forced,list);
    const scoreFree = RoundLab.assess(p,plan.common,list);
    if (scoreB.hi!==plan.cap || scoreFree.hi!==plan.free) throw Error("Cálculos incompatibles");
    $("scale").textContent=tr("ESCALA ","SCALE ")+"0–"+m;
    $("startSum").textContent=RoundLab.sum(p);
    $("help").textContent=m===5 ?
      tr("Pulsa una casilla para sumar uno. Después de cinco vuelve a cero.","Tap a cell to add one. It returns to zero after five.") :
      tr("La escala va de negro a blanco. Para editar, vuelve al caso 14.","Black to white scale. Choose case 14 to edit the cells.");
    for(const button of document.querySelectorAll("[data-y]")) button.setAttribute("aria-pressed",Number(button.dataset.y)===preset);
    tiles("before",p);
    $("reading").max=m===5?21:20;
    $("reading").value=y;
    $("number").textContent=y<0?"−1":y;
    $("edge").textContent=$("reading").max;
    const lo=Math.max(0,y-1), hi=Math.min(4*m,y+1);
    $("allowed").textContent=(lo===hi?tr("Única suma posible · ","Only possible sum · ")+lo:
      tr("Sumas posibles · ","Possible sums · ")+Array.from({length:hi-lo+1},(_,k)=>lo+k).join(", "));
    $("total").textContent=number(list.length);
    summary("balanced",scoreA);
    summary("forced",scoreB);
    $("decision").dataset.safe=String(plan.feasible);
    $("outcome").textContent = !plan.feasible ? tr("Conviene abstenerse","Best to abstain") :
      plan.cap<0 ? tr("Hay una corrección segura","A safe correction exists") :
      RoundLab.compatible(p,y) ? tr("Se puede conservar el inicio","Keep the starting point") :
      tr("Es seguro, aunque puede haber empate","Safe, with possible ties");
    $("reason").textContent = !plan.feasible ?
      tr("La opción prudente deja la suma en ","The cautious choice leaves a sum of ")+RoundLab.sum(plan.prudent)+
      tr(". Ningún ajuste entero que cumpla la lectura protege a todos los originales.",". Every matching integer correction harms at least one possible original.") :
      tr("La opción prudente suma ","The cautious choice has a sum of ")+RoundLab.sum(plan.prudent)+
      tr(" y respeta la lectura. En el peor caso, el cambio de error es "," and matches the sensor. Its worst change in error is ")+signed(plan.cap)+".";
    tiles("prudent",plan.prudent);
    tiles("free",plan.common);
    $("formulaNote").textContent = plan.gap ?
      tr("La corrección con menor riesgo sin exigir la suma válida queda fuera de la banda. El precio adicional de cumplirla es ","The unrestricted optimum falls outside the band. Matching the sum costs an extra ")+
      "1 + 2 × "+plan.margin+" = "+plan.cost+"." : tr("El óptimo sin restricciones ya cumple la lectura. El coste adicional es cero.","The unrestricted optimum already matches the reading. The extra cost is zero.");
    $("formula").textContent = signed(plan.free)+" + "+plan.cost+" = "+signed(plan.cap);
    $("pick").max=list.length;
    $("pick").disabled=list.length===1;
    updateChoice(restart?scoreA.index:Math.min(chosen,list.length-1));
  }
  function start(v) {
    preset=v; m=v===14?5:255;
    p=Array(4).fill(m===5?2:4);
    y=v;
    render(true);
  }
  $("lang").addEventListener("click",()=>{en=!en;setLanguage();render(false);});
  $("reset").addEventListener("click",()=>start(preset));
  for(const button of document.querySelectorAll("[data-y]")) button.addEventListener("click",()=>start(Number(button.dataset.y)));
  $("reading").addEventListener("input",e=>{y=Number(e.target.value);render(true);});
  $("pick").addEventListener("input",e=>updateChoice(Number(e.target.value)-1));
  $("prev").addEventListener("click",()=>updateChoice(Math.max(chosen-1,0)));
  $("next").addEventListener("click",()=>updateChoice(Math.min(chosen+1,list.length-1)));
  $("worstA").addEventListener("click",()=>updateChoice(scoreA.index));
  $("worstB").addEventListener("click",()=>updateChoice(scoreB.index));
  setLanguage();
  start(preset);
})();
