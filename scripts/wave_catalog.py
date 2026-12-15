"""G34. Selección por identificador, sin consultar predicciones ni el error."""
from collections import Counter
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from time import sleep
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json
import re
import unicodedata

import numpy as np
from PIL import Image,ImageOps

from scripts.fetch_data import fingerprints,distance
from scripts.window_input import ROOT,read,save

WORK = Path("wave-pool")
DATA = Path("wave-input")
SOURCE = ROOT/"data"
GROUPS = ("mountains","forests","waterfalls","flowers","fruit","bridges","ships","buildings")
MORE = ("trees","lighthouses","lakes")
CAP = 2_000_000
AGENT = "VIDA-Forge/0.2 (photographic research; https://github.com/nutmiguelelias-blip/vida-forge)"


def digest(b):
    return sha256(b).hexdigest()


def order(pid):
    return digest(("VIDA-G34/"+str(pid)).encode("ascii"))


def load(url, limit):
    host = urlsplit(url).hostname
    if host not in ("commons.wikimedia.org","thumb.wikimedia.org","upload.wikimedia.org"):
        raise ValueError("Proveedor no válido")
    for attempt in range(4):
        sleep(.85)
        try:
            with urlopen(Request(url,headers={"User-Agent":AGENT}),timeout=35) as reply:
                if urlsplit(reply.geturl()).hostname not in (
                    "commons.wikimedia.org","thumb.wikimedia.org","upload.wikimedia.org"):
                    raise ValueError("Redirección no admitida")
                if int(reply.headers.get("Content-length") or 0)>limit:
                    raise ValueError("Límite de tamaño")
                raw=reply.read(limit+1)
                if len(raw)>limit:
                    raise ValueError("Límite de tamaño")
                return raw
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==3:
                raise
            wait=e.headers.get("Retry-After","")
            delay=int(wait) if wait.isdigit() else 5*(2**attempt)
            print("Pausa solicitada",e.code,delay,flush=True)
            sleep(max(delay,5))
        except (URLError,TimeoutError):
            if attempt==3:
                raise
            sleep(3*(2**attempt))


def api(path, **kw):
    if not path.exists():
        url="https://commons.wikimedia.org/w/api.php?"+urlencode(
            dict(action="query",**kw,format="json",formatversion=2))
        data=json.loads(load(url,5_000_000))
        if "query" not in data:
            raise ValueError("La respuesta API no contiene la consulta solicitada")
        save(path,data)
    return read(path)


def catalogue(topic):
    name="Category:Featured pictures of "+topic
    path=WORK/(topic+"-list.json")
    rows=api(path,list="categorymembers",cmtitle=name,cmtype="file",cmlimit=500)
    assert "continue" not in rows, "La categoría necesita una segunda página"
    ids=[r["pageid"] for r in rows["query"]["categorymembers"]
         if r["title"].lower().endswith((".jpeg",".jpg"))]
    return sorted(ids,key=lambda k:(order(k),k))


def images(topic,ids):
    for start in range(0,len(ids),25):
        part=ids[start:start+25]
        report=api(WORK/f"{topic}-{start}.json",pageids="|".join(map(str,part)),
                  prop="imageinfo|revisions",rvprop="ids",iiprop="url|extmetadata|mime|size|sha1|timestamp",
                  iiurlwidth=960,iiextmetadatafilter="Artist|Credit|LicenseShortName|LicenseUrl|UsageTerms|AttributionRequired",
                  iiextmetadatalanguage="en")
        lookup={r["pageid"]:r for r in report["query"]["pages"]}
        for pid in part:
            yield pid,lookup.get(pid,{})


class Credit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text=[]
    def handle_data(self,data):
        self.text.append(data)


def clean(text):
    c=Credit()
    c.feed(text)
    return " ".join(unescape(" ".join(c.text)).split())


def signature(data):
    pic=ImageOps.exif_transpose(Image.open(BytesIO(data),formats=["PNG","JPEG"])).convert("RGB")
    center=ImageOps.fit(pic,(256,256),Image.Resampling.LANCZOS)
    return (fingerprints(pic),fingerprints(center))


def select():
    WORK.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    if (WORK/"manifest.json").exists():
        raise FileExistsError("Esta muestra ya fue decidida")
    hashes=set()
    for p in ("manifest","museum","rate-transfer","window-photos","sequence-sources"):
        hashes.update(item["sha256"] for item in read(SOURCE/(p+".json"))["items"])
    sigs={}
    for p,home in (("manifest","data"),("museum","museum-images")):
        for i in read(SOURCE/(p+".json"))["items"]:
            raw=(Path(home)/i["path"]).read_bytes()
            assert digest(raw)==i["sha256"]
            sigs[i["id"]]=signature(raw)
    extra=Path("env/Lib/site-packages/skimage/data")
    for f in ("astronaut.png","camera.png","cell.png","coins.png","hubble_deep_field.jpg",
              "ihc.png","microaneurysms.png","moon.png","motorcycle_left.png","retina.jpg"):
        raw=(extra/f).read_bytes()
        hashes.add(digest(raw))
        sigs["extra-"+f]=signature(raw)
    assert len(sigs)==48
    records,rejected,pools=[],[],{}
    ids,sha1s=set(),set()
    authors=Counter()
    close=[]
    for label in GROUPS:
        seen=set()
        chosen=0
        for cat in (label,*MORE):
            if chosen>=10: break
            ids_order=catalogue(cat)
            pools[cat]=ids_order
            print(label,cat,len(ids_order),flush=True)
            for pid,row in images(cat,ids_order):
                def skip(reason):
                    rejected.append(dict(group=label,category=cat,page=pid,reason=reason))
                if pid in ids:
                    skip("page")
                    continue
                if not row.get("imageinfo") or not row.get("revisions"):
                    skip("metadata")
                    continue
                info=row["imageinfo"][0]
                meta=info.get("extmetadata",{})
                name=clean(meta.get("Artist",{}).get("value","")).split(" Camera location")[0]
                name=re.sub(r"\bfrom (?:Somerville|Mumbai),.*$", "", name).strip()
                if name=="Dominicus Johannes Bergsma.": name=name[:-1]
                aid=re.sub(r"[\W_]+","",unicodedata.normalize("NFC",name.casefold()))
                if not name or len(name)>150 or name.casefold() in ("anonymous","unknown","own work") or re.search(
                        r"@|https?://|\b[a-z]+[.](?:com|org|net)\b|[<>]|[\d -]{11,}",name,re.I):
                    skip("credit")
                    continue
                if aid in seen or authors[aid]>=2:
                    skip("author")
                    continue
                license_name=meta.get("LicenseShortName",{}).get("value","")
                lic=meta.get("LicenseUrl",{}).get("value","").replace("http://","https://").rstrip("/")+"/"
                if not re.fullmatch(r"https://creativecommons.org/(?:licenses/by(?:-sa)?/(?:2.0|2.5|3.0|4.0)|publicdomain/zero/1.0)/",lic):
                    skip("terms")
                    continue
                if info["sha1"] in sha1s or info["mime"]!="image/jpeg" or min(info["width"],info["height"])<512:
                    skip("format")
                    continue
                title=row["title"]
                if re.search(r"@|https?://|[<>]|\bnude\b",title,re.I):
                    skip("title")
                    continue
                url=info.get("thumburl","").split("?")[0]
                if (urlsplit(url).scheme!="https" or not urlsplit(url).path.startswith("/wikipedia/commons/")
                        or min(info.get("thumbwidth",0),info.get("thumbheight",0))<320):
                    skip("thumbnail")
                    continue
                local=DATA/f"wm-{pid}.jpg"
                try:
                    if local.exists():
                        raw=local.read_bytes()
                    else:
                        raw=load(url,CAP)
                        with Image.open(BytesIO(raw),formats=["JPEG"]) as im:
                            if im.width!=info["thumbwidth"] or im.height!=info["thumbheight"]:
                                raise ValueError("JPEG tamaño inesperado")
                            im.verify()
                        local.write_bytes(raw)
                    fp=signature(raw)
                except HTTPError as e:
                    if e.code in (429,503):
                        raise
                    skip("HTTP"+str(e.code))
                    print("Archivo no obtenido",pid,e.code,flush=True)
                    if len(rejected)>5 and all("HTTP" in r["reason"] for r in rejected[-6:]):
                        raise RuntimeError("Errores repetidos de red")
                    continue
                except (URLError,TimeoutError,ValueError,OSError) as e:
                    skip(type(e).__name__)
                    print("Archivo omitido",pid,type(e).__name__,flush=True)
                    if len(rejected)>10 and not chosen: raise
                    continue
                sha=digest(raw)
                dd=min(distance(a,b) for other in sigs.values() for a in fp for b in other)
                if sha in hashes or dd<=9:
                    skip("duplicate")
                    continue
                close.append(dd)
                rid=f"wm-{pid}"
                sigs[rid]=fp
                ids.add(pid)
                sha1s.add(info["sha1"])
                hashes.add(sha)
                seen.add(aid)
                authors[aid]+=1
                chosen+=1
                records.append(dict(id=rid,group=label,category=cat,pageid=pid,scene=rid,
                     revision=row["revisions"][0]["revid"],source="Wikimedia Commons",title=title,
                     author=name,page=f"https://commons.wikimedia.org/w/index.php?oldid={row['revisions'][0]['revid']}",
                     license=license_name,license_url=lic,uploaded=info["timestamp"],parent_sha1=info["sha1"],
                     accessed="2026-12-15",url=url,path=local.name,width=info["thumbwidth"],
                     height=info["thumbheight"],bytes=len(raw),sha256=sha))
                print(len(records),label,rid,len(raw),"distance",dd,flush=True)
                if chosen>=10:
                    break
    save(WORK/"manifest.json",dict(protocol="G34",pool=pools,items=records,excluded=rejected,
         minimum_before_reserved=min(close),max_author_count=max(authors.values()),creators=len(authors)))
    print("Total",len(records),sum(r["bytes"] for r in records),"autores",len(authors),flush=True)


if __name__=="__main__":
    select()
