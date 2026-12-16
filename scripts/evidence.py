"""Generar el visor bilingüe de evidencias a partir de las tablas públicas."""
from argparse import ArgumentParser
from base64 import b64encode
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"results"


def require(cond,msg):
    if not cond:
        raise ValueError(msg)


def rows(p):
    with p.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def num(z):
    v=float(z)
    require(math.isfinite(v),"Valor indefinido")
    return v


def comparison(labels,left,right,confidence,price,other_price,method,control,simultaneous=False):
    """Intercambiar una escena por su rótulo público sin publicar ningún RGB."""
    data=[[x,labels[x][0],labels[x][1],num(left[x]),num(right[x])] for x in labels]
    require(all(x[-1]>0 for x in data),"Control sin error")
    observed=100*(1-mean(r[3] for r in data)/mean(r[4] for r in data))
    require(abs(observed-num(confidence[0]))<1e-6,"El visor no reproduce la tabla publicada")
    return dict(method=method,control=control,cost=price,other=other_price,
                interval=[num(v) for v in confidence],sim=simultaneous,
                rows=data)


def rates(folder,subset,branch):
    expected=read(folder/"checks.json")["hashes"]
    for file in ("scenes.csv","contrasts.csv"):
        require(digest(folder/file)==expected[file],"Tabla alterada")
    # La réplica utiliza el mismo cuadro de costes que la prueba principal.
    tariff = folder if (folder/"budget.csv").is_file() else folder.parent/"rates"
    check = read(tariff/"checks.json")["hashes"]["budget.csv"]
    require(digest(tariff/"budget.csv")==check, "Presupuesto alterado")
    costs = {(r["family"],int(r["b"])):r for r in rows(tariff/"budget.csv")}
    require(len(costs)==39,"Tabla de costes incompleta")
    values=[r for r in rows(folder/"scenes.csv") if r["branch"]==branch and
            (subset=="transfer" or (r["group"]=="synthetic")== (subset=="charts"))]
    names={r["id"]:(r["scene"],r["group"]) for r in values}
    names=dict(sorted(names.items(),key=lambda e:e[1]))
    def scores(f,b):
        return {r["id"]:r["mse"] for r in values if r["family"]==f and int(r["b"])==b}
    control=scores("fixed",10)
    received=rows(folder/"contrasts.csv")
    entries={}
    for row in received:
        if (row["set"],row["branch"])!=(subset,branch):continue
        f,b=row["family"],int(row["b"])
        if f in ("fixed","matched"):continue
        simultaneous=f!="none"
        key=f+str(b)
        budget = costs[f,b]
        require(int(row["bits"])==int(budget["payload_bits"]),"Gasto inconsistente")
        extra=int(budget["bytes_extra"])
        conf=(row["reduction"],row["sim_lo"] or row["lo"],row["sim_hi"] or row["hi"])
        fixed = comparison(names,scores(f,b),control,conf,extra,
                           int(costs["fixed",10]["bytes_extra"]),f,"edge",simultaneous)
        fixed["allocation"] = {k:int(budget[k]) for k in
            ("payload_bits","reserved_bits","transmitted_reserve","alignment_bits","unused_bits")}
        if f!="none":
            alt=(row["vs_matched"],row["matched_lo"],row["matched_hi"])
            fixed["matched"] = comparison(names,scores(f,b),scores("matched",b),alt,extra,
                                          int(costs["matched",b]["bytes_extra"]),f,"matched")
        entries[key]=fixed
    require(len(entries)==29,"Barrido incompleto")
    return dict(choices=entries,initial="field9",type="rates")


def moments(folder):
    summary=read(folder/"summary.json")
    source=rows(folder/"scenes.csv")
    require(read(folder/"review.json")["ok"],"Falta la verificación de G33")
    labels={r["id"]:(r["scene"],r["group"]) for r in source}
    labels=dict(sorted(labels.items(),key=lambda e:e[1]))
    def scores(k):
        return {v["id"]:v["mse"] for v in source if v["method"]==k}
    entries={}
    for key in ("fixed_two","fixed_one","plain_adaptive","random","group","ctx_group","edge","paid","same_sum"):
        info=summary["single"][key]["reduction_pct"]
        cost={"edge":18633,"paid":2030}.get(key,2048)
        entries[key]=comparison(labels,scores("adaptive"),scores(key),[info[x] for x in ("value","lo","hi")],
                                2048,cost,"adaptive",key)
    return dict(choices=entries,initial="fixed_two",type="pair")


def new_sample(wave,digital,direct=False):
    a=read(wave/"summary.json")["main"]
    b=read(digital/"summary.json")["assessment"]
    require(read(wave/"review.json")["ok"] and read(digital/"review.json")["ok"],
            "Pendiente verificación de los dos estudios")
    names={r["id"]:(r["id"],r["group"]) for r in rows(digital/"photos.csv") if r["used"]=="True"}
    require(len(names)==a["n"]==b["n"],"Se mezclaron dos selecciones")
    source=rows(digital/"scenes.csv")+rows(wave/"scenes.csv")
    prices=read(wave/"costs.json")["prices"]
    def scores(k):
        return {v["id"]:v["mse"] for v in source if v["method"]==k}
    def bytes_for(k):
        return prices[k]["extra_bytes"] if k in prices else 2048
    entries={}
    if direct:
        pairs=[("full",k) for k in ("edge","ctx_edge","wave","classic","oracle","ctx_group","one",
                                       "gray","initial","raster","sort","jpeg","webp")]
    else:
        pairs=[(k,"edge") for k in ("wave","classic","v999","v995","v99","v98","v95","v50","v0",
                "count2048","count1024","count512","count128","count64","paid_wave","paid_equal_light","oracle")]
        pairs.extend(("wave",k) for k in ("classic","ctx_edge","ctx_group","pair","sign"))
    for k,q in pairs:
        values=b["contrasts"][q] if direct else a["vs_edge"][k] if q=="edge" else a["wave_vs"][q]
        info=values["pct"]
        entries[k+"."+q]=comparison(names,scores(k),scores(q),[info[x] for x in ("value","lo","hi")],
                                    bytes_for(k),bytes_for(q),k,q)
    links = {r["id"]:r["page"] for r in read(ROOT/"data/wave-commons.json")["items"]
             if r["id"] in names}
    sensitivity = {}
    if wave.resolve()==(REPORT/"wave").resolve():
        require(set(links)==set(names),"Faltan créditos del lote final")
        sensitivity=read(wave/"sensitivity/replication.json")["results"]
    require(all(url.startswith("https://commons.wikimedia.org/") for url in links.values()),
            "Enlace de origen inesperado")
    return dict(choices=entries,initial=next(iter(entries)),type="pair",links=links,sensitivity=sensitivity)


def collect():
    folder=REPORT/"windows"
    return dict(main=rates(folder/"rates","photos","mean"),
                guided=rates(folder/"rates","photos","flux"),
                charts=rates(folder/"rates","charts","mean"),
                repeat=rates(folder/"transfer","transfer","mean"),
                sequence=moments(REPORT/"sequence"),
                wave=new_sample(REPORT/"wave",REPORT/"digital"),
                digital=new_sample(REPORT/"wave",REPORT/"digital",True))


def render(data,out,development=False):
    base=ROOT/"web"
    body=(base/"evidence.template.html").read_text(encoding="utf8")
    js=(base/"evidence.js").read_text(encoding="utf8")
    styles=(base/"evidence.css").read_text(encoding="utf8")
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    program="const EXPERIMENTS="+payload.replace("<","\\u003c")+"\n"+js
    key=b64encode(sha256(program.encode()).digest()).decode()
    html=body.replace("##HASH##",key).replace("##STYLE##",styles).replace("##DATA##",program)
    if development:
        require(not out.resolve().is_relative_to(ROOT),"Mantén las simulaciones fuera del repositorio")
        html=html.replace("<body>",'<body><h2>CONTROL SINTÉTICO · SIN DATOS REALES</h2>')
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(html,encoding="utf8",newline="\n")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"web/evidencia.html")
    render(collect(),parser.parse_args().out)
