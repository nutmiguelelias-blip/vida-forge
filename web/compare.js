"use strict";
const $ = id=>document.getElementById(id);
const words={
  title:["Comparar dos imágenes","Compare two images"],privacy:["Tus imágenes se quedan en este navegador","Your images stay in this browser"],
  gallery:["Generación","Generation"],home:["Restauración","Restoration"],
  ref:["A · Referencia","A · Reference"],candidate:["B · Versión","B · Candidate"],reset:["Restablecer","Reset"],
  sample:["Ejemplo con dos relojes. Para comparar tus imágenes elige dos archivos PNG, JPEG o WebP del mismo tamaño.","Two clocks are shown as an example. Select two PNG, JPEG or WebP files with matching dimensions."],
  wait:["Elige el segundo archivo para medir.","Choose the other file to start."],reading:["Midiendo píxeles…","Measuring pixels…"],
  failed:["No pude leer la imagen. Prueba con un PNG, JPEG o WebP válido.","Unable to read image. Try a valid PNG, JPEG or WebP."],
  large:["Usa imágenes de hasta 16 megapíxeles y 8192 píxeles por lado.","Use images up to 16 megapixels and 8192 pixels per side."],
  size:["Las dimensiones difieren. Exporta ambas imágenes al mismo tamaño.","Dimensions differ. Export both images at the same size."],
  ready:["Medición terminada. Los archivos originales permanecen intactos.","Measurement complete. The source files are unchanged."],
  result:["Diferencias medidas","Measured differences"],compare:["Comparar","Compare"],heat:["Mapa de error","Error map"],
  how:["Se comparan los valores RGB en la misma posición. A y B deben estar alineadas.","RGB values are compared at matching positions. A and B must be aligned."],
  read:["Cómo interpretarlo","How to read it"],details:["Método y límites","Method and limits"],
  docs:["Se usa el RGB de 8 bits que muestra el navegador, con fondo blanco para la transparencia. Medimos los píxeles completos, sin reescalar. El mapa puede verse reducido. La zona clara señala mayor diferencia. Los datos de captura, las capas y los perfiles originales quedan fuera.","Uses browser-decoded 8-bit RGB, with transparency on white. All pixels are measured at full size. The map may be downscaled for display. Brighter areas indicate larger differences. Capture metadata, layers and original profiles are excluded."],
  same:["Coincidencia exacta del RGB decodificado. Dos archivos distintos pueden verse iguales.","Decoded RGB matches exactly. Two different files may look the same."],
  changed:["Un cambio puede ser intencional. El mapa indica dónde difieren las imágenes. Para saber cuál es correcta hace falta una referencia fiable.","A change may be intentional. The map shows where images differ. A trustworthy reference is needed to establish correctness."],
  nomap:["Las cifras se calculan cuando los tamaños coinciden. El análisis no guarda tus archivos en el sitio.","Measurements require matching dimensions. This site does not store your images."],
  different:["Píxeles distintos","Changed pixels"],ratio:["Área modificada","Changed area"],threshold:["Error RGB medio > 10 %","Mean RGB error > 10%"],
  average:["Error absoluto medio","Mean absolute error"],save:["Guardar datos","Save results"],range:["Arrastra o usa las flechas","Drag or use the arrow keys"],
  exact:["Exacta","Exact"],palette:["0 a 25 % o más","0 to 25% or more"],demo:["Ejemplo local","Local example"],local:["Archivos locales","Local files"],
  sizeLabel:["Tamaño","Size"],views:["Vistas","Views"]
};
let language=0, mode="split", state="sample", details="", measurement=null, serial=0;
const t=key=>words[key][language];
const buttons=Array.from(document.querySelectorAll("#modes button"));
const urls=[null,null];
const fmt=(n,max=0)=>n.toLocaleString(language?"en-US":"es-MX",{maximumFractionDigits:max});
const set=(id,value)=>{$(id).textContent=value;};
function status(key,extra=""){
  state=key;details=extra;
  $("status").classList.toggle("alert",["size","failed","large"].includes(state));
  set("status",t(key)+extra);
}
function slide(){
  $("frame").style.setProperty("--pos",$("split").value+"%");
  $("split").setAttribute("aria-valuetext",$("split").value+"% A");
}
function render(){
  document.documentElement.lang=language?"en":"es";
  document.title=t("title")+" · V.I.D.A. Forge";
  document.querySelectorAll("[data-t]").forEach(el=>el.textContent=t(el.dataset.t));
  set("lang",language?"ES":"EN");
  $("lang").setAttribute("aria-label",language?"Español":"English");
  $("split").setAttribute("aria-label",t("range"));
  $("modes").setAttribute("aria-label",t("views"));
  status(state,details);
  const valid=!!measurement;
  const split=mode==="split"&&valid;
  $("frame").dataset.disabled=String(!valid);
  $("layer").hidden=!valid||!(split||mode==="a");
  $("layer").style.clipPath=split?"":"none";
  $("heat").hidden=!valid||mode!=="heat";
  $("divider").hidden=$("split").hidden=!split;
  $("export").disabled=!valid;
  for(const b of buttons){b.disabled=!valid;b.setAttribute("aria-pressed",mode===b.value);}
  $("legend").classList.toggle("hot",valid&&mode==="heat");
  set("legend",!valid?"":mode==="heat"?t("palette"):split?"A ↔ B":mode==="a"?t("ref"):t("candidate"));
  const x=measurement;
  const table=$("stats");table.replaceChildren();
  set("note",!x?t("nomap"):x.changed===0?t("same"):t("changed"));
  set("meta",x?(x.example?t("demo"):t("local"))+" · "+x.width+" × "+x.height:"");
  if(!x)return;
  const rows=[
    [t("different"),fmt(x.changed)+" / "+fmt(x.pixels)],
    [t("ratio"),fmt(100*x.changed/x.pixels,4)+" %"],
    [t("threshold"),fmt(100*x.over_threshold/x.pixels,4)+" %"],
    [t("average"),fmt(x.mae,7)],
    ["PSNR",x.psnr_db==null?t("exact"):fmt(x.psnr_db,2)+" dB"]
  ];
  for(const [name,value] of rows){
    const tr=table.insertRow(),th=document.createElement("th");
    th.scope="row";th.textContent=name;tr.append(th);
    tr.insertCell().textContent=value;
  }
  slide();
}
// Muestra incorporada en la página. Ninguna foto sale del navegador.
function demo(minute,hour){
  const c=document.createElement("canvas");c.width=c.height=512;
  const a=c.getContext("2d");a.fillStyle="#d7ddec";a.fillRect(0,0,512,512);
  a.translate(256,256);
  const circle=(r,color)=>{a.beginPath();a.arc(0,0,r,0,Math.PI*2);a.fillStyle=color;a.fill();};
  circle(235,"#1a2742");circle(223,"#fffdf6");
  a.fillStyle="#162138";a.textAlign="center";a.textBaseline="middle";a.font="bold 32px system-ui";
  for(let i=1;i<=60;i++){
    const angle=i*Math.PI/30;
    a.save();a.rotate(angle);a.fillRect(-1,-214,i%5?2:4,i%5?6:14);a.restore();
    if(i%5===0)a.fillText(String(i/5),Math.sin(angle)*173,-Math.cos(angle)*173);
  }
  function hand(deg,length,width,color){
    a.save();a.rotate(deg*Math.PI/180);a.strokeStyle=color;a.lineWidth=width;a.lineCap="round";
    a.beginPath();a.moveTo(0,7);a.lineTo(0,-length);a.stroke();a.restore();
  }
  hand(hour,110,13,"#162138");hand(minute,145,8,"#294ada");circle(12,"#162138");circle(4,"#fffdf6");
  return c.toDataURL();
}
function clearUrls(){
  for(let i=0;i<2;i++){if(urls[i])URL.revokeObjectURL(urls[i]);urls[i]=null;}
}
function picture(src){
  const img=new Image();
  img.src=src;
  return img.decode().then(()=>img);
}
const palette=[[16,22,51],[72,69,172],[237,64,117],[255,234,150]];
function color(total){
  const f=Math.min(3,total*3/(255*3*.25));
  const j=Math.min(2,Math.floor(f)),rem=f-j;
  return palette[j].map((x,k)=>Math.round(x+(palette[j+1][k]-x)*rem));
}
const heatLut=Array.from({length:766},(_,i)=>color(i));
async function compare(sample=false){
  const current=++serial;
  clearUrls();measurement=null;mode="split";$("split").value=sample?22:48;
  $("left").removeAttribute("src");$("right").removeAttribute("src");
  $("heat").width=1;$("heat").height=1;
  status("reading");render();
  const files=[$("a").files[0],$("b").files[0]];
  if(!sample&&!files.every(Boolean)){status("wait");render();return;}
  if(!sample&&files.some(f=>!["image/png","image/jpeg","image/webp"].includes(f.type))){
    status("failed");render();return;
  }
  if(!sample)files.forEach((f,k)=>{urls[k]=URL.createObjectURL(f);});
  try{
    const [a,b]=await Promise.all((sample?[demo(60,305),demo(222,318.5)]:urls).map(picture));
    if(current!==serial)return;
    const w=a.naturalWidth,h=a.naturalHeight;
    if(w!==b.naturalWidth||h!==b.naturalHeight){
      status("size"," "+w+"×"+h+" ↔ "+b.naturalWidth+"×"+b.naturalHeight);render();return;
    }
    if(w*h>16000000||w>8192||h>8192){status("large");render();return;}
    const tile=document.createElement("canvas"),band=128;
    tile.width=w;tile.height=band;
    const ctx=tile.getContext("2d",{willReadFrequently:true,alpha:false});
    const heat=$("heat"),k=Math.min(1,1536/Math.max(h,w));
    heat.width=Math.max(1,Math.round(w*k));heat.height=Math.max(1,Math.round(h*k));
    const map=heat.getContext("2d",{alpha:false});
    function strip(img,y,n){
      ctx.fillStyle="#fff";ctx.fillRect(0,0,w,n);
      ctx.drawImage(img,0,y,w,n,0,0,w,n);
      return ctx.getImageData(0,0,w,n);
    }
    let sum=0,squared=0,changed=0,over=0;
    for(let top=0;top<h;top+=band){
      if(current!==serial)return;
      const n=Math.min(band,h-top);
      const bandA=strip(a,top,n),p=bandA.data,q=strip(b,top,n).data;
      for(let j=0;j<p.length;j+=4){
        const r=p[j]-q[j],g=p[j+1]-q[j+1],b=p[j+2]-q[j+2];
        const delta=Math.abs(r)+Math.abs(g)+Math.abs(b);
        if(delta>0)changed++;
        if(delta>76.5)over++;
        sum+=delta;squared+=r*r+g*g+b*b;
        const c=heatLut[delta];
        p[j]=c[0];p[j+1]=c[1];p[j+2]=c[2];
      }
      ctx.putImageData(bandA,0,0);
      const y0=Math.round(top*heat.height/h),y1=Math.round((top+n)*heat.height/h);
      if(y1>y0)map.drawImage(tile,0,0,w,n,0,y0,heat.width,y1-y0);
      if(top%(band*3)===0)await new Promise(resolve=>setTimeout(resolve,0));
    }
    if(current!==serial)return;
    $("left").src=a.src;$("right").src=b.src;
    $("frame").style.aspectRatio=w+"/"+h;
    $("frame").style.width="min(100%,max("+Math.min(380,380*w/h)+"px,"+(54*w/h)+"vh))";
    const pixels=w*h,mse=squared/(pixels*3*255**2);
    measurement={example:sample,width:w,height:h,pixels,changed,over_threshold:over,
                 mae:sum/(pixels*3*255),psnr_db:mse===0?null:-10*Math.log10(mse),exact:!changed};
    status(sample?"sample":"ready");render();
  }catch(e){if(current===serial){status("failed");render();}}
}
$("split").oninput=slide;
for(const b of buttons)b.onclick=()=>{mode=b.value;render();};
for(const input of [$("a"),$("b")]){
  input.onchange=()=>compare();
  const field=input.closest("label");
  field.ondragover=e=>{e.preventDefault();field.classList.add("drop");};
  field.ondragleave=()=>field.classList.remove("drop");
  field.ondrop=e=>{
    e.preventDefault();field.classList.remove("drop");
    if(e.dataTransfer.files.length===1){input.files=e.dataTransfer.files;compare();}
  };
}
$("lang").onclick=()=>{language=1-language;render();};
$("reset").onclick=()=>{$("a").value="";$("b").value="";compare(true);};
$("export").onclick=()=>{
  if(!measurement)return;
  const out={...measurement,definition:"8-bit RGB over white. Threshold is mean absolute channel error greater than 0.1."};
  const blob=new Blob([JSON.stringify(out,null,2)],{type:"application/json"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="vida-forge.json";a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
compare(true);
