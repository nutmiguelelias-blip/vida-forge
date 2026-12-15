"""G32. Ejemplos fotográficos locales, después de puntuar y verificar el barrido."""
from argparse import ArgumentParser
from pathlib import Path
from html import escape

import numpy as np

from scripts.window_plates import (page,table,section,format_value as fmt,heat,read_csv,
                                   tile,png,emit,require)
from scripts.window_input import SEEDS,ROOT,sha,read
from scripts.rate_run import read_rgb
from vida_forge.rates import budget

LABEL={("group",1):"Grupo · 1 bit medio",("field",9):"Campo · 9 bits",
       ("sparse",1):"Pistas dispersas",("packet",1):"Máscara de 16",
       ("ideal",1):"Una decisión ideal",("fixed",10):"Bordes exactos",("none",0):"Sin pistas"}
FIXED=("fixed",10)
CONTRASTS=(("group",1),("field",9))


def choose(cases,score,method):
    """Extremos del control menos la propuesta. El primer identificador rompe empates."""
    delta={k:score[k,FIXED]-score[k,method] for k in cases}
    return [(min(cases,key=lambda k:(sign*delta[k],k)),name) for sign,name in
            ((-1,"Mayor diferencia"),(1,"Menor diferencia"))]


class Gallery:
    def __init__(self,exam,base,answers,scores):
        self.exam,self.base,self.answers=exam,base,answers
        audit=read(scores/"checks.json")
        require(audit["protocol"]=="G32" and audit["source"]==sha(exam/"commitment.json")
                and audit["hashes"]["scenes.csv"]==sha(scores/"scenes.csv")
                and audit["carrier"]==sha(base/"output-lock.json")
                and audit["predictions"]==sha(answers/"predictions.json"),"Cierre incoherente")
        require(sha(exam/"vault/key.json")==read(exam/"commitment.json")["key"],"Cambiaron las claves")
        self.truth=read(exam/"vault/key.json")["scenes"]
        self.start=read(base/"output-lock.json")["outputs"]
        self.lock=read(answers/"predictions.json")["predictions"]
        self.score={}
        self.exact={}
        for row in read_csv(scores/"scenes.csv"):
            if row["branch"]!="mean" or row["group"]=="synthetic":
                continue
            key=(row["id"],(row["family"],int(row["b"])))
            self.score[key]=float(row["mse"])
            self.exact[key]=float(row["exact"])
        self.ids=sorted({k[0] for k in self.score})
        require(len(self.ids)==16 and len(self.score)==16*39,"Fotografías o alternativas ausentes")

    def name(self,rid):
        return self.truth[rid]["name"]

    def ref(self,rid):
        p=self.exam/"vault"/(rid+".npy")
        require(sha(p)==self.truth[rid]["reference"],"Referencia distinta")
        return np.load(p,allow_pickle=False)

    def fetch(self,rid,key,branch="mean"):
        family,b=key
        s=SEEDS[0]
        if family in ("fixed","none"):
            stage="edge" if family=="fixed" else "projected"
            prefix="nearest" if branch=="mean" else "protected"
            out=read_rgb(self.base,self.start,f"{rid}/{s}/{prefix}-{stage}.npy")
        else:
            seed=0 if branch=="mean" else s
            out=read_rgb(self.answers,self.lock,f"{rid}/{branch}-{seed}-{family}-{b}.npy")
        if branch=="mean":
            mse=np.square(out.astype(float)-self.ref(rid)).mean()
            require(abs(mse-self.score[rid,key])<1e-8,"La figura no corresponde al resultado")
        return out

    def examples(self):
        for policy in CONTRASTS:
            for rid,tag in choose(self.ids,self.score,policy):
                yield policy,rid,tag

    def comparison(self,policy):
        content=""
        for rid,tag in choose(self.ids,self.score,policy):
            ref,a,b=self.ref(rid),self.fetch(rid,FIXED),self.fetch(rid,policy)
            delta=self.score[rid,FIXED]-self.score[rid,policy]
            text=fmt(delta)+" MSE   /   "+fmt(100*delta/self.score[rid,FIXED])+" %"
            content+=section(tag+" · "+self.name(rid),"Bordes menos propuesta   "+text)
            def pixels(m):
                return "MSE "+fmt(self.score[rid,m])+" · "+fmt(self.exact[rid,m]*100,1)+" % exactos"
            content+='<div class="grid">'
            content+=tile(ref,"Original reservado","256 × 256 · RGB8")
            content+=tile(a,"Bordes exactos",pixels(FIXED))
            content+=tile(b,LABEL[policy],pixels(policy))
            for x,n in ((a,"Error en bordes"),(b,"Error de la propuesta")):
                avg=np.abs(x.astype(float)-ref).mean(-1)
                content+=tile(heat(avg,64),n,"Media absoluta por píxel")
            content+='</div>'
        group=policy[0]=="group"
        title="Una sola pista para un grupo" if group else "Nueve bits en cada posición"
        price=fmt(budget(*policy)["bytes_extra"],0)
        content+=('<p class="note">El azul más oscuro indica error cero. El amarillo indica 64 niveles o más. '
                  'Los porcentajes de exactitud cuentan bloques RGB de 2 × 2 idénticos, incluidos aciertos por azar.</p>')
        return page("G32   /   COMPARACIÓN POR ESCENA",title,
            f"El sensor de bordes usa 18 633 bytes adicionales y la propuesta {price}. Ambos parten de las mismas sumas. "
            "Se muestran los extremos de las 16 fotografías. Un valor negativo indica una pérdida.",content,
            "Sin generación · Escala de error común de 0 a 64 · El MSE se calcula sobre toda la imagen.")

    def crops(self):
        body=""
        modes=[("none",0),FIXED,("sparse",1),("group",1),("packet",1),("ideal",1),("field",9)]
        labels=["Original","Media","Bordes","Dispersa 1","Grupos 1","Paquete 16","Ideal 1","Campo 9","Base + pista"]
        for policy,rid,tag in self.examples():
            body+=section(self.name(rid)+" · "+tag,LABEL[policy]+"    /    "+fmt(
                          self.score[rid,FIXED]-self.score[rid,policy])+" MSE")
            imgs=[self.ref(rid)]+[self.fetch(rid,k) for k in modes]+[self.fetch(rid,policy,"flux")]
            body+='<div class="trim" style="justify-content:space-between">'
            for name,arr in zip(labels,imgs,strict=True):
                cut=arr[64:192,64:192]
                body+=(f'<figure><img width="128" height="128" src="{png(cut)}" alt="{escape(name)}">'
                       f'<figcaption>{escape(name)}</figcaption></figure>')
            body+='</div>'
        return page("G32   /   RECORTES AL 100 %","La misma región en nueve versiones",
            "Centro de 128 × 128 píxeles en todas las filas. La última columna usa la primera semilla de FLUX Base protegida "
            "y la pista indicada en esa fila. Las demás propuestas parten de la media. La columna ideal cambia el canal.",
            body,f"Coordenadas [64,192) · Semilla nominal {SEEDS[0]} · Se admiten fotos repetidas cuando coinciden los extremos.")

    def tabulate(self):
        data=[]
        for policy,rid,_ in self.examples():
            fixed=self.score[rid,FIXED]
            for f,name in (("field","Campo"),("sparse","Dispersa"),("group","Grupos")):
                row=[self.name(rid),name]+[fmt(100*(1-self.score[rid,(f,k)]/fixed),1)
                        if (rid,(f,k)) in self.score else "—" for k in range(1,10)]
                data.append(row)
        header=["Escena","Canal"]+[str(j)+" b" for j in range(1,10)]
        content=section("Reducción del MSE frente a bordes · %","Mismas posiciones de las láminas 1 y 2")
        content+=table(header,data,(2,5,6,9))
        content+=section("Controles a un bit medio","Error cuadrático medio, menor es mejor")
        metrics=[FIXED,("group",1),("sparse",1),("packet",1),("ideal",1)]
        content+=table(["Escena","Bordes","Grupos","Dispersa","Paquete","Sin ruido"],
                 [[self.name(rid)]+[fmt(self.score[rid,k]) for k in metrics] for _,rid,_ in self.examples()],small=True)
        return page("G32   /   DETALLE POR FOTO","¿Cuántas pistas necesita cada ejemplo?",
            "Cada celda superior es un cambio porcentual. Un número por debajo de cero significa que la pista produjo más error. "
            "El guion indica que no cabe un campo protegido con el ruido de una unidad.",content,
            "Los extremos ilustran variación. Consulta la tabla completa para conocer la media en las 16 fotos.")

def main(exam,recon,answers,scores,out):
    require(not out.resolve().is_relative_to(ROOT),"Solo en la galería local")
    case=Gallery(exam,recon,answers,scores)
    emit(out/"pistas.html",[case.comparison(k) for k in CONTRASTS]+[case.crops(),case.tabulate()])
    print("Cuatro láminas locales y cuatro extremos de fotografía")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for field in ("exam","recon","answers","scores","out"):
        p.add_argument("--"+field,type=Path,required=True)
    main(**vars(p.parse_args()))
