"""G34. Comparar el receptor separado con las cuatro filas conocidas de desarrollo."""
from pathlib import Path
from argparse import ArgumentParser
from hashlib import sha256
import csv

import numpy as np

from scripts.wave_run import learn, sender, reader, check, DRAWS, ROOT, blocks, SENSOR, save


def validate(data,target):
    from scripts.seq_common import sources
    bank,cal=learn(data)
    with (ROOT/"results/wave/exploratory/known.csv").open(encoding="utf8",newline="") as f:
        known={r["id"]:r for r in csv.DictReader(f)}
    findings={}
    # Las claves antiguas de la tabla no se usan en la reconstrucción.
    exact={"wave":"wave","classic":"classic","pair":"pair","sign":"sign","edge":"edge",
           "v99":"wave99","oracle":"ideal","ctx_edge":"ctxedge","mean":"mean","prior":"prior",
           "group":"group","ctx_group":"ctxgroup","extra_wave":"best","extra_direct":"direct"}
    for rid,x,y in sources(data,False):
        extra=SENSOR.auxiliary(blocks(x))+np.random.default_rng(5588).integers(-1,2,y.shape)
        files,log,_=sender(x,y,extra,rid,bank,cal)
        answers,receipt,_=reader(y,rid,files.__getitem__,bank,cal)
        from scripts.rate_transfer import fixed_mask
        edge_selection=fixed_mask(y,rid)
        check(np.array_equal(blocks(answers["edge"])[edge_selection],blocks(x)[edge_selection]),"Bordes no exactos")
        check(receipt=={k:log[k] for k in ("questions","expected")},"Falla en la copia ciega")
        match={}
        for name,original in exact.items():
            values=[answers[f"{k}-{j}"] for k,j in DRAWS if k==name]
            if not values:
                values=[answers[name]]
            sse=sum(int(((a.astype(np.int64)-x)**2).sum()) for a in values)
            scaled=sse*(3//len(values))
            check(scaled==int(known[rid][original]),(rid,name,scaled,known[rid][original]))
            match[name]=scaled
        check(all(np.max(np.abs(blocks(a).astype(np.int64).sum(-1)-y))<=1 for a in answers.values()),
              "Se violó el registro recibido")
        rows={k:sha256(answers[k].tobytes()).hexdigest() for k in answers}
        findings[rid]=dict(matched=match,packets=len(files),images=len(rows),
                           output_fingerprint=sha256("".join(rows[k] for k in sorted(rows)).encode()).hexdigest())
        print(rid,len(match),len(files),len(rows),flush=True)
    save(target,dict(protocol="G34-known",calibration=cal.digest(),scenes=findings))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--training",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    validate(args.training,args.out)
