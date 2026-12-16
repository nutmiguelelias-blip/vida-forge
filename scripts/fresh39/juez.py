"""Calificador con alias de método. No importa el generador ni el corrector."""
import csv
import math
import sys
from pathlib import Path
from zipfile import ZipFile
from time import monotonic
import numpy as np
from skimage.metrics import structural_similarity

sys.path.insert(0, str(Path("material").resolve()))
from precinto import BASE, IN, start, verify, finish, digest, sha, read, unpack_y

SIDE=256
N=SIDE*SIDE*3


def quadrants(a):
    return a.reshape(128,2,128,2,3).sum(axis=(1,3),dtype=np.int64)


def rgb(data):
    verify(len(data)==N,"Tamaño del RGB")
    return np.frombuffer(data,dtype=np.uint8).reshape(SIDE,SIDE,3)


def measure(a, original, y, first_error, start_squares, proposal):
    delta=np.abs(a.astype(np.int32)-original)
    squares=delta*delta
    absolute=int(delta.sum(dtype=np.int64))
    sse=int(squares.sum(dtype=np.int64))
    loss=quadrants(squares)
    diff=loss-start_squares
    same=quadrants((a!=proposal).astype(np.int32))==0
    wrong=np.abs(quadrants(a)-y)>1
    ok_full=(loss==0)
    # Los denominadores se conservan aunque la discrepancia de medida quede sin resolver.
    return dict(sse=sse,absolute=absolute,
          mse=sse/N,mae=absolute/N,
          psnr=10*math.log10(255**2*N/sse) if sse else "",
          ssim=float(structural_similarity(original,a,data_range=255,channel_axis=-1,
                     gaussian_weights=False,win_size=7,use_sample_covariance=True)),
          unchanged=int(same.sum()),incompatible=int(wrong.sum()),
          worse=int((diff>0).sum()),better=int((diff<0).sum()),tie=int((diff==0).sum()),
          harm_sse=int(diff[diff>0].sum()),repaired_sse=int(-diff[diff<0].sum()),
          pixel_harm=int((delta>first_error).sum()),pixel_improved=int((delta<first_error).sum()),
          exact_groups=int(ok_full.sum()),exact_rgb_blocks=int(ok_full.all(-1).sum()),
          exact_pixels=int((delta==0).all(-1).sum()))


def main():
    stamp=start("# Recuento de pérdidas\n\nEn cada fila, las cuentas de mejora, empate y daño deben cubrir exactamente 49 152 grupos. La suma del empeoramiento menos la mejora debe coincidir con la diferencia de pérdidas enteras. Un dibujo idéntico debe entregar cero unidades de pérdida.",
                ["juez.py","precinto.py","originales","salidas.zip","entrega.json"])
    registry=read(IN/"entrega.json")
    full=IN/"originales"
    exam=read(full/"relacion.json")
    pool=IN/"salidas.zip"
    verify(registry["container"]==sha(pool),"Sello de salida cambiado")
    verify(registry["images"]==len(exam) and registry["versions"]==11,"Número de casos")
    controls=np.zeros((256,256,3),dtype=np.uint8)
    values=quadrants(controls)
    dummy=measure(controls,controls,values,controls,values,controls)
    verify(dummy["sse"]==0 and dummy["tie"]==49152 and dummy["ssim"]==1.,"Control de identidad")
    table=[]
    with ZipFile(pool) as z:
        verify(len(z.namelist())==len(set(z.namelist()))==len(registry["rgb"]),"Control de alias")
        verify(set(z.namelist())==set(registry["rgb"]),"Registro inválido")
        names=sorted({f.rsplit('-',1)[1].split('.')[0] for f in z.namelist()})
        verify(len(names)==11,"Conjunto de alias incompleto")
        for rid,rec in sorted(exam.items()):
            raw=(full/(rid+".rgb")).read_bytes()
            verify(digest(raw)==rec["original"],"Respuesta distinta")
            x=rgb(raw)
            block=(full/(rid+".sum")).read_bytes()
            verify(digest(block)==rec["input"],"Sumas distintas")
            y=unpack_y(block)
            verify(np.max(abs(quadrants(x)-y))<=1,"Original fuera de modelo")
            for replica in range(2):
                label=rid+"-"+str(replica)
                first=(full/(label+".rgb")).read_bytes()
                verify(digest(first)==rec["candidates"][replica],"Propuesta inicial incorrecta")
                p=rgb(first)
                delta=np.abs(p.astype(np.int32)-x)
                starting=quadrants(delta*delta)
                for code in names:
                    f=label+"-"+code+".rgb"
                    b=z.read(f)
                    verify(digest(b)==registry["rgb"][f],"Huella de variante distinta")
                    v=measure(rgb(b),x,y,delta,starting,p)
                    verify(v["worse"]+v["better"]+v["tie"]==49152,"Cobertura incompleta")
                    verify(v["sse"]-int(starting.sum())==v["harm_sse"]-v["repaired_sse"],"Pérdida incongruente")
                    table.append(dict(id=rid,replica=replica,code=code,**v))
    dest=BASE/"tabla.csv"
    with dest.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    finish(dict(images=len(exam),rows=len(table),variants=len(names),elapsed=monotonic()-stamp,
                inputs=sha(IN/"entrega.json"),table=sha(dest),role="anonymous"),
           "MEDIDO. Se registraron "+str(len(table))+" comparaciones con los nombres ocultos.\n\n"
           "EXACTO. Se cotejaron los totales enteros y la integridad de los archivos.\n\n"
           "NO MEDIDO. No se interpretó qué algoritmo corresponde a cada columna.")


if __name__=="__main__":main()
