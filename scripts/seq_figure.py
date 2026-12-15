"""Figura de las veinte fotos por comparación y de la curva de cobertura G33."""
import csv
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/figures"
REPORT=ROOT/"results/sequence"


def rows(file):
    with (REPORT/file).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def picture(en=False):
    def t(es,eng):
        return eng if en else es
    def num(x):
        s=f"{x:.2f}"
        return s if en else s.replace(".",",")
    data={}
    for row in rows("scenes.csv"):
        data.setdefault(row["scene"],{})[row["method"]]=float(row["mse"])
    coverage={}
    for row in rows("coverage.csv"):
        if row["method"]=="adaptive":
            coverage.setdefault(int(row["selected"]),[]).append(float(row["observed_mse"]))
    assert len(data)==20 and len(coverage)==6 and all(len(v)==20 for v in coverage.values())
    ink="#16233c"
    blue="#234bc4"
    red="#ac371c"
    gray="#56657c"
    doc=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="844" viewBox="0 0 1160 844" role="img">',
         '<rect x="0" y="0" width="1160" height="844" rx="16" fill="#fff"/>',
         '<g font-family="Segoe UI,Arial,sans-serif" style="font-variant-numeric:tabular-nums">']
    def label(x,y,text,size=16,c=ink,weight=400,anchor="start"):
        doc.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{text}</text>')
    def line(x,y,w,h,clr="#d4dcea",s=1):
        doc.append(f'<path d="M{x} {y} L{w} {h}" stroke="{clr}" stroke-width="{s}"/>')
    def dot(x,y,c,r=4):
        doc.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    label(34,42,"V.I.D.A.   /   FORGE     ·     G33",16,blue,700)
    label(34,84,t("Lo que cambia al elegir la siguiente pregunta","What changes when we choose the next question"),31,ink,700)
    label(34,116,t("20 imágenes del Smithsonian. Cada fila representa un original. Los dos rivales reciben los mismos bytes extra.",
                  "20 Smithsonian images. Each row represents one original. Both controls receive the same extra bytes."),17,gray)
    line(34,140,1125,140)
    label(34,177,t("Error del rival menos error adaptativo","Control error minus adaptive error"),21,ink,700)
    label(34,201,t("Una marca a la derecha del cero favorece al plan adaptativo.","Points right of zero favour the adaptive plan."),15,gray)
    for j,(key,title) in enumerate((("fixed_two",t("Fijo de dos cortes","Two-cut fixed")),("ctx_group",t("Grupos con contexto","Groups with context")))):
        left=176+j*242
        mid=left+129
        hits=sum(m[key]>m["adaptive"] for m in data.values())
        label(mid,237,title,16,ink,620,"middle")
        label(mid,262,f"{hits}/20",17,blue if hits>10 else red,680,"middle")
        for v in (-16,-8,0,8,16):
            p=mid+v*6
            line(p,279,p,731,"#788aa3" if v==0 else "#e6ebf1",1.4 if v==0 else 1)
            label(p,757,str(v).replace("-","−"),14,gray,400,"middle")
        for i,(rid,m) in enumerate(sorted(data.items())):
            y=290+i*22.5
            if j==0:
                label(34,y+5,rid.removeprefix("seq-"),15,gray)
            diff=m[key]-m["adaptive"]
            assert abs(diff)<18
            col=blue if diff>0 else red
            line(mid,y,mid+6*diff,y,col,2.6)
            dot(mid+6*diff,y,col)
    line(696,163,696,767)
    label(728,177,t("Cuando todas las opciones coinciden","When all candidates agree"),20,ink,700)
    label(728,208,t("Error medio al conservar primero los bloques","Mean error when the lowest-dispersion"),15,gray)
    label(728,229,t("con menor dispersión dentro del catálogo.","blocks are accepted first."),15,gray)
    for j,(k,v) in enumerate(sorted(coverage.items())):
        y=289+52*j
        label(783,y+5,str(round(100*k/16384))+" %",15,ink,650,"end")
        val=mean(v)
        clr=red if j==0 else blue
        line(797,y,1054,y,"#edf1f7",14)
        line(797,y,797+val*1.18,y,clr,14)
        label(1123,y+5,num(val),16,clr,650,"end")
    label(728,627,t("En las 20 fotos, el 10 % de menor dispersión","On all 20 photos, the lowest-dispersion 10%"),16,ink,600)
    label(728,652,t("tuvo más error que la imagen completa.","had more error than the complete image."),16,ink,600)
    label(728,699,t("Si queda una sola hipótesis, la dispersión","A single remaining hypothesis gives zero"),15,gray)
    label(728,722,t("es cero aunque el original sea diferente.","dispersion, even when the original differs."),15,gray)
    line(34,782,1125,782)
    label(34,817,t("Error cuadrático medio en RGB de 8 bits. Una pista de 2 048 bytes por imagen, además de las sumas de 61 440 bytes.",
                  "Mean squared error in 8-bit RGB. Each image has a 2,048-byte message in addition to 61,440 bytes of sums."),15,gray)
    return "\n".join(doc+["</g></svg>",""])


if __name__=="__main__":
    for lang in ("es","en"):
        (OUT/f"pregunta-{lang}.svg").write_text(picture(lang=="en"),encoding="utf8",newline="\n")
