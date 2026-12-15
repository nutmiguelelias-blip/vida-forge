"""Láminas de lectura a resolución nativa. La galería privada se genera después de calificar."""
import argparse
from base64 import b64encode
import csv
from html import escape
from io import BytesIO
import math
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.window_input import ROOT, SEEDS, read, sha, measurement, load_png
from scripts.window_text import SEEDS as TEXT_SEEDS, TAGS
from scripts.window_queries import K, METHODS, query_name
from vida_forge.window_policy import SENSOR, unpack, edge_energy

NAMES={
    "frozen":"Base original","plain":"Base simple","protected":"Base protegida",
    "fast":"Klein rápido","tiny":"Tiny-SD","uniform":"Guía uniforme",
    "volume":"Guía por volumen","shuffle":"Guía permutada","nearest":"Media repetida",
    "classic":"Clásico E","net":"Red D0","guard":"Red D","draw":"Sorteo compatible",
    "rounded":"Volumen redondeado","brightness":"Cercanía al gris","edge_rank":"Rango de bordes"
}
CHOICES={
    "random":"Azar","spread":"Regular","volume":"Volumen","edge":"Bordes",
    "edge_volume":"Bordes y volumen","disagreement":"Desacuerdo",
    "minimax":"Peor caso","rounded_volume":"Volumen redondeado"
}
CSS="""
*{box-sizing:border-box}html{background:#e3e7eb;color:#102139;font:21px/1.35 'Segoe UI',Arial,sans-serif}
body{margin:0}h1,h2,p,figure{margin:0}.page{position:relative;margin:32px auto;background:white;
width:1600px;height:1132px;padding:42px 80px 68px;overflow:hidden;page-break-after:always}
.page:last-of-type{page-break-after:auto}header,footer,.bar{display:flex;align-items:center;justify-content:space-between}
header,footer,.bar,.mono{font-family:Consolas,'Courier New',monospace;font-variant-numeric:tabular-nums}
header{font-size:18px;letter-spacing:.06em;border-bottom:2px solid #243245;padding-bottom:13px}
header strong{display:flex;align-items:center;gap:13px;color:#163dce}
i.logo{display:inline-block;width:28px;height:28px;border-radius:50%;background:repeating-conic-gradient(#163dce 0 9deg,transparent 9deg 18deg)}
footer{position:absolute;bottom:34px;left:80px;right:80px;padding-top:15px;border-top:1px solid #9ba8b7;
       color:#40536c;font-size:16px}footer b{color:#183ecc}
h1{font:bold 54px/1.15 Georgia,serif;letter-spacing:-1.5px;margin:20px 0 9px}
h2{font:bold 27px/1.25 'Segoe UI',Arial,sans-serif;letter-spacing:-.02em}
.intro{font-size:22px;line-height:1.35;max-width:1410px;color:#344962;margin-bottom:17px}
.bar{font-size:17px;line-height:1.35;color:#163dce;margin:15px 0 10px;font-weight:600;text-transform:uppercase;letter-spacing:.05em}
.bar span+span{color:#55667b;text-transform:none;font-weight:400;letter-spacing:0}
.grid{display:grid;grid-template-columns:repeat(5,256px);justify-content:space-between}
.grid img{width:256px;height:256px;display:block;outline:1px solid #acb7c7}
.caption{font-size:19px;line-height:1.26;font-weight:650;display:block;margin-top:8px}
.sub{font:16px/1.25 Consolas,monospace;color:#465b70;display:block;margin-top:3px}
table{border-collapse:collapse;width:100%;font-size:19px;line-height:1.28;font-variant-numeric:tabular-nums}
th,td{padding:8px 12px;text-align:right;border-bottom:1px solid #d3d9e3}
th{font-weight:600;color:#4d6076;background:#f2f5fa}td:first-child,th:first-child{text-align:left}
td:first-child{font-weight:600}tr.hi td{background:#edf2ff;color:#163dce}
.note{font-size:19px;line-height:1.38;color:#31465b;padding:10px 19px;
      border-left:5px solid #2344d4;background:#f1f5fa;margin-top:13px}
.note b{color:#1234b9}.compact{font-size:18px}.compact td,.compact th{padding-block:6px}
.half{display:grid;grid-template-columns:1fr 1fr;gap:36px}.half div{min-width:0}
.apart{display:grid;grid-template-columns:620px 1fr;column-gap:44px;align-items:start}
.trim{display:flex;gap:12px}.trim img{width:128px;height:128px;display:block;outline:1px solid #bbc4d2}
.trim figcaption{font-size:16px;line-height:1.2;margin-top:6px}.fine{font-size:18px;color:#425772}
.spectrum{display:grid;gap:14px;align-items:center;grid-template-columns:200px 1fr 110px;font-size:18px}
.spectrum .line{background:#f3f5f8;position:relative;height:18px}
.spectrum .fill{height:100%;background:#294ada}.spectrum span:nth-child(3n){text-align:right;font:18px Consolas,monospace}
@page{size:1600px 1132px;margin:0}
@media print{html{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}.page{margin:0}}
"""


def require(condition,message):
    if not condition:
        raise ValueError(message)


def format_value(value,digits=2):
    if value is None or value=="":
        return "—"
    v=float(value)
    if not math.isfinite(v):
        raise ValueError("Cifra no finita")
    return f"{v:,.{digits}f}".replace(","," ").replace(".",",")


def png(arr):
    v=np.asarray(arr)
    if v.dtype!=np.uint8:
        raise ValueError("Se requiere una representación de ocho bits")
    stream=BytesIO()
    Image.fromarray(v).save(stream,format="PNG")
    return "data:image/png;base64,"+b64encode(stream.getvalue()).decode("ascii")


def tile(arr,title,sub=""):
    require(arr.shape[:2]==(256,256),"Se conserva la resolución de entrada")
    return (f'<figure><img width="256" height="256" alt="{escape(title)}" src="{png(arr)}">'
            f'<figcaption class="caption">{escape(title)}</figcaption>'
            f'<span class="sub">{escape(sub)}</span></figure>')


def section(before,after=""):
    return f'<div class="bar"><span>{escape(before)}</span><span>{escape(after)}</span></div>'


def table(headers,rows,highlight=(),small=False):
    css=' class="compact"' if small else ""
    items=[f'<table{css}><thead><tr>']
    items.extend("<th>"+escape(s)+"</th>" for s in headers)
    items.append("</tr></thead><tbody>")
    for i,r in enumerate(rows):
        items.append('<tr class="hi">' if i in highlight else "<tr>")
        items.extend("<td>"+escape(str(v))+"</td>" for v in r)
        items.append("</tr>")
    items.append("</tbody></table>")
    return "".join(items)


def page(label,title,intro,inside,bottom):
    return (f'<article class="page"><header><strong><i class="logo"></i>V.I.D.A. FORGE</strong>'
            f'<span>{escape(label)}</span></header><h1>{escape(title)}</h1>'
            f'<p class="intro">{escape(intro)}</p>{inside}'
            f'<footer><span>{escape(bottom)}</span><b>__PAGE__</b></footer></article>')


def emit(path,pages):
    content="".join(p.replace("__PAGE__",f"{i:02d} / {len(pages):02d}") for i,p in enumerate(pages,1))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta '
                    'http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                    'style-src \'unsafe-inline\'; img-src data:"><title>V.I.D.A. Forge · Resultados</title>'
                    '<style>'+CSS+'</style><body>'+content+'</body></html>',encoding="utf8",newline="\n")


def heat(v,scale):
    """Misma escala para las imágenes de error. Solo los mapas de 128 se duplican."""
    u=np.clip(v/scale,0,1)
    palette=np.array([[16,24,54],[36,71,156],[22,153,180],[145,213,175],[255,224,84]],float)
    rgb=np.stack([np.interp(u,np.linspace(0,1,len(palette)),channel)
                  for channel in palette.T],axis=-1)
    if rgb.shape[0]==128:
        rgb=rgb.repeat(2,0).repeat(2,1)
    return np.rint(rgb).astype(np.uint8)


def read_csv(path):
    with path.open(newline="",encoding="utf8") as f:
        return list(csv.DictReader(f))


def text_pages(generations,report):
    r=read(report/"text-report.json")
    require(r["lock"]==sha(report/"selection.json"),"Selección diferente")
    selection=read(report/"selection.json")["selection"]
    rows={(x["model"],x["mode"],x["seed"]):x for x in r["rows"]}
    require(len(rows)==60,"Faltan generaciones")
    def picture(tag,seed,mode):
        folder=(generations if mode=="native" else report/"patch")/str(seed)
        require(sha(folder/(tag+".png"))==rows[tag,mode,seed]["sha256"],"La figura cambió")
        return load_png(folder,tag)
    first=TEXT_SEEDS[0]
    panels=[]
    counts=[]
    for tag in TAGS:
        native=[rows[tag,"native",s] for s in TEXT_SEEDS]
        def n(field):
            return sum(int(record["scores"][field]) for record in native)
        status=r["summary"][tag]["native"]["matrix_status"]
        counts.append([NAMES[tag],n("matrix"),status.get("periodic",0),n("readable72"),
                       n("cross"),n("word"),n("edge"),n("stripes"),n("all_five")])
        panels.append(tile(picture(tag,first,"native"),NAMES[tag],
                           str(native[0]["details"]["radial"]["pairs"] or "—")+" pares legibles"))
    inside=section("Primera semilla · "+str(first),"Imágenes nativas · 256 × 256 px al 100 %")
    inside+='<div class="grid">'+"".join(panels)+"</div>"
    inside+=section("Resultados sobre las seis semillas","Cuántas imágenes pasaron cada control de formato")
    inside+=table(["Generador","Retícula","Repetición¹","72 pares","Cruz","VIDA42","Borde","Diagonales","Las cinco"],
                  counts,(2,))
    inside+=('<p class="note"><b>Cómo leerlo.</b> La estrella exige 72 pares y una cruz a la vez. '
             'El lector de formato fijo puede pasar por alto un dibujo desplazado. '
             '¹ La repetición es un defecto de la matriz. Una lectura ausente se informa aparte. No se pidió una clave secreta.</p>')
    p1=page("G28   /   GENERACIÓN DESDE TEXTO","¿Puede dibujar la carta que le pedimos?",
            "Seis semillas para una instrucción en inglés. Cinco salidas por semilla. Las tres ramas de Base comparten el mismo ruido y 50 pasos. Las otras arquitecturas tienen costes diferentes.",
            inside,"Klein 4B y Klein Base 4B · Black Forest Labs     /     Tiny-SD · Segmind     /     Adaptaciones de salida · VIDA Forge")
    a=[];b=[]
    for tag in TAGS:
        selected=selection[tag]["picked"][0]
        old=rows[tag,"native",selected]
        new=rows[tag,"overlay",selected]
        before=sum(bool(old["scores"][f]) for f in ("matrix","star","word","edge","stripes"))
        after=sum(bool(new["scores"][f]) for f in ("matrix","star","word","edge","stripes"))
        a.append(tile(picture(tag,selected,"native"),NAMES[tag],f"{selected} · {before} de 5 pruebas"))
        share=format_value(new["changed"]*100/65536,1)
        b.append(tile(picture(tag,selected,"overlay"),NAMES[tag],f"{after} de 5 · {share} % cambió"))
    inside=section("1  /  Mejor correlación de la primera terna","El selector no vio los bits de la matriz")
    inside+='<div class="grid">'+"".join(a)+"</div>"
    inside+=section("2  /  Mismo candidato con cinco zonas redibujadas","Área editable del 67,54 % · matriz nueva")
    inside+='<div class="grid">'+"".join(b)+"</div>"
    inside+=('<p class="note"><b>Intervención explícita.</b> Los rayos, la cruz, la palabra, el borde y las franjas se trazan por código. '
             'Esto demuestra que podemos imponer un formato conocido. La segunda fila no mide aprendizaje del generador.</p>')
    p2=page("G28   /   SELECCIÓN Y COMPOSICIÓN","Escoger un dibujo y volver a trazarlo",
            "Cada columna conserva el mismo candidato en ambas filas. Se distinguen la selección entre tres generaciones y la modificación posterior con una plantilla.",inside,
            "Prueba de formato · Misma escala · Imágenes sin interpolar · La composición no modifica píxeles fuera de los cinco rectángulos")
    return [p1,p2]


def catalog(generations,report):
    r=read(report/"text-report.json")
    rows={(x["model"],x["mode"],x["seed"]):x for x in r["rows"]}
    sheets=[]
    for group in (TEXT_SEEDS[:3],TEXT_SEEDS[3:]):
        body=[]
        for seed in group:
            line=[]
            for name in TAGS:
                path=generations/str(seed)
                require(sha(path/(name+".png"))==rows[name,"native",seed]["sha256"],"Imagen cambiada")
                line.append(f'<img width="256" height="256" alt="{name}" src="{png(load_png(path,name))}">')
            body.append(section("Semilla "+str(seed),"  ·  ".join(NAMES[k] for k in TAGS)))
            body.append('<div class="grid">'+"".join(line)+"</div>")
        sheets.append(page("G28   /   ANEXO DE GENERACIÓN","", "", "".join(body),
                           "Salidas nativas completas · 256 × 256 píxeles por imagen · Un único texto de partida"))
    return [s.replace('<h1></h1><p class="intro"></p>','') for s in sheets]


class Gallery:
    def __init__(self,exam,requests,recon,scores,tables):
        self.exam=exam
        self.recon=recon
        self.requests=requests
        self.scores=scores
        self.tables=tables
        self.grade=read(scores/"evaluation.json")
        self.book=read(tables/"summary.json")
        self.lock=read(recon/"output-lock.json")
        self.plan=read(requests/"request-lock.json")
        require(self.grade["output_lock"]==sha(recon/"output-lock.json"),"Cierre distinto")
        require(self.grade["request_lock"]==sha(requests/"request-lock.json"),"Preguntas distintas")
        require(self.grade["rows"]==sha(scores/"rows.csv")==self.book["table_sha256"],"Calificación modificada")
        require(sha(tables/"means.csv")==self.book["scores_sha256"],"Cambió la tabla")
        require(sha(tables/"paired.csv")==self.book["deltas_sha256"],"Cambió el remuestreo")
        self.rows=read_csv(scores/"rows.csv")
        self.means={(r["set"],r["method"],r["stage"],int(r["seeds"])):r for r in read_csv(tables/"means.csv")}
        self.paired=read_csv(tables/"paired.csv")
        self.values={(r["id"],int(r["seed"]),r["method"],r["stage"]):r for r in self.rows}
        self.scenes=self.grade["scene_map"]

    def read_result(self,rid,method,stage,seed):
        relative=f"{rid}/{seed}/{method}-{stage}.npy"
        path=self.recon/relative
        require(sha(path)==self.lock["outputs"][relative],"Reconstrucción modificada")
        return np.load(path,allow_pickle=False)

    def read_truth(self,rid):
        path=self.exam/"vault"/(rid+".npy")
        require(sha(path)==self.scenes[rid]["reference"],"Referencia modificada")
        return np.load(path,allow_pickle=False)

    def read_mask(self,rid,method,stage):
        key=query_name(rid,method,stage)
        path=self.requests/key
        require(sha(path)==self.plan["masks"][key],"Máscara modificada")
        x=unpack(path.read_bytes(),(128,128),1).astype(bool)
        require(int(x.sum())==K,"Presupuesto erróneo")
        return x

    def delta(self,a,sa,b,sb,metric="mse",n=2):
        result=[r for r in self.paired if
             (r["set"],r["candidate"],r["stage"],r["control"],r["comparison"],r["metric"],int(r["seeds"]))
             ==("photos",a,sa,b,sb,metric,n)]
        require(len(result)==1,"Se esperaba una comparación única")
        return result[0]

    def extreme_scenes(self):
        def gain(rid):
            def mse(stage):
                return np.mean([float(self.values[rid,s,"protected",stage]["mse"]) for s in SEEDS])
            return mse("random")-mse("edge")
        photos=sorted((rid for rid,v in self.scenes.items() if v["group"]!="synthetic"),key=lambda r:(gain(r),r))
        synthetic=sorted((rid for rid,v in self.scenes.items() if v["group"]=="synthetic"),
                         key=lambda r:self.scenes[r]["name"])
        require(len(photos)==16 and len(synthetic)==4,"Conjunto inesperado")
        return [(photos[-1],"Bordes frente al azar · extremo superior",gain(photos[-1])),
                (photos[0],"Bordes frente al azar · extremo inferior",gain(photos[0])),
                (synthetic[0],"Primera carta de prueba",gain(synthetic[0]))]

    def scene_plate(self,rid,caption,gain):
        method="protected"
        seed=SEEDS[0]
        sample=self.scenes[rid]
        ref=self.read_truth(rid)
        stages=("native","projected","random","edge")
        images={s:self.read_result(rid,method,s,seed) for s in stages}
        values={s:self.values[rid,seed,method,s] for s in stages}
        y=measurement(self.exam/"inbox",rid)
        H=SENSOR.log_volume(y)
        V=edge_energy(y)
        M=self.read_mask(rid,method,"edge")
        raw_error=np.abs(images["projected"].astype(float)-ref).mean(axis=2)
        new_error=np.abs(images["edge"].astype(float)-ref).mean(axis=2)
        label={"native":"Generación inicial","projected":"Sumas compatibles","random":"Consulta al azar","edge":"Consulta por bordes"}
        figures=[tile(ref,"Original reservado","Referencia · RGB8")]
        for stage in stages:
            figures.append(tile(images[stage],label[stage],"MSE "+format_value(values[stage]["mse"])))
        inside=section("Imágenes a resolución original","Solo las últimas dos reciben datos adicionales")
        inside+='<div class="grid">'+"".join(figures)+"</div>"
        inside+=section("Mapas · más claro significa mayor intensidad","Los mapas de error comparten una escala de 0 a 64")
        maps=[(heat(H,3*np.log2(SENSOR.peak[1])),"Ambigüedad","0–75 bits de volumen"),
              (heat(np.sqrt(V),255),"Variación local","Raíz de V · 0–255"),
              (heat(M.astype(float),1),"Zonas consultadas","Amarillo · 1 638"),
              (heat(raw_error,64),"Error al proyectar","MAE por píxel"),
              (heat(new_error,64),"Error tras consultar","MAE por píxel")]
        inside+='<div class="grid">'+"".join(tile(*row) for row in maps)+"</div>"
        delta=format_value(gain)
        inside+=(f'<p class="note"><b>Azar menos bordes, media de ambas semillas · {delta} de MSE.</b> '
                 'Un valor positivo favorece a bordes. El ejemplo visible es siempre la primera semilla. '
                 'Las dos opciones pagan 640 582 bits. Los colores de error se saturan en 64.</p>')
        return page("G28   /   RECONSTRUCCIÓN CONDICIONADA",caption,
                    f'Escena {sample["name"]} · Base protegida · semilla nominal {seed}. Cada propuesta parte de las mismas tres sumas por posición. La segunda lectura solo cambia las posiciones que se consultan.',
                    inside,"Sensor simulado · 256 × 256 px al 100 % · Los mapas de 128 × 128 repiten cada celda en 2 × 2 px")

    def crop_plate(self):
        body=section("Recortes centrales · semilla nominal 708093","128 × 128 px · coordenadas [64,192) por eje")
        for rid,label,gain in self.extreme_scenes():
            sample=self.scenes[rid]["name"]
            stages=("native","projected","random","volume","edge","edge_volume","minimax")
            descriptors=["Original","Nativo","Proyección","Azar","Volumen","Bordes","Combinación","Peor caso"]
            imgs=[self.read_truth(rid)]+[self.read_result(rid,"protected",s,SEEDS[0]) for s in stages]
            crops=[x[64:192,64:192].copy() for x in imgs]
            body+=section(sample,"Diferencia de MSE de imagen completa, azar menos bordes · "+format_value(gain))
            body+='<div class="trim" style="justify-content:space-between">'
            for cap,pixels in zip(descriptors,crops):
                body+=(f'<figure><img src="{png(pixels)}" alt="{escape(cap)}" width="128" height="128">'
                       f'<figcaption>{escape(cap)}</figcaption></figure>')
            body+="</div>"
        body+=('<p class="note"><b>Compara el mismo lugar.</b> No se eligió el recorte que más favorecía a un método. '
               'Las fotografías corresponden a los dos extremos del efecto de preguntar por bordes frente al azar. '
               'La última fila es la primera carta de prueba por nombre.</p>')
        return page("G28 + G29   /   RECORTES AL 100 %","Ocho lecturas de la misma región",
             "Cada muestra conserva sus píxeles originales. Las cinco columnas de la derecha usan el mismo número de mediciones extra. La posición de esas mediciones cambia el resultado.",body,
             "Variación de MSE por fila · Media de las dos semillas en la imagen completa · Ningún píxel interpolado al extraer el recorte")

    def all_methods(self):
        rows=[]
        for label in METHODS:
            raw=self.means["photos",label,"native",2]
            proj=self.means["photos",label,"projected",2]
            with_edge=self.means["photos",label,"edge",2]
            rows.append([NAMES[label],format_value(raw["mse"]),format_value(proj["mse"]),
               format_value(with_edge["mse"]),format_value(100*float(raw["violation"]),1)+" %",
               format_value(raw["ssim"],4),format_value(raw["lpips"],4),format_value(proj["seed_gap"])])
        body=section("Resumen por método","MSE y distancia perceptual menores son preferibles · SSIM mayor es preferible")
        body+=table(["Método","MSE inicial","Proyección","+ Bordes","Fuera de banda","SSIM","LPIPS","Diversidad"],
                    rows,(2,4),small=False)
        body+=('<p class="note"><b>Lectura de las columnas.</b> El inicio, SSIM, LPIPS y la incompatibilidad de las sumas corresponden a la salida nativa. Proyectar usa las sumas existentes. Bordes compra la segunda lectura del 10 % de posiciones. Diversidad mide la diferencia absoluta media entre semillas tras la proyección.</p>')
        body+=('<p class="fine" style="margin-top:18px">Las ramas de Base comparten el lote de cálculo. Klein rápido, Tiny-SD, métodos de CPU y sorteo son referencias de coste distinto. Una fila determinista repetida no suma réplicas independientes. El sorteo compatible puede respetar las sumas y perder los detalles.</p>')
        return page("G28   /   TODOS LOS MÉTODOS","De la propuesta inicial a la imagen medida",
                    "Dieciséis referencias abiertas, dos semillas por escena. Se promedian las semillas antes de comparar escenas. Las cuatro cartas de examen se mantienen fuera de esta tabla.",body,
                    "MSE en unidades de intensidad al cuadrado de 0 a 255 · Fuera de banda por cuádrupla y canal · Sin puntuación combinada")

    def comparisons(self):
        pairs=[
            ("Adaptación simple","plain","frozen"),("Adaptación protegida","protected","frozen"),
            ("Protegida frente a simple","protected","plain"),("Volumen frente a protegida","volume","protected"),
            ("Volumen frente a uniforme","volume","uniform"),("Volumen frente a permutada","volume","shuffle")]
        def display(title,d):
            label="incierto"
            if float(d["hi"])<0:
                label="menor error"
            elif float(d["lo"])>0:
                label="mayor error"
            if float(d["hi"])==float(d["lo"])==0:
                label="empate"
            return [title,format_value(d["new"],3),format_value(d["base"],3),format_value(d["delta"],3),
                    "["+format_value(d["lo"],3)+", "+format_value(d["hi"],3)+"]",
                    f'{d["less"]} / {d["n"]}',label]
        comparisons=[display(n,self.delta(a,"native",b,"native")) for n,a,b in pairs]
        if self.grade["rounding"]:
            for tag,caption in (("rounded","Volumen frente a redondeo¹"),("brightness","Volumen frente a gris¹"),
                                ("edge_rank","Volumen frente a variación¹")):
                comparisons.append(display(caption,self.delta("volume","native",tag,"native",n=1)))
        body=section("Diferencias en la salida nativa","Δ = candidato menos control · un valor negativo favorece al candidato")
        headings=["Contraste","Candidato","Control","Δ MSE","Intervalo 95 %","Mejora","Lectura"]
        body+=table(headings,comparisons,(4,5),True)
        body+=section("Después de generar · Base protegida","No se atribuye la corrección al modelo")
        body+=table(headings,[display(name,self.delta("protected",a,"protected",b)) for name,a,b in (
            ("Proyección frente a inicial","projected","native"),
            ("Certificado frente a inicial","certified","native"),
            ("Certificado frente a proyección","certified","projected"))],(),True)
        body+=('<p class="note"><b>Qué cuenta como mejora.</b> La columna «Mejora» cuenta las escenas con menos MSE. El intervalo remuestrea escenas completas 10 000 veces dentro de cada procedencia. ¹ Los controles de precisión usan la misma primera semilla en ambas ramas. Los contrastes exploratorios no se ajustan por multiplicidad.</p>')
        return page("G28 + G30   /   CONTRASTES PAREADOS","¿Mejoró el generador por sí mismo?",
                    "Las dos primeras filas comparan con Base sin adaptar. Las guías mantienen los pasos de Base y el mismo presupuesto de entrada. Ningún contraste de la primera tabla recibe una segunda lectura.",body,
                    "Semilla de remuestreo 712634 · 8 imágenes GB82 y 8 del Smithsonian · Una muestra pequeña no garantiza resultados en otras cámaras")

    def policy_page(self):
        ms=self.means
        def value(stage,key):
            return float(ms["photos","protected",stage,2][key])
        rows=[]
        for stage,label in CHOICES.items():
            mse=value(stage,"mse")
            bound=value(stage,"pair_bound")
            control=value("random","mse")
            diff=self.delta("protected",stage,"protected","random") if stage!="random" else None
            ci="—" if diff is None else "["+format_value(diff["lo"])+", "+format_value(diff["hi"])+"]"
            change="—" if diff is None else format_value(mse-control)
            rows.append([label,format_value(mse),format_value(bound),change,ci,
                         format_value(value(stage,"unqueried_gap")),format_value(value(stage,"unsupported")*100)+" %"])
        content=section("Coste total por estrategia · 640 582 bits","Δ frente a la selección al azar, con el mismo coste")
        content+=table(["Selección","MSE","Peor caso","Δ MSE","Intervalo 95 %","Diversidad¹","Exceso²"],rows,(2,6))
        content+='<div class="half" style="margin-top:5px">'
        for key,title in [("mse","Error frente al original"),("pair_bound","Cota máxima compatible")]:
            content+="<div>"+section(title,"Menos es mejor")+'<div class="spectrum">'
            mx=max(value(s,key) for s in CHOICES)
            for strategy in ("random","volume","edge","edge_volume","minimax"):
                v=value(strategy,key)
                width=100*v/max(mx,1e-12)
                content+=f'<span>{CHOICES[strategy]}</span><div class="line"><div class="fill" style="width:{width:.3f}%"></div></div><span>{format_value(v)}</span>'
            content+="</div></div>"
        content+="</div>"
        content+=('<p class="note">¹ Diferencia absoluta media entre las dos realizaciones en zonas aún ambiguas. ² Porcentaje de píxeles con detalle de alta frecuencia que excede al original en más de 12,75 niveles. Es una señal de posible invención. Las barras de cada gráfico usan una escala propia.</p>')
        return page("G28 + G29   /   ADQUISICIÓN","El mismo presupuesto, distintas preguntas",
             "Se parte de Base protegida y proyectada. Cada estrategia recibe la segunda lectura de 1 638 posiciones de 16 384. La cota calcula el peor caso posible para la pareja de imágenes.",content,
             "Seis estrategias de G28 · Selección minimax G29 · Volumen redondeado G30 · MSE observado y peor caso se informan por separado")


def main(a):
    dest=a.out.resolve()
    require(not dest.is_relative_to(ROOT),"Usa una carpeta externa para los materiales de lectura")
    pages=[]
    if a.text is not None:
        require(a.generations is not None,"Se necesita la carpeta de imágenes generadas")
        pages.extend(text_pages(a.generations,a.text))
        emit(dest/"texto.html",pages)
        emit(dest/"contacto.html",catalog(a.generations,a.text))
    if a.exam is not None:
        data=Gallery(a.exam,a.requests,a.recon,a.scores,a.tables)
        numerical=[data.all_methods(),data.comparisons(),data.policy_page()]
        emit(dest/"tablas.html",numerical)
        pages.extend(numerical)
        if a.crops:
            pages.extend([data.scene_plate(*info) for info in data.extreme_scenes()])
            pages.append(data.crop_plate())
    require(pages,"Se requiere una evaluación")
    emit(dest/"laminas.html",pages)
    print(len(pages),"láminas · tamaño nativo de las imágenes")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("exam","requests","recon","scores","tables","text","generations"):
        p.add_argument("--"+key,type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--crops",action="store_true",help="Incluye ejemplos con imágenes abiertas de referencia")
    main(p.parse_args())
