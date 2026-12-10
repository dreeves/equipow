"""Verify the finite signed-join obstruction in index.html#nested-lift.

The grade of a source is its stated order. A join takes the smaller grade
and a product adds grades. A source may be ANY sign sequence of at least its
stated order. For the six lengths below, the largest catalogue grade is k+2.
No expression of that grade can cancel its leading coefficient to reach k+3:
at 2^21 only without the sources in LEFT_OUT, with either of which the leading
residues include zero at every depth through 14.
Two adjacent coefficients also exclude lifts from grade k+1 at k=16 through
20. The companion nestedmixed.py reaches k=21 with exact grades and residues
modulo fifteen. These are construction-class obstructions. Python 3, standard library only.
"""
from functools import cache
from itertools import accumulate,combinations_with_replacement,product
from math import comb,gcd,isqrt

from catalogue_cancellation import atoms
from first16 import profiles
from fixedmod import cap
from primepower import subclass_unit


def _quotient(D,h):
    """Last cyclic primitive, or None when the folded polynomial fails order h."""
    M=len(D)
    w=D
    for j in range(h):
        if sum(w):
            return None
        primitive=tuple(accumulate(-s for s in w))
        q,rem=divmod(sum(primitive),M)
        if j+1==h:
            return primitive
        if rem:
            return None
        w=tuple(s-q for s in primitive)


def leading(D,h):
    """The degree-h coefficient mod M, or None if the cyclic vector fails order h."""
    q=_quotient(D,h)
    return sum(q)%len(D) if q is not None else None


def pair(D,h):
    """The first two Taylor coefficients from a folded vector of odd period."""
    M=len(D)
    assert M%2==1
    q=_quotient(D,h)
    assert q is not None
    return sum(q)%M,sum(i*z for i,z in enumerate(q))%M


@cache
def ninth_profiles(n,h,order=None):
    """Test lifted cubic profiles at period nine at the chosen Taylor order."""
    order = h+1 if order is None else order
    assert h+1 >= 9 and order in (h,h+1)
    checked=passed=0
    for D in profiles(n,h+1):
        blocks=[]
        for r,total in enumerate(D):
            sizes=[len(range(r+3*j,n,9)) for j in range(3)]
            rows=[range(-s,s+1,2) for s in sizes]
            a,b,c=({z for z in row if z%3==0} for row in rows)
            blocks.append([(u,v,total-u-v) for u in a for v in b if total-u-v in c])
        for parts in product(*blocks):
            d=tuple(parts[j%3][j//3] for j in range(9))
            checked+=1
            passed+=leading(d,order) is not None
    return checked,passed


def annihilates(W,h,M):
    """The weight annihilates every cyclic shift of (x-1)^h modulo M."""
    return all(sum((-1)**(h-k)*comb(h,k)*W[(j+k)%len(W)] for k in range(h+1))%M==0
               for j in range(len(W)))


@cache
def unit784():
    """At 784:10 even a single nine-exception class contradicts a period-27 weight."""
    assert set(profiles(784,11))=={(0,243,-243),(0,-243,243)}
    assert [len(range(r,784,27)) for r in range(1,27,3)]==[29]*9
    A=(0,-1,4,-9,-10,4,9,8,4)
    W=tuple(v for a in A for v in (-2,-1+81*a,0))
    assert annihilates(W,10,2187)
    # After global negation D1=+243, so there are nine exceptions among
    # 261 signs. Since D0=0, the weighted sum is -243+81(29 sum A-2 sum_E A).
    assert (261-243)//2==9 and (29*sum(A)-3)*pow(2,-1,27)%27==21
    candidates=list(combinations_with_replacement(range(9),9))
    sizes=[len(candidates)]
    for j in range(3):
        candidates=[s for s in candidates if sum(A[(t+j)%9] for t in s)%27==21]
        sizes.append(len(candidates))
    assert sizes==[24310,881,103,0]
    return W,A,tuple(sizes)


def unit2224():
    """Under 3|c12 the forced period-nine margins contradict an integer order-twelve weight."""
    assert set(profiles(2224,13))=={(0,729,-729),(0,-729,729)}
    sizes=[len(range(r,2224,9)) for r in (1,4,7,2,5,8)]
    assert sizes==[247]*6
    # Each 741-class holds six exceptions. Since x^9-1=(x-1)^9 mod 3,
    # each of its three subbins needs at least two and hence exactly two.
    assert (741-729)//2==6 and (247-2*2)%3==0 and (247*2)%3==2
    W=(0,244,-244,0,1,-1,0,1,-1)
    assert annihilates(W,12,2187)
    d=247-2*2
    dot=d*(W[1]+W[4]+W[7]-W[2]-W[5]-W[8])
    assert W[0]==W[3]==W[6]==0 and dot%2187==1458
    return W,dot


@cache
def cubic_edge_unit(n):
    """At these lengths c16, or the preceding pair c15,c16, cannot vanish mod 3.

    Write y=x-1. For a Littlewood polynomial of order >=15 with both coefficients divisible
    by 3, subtract (x^3-1)y^14(A+By), A=c15/3, B=c16/3-A. This preserves
    its cubic sums and gives order >=17, forcing an odd-size cubic class
    to have magnitude 6561. The original polynomial already has every ninth-class
    sum divisible by 9. Their minimum minority count contradicts that cubic
    sum. At grade 16 the same argument applies with A=0.
    """
    from cubicedge import content,edge
    assert n in (19712,19744) and content(15,9)==9
    excess,cost=edge(n,17,9,9)
    assert cost>excess//2
    return excess,cost


@cache
def physical(n,h):
    """A necessary set modulo nine for an arbitrary length-n Littlewood polynomial of order >=h."""
    if h==0:
        return {(2*j-n)%9 for j in range(min(9,n+1))}
    # With generous class capacities, allowing all residues is sufficient
    # for the exclusion. Never use an incomplete enumeration to remove one.
    if n>24*3**((h-1)//2):
        return set(range(9))
    cubic={leading(D,h) for D in profiles(n,h)}
    assert None not in cubic
    out={z for z in range(9) if z%3 in cubic}
    if (n,h)==(784,10):
        unit784()
        out-={0,3,6}
    if (n,h) in ((256,8),(2192,12),(2224,12)):
        assert ninth_profiles(n,h,h)[1]==0
        out-={0,3,6}
    if h==16 and n in (19712,19744):
        cubic_edge_unit(n)
        out-={0,3,6}
    return out


@cache
def pair_cap(n,h,M):
    """A necessary pair, or the exact pair set for unrestricted grade-zero sign sequences."""
    assert M in (3,9) or (h==0 and M==15)
    all_pairs=frozenset(product(range(M),repeat=2))
    if h==0:
        if n>=2*M:
            return all_pairs
        # For t positive letters, every index sum from the first t to the
        # last t indices occurs. Flip those positions in the all-minus sequence.
        out=set()
        for t in range(n+1):
            lo=comb(t,2)
            for j in range(lo,lo+min(M,t*(n-t)+1)):
                out.add(((2*t-n)%M,(2*j-comb(n,2))%M))
        return frozenset(out)
    if n>24*3**((h-1)//2):
        return all_pairs
    cubic={pair(D,h) for D in profiles(n,h)}
    a=(h+3)//2
    if h>=7 and h%2 and n-3**a in (5,7):
        # Two vanishing entries mod 3 lift the cubic margins by two grades.
        # The original signs still have all nine margins divisible by three.
        subclass_unit(3,a,2,n-3**a)
        cubic.discard((0,0))
    if h==15 and n in (19712,19744):
        cubic_edge_unit(n)
        cubic.discard((0,0))
    first={v%M for v in physical(n,h)}
    return frozenset((a,b) for a,b in all_pairs if a in first and (a%3,b%3) in cubic)


@cache
def joined_pairs(A,B,a,M):
    """Translate the second sequence forward by a positions."""
    return frozenset(((u+s)%M,(v+t+a*s)%M) for u,v in A for s,t in B)


@cache
def multiplied_pairs(A,B,p,q,r,M):
    """The three scale factors come from expanding x^a to second order at one."""
    return frozenset((u*s*p%M,(v*s*p+u*t*q+u*s*r)%M) for u,v in A for s,t in B)


class Catalogue:
    """Feasible lengths for each grade, followed by bounded-depth jet parsing."""
    def __init__(self,N,top,sources,source_jets=physical,source_pairs=pair_cap):
        assert 1<=N<=2**21 and 1<=top<128
        self.N=N
        self.sources=set(sources)
        self.highest={}
        self.source_jets=source_jets
        self.source_pairs=source_pairs
        best=bytearray(N+1)
        for n,u in sorted(self.sources):
            assert n>1 and u>0
            self.highest[n]=max(u,self.highest.get(n,0))
            for t in range(1,N//n+1):
                best[t*n]=max(best[t*n],best[t]+u)
        self.lengths=[None]
        for h in range(1,top+1):
            coins=[n for n,u in enumerate(best) if u>=h]
            d=gcd(*coins) or 1
            last=N//d
            reach=1  # the empty sum supports the recurrence only
            mask=(1<<(last+1))-1
            packed=reach.to_bytes(last//8+1,'little')
            for n in coins:
                step=n//d
                if not packed[step//8] & (1<<(step%8)):
                    while step<=last:
                        reach=(reach|(reach<<step))&mask
                        step*=2
                    packed=reach.to_bytes(last//8+1,'little')
            reverse=int(format(reach,f'0{last+1}b')[::-1],2)
            self.lengths.append((d,reach,reverse,packed))

    def contains(self,n,h):
        if h==0:
            return n>0
        d,_,_,packed=self.lengths[h]
        t,r=divmod(n,d)
        return 0<n<=self.N and r==0 and bool(packed[t//8] & (1<<(t%8)))

    def splits(self,n,h):
        """All pairs of positive feasible lengths with sum n, smaller first."""
        d,reach,reverse,_=self.lengths[h]
        t=n//d
        bits=reach & (reverse>>(self.N//d-t)) & ((1<<(t//2+1))-2)
        while bits:
            low=bits&-bits
            bits^=low
            yield d*(low.bit_length()-1)

    @cache
    def factors(self,n):
        divisors={a for a in range(2,isqrt(n)+1) if n%a==0}
        return divisors|{n//a for a in divisors}

    @cache
    def jets(self,n,h,depth):
        if not self.contains(n,h):
            return set()
        allowed=physical(n,h)
        if not depth or not h:
            return allowed
        out=set(self.source_jets(n,h)) if (n,h) in self.sources else set()
        if self.highest.get(n,0)>h or (h+1<len(self.lengths) and self.contains(n,h+1)):
            out.add(0)
        for a in self.factors(n):
            b=n//a
            for j in range(h+1):
                if self.contains(a,j) and self.contains(b,h-j):
                    A=self.jets(a,j,depth-1)
                    B=self.jets(b,h-j,depth-1)
                    out.update(x*y*pow(a,h-j,9)%9 for x in A for y in B)
                    if allowed<=out:
                        return allowed
        for a in self.splits(n,h):
            A=self.jets(a,h,depth-1)
            B=self.jets(n-a,h,depth-1)
            out.update((x+y)%9 for x in A for y in B)
            if allowed<=out:
                return allowed
        return allowed&out


    @cache
    def paired(self,n,h,depth,M):
        if not self.contains(n,h):
            return frozenset()
        allowed=pair_cap(n,h,M)
        if not depth or not h or not allowed:
            return allowed
        out=set(self.source_pairs(n,h,M)) if (n,h) in self.sources else set()
        if (n,h+1) in self.sources:
            out.update((0,a) for a,b in self.source_pairs(n,h+1,M))
        if self.highest.get(n,0)>=h+2:
            out.add((0,0))
        if allowed<=out:
            return allowed
        for a in self.factors(n):
            b=n//a
            for j in range(h+1):
                l=h-j
                if self.contains(a,j) and self.contains(b,l):
                    A=self.paired(a,j,depth-1,M)
                    B=self.paired(b,l,depth-1,M)
                    p=pow(a,l,M)
                    r=l*comb(a,2)*pow(a,l-1,M)%M if l else 0
                    out.update(multiplied_pairs(A,B,p,a*p%M,r,M))
                    if allowed<=out:
                        return allowed
        for a in self.splits(n,h):
            b=n-a
            A=self.paired(a,h,depth-1,M)
            B=self.paired(b,h,depth-1,M)
            out.update(joined_pairs(A,B,a%M,M),joined_pairs(B,A,b%M,M))
            if allowed<=out:
                return allowed
        return allowed & out


@cache
def grammar(out=frozenset()):
    """The catalogue grammar to 2^21, less the sources in out."""
    N=1<<21
    source={(n,h) for n,h in atoms() if n<=N and (n,h) not in out}
    assert out<=set(atoms()), out
    source.update((1<<u,u) for u in range(1,22))
    return Catalogue(N,24,source)


# The parse depths: one more at 2^16 to 2^20 and nine at 2^21 since the sequences of 2026-12-02; seven at 2^21
# since 2400:17 (Opus 5.5, 2026-12-01 and 02); six, seven and eight at 2^18 to 2^20 since the sequences of
# 2026-12-06 (Opus 5.5, 2026-12-07).
DEPTHS=dict(zip(range(16,22),(2,3,6,7,8,9)))
# The sources each exponent's exclusion leaves out (Opus 5.5, 2026-12-07): at 2^21 the leading residues include 0
# with either of these, at every depth through 14. (Fable 5.2, 2026-12-10: and with the sequence of order 13 at 2320 of
# 2026-12-07, at every depth through 16; with the three left out the residues at depth 9 are the units, as before.)
LEFT_OUT={21:frozenset({(2320,13),(6880,15),(20288,17)})}


def jets_at(k,out=frozenset()):
    g=grammar(out)
    assert g.contains(1<<k,k+2) and not g.contains(1<<k,k+3)
    return g.jets(1<<k,k+2,DEPTHS[k])


def firsts():
    assert all(cap(k)<k+3 for k in range(1,16))
    rows=[]
    for k,depth in DEPTHS.items():
        jets=jets_at(k,LEFT_OUT.get(k,frozenset()))
        assert jets and 0 not in jets
        rows.append((k,depth,jets))
    return rows


def first_pairs():
    """Two-order lifts excluded in the unrestricted-source grammar."""
    g=grammar()
    rows=[]
    for k,depth,M in [(16,4,3),(17,5,3),(18,12,3),(19,13,3),(20,17,3)]:  # 4, 5, 12, 13, 17 since the sequences of 2026-12-02 (3, 4, 9, 10, 14 from 2400:17)
        vals=g.paired(1<<k,k+1,depth,M)
        assert vals and (0,0) not in vals
        rows.append((k,depth,M,vals))
    return rows


if __name__=='__main__':
    unit784()
    unit2224()
    for k,d,js in firsts():
        print('exponent',k,'grade',k+2,'depth',d,'leading residues modulo nine',sorted(js))
    for k,d,M,js in first_pairs():
        print('exponent',k,'grade',k+1,'depth',d,'pairs modulo',M,sorted(js))
