"use strict";
const $=k=>document.getElementById(k);
const {methods,scenes}=JSON.parse($("scores").textContent);
const labels=[...document.querySelectorAll("[data-en]")];
for(const el of labels)el.dataset.es=el.textContent;
const frames=[...document.querySelectorAll(".frame")];
const pics=[...document.querySelectorAll("canvas")];
const outs=[...document.querySelectorAll("output")];
const groups={all:["Todas","All"],mountains:["Montañas","Mountains"],forests:["Bosques","Forests"],
  waterfalls:["Cascadas","Waterfalls"],flowers:["Flores","Flowers"],fruit:["Frutas","Fruit"],
  bridges:["Puentes","Bridges"],ships:["Barcos","Ships"],buildings:["Edificios","Buildings"]};
const sorts={diff:["Mayor descenso de MSE","Largest drop in MSE"],harm:["Mayor aumento de MSE","Largest rise in MSE"],
  relative:["Mayor mejora en %","Largest relative gain"],worst:["Mayor pérdida en %","Largest relative loss"],
  catalogue:["Orden de catálogo","Catalogue order"]};
const views={rgb:["Imágenes","Images"],error:["Error absoluto","Absolute error"],block:["Bloques exactos","Exact blocks"]};
let lang=location.hash==="#en"?1:0,keys=[],selected=-1,loaded=-1,version=0;
let pixels=[],pos=[128,128],gallery={};
const tr=(a,b)=>lang?b:a;
const fmt=(x,d=2)=>x.toLocaleString(lang?"en-US":"es-MX",{minimumFractionDigits:d,maximumFractionDigits:d});
function options(id,data,initial){
  const key=$(id).value||initial;
  $(id).replaceChildren(...Object.entries(data).map(([k,v])=>new Option(v[lang],k,false,k===key)));
}
function values(i){
  const m=scenes[i].metrics;
  const x=m[$("a").value].mean,y=m[$("b").value].mean;
  return {diff:x-y,harm:y-x,relative:100*(1-y/x),worst:100*(y/x-1),catalogue:-i};
}
function sorted(reset){
  const group=$("group").value,order=$("order").value;
  keys=scenes.map((_,i)=>i).filter(i=>group==="all"||scenes[i].category===group);
  keys.sort((i,j)=>values(j)[order]-values(i)[order]||i-j);
  if(reset||!keys.includes(selected))selected=keys[0];
  $("scene").replaceChildren(...keys.map(i=>{
    const row=scenes[i],pct=values(i).relative;
    return new Option(row.id+" · "+(pct>0?"+":"")+fmt(pct)+" %",i,false,i===selected);
  }));
  render();
}
async function decode(src){
  const img=new Image();img.src=src;await img.decode();
  if(img.naturalWidth!==256||img.naturalHeight!==256)throw Error("RGB");
  const c=document.createElement("canvas");c.width=c.height=256;
  const ctx=c.getContext("2d");ctx.drawImage(img,0,0);
  return ctx.getImageData(0,0,256,256);
}
function paint(truth,pic,mode){
  if(mode==="rgb")return pic;
  const map=new ImageData(256,256), a=truth.data,b=pic.data,z=map.data;
  const err=i=>Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
  for(let y=0;y<256;y++)for(let x=0;x<256;x++){
    const i=4*(y*256+x);
    let v=0;
    if(mode==="error")v=Math.min(1,err(i)/(3*64));
    else{
      const j=4*((y&254)*256+(x&254));
      v=Number(err(j)+err(j+4)+err(j+1024)+err(j+1028)===0);
    }
    z[i]=15+v*240;z[i+1]=27+v*184;z[i+2]=57+v*4;z[i+3]=255;
  }
  return map;
}
function inspect(){
  if(pixels.length!==3)return;
  const [x,y]=pos,k=(y*256+x)*4;
  for(let j=0;j<3;j++)outs[j].textContent="("+x+", "+y+")   RGB "+Array.from(pixels[j].data.slice(k,k+3)).join(" ");
}
function resize(){
  const z=Number($("zoom").value);
  for(let i=0;i<3;i++) {
    const el=frames[i];
    el.classList.toggle("original",z===1);
    pics[i].style.width=pics[i].style.height=256*z+"px";
    el.scrollLeft=pos[0]*z-el.clientWidth/2;
    el.scrollTop=pos[1]*z-el.clientHeight/2;
  }
}
function display(){
  const mode=$("view").value;
  const notes={rgb:tr("Imagen RGB, sin suavizar al ampliar.","RGB image with nearest-neighbour zoom."),
    error:tr("Azul oscuro indica error cero. Amarillo indica un error medio absoluto de 64 o más en los tres canales.","Dark blue means zero error. Yellow marks a mean absolute error of at least 64 across channels."),
    block:tr("Amarillo señala un bloque 2 × 2 idéntico en sus doce valores. Azul señala al menos una diferencia.","Yellow marks exact agreement of all twelve values in a 2 × 2 block. Blue marks at least one difference.")};
  $("key").textContent=notes[mode]+" "+tr("En las dos rondas y el contador directo se muestra la primera realización. El porcentaje y el orden usan la media de tres. El MSE de cada panel corresponde solo a la imagen mostrada.","Two rounds and direct counts display their first run. The percentage and sorting use the three-run mean. Panel MSE is for the image displayed.");
  if(pixels.length!==3)return;
  for(let j=0;j<3;j++)pics[j].getContext("2d").putImageData(j?paint(pixels[0],pixels[j],mode):pixels[0],0,0);
  inspect();
}
async function render(){
  const now=++version;
  const s=scenes[selected];
  document.body.dataset.ready="no";
  if(loaded!==selected){
    gallery=JSON.parse($("frames-"+selected).textContent);
    loaded=selected;
  }
  const a=$("a").value,b=$("b").value;
  $("scene").value=String(selected);
  $("count").textContent=(keys.indexOf(selected)+1)+" / "+keys.length;
  const read=await Promise.all([gallery.original,gallery[a],gallery[b]].map(decode));
  if(now!==version)return;
  pixels=read;
  const score=values(selected).relative;
  $("title").textContent=s.credit.title;
  $("author").textContent=s.credit.author;
  $("licence").textContent=s.credit.license;
  $("page").href=s.credit.page;
  $("licence").href=s.credit.license_url;
  for(const el of [$("page"),$("licence")]){el.target="_blank";el.rel="noopener noreferrer";}
  $("ref").textContent=s.id+" · "+groups[s.category][lang];
  for(const [i,k] of [[1,a],[2,b]]){
    const m=s.metrics[k];
    let sse=0;
    for(let j=0;j<read[0].data.length;j+=4)for(let c=0;c<3;c++)sse+=(read[0].data[j+c]-read[i].data[j+c])**2;
    if(Math.abs(m.shown-sse/196608)>1e-8)throw Error("MSE");
    $(i===1?"am":"bm").textContent="MSE "+fmt(m.shown,3)+" · +"+fmt(m.cost,0)+" B";
  }
  $("value").textContent=(score>0?"+":"")+fmt(score)+" %";
  $("summary").className=score>0?"good":score<0?"bad":"";
  $("reason").textContent=tr("Reducción del MSE de A a B en esta foto. ","MSE reduction from A to B on this image. ")+
    tr("Media ","Mean ")+fmt(s.metrics[a].mean,3)+" → "+fmt(s.metrics[b].mean,3)+
    tr(". La lectura inicial común ocupa 61 440 bytes.",". Both methods share 61,440 initial bytes.");
  resize();display();document.body.dataset.ready="yes";
}
function translate(){
  document.documentElement.lang=lang?"en":"es";
  document.title=tr("80 fotos","80 photos")+" · V.I.D.A. Forge";
  for(const el of labels)el.textContent=el.dataset[lang?"en":"es"];
  $("lang").textContent=tr("English","Español");
  $("lang").lang=tr("en","es");
  for(const [k,l] of [["prev",tr("Anterior","Previous")],["next",tr("Siguiente","Next")],["view",tr("Vista","View")],["zoom",tr("Escala","Zoom")]])$(k).setAttribute("aria-label",l);
  options("a",methods,"edge");options("b",methods,"full");
  options("view",views,"rgb");options("order",sorts,"diff");options("group",groups,"all");
  sorted(false);
}
for(let i=0;i<3;i++){
  frames[i].addEventListener("scroll",()=>{
    for(const f of frames)if(f!==frames[i]){
      if(Math.abs(f.scrollLeft-frames[i].scrollLeft)>1)f.scrollLeft=frames[i].scrollLeft;
      if(Math.abs(f.scrollTop-frames[i].scrollTop)>1)f.scrollTop=frames[i].scrollTop;
    }
  });
  pics[i].setAttribute("aria-label",["Original","A","B"][i]);
  pics[i].addEventListener("pointermove",ev=>{
    const r=pics[i].getBoundingClientRect();
    pos=[(ev.clientX-r.left)/r.width,(ev.clientY-r.top)/r.height].map(v=>Math.min(255,Math.max(0,Math.floor(256*v))));
    inspect();
  });
}
$("scene").onchange=()=>{selected=Number($("scene").value);render();};
$("zoom").onchange=resize;$("view").onchange=display;
$("lang").onclick=()=>{lang=1-lang;translate();};
for(const k of ["a","b"])$(k).onchange=()=>sorted(false);
for(const k of ["group","order"])$(k).onchange=()=>sorted(true);
for(const k of ["loss","win"])$(k).onclick=()=>{$("order").value=k==="loss"?"harm":"diff";sorted(true);};
function move(n){selected=keys[(keys.indexOf(selected)+n+keys.length)%keys.length];render();}
$("prev").onclick=()=>move(-1);$("next").onclick=()=>move(1);
translate();
