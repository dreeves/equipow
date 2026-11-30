"""The order-19 candidate at length 2^16, index.html#first16.

Check all block budgets using the mod-3 necessary condition. The separate
finite search uses signed joins of products of positive-order primitive
catalogue sequences. Each product may permute all its factors. For each maximizer
of the cubic contrast, retain exactly the paths whose next Taylor coefficient
vanishes. No search result in this checker excludes an unrestricted sign sequence.
Run python3 -B proofs/first16.py.
"""
from collections import defaultdict
from functools import cache
from itertools import permutations, product
from math import comb, gcd, isqrt, prod

from catalogue_cancellation import codes, projection_norms
from firstdensity import base_blocks
from symcenters import coefficients


def profiles(n,m):
    sizes=[len(range(r,n,3)) for r in range(3)]
    factor=3**((m-1)//2)
    modulus=3**(m//2)
    choices=[range((-s+factor-1)//factor*factor,s+1,factor) for s in sizes]
    return [D for D in product(*choices) if sum(D)==0 and
            all((d-s)%2==0 and (d-D[0])%modulus==0 for d,s in zip(D,sizes))]


def half_profiles(h):
    """Admissible pairs of profiles of the two halves for the positive full contrast."""
    L=32768
    D=max(profiles(2*L,19))
    choices=set(profiles(L,h))
    pairs=[]
    for a in sorted(choices):
        b=tuple(D[(j+L)%3]-a[(j+L)%3] for j in range(3))
        if b in choices:
            pairs.append((a,b))
    return pairs


def singleton_witness():
    """An antisymmetric sign sequence of actual order one passing cyclic order nineteen."""
    # The symmetric half has cube sums (9841,9841,-9842). Its first
    # half has the following sums; reflection swaps residues zero and one.
    sums=(4920,4921,-4921)
    counts=[(len(range(r,16384,3))+s)//2 for r,s in enumerate(sums)]
    quarter=tuple(2*(i//3<counts[i%3])-1 for i in range(16384))
    half=quarter+quarter[::-1]
    return half+tuple(-s for s in half)


def block_losses():
    n=8192
    Ds=profiles(n,14)
    sizes=[len(range(r,n,3)) for r in range(3)]
    losses=[]
    for j in range(8):
        a,b=(1-j*n)%3,(2-j*n)%3
        losses.append(sizes[a]+sizes[b]-max(D[a]-D[b] for D in Ds))
    required=max(D[1]-D[2] for D in profiles(8*n,19))
    return losses,2*(8*n//3)-required


@cache
def sequences(atom):
    """All published half-codes for this atom, with their specified reflection."""
    n,u=atom
    out=set()
    if n==1<<u:
        out.add(tuple((-1)**bin(i).count('1') for i in range(n)))
    for h in codes().get(atom,()):
        bits=f'{int(h,16):0{4*len(h)}b}'[:n//2]
        half=tuple(2*int(x)-1 for x in bits)
        out.add(half+tuple((-1)**u*x for x in reversed(half)))
    assert out and all(len(w)==n for w in out)
    return out


def products(limit,d):
    atoms=[a for a in base_blocks() if a[0]<=limit and (a==(2,1) or a[0]!=1<<a[1])]
    def extend(i,n,u,factors):
        if u>=d:
            yield n,u,factors
        for j in range(i,len(atoms)):
            a,b=atoms[j]
            if n*a>limit:
                break
            yield from extend(j,n*a,u+b,factors+((a,b),))
    return list(extend(0,1,0,()))


def contrasts(n,u,norm):
    """Absolute D1−D2 at each start, from the norm at a cube root and reflection."""
    unit=3 if u%2 else 1
    a=isqrt(norm//unit)
    assert unit*a*a==norm
    b=2*a*(u%2)
    # If z is the cube root, the real direction is z^((n-1)/2);
    # the imaginary direction has the additional factor 1+2z.
    for _ in range(2*(n-1)%3):
        a,b=-b,a-b
    assert (a+b)%3==0
    D=((2*a-b)//3,(2*b-a)//3,-(a+b)//3)
    return [abs(D[(1-r)%3]-D[(2-r)%3]) for r in range(3)]


def lossless(N,edges):
    """Return the highest contrast and every transition on an attaining path."""
    g=gcd(*edges)
    assert N%g==0
    steps=sorted(edges)
    best={0:0}
    for i in range(0,N+1,g):
        if i in best:
            for n in steps:
                if i+n>N:
                    break
                score=best[i]+edges[n][i%3]
                best[i+n]=max(best.get(i+n,0),score)
    live={N};arcs=set()
    for j in reversed(range(0,N+1,g)):
        if j in live:
            for n in steps:
                i=j-n
                if i<0:
                    break
                if i in best and best[i]+edges[n][i%3]==best[j]:
                    live.add(i)
                    arcs.add((i,n,edges[n][i%3]))
    return best[N],arcs


def constrain(graph,start,end,v):
    """Keep just the zero-sum paths, recording the cumulative value at every vertex."""
    forward={start:{0}}
    for i,j,w in sorted(graph):
        forward.setdefault(j,set()).update(x+w[v] for x in forward[i])
    if 0 not in forward.get(end,()):
        return set()
    live={end:{0}};out=set()
    for i,j,w in sorted(graph,reverse=True):
        for x in live.get(j,()):
            y=x-w[v]
            if y in forward[i]:
                live.setdefault(i,set()).add(y)
                out.add((i+(y,),j+(x,),w))
    return out


def exact_paths(graph,N):
    """Small-graph control, with one integer contribution per requested moment."""
    start=(0,);end=(N,)
    for v in range(len(next(iter(graph))[2])):
        graph=constrain(graph,start,end,v)
        start+=(0,);end+=(0,)
    return graph


@cache
def check(d,mirror):
    N=65536
    limit=N//(2 if mirror else 1)
    terms=products(limit,d)
    norms={a:max(s) for a,s in projection_norms().items()}
    edges=defaultdict(lambda:[0,0,0])
    for n,u,parts in terms:
        # Once an inner length is divisible by 3 every positive-order
        # outer factor evaluates at 1 and vanishes. With at most one
        # such factor it can be placed outermost to attain the norm.
        norm=0 if sum(a%3==0 for a,b in parts)>1 else prod(norms[a] for a in parts)
        edges[n]=list(map(max,zip(edges[n],contrasts(n,u,norm))))
    maximum,arcs=lossless(limit,edges)
    assert maximum*(1+mirror)==39366
    used={n for i,n,v in arcs}
    options=defaultdict(set)
    for n,u,parts in terms:
        if n not in used:
            continue
        for seq in set(permutations(parts)):
            for blocks in product(*(sequences(a) for a in seq)):
                w=(1,)
                for block in blocks:
                    w=tuple(z*b for b in block for z in w)
                D=[sum(w[r::3]) for r in range(3)]
                jet=tuple(coefficients(w,13))
                assert jet[:u]==(0,)*min(u,14)
                for sign in (1,-1):
                    options[n].add((u,tuple(sign*z for z in D),tuple(sign*z for z in jet)))
    graph=set()
    degrees=(11,13) if mirror else (12,13)
    for i,n,best in arcs:
        for u,D,jet in options[n]:
            if D[(1-i)%3]-D[(2-i)%3]!=best:
                continue
            w=tuple(sum(jet[j]*(comb(i,v-j)-mirror*(-1)**u*comb(N-n-i,v-j))
                        for j in range(d,v+1)) for v in degrees)
            graph.add(((i,),(i+n,),w+((i,n,u,jet),)))
    start=(0,);end=(limit,);counts=[]
    for v in range(len(degrees)):
        graph=constrain(graph,start,end,v)
        counts.append(len(graph))
        start+=(0,);end+=(0,)
    return maximum,len(used),tuple(counts)


if __name__=='__main__':
    print('Half profiles at orders 13, 14 and 15:',[half_profiles(h) for h in (13,14,15)])
    print('Losses by block, and total allowance:',block_losses())
    for d,mirrored in ((12,False),(11,True)):
        print('Maximum contrast, eligible lengths, edges after each Taylor condition:',check(d,mirrored))
