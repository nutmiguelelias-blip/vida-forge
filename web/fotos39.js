"use strict";
(() => {
  const D=@@DATA@@;
  const $=key=>document.getElementById(key);
  const link=new URLSearchParams(location.search);
  const variants={
    native:["FLUX protegido","Protected FLUX"],certified:["Filtro anterior","Earlier filter"],
    projected:["Proyección habitual","Usual projection"],prudent:["Regla prudente","Cautious rule"],
    forced:["Regla obligatoria","Forced rule"],classic:["Cúbica","Cubic"],classic_plus:["Cúbica y prudente","Cubic + cautious"],
    common:["Redondeo común","Common rounding"],hybrid:["Híbrida","Hybrid"],balanced:["Proyección repartida","Balanced projection"],
    cascade:["En dos etapas","Two-stage"],shift:["Lectura desplazada","Shifted reading"]
  };
  const tr=(a,b)=>en?b:a;
  let en=link.get("lang")==="en";
  const name=k=>variants[k][en?1:0];
  const lines=Array.from(document.querySelectorAll("[data-en]")).map(n=>[n,n.textContent]);
  const defaults="prudent-certified";
  const pairs=["prudent-certified","prudent-projected","cascade-certified","prudent-native","cascade-prudent","prudent-hybrid","common-certified","forced-projected","prudent-forced","prudent-classic","prudent-classic_plus","classic_plus-classic","hybrid-certified","balanced-projected","shift-native"];
  const population=["","commons","inaturalist"];
  const order=["worst","best","weight","rough"];
  function safe(xs,key){return xs.includes(link.get(key))?link.get(key):xs[0];}
  let pair=safe(pairs,"pair"),source=safe(population,"source"),sort=safe(order,"sort");
  let focus=link.get("id")||"",filter="any",page=0,set=[],subset=[],current,reference;
  const fmt=(x,digits=2)=>Number(x).toLocaleString(en?"en-US":"es-ES",{minimumFractionDigits:digits,maximumFractionDigits:digits}).replace("-","−");
  const pc=(x,k=2)=>fmt(x,k)+(en?"%":" %");
  const rel=(a,b)=>100*(1-a/b);
  const signed=v=>v<0?"bad":v>0?"good":"same";
  const txt=(id,s)=>{$(id).textContent=s};
  const limit=(r)=>r<0?"m":r===0?"e":r<9.55?"p":"h";
  const node=(tag,s,cls="")=>{const x=document.createElement(tag);if(s!==null)x.textContent=s;if(cls)x.className=cls;return x};
  const mean=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
  const med=xs=>{const t=xs.slice().sort((a,b)=>a-b);return (t[Math.floor((t.length-1)/2)]+t[Math.floor(t.length/2)])/2};
  const interval=x=>pc(x[0])+tr(" a "," to ")+pc(x[1]);
  const external=(href,caption)=>{
    const a=node("a",caption);a.href=href;a.rel="noreferrer noopener";a.target="_blank";return a;
  };
  function header(){
    document.documentElement.lang=tr("es","en");
    document.title=tr("La prueba del 9,55 %","The 9.55% test")+" · V.I.D.A. Forge";
    for(const [el,es] of lines)el.textContent=tr(es,el.dataset.en);
    txt("lang",tr("English","Español"));
    $("report").href="https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/FOTOS-NUEVAS.md"+tr("","#english");
    $("lang").lang=tr("en","es");
    $("testMark").hidden=!D.fixture;
    txt("deck",tr("Antes vimos una reducción del error del 9,55 % en 16 fotos conocidas. Fijamos las reglas y lo intentamos de nuevo con 144 fotos de 144 créditos distintos.",
      "An earlier test reduced error by 9.55% on 16 known images. We fixed the rules and repeated it on 144 new photographs with 144 distinct credits."));
    const a=D.main;
    txt("point",pc(a.pct,3));
    txt("ci",tr("Intervalo del 95 % · ","95% interval · ")+interval(a.ci));
    let t=a.ci[1]<9.55?tr("El intervalo quedó por debajo de la meta","The interval fell below target"):
       a.ci[0]>=9.55?tr("El intervalo alcanzó la meta","The interval met the target"):
       tr("El intervalo incluye el umbral","The interval includes the threshold");
    txt("verdict",t);
    txt("verdictNote",tr("Frente al filtro anterior, el error medio pasó de ","Against the earlier filter, mean error went from ")+fmt(a.baseline,3)+tr(" a "," to ")+fmt(a.mse,3)+". "+tr("El cálculo conserva juntas las dos semillas de cada foto.","Both seeds stay together within a photograph."));
    $("pair").replaceChildren();
    for(const key of pairs){
      let [x,y]=key.split("-");
      $("pair").append(new Option(name(x)+tr(" frente a "," vs ")+name(y),key));
    }
    $("pair").value=pair;$("source").value=source;$("sort").value=sort;$("filter").value=filter;
    $("dots").setAttribute("aria-label",tr("Selecciona una foto","Select a photograph"));
    $("split").setAttribute("aria-label",tr("Separación de imágenes","Image divider"));
    const v=D.metrics.prudent,s=D.metrics.shift;
    txt("prose",tr("Cada grupo reúne cuatro valores de un canal. En el panel completo, la versión prudente aumentó el error de ","Each group holds four values from one channel. Across the full panel, the cautious rule increased error in ")+fmt(v.worse,0)+tr(" grupos frente a la propuesta inicial. Pese a ello, aumentó el de "," groups against the initial proposal. It still increased error in ")+fmt(v.pixel_harm,0)+tr(" componentes individuales."," individual pixel components."));
    const harm=$("harm");harm.replaceChildren();
    const hs=node("div",null);
    for(let s of [tr("Opción","Output"),"MSE",tr("Fuera de banda","Unmatched"),tr("Con más error","Harmed")])hs.append(node("b",s));
    harm.append(hs);
    for(const k of ["native","projected","certified","prudent","cascade","forced","shift"]){
      const m=D.metrics[k],r=node("div",null);
      r.append(node("span",name(k)),node("span",fmt(m.mse,2)),node("span",pc(m.misses_pct)),node("b",fmt(m.worse,0),m.worse?"bad":"good"));harm.append(r)
    }
    txt("harmHint",tr("Se comparan las 144 fotos contra su inicio en cada semilla. El último recuento usa ","All 144 photographs are compared to their own starting point per seed. Counts cover ")+fmt(v.groups,0)+tr(" grupos relacionados. La consistencia se mide con la lectura real de la escena."," related groups. Agreement always uses the actual recorded reading."));
    txt("shiftNote",tr("Al desplazar las sumas un bloque a la derecha, el error aumentó en ","Moving the sums one block to the right raised the error in ")+pc(s.harm_pct)+tr(" de los grupos. Una mala alineación invalida el supuesto del teorema. Este control deliberado queda fuera del resultado principal."," of the groups. Misalignment breaks the theorem’s assumptions. This deliberate control is separate from the primary result."));
  }
  function averageView(){
    const a=mean(set.map(x=>x.a)),b=mean(set.map(x=>x.b)),r=rel(a,b);
    const all=$("averages");all.replaceChildren();
    for(let [n,x] of [[name(current),a],[name(reference),b]]){
      const el=node("div",null,"avg"),bar=node("div",null,"rail"),fill=node("i",null);
      fill.style.width=100*x/Math.max(a,b)+"%";
      bar.append(fill);el.append(node("span",n),bar,node("strong",fmt(x,3)));all.append(el);
    }
    txt("r",pc(r,3));$("r").className=signed(r);
    txt("median",pc(med(set.map(x=>x.change)),3));
    txt("wins",set.filter(v=>v.change>0).length+" / "+set.length);
    txt("losses",set.filter(v=>v.change<0).length+" / "+set.length);
    const w=source?D.panels[source][pair]:D.tests[pair];
    const c=w?tr("Intervalo del 95 % · ","95% interval · ")+interval(w.ci)+". ":"";
    txt("pairNote",c+tr("Una reducción positiva favorece el primer método. El veredicto de arriba siempre usa las 144 fotos y el filtro anterior.","A positive reduction favours the first method. The headline always uses all 144 photographs and the previous filter."));
  }
  function details(){
    const v=subset.find(q=>q.id===focus),f=$("focus");
    f.hidden=!v;
    $("view").hidden=!v||!D.privateView;
    if(!v)return;
    const title=v.title||tr("Escena ","Scene ")+v.no;
    f.replaceChildren(node("p",v.source==="commons"?"Wikimedia Commons":"iNaturalist","kicker"),node("h3",title));
    const note=node("p",null),direction=node("strong",pc(v.change,3),signed(v.change));
    note.append(tr("Reducción · ","Reduction · "),direction," · "+name(current)+" "+fmt(v.a,3)+" · "+name(reference)+" "+fmt(v.b,3)+".");
    f.append(note);
    const info=node("p",null,"small");
    info.append(v.author+" · "+v.date+" · ",external(v.terms,v.license)," · ",external(v.page,tr("Ficha original ↗","Source page ↗")));
    f.append(info);
    if(D.privateView){
      const root="media/"+v.id+"/",k=$("seed").value+"/";
      $("hiddenOption").hidden=pair!==defaults;
      const alt=pair===defaults&&$("alternative").checked;
      $("orig").src=root+(alt?"alt.png":"ref.png");
      txt("referenceTitle",alt?tr("Alternativa sintética","Synthetic alternative"):tr("Recorte de referencia","Reference crop"));
      $("alternateNote").hidden=!alt;
      if(alt){
        const proof=D.counter[v.id];
        txt("alternateNote",tr("No es otra foto. Se eligió matemáticamente un dibujo posible para desafiar el umbral del 9,55 %. Con él y las dos semillas, la reducción de esta escena sería ","This is a mathematical counterexample candidate for the 9.55% target, not another photo. With the two seeds, this scene’s reduction would be ")+pc(proof,4)+tr(". Las respuestas de los filtros siguen siendo las mismas. La tabla conserva la foto auténtica.",". The correction outputs are unchanged. The table still refers to the real photograph."));
      }
      $("after").src=root+k+current+".png";
      $("before").src=root+k+reference+".png";
      $("delta").src=root+k+(alt?"alternate":pair)+".png";
      txt("overlayTitle",name(reference)+" / "+name(current));
      txt("leftCap",name(reference));txt("rightCap",name(current));
      txt("visualNote",tr("El verde indica menos error con el primer método, el coral más error y el gris empate. Se compara la suma de cuadrados de cada bloque RGB. La tabla promedia dos semillas. El mapa corresponde a la semilla que elegiste. Recortes y reconstrucciones para revisión local.",
         "Teal shows lower error for the first method, coral higher error and grey a tie. The map compares squared error per RGB block. The table averages two seeds. The image shows the selected seed. Crops and reconstructions for local review."));
      for(const el of ["before","after","orig","delta"])$(el).alt=title;
    }
  }
  function select(id){
    focus=id;
    const rank=subset.findIndex(s=>s.id===id);
    if(rank>=0)page=Math.floor(rank/12);
    for(const b of $("dots").children)b.classList.toggle("selected",b.dataset.key===id);
    details();list();
  }
  function caption(v){return (v.source==="commons"?"WC":"IN")+" "+v.no}
  function describe(v){return caption(v)+" · "+pc(v.change,3)+" · "+v.title}
  function list(){
    const panel=$("rows"),end=Math.ceil(subset.length/12);panel.replaceChildren();
    $("prev").disabled=page===0;
    $("next").disabled=page>=end-1;
    $("csv").disabled=!subset.length;
    txt("pageLabel",end?(page+1)+" / "+end:"0 / 0");
    if(!subset.length)return;
    const h=node("div",null,"row heading");
    for(const t of [tr("Escena","Scene"),tr("Método","Method"),tr("Rival","Baseline"),tr("Reducción","Reduction")])h.append(node("span",t));
    panel.append(h);
    for(const v of subset.slice(page*12,page*12+12)){
      const row=node("button",null,"row"+(v.id===focus?" selected":""));
      row.type="button";row.title=describe(v);row.setAttribute("aria-label",describe(v));
      row.append(node("span",caption(v)),node("span",fmt(v.a)),node("span",fmt(v.b)),node("b",pc(v.change,2),signed(v.change)));
      row.onclick=()=>{select(v.id);$("focus").scrollIntoView({block:"start"})};
      panel.append(row)
    }
  }
  function update(keep=false){
    [current,reference]=pair.split("-");
    set=D.rows.filter(r=>!source||r.source===source).map(r=>({...r,a:r[current],b:r[reference],change:rel(r[current],r[reference])}));
    subset=set.filter(v=>filter==="any"||(filter==="under"&&v.change<9.55)||(filter==="loss"&&v.change<0)||(filter==="win"&&v.change>0)||(filter==="tie"&&v.change===0));
    subset.sort((x,y)=>(sort==="worst"?x.change-y.change:sort==="best"?y.change-x.change:sort==="weight"?y.b-x.b:x.rank-y.rank)||x.no-y.no);
    averageView();
    txt("explain",tr("Cada casilla es una fotografía. Pulsa para ver el caso. El filtro solo cambia esta sección. Se muestran ","Each tile is one photograph. Select it to inspect the case. Filtering affects this section only. Showing ")+subset.length+tr(" de "," of ")+set.length+".");
    const panel=$("dots");panel.replaceChildren();
    for(const v of subset){
      const btn=node("button",v.no,"dot");
      btn.type="button";btn.dataset.score=limit(v.change);btn.dataset.key=v.id;btn.title=describe(v);btn.setAttribute("aria-label",btn.title);
      btn.onclick=()=>{select(v.id);if(innerWidth<750)$("focus").scrollIntoView({block:"center"})};
      panel.append(btn);
    }
    const legend=$("rangeKey");legend.replaceChildren();
    for(const [code,t,c] of [["m",tr("Más error","More error"),"bad"],["e",tr("Empate","Tie"),"same"],["p",tr("Mejora menor al 9,55 %","Improves below 9.55%"),"good"],["h",tr("Al menos 9,55 %","At least 9.55%"),"plus"]]){
      const n=subset.filter(v=>limit(v.change)===code).length;legend.append(node("span",n+" · "+t,c));
    }
    page=0;
    $("empty").hidden=!!subset.length;
    select(keep&&subset.some(r=>r.id===focus)?focus:subset[0]?.id||"")
  }
  $("lang").onclick=()=>{en=!en;header();update(true)};
  $("pair").onchange=e=>{pair=e.target.value;update()};
  $("source").onchange=e=>{source=e.target.value;update()};
  $("filter").onchange=e=>{filter=e.target.value;update()};
  $("sort").onchange=e=>{sort=e.target.value;update()};
  $("reset").onclick=()=>{pair=defaults;source="";sort="worst";filter="any";header();update()};
  $("next").onclick=()=>{if((page+1)*12<subset.length)select(subset[(page+1)*12].id)};
  $("prev").onclick=()=>{if(page>0)select(subset[(page-1)*12].id)};
  $("seed").onchange=details;
  $("alternative").onchange=details;
  $("split").oninput=e=>$("mix").style.setProperty("--amount",e.target.value+"%");
  $("csv").onclick=()=>{
    const head=["id","source","group","rank","candidate","baseline","candidate_mse","baseline_mse","percent"];
    const body=[head.join(","),...subset.map(v=>[v.id,v.source,v.group,v.rank,current,reference,v.a,v.b,v.change].join(","))].join("\n")+"\n";
    const url=URL.createObjectURL(new Blob([body],{type:"text/csv;charset=utf-8"})),el=node("a",null);
    el.href=url;el.download="vida-"+pair+".csv";el.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
  };
  header();update(true);
})();
