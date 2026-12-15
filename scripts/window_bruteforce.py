"""Control externo por enumeración, solo dominios pequeños. No lee datos de G28."""
from argparse import ArgumentParser
from itertools import product, combinations
from pathlib import Path
import numpy as np

from scripts.window_input import save
from vida_forge.windows import WindowSensor
from vida_forge.window_robust import worst_pair_twice, max_damage, minimax


def exhaustive(maximum):
    sensor=WindowSensor(maximum,1,1)
    cube=np.array(list(product(range(maximum+1),repeat=4)),dtype=np.int64)
    total=cube.sum(-1)
    squared=((cube[:,None,:]-cube[None,:,:])**2).sum(-1)
    a=np.repeat(cube,len(cube),axis=0)
    b=np.tile(cube,(len(cube),1))
    errors=0
    differences=0
    for t in range(-1,4*maximum+2):
        ids=np.flatnonzero(abs(total-t)<=1)
        # Evaluador independiente. Cada original compatible se compara con todo par.
        loss=np.full((len(cube),len(cube)),-1,dtype=np.int64)
        damage=np.full_like(loss,-10*maximum**2)
        for j in ids:
            e=squared[:,j]
            loss=np.maximum(loss,e[:,None]+e[None,:])
            damage=np.maximum(damage,e[None,:]-e[:,None])
        y=np.full(len(a),t)
        errors+=int(np.count_nonzero(worst_pair_twice(a,b,y,sensor=sensor)!=loss.ravel()))
        differences+=int(np.count_nonzero(max_damage(a,b,y,sensor=sensor)!=damage.ravel()))
    return dict(maximum=maximum,pair_reading_cases=len(a)*(4*maximum+3),
                loss_mismatches=errors,damage_mismatches=differences)


def assignments(n=200,seed=602917):
    rng=np.random.default_rng(seed)
    mismatches=0
    subsets=0
    strict=0
    sensor=WindowSensor(2,1,1)
    truth=np.array(list(product(range(3),repeat=4)))
    for i in range(n):
        a,b=rng.integers(0,3,size=(2,8,4))
        y=rng.integers(-1,10,size=8)
        k=int(rng.integers(1,8))
        scores=worst_pair_twice(a,b,y,sensor=sensor)
        mask=minimax(scores.reshape(2,4),str(i),k).ravel()
        observed=int(scores[~mask].sum())
        # Para cada bloque se enumeran los originales, directamente y sin la fórmula.
        costs=[]
        for p,q,t in zip(a,b,y):
            candidates=truth[abs(truth.sum(1)-t)<=1]
            costs.append(int((((candidates-p)**2+(candidates-q)**2).sum(1)).max()))
        totals=[sum(costs[j] for j in keep) for keep in combinations(range(8),8-k)]
        mismatches+=int(observed!=min(totals))
        strict+=int(min(totals)<max(totals))
        subsets+=len(totals)
    return dict(scenes=n,seed=seed,subsets=subsets,nonconstant=strict,mismatches=mismatches)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    report=dict(sensors=[exhaustive(m) for m in (1,2,3)],assignments=assignments())
    save(a.out,report)
    print(report)
