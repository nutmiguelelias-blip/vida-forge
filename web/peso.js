(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const labels=[...document.querySelectorAll("[data-en]")];
  for(const el of labels)el.dataset.es=el.textContent;
  let en=location.hash==="#en", mode=-1;
  const tr=(a,b)=>en?b:a;
  const num=n=>n.toLocaleString(en?"en-US":"es-MX");
  const fmt=pair=>pair.map(num).join(" · ");
  const noise=n=>n>0?"+"+n:n<0?"−1":"0";
  const element=(tag,word,style="")=>{
    const node=document.createElement(tag);
    node.className=style;
    node.textContent=word;
    return node;
  };
  function draw(id,x) {
    const area=$(id);
    area.replaceChildren();
    for(const v of x) {
      const block=element("b",String(v));
      block.style.color=v<118?"white":"#152342";
      block.style.background="rgb("+v+","+v+","+v+")";
      area.append(block);
    }
  }
  function build() {
    const mask=mode<0?(mode===-1?EX.negative:EX.positive):EX.last[mode].weights;
    const delta=mode<0?EX.difference:EX.last[mode].difference;
    const read=x=>[x.reduce((a,b)=>a+b,0),x.reduce((a,b,j)=>a+mask[j]*b,0)];
    const a=delta.map(x=>Math.max(x,0)), b=delta.map(x=>Math.max(-x,0));
    const A=read(a),B=read(b);
    draw("u",a);draw("v",b);
    $("eu").textContent=fmt(A);$("ev").textContent=fmt(B);
    $("weights").replaceChildren(...mask.map(x=>element("b",num(x))));
    $("up").setAttribute("aria-pressed",String(mode===-2));
    $("down").setAttribute("aria-pressed",String(mode===-1));
    const select=$("witness");
    select.replaceChildren(new Option(tr("Elegir uno de 25","Pick one of 25"),"-1"));
    EX.last.forEach(({weights},i)=>{
      select.add(new Option(String(i+1).padStart(2,"0")+"  /  "+weights.join(" · "),String(i)));
    });
    select.value=String(mode>=0?mode:-1);
    const panel=$("panel");
    panel.replaceChildren();
    const lo=Math.min(A[0],B[0])-1, hi=Math.max(A[0],B[0])+1;
    const low=Math.min(A[1],B[1])-1, high=Math.max(A[1],B[1])+1;
    panel.style.gridTemplateColumns="max-content repeat("+(hi-lo+1)+", minmax(0,1fr))";
    panel.append(element("span",""));
    for(let x=lo;x<=hi;x++)panel.append(element("span",String(x)));
    let both=0, preferred=null, first=null;
    function choose(button,pair,inA,inB) {
      for(const btn of panel.querySelectorAll("button"))btn.setAttribute("aria-pressed",String(btn===button));
      const caption=inA&&inB?tr("Hay empate","Ambiguous"):tr("Solo puede ser ","Only ")+(inA?"A":"B");
      const diff=(clean)=>noise(pair[0]-clean[0])+", "+noise(pair[1]-clean[1]);
      $("answer").textContent=caption+"  ·  "+fmt(pair);
      $("answer").parentElement.classList.toggle("shared",inA&&inB);
      const parts=[];
      if(inA)parts.push("A ("+diff(A)+")");
      if(inB)parts.push("B ("+diff(B)+")");
      $("explain").textContent=tr("Errores en suma y peso para ","Sum and weighted errors for ")+parts.join(tr(" o "," or "))+".";
    }
    for(let y=high;y>=low;y--) {
      panel.append(element("span",num(y),"axis"));
      for(let x=lo;x<=hi;x++) {
        const hit=r=>Math.abs(x-r[0])<=1&&Math.abs(y-r[1])<=1;
        const inA=hit(A),inB=hit(B);
        if(!inA&&!inB){panel.append(element("span","","none"));continue;}
        const btn=element("button",inA&&inB?"A+B":inA?"A":"B",inA&&inB?"common":inA?"one":"other");
        btn.setAttribute("aria-label",btn.textContent+" · "+fmt([x,y]));
        btn.addEventListener("click",()=>choose(btn,[x,y],inA,inB));
        if(inA&&inB){++both;preferred=btn;}
        if(!first||x===192&&y===444091)first=btn;
        panel.append(btn);
      }
    }
    $("matches").textContent=both===0?tr("Sin empate","No ties"):both===1?tr("1 empate","1 tie"):both+tr(" empates"," ties");
    $("matches").classList.toggle("pass",both===0);
    (preferred||first).click();
  }
  const fields=[0,1,2,3].map(j=>$("cw"+j));
  let checked=false;
  function resetChallenge(){
    checked=false;
    for(const input of fields)input.setAttribute("aria-invalid","false");
    $("verdict").className="";
    $("verdict").textContent=tr("Introduce los pesos y pulsa Comprobar pesos.","Enter the weights and select Check weights.");
  }
  function verify(){
    const weights=fields.map(input=>{
      const s=input.value.trim();
      const n=/^[0-9]+$/.test(s)?Number(s):NaN;
      const valid=Number.isSafeInteger(n)&&n>=0&&n<=4294967295;
      input.setAttribute("aria-invalid",String(!valid));
      return valid?n:null;
    });
    const out=$("verdict");
    checked=true;
    if(weights.includes(null)){
      out.className="no";
      out.textContent=tr("Revisa los campos marcados. Usa enteros sin separadores de miles.","Check the highlighted fields. Enter whole numbers without thousands separators.");
      return;
    }
    const r=CheckWeights(weights);
    out.className=r.safe?"ok":"no";
    out.replaceChildren();
    if(r.safe){
      out.append(element("strong",tr("No hay empates dentro del modelo.","No ties under these assumptions.")));
      out.append(element("p",num(r.trials)+tr(" casos de diferencias cubiertos. Máximo "," difference cases checked. Maximum ")+num(Math.max(...weights))+tr(" · suma "," · total ")+num(weights.reduce((a,b)=>a+b,0))+"."));
    }else{
      out.append(element("strong",tr("Empate en ","Tie at ")+fmt(r.common)));
      const titles=[tr("Bloque","Block"),tr("Sin ruido","Clean"),tr("Errores","Errors")];
      const table=element("table","");
      const first=element("tr","");
      for(const label of titles)first.append(element("th",label));
      table.append(first);
      for(const [j,x] of [r.first,r.second].entries()){
        const row=element("tr","");
        const values=["AB"[j]+"  ["+x.join(", ")+"]",fmt(r.clean[j]),r.errors[j].map(noise).join(", ")];
        for(let k=0;k<3;k++){
          const field=element("td",values[k]);field.dataset.t=titles[k];row.append(field);
        }
        table.append(row);
      }
      out.append(table);
    }
  }
  function use(weights){
    fields.forEach((box,j)=>{box.value=String(weights[j]);});
    verify();
  }
  for(const input of fields){
    input.addEventListener("input",resetChallenge);
    input.addEventListener("keydown",e=>{if(e.key==="Enter")verify();});
  }
  $("verify").addEventListener("click",verify);
  $("adopt").addEventListener("click",()=>use(mode<0?(mode===-1?EX.negative:EX.positive):EX.last[mode].weights));
  $("useBest").addEventListener("click",()=>use(EX.positive));

  function translate(){
    for(const el of labels)el.textContent=el.dataset[en?"en":"es"];
    document.documentElement.lang=en?"en":"es";
    document.title=tr("Una unidad","One unit")+" · V.I.D.A. Forge";
    $("language").textContent=tr("English","Español");$("language").lang=en?"es":"en";
    build();
    if(checked)verify();else resetChallenge();
  }
  $("down").addEventListener("click",()=>{mode=-1;build();});
  $("up").addEventListener("click",()=>{mode=-2;build();});
  $("witness").addEventListener("change",()=>{mode=Number($("witness").value);build();});
  $("language").addEventListener("click",()=>{en=!en;translate();});
  translate();
})();
