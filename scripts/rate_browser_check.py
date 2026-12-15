"""Comparación de píxeles y costes entre Python y Node.js con entradas sintéticas."""
from pathlib import Path
from io import BytesIO
from PIL import Image
from base64 import b64decode
from vida_forge import rates as r,small_channel as sc
from vida_forge.windows import blocks
from vida_forge.window_policy import constrain
import numpy as np, json, subprocess
from tempfile import TemporaryDirectory
from scripts.window_input import ROOT


def prepare(root):
  image=(ROOT / "web/ask-example.js").read_text().split("base64,")[1].split('"')[0]
  chart=np.asarray(Image.open(BytesIO(b64decode(image))).convert("RGB"))
  rng=np.random.default_rng(314231)
  random=rng.integers(0,256,(256,256,3),dtype=np.uint8)
  color=np.tile(np.array([[[200,40,120],[40,200,120]],[[40,200,120],[200,40,120]]],np.uint8),(128,128,1))
  clip=rng.choice([0,1,2,127,128,253,254,255],(256,256,3)).astype(np.uint8)
  clip[:20]=0;clip[-20:]=255
  for id,im in zip(['chart','random','color','clip'],[chart,random,color,clip]):
    path=root/id;path.mkdir(parents=True,exist_ok=True);(path/'x.bin').write_bytes(im.tobytes())

def compare(root):
 from scripts.rate_run import calibration
 for id in ['chart','random','color','clip']:
  path=root/id
  rgb=np.fromfile(path/'x.bin',np.uint8).reshape(256,256,3)
  y=np.fromfile(path/'y.bin',np.int32).reshape(128,128,3).astype(np.int64)
  assert np.abs(blocks(rgb).sum(-1,dtype=np.int64)-y).max()<=1
  src=r.Sender(rgb,calibration())
  base=constrain(sc.repeated(y),y)
  scores=json.loads((path/'web.json').read_text())
  for f,b in r.ALL:
    k=f+'-'+str(b if f!='fixed' else 0)
    if f=='none':
      out=base
    elif f in ('matched','fixed'):
      mask=np.fromfile(path/(k+'-mask.bin'),np.uint8).reshape(128,128).astype(bool)
      assert mask.sum()==(1638 if f=='fixed' else (b-1)*16384//81)
      out=np.where(mask.repeat(2,0).repeat(2,1)[:,:,None],rgb,base)
    else:
      msg=src.encode(f,b,"qa-"+id)
      out=r.receive(y,msg,f,b,calibration())
    expected=np.fromfile(path/(k+'.bin'),np.uint8).reshape(256,256,3)
    if not np.array_equal(out,expected):
      diff=np.argwhere(out!=expected)
      print("FAIL",id,k,len(diff),diff[:3]);raise ArithmeticError("JS/NP")
    d=r.budget(f,b)
    num=[float(((out.astype(float)-rgb)**2).mean()), int(np.all(blocks(out)==blocks(rgb),axis=(-1,-2)).sum()),int(np.any(blocks(out)!=blocks(base),axis=(-1,-2)).sum())]
    assert num==scores[k][:3] and scores[k][4:]==[d["payload_bits"],d["bytes_extra"]],(id,k,num,scores[k])
  print(id,'OK 39 full images + costs',flush=True)

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        prepare(folder)
        subprocess.run(["node", str(ROOT / "scripts/check_rates.js"), str(folder)], check=True)
        compare(folder)
