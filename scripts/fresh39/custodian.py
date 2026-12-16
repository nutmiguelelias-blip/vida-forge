"""R39. Selección determinista por metadatos y custodia local de las referencias.

El código no importa ni ejecuta el corrector, la evaluación o el modelo generativo.
El único resumen que produce antes de cerrar es administrativo.
"""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from time import sleep, monotonic
import argparse
import calendar
import json
import os
import re
import secrets
import unicodedata

import numpy as np
from PIL import Image, ImageOps
import requests

from scripts.fetch_data import fingerprints
from scripts.wave_catalog import clean
from scripts.window_input import ROOT
from vida_forge.window_policy import pack
from vida_forge.windows import blocks

PREFIX="VIDA/R39/2026"
GROUPS=("Aves","Mammalia","Reptilia","Insecta","Plantae","Fungi")
MONTHS=range(4,10)
THRESHOLD=9
BAN_DATES={"2026-05-06","2026-06-13"}
PER_MONTH=12
WAPI="https://commons.wikimedia.org/w/api.php"
IAPI="https://api.inaturalist.org/v1/observations"
WIMG={"thumb.wikimedia.org","upload.wikimedia.org"}
IIMG={"inaturalist-open-data.s3.amazonaws.com","static.inaturalist.org","static.inaturalist.org.s3.amazonaws.com"}
SESSION=requests.Session()
SESSION.headers.update({"User-Agent":"VIDA-Forge/0.4.0 (measurement replication; https://github.com/nutmiguelelias-blip/vida-forge)"})
LAST={}
CAP=5_000_000


def demand(z,why):
    if not z:
        raise ValueError(why)


def H(b):
    return sha256(b).hexdigest()


def ranking(domain,x):
    return H((PREFIX+"/"+domain+"/"+str(x)).encode("utf8"))


def ordered(items,domain):
    return sorted(items,key=lambda v:(ranking(domain,v),v))


def write_once(path,body):
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists():
        demand(path.read_bytes()==body,"Contenido distinto de la primera escritura")
        return
    stage=path.with_suffix(path.suffix+".part")
    stage.write_bytes(body)
    stage.replace(path)


def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()


def load(path):
    return json.loads(path.read_bytes())


def norm(raw):
    s=unicodedata.normalize("NFKD",unescape(str(raw))).casefold()
    s=re.sub(r"^(?:user:|usuario:|photograph by |photo by )","",s.strip())
    return "".join(x for x in s if x.isalnum())


def days(month):
    return [f"2026-{month:02d}-{d:02d}" for d in range(1,calendar.monthrange(2026,month)[1]+1)
            if f"2026-{month:02d}-{d:02d}" not in BAN_DATES]


def get(url, params=None, limit=CAP):
    host=urlsplit(url).hostname
    demand(urlsplit(url).scheme=="https" and host in WIMG|IIMG|{"commons.wikimedia.org","api.inaturalist.org"},"Origen no previsto")
    for turn in range(6):
        sleep(max(0, LAST.get(host,0.)+1.25-monotonic()))
        LAST[host]=monotonic()
        try:
            with SESSION.get(url,params=params,timeout=(15,45),stream=True) as h:
                demand(urlsplit(h.url).hostname in {host}|WIMG|IIMG, "Redirección fuera de origen")
                if h.status_code in (429,500,502,503,504):
                    delay=h.headers.get("Retry-After","")
                    if turn>=5:raise RuntimeError("Fuente temporalmente fuera de servicio")
                    sleep(max(4*2**turn,int(delay) if delay.isdigit() else 0))
                    continue
                if h.status_code in (403,404,410,400,451) and params is None:
                    return None
                h.raise_for_status()
                if int(h.headers.get("content-length") or 0)>limit:return None
                raw=bytearray()
                for block in h.iter_content(65536):
                    raw.extend(block)
                    if len(raw)>limit:return None
                return bytes(raw)
        except requests.RequestException:
            if turn==5:raise RuntimeError("No fue posible completar una lectura remota") from None
            sleep(3*2**turn)
    raise RuntimeError("Respuesta faltante")


def wikidata(**kwargs):
    params=dict(action="query",format="json",formatversion=2,**kwargs)
    raw=get(WAPI,params=params,limit=12_000_000)
    demand(raw is not None,"Respuesta de metadatos excesiva")
    obj=json.loads(raw)
    demand("query" in obj, "Falta el catálogo de Commons")
    return obj


def source_ok(title):
    # Solo filtros literales previos. No ver fotos para elegirlas.
    return (0<len(title)<215 and
      not re.search(r"@|https?://|[<>]|\b(?:naked|nude|nudes|nakedness|nudity|nudist|erotic|porn|desnud\w*|sexual|genital\w*|nackt\w*|glamour|topless|bikini|bodypaint\w*|selfie|portrait|baby|child\w*|retrato|teen\w*|boys?|girls?|students?|niños?|niñas?|funeral|military|firearm\w*|AI|midjourney|generated|screenshot|collage|mosaic|panorama|montage|render\w*|composite|illustration|scan\w*|painting|drawing|postcard|artificial intelligence|map of)\b",
                    title.replace("_"," "),re.I))


def safe_credit(author):
    return (len(norm(author))>=3 and len(author)<=140 and
            norm(author) not in ("unknown","anonymous","ownwork","desconocido","copyright","publicdomain")
            and not re.search(r"@|https?://|\b[a-z]+[.](?:com|org|net)\b|[<>]|(?:\d[- ]*){11}",author,re.I))


def wc_entry(row,day):
    info=(row.get("imageinfo") or [{}])[0]
    m=info.get("extmetadata",{})
    rev=(row.get("revisions") or [{}])[0].get("revid")
    if not rev or not info:return
    title=row.get("title","")
    if not source_ok(title):return
    lookup={str(r.get("name","")).lower():str(r.get("value","")) for r in info.get("metadata",[])}
    when=lookup.get("datetimeoriginal","")[:10].replace(":","-")
    model=lookup.get("model","").strip()
    if when!=day or not model or model.lower() in ("unknown","none"):return
    if info.get("timestamp","")[:10]<day[:7]+"-01":return
    credit=clean(m.get("Artist",{}).get("value","")).split(" Camera location")[0].strip()
    if not safe_credit(credit):return
    lic=m.get("LicenseUrl",{}).get("value","").replace("http://","https://").rstrip("/")+"/"
    if not re.fullmatch(r"https://creativecommons.org/(?:licenses/by(?:-sa)?/(?:2.0|2.5|3.0|4.0)|publicdomain/zero/1.0)/",lic):return
    url=info.get("thumburl","").split("?")[0]
    if urlsplit(url).hostname not in WIMG or urlsplit(url).scheme!="https":return
    if info.get("mime")!="image/jpeg" or min(info.get("width",0),info.get("height",0))<512:return
    if min(info.get("thumbwidth",0),info.get("thumbheight",0))<320:return
    pageid=int(row["pageid"])
    return dict(source="commons",id="wc-"+str(pageid),date=day,pageid=pageid,
                title=title,author=credit,revision=rev,created="EXIF DateTimeOriginal",
                license=clean(m.get("LicenseShortName",{}).get("value","")),terms=lic,
                page="https://commons.wikimedia.org/w/index.php?oldid="+str(rev),
                uploaded=info.get("timestamp","")[:10],resolution=[info["width"],info["height"]],
                camera=clean(model)[:90] if not re.search(r"@|[<>]|\d{10,}",model) else "model recorded",
                original_sha1=info["sha1"],url=url)


def nat_entry(row,day,group):
    if row.get("observed_on")!=day or row.get("quality_grade")!="research":return
    name=row.get("taxon",{}).get("iconic_taxon_name")
    if name!=group or not row.get("user",{}).get("id"):return
    authors=row["user"]
    taxon=row["taxon"]
    if not taxon.get("id") or not taxon.get("name"):return
    if not source_ok(taxon["name"]):return
    rawname=authors.get("login") or ""
    if not safe_credit(rawname):return
    for pic in row.get("photos",[]):
        dims=pic.get("original_dimensions") or {}
        if (str(pic.get("license_code","")).lower()!="cc0" or pic.get("hidden") or
                min(dims.get("width",0),dims.get("height",0))<512):continue
        pid=pic.get("id")
        if not pid:continue
        original=pic.get("url","").split("?")[0]
        if urlsplit(original).hostname not in IIMG or urlsplit(original).scheme!="https":continue
        if not re.fullmatch(r"/photos/"+str(pid)+r"/square[.]jpe?g",urlsplit(original).path,re.I):continue
        url=original.replace("/square.","/large.")
        return dict(source="inaturalist",id="in-"+str(pid),date=day,
                author=rawname,person="inat-"+str(authors["id"]),
                observation=int(row["id"]),taxon=int(taxon["id"]),title=taxon["name"],
                observation_page="https://www.inaturalist.org/observations/"+str(row["id"]),
                page="https://www.inaturalist.org/photos/"+str(pid),
                license="CC0",terms="https://creativecommons.org/publicdomain/zero/1.0/",
                uploaded=str(row.get("created_at",""))[:10],created="observed_on",
                resolution=[dims["width"],dims["height"]],url=url)


def candidates(cache,source,day,group):
    loc=cache/f"{source}-{day}-{group}.json"
    if loc.exists():return load(loc)["items"]
    stats={}
    pool=[]
    if source=="commons":
        obj=wikidata(list="categorymembers",cmtitle="Category:Photographs taken on "+day,cmtype="file",cmlimit=500)
        ids=[row["pageid"] for row in obj["query"]["categorymembers"]
             if row["title"].lower().endswith((".jpeg",".jpg"))]
        ids=ordered(ids,"wc-files/"+day)[:25]
        stats=dict(first=ids,truncated="continue" in obj)
        if ids:
            doc=wikidata(pageids="|".join(map(str,ids)),prop="imageinfo|revisions",rvprop="ids",
                iiprop="size|url|timestamp|metadata|extmetadata|mime|sha1",iiurlwidth=960,
                iiextmetadatalanguage="en",iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl")
            lookup={row["pageid"]:row for row in doc["query"]["pages"]}
            for pid in ids:
                entry=wc_entry(lookup.get(pid,{}),day)
                if entry:pool.append(entry)
    else:
        query=dict(photo_license="cc0",quality_grade="research",d1=day,d2=day,per_page=100,
                   iconic_taxa=group,photos="true",order_by="id",order="asc")
        data=json.loads(get(IAPI,params=query,limit=15_000_000))
        stats={"max":data["total_results"],"sampled":len(data["results"])}
        for record in sorted(data["results"],key=lambda q:ranking("inat-obs/"+day,q["id"])):
            entry=nat_entry(record,day,group)
            if entry:pool.append(entry)
    # Se descartan de memoria campos innecesarios como ubicaciones o contactos.
    write_once(loc,encoded(dict(items=pool,statistics=stats)))
    return pool

def readings(raw,with_crop=True):
    with Image.open(BytesIO(raw)) as pic:
        rgb=ImageOps.exif_transpose(pic).convert("RGB")
    crop=ImageOps.fit(rgb,(256,256),Image.Resampling.LANCZOS)
    sig=np.concatenate([fingerprints(t) for im in (rgb,crop)
                        for t in (im,im.transpose(Image.Transpose.ROTATE_90),
                                  im.transpose(Image.Transpose.ROTATE_180),
                                  im.transpose(Image.Transpose.ROTATE_270))]).astype(np.uint8)
    # 63 bits por huella, cuatro orientaciones y su espejo.
    values=np.packbits(np.pad(sig,((0,0),(0,1))),axis=1,bitorder="little")
    return np.ascontiguousarray(values).view("<u8").reshape(-1), np.asarray(crop).copy(),rgb.size


def distances(fp,matrix):
    if len(matrix)==0:return np.empty(0,dtype=int)
    return np.bitwise_count(np.bitwise_xor(np.asarray(matrix)[:,:,None],fp[None,None,:])).min(axis=(1,2))


def previous(lab):
    paths=[]
    for name,folder in (("manifest","data"),("museum","museum-images"),("window-photos","window-photos"),
                        ("rate-transfer","transfer-input"),("sequence-sources","sequence-input"),
                        ("wave-commons","wave-input")):
        for item in load(ROOT/f"data/{name}.json")["items"]:
            paths.append((lab/folder/item["path"],item["sha256"]))
    for item in load(ROOT/"data/wave-known.json")["items"]:
        paths.append((lab/"env/Lib/site-packages/skimage/data"/item["file"],item["sha256"]))
    demand(len(paths)==184,"Número de fuentes antiguas distinto")
    seen=set()
    matrix=[]
    for f,digest in paths:
        raw=f.read_bytes()
        demand(H(raw)==digest,"Fuente histórica alterada")
        sig,img,_=readings(raw)
        matrix.append(sig)
        seen.update([digest,H(img.tobytes())])
    known=load(ROOT/"data/wave-commons.json")
    credited=[t["author"] for t in known["items"]]
    banned={p for pool in known["pool"].values() for p in pool}
    banned.update(r["pageid"] for r in known["items"])
    parents={r["parent_sha1"] for r in known["items"]}
    return np.stack(matrix), seen, {norm(c) for c in credited},banned,parents


def xor_bytes(a,b):
    demand(len(a)==len(b),"Máscara de otra longitud")
    return (np.frombuffer(a,np.uint8)^np.frombuffer(b,np.uint8)).tobytes()


def stash(folder,keys,rid,raw):
    # Dos archivos complementarios. Las claves se quedan en la rama de custodia.
    a=folder/(rid+".bin")
    b=keys/(rid+".pad")
    if a.is_file() and b.is_file():
        demand(H(raw)==H(xor_bytes(a.read_bytes(),b.read_bytes())),"Reserva cambiada")
        return
    if b.is_file():
        mask=b.read_bytes()
    else:
        mask=secrets.token_bytes(len(raw))
        write_once(b,mask)
    write_once(a,xor_bytes(raw,mask))


def derive(secret,label):
    return H(secret+b"/"+label.encode("ascii"))


def observe(secret,name,x):
    rid=derive(secret,"opaque/"+name)[:24]
    rng=np.random.default_rng(int(derive(secret,"noise/"+name),16))
    total=blocks(x).sum(axis=-1,dtype=np.int64)
    y=total+rng.integers(-1,2,total.shape)
    buf=pack(y+1,10)
    demand(len(buf)==61_440,"Coste distinto")
    return rid,buf


def slots(month):
    # Una foto por día de Commons cuando haya suficientes días con crédito nuevo.
    for i in range(12):
        yield ("commons",month,"m"+str(month).zfill(2),i)
    for group in GROUPS:
        for i in range(2):yield ("inaturalist",month,group,i)


def process(root,lab):
    demand(not root.resolve().is_relative_to(ROOT),"Guarda el examen fuera de Git")
    base=root/"registro"
    cache=root/"catalogo"
    keys=root/"custodia"
    vault=root/"reserva"
    inbox=root/"entrada"
    demand(not (root/"fijado.json").exists(),"El panel ya está cerrado")
    state=root/"fuente.json"
    code=H(Path(__file__).read_bytes())
    write_once(state,encoded(dict(program=code,numpy=np.__version__,revision="R39")))
    path=keys/"llave.dat"
    if not path.exists(): write_once(path,secrets.token_bytes(32))
    secret=path.read_bytes()
    old,existed,authors,banned,parents=previous(lab)
    modern,accepted,days_used,people,taxa=[],[],set(),set(),set()
    rej=Counter()
    first_min=64
    second_min=64
    rejected=base/"omitidos"
    rejected.mkdir(parents=True,exist_ok=True)
    def restore(t):
        data=xor_bytes((vault/(t["rid"]+".bin")).read_bytes(),(keys/(t["rid"]+".pad")).read_bytes())
        demand(H(data)==t["sha256"],"Archivo incorrecto")
        return data

    def inspect(row,raw):
        if not raw: return "http_limit"
        if H(raw) in existed: return "identical"
        try:
            if not raw.startswith(b"\xff\xd8"):return "jpeg"
            sig,x,size=readings(raw)
        except (OSError,ValueError,Image.DecompressionBombError):
            return "unreadable"
        if min(size)<320 or max(size)>8000:return "dim"
        if H(x.tobytes()) in existed:return "crop"
        prior=distances(sig,old)
        inside=distances(sig,modern)
        if int(prior.min())<=THRESHOLD:return "distant_prior"
        if len(inside) and int(inside.min())<=THRESHOLD:return "distant_panel"
        return sig,x,size,int(prior.min()),int(inside.min()) if len(inside) else 64

    def pick(source,month,group,i):
        series=ordered(days(month),"dates/"+group+"/"+str(month)+"/"+str(i))
        for day in sorted(series,key=lambda d:(source,group,d) in days_used):
            for row in candidates(cache,source,day,group):
                if (row.get("pageid") in banned or row.get("original_sha1") in parents or
                    norm(row["author"]) in authors or row.get("person") in people or
                    row.get("taxon") in taxa):
                    rej["source_author_taxon"]+=1
                    continue
                flag=rejected/(row["id"]+".json")
                if flag.is_file():
                    rej[load(flag)["reason"]]+=1
                    continue
                raw=get(row["url"])
                status=inspect(row,raw)
                if isinstance(status,str):
                    write_once(flag,encoded(dict(reason=status,content_hash=H(raw or b""))))
                    rej[status]+=1
                    continue
                return row,raw,status
        raise RuntimeError("No se alcanza una cuota con el catálogo prefijado. No abrir el examen.")

    for month in MONTHS:
        for source,month,group,i in slots(month):
            slot=base/f"lote-{len(accepted):03d}.json"
            if slot.exists():
                record=load(slot)
                row=record["meta"]
                demand(group==record["group"] and source==row["source"] and month==record["month"],"Otra cohorte")
                raw=restore(record)
                status=inspect(row,raw)
                demand(not isinstance(status,str),"Fallo al reanudar la selección")
            else:
                row,raw,status=pick(source,month,group,i)
            sig,x,size,d1,d2=status
            first_min=min(first_min,d1)
            second_min=min(second_min,d2)
            rid,buf=observe(secret,row["id"],x)
            stash(vault,keys,rid,raw)
            write_once(inbox/(rid+".sum"),buf)
            accessed=record["accessed"] if slot.exists() else datetime.now(timezone.utc).date().isoformat()
            describe=dict(meta=row,rid=rid,group=group,month=month,sha256=H(raw),size=size,
                          bytes=len(raw),crop_hash=H(x.tobytes()),measurement=H(buf),
                          previous=d1,within=d2,accessed=accessed)
            write_once(slot,encoded(describe))
            demand(norm(row["author"]) not in authors,"Crédito duplicado")
            if row.get("person"):
                demand(row["person"] not in people and row["taxon"] not in taxa,"Taxón o cuenta repetidos")
                people.add(row["person"])
                taxa.add(row["taxon"])
            if row.get("original_sha1"):
                demand(row["original_sha1"] not in parents and row["pageid"] not in banned,"Origen repetido")
                parents.add(row["original_sha1"])
                banned.add(row["pageid"])
            days_used.add((source,group,row["date"]))
            authors.add(norm(row["author"]))
            existed.update((H(raw),H(x.tobytes())))
            modern.append(sig)
            accepted.append(describe)
            print("Cupo cerrado",len(accepted),"/ 144",source,flush=True)

    idx={t["rid"]:t["measurement"] for t in accepted}
    demand(len(idx)==144 and len(taxa)==72 and len(people)==72,"Muestra incompleta")
    demand(Counter(r["group"] for r in accepted)=={g:12 for g in
        [*GROUPS,*("m"+str(m).zfill(2) for m in MONTHS)]},"Estratos distintos")
    check_part=encoded(dict(items=accepted))
    write_once(inbox/"index.json",encoded(idx))
    write_once(base/"seleccion.json",check_part)
    skips=Counter(load(p)["reason"] for p in rejected.glob("*.json"))
    summary=dict(n=len(idx),authors=len({norm(t["meta"]["author"]) for t in accepted}),
                 by_group=dict(Counter(t["group"] for t in accepted)),prior=len(old),
                 prior_pairs=len(old)*len(idx),within_pairs=len(idx)*(len(idx)-1)//2,
                 minimum_prior=first_min,minimum_within=second_min,threshold=THRESHOLD,
                 rejected_downloads=skips,raw_bytes=sum(t["bytes"] for t in accepted),
                 inbox_sha256=H(encoded(idx)),private_manifest=H(check_part),key_sha256=H(secret),
                 program=code,license=dict(Counter(t["meta"]["license"] for t in accepted)),
                 per_image_bytes=61440)
    demand(first_min>9 and second_min>9,"Coincidencia cercana")
    demand(H(Path(__file__).read_bytes())==code,"Cambió el código de selección")
    write_once(root/"fijado.json",encoded(summary))
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",required=True,type=Path)
    cli.add_argument("--lab",required=True,type=Path)
    a=cli.parse_args()
    process(a.root,a.lab)
