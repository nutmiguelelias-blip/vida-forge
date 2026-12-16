"""Recatalogar y comprobar las fuentes después del cierre y la calificación.

Solo se divulgan metadatos públicos necesarios para atribución y reproducción.
La semilla del ruido corresponde a la lectura de la foto, no abre la reserva.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import re
import numpy as np

from inputs_a import ROOT, unique, encoded, check, H, read, sha
from custodian import (WIMG,IIMG,derive,distances,get,norm,previous,
                       readings,source_ok,safe_credit,xor_bytes)
from vida_forge.window_policy import pack


def verify_counts(rows):
    check(len(rows)==144 and len({v["id"] for v in rows})==144,"Falta una escena")
    check(len({norm(v["author"]) for v in rows})==144,"Créditos duplicados")
    check(len({v["sha256"] for v in rows})==144 and len({v["rgb"] for v in rows})==144,
          "Material idéntico")
    check(set(Counter((v["source"],v["date"][:7]) for v in rows).values())=={12},
          "Cuotas por mes incorrectas")
    check(set(Counter(v["group"] for v in rows).values())=={12},"Cuotas de grupo")
    check(set(Counter((v["group"],v["date"][:7]) for v in rows
                      if v["source"]=="inaturalist").values())=={2},"Cuotas por taxón y mes")
    for item in rows:
        u=urlsplit(item["url"])
        check(u.scheme=="https" and u.hostname in WIMG|IIMG,"URL inválida")
        check(safe_credit(item["author"]) and source_ok(item["title"]),"Revisar crédito o título")
        check(re.fullmatch(r"2026-0[4-9]-[0-3]\d",item["date"]),"Fecha no admisible")
        if item["source"]=="commons":
            check(u.hostname in WIMG and "EXIF" in item["created"],"Falta evidencia EXIF")
            check(re.fullmatch(r"https://creativecommons.org/licenses/by(?:-sa)?/(?:3.0|4.0)/",
                  item["terms"]) or item["terms"]=="https://creativecommons.org/publicdomain/zero/1.0/",
                  "Términos de Commons distintos")
        else:
            check(item["source"]=="inaturalist" and u.hostname in IIMG and item["license"]=="CC0"
                  and item["terms"]=="https://creativecommons.org/publicdomain/zero/1.0/",
                  "Licencia de fotografía de iNaturalist distinta")


def verify_measurement(item,raw):
    check(H(raw)==item["sha256"] and len(raw)==item["bytes"],"Cambió el archivo de trabajo")
    sig,x,size=readings(raw)
    check(H(x.tobytes())==item["rgb"] and list(size)==item["size"],"Cambió el recorte")
    # Comprobación adicional de sumas por disposición directa, sin usar el lector del generador.
    total=(x[0::2,0::2].astype(np.int64)+x[1::2,0::2]+x[0::2,1::2]+x[1::2,1::2])
    rng=np.random.default_rng(int(item["noise_hex"],16))
    y=total+rng.integers(-1,2,total.shape)
    data=pack(y+1,10)
    check(H(data)==item["reading"],"No se repite la lectura comprometida")
    return sig,data


def publish(a):
    # Impedir el uso prematuro del catálogo: ya deben existir el juicio y el recálculo.
    summary=read(a.results/"summary.json")
    audit=read(a.scores/"audit.json")
    check(not audit["fixture"] and audit["rows"]==3456 and
          read(a.results/"other.json")["agreement"] is True,"Falta segunda comprobación")
    check(summary["photos"]==144 and summary["tally"]["metrics"]==sha(a.scores/"metrics.csv"),
          "Falta el cierre estadístico")
    study=read(a.exam/"fijado.json")
    selection=a.exam/"registro/seleccion.json"
    key=(a.exam/"custodia/llave.dat").read_bytes()
    check(H(key)==study["key_sha256"] and sha(selection)==study["private_manifest"],"Registro alterado")
    old,prior_hashes,prior_people,prior_pages,prior_parents=previous(a.lab)
    earlier=[]
    items=[]
    all_dist=[]
    outside=[]
    for row in read(selection)["items"]:
        s=row["meta"]
        label=row["rid"]
        check(derive(key,"opaque/"+s["id"])[:24]==label,"Identificador no reproducible")
        check(s.get("pageid") not in prior_pages and s.get("original_sha1") not in prior_parents and
              norm(s["author"]) not in prior_people,"Criterio de exclusión histórica")
        check(row["sha256"] not in prior_hashes,"Fuente ya utilizada")
        record={k:v for k,v in s.items() if k not in ("id","person")}
        record.update(id=label,source_id=s["id"],group=row["group"],
                      noise_hex=derive(key,"noise/"+s["id"]),accessed=row["accessed"],
                      sha256=row["sha256"],bytes=row["bytes"],size=row["size"],
                      rgb=row["crop_hash"],reading=row["measurement"])
        raw=xor_bytes((a.exam/"reserva"/(label+".bin")).read_bytes(),
                      (a.exam/"custodia"/(label+".pad")).read_bytes())
        sig,measurement=verify_measurement(record,raw)
        check(measurement==(a.exam/"entrada"/(label+".sum")).read_bytes(),"Bytes de entrada distintos")
        ext=distances(sig,old)
        inside=distances(sig,earlier)
        outside.extend(ext.tolist())
        for i,d in enumerate(inside):
            items[i]["nearest_panel"]=min(int(d),items[i]["nearest_panel"])
        all_dist.extend(inside.tolist())
        record.update(nearest_prior=int(ext.min()),nearest_panel=int(inside.min()) if len(inside) else 64)
        earlier.append(sig)
        items.append(record)
    verify_counts(items)
    check(len(outside)==26496 and len(all_dist)==10296 and min(outside)==study["minimum_prior"]
          and min(all_dist)==study["minimum_within"],"No se reproduce la búsqueda de cercanía")
    check(H(encoded({v["id"]:v["reading"] for v in items}))==study["inbox_sha256"],"Buzón distinto")
    manifest=dict(protocol="R39",known_after_scoring=True,entries=sorted(items,key=lambda r:r["id"]),
                  input_sha256=study["inbox_sha256"],threshold=9,
                  prior_distances=dict(Counter(outside)),within_distances=dict(Counter(all_dist)))
    unique(a.out/"sources.json",encoded(manifest))
    print("Metadatos de reproducción",len(items),sha(a.out/"sources.json"))
    print("Fuentes al umbral ampliado 12",sum(min(r["nearest_panel"],r["nearest_prior"])<=12 for r in items))


def replay(a):
    catalog=read(a.manifest)
    rows=catalog["entries"]
    verify_counts(rows)
    index={}
    for r in rows:
        p=a.out/"fuentes"/(r["id"]+".jpg")
        if p.exists():
            raw=p.read_bytes()
        else:
            check(a.download, "Activa --download para descargar por vía pública")
            raw=get(r["url"])
            check(raw is not None and H(raw)==r["sha256"],"No se recuperó la versión fijada")
            unique(p,raw)
        _,measurement=verify_measurement(r,raw)
        unique(a.out/"entrada"/(r["id"]+".sum"),measurement)
        index[r["id"]]=H(measurement)
    check(H(encoded(index))==catalog["input_sha256"],"La entrada reconstruida difiere")
    unique(a.out/"entrada/index.json",encoded(index))
    print(len(rows),"lecturas reproducidas",catalog["input_sha256"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path)
    p.add_argument("--download",action="store_true")
    for k in ("results","exam","scores","lab"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    check(not a.out.resolve().is_relative_to(ROOT),"Guarda los datos fuera del proyecto")
    if a.manifest:replay(a)
    elif all((a.results,a.exam,a.scores,a.lab)):publish(a)
    else:p.error("Indicar --manifest o los cuatro directorios del laboratorio")
