"""Curvas y tablas localizadas del barrido, sin consultar los originales."""
from argparse import ArgumentParser
import csv
from html import escape
import math
from pathlib import Path

from scripts.window_input import read, sha
from vida_forge.rates import ALL

INK = "#11243b"
MUTED = "#41596c"
COLORS = {"field":"#2645b3","sparse":"#b04804","group":"#007265",
          "ideal":"#622e8c","packet":"#901339","none":"#3c4959"}
NAMES = {"field":("Campo","Field"),"sparse":("Dispersa","Sparse"),
         "group":("Por grupos","Groups"),"ideal":("Bit ideal","Ideal bit"),
         "packet":("Paquete de 16","Packet of 16"),"none":("Sin pistas","Zero extra")}
GROUPS = {"photos":("16 imágenes abiertas","16 open images"),
          "charts":("Cuatro cartas","Four charts"),
          "transfer":("20 objetos de réplica","20 replication objects")}


def values(directory, subset, branch):
    source = directory / "contrasts.csv"
    if read(directory / "checks.json")["hashes"][source.name] != sha(source):
        raise ValueError("La tabla de contrastes cambió")
    with source.open(encoding="utf8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == subset and r["branch"] == branch]
    items = {(r["family"],int(r["b"])):r for r in rows}
    if len(rows) != len(ALL) or set(items) != set(ALL):
        raise ValueError("Faltan resultados")
    return items


def num(x, lang=0, places=1):
    s = f"{float(x):.{places}f}".replace("-", "−")
    return s if lang else s.replace(".", ",")


def label(x, y, text, size=17, color=INK, anchor="start", weight=400):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(text)}</text>')


def point(family, x, y):
    c = COLORS[family]
    if family == "group":
        return f'<path d="M{x-6} {y+5} L{x} {y-7} L{x+6} {y+5} Z" fill="{c}"/>'
    if family in ("packet","sparse"):
        fill = c if family == "sparse" else "white"
        r = 5 if family == "sparse" else 8
        return f'<rect x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" stroke="{c}" stroke-width="2.5" fill="{fill}"/>'
    fill = "white" if family == "field" else c
    return f'<circle cx="{x}" cy="{y}" r="5" fill="{fill}" stroke="{c}" stroke-width="2.5"/>'


def headline(subset, branch, lang):
    decoder = (("Media proyectada","Projected mean") if branch == "mean"
               else ("Corrección de Base protegida","Protected Base postprocessing"))
    return GROUPS[subset][lang] + "  ·  " + decoder[lang]


def curve(items, subset, branch, lang):
    es = not lang
    title = headline(subset, branch, lang)
    y_data = {(k,b):float(r["reduction"]) for (k,b),r in items.items() if k in COLORS}
    if any(not math.isfinite(v) for v in y_data.values()):
        raise ValueError("Valores no finitos")
    lo, hi = min(-5,*y_data.values()), max(26,*y_data.values())
    ideal = (hi-lo)/6
    power = 10**math.floor(math.log10(ideal))
    step = next(v*power for v in (1,2,2.5,5,10) if v*power >= ideal)
    low = step*math.floor((lo-0.06*(hi-lo))/step)
    high = step*math.ceil((hi+0.06*(hi-lo))/step)
    def px(b):
        return 116+99*b
    def py(v):
        return round(537 - (v-low)/(high-low)*355, 3)
    def line(x1, y1, x2, y2, color, dash="", width=1):
        attr = f' stroke-dasharray="{dash}"' if dash else ""
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                f'stroke-width="{width}"{attr}/>')
    figure = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="818" viewBox="0 0 1080 818" '
              f'role="img" aria-label="{escape(title)}">', f'<title>{escape(title)}</title>',
              '<rect width="1080" height="702" fill="#fff"/>',
              label(42,36,"V.I.D.A. FORGE     /     "+("RÉPLICA" if es else "REPLICATION") if subset=="transfer"
                    else "V.I.D.A. FORGE     /     G32",15,"#006a69",weight=700),
              label(42,78,title,30,weight=700),
              label(42,111,("Reducción del MSE frente a 1 638 consultas por bordes (%)" if es else
                            "MSE reduction vs 1,638 exact edge queries (%)"),20,MUTED)]
    for x, family in zip((51,206,363,550,691,890), NAMES, strict=True):
        figure += [point(family,x,147), label(x+17,153,NAMES[family][lang],17,COLORS[family],weight=700)]
    for b in range(10):
        figure.append(line(px(b),182,px(b),537,"#e8eef1"))
        figure.append(label(px(b),564,str(b),18,INK,"middle",700))
    for i in range(round((high-low)/step)+1):
        tick = low+i*step
        if abs(py(tick)-py(20)) < 20:
            continue
        figure.append(line(90,py(tick),1032,py(tick),"#8499aa" if tick==0 else "#d8e1e8",
                           width=2 if tick==0 else 1))
        figure.append(label(77,py(tick)+6,num(tick,lang,int(tick%1!=0)),16,MUTED,"end"))
    figure += [line(90,py(20),1032,py(20),"#334458","8 5",2),
               label(77,py(20)+6,"20",18,INK,"end",700)]
    for family, dash in (("sparse","9 6"),("field",""),("group","3 4")):
        points = sorted((b,v) for (f,b),v in y_data.items() if f == family)
        for (a,u),(b,v) in zip(points,points[1:]):
            figure.append(line(px(a),py(u),px(b),py(v),COLORS[family],dash,3.2))
    for family in ("packet","ideal","sparse","group","field","none"):
        for (tag,b),value in y_data.items():
            if family == tag:
                figure.append(point(tag,px(b),py(value)))
    figure += [label(562,599,("Bits adicionales por posición RGB, antes del relleno" if es else
                               "Extra bits per RGB position before padding"),18,INK,"middle",700),
               line(42,620,1034,620,"#c8d6df"),
               label(42,650,("La línea discontinua marca el 20 %. Un valor negativo indica mayor error que el control." if es
                            else "The dashed line marks 20%. Negative values mean more error than the fixed control."),17,MUTED),
               label(42,678,("A 1 bit por campo no cabe el ruido. Paquetes y grupos usan costes medios. Intervalos en la tabla." if es
                            else "A one-bit field cannot fit the noise. Packets and groups use mean rates. See intervals in the table."),17,MUTED),
               '<rect x="42" y="703" width="992" height="92" rx="4" fill="#edf3f6"/>',
               label(59,732,("Mínimo con reducción ≥20 %" if es else "Minimum at ≥20% reduction"),17,INK,weight=700),
               label(59,757,("Estimación" if es else "Point estimate"),16,MUTED),
               label(59,782,("Límite inferior conjunto" if es else "Simultaneous lower bound"),16,MUTED)]
    for x, family in zip((465,680,897), ("field","sparse","group"), strict=True):
        first = sorted(((b,row) for (f,b),row in items.items() if f == family))
        figure.append(label(x,732,NAMES[family][lang],17,COLORS[family],"middle",700))
        for y, key in ((757,"reduction"),(782,"sim_lo")):
            best = next((b for b, row in first if float(row[key]) >= 20.), None)
            caption = (str(best)+(" bit" if best == 1 else " bits") if best else
                       ("Sin cruce" if es else "None"))
            figure.append(label(x,y,caption,16,INK,"middle"))
    figure.append("</svg>")
    return "\n".join(figure)+"\n"


def section(items, subset, branch, lang, name):
    es = not lang
    h = headline(subset, branch, lang)
    lines = ["## "+h, "", f"![{h}]({name})",""]
    fixed, none = items["fixed",10], items["none",0]
    lines.append(("El MSE medio sin pistas es " if es else "Mean MSE without hints is ")+
                 num(none["mse"],lang,4)+(" y el del control fijo es " if es else " and the fixed control scores ")+
                 num(fixed["mse"],lang,4)+".")
    lines += ["",("| Bits | Campo | Dispersa | Por grupos | Bit ideal | Paquete de 16 |" if es
                    else "| Bits | Field | Sparse | Groups | Ideal bit | Packet of 16 |"),
              "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for b in range(9,0,-1):
        row = [str(b)]
        for family in ("field","sparse","group","ideal","packet"):
            if (family,b) not in items:
                row.append(("Inviable" if es else "Infeasible") if family == "field" else "—")
            else:
                row.append(num(items[family,b]["reduction"],lang,2)+" %")
        lines.append("| "+" | ".join(row)+" |")
    lines += ["","### "+("Estimaciones e incertidumbre" if es else "Estimates and uncertainty"),"",
              ("| Estrategia | b | MSE | Reducción | IC 95 % | Banda conjunta | Frente a bordes con tope b |"
               if es else "| Strategy | b | MSE | Reduction | 95% interval | Joint band | Vs edge queries capped at b |"),
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for (f,b),r in items.items():
        if f not in COLORS or f == "none":
            continue
        def ci(a,z):
            return "["+num(r[a],lang,2)+", "+num(r[z],lang,2)+"]"
        row=[NAMES[f][lang],str(b),num(r["mse"],lang,4),num(r["reduction"],lang,2),
             ci("lo","hi"),ci("sim_lo","sim_hi"),num(r["vs_matched"],lang,2)]
        lines.append("| "+" | ".join(row)+" |")
    return "\n".join(lines)


def build(source, transfer, out):
    out.mkdir(parents=True,exist_ok=True)
    cases = [(source, a, b) for a in ("photos","charts") for b in ("mean","flux")]
    if transfer:
        cases.append((transfer,"transfer","mean"))
    for lang, suffix in enumerate(("es","en")):
        sections = ["# "+("Una pista de uno a nueve bits" if not lang else "One to nine bits of detail"),
                    ("El rival fijo mide exactamente 1 638 posiciones por bordes. Las reducciones e intervalos están en "
                     "porcentaje. La banda simultánea abarca 28 candidatos dentro de cada rama y conjunto. Cada bloque "
                     "tiene cuatro píxeles RGB. Los presupuestos medios dejan sobrantes. Se incluye una rama de referencia "
                     "sin ruido en el canal adicional. La variante de Base modifica salidas ya generadas."
                     if not lang else "The fixed comparator measures 1,638 positions selected by edges exactly. Reductions "
                     "and intervals are percentages. The simultaneous band spans 28 candidates per branch and set. "
                     "Each block has four RGB pixels. Average rates leave unused bits. One extra-channel control is noiseless. "
                     "The Base branch postprocesses previously generated outputs.")]
        for folder, subset, branch in cases:
            data = values(folder,subset,branch)
            name = f"{subset}-{branch}-{suffix}.svg"
            (out/name).write_text(curve(data,subset,branch,lang),encoding="utf8",newline="\n")
            sections.append(section(data, subset, branch, lang, name))
        (out / ("TABLE-"+suffix+".md")).write_text("\n\n".join(sections)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--transfer", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    opts = parser.parse_args()
    build(opts.source, opts.transfer, opts.out)
