"""Evaluación de lectores sobre controles reproducibles ajenos a las salidas de los modelos."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from scripts.window_input import save
from vida_forge.window_chart import layout
from vida_forge.window_read import reader, inspect, GATES


def test_cases():
    """Los controles positivos no se seleccionan según si el lector los reconoce."""
    for i in range(32):
        base=layout(904111+i)[0]
        rng=np.random.default_rng(6331+i)
        yield "target",i,base
        yield "noise",i,np.rint(np.clip(base+rng.normal(0,12,base.shape),0,255)).astype(np.uint8)
        yield "blur",i,gaussian_filter(base.astype(float),(.9,.9,0)).round().astype(np.uint8)
        yield "shift_2",i,np.roll(base,(2,2),axis=(0,1))
        yield "shift_5",i,np.roll(base,(5,5),axis=(0,1))
        yield "overcontrast",i,np.clip((base.astype(float)-128)*1.8+128,0,255).astype(np.uint8)
        yield "pixel_noise",i,rng.integers(0,256,base.shape,dtype=np.uint8)
        # Ejemplo adverso. La mitad de los bits se copia desde la primera mitad,
        # con un giro. La dependencia existe aunque la periodicidad sea pequeña.
        fooled=base.copy()
        tile=fooled[16:64,16:112].copy()
        fooled[64:112,16:112]=tile[::-1,::-1]
        yield "rotated_copy",i,fooled
    for j,pairs in enumerate([12,24,36,48,64,68,69,70,71,73,74,75,78,84,96]):
        yield "wrong_count",pairs,layout(99214+j,pairs=pairs)[0]
    for i,text in enumerate(("VIDA41","VIDA43","VODA42","ABC123","VIDX42","")):
        yield "wrong_word",i,layout(61348+i,text=text)[0]
    for i in range(8):
        yield "checker",i,layout(7241+i,checker=True)[0]
        yield "no_cross",i,layout(96953+i,cross=False)[0]
        yield "vertical",i,layout(9200+i,diagonal=False)[0]
        missing=layout(36241+i)[0]
        missing[192:238,14:114]=255
        yield "no_edge",i,missing
    for i,value in enumerate([0,128,255]):
        yield "flat",i,np.full((256,256,3),value,dtype=np.uint8)


def run(languages):
    groups={}
    counts=[]
    words=[]
    with reader(languages) as ocr:
        for label,k,rgb in test_cases():
            result=inspect(rgb,ocr)
            row=groups.setdefault(label,dict.fromkeys(("n",*GATES,"radial","cross","all_five"),0))
            row["n"]+=1
            row["all_five"]+=int(result["all_five"])
            for gate in GATES:
                row[gate]+=int(result["gates"][gate])
            for g in ("radial","cross"):
                row[g]+=int(result["details"][g]["ok"])
            if label=="wrong_count":
                counts.append(dict(expected=k,read=result["details"]["radial"]["pairs"]))
            if label=="wrong_word":
                words.append(result["details"]["word"])
    return dict(groups=groups,wrong_pairs=counts,wrong_text=words)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--languages",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    report=run(a.languages)
    save(a.out,report)
    print("Control N",*GATES,"radial cruz cinco")
    for name,row in report["groups"].items():
        print(name,*row.values())
