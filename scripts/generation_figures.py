"""Figuras de generación, adquisición y daño de G28 a G30 a partir de las tablas."""
from pathlib import Path
from argparse import ArgumentParser
from hashlib import sha256
import csv
import json
from scripts.wave_figures import Plot, INK, BLUE, TEAL, RED, MUTED, GRID


def lookup(rows,**keys):
    group=[r for r in rows if all(r[k]==v for k,v in keys.items())]
    if len(group)!=1:
        raise ValueError("Se esperaba una única comparación")
    return group[0]


def guidance(pairs,lang):
    p=Plot(lang,("¿Qué mejora al guiar el generador?","What improves during generation?"),
           ("Reducción del MSE respecto al control indicado, antes de corregir la imagen.",
            "MSE reduction relative to the named control before correcting the image."),"G28 + G30")
    scenarios=[
        ("plain","frozen",("Simple / original","Plain / frozen")),
        ("protected","frozen",("Protegida / original","Protected / frozen")),
        ("protected","plain",("Protegida / simple","Protected / plain")),
        ("uniform","protected",("Uniforme / protegida","Uniform / protected")),
        ("volume","protected",("Volumen / protegida","Volume / protected")),
        ("volume","uniform",("Volumen / uniforme","Volume / uniform")),
        ("volume","shuffle",("Volumen / permutada","Volume / shuffled")),
        ("volume","brightness",("Volumen / gris medio¹","Volume / mid-gray¹"))]
    x=lambda v:355+(float(v)+10)*9.7
    for v in range(-10,41,10):
        p.line(x(v),222,x(v),605,GRID if v else INK,1 if v else 2)
        p.text(x(v),632,p.fmt(v,0)+"%",16,MUTED,500,"middle")
    for px,label,align in ((38,("Propuesta / control","Proposal / control"),"start"),
                           (600,("Menor error a la derecha","Less error to the right"),"middle"),
                           (1122,("Cambio e intervalo del 95 %","Change and 95% interval"),"end")):
        p.text(px,198,label,18,MUTED,650,align)
    for j,(a,b,label) in enumerate(scenarios):
        row=lookup(pairs,set="photos",metric="mse",candidate=a,control=b,stage="native",comparison="native")
        val,lo,hi=(float(row[k]) for k in ("reduction_pct","low_pct","high_pct"))
        y=244+48*j
        clr=TEAL if val>=0 else RED
        if not -10<=lo<=hi<=40:
            raise ValueError("Revisar escala")
        p.text(38,y+6,label,19,INK,600)
        p.line(x(lo),y,x(hi),y,clr,3)
        for end in (lo,hi):
            p.line(x(end),y-7,x(end),y+7,clr,2)
        p.point(x(val),y,clr,6)
        p.text(1122,y+6,p.fmt(val)+"   ["+p.fmt(lo)+" … "+p.fmt(hi)+"]",17,clr,600,"end")
    return p.finish(("16 escenas · Dos semillas por escena, excepto ¹, solo la primera. Intervalos descriptivos sin ajuste simultáneo.",
                     "16 scenes · Two seeds per scene, except ¹, first seed only. Descriptive intervals without multiplicity adjustment."))


def acquisition(report,lang):
    p=Plot(lang,("¿Dónde usar 1 638 consultas?","Where to spend 1,638 queries?"),
           ("Reducción del MSE frente al azar con la misma Base protegida y el mismo coste adicional.",
            "Reduction against random queries using the same protected Base and the same extra bytes."),"G28 + G29")
    x=lambda f:360+8.4*f
    names=[("volume",("Volumen","Volume")),("edge",("Bordes","Edges")),
           ("edge_volume",("Bordes y volumen","Edges and volume")),
           ("disagreement",("Desacuerdo","Disagreement")),
           ("minimax",("Peor caso","Worst case")),
           ("rounded_volume",("Volumen redondeado","Rounded volume"))]
    for v in range(0,71,10):
        p.line(x(v),222,x(v),614,GRID if v else INK,1 if v else 2)
        p.text(x(v),641,p.fmt(v,0)+"%",16,MUTED,500,"middle")
    for x0,b,c in ((40,("Estrategia","Strategy"),MUTED),(363,("16 fotografías","16 images"),BLUE),
                   (666,("4 cartas","4 charts"),TEAL)):
        p.text(x0,198,b,19,c,650)
    for j,(key,label) in enumerate(names):
        y=250+66*j
        p.text(38,y+7,label,20,INK,600)
        for dy,co,clr in [(-11,"photos",BLUE),(13,"charts",TEAL)]:
            val=report["observations"][co]["policies"][key]["versus_random"]
            p.line(x(0),y+dy,x(val),y+dy,clr,10)
            p.text(x(val)+13 if val>0 else x(val)-12,y+dy+5,p.fmt(val)+" %",16,clr,650,
                   "start" if val>0 else "end")
    return p.finish(("Cada estrategia adquirió otras 1 638 posiciones por escena. Las cartas se analizan aparte.",
                     "Each strategy acquired a further 1,638 sites per scene. Charts are evaluated separately."))


def protection(means,lang):
    p=Plot(lang,("El coste de proteger cada bloque","The cost of protecting every block"),
           ("FLUX Base protegida. Cada grupo contiene cuatro valores de un solo canal.",
            "Protected FLUX Base. Each group contains four values from one channel."),"G29")
    for x,k,align in [(38,("Etapa","Stage"),"start"),(641,("MSE medio","Mean MSE"),"end"),
                      (870,("Grupos dañados","Groups harmed"),"end"),(1122,("Fuera de banda","Outside band"),"end")]:
        p.text(x,215,k,18,MUTED,650,align)
    stages=[("native",("Inicial","Native")),("continuous",("Continua","Continuous")),
            ("projected",("Entera","Integer")),("certified",("Certificada","Certified"))]
    for j,(k,lab) in enumerate(stages):
        row=lookup(means,set="photos",method="protected",stage=k,seeds="2")
        mse=float(row["mse"])
        y=277+82*j
        p.text(38,y+6,lab,22,INK,620)
        p.line(235,y,235+1.85*mse,y,BLUE,17)
        p.text(641,y+6,p.fmt(mse),21,INK,600,"end")
        n=round(float(row["quad_hurt"])*int(row["n"])*int(row["seeds"]))
        p.text(870,y+6,"—" if j==0 else f"{n:,}".replace(","," "),21,RED if n else TEAL,620,"end")
        p.text(1122,y+6,p.fmt(100*float(row["violation"]))+" %",21,INK,620,"end")
        p.line(38,y+37,1122,y+37)
    p.text(38,615,("Daño = mayor error cuadrático del grupo frente a la propuesta inicial.",
                   "Harm = larger squared group error than in the original proposal."),18,MUTED)
    p.text(38,651,("Fuera de banda = suma incompatible con los márgenes de la medición.",
                   "Outside band = sum incompatible with the measurement bounds."),18,MUTED)
    return p.finish(("16 referencias · 2 semillas · 1 572 864 grupos por etapa. La regla certificada conserva las propuestas rechazadas.",
                     "16 references · 2 seeds · 1,572,864 groups per stage. The certified rule keeps the original when it declines."))


def build(folder,out):
    out.mkdir(parents=True,exist_ok=True)
    summary=json.loads((folder/"summary.json").read_text(encoding="utf8"))
    def read(filename,field):
        p=folder/filename
        if sha256(p.read_bytes()).hexdigest()!=summary[field]:
            raise ValueError("Cambió la tabla "+filename)
        with p.open(encoding="utf8",newline="") as f:
            return list(csv.DictReader(f))
    means=read("means.csv","scores_sha256")
    pairs=read("paired.csv","deltas_sha256")
    for lang in ("es","en"):
        for name,graph in (("guide",guidance(pairs,lang)),("ask",acquisition(summary,lang)),
                           ("bound",protection(means,lang))):
            (out/(name+"-"+lang+".svg")).write_text(graph,encoding="utf8",newline="\n")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    build(a.source,a.out)
