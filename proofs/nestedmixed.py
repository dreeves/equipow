"""Check the two-grade exclusion at 2^21 in index.html#nested-lift. Python standard library.

An entry (f,u,v) at nominal grade h records c_h and c_(h+1) modulo 15.
The exact order is h if f=0, h+1 if f=1, and at least h+2 if f=2. Even
the pair (0,0) can have f=0: integers divisible by 15 can be nonzero.
The local sets contain every sign sequence. A length-decreasing recursion
intersects them with every product and both orders of every join allowed by
the catalogue grammar. Its final order-h+2 set for n=2^21, h=22 was empty until
the sequences of 2026-12-02; it holds one pair since, which needs both 1920:17
and 3744:16 among the sources (Opus 5.5).
"""
from functools import cache
from itertools import product
from math import comb

from nestedjets import grammar, leading, pair, pair_cap
from pow2rate import chart
from primepower import leading_unit as prime_unit
from proof752 import leading_unit as unit752


M = 15
EMPTY = (0,)*M
NONE = (EMPTY,)*3
ALL_FIFTHS = frozenset(product(range(5),repeat=2))


@cache
def upper_bounds():
    rows = chart('mstar')
    return ({n:row[1] for n,row in enumerate(rows['cols'],1)}
            | {row[0]:row[2] for row in rows['past']}
            | {1<<k:row[1] for k,row in enumerate(chart('pow2')['cols'],1)})


def upper(n):
    # Modulo two, (x^n-1)/(x-1) has exactly (n & -n)-1 roots at one.
    return upper_bounds().get(n,(n & -n)-1)


@cache
def patterns(r):
    """Possible normalized fifth-class sums modulo five, with r roots at one."""
    rows = []
    for head in product(range(5),repeat=4):
        y = head+(-sum(head)%5,)
        if all(sum(v*comb(i,j) for i,v in enumerate(y))%5==0 for j in range(1,r)):
            rows.append(y)
    return tuple(rows)


@cache
def fifths(n,h):
    """Folded Taylor pairs at period five. Wide boxes can safely admit every pair.

    Write h=4s+r, 1<=r<=4. The cyclic class sums are multiples of q=5^s,
    since (x-1)^5 is a multiple of 5(x-1) modulo x^5-1. At a primitive
    fifth root, (x-1)^4/5 is a unit. Consequently the normalized sums
    still vanish to order r there, and hence modulo (5,(x-1)^r). The
    relation Phi_5(1+y)=y^4 mod 5 justifies the patterns used here.
    """
    q = 5**((h-1)//4)
    if n>100*q:
        return ALL_FIFTHS
    bins = []
    for i in range(5):
        size = (n+4-i)//5
        bins.append([tuple(y for y in range(-(size//q),size//q+1)
                           if y%5==z and (size-y)%2==0) for z in range(5)])
    # For a fixed pattern, changing free normalized coordinate i by five
    # and the last by minus five adds one of four fixed Taylor pairs.
    steps=[]
    for i in range(4):
        v=tuple(5*q*(int(j==i)-int(j==4)) for j in range(5))
        steps.append(pair(v,h))
    out = set()
    for pat in patterns((h-1)%4+1):
        choices = [b[z] for b,z in zip(bins,pat)]
        if any(not c for c in choices):
            continue
        ref=pat[:4]+(-sum(pat[:4]),)
        D=tuple(q*x for x in ref)
        if leading(D,h) is None:
            continue
        u,v=pair(D,h)
        for head in product(*choices[:4]):
            if -sum(head) in choices[4]:
                factors=[(z-r)//5 for z,r in zip(head,ref)]
                out.add(((u+sum(k*x for k,(x,y) in zip(factors,steps)))%5,
                         (v+sum(k*y for k,(x,y) in zip(factors,steps)))%5))
            if len(out)==25:
                return ALL_FIFTHS
    return frozenset(out)


@cache
def short(n,h):
    """All actual coefficient pairs at the short source shapes."""
    out = set()
    for w in product((-1,1),repeat=n):
        def moment(j):
            return sum(v*comb(i,j) for i,v in enumerate(w))
        if all(moment(j)==0 for j in range(h)):
            out.add((moment(h)%M,moment(h+1)%M))
    return frozenset(out)


@cache
def physical_pairs(n,h):
    if h==0:
        return pair_cap(n,0,M)
    if n<=16:
        return short(n,h)
    cubics,fives = pair_cap(n,h,3),fifths(n,h)
    if (n,h)==(752,10):
        unit752()
        cubics = {(u,v) for u,v in cubics if u}
    if (n,h)==(624,12):
        assert prime_unit(5,4,-1)[:2]==(n,h)
        fives = {(u,v) for u,v in fives if u}
    return frozenset(((10*a+6*u)%M,(10*b+6*v)%M) for a,b in cubics for u,v in fives)


def pack(pairs):
    rows = [0]*M
    for u,v in pairs:
        rows[u] |= 1<<v
    return tuple(rows)


def signed(states):
    return tuple(pack((u,v) for g,u,v in states if g==f) for f in range(3))


def unpack(states):
    return {(f,u,v) for f,rows in enumerate(states)
            for u,row in enumerate(rows) for v in range(M) if row>>v&1}


@cache
def capacity(n,h):
    ceiling = upper(n)
    if ceiling<h:
        return NONE
    P = physical_pairs(n,h)
    next_first = {x for x,_ in physical_pairs(n,h+1)} if ceiling>h else set()
    exact_next = pack((u,v) for u,v in P if u==0 and v in next_first)
    higher = pack([(0,0)] if ceiling>=h+2 and (0,0) in P else ())
    return pack(P),exact_next,higher


@cache
def bits(mask):
    return tuple(i for i in range(M) if mask>>i&1)


def rotate(mask,j):
    return ((mask<<j)&((1<<M)-1)) | (mask>>(M-j))


@cache
def scale(mask,q):
    return sum(1<<i for i in {v*q%M for v in bits(mask)})


@cache
def sums(A,B):
    if not A or not B:
        return 0
    if A.bit_count()+B.bit_count()>M:
        return (1<<M)-1
    out = 0
    for y in bits(A):
        out |= rotate(B,y)
    return out


@cache
def occupied(rows):
    return tuple((i,v) for i,v in enumerate(rows) if v)


@cache
def arithmetic(A,B,p,q,r,joining):
    rows = [0]*M
    for x,X in occupied(A):
        for u,U in occupied(B):
            if joining:
                i = (x+u)%M
                v = rotate(sums(X,U),p*u%M)
            else:
                i = x*u*p%M
                v = rotate(sums(scale(X,u*p%M),scale(U,x*q%M)),x*u*r%M)
            rows[i] |= v
    return tuple(rows)


def include(target,rows):
    for i,value in enumerate(rows):
        target[i] |= value


@cache
def joined(A,B,length):
    out = [[0]*M for _ in range(3)]
    for f,X in occupied_flags(A):
        for g,Y in occupied_flags(B):
            rows = arithmetic(X,Y,length,0,0,True)
            include(out[min(f,g)],rows)
            if f==g:
                if f==0:
                    out[1][0] |= rows[0]
                out[2][0] |= rows[0]&1
    return tuple(map(tuple,out))


@cache
def multiplied(A,B,p,q,r):
    out = [[0]*M for _ in range(3)]
    for f,X in occupied_flags(A):
        for g,Y in occupied_flags(B):
            include(out[min(2,f+g)],arithmetic(X,Y,p,q,r,False))
    return tuple(map(tuple,out))


@cache
def occupied_flags(A):
    return tuple((f,rows) for f,rows in enumerate(A) if rows!=EMPTY)


def admit(target,states):
    for row,new in zip(target,states):
        include(row,new)


def full(required,obtained):
    return all(x&~y==0 for X,Y in zip(required,obtained) for x,y in zip(X,Y))


@cache
def parse(n,h):
    g = grammar()
    if not g.contains(n,h):
        return NONE
    cap = capacity(n,h)
    # All sign sequences are admissible as zero-grade fillers. Sources already allow
    # every sign sequence of their length and assigned grade.
    if not h or (n,h) in g.sources or cap==NONE:
        return cap
    out = [[0]*M for _ in range(3)]
    if (n,h+1) in g.sources:
        X = capacity(n,h+1)
        out[1][0] = sum(1<<i for i,row in enumerate(X[0]) if row)
        out[2][0] = int(any(X[1]) or any(X[2]))
    if g.highest.get(n,0)>=h+2:
        out[2][0] = 1
    for a in g.factors(n):
        b = n//a
        for j in range(h+1):
            l = h-j
            if g.contains(a,j) and g.contains(b,l):
                p = pow(a,l,M)
                r = l*comb(a,2)*pow(a,l-1,M)%M if l else 0
                admit(out,multiplied(parse(a,j),parse(b,l),p,a*p%M,r))
                if full(cap,out):
                    return cap
    for a in g.splits(n,h):
        b = n-a
        X,Y = parse(a,h),parse(b,h)
        admit(out,joined(X,Y,a%M))
        admit(out,joined(Y,X,b%M))
        if full(cap,out):
            return cap
    return tuple(tuple(x&y for x,y in zip(X,Y)) for X,Y in zip(cap,out))


def verify():
    states = unpack(parse(1<<21,22))
    by_order = tuple({(x,y) for g,x,y in states if g==f} for f in range(3))
    assert by_order[0] and by_order[1]
    return by_order


if __name__=='__main__':
    print(tuple(map(len,verify())))
