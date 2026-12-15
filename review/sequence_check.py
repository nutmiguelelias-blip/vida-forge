"""Revisión de G33 sin llamar a los módulos de adquisición o calificación.

Solo se ejecuta una vez publicados los dos cierres de respuestas. Los originales
permanecen en la computadora. El informe numérico no incluye imágenes.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import math

import numpy as np

N = 16384
K = 20000
CTRL = ("mean","edge","group","sparse","packet","ideal",
        "ctx_edge","ctx_group","ctx_sparse","ctx_packet")
MODES = ("prior","same_sum","repeat","random","fixed_one","fixed_two","adaptive",
         "paid","plain_prior","plain_one","plain_two","plain_adaptive")
POLICIES = (*CTRL,*MODES)
FAIR = tuple(k for k in POLICIES if k not in ("edge","ctx_edge","ideal","adaptive"))
FAMILIES = {"fixed_pair":("fixed_one","fixed_two"),"history":("group","sparse","packet"),
            "all_fixed":("fixed_one","fixed_two","plain_one","plain_two"),
            "context_history":("ctx_group","ctx_sparse","ctx_packet"),"all_fair":FAIR}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def same(x,y):
    require(math.isclose(float(x),float(y),rel_tol=2e-10,abs_tol=2e-10),
            f"Valor distinto {x!r} / {y!r}")


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def rows(path, expected):
    with path.open(encoding="utf8",newline="") as f:
        table = list(csv.DictReader(f))
    require(len(table)==expected,"Filas inesperadas")
    d = {(x["id"],x["method"]):x for x in table}
    require(len(d)==len(table),"Repetición en la tabla")
    return d


def words(raw, size, count):
    a = np.frombuffer(raw,dtype=np.uint8)
    b = np.unpackbits(a)
    require(len(raw)==(size*count+7)//8 and not b[count*size:].any(), "Relleno o tamaño")
    start = b[:size*count].reshape(count,size)
    out = np.zeros(count,dtype=np.int64)
    for column in start.T:
        out = 2*out+column
    return out


def cube(img):
    require(img.shape==(256,256,3) and img.dtype==np.uint8, "Formato de imagen")
    return np.stack([img[i::2,j::2] for i,j in ((0,0),(0,1),(1,0),(1,1))],
                    axis=-1).astype(np.int64).reshape(N,3,4)


def check_paid(packet, scene, log, x, y):
    """Descodificador alternativo del canal de retorno y sus cortes reales."""
    code = words((packet/"return.bin").read_bytes(),34,462)//3
    ids,axis,t = code>>18,(code>>14)&15,(code&16383)-8192
    require(int(ids.max())<N,"Dirección inválida")
    z = (packet/"paid.bin").read_bytes()
    require(z==(packet/"adaptive.bin").read_bytes()[:66],"El prefijo no coincide")
    values = np.frombuffer(z,dtype=">u2").astype(int)//3
    require(values.shape==(33,) and values.max()<16384,"Recibo protegido inválido")
    bits = ((values[:,None]>>np.arange(14))&1).ravel()
    w = [[1,-1,1,-1],[1,1,-1,-1],[1,-1,-1,1],[3,-1,-1,-1]]
    c = [[1,1,1],[1,-1,0],[1,0,-1],[0,1,-1]]
    for i,a,b,bit in zip(ids,axis,t,bits,strict=True):
        h,k = divmod(a,4)
        value = sum(c[k][ch]*w[h][j]*x[i,ch,j] for ch in range(3) for j in range(4))
        require(bool(value>=b)==bool(bit), "Respuesta distinta del sensor")
    require(log["requests"]["paid"]==sha256(code.astype("<u4").tobytes()).hexdigest(),
            "Otra dirección")
    s = np.frombuffer((packet/"same_sum.bin").read_bytes(),dtype=">u2").astype(int)//3
    parity = ((s[:,None]>>np.arange(14))&1).ravel()
    require(np.array_equal(parity,y[:len(parity),0]%2),"La relectura cambió")
    return int(len(code))


def resample(source,summary):
    """Usar multiplicidades de escenas. La rutina original indexa una matriz."""
    ids = sorted(source)
    rng = np.random.default_rng(331921)
    counts = np.zeros((K,len(ids)),np.int32)
    types = [source[i][0] for i in ids]
    for group in sorted(set(types)):
        q = np.flatnonzero(np.asarray(types)==group)
        sel = rng.integers(0,len(q),size=(K,len(q)))
        for j,column in enumerate(q):
            counts[:,column] = (sel==j).sum(1)
    require((counts.sum(1)==len(ids)).all(),"Tamaño del remuestreo")
    obs = {k:np.array([source[i][1][k] for i in ids],float) for k in POLICIES}
    values = {k:v.mean() for k,v in obs.items()}
    repeats = {k:counts@v/len(ids) for k,v in obs.items()}
    a = values["adaptive"]
    b = repeats["adaptive"]
    deviations = np.zeros(K)
    minimum = float("inf")
    for k in POLICIES:
        same(values[k],summary["means"][k])
        if k not in FAIR:
            continue
        effect = 100*(values[k]-a)/values[k]
        fake = 100*(repeats[k]-b)/repeats[k]
        minimum = min(minimum,effect)
        deviations = np.maximum(deviations,abs(fake-effect))
    half = np.quantile(deviations,.95)
    same(half,summary["simultaneous"]["half_width_pct"])
    same(minimum-half,summary["simultaneous"]["lower_pct"])
    require(bool(minimum>half)==summary["simultaneous"]["beats_all"], "Conclusión de marca")
    for kind,methods in (("pools",FAMILIES),
                         ("single",{c:(c,) for c in POLICIES if c!="adaptive"})):
        require(methods.keys()==summary[kind].keys(),"Controles inesperados")
        for key,family in methods.items():
            entry = summary[kind][key]
            choice = min(family,key=values.get)
            require(entry["selected"]==choice,"Selección de control")
            ref = values[choice]
            draw = np.minimum.reduce([repeats[k] for k in family])
            for metric,actual,samples in (("mse_delta",a-ref,b-draw),
                                         ("reduction_pct",100*(ref-a)/ref,100*(draw-b)/draw)):
                same(actual,entry[metric]["value"])
                for name,level in (("lo",.025),("hi",.975)):
                    same(np.quantile(samples,level),entry[metric][name])
            diff = obs["adaptive"]-obs[choice]
            for label,score in (("wins",diff<0),("losses",diff>0),("ties",diff==0)):
                same(score.sum(),entry[label])
    return len(POLICIES)-1+len(FAMILIES)


def verify(source,exam,predictions,messages,out):
    audit = load(source/"audit.json")
    for name,h in audit["digests"].items():
        require(sha(source/name)==h,"Tabla alterada")
    require(sha(predictions/"predictions.json")==audit["lock"],"Falta el cierre previo")
    p = load(predictions/"predictions.json")
    require(sha(messages/"messages.json")==p["receipt"],"Mensajes alterados")
    rec = load(messages/"messages.json")
    require(sha(exam/"commitment.json")==rec["source"]==p["source"],"Recibo de otra prueba")
    k = load(exam/"vault/key.json")
    require(len(k["scenes"])==20 and audit["key"]==k["key"],"Semilla distinta")
    answers = rows(source/"scenes.csv",20*len(POLICIES))
    uncert = rows(source/"uncertainty.csv",20*len(MODES))
    table = load(source/"summary.json")
    elapsed = load(source/"costs.json")
    denominator = 0
    total = {}
    for rid,meta in sorted(k["scenes"].items()):
        path = exam/"vault"/(rid+".npy")
        require(sha(path)==meta["reference"],"Original alterado")
        x = cube(np.load(path,allow_pickle=False))
        y = words((exam/"inbox"/(rid+".sum")).read_bytes(),10,3*N).reshape(N,3)-1
        require((abs(x.sum(2)-y)<=1).all(),"Lectura ajena")
        packet = messages/rid
        log = rec["scenes"][rid]
        for name,h in log["messages"].items():
            require(sha(packet/(name+".bin"))==h,"Cambió el intercambio")
        denominator += check_paid(packet,rid,log,x,y)
        pos = words((packet/"edge.bin").read_bytes()[:2048],1,N).astype(bool)
        require(pos.sum()==1638,"Conteo incorrecto")
        chart = {}
        for name in POLICIES:
            field = rid+"/"+name+".npy"
            require(sha(predictions/field)==p["predictions"][field],"Se alteró la salida")
            chart[name] = cube(np.load(predictions/field,allow_pickle=False))
        require(np.array_equal(chart["same_sum"],chart["prior"]),"La relectura dio información")
        for a,c in (("edge","mean"),("ctx_edge","prior")):
            require(np.array_equal(chart[a],np.where(pos[:,None,None],x,chart[c])),"Control exacto")
        losses = {name:np.square(v-x).sum((1,2)) for name,v in chart.items()}
        m = {}
        for name,v in chart.items():
            row = answers[rid,name]
            require((row["group"],row["scene"])==(meta["group"],meta["name"]), "Grupo equivocado")
            diff = losses[name]-losses["mean"]
            require(np.all(abs(v.sum(2)-y)<=1),"Suma incompatible")
            m[name] = losses[name].sum()/(N*12)
            same(m[name],row["mse"])
            same(np.mean(abs(v-x)),row["mae"])
            same((losses[name]==0).mean(),row["exact"])
            same((diff<0).mean(),row["better"])
            same((diff>0).mean(),row["worse"])
            same((losses[name]>losses["prior"]).mean(),row["worse_than_prior"])
            same((losses[name]<losses["prior"]).mean(),row["better_than_prior"])
            base = name.removeprefix("ctx_")
            price = elapsed["bytes"][name]
            size = (0 if base in ("mean","prior","plain_prior") else
                    18633 if base=="edge" else 2030 if base=="paid" else 2048)
            actual = 0 if size==0 else (packet/(base+".bin")).stat().st_size
            if base=="paid":
                actual += (packet/"return.bin").stat().st_size
            require(actual==size==price["extra_bytes"]==price["total_bytes"]-61440,"Coste distinto")
            if name in MODES:
                field = rid+"/"+name+"-variance.npy"
                require(sha(predictions/field)==p["variance"][field],"Cambió la dispersión")
                variance = np.load(predictions/field,allow_pickle=False)
                vrow = uncert[rid,name]
                same((variance==0).sum(),vrow["exhausted"])
                same(((variance==0)&(losses[name]>0)).sum(),vrow["false_certain"])
                same(variance.mean(),vrow["proxy_sse"])
        total[rid] = meta["group"],m
    require(sorted(Counter(t[0] for t in total.values()).values())==[4]*5,"No hay cinco grupos de cuatro")
    result = dict(method="Separate RGB, return-channel and statistical checks",
                  predictions=len(answers),maps=len(uncert),paid_queries=denominator,
                  groups=5,originals=20,bootstrap=K,contrasts=resample(total,table),
                  checked=sha(source/"audit.json"),ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("source","exam","predictions","messages","out"):
        cli.add_argument("--"+field,type=Path,required=True)
    verify(**vars(cli.parse_args()))
