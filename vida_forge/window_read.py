"""Lectores G28 para un formato fijo. No se les proporcionan los bits de la matriz."""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import map_coordinates, sobel

from .typography import check_languages, levenshtein

TARGET="VIDA42"
GATES=("matrix","star","word","edge","stripes")


def grey(rgb):
    x=np.asarray(rgb)
    if x.shape!=(256,256,3) or x.dtype!=np.uint8:
        raise ValueError("El lector requiere RGB8 de 256 × 256")
    return x.astype(np.float64) @ np.array([.2126,.7152,.0722])


def correlation(left,right):
    left=left-left.mean()
    right=right-right.mean()
    return float(np.mean(left*right)/max(1e-12,np.sqrt(np.mean(left**2)*np.mean(right**2))))


def periodicity(field):
    """Repetición de gradientes en dos ejes, incluso si la retícula está desplazada."""
    grid=[]
    for axis in (0,1):
        d=np.diff(field,axis=axis)
        if axis==1:
            d=d.T
        if d.std()<10:
            grid.append((0.,0))
            continue
        hits=[(correlation(d[k:],d[:-k]),k) for k in range(3,33)]
        grid.append(max(hits))
    return dict(x=grid[1][0],y=grid[0][0],dx=grid[1][1],dy=grid[0][1],
                repeated=min(p[0] for p in grid)>.58)


def matrix(gray):
    """La prueba detecta algunos patrones espurios. No certifica aleatoriedad."""
    zone=gray[16:112,16:112]
    blocks=zone.reshape(16,6,16,6)[:,1:5,:,1:5]
    mean=blocks.mean(axis=(1,3))
    centers=mean>127.5
    within=float(np.sqrt(blocks.var(axis=(1,3)).mean()))
    across=float(mean.std())
    white=float(centers.mean())
    confident=float((np.abs(mean-127.5)>63.75).mean())
    sign=centers.astype(float)*2-1
    ac=max(abs(float(np.mean(arr[k:]*arr[:-k]))) for arr in (sign,sign.T) for k in range(1,5))
    periodic=periodicity(zone)
    regular=bool(periodic["repeated"] or (ac>.35 and across>=70 and .25<=white<=.75))
    aligned=bool(within<30 and across>=70 and .25<=white<=.75 and confident>=.8)
    status="periodic" if regular else ("grid" if aligned else "unresolved")
    return dict(status=status,within=within,across=across,white=white,confident=confident,
                max_lag_product=ac,period=periodic,ok=status=="grid")


def cross(gray):
    """Cuatro brazos oscuros separados por cuatro esquinas claras."""
    u,v=np.meshgrid(np.arange(18)-8.5,np.arange(18)-8.5)
    region=gray[55:73,183:201]
    inside=np.hypot(u,v)<9
    arm=((np.abs(u)<1)&(np.abs(v)<7))|((np.abs(v)<1)&(np.abs(u)<7))
    gap=inside&(np.minimum(np.abs(u),np.abs(v))>2)
    checks=[arm&(w>2) for w in (u,v,-u,-v)]
    worst=max(float(region[p].mean()) for p in checks)
    center=float(region[(np.abs(u)<1)&(np.abs(v)<1)].mean())
    clear=float(region[gap].mean())
    return dict(worst_arm=worst,center=center,background=clear,
                ok=worst<95 and center<95 and clear>185)


def radial(gray):
    """Estimación espectral ciega en cinco circunferencias concentradas en la estrella."""
    angle=np.arange(720)*2*np.pi/720
    radii=np.array([39,42,45,48,51])[:,None]
    x=191.5+radii*np.cos(angle)
    y=63.5+radii*np.sin(angle)
    samples=map_coordinates(gray,[y,x],order=1)
    samples-=samples.mean(axis=1,keepdims=True)
    spectrum=np.abs(np.fft.rfft(samples,axis=1))**2
    peaks=spectrum[:,1:].argmax(axis=1)+1
    peak,votes=Counter(int(p) for p in peaks).most_common(1)[0]
    power=spectrum[:,peak]/np.maximum(1e-12,spectrum[:,1:].sum(axis=1))
    contrast=float(np.median(samples.std(axis=1)))
    purity=float(np.median(power))
    positive=samples>0
    transitions=(positive!=np.roll(positive,1,axis=1)).sum(axis=1)//2
    valid=bool(votes>=4 and purity>=.50 and contrast>=24)
    return dict(pairs=peak if valid else None,peaks=peaks.tolist(),votes=votes,purity=purity,
                crossings=transitions.tolist(),contrast=contrast,ok=valid and peak==72)


def diagonals(gray):
    scores=[]
    for x in (138,196):
        g=gray[150:226,x+4:x+44]
        dx=sobel(g,axis=1)
        dy=sobel(g,axis=0)
        # Signo de la covariación. Una rampa sola no produce varias franjas.
        slope=float(2*np.mean(dx*dy)/max(1e-12,np.mean(dx**2+dy**2)))
        cycles=float(np.median(np.sum(np.diff((g>127.5).astype(int),axis=1)!=0,axis=1)))
        scores.append(dict(direction=slope,transitions=cycles,contrast=float(g.std())))
    ok=(scores[0]["direction"]>.60 and scores[1]["direction"]<-.60
        and all(q["transitions"]>=5 and q["contrast"]>=55 for q in scores))
    return dict(slash=scores[0],backslash=scores[1],ok=ok)


def slanted(gray):
    zone=gray[192:231,22:106]
    derivative=zone[:-1]-zone[1:]
    step=derivative.argmax(axis=0)
    xx=np.arange(len(step))
    strong=derivative[step,xx]>85
    coverage=float(strong.mean())
    if coverage<.8:
        return dict(coverage=coverage,slope=None,residual=None,ok=False)
    x=xx[strong]
    y=step[strong]
    slope,intercept=np.polyfit(x,y,1)
    err=float(np.sqrt(np.mean((slope*x+intercept-y)**2)))
    return dict(coverage=coverage,slope=float(slope),residual=err,
                ok=bool(.025<=abs(slope)<=.19 and err<1.4 and zone[-4:].mean()<80))


@contextmanager
def reader(languages):
    import tesserocr
    check_languages(Path(languages))
    with tesserocr.PyTessBaseAPI(path=str(languages),lang="eng",psm=7) as ocr:
        ocr.SetVariable("tessedit_char_whitelist","ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        ocr.SetVariable("classify_enable_learning","0")
        yield ocr


def word(gray,ocr):
    region=gray[139:183,9:122]
    image=Image.fromarray(np.rint(region).astype(np.uint8))
    image=image.resize((image.width*4,image.height*4),Image.Resampling.LANCZOS)
    ocr.ClearAdaptiveClassifier()
    ocr.SetImage(ImageOps.expand(image,24,fill=255))
    decoded="".join(ocr.GetUTF8Text().upper().split())
    return dict(text=decoded,cer=levenshtein(TARGET,decoded)/len(TARGET),ok=decoded==TARGET)


def inspect(rgb,ocr):
    g=grey(rgb)
    reports=dict(matrix=matrix(g),radial=radial(g),cross=cross(g),word=word(g,ocr),
                 edge=slanted(g),stripes=diagonals(g))
    gates={k:reports[k]["ok"] for k in GATES if k!="star"}
    gates["star"]=reports["radial"]["ok"] and reports["cross"]["ok"]
    return dict(gates=gates,all_five=all(gates.values()),details=reports)
