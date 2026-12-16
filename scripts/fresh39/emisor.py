"""Emisor ciego. Su único buzón contiene propuestas y sumas, nunca originales."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
from time import monotonic
import sys
import numpy as np

sys.path.insert(0, str(Path("material").resolve()))
from precinto import IN, BASE, start, verify, finish, read, sha, write, digest, jsonbytes, unpack_y
from vida_forge.windows import blocks, image
from vida_forge.window_policy import constrain, unpack
from vida_forge.window_robust import certify
from vida_forge.safe_rounding import alternatives
from vida_forge.safe_band import inside_band
from vida_forge.restore import baseline


def classic(reading):
    # Mismo estimador cúbico que E en el ensayo de control anterior.
    obs=np.clip(reading/1020,0.,1.).astype(np.float32)
    rgb=baseline(obs,dict(kind="down2",height=256,width=256),"classic")
    return np.rint(255*rgb).astype(np.uint8)


def choices(p,y):
    projected=constrain(p,y)
    certified,_,_=certify(p,projected,y)
    variants=alternatives(blocks(p),y)
    both=inside_band(blocks(p),y)
    displaced=inside_band(blocks(p),np.roll(y,1,axis=1))
    simple=classic(y)
    simple2=inside_band(blocks(simple),y)
    return dict(native=p,certified=certified,projected=projected,
                common=image(variants["common"].values),hybrid=image(variants["hybrid"].values),
                balanced=image(variants["balanced"].values),forced=image(both.forced.values),
                prudent=image(both.prudent.values),shift=image(displaced.prudent.values),
                classic=simple,classic_plus=image(simple2.prudent.values))


def fixed(z,name,data):
    entry=ZipInfo(name,date_time=(2026,12,16,0,0,0))
    entry.compress_type=ZIP_STORED
    z.writestr(entry,data)


def main():
    stamp=start("# Operación local\n\nCada identificador del índice debe dar exactamente dos juegos de once matrices RGB de ocho bits de 256 por 256. La lectura de control con cuatro cuatros y valor 18 no admite una opción entera que cumpla la suma y nunca agrave la pérdida.",
                ["emisor.py","precinto.py","vida_forge","buzon","claves.json"])
    index=read(IN/"buzon/indice.json")
    codes=read(IN/"claves.json")
    verify(len(codes)==len(set(codes.values()))==11,"Alias repetidos")
    verify(not inside_band([4]*4,18).feasible,"Control de referencia")
    report={}
    elapsed=[]
    with ZipFile(BASE/"salidas.zip","x") as z:
        for rid,record in sorted(index.items()):
            raw=(IN/"buzon"/(rid+".sum")).read_bytes()
            verify(digest(raw)==record["input"],"Medición diferente")
            y=unpack_y(raw)
            verify(np.array_equal(y,unpack(raw,(128,128,3),10)-1),"Lectores del buzón no concuerdan")
            for replica in range(2):
                label=rid+"-"+str(replica)
                blob=(IN/"buzon"/(label+".rgb")).read_bytes()
                verify(digest(blob)==record["candidates"][replica],"Propuesta alterada")
                p=np.frombuffer(blob,np.uint8).reshape(256,256,3)
                t0=monotonic()
                selected=choices(p,y)
                elapsed.append(monotonic()-t0)
                verify(set(selected)==set(codes),"Esquema de métodos")
                for method,code in sorted(codes.items(),key=lambda pair:pair[1]):
                    x=selected[method]
                    verify(x.shape==(256,256,3) and x.dtype==np.uint8,"Forma o tipo incorrectos")
                    data=x.tobytes()
                    name=label+"-"+code+".rgb"
                    fixed(z,name,data)
                    report[name]=digest(data)
    summary=dict(images=len(index),versions=len(codes),outputs=len(report),
                 inputs=sha(IN/"buzon/indice.json"),labels=sha(IN/"claves.json"),
                 container=sha(BASE/"salidas.zip"),worker=sha(IN/"emisor.py"),
                 rgb=report)
    write(BASE/"entrega.json",jsonbytes(summary))
    verify(len(report)==len(index)*22,"Faltan decisiones")
    finish(dict(data="entrega.json",outputs=len(report),images=len(index),digest=sha(BASE/"entrega.json"),
                wall_s=monotonic()-stamp,per_pair_call_s=elapsed),
           "EXACTO. Se guardaron "+str(len(report))+" matrices antes del cotejo con originales.\n\n"
           "MEDIDO. Dos decodificadores coincidieron en las señales entregadas.\n\n"
           "NO MEDIDO. No se dispuso de referencias ni del criterio estadístico de destino.")


if __name__=="__main__":main()
