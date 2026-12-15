"""Gráficas comparables de G34, G35 y la selección de regiones G33A."""
from argparse import ArgumentParser
from html import escape
from pathlib import Path
from statistics import mean
import csv
import json
import math

INK="#10233e"
MUTED="#4e6078"
BLUE="#244abd"
TEAL="#00675f"
RED="#aa3e1e"
GRID="#d5ddeb"
SPANISH={"mountains":"Montañas","forests":"Bosques","waterfalls":"Cascadas",
         "flowers":"Flores","fruit":"Frutas","bridges":"Puentes","ships":"Barcos","buildings":"Edificios"}


class Plot:
    def __init__(self,lang,title,subtitle,label):
        self.es=lang=="es"
        self.data=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="760" viewBox="0 0 1160 760" role="img">',
                   '<title>'+escape(self.t(title))+'</title>',
                   '<rect width="1160" height="760" rx="14" fill="white"/>',
                   '<g font-family="Segoe UI,Arial,sans-serif" style="font-variant-numeric:tabular-nums">']
        self.text(38,43,"V.I.D.A.  /  FORGE      ·      "+label,17,BLUE,700)
        self.text(38,92,title,33,INK,700)
        self.text(38,132,subtitle,19,MUTED)
        self.line(38,157,1122,157)

    def t(self,x):
        return x[0 if self.es else 1] if isinstance(x,tuple) else str(x)

    def fmt(self,x,n=2):
        if not math.isfinite(x):
            raise ValueError("Dato indefinido")
        s=f"{x:.{n}f}".replace("-","−")
        return s.replace(".",",") if self.es else s

    def text(self,x,y,title,size=18,c=INK,weight=400,anchor="start"):
        self.data.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{c}" '
                         f'font-weight="{weight}" text-anchor="{anchor}">{escape(self.t(title))}</text>')

    def line(self,x,y,w,h,c=GRID,width=1,style=""):
        self.data.append(f'<path d="M{x:.2f} {y:.2f} L{w:.2f} {h:.2f}" stroke="{c}" '
                         f'stroke-width="{width}" {style}/>')

    def point(self,x,y,color=BLUE,r=6):
        self.data.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}" stroke="white" stroke-width="1.25"/>')

    def limits(self,values,a,b,top,bottom):
        low=min(min(values),0)
        high=max(max(values),20)
        gap=(high-low)/6
        u=10**math.floor(math.log10(gap))
        step=next(k*u for k in (1,2,2.5,5,10) if k*u>=gap)
        start,stop=math.floor(low/step),math.ceil(high/step)
        def pos(x):
            return a+(x-start*step)*(b-a)/(step*(stop-start))
        for j in range(start,stop+1):
            x=pos(j*step)
            self.line(x,top,x,bottom,GRID if j else "#8091a8",1 if j else 2)
            self.text(x,bottom+25,self.fmt(j*step,0 if float(step).is_integer() else 1),15,MUTED,500,"middle")
        self.line(pos(20),top,pos(20),bottom,TEAL,2.2,'stroke-dasharray="5,4"')
        return pos

    def finish(self,legend):
        self.line(38,685,1122,685)
        self.text(38,725,legend,16,MUTED)
        return "\n".join(self.data+["</g></svg>",""])


def main_chart(s,g,lang):
    v=Plot(lang,("¿Se sostiene el 20 % de mejora?","Does the 20% improvement hold?"),
           ("Reducción del error cuadrático medio frente a 1 638 bloques exactos elegidos por bordes.",
            "Mean squared error reduction against 1,638 exact blocks selected by edges."),"G34  +  G35")
    label={"ctx_edge":("Bordes con contexto","Edges with context"),"ctx_group":("Grupos con contexto","Groups with context"),
           "sign":("Signos fijos","Fixed signs"),"classic":("Contador directo","Direct counter"),
           "wave":("Dos rondas","Two rounds"),"oracle":("Lecturas sin ruido","Noiseless readings"),
           "full":("Código digital","Digital coding")}
    data={k:s["vs_edge"][k] if k!="full" else g["contrasts"]["edge"] for k in label}
    for x,t,align in ((38,("Método","Method"),"start"),(315,"MSE","end"),
                      (588,("Cambio en %","Change in %"),"middle"),(939,("Estimación","Estimate"),"end"),
                      (1122,("Intervalo 95 %","95% interval"),"end")):
        v.text(x,201,t,17,MUTED,650,align)
    pos=v.limits([z for row in data.values() for z in row["pct"].values()],360,829,227,609)
    for j,(k,item) in enumerate(data.items()):
        y=253+55*j
        m=s["means"][k] if k!="full" else g["means"]["full"]
        clr=TEAL if k=="full" else BLUE if k=="wave" else INK
        v.text(38,y+6,label[k],19,clr,700 if k in ("wave","full") else 500)
        v.text(315,y+6,v.fmt(m),18,INK,500,"end")
        p=item["pct"]
        v.line(pos(p["lo"]),y,pos(p["hi"]),y,clr,3)
        for key in ("lo","hi"):
            v.line(pos(p[key]),y-6,pos(p[key]),y+6,clr,2)
        v.point(pos(p["value"]),y,clr,7)
        v.text(939,y+6,v.fmt(p["value"]),19,clr,700,"end")
        v.text(1122,y+6,v.fmt(p["lo"],1)+" … "+v.fmt(p["hi"],1),17,MUTED,500,"end")
    v.text(38,658,(f'{s["n"]} fotos · Control de bordes, MSE {v.fmt(s["means"]["edge"])}',
                    f'{s["n"]} photos · Edge control, MSE {v.fmt(s["means"]["edge"])}'),17,INK,600)
    v.text(1122,658,("Línea discontinua · Meta del 20 %","Dashed line · 20% target"),16,TEAL,650,"end")
    return v.finish(("El emisor digital usa el RGB completo. Los detectores simulan conteos y la energía real no se mide.",
                     "The digital encoder has full RGB access. Both detectors use simulated counts. Energy was not measured."))


def groups_chart(data,lang):
    v=Plot(lang,("¿En qué escenas funciona?","Which scenes benefit?"),
           ("Dos usos de 2 048 bytes adicionales. Cada porcentaje compara medias con el control de bordes del grupo.",
            "Two ways to spend 2,048 extra bytes. Each percentage compares means with that group’s edge baseline."),"G34  +  G35")
    points={}
    for k in SPANISH:
        rows=[r for r in data if r["group"]==k and r["used"]=="True"]
        edge=mean(float(r["edge"]) for r in rows)
        points[k]=[len(rows)]+[100*(1-mean(float(r[a]) for r in rows)/edge) for a in ("wave","full")]
    for x,s,a in ((38,("Grupo","Group"),"start"),(210,"n","end"),
                  (563,("Reducción de MSE en %","MSE reduction in %"),"middle"),
                  (998,("Dos rondas","Two rounds"),"end"),(1122,("Digital","Digital"),"end")):
        v.text(x,202,s,17,MUTED,650,a)
    pos=v.limits([n for z in points.values() for n in z[1:]],255,851,224,607)
    for i,(k,(n,a,b)) in enumerate(points.items()):
        y=248+i*48
        v.text(38,y+6,(SPANISH[k],k.title()),19,INK,550)
        v.text(210,y+6,n,18,MUTED,500,"end")
        v.line(pos(a),y-3,pos(b),y+3,"#85919e",2)
        v.point(pos(a),y-3,BLUE,7)
        v.point(pos(b),y+3,TEAL,7)
        v.text(998,y+6,v.fmt(a),19,BLUE,700,"end")
        v.text(1122,y+6,v.fmt(b),19,TEAL,700,"end")
    v.point(46,656,BLUE)
    v.text(62,662,("Modelo de dos rondas","Two-pass simulation"),17,BLUE,650)
    v.point(355,656,TEAL)
    v.text(371,662,("Código digital","Digital coding"),17,TEAL,650)
    v.text(1122,662,("Línea discontinua · 20 %","Dashed line · 20%"),16,TEAL,600,"end")
    return v.finish(("Los grupos describen búsquedas en Wikimedia Commons. Algunos fotógrafos aparecen más de una vez.",
                     "Groups refer to Wikimedia Commons searches. Some photographers appear more than once."))


def light_chart(s,lang):
    v=Plot(lang,("La misma pregunta con menos señal","The same question with less signal"),
           ("Cambio frente al control de bordes. Un valor negativo indica más error.",
            "Change against the edge baseline. Negative values mean more error."),"G34")
    panels=[(("Visibilidad · 4 096 detecciones","Visibility · 4,096 detections"),
             [(0,"v0"),(.50,"v50"),(.95,"v95"),(.98,"v98"),(.99,"v99"),(.995,"v995"),(.999,"v999"),(1,"wave")]),
            (("Detecciones · visibilidad 1","Detections · visibility 1"),
             [(64,"count64"),(128,"count128"),(512,"count512"),(1024,"count1024"),(2048,"count2048"),(4096,"wave")])]
    v.line(580,183,580,650)
    for j,(title,items) in enumerate(panels):
        left=38+568*j
        v.text(left,205,title,22,INK,690)
        for dx,word in ((0,("Media","Mean") if j else "V"),(240,("Reducción %","Reduction %")),(515,("Intervalo 95 %","95% interval"))):
            v.text(left+dx,247,word,17,MUTED,650,"end" if dx else "start")
        for i,(n,k) in enumerate(items):
            y=285+i*48
            p=s["vs_edge"][k]["pct"]
            v.line(left,y-22,left+514,y-22)
            v.text(left,y+6,v.fmt(n,0 if j else 3),19)
            v.text(left+240,y+6,v.fmt(p["value"]),21,TEAL if p["value"]>=20 else RED if p["value"]<0 else INK,660,"end")
            v.text(left+515,y+6,v.fmt(p["lo"])+" … "+v.fmt(p["hi"]),18,MUTED,500,"end")
    v.text(606,588,("Las detecciones son medias por consulta.","Detections are expected values per query."),17,INK,600)
    v.text(606,617,("Cada realización pide 14 336 respuestas.","Each run asks 14,336 binary questions."),17,MUTED)
    return v.finish(("Simulación de variables aleatorias. La visibilidad modifica la etapa de magnitud. Los signos usan el contador directo.",
                     "The simulation changes visibility in the magnitude pass. All signs are obtained from direct counts."))


def coverage_chart(s,lang):
    v=Plot(lang,("¿Sirve abstenerse?","When is abstention useful?"),
           ("Error entre los bloques aceptados. Cambia el orden de revisión y se conservan los mismos píxeles.",
            "Mean error among retained blocks. Only their review order changes. The pixels stay fixed."),"G33A")
    paths=(("spread",("Dispersión","Spread")),("second",("Segundo momento","Second moment")),
           ("shift",("Desplazamiento","Shift")),("energy",("Entorno","Context")),("random",("Azar","Random")))
    coords=[308,548,773,954,1120]
    v.text(38,218,("Cobertura","Coverage"),18,MUTED,650)
    for x,(_,desc) in zip(coords,paths):
        v.text(x,218,desc,18,MUTED,650,"end")
    for i,(size,row) in enumerate(sorted(s["estimates"].items(),key=lambda pair:int(pair[0]))):
        y=269+i*58
        v.line(38,y-29,1122,y-29)
        v.text(38,y+6,str(round(int(size)/16384*100))+" %",21,INK,600)
        for x,(key,_) in zip(coords,paths):
            v.text(x,y+6,v.fmt(row[key]),21,BLUE if key=="second" else INK,650 if key=="second" else 480,"end")
    v.text(38,628,("A menor cobertura se dejan más bloques sin juzgar.","Lower coverage leaves more blocks unassessed."),19,INK,640)
    v.text(38,656,("El segundo momento combina dispersión y desplazamiento cuadrático respecto a la predicción inicial.",
                   "The second moment combines spread and squared displacement from the initial prediction."),18,MUTED)
    return v.finish(("Los valores se calculan en el control adaptativo. No se usan los colores originales para ordenar los bloques.",
                     "These results use the adaptive control. The true colours are not used to rank the blocks."))


def build(wave,digital,alert,out):
    def get(f):
        return json.loads((f/"summary.json").read_text(encoding="utf8"))
    a,d,g=get(wave)["main"],get(digital)["assessment"],get(alert)
    if not a["n"]==d["n"]==g["n"]:
        raise ValueError("Las muestras no coinciden")
    with (digital/"photos.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f))
    out.mkdir(exist_ok=True,parents=True)
    for lang in ("es","en"):
        for name,figure in (("targets",main_chart(a,d,lang)),("light",light_chart(a,lang)),
                            ("groups",groups_chart(rows,lang)),("coverage",coverage_chart(g,lang))):
            (out/f"{name}-{lang}.svg").write_text(figure,encoding="utf8",newline="\n")


if __name__=="__main__":
    q=ArgumentParser(description=__doc__)
    for k in ("wave","digital","alert","out"):
        q.add_argument("--"+k,type=Path,required=True)
    build(**vars(q.parse_args()))
