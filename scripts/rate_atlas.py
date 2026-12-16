"""Láminas completas del barrido. Solo para uso local con datos ya evaluados."""
from argparse import ArgumentParser
from pathlib import Path

from scripts.rate_plates import Gallery, CONTRASTS, FIXED
from scripts.window_plates import page, table, section, format_value as fmt, read_csv, emit, require
from scripts.window_input import ROOT, read, sha

NAMES = {"field":"Un campo por bloque", "sparse":"Pistas dispersas", "group":"Por grupos"}
ALTS = [("group",1),("sparse",1),("packet",1),("ideal",1),("none",0)]
COLS = ["Grupos","Dispersa","Paquete","Ideal","Sin pista"]


def read_sources(folder):
    report = read(folder/"checks.json")
    require(sha(folder/"scenes.csv") == report["hashes"]["scenes.csv"],"Tabla alterada")
    return read_csv(folder/"scenes.csv")


def pages(rows, label, expected):
    costs = {}
    for r in rows:
        k = (r["scene"],r["family"],int(r["b"]))
        require(k not in costs,"Nombre de escena repetido.")
        costs[k] = float(r["mse"])
    scenes = sorted({k[0] for k in costs})
    require(len(scenes)==expected and len(costs)==39*expected,"Faltan resultados en la tabla.")
    def mse(s,k):
        return costs[(s,*k)]

    def display(titles,data,rows=()):
        # La réplica tiene cuatro filas adicionales.
        text = table(titles,data,rows,small=True)
        if expected>16:
            text = text.replace("<td","<td style='padding-block:4px'")
        return text

    def part(title,caption,head,data,foot):
        body = section("Reducción del MSE frente al control fijo · %",label)
        body += display(head,data)
        return page("G32   /   "+label,title,caption,body,foot)

    chart = []
    for family,title in NAMES.items():
        summary=[]
        for s in scenes:
            base=mse(s,FIXED)
            require(base>0,"Error de referencia nulo.")
            row=[s,fmt(base)]
            for bit in range(1,10):
                row.append("—" if (family=="field" and bit==1)
                           else fmt(100*(1-mse(s,(family,bit))/base),1))
            summary.append(row)
        header=["Escena","MSE bordes"]+[str(i)+" b" for i in range(1,10)]
        cap=("La primera cifra es el error de las 1 638 consultas exactas. Las demás son reducciones en porcentaje. "
             "Un valor negativo significa que esta opción deja más error en esa imagen.")
        footer=("Un campo de un bit no admite el error de ±1. Dos bits permiten una palabra constante."
                if family=="field" else
                "Los bits son un promedio por bloque. La última columna usa también el relleno de la prueba de nueve bits.")
        if expected==4:
            chart.extend([[line[0],{"field":"Campo","sparse":"Dispersa","group":"Grupos"}[family],*line[2:]] for line in summary])
        else:
            yield part(title,cap,header,summary,footer)
    data=[]
    for s in scenes:
        base=mse(s,FIXED)
        data.append([s,fmt(base)]+[fmt(100*(1-mse(s,k)/base),1) for k in ALTS])
    if expected==4:
        content=section("Reducción frente a bordes · %",label)
        content+=table(["Escena","Método"]+[str(i)+" b" for i in range(1,10)],chart,range(8,12),small=True)
        content+=section("Controles de un bit · %","La columna MSE bordes es el error del control.")
        content+=table(["Escena","MSE bordes",*COLS],data,small=True)
        yield page("G32   /   "+label,"Las cuatro cartas por separado",
                   "Las cartas tienen verdad conocida. Los porcentajes negativos indican más error que el control. "
                   "El guion marca un campo que no admite los tres errores posibles.",
                   content,"La columna ideal supone transmisión sin ruido. No se mezclan las cartas con las 16 fotos.")
        return
    yield part("¿Basta una pista de un bit?",
               "La columna de bordes es MSE. Las demás expresan la reducción del error en porcentaje. "
               "El bit ideal se transmite sin ruido. El paquete recibe un error por entero de 16 bits.",
               ["Escena","MSE bordes",*COLS],data,
               "El control de bordes usa 18 633 bytes adicionales. Las cuatro propuestas usan 2 048. La última columna no usa datos extra.")


def build(exam,recon,answers,scores,transfer,out):
    require(not out.resolve().is_relative_to(ROOT),"Solo en la galería local.")
    gallery=Gallery(exam,recon,answers,scores)
    source=read_sources(scores)
    replica=read_sources(transfer)
    layers=[gallery.comparison(k) for k in CONTRASTS]+[gallery.crops()]
    for branch,tag in (("mean","Media"),("flux","Base protegida")):
        bucket=[r for r in source if r["branch"]==branch]
        for cards,n,name in [(False,16,"16 fotos"),(True,4,"4 cartas")]:
            panel=[r for r in bucket if (r["group"]=="synthetic")==cards]
            layers.extend(pages(panel,tag+" · "+name,n))
    layers.extend(pages(replica,"G32R · 20 objetos",20))
    emit(out/"barrido.html",layers)
    print(len(layers),"láminas. Las dos semillas de Base se promedian por escena.")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for field in ("exam","recon","answers","scores","transfer","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    build(**vars(parser.parse_args()))
