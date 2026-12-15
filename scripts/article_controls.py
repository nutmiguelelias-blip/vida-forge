"""Diagramas de los controles algebraicos. Pueden regenerarse sin datos ni GPU."""
from itertools import product
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]/"docs/figures/article"
INK="#11243b"
GRAY="#405976"
BLUE="#2447c1"
TEAL="#006a65"
HAZE="#dce6fa"


def title(width,height,label):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
           f'<title>{label}</title><rect width="{width}" height="{height}" fill="#f2f6f9" rx="12"/>',
           '<g font-family="Segoe UI,Arial,sans-serif">']


def text(x,y,label,size=24,c=INK,w=600,a="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{w}" text-anchor="{a}">{label}</text>'


def diagram(es):
    states=[x for x in product(range(2),repeat=4) if (sum(x),sum(x[:2]),x[0]+x[2])==(2,1,1)]
    assert states==[(0,1,1,0),(1,0,0,1)]
    a=title(1040,384,"Dos originales posibles" if es else "Two possible originals")
    for x,label in zip((38,340,672), (("ORIGINAL","ORIGINAL"),("TRES LECTURAS","THREE MEASUREMENTS"),
                                    ("PREGUNTA EXTRA","EXTRA QUESTION"))):
        a.append(text(x,45,label[0 if es else 1],19,TEAL,700))
    a.append('<path d="M38 65H1002 M38 226H1002" stroke="#cbd8e2" stroke-width="2"/>')
    for row,state in enumerate(states[::-1]):
        top=84+row*157
        a.append(text(39,top+76,"AB"[row],41))
        for i,value in enumerate(state):
            x=107+64*(i%2)
            y=top+64*(i//2)
            a.append(f'<rect x="{x}" y="{y}" width="58" height="58" rx="6" fill="{HAZE if value else INK}"/>')
            a.append(text(x+29,y+39,str(value),29,INK if value else "white",650,"middle"))
        a.append(f'<path d="M258 {top+60}h46m-11 -10l11 10 -11 10 M575 {top+60}h56m-11 -10l11 10 -11 10" stroke="#96afc3" stroke-width="3" fill="none"/>')
        a.append(text(340,top+58," (2, 1, 1)",43,BLUE,730))
        a.append(text(340,top+93,"Total, fila y columna" if es else "Total, row and column",21,GRAY,480))
        a.append(text(672,top+39,"Casilla superior izquierda" if es else "Upper left pixel",23,INK,610))
        a.append(text(672,top+97,str(state[0]),48,TEAL,730))
        a.append(text(725,top+90,("encendido" if state[0] else "apagado") if es else
                       ("on" if state[0] else "off"),23,GRAY,480))
    return "\n".join(a+["</g></svg>",""])


def rounding(es):
    # Construcción algebraica de G33C, con pérdida cuadrática por testigo.
    proposals=[(1,1,1,1),(.75,.75,1.25,1.25),(0,1,1,1)]
    refs=[(0,1,1,1),(1,0,1,1),(1,1,2,1),(1,1,1,2)]
    a=title(1040,425,"Cuatro casillas y dos pistas" if es else "Four tiles, two clues")
    for i,(p,caption) in enumerate(zip(proposals,("Inicial","Con decimales","Elegimos A") if es else
                                     ("Initial","Fractional","Choose A"))):
        x=178+i*342
        a.append(text(x,46,caption,25,INK,660,"middle"))
        for j,v in enumerate(p):
            x0=x-91+94*(j%2)
            y=68+94*(j//2)
            fill={0:"#0e2147",.75:"#456797",1:"#a4beda",1.25:"#d4e5f6"}[v]
            a.append(f'<rect x="{x0}" y="{y}" width="88" height="88" fill="{fill}" rx="6"/>')
            value=str(v).replace(".","," if es else ".")
            a.append(text(x0+44,y+54,value,27,"white" if v<1 else INK,650,"middle"))
        losses=[sum((u-v)**2 for u,v in zip(p,t)) for t in refs]
        typ="Error en A, B, C y D" if es else "Loss on A, B, C and D"
        a.append(text(x,302,typ,20,GRAY,500,"middle"))
        for idx,k in enumerate(losses):
            st=str(k).replace(".","," if es else ".")
            col=TEAL if k<1 else INK if k==1 else "#a43418"
            a.append(text(x-111+74*idx,345,st,25,col,710,"middle"))
        label=(("Empate de filas" if es else "Rows tie") if i==0 else
               ("Cumple ambas pistas" if es else "Fits both clues"))
        a.append(text(x,393,label,21,TEAL if i else GRAY,600,"middle"))
    return "\n".join(a+["</g></svg>",""])


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    for lang in ("es","en"):
        for filename,fn in (("ambiguity",diagram),("rounding",rounding)):
            (OUT/f"{filename}-{lang}.svg").write_text(fn(lang=="es"),encoding="utf8",newline="\n")
