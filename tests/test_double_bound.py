"""Regresiones de la cota de la máscara de cuatro muestras."""
from fractions import Fraction
from itertools import product

import numpy as np
import pytest

from review.dual_audit import ambiguity, audit
from review.dual_regions import vertex, vertices
from review.dual_sieve import CASES, exclusion, sieve
from review.dual_span import FLOOR, R, compatible, triples
from scripts.dual_card import WEB, render
from vida_forge.dual_reading import DualProbe


def test_geometry_and_control():
    r = audit()
    assert r["regions"]==10 and r["witnesses"]==25
    assert r["range_regions"]==2 and r["linear_levels"]==113979648
    assert r["example"]["common"]==[192,444091]
    assert r["example"]["clean"]==[[191,444092],[193,444090]]
    with pytest.raises(ValueError):
        ambiguity(list(DualProbe().mask), [190,-1,-192,1])


def test_exact_intersection():
    eq = [(3,0,0,0,1),(0,5,0,0,2),(0,0,7,0,4),(0,0,0,9,8)]
    x = vertex(eq)
    assert [Fraction(c,x[-1]) for c in x[:4]]==[Fraction(1,3),Fraction(2,5),Fraction(4,7),Fraction(8,9)]
    assert vertex([eq[0]]*4) is None
    assert len(vertices(eq+[(-1,0,0,0,-1)]))==2
    assert vertices(eq+[(-1,0,0,0,0)])==[]


def test_direct_differences_match_the_filter():
    # Un conjunto de bordes e interiores, con una búsqueda de c que depende de w.
    for d in (0,1,2):
        lookup = exclusion(d)
        for q in (387,2304,3483,3534):
            ps = np.unique([3,9,127,381,min(q-3,1143),q-3]).astype(np.int32)
            live = np.tile(np.array([2**64-1,2**14-1],np.uint64),(len(ps),1))
            sieve(ps,q,d,live,lookup)
            for i,k in product(range(len(ps)), (0,11,12,32,63,64,77)):
                p = int(ps[i])
                a,w = CASES[k]
                found = False
                for b in range(1 if d==0 else -255,256):
                    for t in range(-2,3):
                        c = (w*d+a*t-p*b+q//2)//q
                        if abs(c)<=255 and abs(t+b+c-d)<=255 and abs(p*b+q*c-w*d-a*t)<=2:
                            found = True
                            break
                    if found: break
                assert found == (not ((int(live[i,k//64]) >> (k%64)) & 1))


def test_range_masks_against_straight_differences():
    for q in (2298,2304,2313,2947,3444):
        p,a,total = triples(q)
        assert total == sum(3457-3*u-i-q for i in range(3,3448-q)
                            for u in range(3,(3456-i-q)//3+1))
        # El anclaje puede eliminar todos los triples de una fila.
        cases = [(int(p[j]),int(a[j])) for j in range(min(4,len(p)))]
        cases += [(3,3),(9,6),(3447-q,3)]
        if q==2304:
            cases.append((1143,3))
            assert np.any((p==1143)&(a==3))
        for i,u in cases:
            lookup = compatible(np.array([i], dtype=np.int32),q)[0]
            for inc in {0,3456-3*u-i-q}:
                for t in range(-2,3):
                    aimed = FLOOR+inc+u*(t-1)
                    hit = False
                    for b in range(-255,256):
                        c = (aimed-i*b+q//2)//q
                        if abs(c)<=255 and abs(t+b+c-1)<=255 and abs(aimed-i*b-q*c)<=2:
                            hit = True
                            break
                    assert bool(lookup[R+inc+u*(t-1)] & (1<<(t+2))) == hit


def test_demonstration_uses_the_current_witnesses():
    assert (WEB/"peso.html").read_text(encoding="utf8") == render()
