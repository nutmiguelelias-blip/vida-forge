from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from scripts.photo_packet import TOTAL, prepare, to_bytes, from_bytes
from vida_forge.windows import blocks


def uniform_cal():
    x=SimpleNamespace()
    x.weights=np.zeros((24,12),np.int64)
    x.amplitudes=lambda y:np.tile([.5,1.2],(3*16384,1))
    return x


def test_opaque_input_and_transparent_composite(tmp_path):
    path=tmp_path/"alpha.png"
    Image.new("RGBA",(400,260),(100,0,0,0)).save(path)
    pixels=prepare(path)
    assert pixels.shape==(256,256,3) and np.all(pixels==255)


def test_encode_then_decode_without_original():
    x=np.full((256,256,3),130,np.uint8)
    x[0::2,0::2,0]=146
    x[1::2,1::2,0]=114
    data,details=to_bytes(x,uniform_cal())
    del x
    assert len(data)==TOTAL==63488 and details["extra_bytes"]==2048
    out,p=from_bytes(data,uniform_cal())
    assert out.shape==(256,256,3) and out.dtype==np.uint8
    assert abs(blocks(out).astype(int).sum(-1)-p.y).max()<=1
    with pytest.raises(ValueError):
        from_bytes(data[:-1],uniform_cal())
    with pytest.raises(ValueError):
        from_bytes(bytes([255])*TOTAL,uniform_cal())
