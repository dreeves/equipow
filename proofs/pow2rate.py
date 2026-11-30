#!/usr/bin/env python3
"""The integer checks for index.html#pow2-rate. Run from a checkout with Python 3.

Two order-15 sequences give products of length 64**t * 115**j * 27**(t-j)
and order 15*t. Sum their lengths to 2**k and concatenate the products.
The page gives the proof for every sufficiently large k. This program checks
the words, the finite constructions at exponents 347 and 3034, and the
modulo-27 certificate for the construction rules through exponent 347.
"""
from math import gcd, inf, prod
from pathlib import Path
import json
import re


def coefficients(a, b, t, amount):
    """Write amount as sum(d[j]*a**j*b**(t-j)), with 0 <= d[1..t] < b.

    The leading digits are forced successively modulo b. A negative d[0]
    certifies that no nonnegative representation exists: any b copies of
    the j-th coin can be carried into a copies of the (j-1)-th coin.
    """
    assert a > b > 1 and gcd(a,b) == 1 and t >= 1 and amount >= 0
    digits = []
    for j in range(t, 0, -1):
        power = a**j
        digit = amount * pow(power, -1, b) % b
        amount, remainder = divmod(amount-digit*power,b)
        assert remainder == 0
        digits.append(digit)
    return [amount, *reversed(digits)]


def check_word(n, m, word):
    """Expand the hex half-word, reflect it, and check its exact order by moments."""
    assert n == 8*len(word) and word == format(int(word,16), f'0{len(word)}X')
    half = [2*int(b)-1 for b in format(int(word,16), f'0{n//2}b')]
    signs = half + [(-1)**m*s for s in reversed(half)]
    moments = [sum(s*i**j for i,s in enumerate(signs)) for j in range(m+1)]
    assert moments[:m] == [0]*m and moments[m] != 0, (n,m,moments)


def join347():
    """A join of products of 27 order-15 words, as (multiplicity, factors)."""
    join = [(1, [7712] + [n]*26) for n in (7360, 1728)]
    amount, rem = divmod(2**347 - sum(prod(w) for _,w in join), 64**27)
    assert rem == 0
    for j in range(27, 0, -1):
        # 115 is divisible by 5, and 27 by 3. The two digits independently
        # cancel the residue modulo 3 and modulo 5 before division by 15.
        d = amount * pow(115**j, -1, 3) % 3
        e = amount * pow(27**j, -1, 5) % 5
        join.extend((count, [960]*(27-j) + [n]*j)
                    for count,n in ((d,7360), (e,1728)) if count)
        amount, rem = divmod(amount - d*115**j - e*27**j, 15)
        assert rem == 0 and amount >= 0
    join.append((amount, [960]*27))
    assert sum(count*prod(w) for count,w in join) == 2**347
    return join


def shortest_products(blocks, modulus, order):
    """P[m][s]: least product of guaranteed order >= m congruent to s.

    Zero-order factors of every positive length are admitted. For m > 0,
    remove a positive-order factor and enumerate the residue of the rest.
    Two equal-order factors of the same residue need only the shorter length.
    """
    least = {}
    for n,m in blocks:
        assert n > 0 and m >= 0
        key = n % modulus, m
        least[key] = min(n, least.get(key, n))
    choices = [[] for _ in range(modulus)]
    for (s,m),n in least.items():
        if m > 0:
            for r in range(modulus):
                choices[s*r % modulus].append((n,m,r))
    products = [[modulus, *range(1, modulus)]]
    for m in range(1, order+1):
        products.append([min((n*products[max(0,m-j)][r] for n,j,r in choices[s]), default=inf)
                         for s in range(modulus)])
    return products


def shortest_joins(products):
    """Least sum in each residue, allowing the empty sum at residue zero.

    A cheapest sum uses at most modulus-1 parts: repeating a partial-sum
    residue would enclose a positive sum which could be discarded.
    """
    q = len(products)
    lengths = [0] + [inf]*(q-1)
    for _ in range(q-1):
        lengths = [min(lengths[r], min(n + lengths[(r-s) % q]
                                       for s,n in enumerate(products))) for r in range(q)]
    return lengths


def chart(name):
    path = Path(__file__).resolve().parents[1] / 'pagedata' / (name + '.js')
    return json.loads(path.read_text().split('const ' + name.upper() + ' = ')[1].removesuffix(';\n'))


def catalogue():
    """Admit every reported lower bound in both charts and every longer page word."""
    mstar, pow2 = chart('mstar'), chart('pow2')
    page = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
    blocks = [(n,col[0]) for n,col in enumerate(mstar['cols'],1)]
    blocks += [(n,m) for n,m,*_ in mstar['past']]
    blocks += [(int(n),int(m)) for n,m in re.findall(r'<code id="(\d+):(\d+)">[0-9A-F]+</code>',page)]
    blocks += [(1 << k,col[0]) for k,col in enumerate(pow2['cols'],1)]
    return blocks


def rate_gcds(blocks, n, m):
    """Gcd of lengths above m/log2(n), then at or above it; gcd(empty) = 0."""
    assert n > 1 and m > 0
    compared = [(length, n**order - length**m) for length,order in blocks if length > 1]
    return (gcd(*(length for length,delta in compared if delta > 0)),
            gcd(*(length for length,delta in compared if delta >= 0)))


def heads_mod9(t):
    """Zero and eight t-factor products giving every residue modulo 9."""
    assert t >= 2
    a = 230
    return [a**(t-2)*v for v in (0, a*a, 241*a, 242*a, 245*a,
                                  241*242, 241*245, 30*a, 30*241)]


def check_uniform_bound():
    """The explicit lower floor(15k/log2(7360))-1 at every exponent k."""
    a = 230
    assert pow(a,6,9) == 1 and gcd(51,100) == 1 and 51**2 % 9 == 0 and 241 % 30 == 1
    for t in range(2,8):
        heads = heads_mod9(t)
        assert {v%9 for v in heads} == set(range(9)) and max(heads) == 241*245*a**(t-2)
    bounds = [0, 29*245]
    for t in range(2,8):
        bounds.append(max(heads_mod9(t)) + 99*51**t + 900*bounds[t-2])
    assert all(25*bounds[t] <= 29*a**t for t in (6,7))
    # After division by a**t, the only variable term decreases with t.
    assert 25*(241*245*a**6 + 99*51**8) + 29*900*a**6 <= 29*a**8

    lower = [0] + [col[0] for col in chart('pow2')['cols']]
    exponents = [0,1,2,3,4,69,70,45,46,34,22,10,62,37,38]
    for r,j in enumerate(exponents):
        u = lower[j]
        assert u%15 == r and u <= 81 and (29*2**j)**15 <= 25**15*7360**(u+1)
    assert 2**(15*148) >= 7360**172
    assert all(2**(15*k) < 7360**(lower[k]+2) for k in range(1,148))


def check_sharpness():
    """The next positive length penalty among atoms prime to 3 occurs at 7712."""
    blocks = catalogue()
    assert (7712,15) in blocks and 7360 % 3 == 1 and 7360 % 25 == 10
    for n,m in blocks:
        assert (n%3 == 0 or n**15 == 7360**m or
                (n*7360)**15 >= 7712**15 * 7360**m), (n,m)
    assert 7712**15 < 7360**16 and 29**15 < 25**15*7360


def check_approximation():
    """After one large product, remove h short factors from every remaining product."""
    for h,t,k in ((2,12,156), (3,34079,437762)):
        modulus = 27**h
        period = 2*(modulus//3)
        assert pow(2,period,modulus) == pow(115,period,modulus) == 1
        tail, rem = divmod(2**(k-6*t)-115**t, modulus)
        assert rem == 0 and tail >= 34*115**(t-h)


def check_columns():
    pow2 = chart('pow2')
    lower = [col[0] for col in pow2['cols']]
    assert len(lower) == pow2['kmax'] == 256
    assert all(6*m <= 7*k for k,m in enumerate(lower,1))
    # From 257 onward, ask for the least order that would exceed ratio 7/6.
    targets = [m+1 for m in lower] + [7*k//6+1 for k in range(len(lower)+1,348)]
    products = shortest_products(catalogue(), 27, max(targets))
    return [k for k,m in enumerate(targets,1)
            if shortest_joins(products[m])[(1 << k) % 27] <= 1 << k]


def check():
    root = Path(__file__).resolve().parents[1]
    page = (root/'index.html').read_text()
    for n in (960,1632,1728,7360,7712,7744,7840):
        word, = re.findall(fr'<code id="{n}:15">([0-9A-F]+)</code>', page)
        check_word(n,15,word)

    assert 1728 == 64*27 and 7360 == 64*115 and 7360**7 < 2**90
    assert 1728**2 < 3**15  # The second block is shorter in the transfer for every 3-coprime length.
    t, k = 236, 3034
    d = coefficients(115,27,t,1 << (k-6*t))
    assert min(d) >= 0 and sum(x * 1728**(t-j)*7360**j for j,x in enumerate(d)) == 2**k
    assert t*15 == 3540 and 6*t*15 > 7*k
    join347()
    assert 6*405 > 7*347

    mstar = chart('mstar')
    bounds = [(n,col[1]) for n,col in enumerate(mstar['cols'],1)]
    assert len(bounds) == mstar['nmax'] >= 4096
    blocks = catalogue()
    assert (7360,15) in blocks
    assert rate_gcds(blocks, 7360, 15) == (48, 16)
    for n,m in bounds + blocks:
        assert n % 3 == 0 or 7360**m <= n**15, (n,m)
    check_uniform_bound()
    check_sharpness()
    check_approximation()


if __name__ == '__main__':
    check()
    assert check_columns() == [347]
