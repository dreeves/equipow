"""Verify E_m <= (27/10)^m with integer arithmetic in isolated Python.

Through order 129 the reflection recurrence uses actual signed centers and
odd integer prefixes. From 130 onward the bound m^8 2^m suffices.
"""
from functools import cache
from itertools import accumulate
from math import gcd,lcm
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from centerlifts import shorter,verify
from exactcutoffs import cutoffs
from stencilcount import fits,levels_for
from symseam import load
from symthreshold import prefix,differences
from symthreshold_finite import CENTERS
from thresholdliminf import prefix_steps


@cache
def extras():
    rows=json.loads(Path(__file__).with_suffix('.json').read_text())
    out={}
    for key,half in rows.items():
        m=int(key)
        g=tuple(half)+tuple((-1)**m*z for z in reversed(half))
        assert len(g)%(2<<m.bit_length())==1<<m.bit_length() and all(z%2 for z in g)
        # Each exact division by 1-x discards one terminal zero.
        q=g
        for _ in range(m):
            q=tuple(accumulate(q))
            assert q[-1]==0
            q=q[:-1]
        out[m]=g
    return out


def prefixes(m):
    yield prefix(m)
    if m<=3*(1<<m.bit_length())//4:
        yield differences(prefix_steps(m.bit_length(),m))
    if m in extras():
        yield extras()[m]


def stencil_bound(m):
    levels=levels_for(m)
    lo,hi=m,5*m*m
    assert fits(m,hi,levels)
    while hi-lo>1:
        middle=(lo+hi)//2
        if fits(m,middle,levels):
            hi=middle
        else:
            lo=middle
    return hi


def center_length(m,g,P,H):
    T=1<<m.bit_length()
    assert H>0 and H%2==0 and len(g)%(2*T)==T
    lengths=[]
    for s in range(len(g)//2+1):
        period=lcm(H,T//gcd(P*s,T))
        needed=max(1,(P-1)*load(g,s))
        A=period*((needed+period-1)//period)
        n=len(g)+(len(g)+2*s)*P*A
        assert n%(2*T)==T
        lengths.append(n)
    return min(lengths)


def bounds():
    small=cutoffs()
    centers={m:n for m,(n,_) in verify(data=shorter()).items()}
    bound=0
    for m in range(1,130):
        if m in small:
            bound=small[m]
        elif m<=31:
            n=CENTERS[m-2] if m<20 else centers[m]
            bound=2*bound+n
        else:
            n=0
            if m & (m-1):
                u,r=divmod(m-1,16)
                H=1440**u*(1<<r)
                P=stencil_bound(m)
                n=min(center_length(m,g,P,H) for g in prefixes(m))
            bound=2*bound+n
        assert 10**m*bound<=27**m,m
        yield bound
    assert 130**8*20**130<=27**130 and 20*131**8<27*130**8


if __name__=='__main__':
    for m,bound in enumerate(bounds(),1):
        print(m,bound)
