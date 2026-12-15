"""Verificar G33A y G35 sin usar los programas de medición o calificación de Forge."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

import numpy as np

STRATA=("mountains","forests","waterfalls","flowers","fruit","bridges","ships","buildings")
DIGITAL=("full","one","jpeg","webp","raster","sort","gray","initial")
COVERAGE=(1638,4096,8192,12288,14745,16384)
ORDERS=("spread","second","shift","energy","random","spread_tied","second_tied","shift_tied","energy_tied")


def require(ok,why):
    if not ok:
        raise ValueError(why)


def close(a,b):
    require(isclose(float(a),float(b),rel_tol=2e-9,abs_tol=2e-9),f"Discrepancia {a} y {b}")


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def rows(p):
    with p.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def pairs(groups,draws=100000):
    generator=np.random.default_rng(34261215)
    batches=[]
    for group in STRATA:
        idx=[j for j,s in enumerate(groups) if s==group]
        require(idx,"Falta un grupo")
        n=len(idx)
        batches.append(np.array(idx,np.int16)[generator.integers(n,size=(draws,n))])
    return np.column_stack(batches)


def paired(a,b,idx,info):
    """Las listas de rivales vuelven a competir en cada réplica."""
    rivals=np.stack(b)
    control=rivals[rivals.mean(1).argmin()]
    simulated=np.minimum.reduce([y[idx].mean(1) for y in b])
    xx=a[idx].mean(1)
    close(np.sum(a<control),info["wins"])
    close(np.sum(a>control),info["losses"])
    close(np.sum(a==control),info["ties"])
    for k,z,repeated in (("delta",a.mean()-control.mean(),xx-simulated),
                         ("pct",100*(1-a.mean()/control.mean()),100*(1-xx/simulated))):
        if k=="pct" and info[k] is None:
            require(np.any(simulated==0) or control.mean()==0,"Falta un porcentaje")
            continue
        close(z,info[k]["value"])
        close(np.percentile(repeated,2.5),info[k]["lo"])
        close(np.percentile(repeated,97.5),info[k]["hi"])
    if "margin" in info:
        deviation=np.zeros(len(xx))
        for candidate in b:
            deviation=np.maximum(deviation,abs(100*(xx/candidate[idx].mean(1)-a.mean()/candidate.mean())))
        close(np.percentile(deviation,95),info["margin"])
        close(info["pct"]["value"]-info["margin"],info["simultaneous_lo"])


def squared(x,y):
    return np.square(x.astype(np.int64)-y).reshape(128,2,128,2,3).sum((1,3,4)).ravel()


def check(source,exam,output,messages,wave,scores,alert,alerts,out):
    require(not out.exists(),"Informe ya creado")
    reference=read(exam/"vault/reference.json")
    wave_doc=read(scores/"summary.json")
    previous=read(output/"outputs.json")
    transport=read(messages/"messages.json")
    confidence=read(alert/"maps.json")
    primary=read(wave/"predictions.json")
    extra=read(source/"summary.json")
    perf=read(alerts/"summary.json")
    require(sha256((output/"outputs.json").read_bytes()).hexdigest()==extra["outputs"]
            and digest(messages/"messages.json")==previous["lock"] and
            confidence["base"]==digest(wave/"predictions.json") and
            digest(alert/"maps.json")==perf["lock"],"Respuesta modificada")
    require(digest(alerts/"scenes.csv")==perf["sha256"],"Cambió la cobertura")
    for file,h in extra["files"].items():
        require(digest(source/file)==h,"Archivo modificado")
    manifest=read(Path(__file__).resolve().parents[1]/"data/wave-commons.json")["items"]
    keep=[m for m in manifest if m["id"] not in wave_doc["crosscheck"]["near"]]
    idx=pairs([m["group"] for m in keep])
    arows={(x["id"],x["order"],int(x["accepted"])):x for x in rows(alerts/"scenes.csv")}
    drows={(x["id"],x["method"]):x for x in rows(source/"scenes.csv")}
    require(len(drows)==640 and len(arows)==54*len(keep),"Tabla incompleta")
    base={(x["id"],x["method"]):float(x["mse"]) for x in rows(scores/"scenes.csv")}
    ids=[r["id"] for r in keep]
    errors={k:np.array([base[name,k] for name in ids]) for k in wave_doc["main"]["means"]}
    net=0
    for item in manifest:
        name=item["id"]
        ref=exam/"vault"/(name+".npy")
        require(digest(ref)==reference[name]["x"],"Referencia cambiada")
        y=np.load(ref,allow_pickle=False)
        def original(k):
            path=wave/name/(k+".npy")
            require(digest(path)==primary["items"][name]["hashes"][k],"Salida base distinta")
            return np.load(path,allow_pickle=False)
        prior=squared(original("prior"),y)
        edge=squared(original("edge"),y)
        for k in DIGITAL:
            path=output/name/(k+".npy")
            require(digest(path)==previous["items"][name]["hashes"][k],"Paquete alterado")
            tape=messages/name/(k+".bin")
            require(digest(tape)==transport["items"][name]["hashes"][k]
                    and tape.stat().st_size==2048,"Tamaño o binario incorrecto")
            z=np.load(path,allow_pickle=False)
            e=squared(z,y)
            entry=drows[name,k]
            require(int(e.sum())==int(entry["sse"]), "SSE incorrecta")
            close(e.sum()/y.size,entry["mse"])
            close((e>prior).sum(),entry["worsened"])
            close((e<prior).sum(),entry["improved"])
            close((e==0).sum(),entry["exact"])
            close((edge==0).sum(),entry["edge_exact"])
            require(int(entry["active_bits"])+int(entry["padded_bits"])==14336,"Precio de carga")
            if k=="full" and name in ids:
                net+=int((e==0).sum()-(edge==0).sum())
        if name not in ids:
            continue
        path=alert/name/"maps.npy"
        require(digest(path)==confidence["items"][name]["maps"],"Mapa alterado")
        values=np.load(path,allow_pickle=False)
        require(np.allclose(values[1],values[0]+values[2],atol=1e-8,rtol=0),"Falla la identidad")
        adaptive=squared(original("adaptive"),y)
        seed=int(sha256(("alert/"+name).encode()).hexdigest()[:16],16)
        perm=np.random.default_rng(seed).permutation(16384)
        for j,k in enumerate(ORDERS):
            if k=="random":
                selected=perm
            elif j<4:
                selected=np.argsort(values[j],kind="stable")
            else:
                selected=perm[np.argsort(values[j-5][perm],kind="stable")]
            for number in COVERAGE:
                z=arows[name,k,number]
                score=adaptive[selected[:number]].sum()
                require(int(z["sse"])==score,"Diferencia en una región seleccionada")
                close(z["mse"],score/(12*number))
    require(net==extra["net_exact_blocks"],"Total de bloques perfectos")
    for k in DIGITAL:
        errors[k]=np.array([float(drows[name,k]["mse"]) for name in ids])
    g=extra["assessment"]
    for k in g["means"]:
        close(g["means"][k],errors[k].mean())
    for k,v in g["contrasts"].items():
        paired(errors["full"],[errors[k]],idx,v)
    for v in g["pools"].values():
        paired(errors["full"],[errors[k] for k in v["members"]],idx,v)
    for v in perf["contrasts"]:
        a=v["first"]
        count=v["accepted"]
        x=np.array([float(arows[name,a,count]["mse"]) for name in ids])
        y=errors["adaptive"] if v["other"]=="all" else np.array(
            [float(arows[name,v["other"],count]["mse"]) for name in ids])
        paired(x,[y],idx,v)
    record=dict(n=len(ids),reconstructions=len(drows),coverage_rows=len(arows),
                digital_contrasts=len(g["contrasts"])+len(g["pools"]),
                alert_contrasts=len(perf["contrasts"]),bootstrap=len(idx),ok=True,
                digital_summary=digest(source/"summary.json"),alert_summary=digest(alerts/"summary.json"))
    out.write_text(json.dumps(record,indent=2)+"\n",encoding="utf8",newline="\n")
    print(record)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for arg in ("source","exam","output","messages","wave","scores","alert","alerts","out"):
        cli.add_argument("--"+arg,type=Path,required=True)
    check(**vars(cli.parse_args()))
