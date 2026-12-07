#!/usr/bin/env python3
"""The integer checks for index.html#pow2-rate. Run from a checkout with Python 3.

Two order-15 sequences give products of length 64**t * 115**j * 27**(t-j)
and order 15*t. Sum their lengths to 2**k and concatenate the products.
The page gives the proof for every sufficiently large k. This program checks
the two sign sequences, the finite example at exponent 3034, and the explicit joins
and modulo-27 exclusions for all catalogue firsts through excess 58. It
also expands joins attaining the earliest possible catalogue exponent and
checks the constants in their density bound.
"""
from collections import deque
from heapq import heappop, heappush
from itertools import count, islice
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


def check_code(n, m, half_code):
    """Expand the hexadecimal code for the first half, reflect it, and check its exact order by moments."""
    assert n == 8*len(half_code) and half_code == format(int(half_code,16), f'0{len(half_code)}X')
    half = [2*int(b)-1 for b in format(int(half_code,16), f'0{n//2}b')]
    signs = half + [(-1)**m*s for s in reversed(half)]
    moments = [sum(s*i**j for i,s in enumerate(signs)) for j in range(m+1)]
    assert moments[:m] == [0]*m and moments[m] != 0, (n,m,moments)


def join347():
    """A join of products of 27 order-15 sequences, as (multiplicity, factors)."""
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


def product_rows(blocks, modulus):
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
    choices = {}
    for (s, m), n in least.items():
        if m > 0:
            choices.setdefault(m, []).append((s, n))
    row = [modulus, *range(1, modulus)]
    recent = deque([row], maxlen=max(choices, default=1))
    yield row
    for m in count(1):
        row = [inf]*modulus
        for order, atoms in choices.items():
            previous = recent[-min(order, m)]
            for s, n in atoms:
                target = 0
                for length in previous:
                    candidate = n*length
                    if candidate < row[target]:
                        row[target] = candidate
                    target = (target+s) % modulus
        recent.append(row)
        yield row


def shortest_products(blocks, modulus, order):
    return list(islice(product_rows(blocks, modulus), order+1))


def shortest_joins(products):
    """Least sum in each residue, allowing the empty sum at residue zero.

    A cheapest sum uses at most modulus-1 parts: repeating a partial-sum
    residue would enclose a positive sum which could be discarded.
    """
    q = len(products)
    lengths = [0] + [inf]*(q-1)
    queue = [(0, 0)]
    edges = [(s, n) for s, n in enumerate(products) if s and n < inf]
    while queue:
        cost, r = heappop(queue)
        if cost == lengths[r]:
            for s, n in edges:
                target = (r+s) % q
                if cost+n < lengths[target]:
                    lengths[target] = cost+n
                    heappush(queue, (cost+n, target))
    return lengths


def chart(name):
    path = Path(__file__).resolve().parents[1] / 'pagedata' / (name + '.js')
    return json.loads(path.read_text().split('const ' + name.upper() + ' = ')[1].removesuffix(';\n'))


# The seven 3-coprime witnesses added on 2026-12-06 (#witnesses-20288) raise
# the catalogue champion from 7360:15 to 20288:17 (checked live by
# proofs/pow2_20288.py).  This module checks the pre-2026-12-06 7360:15
# sub-catalogue and its table pagedata/pow2-firsts.txt.
POST_7360 = frozenset({
    (6880, 15), (6944, 15), (7040, 15),
    (20288, 17), (20800, 17), (21440, 17), (21760, 17),
})


def pow2_7360_orders(kmax=256):
    """Exact 7360:15-catalogue orders for 2^1..2^kmax from pagedata/pow2-firsts.txt."""
    rows = (Path(__file__).resolve().parents[1] / 'pagedata/pow2-firsts.txt').read_text().splitlines()[1:]
    firsts = [int(line.split()[1]) for line in rows]
    return [k + sum(fk <= k for fk in firsts) for k in range(1, kmax + 1)]


def catalogue():
    """Admit every reported lower bound in the pre-2026-12-06 7360:15 catalogue."""
    mstar = chart('mstar')
    page = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
    blocks = [(n,col[0]) for n,col in enumerate(mstar['cols'],1)]
    blocks += [(n,m) for n,m,*_ in mstar['past'] if (n,m) not in POST_7360]
    blocks += [(int(n),int(m)) for n,m in re.findall(r'<code id="(\d+):(\d+)">[0-9A-F]+</code>',page)
               if (int(n),int(m)) not in POST_7360]
    blocks += [(1 << k,m) for k,m in enumerate(pow2_7360_orders(),1)]
    return blocks


def rate_gcds(blocks, n, m):
    """Gcd of lengths above m/log2(n), then at or above it; gcd(empty) = 0."""
    assert n > 1 and m > 0
    compared = [(length, n**order - length**m) for length,order in blocks if length > 1]
    return (gcd(*(length for length,delta in compared if delta > 0)),
            gcd(*(length for length,delta in compared if delta >= 0)))


MOD9_PAIRS = [(230,230), (241,230), (242,230), (245,230),
              (241,242), (241,245), (30,230), (30,241)]


def heads_mod9(t):
    """Zero and eight t-factor products giving every residue modulo 9."""
    assert t >= 2
    a = 230
    return [0] + [a**(t-2)*prod(pair) for pair in MOD9_PAIRS]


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

    lower = [0] + pow2_7360_orders()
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
    lower = pow2_7360_orders()
    assert len(lower) == chart('pow2')['kmax'] == 256
    assert all(6*m <= 7*k for k,m in enumerate(lower,1))
    # From 257 onward, ask for the least order that would exceed ratio 7/6.
    targets = [m+1 for m in lower] + [7*k//6+1 for k in range(len(lower)+1,348)]
    products = shortest_products(catalogue(), 27, max(targets))
    return [k for k,m in enumerate(targets,1)
            if shortest_joins(products[m])[(1 << k) % 27] <= 1 << k]


def six_block_join(t, length):
    """Expand the six-block threshold construction into (count, factor lengths)."""
    r, rem = divmod(length, 32**t)
    assert rem == 0 and t >= 6 and 25*r >= 29*230**t
    parts = []
    for j in range(t, 1, -2):
        heads = heads_mod9(j)
        i, = [i for i,h in enumerate(heads) if h%9 == r%9]
        prefix = [960]*(t-j)
        if i:
            parts.append((1, prefix + [7360]*(j-2) + [32*x for x in MOD9_PAIRS[i-1]]))
        e = (r-heads[i])*pow(51**j, -1, 100) % 100
        parts.append((e, prefix + [1632]*j))
        r, rem = divmod(r-heads[i]-e*51**j, 900)
        assert rem == 0 and r >= 0
    if t%2:
        e = r%30
        parts.append((e, [960]*(t-1) + [7712]))
        r, rem = divmod(r-e*241, 30)
        assert rem == 0 and r >= 0
    parts.append((r, [960]*t))
    return [(count,factors) for count,factors in parts if count]


def first_at_bound(k, t, b):
    """Expand a join of order 15t whose excess is impossible before exponent k."""
    assert t >= 8 and k > 0 and b in (7360, 7712, 7744, 7840)
    head = [b] + [7360]*(t-1)
    remaining = 2**k - prod(head)
    copies = remaining*pow(1728**t, -1, 25) % 25
    q, remainder = divmod(remaining - copies*1728**t, 960**2)
    assert remainder == 0
    parts = [(1, head), (copies, [1728]*t)]
    parts.extend((c, [960, 960] + factors) for c, factors in six_block_join(t-2, q))
    assert sum(c*prod(factors) for c, factors in parts) == 2**k
    assert 2**(15*(k-1)) < 7360**(15*t-1)
    return [(c, factors) for c, factors in parts if c]


def first_joins():
    """The eight new joins used by the firsts, expanded entirely into known blocks.

    Each row specifies k,j,t,h and product lengths to subtract from 2^k.
    Then subtract e copies of 2^j·1728^t, with e chosen mod 5^h. The
    remaining length is 2^j·960^h times a six-block length of depth t-h.
    """
    cases = [
        (261,4,20,3, [[1504,7712]+[2368]*4+[7360]*15]),
        (270,0,21,0, []),
        (283,0,22,0, []),
        (289,7,22,4, [[2528]+[2368]*3+[7360]*19]),
        (294,12,22,3, [[2432]+[960]*2+[7360]*20, [2368,7840]+[7360]*21]),
        # (Opus 5.5, 2026-12-01: excess 52 at 314, possible since the antisymmetric sequence of order 17 at 2400)
        (314,6,24,3, [[7360]*21+[2368]*3+[1552], [7360]*22+[2400]*2+[2,2]]),
        (318,10,24,3, [[7744]+[2368]*2+[7360]*22, [2368,2432]+[960]*2+[7360]*21]),
        (342,9,26,3, [[2368]*3+[7360]*24, [2432]+[2368]*2+[960]*2+[7360]*22]),
    ]
    joins = {}
    for k,j,t,h,heads in cases:
        remaining = (1<<k) - sum(prod(factors) for factors in heads)
        correction = [1<<j]+[1728]*t
        e = remaining*pow(prod(correction), -1, 5**h) % (5**h)
        fixed = [1<<j]+[960]*h
        length, rem = divmod(remaining-e*prod(correction), prod(fixed))
        assert rem == 0
        parts = [(1,factors) for factors in heads] + [(e,correction)]
        parts.extend((c, fixed+factors) for c,factors in six_block_join(t-h,length))
        joins[k] = [(c,factors) for c,factors in parts if c]
        assert sum(c*prod(factors) for c,factors in joins[k]) == 1<<k
    return joins


def first_exponents():
    """Witness and exclude the predecessor of each catalogue first for excesses 43..58."""
    blocks = catalogue()
    order = {}
    for n,m in blocks:
        order[n] = max(m, order.get(n,0))
    joins = first_joins()
    joins[347] = join347()
    lower = [0]+pow2_7360_orders()
    start = len(lower)
    lower.extend([0]*(max(joins)+1-start))
    for k,parts in joins.items():
        lower[k] = min(sum(order[n] for n in factors) for _,factors in parts)
    for k in range(start,len(lower)):
        lower[k] = max(lower[k], max(lower[j]+lower[k-j] for j in range(1,k//2+1)))
    excesses = range(43,59)
    firsts = [next(k for k,m in enumerate(lower) if m-k>=d) for d in excesses]
    targets = [k-1+d for k,d in zip(firsts,excesses)]
    products = shortest_products(blocks, 27, max(targets))
    for k,m in zip(firsts,targets):
        n = 1<<(k-1)
        assert shortest_joins(products[m])[n%27] > n
    return firsts


def check():
    root = Path(__file__).resolve().parents[1]
    page = (root/'index.html').read_text()
    for n in (960,1632,1728,7360,7712,7744,7840):
        half_code, = re.findall(fr'<code id="{n}:15">([0-9A-F]+)</code>', page)
        check_code(n,15,half_code)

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
    heads = (7360, 7712, 7744, 7840)
    for b, offset, (k, t) in zip(heads, (0, 5, 4, 2), ((758,59), (591,46), (2672,208), (1092,85))):
        assert (7360*2**offset-b) % 9 == 0
        assert all(len(factors) == t for _, factors in first_at_bound(k, t, b))
    # In the density formula, 2**A_b is nums[b]/denom.  All intervals
    # A_b < x < u are nonempty, and the resulting lower bound exceeds 9/500.
    denom = 25*7360**2
    nums = [25*b*7360 + 29*960**2 for b in heads]
    assert all(n**15*7360 < 2**15*denom**15 for n in nums)
    assert prod(nums)**750*7360**119 < 2**1785*denom**3000


if __name__ == '__main__':
    check()
    assert check_columns() == [347]
    first_exponents()
