"""Integer examples for the rate at powers of an even base, index.html#prime-rates.

Run python3 -B proofs/primerates.py. The proof bounds the coefficients of an
integer polynomial by its maximum on the unit circle, then uses the existing
sparse reflection construction to replace its odd coefficients by signs.
"""
from functools import cache
from math import comb, isqrt, lcm
from symthreshold import differences


def odd_period(p):
    """The odd part of lcm(1,...,p-1), for an odd prime p."""
    assert p>=3 and all(p%j for j in range(2,isqrt(p)+1))
    n=lcm(*range(1,p))
    return n//(n&-n)


def kernel(p):
    """The Vandermonde product, omitting a monomial of absolute value one."""
    return differences([j for j in range(1,p) for _ in range(p-j)])


@cache
def cyclotomic(n):
    """Recover Phi_n by exact monic division of x^n-1 by the lower factors."""
    assert n>0
    poly=[-1]+[0]*(n-1)+[1]
    for d in range(1,n):
        if n%d==0:
            f=cyclotomic(d)
            quotient=[0]*(len(poly)-len(f)+1)
            for i in reversed(range(len(quotient))):
                c=poly[i+len(f)-1]
                quotient[i]=c
                for j,a in enumerate(f):
                    poly[i+j]-=c*a
            assert not any(poly)
            poly=quotient
    return tuple(poly)


def prefix(p,v,r):
    """The degree-q·2^v−1 prefix of exact order r and its squared height bound."""
    q=odd_period(p)
    assert v>=1 and r>=v
    b=comb(p,2)
    h=(r-v)//b
    steps=tuple(j for j in range(1,p) for _ in range(h*(p-j)))
    return complete_prefix(q,v,r,steps,p**(p*h))


def complete_prefix(q,v,r,steps,bound):
    """Complete a reciprocal difference product to an all-odd prefix of length q·2^v.

    bound is the squared unit-circle bound for the supplied factors. Each
    missing factor modulo 2 is supplied without changing the required order,
    except for the a additional differences used to reach r.
    """
    M=1<<v
    assert q>0 and q%2 and all(j>=1 and q%(j//(j&-j))==0 for j in steps)
    def weight(e):
        return sum(j&-j for j in steps if j%e==0)
    a=r-len(steps)
    D=M-1-weight(1)
    assert a<=D<M
    extra=[1<<j for j in range(v) if D&(1<<j)]
    assert len(extra)<=a
    while len(extra)<a:
        n=max(extra)
        assert n>1
        extra.remove(n)
        extra.extend((n//2,n//2))
    g=differences((*steps,*extra))
    bound*=4**a
    for e in range(3,q+1,2):
        if q%e==0:
            deficit=M-weight(e)
            assert deficit>=0
            f=cyclotomic(e)
            for j in range(deficit.bit_length()):
                if deficit&(1<<j):
                    # Multiply by Phi_e(x^(2^j)), retaining the zero slots.
                    shift=1<<j
                    result=[0]*(len(g)+(len(f)-1)*shift)
                    for i,c in enumerate(f):
                        if c:
                            for k,z in enumerate(g):
                                result[i*shift+k]+=c*z
                    g=tuple(result)
                    bound*=sum(map(abs,f))**2
    assert len(g)==q*M
    return g,bound


if __name__=='__main__':
    for p,v,r in ((3,4,11),(5,5,15),(5,6,27),(7,7,30)):
        g,squared=prefix(p,v,r)
        height=max(map(abs,g))
        assert height**2<=squared and all(z%2 for z in g)
        print(f'p={p}, order {r}, length {len(g)}, largest absolute coefficient {height}.')
