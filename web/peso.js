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
  function translate(){
    for(const el of labels)el.textContent=el.dataset[en?"en":"es"];
    document.documentElement.lang=en?"en":"es";
    document.title=tr("Una unidad","One unit")+" · V.I.D.A. Forge";
    $("language").textContent=tr("English","Español");$("language").lang=en?"es":"en";
    build();
  }
  $("down").addEventListener("click",()=>{mode=-1;build();});
  $("up").addEventListener("click",()=>{mode=-2;build();});
  $("witness").addEventListener("change",()=>{mode=Number($("witness").value);build();});
  $("language").addEventListener("click",()=>{en=!en;translate();});
  translate();
})();
