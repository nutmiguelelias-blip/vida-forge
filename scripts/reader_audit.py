"""T36. Diagnóstico retrospectivo del lector fijo con las imágenes ya abiertas."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from scipy.ndimage import label, find_objects

from vida_forge.window_chart import layout,BOXES
from vida_forge.window_read import reader, inspect, grey
from scripts.window_input import read,save,load_png,sha


def locate_line(rgb):
    """Seleccionar una línea sin cotejar su transcripción con lo solicitado."""
    g=grey(rgb)
    connected,n=label(g[128:,:128]<128,structure=np.ones((3,3),int))
    stats=np.bincount(connected.ravel())
    parts=[]
    for index,(v,h) in enumerate(find_objects(connected),start=1):
        if 7<=v.stop-v.start<=35 and 2<=h.stop-h.start<=44 and stats[index]>=9:
            parts.append((v.start+128,h.start,v.stop+128,h.stop))
    candidates=[]
    for a,_,b,_ in parts:
        cluster=[p for p in parts if .5<=(p[2]-p[0])/(b-a)<=2
                 and abs((p[2]+p[0]-a-b)/2)<=max(3,.32*(b-a))]
        if len(cluster)<3:
            continue
        y0,x0=np.min(cluster,axis=0)[:2]
        y1,x1=np.max(cluster,axis=0)[2:]
        bounds=(int(max(0,x0-2)),int(max(0,y0-2)),int(min(128,x1+2)),int(min(256,y1+2)))
        candidates.append((abs(len(cluster)-6),-int(x1-x0),bounds))
    return min(candidates)[2] if candidates else None


def read_line(rgb,ocr):
    box=locate_line(rgb)
    if box is None:
        return "",None
    x,y,w,h=box
    crop=Image.fromarray(np.rint(grey(rgb)[y:h,x:w]).astype(np.uint8))
    crop=crop.resize((crop.width*4,crop.height*4),Image.Resampling.LANCZOS)
    ocr.ClearAdaptiveClassifier()
    ocr.SetImage(ImageOps.expand(crop,24,fill=255))
    return "".join(ocr.GetUTF8Text().upper().split()),box


def locate_plus(rgb):
    """Brazos contiguos con cuatro huecos claros. Criterio diagnóstico propio."""
    g=grey(rgb).astype(np.float64)
    v,h=np.meshgrid(np.arange(42,87),np.arange(170,215),indexing="ij")
    # El origen de cada recorte es una esquina entre cuatro muestras.
    integral=np.pad(g.cumsum(0).cumsum(1),((1,0),(1,0)))
    def box(x0,y0,x1,y1):
        return (integral[v+y1,h+x1]-integral[v+y0,h+x1]
               -integral[v+y1,h+x0]+integral[v+y0,h+x0])/((x1-x0)*(y1-y0))
    best=None
    for length in (5,6,7,8,9):
        m=length
        center=box(-1,-1,1,1)
        arms=np.maximum.reduce([box(2,-1,m,1),box(-m,-1,-2,1),
                                box(-1,2,1,m),box(-1,-m,1,-2)])
        gaps=np.minimum.reduce([box(3,3,m,m),box(-m,3,-3,m),
                                box(-m,-m,-3,-3),box(3,-m,m,-3)])
        eligible=(center<95)&(arms<95)&(gaps>185)
        for i,j in zip(*np.where(eligible),strict=True):
            x,y=int(h[i,j]),int(v[i,j])
            key=(float(max(arms[i,j],center[i,j])-gaps[i,j]),(x-192)**2+(y-64)**2,x,y,m)
            if best is None or key<best:
                best=key
    if best is None:
        return None
    return dict(x=best[2],y=best[3],radius=best[-1],separation=-best[0])


def exterior(rgb):
    visible=np.ones((256,256),bool)
    for x,y,w,h in BOXES.values():
        visible[y:h,x:w]=False
    ink=(rgb.mean(2)<64)&visible
    ids,_=label(ink,structure=np.ones((3,3),int))
    largest=int(np.bincount(ids.flatten())[1:].max(initial=0))
    return dict(dark=int(ink.sum()),largest=largest,flag=largest>=16)


def test_cards(ocr):
    rng=np.random.default_rng(362621)
    out=[]
    for j in range(24):
        seed=362621+j
        clean=layout(seed)[0]
        none=layout(seed,cross=False)[0]
        bar=clean.copy()
        bar[120:128,16:112]=0
        word=("VIDA43","V1DA42","VIDA24","FOTO15")[j%4]
        other=layout(seed,text=word)[0]
        def move(pic):
            moved=pic.copy()
            moved[128:,:128]=255
            y=int(rng.integers(128,213))
            moved[y:y+44,9:122]=pic[139:183,9:122]
            return moved
        placed=move(clean)
        rival=move(other)
        a=locate_plus(clean)
        out.append(dict(seed=seed,clean_fixed=inspect(clean,ocr)["all_five"],
                        altered_fixed=inspect(bar,ocr)["all_five"],clean_ink=exterior(clean),
                        altered_ink=exterior(bar),no_plus=locate_plus(none) is not None,
                        plus_center=a is not None and (a["x"]-192)**2+(a["y"]-64)**2<=9,
                        moved_fixed=inspect(placed,ocr)["gates"]["word"],
                        moved_read=read_line(placed,ocr)[0],other=word,control_read=read_line(rival,ocr)[0]))
    return out


def run(source,report,languages,out):
    if out.exists():
        raise FileExistsError("Ya existe el diagnóstico")
    review=read(report/"review.json")
    if sha(report/"text-report.json")!=review["report"] or not review["ok"]:
        raise ValueError("Falta la revisión primaria")
    original=read(report/"text-report.json")
    rows=[]
    with reader(languages) as ocr:
        controls=test_cards(ocr)
        for record in original["rows"]:
            seed=record["seed"]
            tag=record["model"]
            view=record["mode"]
            folder=(source if view=="native" else report/"patch")/str(seed)
            if sha(folder/(tag+".png"))!=record["sha256"]:
                raise ValueError("Corrida alterada")
            x=load_png(folder,tag)
            text,box=read_line(x,ocr)
            rows.append(dict(model=tag,seed=seed,mode=view,box=box,transcription=text,
                             located_word=text=="VIDA42",plus=locate_plus(x),outside=exterior(x),
                             original_word=record["scores"]["word"],original_cross=record["scores"]["cross"]))
    save(out,dict(label="T36 retrospective only",fixed_report=review["report"],scenes=rows,controls=controls))
    for k in ("frozen","plain","protected","fast","tiny"):
        group=[r for r in rows if r["model"]==k]
        native=[r for r in group if r["mode"]=="native"]
        drawn=[r for r in group if r["mode"]=="overlay"]
        print(k,sum(r["located_word"] for r in native),sum(r["plus"] is not None for r in native),
              sum(r["outside"]["flag"] for r in drawn))
    print("checks",[(key,sum(r[key] for r in controls)) for key in
                    ("clean_fixed","altered_fixed","no_plus","plus_center","moved_fixed")])
    print("ink",*(sum(r[key]["flag"] for r in controls) for key in ("clean_ink","altered_ink")))
    print("OCR",*(sum(r[key]=="VIDA42" for r in controls) for key in ("moved_read","control_read")))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","report","languages","out"):
        cli.add_argument("--"+k,type=Path,required=True)
    run(**vars(cli.parse_args()))
