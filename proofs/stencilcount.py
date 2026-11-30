"""Certify a ternary stencil of order r-1 using P binary subset choices.

Equal prime-power class moments force spacing between the candidate Taylor
coefficients. Subtracting lower-degree real polynomials reduces conditional
variance. The page derives the squared norm of the discrete orthogonal weights
and the entropy estimate. All comparisons here round upwards over the integers.
"""
from functools import cache
from math import isqrt

BITS = 65


def ceilbin(n, d=1, e=0):
    """Enclose (n/d)2^e above by a dyadic number with a short mantissa."""
    assert n > 0 and d > 0
    shift = n.bit_length() - d.bit_length() - BITS
    n <<= max(-shift, 0)
    d <<= max(shift, 0)
    return (n + d - 1) // d, e + shift


def mul(a, b):
    return ceilbin(a[0]*b[0], 1, a[1]+b[1])


def powup(a, j):
    z = (1, 0)
    while j:
        if j & 1:
            z = mul(z, a)
        a = mul(a, a)
        j >>= 1
    return z


def norms(n, depth):
    """Upper bounds on binom(n+j,2j+1)/binom(2j,j), by successive ratios."""
    assert 0 <= depth <= n
    x = ceilbin(n)
    for j in range(depth):
        yield x
        k = j+1
        if k < depth:
            x = ceilbin(x[0]*(n-k)*(n+k), 4*(4*k*k-1), x[1])


def factor(x, D):
    # The variance expression is 3/2 + 9N_j/(2D^2). Align the two dyadic
    # exponents before adding, including when the spacing D is very large.
    a, e = x
    low = min(e, 0)
    v = ((3*D*D) << -low) + ((9*a) << (e-low))
    return ceilbin(v, 2*D*D, low)


@cache
def primepart(e):
    """The prime underlying a prime power, or zero at a non-prime-power."""
    assert e >= 2
    p = next((i for i in range(2, isqrt(e)+1) if e%i == 0), e)
    q = e
    while q%p == 0:
        q //= p
    return p if q == 1 else 0


@cache
def levels_for(r):
    """Prime powers through r/2, and a second local coefficient through r/8."""
    return tuple((e, 1 + int(e <= r//8)) for e in range(2, r//2+1) if primepart(e))


def groups(r, P, levels):
    """Yield multiplicity, window length, first and past-last degree, and spacing."""
    layers = dict(levels)
    assert len(layers) == len(levels) and 2 <= r < P
    depth = max(layers.values(), default=0)
    assert depth <= r-1
    D = 1
    for e, t in sorted(layers.items()):
        p = primepart(e)
        assert p and 1 <= t <= (depth if e == p else layers[e//p])
        D *= p**t
        yield e-e//p, (P+e-1)//e, 0, t, 1
    yield 1, P, 0, depth, 1
    yield 1, P, depth, r-1, D


def product_bound(r, P, levels):
    """Enclose two raised to twice the joint entropy bound."""
    b = (1, 0)
    for count, n, first, last, D in groups(r, P, levels):
        for j, x in enumerate(norms(n, last)):
            if j >= first:
                b = mul(b, powup(factor(x, D), count))
    return b


def fits(r, P, levels):
    """True certifies two distinct subsets with equal ordinary moments through r-2."""
    b, e = product_bound(r, P, levels)
    return b.bit_length()+e <= 2*P
