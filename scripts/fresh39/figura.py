"""Figura vectorial de R39 y R40 a partir de cifras verificadas. Sin fotografías."""
from argparse import ArgumentParser
from pathlib import Path
from html import escape
import json
import math
from hashlib import sha256

BG="#F8F9F6"
INK="#142F3E"
DIM="#455E67"
TEAL="#006E62"
ORANGE="#B7471B"

def number(q,english,precision=2):
    s=f"{q:.{precision}f}"
    if float(s)==0:s=s.lstrip("-")
    return s if english else s.replace(".",",")

def render(data,en=False,exercise=False):
    def t(a,b):return b if en else a
    def pct(x):return number(x,en)+(" %" if not en else "%")
    def stat(label,key):return label,data["tests"][key]
    h=t("¿Se mantiene la reducción del 9,55 %?","Does the 9.55% reduction hold up?")
    if exercise:h="CONTROL VISUAL / MOCK DATA"
    rows=[
        (t("Todas las fotos","All photographs"),data["primary"]),
        ("Wikimedia Commons",data["panels"]["commons"]["prudent-certified"]),
        ("iNaturalist",data["panels"]["inaturalist"]["prudent-certified"]),
        stat(t("Cascada frente a G","Cascade vs. G"),"cascade-certified"),
        stat(t("T frente a la proyección","T vs. projection"),"prudent-projected")]
    lo=min([0.,9.55]+[r["ci"][0] for _,r in rows])
    hi=max([0.,9.55]+[r["ci"][1] for _,r in rows])
    span=hi-lo
    def x(a):return 326+444*(a-lo)/span
    alt=h+" "+t("Resultado principal de T frente a G","Primary result for T vs. G")+" "+pct(data["primary"]["pct"])+"."
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="595" viewBox="0 0 1080 595" role="img" aria-labelledby="title desc">',
         '<title id="title">'+escape(h)+'</title><desc id="desc">'+escape(alt)+'</desc>',
         '<rect width="1080" height="595" fill="'+BG+'"/>',
         '<g font-family="Segoe UI, Arial, sans-serif" font-size="18" fill="'+INK+'">']
    def text(cx,cy,a,size=18,color=INK,weight=400,anchor="start"):
        out.append(f'<text x="{cx:.2f}" y="{cy}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(a)}</text>')
    def line(x0,y0,x1,y1,col,w=1,dashed=False):
        style=' stroke-dasharray="6 5"' if dashed else ''
        out.append(f'<line x1="{x0:.2f}" y1="{y0}" x2="{x1:.2f}" y2="{y1}" stroke="{col}" stroke-width="{w}"{style}/>')
    text(36,39,"V.I.D.A. FORGE    /    R39 + R40",16,TEAL,700)
    text(1040,39,t("144 FOTOS    /    DOS SEMILLAS POR ESCENA","144 PHOTOS    /    TWO SEEDS PER SCENE"),15,DIM,600,"end")
    text(36,87,h,34,INK,700)
    text(36,122,t("Puntos e intervalos del 95 %. A la derecha de cero, el método reduce el error medio.",
        "Estimates and 95% intervals. Values to the right of zero mean lower average error."),20,DIM)
    text(36,175,t("T FRENTE AL FILTRO G","T VS. FILTER G"),15,TEAL,700)
    text(1040,175,t("REDUCCIÓN     [INTERVALO]","REDUCTION    [INTERVAL]"),15,DIM,700,"end")
    text(36,388,t("OTRAS COMPARACIONES","OTHER COMPARISONS"),15,TEAL,700)
    line(36,358,1040,358,"#CED9D3")
    for axis,label,col in [(0.,"0 %",DIM),(9.55,pct(9.55),ORANGE)]:
        text(x(axis),174,label,16,col,700,"middle")
        for y,z in ((187,339),(400,505)):
            line(x(axis),y,x(axis),z,col,1.6,axis>0)
    for j,(label,r) in enumerate(rows):
        cy=(215,268,321,422,477)[j]
        text(36,cy+6,label,20,INK,700 if not j else 500)
        left,right=r["ci"]
        u,v=x(left),x(right)
        if not (lo<=r["pct"]<=hi):
            raise ValueError("Estimación fuera del gráfico")
        line(301,cy,796,cy,"#CBD9D4")
        line(u,cy,v,cy,TEAL,5)
        for pos in (u,v):line(pos,cy-8,pos,cy+8,TEAL,2)
        out.append(f'<circle cx="{x(r["pct"]):.3f}" cy="{cy}" r="7.3" fill="{INK}" stroke="{BG}" stroke-width="1.8"/>')
        text(1040,cy-2,pct(r["pct"]),21,INK,700,"end")
        text(1040,cy+19,"["+number(left,en)+"  "+t("a","to")+"  "+pct(right)+"]",16,DIM,400,"end")
    line(36,524,1040,524,"#CBD9D4")
    text(36,553,t("T aplica la regla prudente. G es el filtro certificado anterior. La línea naranja indica la meta de R39.",
        "T applies the cautious rule. G is the prior certified filter. The orange line marks the R39 target."),17,INK)
    text(36,578,t("La primera fila decide el examen. Las otras cuatro ayudan a interpretar el resultado.",
        "Only the first row determines the main verdict. The other four rows help interpret the result."),16,DIM)
    out.extend(("</g>","</svg>"))
    return "\n".join(out)+"\n"

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    s=json.loads((a.source/"summary.json").read_bytes())
    checked=json.loads((a.source/"recalculation.json").read_bytes())
    if s["photos"]!=144 or s["primary"]!=checked["primary"] or not checked["external_reader"]:
        raise ValueError("La evaluación aún no está verificada")
    a.out.mkdir(parents=True,exist_ok=True)
    for lang in ("es","en"):
        doc=render(s,en=lang=="en").encode()
        path=a.out/("contraste-"+lang+".svg")
        if path.exists() and path.read_bytes()!=doc:
            raise ValueError("Figura distinta")
        if not path.exists():path.write_bytes(doc)
        print(path.name,len(doc),sha256(doc).hexdigest())
