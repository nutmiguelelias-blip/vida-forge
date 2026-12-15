"""Contraste independiente de la tabla conocida. No lee imágenes ni entrena modelos."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

import numpy as np

EXPECTED = "bc2c242255a07a0f5f38095a2c996920bc61593f50a05a6055f20e5d641db168"
SCALE = 589824


def examine(raw):
    if sha256(raw).hexdigest()!=EXPECTED:
        raise ValueError("La tabla original de evaluación no coincide")
    rows=list(csv.DictReader(StringIO(raw.decode("utf8"))))
    assert len(rows)==21 and len({r["id"] for r in rows})==21 and rows[-1]["id"]=="earthrise"
    assert all(r["id"].startswith("gb82-") for r in rows[:10])
    assert all(r["id"].startswith("extra-") for r in rows[10:20])
    labels=[r["id"] for r in rows[:-1]]
    columns={k:np.array([int(r[k]) for r in rows[:-1]],np.int64) for k in rows[0] if k!="id"}
    # Con dos fuentes, cada remuestra conserva diez fotografías de cada una.
    rng=np.random.default_rng(20261215)
    weights=np.hstack([rng.multinomial(10,np.full(10,.1),size=100000) for _ in range(2)])
    def effect(a,b):
        x,y=columns[a],columns[b]
        rel=100*(y-x)/y
        top=np.argsort(-(y-x))[:3]
        den=int(y.sum())
        gain=int((y-x).sum())
        totals=weights@(y-x)
        lows=np.quantile(100*totals/(weights@y),[.025,.975]).tolist()
        without=np.setdiff1d(np.arange(20),top)
        return dict(reduction_pct=100*gain/den,interval95=lows,
            median_pct=float(np.median(rel)),mean_pct=float(rel.mean()),
            better=int(np.sum(x<y)),at_least20=int(np.sum(5*x<=4*y)),
            worse=[labels[i] for i in np.flatnonzero(x>y)],
            top_three=[labels[i] for i in top],share_pct=100*int((y-x)[top].sum())/gain if gain else None,
            without_top_three=100*int((y-x)[without].sum())/int(y[without].sum()),
            by_collection={k:100*int((y-x)[idx].sum())/int(y[idx].sum()) for k,idx in
                           (("gb82",slice(10)),("skimage",slice(10,20)))})
    e=rows[-1]
    edge=int(e["edge"])
    wave=int(e["wave"])
    out=dict(known_only=True,illustration_excluded=True,sha256=EXPECTED,
             images=20,unit="RGB8 MSE",divisor=SCALE,
             means={k:float(v.mean()/SCALE) for k,v in columns.items()},
             vs_edge={k:effect(k,"edge") for k in columns if k!="edge"},
             wave_vs={k:effect("wave",k) for k in ("classic","ctxedge","ctxgroup","group","sign","prior")},
             earthrise_pct=100*(edge-wave)/edge,
             including_earthrise=100*(int((columns["edge"]-columns["wave"]).sum())+edge-wave)/
                (int(columns["edge"].sum())+edge))
    assert abs(out["vs_edge"]["wave"]["reduction_pct"]-31.22017269)<5e-9
    return out


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--input",required=True,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    a=cli.parse_args()
    result=examine(a.input.read_bytes())
    a.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result["vs_edge"]["wave"])
    print(result["wave_vs"]["classic"])
