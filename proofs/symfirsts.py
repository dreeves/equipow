"""Check the centered sequences in index.html#symfirsts using Python 3.

Each JSON row gives exponents, a side-order discount, a center product,
side products with multiplicities, and an optional six-block remainder.
A product [a,[length,order],...] contains the listed factors together with
a+floor(requested_order/15) copies of the length-7360 order-15 sequence.
Run python3 -B proofs/symfirsts.py from any directory.
"""
from functools import cache
from math import gcd, inf, prod
from pathlib import Path
import json

from catalogue_cancellation import codes
from firstdensity import base_blocks
from pow2rate import MOD9_PAIRS, heads_mod9, shortest_joins
from sharpdyadic import certified_length
from symcenters import coefficients

ROOT = Path(__file__).resolve().parents[1]
SIX = (960,1632,7360,7712,7744,7840)


def wraps(p,q,m):
    """The three reflected choices when Q is an exact symmetric center."""
    p,q = tuple(p),tuple(q)
    other = tuple((-1)**m*z for z in reversed(p))
    return p+q+other, other+q+p, p+tuple(-z for z in q)+other


@cache
def check_atom(n,u):
    """Read the signed BGPW half and verify all Taylor coefficients through u."""
    assert n>=1 and u>=0
    if u==0 or n==1<<u:
        return  # The all-plus sequence and Thue–Morse respectively.
    records = codes().get((n,u))
    assert records, (n,u)
    for code in records:
        bits = f'{int(code,16):0{4*len(code)}b}'
        assert n%2==0 and len(bits)-3<=n//2<=len(bits)
        assert '1' not in bits[n//2:]
        half = bits[:n//2].encode().translate(bytes.maketrans(b'01',bytes((255,1))))
        other = half[::-1]
        if u%2:
            other = other.translate(bytes.maketrans(bytes((255,1)),bytes((1,255))))
        jet = coefficients(memoryview(half+other).cast('b'),u)
        assert jet[:u]==[0]*u and jet[u]!=0, (n,u)


@cache
def last_digits():
    """Least sums of normalized lengths of individual sequences in each class modulo 30."""
    edges = [inf]*30
    for n in SIX:
        c = n//32
        edges[c%30] = min(c,edges[c%30])
    return shortest_joins(edges)


@cache
def power(n,j):
    return n**j


def six_products(t,length):
    """Yield counts and factorizations as (length,exponent) pairs.

    The mod-9 and mod-100 digits are the six-block construction. At the last
    factor a minimum in the residue mod 30 also accepts short remainders.
    """
    assert t>=0 and length>=0
    r, rem = divmod(length,32**t)
    assert rem==0
    for j in range(t,1,-2):
        heads = heads_mod9(j)
        i, = [i for i,n in enumerate(heads) if n%9==r%9]
        e = (r-heads[i])*pow(51**j,-1,100)%100
        r,rem = divmod(r-heads[i]-e*51**j,900)
        assert r>=0 and rem==0
        if i:
            a,b = MOD9_PAIRS[i-1]
            yield 1,((960,t-j),(7360,j-2),(32*a,1),(32*b,1))
        if e:
            yield e,((960,t-j),(1632,j))
    if t%2:
        small = last_digits()[r%30]
        assert r>=small
        r = (r-small)//30
        while small:
            n = next(n for n in SIX if small-n//32==last_digits()[(small-n//32)%30])
            yield 1,((960,t-1),(n,1))
            small -= n//32
    if r:
        yield r,((960,t),)


def factorization(factors,order):
    offset,*rest = factors
    copies = order//15+offset
    assert copies>=0
    for n,u in rest:
        check_atom(n,u)
    return power(7360,copies)*prod(n for n,u in rest),15*copies+sum(u for n,u in rest)


def check(k,m,drop,center,sides,tail):
    assert k>0 and m>0 and drop in (0,1)
    p = m-drop
    n,u = factorization(center,m)
    assert u==m
    for count,factors in sides:
        a,v = factorization(factors,p)
        assert count>0 and v>=p
        n += 2*count*a
    left,rem = divmod((1<<k)-n,2)
    assert rem==0 and left>=0
    if tail:
        h,b,u = tail
        t,j = divmod(p,15)
        assert 1<=h<=t and u>=j
        check_atom(b,u)
        correction = (1<<j)*power(1728,t)
        modulus = (b//gcd(b,1<<j))*5**h
        e = left*pow(correction,-1,modulus)%modulus
        q,rem = divmod(left-e*correction,b*960**h)
        assert rem==0 and q>=0
        filled = 0
        for count,powers in six_products(t-h,q):
            assert count>0 and sum(v for a,v in powers)==t-h
            assert all(a in SIX and v>=0 for a,v in powers)
            filled += count*prod(power(a,v) for a,v in powers)
        left -= e*correction + b*960**h*filled
    assert left==0, (k,m)


@cache
def firsts():
    lines = (ROOT/'pagedata/pow2-firsts.txt').read_text().splitlines()
    assert lines[0]=='d k'
    pairs = [tuple(map(int,line.split())) for line in lines[1:]]
    assert [d for d,k in pairs]==list(range(1,len(pairs)+1))
    ks = [k for d,k in pairs]
    assert sorted(set(ks))==ks and 0<ks[0]<=ks[-1]<=4096
    return {k:k+d for d,k in pairs}


@cache
def certified():
    # Checking exact order at every primitive atom also justifies the
    # order-raising fold at the exponents between records.
    for n,u in base_blocks():
        check_atom(n,u)
    for n in (*SIX,1728):
        check_atom(n,15)
    data = json.loads(Path(__file__).with_suffix('.json').read_text())
    seen = set()
    for ks,drop,center,sides,tail in data:
        for k in ks:
            assert k not in seen
            check(k,firsts()[k],drop,center,sides,tail)
            seen.add(k)
    return frozenset(seen)


def by_transport():
    """Independently certify additional firsts by an exact-order sequence at half length."""
    return {k for k,m in firsts().items() if k not in certified()
            and (1<<(k-1))>=certified_length(m-1)}


if __name__=='__main__':
    result = certified()
    extra = by_transport()
    missing = sorted(set(firsts())-result-extra)
    print(f'{len(result)} centered and {len(extra)} more by transport at {len(firsts())} catalogue firsts.')
    print(f'Symmetric catalogue optima at {4096-len(missing)} exponents through 4096. Remaining: {missing}.')
