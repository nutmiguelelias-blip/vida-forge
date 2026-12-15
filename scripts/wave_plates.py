"""Láminas de lecturas nuevas de G34 y G35. Solo después de todas las calificaciones."""
from argparse import ArgumentParser
from pathlib import Path
from html import escape

import numpy as np

from scripts.window_input import ROOT,read,sha
from scripts.window_plates import png,tile,section,format_value as fmt,page,emit,read_csv,require,heat
from scripts.seq_alert import orderings
from scripts.wave_run import catalog

LABELS={"wave": "Dos rondas","full":"Código digital"}


def gallery_rows(rows):
    valid=[r for r in rows if r["used"]=="True"]
    for kind in LABELS:
        for sign,tag in ((-1,"Mayor diferencia"),(1,"Menor diferencia")):
            def priority(r):
                return sign*(float(r["edge"])-float(r[kind])),r["id"]
            z=min(valid,key=priority)
            yield z["id"],kind,tag,float(z["edge"])-float(z[kind])


class Report:
    def __init__(self,lab):
        self.lab=lab
        wave=lab/"wave-scores"
        digital=lab/"digital-scores"
        self.index={x["id"]:x for x in catalog()}
        self.truth=read(lab/"wave-exam/vault/reference.json")
        self.outputs=read(lab/"wave-output/predictions.json")
        self.extra=read(lab/"digital-predictions/outputs.json")
        self.maps=read(lab/"alert-maps/maps.json")
        result=read(digital/"summary.json")
        w=read(wave/"audit.json")
        a=read(lab/"alert-scores/summary.json")
        r=read(digital/"review.json")
        require(r["ok"] and r["digital_summary"]==sha(digital/"summary.json")
                and r["alert_summary"]==sha(lab/"alert-scores/summary.json"),"Falta la segunda verificación")
        require(sha(lab/"wave-output/predictions.json")==w["lock"]
                and sha(lab/"digital-predictions/outputs.json")==result["outputs"]
                and sha(lab/"alert-maps/maps.json")==a["lock"],"Cierres distintos")
        require(sha(digital/"photos.csv")==result["files"]["photos.csv"],"Cambió la tabla")
        self.rows=read_csv(digital/"photos.csv")
        self.chosen=list(gallery_rows(self.rows))
        require(len(self.chosen)==4,"Ejemplos incompletos")

    def image(self,rid,tag):
        if tag=="original":
            p=self.lab/"wave-exam/vault"/(rid+".npy")
            h=self.truth[rid]["x"]
        else:
            digital=tag in ("full","initial","one","jpeg","webp","sort","raster","gray")
            folder="digital-predictions" if digital else "wave-output"
            p=self.lab/folder/rid/(tag+".npy")
            h=(self.extra if digital else self.outputs)["items"][rid]["hashes"][tag]
        require(sha(p)==h,"Imagen cambiada")
        return np.load(p,allow_pickle=False)

    def highlight(self,kind):
        body=""
        for rid,method,title,gain in self.chosen:
            if kind!=method:
                continue
            ref=self.image(rid,"original")
            body+=section(title+" · "+rid,"Bordes menos propuesta en la tabla · "+fmt(gain)+" MSE")
            body+='<div class="grid">'+tile(ref,"Original","Referencia · 256 × 256")
            for k,label in (("edge","Bordes"),("classic-0","Conteo directo"),("wave-0","Dos rondas"),("full","Código digital")):
                x=self.image(rid,k)
                mse=float(np.square(x.astype(float)-ref).mean())
                body+=tile(x,label,"MSE mostrado "+fmt(mse))
            body+="</div>"
        body+=('<p class="note">Bordes consume 18 633 bytes adicionales. Cada alternativa usa 2 048 bytes. '
               'El emisor digital lee directamente la foto. Los dos contadores simulan 4 096 detecciones por consulta.</p>')
        return page("G34 + G35   /   EXTREMOS",LABELS[kind]+" frente a bordes",
             "Se ordenan las fotos por la diferencia de MSE. Las tablas promedian tres sorteos de conteo por foto. "
             "La lámina muestra el primero y calcula su propio error. El código digital es determinista.",body,
             "Cada foto cuenta una vez en el resumen. Un valor negativo significa pérdida. Créditos en la última página.")

    def crops(self):
        body=""
        for rid,method,title,gain in self.chosen:
            body+=section(rid+" · "+title,LABELS[method]+" · "+fmt(gain)+" MSE")
            body+='<div class="trim" style="justify-content:space-between">'
            for tag,label in (("original","Original"),("prior","Contexto"),("edge","Bordes"),
                              ("wave-0","Dos rondas"),("classic-0","Directo"),("full","Digital"),
                              ("one","Un umbral"),("jpeg","JPEG"),("webp","WebP")):
                piece=self.image(rid,tag)[64:192,64:192].copy()
                body+=(f'<figure><img width="128" height="128" alt="{label}" src="{png(piece)}">'
                       f'<figcaption>{label}</figcaption></figure>')
            body+="</div>"
        return page("G34 + G35   /   RECORTES AL 100 %","El mismo centro, nueve versiones",
              "Recorte central de 128 × 128 en todos los casos. Se conserva la escala de cada píxel. "
              "JPEG y WebP codifican el residuo de brillo sobre el predictor de contexto.",body,
              "Rango [64,192) en ambos ejes · Si una foto es extrema en las dos pruebas, aparece en dos filas.")

    def uncertainty(self):
        body=""
        ids=[r["id"] for r in self.rows if r["used"]=="True"]
        for rid in (ids[0],ids[-1]):
            f=self.lab/"alert-maps"/rid/"maps.npy"
            require(sha(f)==self.maps["items"][rid]["maps"],"Mapa modificado")
            choice=orderings(rid,np.load(f,allow_pickle=False))
            x,z=self.image(rid,"original"),self.image(rid,"adaptive")
            err=np.square(x.astype(int)-z).reshape(128,2,128,2,3).mean((1,3,4)).ravel()
            body+=section(rid,"Mismos colores reconstruidos · MSE completo "+fmt(err.mean()))
            body+='<div class="grid">'+tile(x,"Original","Referencia")+tile(z,"Adaptativa","Salida sin volver a editar")
            body+=tile(heat(np.sqrt(err).reshape(128,128),64),"Error observado","Raíz de MSE · 0 a 64")
            for key,label in (("spread","Menor dispersión"),("second","Segundo momento")):
                selected=choice[key][:1638]
                visible=np.zeros(16384,bool)
                visible[selected]=True
                keep=visible.reshape(128,128).repeat(2,0).repeat(2,1)[:,:,None]
                region=np.where(keep,z,np.array([16,24,54],np.uint8))
                body+=tile(region,label,"MSE aceptado "+fmt(err[selected].mean()))
            body+="</div>"
        body+=('<p class="note">Una región oculta en azul oscuro quedó fuera del cálculo de esa columna. '
               'Cada mapa conserva 1 638 de 16 384 bloques. El amarillo muestra un error de 64 niveles o más.</p>')
        return page("G33A   /   CONFIANZA","Lo que queda cuando nos abstenemos",
              "Primera y última foto admisibles en el orden del catálogo. Se ilustra el control adaptativo de G33. "
              "Las dos columnas finales muestran solo la fracción aceptada.",body,
              "La evaluación de la confianza no cambia las preguntas ni añade bits al canal.")

    def credits(self):
        names=list(dict.fromkeys([rid for rid,_,_,_ in self.chosen]+
               [r["id"] for r in self.rows if r["used"]=="True"][:1]+
               [r["id"] for r in self.rows if r["used"]=="True"][-1:]))
        body=section("Autores y enlaces al historial de cada recurso","Wikimedia Commons")
        for rid in names:
            info=self.index[rid]
            link=escape(info["page"],quote=True)
            lic=escape(info["license_url"],quote=True)
            title=escape(info["title"])
            body+=(f'<div class="fine" style="padding:10px 0;border-bottom:1px solid #d5ddea">'
                   f'<b>{rid}</b> · {escape(info["author"])} · <a href="{lic}">{escape(info["license"])}</a>'
                   f'<br><a href="{link}">{title}</a></div>')
        body+=('<p class="note">Miguel coordinó esta exploración con ayuda de modelos de IA. '
               'Se aplicaron recorte, reducción, simulación de medidas y reconstrucción digital. '
               'Los originales y las adaptaciones aquí mostradas conservan los términos indicados para cada recurso.</p>')
        return page("G34 + G35   /   PROCEDENCIA","Cómo comprobar cada imagen",
                    "Los enlaces de nombre y licencia llevan a la ficha del recurso y sus condiciones de uso. "
                    "La tabla completa de identificadores, fechas y huellas se encuentra en data/wave-commons.json.",
                    body,"Galería local · Los autores de las fotografías no avalan las conclusiones del estudio.")


def build(lab,out):
    require(not out.resolve().is_relative_to(ROOT),"La galería de imágenes se conserva fuera del repositorio")
    g=Report(lab)
    emit(out/"muestra.html",[g.highlight(k) for k in LABELS]+[g.crops(),g.uncertainty(),g.credits()])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--lab",required=True,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    a=cli.parse_args()
    build(a.lab,a.out)
