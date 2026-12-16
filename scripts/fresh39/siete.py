"""E39. Control exhaustivo de la comparación, sin imágenes del ensayo."""
from itertools import product
import json
import numpy as np

from vida_forge.windows import blocks
from vida_forge.window_policy import constrain
from vida_forge.window_robust import certify
from vida_forge.safe_band import inside_band


def control():
    initial = np.zeros((2,2,3), np.uint8)
    signal = np.full((1,1,3), 7, dtype=int)
    g = certify(initial, constrain(initial, signal), signal)[0]
    a = blocks(g)[0,0,0].astype(np.int64)
    b = inside_band([0,0,0,0],7).prudent.values.astype(np.int64)
    c = inside_band(a,7).prudent.values.astype(np.int64)
    truths = np.array([p for p in product(range(9), repeat=4) if 6<=sum(p)<=8])
    p0 = (truths**2).sum(1)
    s = ((truths-a)**2).sum(1)
    t = ((truths-b)**2).sum(1)
    if not np.array_equal(t-s, 6-2*truths[:,2:].sum(-1)):
        raise ValueError("Diferencia de pérdidas incompatible")
    pairs=[]
    for x in ([3,1,1,1],[1,3,2,2]):
        i = np.where((truths==x).all(1))[0].item()
        pairs.append(dict(truth=x,start=int(p0[i]),old=int(s[i]),new=int(t[i])))
    return dict(reading=7,old=a.tolist(),new=b.tolist(),chain=c.tolist(),
                previous_max=int((s-p0).max()),direct_max=int((t-p0).max()),
                n=len(truths),previous_wins=int((s<t).sum()),direct_wins=int((s>t).sum()),
                ties=int((s==t).sum()),examples=pairs)


if __name__=="__main__":
    print(json.dumps(control(),indent=2))
