"""Build a reflected center with two directions sharing the same physical residue class.

Run python3 -B -I -S proofs/sharedseam.py for the complete order-seven example.
A guard puts the first tile on the same block grid as both kinds of source.
"""
from itertools import accumulate
from math import gcd,lcm
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from first16 import sequences
from oddstencil import example as stencil_example
from symthreshold import prefix


def vanishes(w,m):
    """Repeated exact division by 1-x, returning the remaining value at one."""
    for _ in range(m):
        w=tuple(accumulate(w))
        assert w[-1]==0
        w=w[:-1]
    return sum(w)


def sign(z):
    return 1 if z>0 else -1


def center(m,g,v,K,B,moved,guard,filler):
    b,L,H,T=len(g)//2,len(v),len(filler),1<<m.bit_length()
    assert len(g)==2*b and len(g)%(2*T)==T and B>=b and K>=L
    assert all(z%2 for z in g) and g[::-1]==tuple((-1)**m*z for z in g)
    assert v[0]==1 and abs(v[-1])==1 and set(v)<={-1,0,1}
    vanishes(g,m)
    vanishes(v,m-1)
    for f in (guard,filler):
        assert f and set(f)<={-1,1}
        vanishes(f,m-1)

    half=[sign(z) for z in g[b:]]
    debts=[(z-c)//2 for z,c in zip(half,g[b:])]
    assert len(moved)==b and all(0<=t<=abs(z) for t,z in zip(moved,debts))
    block=B*K
    divisor=gcd(block,len(guard))
    assert b%divisor==0
    copies=(-b//divisor*pow(len(guard)//divisor,-1,block//divisor))%(block//divisor)
    assert copies*len(guard)%T==0
    half.extend(guard*copies)
    first=len(half)//block
    assert first>=1 and first*block==len(half)

    # Each class receives at most its own source and one reflected source.
    lanes=[[] for _ in range(B)]
    for i,(debt,t) in enumerate(zip(debts,moved)):
        positive=abs(debt)-t
        if positive:
            lanes[i].append((i,positive,sign(debt),1))
        if t:
            lanes[B-1-i].append((-1-i,t,(-1)**m*sign(debt),-1))

    pad=(0,)*(K-L)
    templates=(v+pad,pad+v)
    reverse=tuple(z*v[-1] for z in reversed(v))
    plan=[]
    phases=[]
    last=first
    for lane in lanes:
        pair=list(templates)
        for j,count,s,direction in lane:
            virtual=direction<0
            start=first+int(virtual)
            step=1+(len(lane)==2)
            start=step*((start+step-1)//step)
            final=start+step*(count-1)
            last=max(last,(L-1)*final-int(virtual))
            weight=-s*(v[-1] if virtual else 1)
            pair[virtual]=tuple(weight*z for z in templates[virtual])
            for r in range(start,final+1,step):
                plan.append((j,B*(K*r+direction),s,reverse if virtual else v))
        if len(lane)==1:
            pair=[pair[lane[0][-1]<0]]*2
        phases.append(pair)

    period=lcm(2*H,T//gcd(block,T))
    tiles=period*((last-first+period)//period)
    for t in range(first,first+tiles):
        hole=filler[((t-first)//2)%H]
        for k in range(K):
            half.extend(pair[t%2][k] or hole for pair in phases)
    seen=set()
    for j,stride,s,stencil in plan:
        for k,z in enumerate(stencil[1:],1):
            if z:
                pos=j+k*stride
                assert first*block<=pos<len(half) and pos not in seen
                assert half[pos]==-s*z
                seen.add(pos)
                half[pos]*=-1
    w=tuple((-1)**m*z for z in reversed(half))+tuple(half)
    assert len(w)%(2*T)==T
    return w


def example(moved=(8,3,0,0),K=27):
    guard=tuple((-1)**i.bit_count() for i in range(64))
    return center(7,prefix(7),stencil_example(),K,4,moved,guard,min(sequences((48,6))))


if __name__=='__main__':
    for moved in ((0,0,0,0),(8,3,0,0)):
        w=example(moved)
        print(len(w),vanishes(w,7))
