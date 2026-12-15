"""G33. Calificación separada de las fases de emisión y recepción."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_exam import verify_exam
from scripts.window_input import measurement, read, save, sha
from scripts.rate_run import read_rgb
from scripts.rate_summary import write_rows
from scripts.small_report import measures, sse
from scripts.seq_run import GROUPS, budget, check_send, destination, fingerprint, fixed_mask
from scripts.seq_common import ALL, POLICIES, check
from vida_forge.windows import blocks

REGISTERED = "adaptive"
DRAWS = 20000
SEED = 331921
COMPATIBLE = tuple(k for k in ALL if k not in ("edge","ctx_edge","ideal",REGISTERED))
POOLS = {"fixed_pair":("fixed_one","fixed_two"), "history":("group","sparse","packet"),
         "context_history":("ctx_group","ctx_sparse","ctx_packet"),
         "all_fixed":("fixed_one","fixed_two","plain_one","plain_two"),
         "all_fair":COMPATIBLE}


def interval(center, samples):
    a,b = np.quantile(samples,[.025,.975])
    return dict(value=float(center),lo=float(a),hi=float(b))


def reduction(a,b):
    check(np.all(b>0), "Control sin error. El cociente no está definido")
    return 100*(1-a/b)


def describe(values, groups, labels=ALL):
    """Remuestreo conjunto dentro de cada procedencia, sin separar bloques."""
    check(values.shape==(len(groups),len(labels)) and len(set(labels))==len(labels),
          "Tabla ambigua")
    rng = np.random.default_rng(SEED)
    bags = []
    for g in sorted(set(groups)):
        ids = np.flatnonzero(np.array(groups)==g)
        bags.append(rng.choice(ids,(DRAWS,len(ids))))
    idx = np.hstack(bags)
    avg = values.mean(0)
    boot = values[idx].mean(1)
    c = labels.index(REGISTERED)
    def one(ctrl, methods):
        ids = [labels.index(k) for k in methods]
        w = int(ids[np.argmin(avg[ids])])
        other = np.min(boot[:,ids],axis=1)
        diff = values[:,c]-values[:,w]
        return dict(control=ctrl,selected=labels[w],candidate_mean=float(avg[c]),
                    control_mean=float(avg[w]),wins=int((diff<0).sum()),ties=int((diff==0).sum()),
                    losses=int((diff>0).sum()),
                    mse_delta=interval(avg[c]-avg[w],boot[:,c]-other),
                    reduction_pct=interval(reduction(avg[c],avg[w]),reduction(boot[:,c],other)))
    single = {k:one(k,[k]) for k in labels if k!=REGISTERED}
    pools = {k:one(k,v) for k,v in POOLS.items()}
    # Una sola anchura para todo el conjunto a igual techo de bits.
    cols = [labels.index(k) for k in COMPATIBLE]
    observed = reduction(avg[c],avg[cols])
    samples = reduction(boot[:,c,None],boot[:,cols])
    gap = float(np.quantile(np.max(np.abs(samples-observed),axis=1),.95))
    lower = float(observed.min()-gap)
    rank = np.argmin(boot[:,cols],axis=1)
    ties = (boot[:,cols]==boot[:,cols].min(axis=1,keepdims=True)).sum(axis=1)
    simultaneous = dict(controls=list(COMPATIBLE),minimum_gain_pct=float(observed.min()),
                        half_width_pct=gap,lower_pct=lower,upper_pct=float(observed.min()+gap),
                        beats_all=bool(lower>0),resamples_with_tie=int((ties>1).sum()),
                        best_counts={k:int((rank==j).sum()) for j,k in enumerate(COMPATIBLE)})
    return dict(images=len(groups),means=dict(zip(labels,map(float,avg))),single=single,
                pools=pools,simultaneous=simultaneous)


def conditional_tables(squared, proxy, rid, k):
    """Curvas de cobertura, sin rechazar ejemplos para la cifra principal."""
    rank = np.argsort(proxy,kind="stable")
    result = []
    for fraction in (.1,.25,.5,.75,.9,1.):
        n = int(fraction*len(rank))
        chosen = rank[:n]
        result.append(dict(id=rid,method=k,selected=n,coverage=n/len(rank),
                           observed_mse=float(squared[chosen].mean()/12),
                           estimated_mse=float(proxy[chosen].mean()/12),
                           wrong_fraction=float((squared[chosen]>0).mean())))
    return result


def grade(exam, messages, dest, out, lock):
    t0 = perf_counter()
    end = destination(out,"audit.json")
    path = dest/"predictions.json"
    check(sha(path)==lock, "Huella de salida distinta")
    meta = read(path)
    check(meta["files"]==fingerprint() and meta["protocol"]=="G33"
          and sha(exam/"commitment.json")==meta["source"], "Se mezclaron experimentos")
    sent = check_send(exam/"inbox",messages,meta["receipt"])
    check(sent["source"]==meta["source"], "Origen de respuestas incorrecto")
    key = verify_exam(exam)
    ids = sorted(key["scenes"])
    groups = [key["scenes"][k]["group"] for k in ids]
    check(Counter(groups)==Counter(GROUPS), "Partición incompleta")
    rows, uncertainty, coverage = [], [], []
    values = np.zeros((len(ids),len(ALL)))
    trace = meta["trace"]
    for i,rid in enumerate(ids):
        item = key["scenes"][rid]
        y = measurement(exam/"inbox",rid)
        x = np.load(exam/"vault"/(rid+".npy"),allow_pickle=False)
        mask = fixed_mask(y,rid)
        result = {k:read_rgb(dest,meta["predictions"],rid+"/"+k+".npy") for k in ALL}
        check(np.array_equal(result["prior"],result["same_sum"]),
              "Releer el registro digital cambió la salida")
        for name,base in (("edge","mean"),("ctx_edge","prior")):
            exact = blocks(result[name])
            check(np.array_equal(exact[mask],blocks(x)[mask])
                  and np.array_equal(exact[~mask],blocks(result[base])[~mask]),
                  "El control de posiciones exactas falló")
        for j,k in enumerate(ALL):
            z = result[k]
            stat = measures(z,result["mean"],x,y)
            check(stat["violations"]==0, "Primera lectura incompatible")
            if k in ("group","sparse","packet","ideal","edge"):
                check(stat["max_increase"]<=0, "Un control con filtro empeoró")
            values[i,j] = stat["mse"]
            e = sse(z,x).ravel()
            change = e-sse(result["prior"],x).ravel()
            rows.append(dict(id=rid,group=item["group"],scene=item["name"],method=k,
                             worse_than_prior=float((change>0).mean()),
                             better_than_prior=float((change<0).mean()),**stat))
            if k not in POLICIES:
                continue
            name = rid+"/"+k+"-variance.npy"
            check(sha(dest/name)==meta["variance"][name],"Cambió la dispersión")
            proxy = np.load(dest/name,allow_pickle=False)
            data = trace[rid][k]
            check(proxy.shape==e.shape and np.all(proxy>=0) and np.isfinite(proxy).all()
                  and np.sum(proxy==0)==data["exhausted"],"Mapa incorrecto")
            wrong = (proxy==0)&(e>0)
            uncertainty.append(dict(id=rid,group=item["group"],scene=item["name"],method=k,
                                    false_certain=int(wrong.sum()),
                                    zero_error_total=int(e[proxy==0].sum()),**data))
            coverage.extend(conditional_tables(e,proxy,rid,k))
    check(len(rows)==len(meta["predictions"])==20*len(ALL)
          and len(uncertainty)==len(meta["variance"])==20*len(POLICIES), "Filas incompletas")
    write_rows(out/"scenes.csv",rows)
    write_rows(out/"uncertainty.csv",uncertainty)
    write_rows(out/"coverage.csv",coverage)
    overall = describe(values,groups)
    group_means = {g:dict(zip(ALL,map(float,values[np.array(groups)==g].mean(axis=0))))
                   for g in sorted(set(groups))}
    save(out/"summary.json",dict(protocol="G33",candidate=REGISTERED,draws=DRAWS,seed=SEED,
                                 groups=group_means,**overall))
    save(out/"costs.json",dict(sender=read(messages/"costs.json"),reader=read(dest/"costs.json"),
                               grade_s=perf_counter()-t0,bytes={k:budget(k) for k in ALL}))
    paths = ("scenes.csv","uncertainty.csv","coverage.csv","summary.json","costs.json")
    save(end,dict(protocol="G33",lock=lock,key=key["key"],rows=len(rows),
                  digests={k:sha(out/k) for k in paths}))
    print("G33",len(rows),"resultados y",len(uncertainty),"mapas · SHA-256",sha(end))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for k in ("exam","messages","predictions","out"):
        cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--lock",required=True)
    a = cli.parse_args()
    grade(a.exam,a.messages,a.predictions,a.out,a.lock)
