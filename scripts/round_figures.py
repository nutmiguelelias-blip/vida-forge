"""Ilustraciones de R37 y R38 a partir de los enteros y de las tablas publicadas."""
from collections import Counter
from html import escape
from pathlib import Path
import csv
import json
import numpy as np

from vida_forge.safe_band import inside_band
from vida_forge.safe_rounding import alternatives
from vida_forge.windows import WindowSensor

ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT / "results/rounding-safe"
SECOND = ROOT / "results/rounding-band"
OUT = ROOT / "docs/figures/round"
INK, MUTE, BLUE, TEAL, RUST = "#11243b","#40566e","#2749c7","#006760","#a63718"
LINE = "#c9d5e1"


def rect(x, y, w, h, colour, r=0):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{colour}"/>'


def label(x, y, title, size=18, color=INK, weight=400, anchor="start"):
    return (f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(title))}</text>')


def center(x, y, msg, size=18, ink=INK, weight=600):
    return label(x,y,msg,size,ink,weight,"middle")


def svg(title, h, items):
    wrap = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {h}" '
            f'role="img" aria-label="{escape(title)}" font-family="Arial,sans-serif">')
    return "\n".join([wrap,rect(0,0,840,h,"#ffffff"),label(16,29,title,24,INK,700),
                      rect(16,45,808,1,LINE),*items,rect(16,h-3,808,1,LINE),"</svg>",""])


def positions(en):
    p, m, y = [2]*4,5,14
    s = WindowSensor(m,1,1)
    a = alternatives(p,y,sensor=s)
    f = inside_band(p,y,sensor=s).forced
    names = (["Initial","Free optimum","Nearest sum","Best match"] if en else
             ["Inicio","Óptimo libre","Suma cercana","Óptimo compatible"])
    result = []
    for j, choice in enumerate([None,a["common"],a["balanced"],f]):
        x = 109 + j*207
        values = p if choice is None else choice.values.tolist()
        change = 0 if choice is None else int(choice.worst_change)
        color = MUTE if j == 0 else TEAL if j == 3 else RUST if j == 2 else BLUE
        result.append(center(x,80,names[j],18,color))
        for n, v in enumerate(values):
            u,w = x-74+(n%2)*76,99+(n//2)*76
            c = "#" + f"{int(v*255/m):02x}"*3
            result += [rect(u,w,72,72,c,7),center(u+36,w+46,v,32,INK if v>=3 else "#fff")]
        result.append(center(x,278,("Sum " if en else "Suma ")+str(sum(values)),20,INK))
        risk = ("Baseline" if en else "Referencia") if not j else ("Worst " if en else "Máximo ")+f"{change:+d}".replace("-","−")
        result.append(center(x,304,risk,18,color))
    return svg("Reading 14 · sums 13 to 15" if en else "Lectura 14 · sumas de 13 a 15",329,result)


def histogram(en):
    counts = Counter()
    for n in (17,18,19):
        for a in range(n+1):
            counts[a] += (n-a+2)*(n-a+1)//2
    if sum(counts.values()) != 4010 or sum(counts[i] for i in range(5)) != 2315:
        raise ValueError("No coincide la cuenta de alternativas")
    items = [label(19,79,"Worse" if en else "Con más error",18,RUST,700),
             label(255,79,"Better" if en else "Con menos error",18,TEAL,700),
             rect(21,275,797,1,LINE)]
    for i in range(20):
        h = 150*counts[i]/max(counts.values())
        x = 23 + i*40
        items.extend([rect(x,275-h,32,h,RUST if i<5 else TEAL,2),
                      center(x+16,267-h,counts[i],15,INK,400),center(x+16,299,i,16,MUTE)])
    items.append(center(420,335,("First intensity in the hidden original" if en else
                                "Primera intensidad del original oculto"),18))
    return svg("What if the first 4 becomes 5?" if en else "¿Qué pasa al cambiar el primer 4 por un 5?",355,items)


def number(n, en, d=2):
    return f"{n:.{d}f}".replace(".", "." if en else ",").replace("-","−")


def cost(en):
    data = json.loads((SECOND / "summary.json").read_bytes())["samples"]["photos"]["protected"]["metrics"]
    labels = ["Initial","Old filter","Common","Hybrid","Cautious","Forced","Projection"] if en else [
        "Inicio","Filtro anterior","Común","Híbrida","Prudente","Obligatoria","Proyección"]
    fields = ["native","certified","common","hybrid","prudent","forced","projected"]
    content = [label(18,78,"Output" if en else "Salida",18,MUTE,700),
               label(210,78,"Sums outside the band" if en else "Sumas fuera de banda",17,MUTE,700),
               center(626,78,"MSE",17,MUTE),center(758,78,"Harmed" if en else "Perjudicados",17,MUTE)]
    for j,k in enumerate(fields):
        top=110+40*j
        result=data[k]
        color=TEAL if k=="prudent" else BLUE if k in ("common","hybrid") else MUTE
        value=result["wrong_pct"]
        count=f"{result['increased']:,}".replace(","," ")
        if k=="prudent":
            content.append(rect(12,top-22,816,35,"#e6f5ef",5))
        content.extend([label(18,top,labels[j],18,color,600),
                        rect(210,top-14,240,14,"#e6ebf2",4),
                        rect(210,top-14,2.4*value,14,color,4),
                        label(547,top,number(value,en)+" %",18,color,600,"end"),
                        label(666,top,number(result["mse"],en,3),18,INK,500,"end"),
                        label(805,top,count,18,RUST if result["increased"] else INK,600,"end")])
    return svg("Protected Base · 16 photos and two seeds" if en else "Base protegida · 16 fotos y dos semillas",378,content)


def per_photo(en):
    vals = {}
    for path in [FIRST, SECOND]:
        with (path / "cases.csv").open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                if row["method"] == "protected" and row["group"] != "synthetic":
                    vals.setdefault(row["scene"],{}).setdefault(row["stage"],[]).append(float(row["mse"]))
    def delta(name,key):
        record=vals[name]
        if len(record[key])!=2 or len(record["prudent"])!=2:
            raise ValueError("Semillas incompletas")
        return 100*(1-np.mean(record["prudent"])/np.mean(record[key]))
    body = [label(18,78,"Image" if en else "Escena",17,MUTE,600),
            label(225,78,"Against old filter" if en else "Frente al filtro anterior",17,BLUE,700),
            label(522,78,"Against projection" if en else "Frente a proyección",17,TEAL,700)]
    for i,name in enumerate(sorted(vals,key=lambda n:-delta(n,"certified"))):
        y=111+i*28
        body.append(label(18,y,name,17,INK))
        for col,key in enumerate(("certified","projected")):
            score=delta(name,key)
            x0=225 if not col else 541
            pos=x0+score*(3.6 if not col else 88)
            tone=(BLUE if not col else TEAL) if score>=0 else RUST
            x=min(x0,pos)
            body.extend([rect(x0,y-16,1,28,LINE),rect(x,y-8,abs(pos-x0),2,tone),
                         rect(pos-4,y-11,8,8,tone,4),
                         label(497 if not col else 814,y,number(score,en,3 if col else 2),17,tone,600,"end")])
    if len(vals)!=16:
        raise ValueError("Faltan fotografías")
    body.append(label(19,576,("Reduction in %. Separate scales. Negative means more error." if en else
                              "Reducción en %. Escalas distintas. Un valor negativo indica más error."),17,MUTE))
    return svg("Cautious option by scene" if en else "La opción prudente por escena",598,body)


def create():
    for key, build in (("sum14",positions),("sum18",histogram),("risk",cost),("each",per_photo)):
        for lang in ("es","en"):
            yield f"{key}-{lang}.svg",build(lang=="en")


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    for name,data in create():
        (OUT/name).write_text(data,encoding="utf8",newline="\n")
