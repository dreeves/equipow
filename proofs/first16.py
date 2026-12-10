"""The order-19 candidate at length 2^16, index.html#first16.

Check all block budgets using the mod-3 necessary condition. The separate
finite search uses signed joins of products of positive-order primitive
catalogue sequences other than those in LEFT_OUT. Each product may permute all
its factors. For each maximizer
of the cubic contrast, retain exactly the paths whose Taylor coefficients at one
vanish in each degree that order 19 needs, each product's computed from its
factors'. No search result in this checker excludes an unrestricted sign sequence.
Run python3 -B proofs/first16.py.
"""
from collections import defaultdict
from functools import cache
from itertools import product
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


# The sequences that the finite search leaves out (Opus 5.5, 2026-12-07): each one raises the largest contrast of
# the reflected half-length search above 19683, so the joins of the required contrast are no longer those of largest
# contrast, which is all that check() decides. (Fable 5.2, 2026-12-10: and the sequence of order 13 at 2320 of
# 2026-12-07, which raises it to 20169, as each of the four does.)
LEFT_OUT=frozenset({(2320,13),(6880,15),(6944,15),(20288,17),(20800,17)})


def products(limit,d,left_out=LEFT_OUT):
    assert left_out<=set(base_blocks()), left_out-set(base_blocks())
    atoms=[a for a in base_blocks() if a[0]<=limit and (a==(2,1) or a[0]!=1<<a[1]) and a not in left_out]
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


def maximum(d,mirror,left_out=LEFT_OUT):
    """The highest contrast of the joins (of half the length, to be reflected, if mirror), the arcs on the paths
    attaining it, and the products of stated order at least d."""
    N=65536
    limit=N//(2 if mirror else 1)
    terms=products(limit,d,left_out)
    norms={a:max(s) for a,s in projection_norms().items()}
    edges=defaultdict(lambda:[0,0,0])
    for n,u,parts in terms:
        # Once an inner length is divisible by 3 every positive-order
        # outer factor evaluates at 1 and vanishes. With at most one
        # such factor it can be placed outermost to attain the norm.
        norm=0 if sum(a%3==0 for a,b in parts)>1 else prod(norms[a] for a in parts)
        edges[n]=list(map(max,zip(edges[n],contrasts(n,u,norm))))
    top,arcs=lossless(limit,edges)
    return top,arcs,terms


def truncated(a,b):
    """The product of two power series in y, through the last degree of a."""
    return tuple(sum(a[i]*b[k-i] for i in range(k+1)) for k in range(len(a)))


def composed(jet,L):
    """The jet of B((1+y)^L) from the jet of B(1+y): the sum of jet[j] z^j with z=(1+y)^L-1."""
    z=(0,)+tuple(comb(L,k) for k in range(1,len(jet)))
    total,power=(0,)*len(jet),(1,)+(0,)*(len(jet)-1)
    for c in jet:
        total=tuple(t+c*p for t,p in zip(total,power))
        power=truncated(power,z)
    return total


@cache
def factor(atom,top):
    """The jet through degree top and the class sums of each published sign sequence of the atom."""
    return frozenset((tuple(coefficients(w,top)),tuple(sum(w[r::3]) for r in range(3))) for w in sequences(atom))


def jets(seq,top):
    """The jet and class sums of each product of the factors in seq, the first innermost, one for each choice of
    their sign sequences. The product W(x)B(x^L) of a block W of length L has Taylor expansion W(1+y)B((1+y)^L) and
    puts index i of W and j of B at i+Lj."""
    out=set()
    for choice in product(*(factor(a,top) for a in seq)):
        jet,D,L=(1,)+(0,)*top,(1,0,0),1
        for (bjet,bD),(n,_) in zip(choice,seq):
            jet=truncated(jet,composed(bjet,L))
            D=tuple(sum(D[(k-L*j)%3]*bD[j] for j in range(3)) for k in range(3))
            L*=n
        out.add((jet,D))
    return out


@cache
def orderings(parts):
    """Every distinct ordering of the factors in parts, a sorted tuple; the copies of a repeated factor are
    interchangeable, so a product of thirteen factors has a few orderings, not 13!."""
    return frozenset((a,)+rest for i,a in enumerate(parts) for rest in orderings(parts[:i]+parts[i+1:])) or frozenset({()})


@cache
def check(d,mirror,left_out=LEFT_OUT,top=18):
    """The highest contrast, the lengths on paths attaining it, and the edges left after each Taylor condition at one
    of degree d through top: every degree for a full-length join, the odd ones for a reflected half, whose even ones
    then vanish by its symmetry. Order 19 needs all of them through degree 18."""
    N=65536
    limit=N//(2 if mirror else 1)
    highest,arcs,terms=maximum(d,mirror,left_out)
    assert highest*(1+mirror)==39366
    used={n for i,n,v in arcs}
    options=defaultdict(set)
    for n,u,parts in terms:
        if n not in used:
            continue
        for seq in orderings(parts):
            for jet,D in jets(seq,top):
                assert jet[:u]==(0,)*min(u,top+1)
                for sign in (1,-1):
                    options[n].add((u,tuple(sign*z for z in D),tuple(sign*z for z in jet)))
    graph=set()
    degrees=tuple(range(d,top+1,1+mirror))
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
    return highest,len(used),tuple(counts)


if __name__=='__main__':
    print('Half profiles at orders 13, 14 and 15:',[half_profiles(h) for h in (13,14,15)])
    print('Losses by block, and total allowance:',block_losses())
    for d,mirrored in ((12,False),(11,True)):
        print('Maximum contrast, eligible lengths, edges after each Taylor condition:',check(d,mirrored))
