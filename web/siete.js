"use strict";
(() => {
  const $=key=>document.getElementById(key);
  const q=new URLSearchParams(location.search);
  const A=[2,2,1,1], B=[2,2,2,2], start=[0,0,0,0];
  const loss=(x,a)=>x.reduce((s,z,i)=>s+(z-a[i])**2,0);
  const sum=x=>x.reduce((a,b)=>a+b,0);
  const state=[[3,1,1,1],[1,3,2,2]];
  for(let a=0;a<=8;a++) for(let b=0;b<=8-a;b++) for(let c=0;c<=8-a-b;c++)
    for(let d=0;d<=8-a-b-c;d++){
      const x=[a,b,c,d];
      if(sum(x)<6 || state.slice(0,2).some(z=>z.every((v,i)=>v===x[i])))continue;
      state.push(x);
    }
  if(state.length!==369)throw Error("Combinaciones");
  const totals=[0,0,0];
  for(const x of state){
    const u=loss(x,A),v=loss(x,B);
    totals[Math.sign(u-v)+1]++;
    if(v-u!==6-2*(x[2]+x[3]) || Math.max(v,u)>=loss(x,start))throw Error("Cotejo");
  }
  let en=q.get("lang")==="en";
  let index=q.get("case")==="2"?1:0, shown=false, paid=false, vote="";
  const tr=(es,eng)=>en?eng:es;
  const labels=Array.from(document.querySelectorAll("[data-en]")).map(n=>[n,n.textContent]);
  function draw(parent,nums) {
    parent.replaceChildren();
    for(let i=0;i<4;i++){
      const item=document.createElement("span");
      if(nums) {
        const v=nums[i], b=Math.round(32+27*v);
        item.textContent=v;
        item.style.backgroundColor="rgb("+[b,b,b].join(",")+")";
        item.style.color=b<125?"white":"#112436";
      } else { item.className="hidden";item.textContent="?"; }
      parent.append(item);
    }
  }
  function render(){
    document.documentElement.lang=en?"en":"es";
    for(const [e,es] of labels)e.textContent=tr(es,e.dataset.en);
    document.title=tr("La lectura de siete","A reading of seven")+" · V.I.D.A. Forge";
    $("lang").textContent=tr("English","Español");
    $("lang").lang=tr("en","es");
    $("more").href="https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html"+tr("","?lang=en");
    $("num").textContent=tr("Dibujo ","Drawing ")+(index+1)+tr(" de "," of ")+state.length;
    $("index").value=index+1;
    $("index").setAttribute("aria-label",tr("Dibujo","Drawing"));
    $("prev").setAttribute("aria-label",tr("Anterior","Previous"));
    $("next").setAttribute("aria-label",tr("Siguiente","Next"));
    $("prev").disabled=index===0;$("next").disabled=index===state.length-1;
    const x=state[index], lower=x[2]+x[3], bit=Number(lower>=4);
    draw($("tilesA"),A);draw($("tilesB"),B);draw($("hidden"),shown?x:null);
    for(const key of ["A","B"]){
      $("card"+key).dataset.choice=vote===key?"yes":"no";
      $("vote"+key).setAttribute("aria-pressed",String(vote===key));
      $("vote"+key).disabled=shown;
    }
    for(const i of [0,1])$("ex"+(i+1)).setAttribute("aria-pressed",String(index===i));
    $("reveal").textContent=shown?tr("Ocultar","Hide"):tr("Abrir original","Reveal original");
    $("masked").textContent=shown?tr("Dibujo real","Selected drawing"):tr("Bajo cubierta","Under cover");
    $("actualSum").textContent=shown?tr("Suma ","Sum ")+sum(x):tr("Puede sumar 6, 7 u 8","Sum can be 6, 7 or 8");
    $("add").textContent=paid?tr("Quitar pista","Remove hint"):tr("Pedir 1 bit","Ask for 1 bit");
    $("cost").textContent=paid?"+1 bit":tr("0 bits","0 bits");
    $("hint").textContent=!paid?tr("¿La fila inferior del original suma 4 o más? Solo quien ve el original puede responder con certeza.","Does the bottom row of the original sum to 4 or more? Only someone with the original can answer with certainty."):(bit?tr("1 · Sí. Gana B. No hace falta conocer las cuatro casillas.","1 · Yes. B wins. We do not need the entire drawing."):tr("0 · No. A gana o empata.","0 · No. A wins or ties."));
    if(shown)$("hint").textContent+=tr(" La fila inferior suma "," The lower row sums to ")+lower+".";
    $("errors").replaceChildren();
    const values=[loss(x,start),loss(x,A),loss(x,B)];
    const [zero,a,b]=values;
    for(let i=0;i<3;i++){
      const r=document.createElement("div");
      r.className="row";
      const caption=document.createElement("span");
      caption.textContent=[tr("Inicio","Start"),tr("Opción A","Choice A"),tr("Opción B","Choice B")][i];
      const v=document.createElement("strong");v.textContent=shown?values[i]:"—";
      const rail=document.createElement("div");rail.className="rail";
      const size=document.createElement("b");size.style.width=(shown?values[i]*100/zero:0)+"%";
      rail.append(size);r.append(caption,rail,v);$("errors").append(r);
    }
    let msg;
    if(!shown) msg=vote?tr("Elegiste ","You chose ")+vote+tr(". Abre el original para comprobarlo.",". Reveal the original to check.") :
      tr("Elige A o B. Para comparar los errores, abre el original.","Choose A or B. Reveal the original to compare the errors.");
    else{
      const winner=a===b?"":a<b?"A":"B";
      msg=winner?tr("Gana ","Winner · ")+winner+". ":tr("Hay empate. ","It is a tie. ");
      if(vote)msg+=tr("Elegiste ","You chose ")+vote+". ";
      msg+=tr("Ambos cambios mejoran los cuatro ceros. Menos error es mejor.","Both corrections improve on the four zeroes. Lower is better.");
    }
    $("feedback").textContent=msg;
    ["wonA","ties","wonB"].forEach((k,i)=>{
      $(k).textContent=totals[i]+" / "+state.length;
      document.querySelectorAll(".dist span")[i].style.width=100*totals[i]/state.length+"%";
    });
  }
  function reset(n){
    index=n;paid=false;vote="";shown=false;render();
  }
  for(const k of ["A","B"])$("vote"+k).onclick=()=>{if(!shown){vote=k;render();}};
  $("ex1").onclick=()=>reset(0);
  $("ex2").onclick=()=>reset(1);
  $("random").onclick=()=>reset((index+1+Math.floor(Math.random()*(state.length-1)))%state.length);
  $("reveal").onclick=()=>{shown=!shown;if(!shown)vote="";render();};
  $("add").onclick=()=>{paid=!paid;render();};
  $("prev").onclick=()=>reset(Math.max(0,index-1));
  $("next").onclick=()=>reset(Math.min(state.length-1,index+1));
  $("index").oninput=e=>reset(Number(e.target.value)-1);
  $("lang").onclick=()=>{en=!en;render();};
  render();
})();
