"""Prueba G33C. El receptor corrige el redondeo después de cerrar las salidas G33."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.seq_common import context_id, sources, check
from scripts.seq_run import build_bank, check_send, destination, fingerprint, GROUPS
from scripts.rate_run import read_rgb
from scripts.window_input import ROOT, read, save, sha, measurement, queue
from scripts.rate_summary import write_rows
from vida_forge.sequence import Planner, hypotheses
from vida_forge.sequence_wire import Dialogue
from vida_forge.sequence_rounding import repair, records
from vida_forge.windows import blocks

FILES = ("scripts/seq_repair.py", "vida_forge/sequence_rounding.py",
         "results/sequence/rounding/prediction.md")


def frozen():
    return {**fingerprint(), **{k:sha(ROOT/k) for k in FILES}}


def scalar_check(channel, y, primary, revised, report):
    """Segundo lector. Usa direcciones explícitas y bucles Python por corte."""
    rows, bit = records(channel)
    spatial = ((1,-1,1,-1),(1,1,-1,-1),(1,-1,-1,1),(3,-1,-1,-1))
    color = ((1,1,1),(1,-1,0),(1,0,-1),(0,1,-1))
    def audit(rgb):
        bank = rgb.reshape(128,2,128,2,3).transpose(0,2,4,1,3).reshape(-1,3,4)
        check(np.all(np.abs(bank.astype(int).sum(-1)-y.reshape(-1,3))<=1),
              "Suma no verificada")
        values = bank.tolist()
        wrong = []
        for (i,axis,t),b in zip(rows.tolist(),bit.tolist(),strict=True):
            a,c = divmod(axis,4)
            v = sum(values[i][k][j]*spatial[a][j]*color[c][k]
                    for k in range(3) for j in range(4))
            if (v>=t)!=b:
                wrong.append(i)
        return bank,wrong
    x,bad = audit(primary)
    z,now = audit(revised)
    different = set(np.flatnonzero((x!=z).any((1,2))).tolist())
    check(len(bad)==report["after_round"] and not now and set(bad)==different,
          "Revisión escalar en desacuerdo")
    return len(rows)


def predict(y, school, *, data=None, oracle=None):
    p,raw = school.condition(y)
    d = hypotheses(raw,True)
    plan = Planner(y,p,d,need_two=False)
    wire = Dialogue(context_id(y),data=data,oracle=oracle)
    (rgb,_,_),_ = plan.adaptive(wire)
    _, log = wire.finish()
    fixed, metrics = repair(rgb,y,p,d,wire)
    metrics["checked_independently"] = scalar_check(wire,y,rgb,fixed,metrics)
    return rgb,fixed,metrics,log


def error_pair(x,r,z):
    er = ((blocks(x).astype(np.int64)-blocks(r))**2).sum(axis=(2,3))
    ez = ((blocks(x).astype(np.int64)-blocks(z))**2).sum(axis=(2,3))
    change = (blocks(r)!=blocks(z)).any(axis=(2,3))
    return dict(start_mse=float(er.mean()/12),final_mse=float(ez.mean()/12),
                better=int((ez<er).sum()),worse=int((ez>er).sum()),
                unchanged_loss_but_modified=int(((ez==er)&change).sum()),
                delta_sse=int((ez-er).sum()))


def validate(training,out):
    from scripts.seq_sensor import sender
    school = build_bank(training)
    old = read(ROOT/"results/sequence/validation.json")["rows"]
    results = {}
    for name,x,y in sources(training,False):
        r,z,info,h = predict(y,school,oracle=sender(x,y))
        d = error_pair(x,r,z)
        check(old[name]["adaptive"]["inconsistent"]==info["after_round"]
              and d["start_mse"]==old[name]["adaptive"]["mse"], "Se alteró el control anterior")
        results[name] = dict(**info,**d,questions_sha=h)
        print(name,info["after_round"],info["corrected"],d["delta_sse"],flush=True)
    save(out,dict(protocol="G33C-known",exam=False,scenes=results))


def freeze(inbox, messages, prior, training, out, lock):
    stop = destination(out,"lock.json")
    check(sha(prior/"predictions.json")==lock, "La base de G33 cambió")
    primary = read(prior/"predictions.json")
    meta = check_send(inbox,messages,primary["receipt"])
    check(primary["protocol"]=="G33" and primary["files"]==fingerprint()
          and primary["source"]==meta["source"], "Otra base")
    stamp = frozen()
    t0 = perf_counter()
    school = build_bank(training)
    files, details = {}, {}
    for j,rid in enumerate(queue(inbox)):
        y = measurement(inbox,rid)
        data = (messages/rid/"adaptive.bin").read_bytes()
        r,z,stats,log = predict(y,school,data=data)
        original = read_rgb(prior,primary["predictions"],rid+"/adaptive.npy")
        check(np.array_equal(r,original) and meta["scenes"][rid]["requests"]["adaptive"]==log
              and primary["trace"][rid]["adaptive"]["inconsistent"]==stats["after_round"],
              "Se alteró el método registrado")
        np.save(out/(rid+".npy"),z,allow_pickle=False)
        files[rid+".npy"] = sha(out/(rid+".npy"))
        details[rid] = stats
        print(j+1,"/ 20 · guardado sin calificar",flush=True)
    check(stamp==frozen() and sha(prior/"predictions.json")==lock, "Cambiaron los archivos")
    save(out/"time.json",dict(seconds=perf_counter()-t0))
    save(stop,dict(protocol="G33C",original=lock,files=stamp,predictions=files,verification=details))
    print("SHA-256",sha(stop),flush=True)


def score(exam, prior, revised, out, lock):
    from scripts.window_exam import verify_exam
    from scripts.seq_score import interval, DRAWS, SEED
    end = destination(out,"summary.json")
    check(sha(revised/"lock.json")==lock,"Cierre distinto")
    closing = read(revised/"lock.json")
    check(closing["files"]==frozen() and closing["protocol"]=="G33C"
          and sha(prior/"predictions.json")==closing["original"],"Cambio de protocolo")
    primary = read(prior/"predictions.json")
    check(sha(exam/"commitment.json")==primary["source"], "Examen distinto")
    key = verify_exam(exam)
    rows = []
    for rid,item in sorted(key["scenes"].items()):
        r = read_rgb(prior,primary["predictions"],rid+"/adaptive.npy")
        z = read_rgb(revised,closing["predictions"],rid+".npy")
        ref = np.load(exam/"vault"/(rid+".npy"),allow_pickle=False)
        row = dict(id=rid,scene=item["name"],group=item["group"],**closing["verification"][rid],
                   **error_pair(ref,r,z))
        check(row["better"]+row["worse"]+row["unchanged_loss_but_modified"]==row["changed"],
              "Recuento de cambios inválido")
        rows.append(row)
    group = [r["group"] for r in rows]
    check(Counter(group)==Counter(GROUPS),"Muestra incompleta")
    rng = np.random.default_rng(SEED)
    ids = []
    for g in sorted(GROUPS):
        members = np.flatnonzero(np.array(group)==g)
        ids.append(rng.choice(members,(DRAWS,len(members))))
    sel = np.hstack(ids)
    a,b = np.array([[r[k] for r in rows] for k in ("start_mse","final_mse")])
    relative = interval(100*(1-b.mean()/a.mean()),100*(1-b[sel].mean(1)/a[sel].mean(1)))
    absolute = interval(float((b-a).mean()),(b-a)[sel].mean(1))
    summed = {k:sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k],int)
              and k!="max_abs_step"}
    write_rows(out/"scenes.csv",rows)
    save(end,dict(protocol="G33C",lock=lock,scenes=sha(out/"scenes.csv"),n=len(rows),
                  max_step=max(r["max_abs_step"] for r in rows),counts=summed,
                  start_mse=float(a.mean()),end_mse=float(b.mean()),
                  wins=int((b<a).sum()),ties=int((b==a).sum()),losses=int((b>a).sum()),
                  delta_mse=absolute,reduction_pct=relative,seconds=read(revised/"time.json")["seconds"]))
    print("SHA-256",sha(end))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="stage",required=True)
    for stage,fields in {"validate":("training","out"),
                         "freeze":("inbox","messages","prior","training","out"),
                         "score":("exam","prior","revised","out")}.items():
        c = sub.add_parser(stage)
        for k in fields:
            c.add_argument("--"+k,type=Path,required=True)
        if stage!="validate":
            c.add_argument("--lock",required=True)
    a = vars(cli.parse_args())
    mode = a.pop("stage")
    {"validate":validate,"freeze":freeze,"score":score}[mode](**a)
