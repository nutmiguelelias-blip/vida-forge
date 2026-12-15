"""Verifier for projected measurement certificates, Python standard library only.

No import from the solver or its geometry helpers. Only exact rational operations.
"""
import argparse
import base64
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
from itertools import product
import zlib


def need(condition, reason="invalid proof"):
    if not condition:
        raise ValueError(reason)


def positive_part(poly, a, b, c):
    # Clip by a*x+b*y+c >= 0. Discard the result only when no vertex is strict.
    def evaluate(point):
        x,y=point
        return a*x+b*y+c
    out = []
    interior = False
    prev = poly[-1]
    last = evaluate(prev)
    for curr in poly:
        val = evaluate(curr)
        if val>0:
            interior = True
        if (val<0<last) or (last<0<val):
            portion = last/(last-val)
            crossing = tuple(v+(w-v)*portion for v,w in zip(prev,curr))
            out.append(crossing)
        if val>=0:
            out.append(curr)
        prev, last = curr, val
    if not interior:
        return []
    need(len(out)>=3, "degenerate polygon")
    return out


def read_tree(r):
    n=r["nodes"]
    need(type(n) is int and 0<n<=2_000_000)
    raw=base64.b64decode(r["witness"],validate=True)
    stream=zlib.decompressobj()
    code=stream.decompress(raw,3*n+1)
    need(stream.eof and not stream.unused_data and len(code)==3*n)
    need(sha256(code).hexdigest()==r["sha256"],"certificate changed")
    return code


def verify(row):
    m,T=row["M"],row["T"]
    need(type(m) is int and type(T) is int and 1<=m<=31 and 1<=T<=1500)
    if not row["excluded"]:
        x,y,z=row["point"]
        need(all(type(k) is int for k in (x,y,z)) and z>0 and 0<x<y and x+y<T*z)
        # Every legal difference, even non-primitive ones.
        for b,c,d in product(range(-m,m+1),repeat=3):
            if abs(b+c+d)<=m and (b or c or d):
                need(abs(b*x+c*y+d*T*z)>z)
        need(tuple(row["integer_mask"])==(0,2*x,2*y,2*T*z) and row["noise"]==z)
        return "open"
    proof=read_tree(row)
    stack=[([(F(0),F(0)),(F(T,2),F(T,2)),(F(0),F(T))],0)]
    depth=0
    for i in range(0,len(proof),3):
        need(stack, "unexpected trailing node")
        polygon, level=stack.pop()
        b,c,d=(u-32 for u in proof[i:i+3])
        need(max(abs(b),abs(c),abs(d),abs(b+c+d))<=m and (b or c or d),
             "illegal difference")
        depth=max(depth,level)
        for a,s,t in [(-b,-c,-d*T-1),(b,c,d*T-1)]:
            side=positive_part(polygon,a,s,t)
            if side:
                stack.append((side,level+1))
    need(not stack, "unexplored open region")
    need(depth==row["depth"],"depth mismatch")
    return "excluded"


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    args=parser.parse_args()
    for result in json.loads(args.file.read_text(encoding="utf8")):
        print(result["M"], result["T"], verify(result), result["nodes"], flush=True)
