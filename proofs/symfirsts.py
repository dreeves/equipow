"""Check the centered sequences in index.html#symfirsts using Python 3.

Each JSON row gives exponents, a side-order discount, a center product,
side products with multiplicities, and an optional remainder [h,b,u] that
firstdensity.complete fills with products of the construction from seeds.
A product [a,[length,order],...] contains the listed factors together with
a+floor(requested_order/M) copies of the catalogue champion N:M (20288:17).
Run python3 -B proofs/symfirsts.py from any directory.
"""
from functools import cache
from math import prod
from pathlib import Path
import json

from catalogue_cancellation import codes
from firstdensity import base_blocks, complete
from pow2rate import construction, lengths
from sharpdyadic import certified_length
from symcenters import coefficients

ROOT = Path(__file__).resolve().parents[1]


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
def power(n,j):
    return n**j


def factorization(factors,order):
    N,M = construction().champion
    offset,*rest = factors
    copies = order//M+offset
    assert copies>=0
    for n,u in rest:
        check_atom(n,u)
    return power(N,copies)*prod(n for n,u in rest),M*copies+sum(u for n,u in rest)


@cache
def seed_orders():
    """Exact orders of the construction's lengths, each checked from its codes: the seeds (a product seed by its
    factors), the absorber and the companion."""
    con = construction()
    N,M = con.champion
    rows = dict(con.products)
    for n in {*lengths(con),con.absorber,con.companion}:
        factors = rows.get(n,(n,))
        orders = [M] if factors==(n,) else [f.bit_length()-1 if f&(f-1)==0 else max(u for f2,u in codes() if f2==f)
                                           for f in factors]
        assert prod(factors)==n and sum(orders)==M, n
        for f,u in zip(factors,orders):
            check_atom(f,u)
    return {n:M for n in {*lengths(con),con.absorber,con.companion,N}}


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
        N,M = construction().champion
        t,j = divmod(p,M)
        assert 1<=h<=t and u>=j
        check_atom(b,u)
        parts = complete(construction(),left,p,h,b)
        assert parts, (k,m)
        orders = seed_orders()|{b:u}
        for count,factors in parts:
            # The one factor outside the table is the power of two 2^J, Thue–Morse of order J.
            v = sum(orders[f] if f in orders else f.bit_length()-1 for f in factors)
            assert count>0 and v>=p and all(f in orders or f&(f-1)==0 for f in factors)
            left -= count*prod(factors)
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
    seed_orders()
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
