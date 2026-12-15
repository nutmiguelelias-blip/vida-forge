"""Segundo control artificial. Solo usa claves de calibración ajenas al examen."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np

from scripts.window_input import save
from vida_forge.window_chart import layout
from vida_forge.window_registration import find_star, symmetry


def check():
    rng=np.random.default_rng(602917)
    counts=dict(correct=0,accepted_wrong=0,rejected_rotated=0,accepted_random=0,exact_center=0)
    data=[]
    for n,seed in enumerate(range(387102,387142)):
        y,x=map(int,rng.integers(-5,6,size=2))
        target=layout(seed)[0]
        wrong_pairs=71 if n%2==0 else 73
        wrong=layout(seed,pairs=wrong_pairs)[0]
        read=find_star(np.roll(target,(y,x),axis=(0,1)))
        false_read=find_star(np.roll(wrong,(y,x),axis=(0,1)))
        fooled=target.copy()
        fooled[64:112,16:112]=target[16:64,16:112][::-1,::-1]
        centered=symmetry(target)
        rotated=symmetry(fooled)
        counts["correct"]+=int(read["ok"])
        counts["accepted_wrong"]+=int(false_read["ok"])
        counts["rejected_rotated"]+=int(not rotated["ok"])
        counts["accepted_random"]+=int(centered["ok"])
        counts["exact_center"]+=int((read["dx"],read["dy"])==(x,y))
        data.append(dict(seed=seed,dx=x,dy=y,actual_bad_pairs=wrong_pairs,
                         read_good=read["radial"]["pairs"],read_bad=false_read["radial"]["pairs"],
                         dx_found=read["dx"],dy_found=read["dy"],
                         random=centered["agreement"],copied=rotated["agreement"]))
    return dict(n=len(data),counts=counts,rows=data)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    data=check()
    save(p.parse_args().out,data)
    print(data["n"],data["counts"])
