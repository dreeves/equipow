#!/usr/bin/env python3
"""The integer checks for index.html#pow2-rate. Run from a checkout with Python 3.

The catalogue's champion is its length n prime to 3 with the most order per bit,
m/log2(n): 20288:17 since 2026-12-06 (7360:15 from 2026-11-23). A few sequences
of the champion's order, its seeds, give products of every length that is a
large multiple of a power of two (CONSTRUCTIONS: one entry per champion, so the
same code checks the older page's numbers on its data). This program checks the
seeds' codes, the coin example, the thresholds, the table that gives order at
least floor(alpha k)-gap at every exponent, the optimality of every column of
Figure 2, the next-best length, the approximations of the liminf argument and
the joins whose excess first occurs at the earliest possible exponent.
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from functools import cache, cmp_to_key
from heapq import heappop, heappush
from itertools import count, islice
from math import gcd, inf, prod
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]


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


def fills(a, b, t, amount):
    """Whether coefficients(a, b, t, amount) has no negative digit: once the amount left is negative it stays so."""
    for j in range(t, 0, -1):
        power = a**j
        amount -= amount * pow(power, -1, b) % b * power
        if amount < 0:
            return False
        amount //= b
    return True


def check_code(n, m, half_code):
    """Expand the hexadecimal code for the first half, reflect it, and check its exact order by moments."""
    assert n == 8*len(half_code) and half_code == format(int(half_code,16), f'0{len(half_code)}X')
    half = [2*int(b)-1 for b in format(int(half_code,16), f'0{n//2}b')]
    signs = half + [(-1)**m*s for s in reversed(half)]
    moments = [sum(s*i**j for i,s in enumerate(signs)) for j in range(m+1)]
    assert moments[:m] == [0]*m and moments[m] != 0, (n,m,moments)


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
    path = ROOT / 'pagedata' / (name + '.js')
    return json.loads(path.read_text().split('const ' + name.upper() + ' = ')[1].removesuffix(';\n'))


def page_codes():
    """Every published half-code, by (length, order)."""
    codes = {}
    for n, m, code in re.findall(r'<code id="(\d+):(\d+)">([0-9A-F]+)</code>', (ROOT/'index.html').read_text()):
        codes.setdefault((int(n), int(m)), []).append(code)
    return codes


def catalogue():
    """Admit every reported lower bound in both charts and every longer sequence on the page."""
    mstar, pow2 = chart('mstar'), chart('pow2')
    blocks = [(n,col[0]) for n,col in enumerate(mstar['cols'],1)]
    blocks += [(n,m) for n,m,*_ in mstar['past']]
    blocks += list(page_codes())
    blocks += [(1 << k,col[0]) for k,col in enumerate(pow2['cols'],1)]
    return blocks


def v2(n):
    assert n > 0
    return (n & -n).bit_length() - 1


def faster(a, b):
    """Compare lengths with orders, (n, m), by order per bit: positive when a has more."""
    (n, m), (n2, m2) = a, b
    return (n2**m > n**m2) - (n2**m < n**m2)


def champion(blocks):
    """The catalogued length n > 1 prime to 3 with the most order per bit; among powers of it, the least."""
    candidates = [(n, m) for n, m in blocks if n > 1 and n % 3 and m > 0]
    best = max(candidates, key=cmp_to_key(faster))
    return min(b for b in candidates if faster(b, best) == 0)


def runner_up(blocks):
    """Among lengths prime to 3 other than the champion's powers, the least penalty n/N^(m/M) over the champion
    N:M: the length that the sharpness argument compares with."""
    N, M = champion(blocks)
    rest = [(n, m) for n, m in blocks if n > 1 and n % 3 and n**M != N**m]
    # n^M N^m2 < n2^M N^m: (n, m) has the smaller penalty.
    least = lambda a, b: (a[0]**M*N**b[1] > b[0]**M*N**a[1]) - (a[0]**M*N**b[1] < b[0]**M*N**a[1])
    return min(rest, key=cmp_to_key(least))


def rate_gcds(blocks, n, m):
    """Gcd of lengths above m/log2(n), then at or above it; gcd(empty) = 0."""
    assert n > 1 and m > 0
    compared = [(length, n**order - length**m) for length,order in blocks if length > 1]
    return (gcd(*(length for length,delta in compared if delta > 0)),
            gcd(*(length for length,delta in compared if delta >= 0)))


@dataclass(frozen=True)
class Seeds:
    """A construction from seeds: sequences of the champion's order whose lengths are 2**shift times the
    normalized lengths in seeds. heads[i] lists pairs of seeds, a head being the sum of their products times
    a**(t-2) (a the champion's normalized length), so that 0 and the heads meet every class modulo 9.
    corrector**t is divisible by 9 and prime to 10. pair is a seed of normalized length 30, odd a seed
    prime to 30. Every R >= threshold*a**t is then a sum of products of t normalized seeds when t >= depth.
    absorber is a length of the champion's order with one factor 3, companion one of 2**shift times an odd
    multiple of 3 prime to 5; coin gives the two lengths of the coin lemma (shorter first) and spread the
    lengths for the first-density bound; products gives a seed that is a product of catalogued sequences,
    with its factors."""
    champion: tuple
    shift: int
    seeds: tuple
    heads: tuple
    corrector: int
    pair: int
    odd: int
    threshold: Fraction
    depth: int
    absorber: int
    companion: int
    coin: tuple
    spread: tuple
    products: tuple = ()


CONSTRUCTIONS = {seeds.champion: seeds for seeds in (
    # Astra's, 2026-11-29/30: 960, 1632, 7360, 7712, 7744, 7840 over 32.
    Seeds((7360, 15), 5, (30, 51, 230, 241, 242, 245),
          (((230,230),), ((241,230),), ((242,230),), ((245,230),), ((241,242),), ((241,245),), ((30,230),),
           ((30,241),)),
          51, 30, 241, Fraction(29, 25), 6, 960, 1728, (1728, 7360), (7360, 7712, 7744, 7840)),
    # 2026-12-06: 1920, 5568 = 2 x 2784, 20288, 20800, 21760 over 64. 355*317 = 325*317 + 30*317, two products.
    Seeds((20288, 17), 6, (30, 87, 317, 325, 340),
          (((317,317),), ((325,317),), ((325,325),), ((340,317),), ((340,325),), ((30,317),), ((30,325),),
           ((325,317), (30,317))),
          87, 30, 317, Fraction(23, 20), 7, 2400, 5568, (1920, 20288), (20288, 20800, 21760), ((5568, (2, 2784)),)),
)}


@cache
def construction():
    """The construction for the live catalogue's champion."""
    return CONSTRUCTIONS[champion(catalogue())]


def lengths(con):
    """The seeds' lengths, each of the champion's order."""
    return [x << con.shift for x in con.seeds]


def heads(con, t):
    """0 and the eight heads of t factors, one in every class modulo 9."""
    assert t >= 2
    a = con.champion[0] >> con.shift
    return [0] + [a**(t-2)*sum(x*y for x,y in head) for head in con.heads]


def thresholds(con, last):
    """H_t: every integer at least H_t is a sum of products of t normalized seeds."""
    bounds = [0, (con.pair-1)*con.odd]
    for t in range(2, last+1):
        bounds.append(max(heads(con, t)) + 99*con.corrector**t + con.pair**2*bounds[t-2])
    return bounds


def fill(con, t, amount):
    """Expand amount (a multiple of 2**(shift*t), at least threshold*N**t) into (count, factor lengths)."""
    r, rem = divmod(amount, 1 << con.shift*t)
    a, s = con.champion[0] >> con.shift, con.shift
    assert rem == 0 and t >= con.depth and r >= con.threshold*a**t
    parts = []
    for j in range(t, 1, -2):
        values = heads(con, j)
        i, = [i for i,h in enumerate(values) if h%9 == r%9]
        prefix = [con.pair << s]*(t-j)
        if i:
            parts.extend((1, prefix + [a << s]*(j-2) + [x << s, y << s]) for x,y in con.heads[i-1])
        e = (r-values[i])*pow(con.corrector**j, -1, 100) % 100
        parts.append((e, prefix + [con.corrector << s]*j))
        r, rem = divmod(r-values[i]-e*con.corrector**j, con.pair**2)
        assert rem == 0 and r >= 0
    if t%2:
        e = r*pow(con.odd, -1, con.pair) % con.pair
        parts.append((e, [con.pair << s]*(t-1) + [con.odd << s]))
        r, rem = divmod(r-e*con.odd, con.pair)
        assert rem == 0 and r >= 0
    parts.append((r, [con.pair << s]*t))
    parts = [(c, factors) for c, factors in parts if c]
    assert sum(c*prod(factors) for c, factors in parts) == amount
    return parts


def check_thresholds(con):
    """The heads meet every class mod 9, and the threshold holds at depth and depth+1 and then by induction."""
    N, M = con.champion
    a = N >> con.shift
    assert N == a << con.shift and a in con.seeds and gcd(a, 3) == 1
    assert con.pair == 30 and gcd(con.odd, 30) == 1 and con.odd in con.seeds and con.pair in con.seeds
    assert con.corrector**2 % 9 == 0 and gcd(con.corrector, 10) == 1 and con.corrector in con.seeds
    assert all(x in con.seeds and y in con.seeds for head in con.heads for x,y in head)
    for t in range(2, con.depth+3):
        assert {h % 9 for h in heads(con, t)} == set(range(9))
    bounds = thresholds(con, con.depth+1)
    assert all(bounds[t] <= con.threshold*a**t for t in (con.depth, con.depth+1))
    # After division by a**t, the only variable term, 99*(corrector/a)**t, decreases with t: the step
    # from t-2 to t holds at depth+2 and so at every later t.
    t = con.depth+2
    assert max(heads(con, t)) + 99*con.corrector**t + con.pair**2*con.threshold*a**(t-2) <= con.threshold*a**t


def exponent_table(con, lower, gap):
    """For each residue r mod M, the least chart exponent j with lower[j] = u = r mod M and
    (threshold 2^j)^M <= N^(u+gap); None where there is none. lower[0] = 0."""
    N, M = con.champion
    c = con.threshold
    table = []
    for r in range(M):
        js = [j for j, u in enumerate(lower) if u % M == r and (c.numerator*2**j)**M <= c.denominator**M*N**(u+gap)]
        table.append(min(js, default=None))
    return table


def uniform_gap(con):
    """The least gap with an exponent for every residue, its table, and the first exponent from which the
    construction applies; below it, Figure 2's lower bounds are checked against floor(alpha k) - gap."""
    N, M = con.champion
    lower = [0] + [col[0] for col in chart('pow2')['cols']]
    gap = 1
    while None in exponent_table(con, lower, gap):
        gap += 1
    table = exponent_table(con, lower, gap)
    top = max(lower[j] for j in table)
    # From K on, floor(alpha k) - gap - u >= M depth for every u in the table: t >= depth.
    K = next(k for k in count(1) if 2**(M*k) >= N**(top + M*con.depth + gap))
    assert all(N**(lower[k]+gap+1) > 2**(M*k) for k in range(1, K)), 'Figure 2 falls short of the gap'
    return gap, table, K


def lowest(con):
    """The exponents of Figure 2 whose lower bound is floor(alpha k) - gap, and gap: the bound is sharp there,
    since every column is the catalogue's optimum (check_columns)."""
    N, M = con.champion
    gap, _, _ = uniform_gap(con)
    lower = [col[0] for col in chart('pow2')['cols']]
    return [k for k, m in enumerate(lower, 1) if N**(m+gap) <= 2**(M*k)]


def check_sharpness(con):
    """Below (runner-up/N) N^t, the only product prime to 3 with order >= M t is N^t itself."""
    blocks = catalogue()
    N, M = con.champion
    n2, m2 = runner_up(blocks)
    assert n2**M > N**m2
    # n^M = N^m forces n to be a power of N when an odd prime divides N exactly once.
    assert any(N % p == 0 and N % (p*p) for p in range(3, N+1, 2))
    for n, m in blocks:
        assert n % 3 == 0 or n**M == N**m or n**M * N**m2 >= n2**M * N**m, (n, m)
    return n2, m2


def modular_gaps(q=243):
    """The Figure 2 columns at which the least sum of product lengths of one more order, in the class of 2^k mod q,
    does not exceed 2^k: the residue calculation alone does not show them optimal."""
    lower = [col[0] for col in chart('pow2')['cols']]
    targets = [m+1 for m in lower]
    products = shortest_products(catalogue(), q, max(targets))
    return [k for k,m in enumerate(targets,1)
            if shortest_joins(products[m])[(1 << k) % q] <= 1 << k]


def threes(n):
    """The number of factors 3 of n."""
    v = 0
    while n % 3 == 0:
        n, v = n//3, v+1
    return v


def product_lengths(blocks, order, cap, budget=None):
    """Every length up to cap of a product of blocks {length: order} times one Thue-Morse sequence, of order at least
    `order`; with a budget, only the products whose blocks hold at most that many factors 3 in all. A walk over
    multisets of blocks, most order per bit first. A branch stops when the d orders it still lacks cannot fit in
    what is left of cap: they cost a factor of at least 2^d when Thue-Morse is the best left, n^(d/u) when the block
    (n, u) is, compared as integers."""
    faster = cmp_to_key(lambda a, b: (b[0]**a[1] < a[0]**b[1]) - (b[0]**a[1] > a[0]**b[1]))
    ranked = sorted(blocks.items(), key=faster)
    found = set()
    def walk(i, length, got, left):
        j = max(0, order-got)
        while length << j <= cap:
            found.add(length << j)
            j += 1
        for i2 in range(i, len(ranked)):
            n, u = ranked[i2]
            if length*n > cap or threes(n) > left:
                continue
            d = order-got-u
            if d > 0 and ((length*n) << d > cap if n >= 1 << u else n**d*(length*n)**u > cap**u):
                continue
            walk(i2, length*n, got+u, left-threes(n))
    walk(0, 1, 0, cap if budget is None else budget)
    return found


def no_join(k, m, units=1 << 27):
    """No sum of product lengths of order at least m equals 2^k, exactly (Fable 5.2, 2026-12-10, for the columns
    that modular_gaps leaves). 2^k is prime to 3, and a product is prime to 3 only if all its blocks are, so a sum
    has a nonempty multiset of such products, and what is left of 2^k is a multiple of 3 and a sum of products that
    are multiples of 3. For each multiset: nothing left is a join; a rest with fewer factors 3 than every product
    that fits in it is no sum; any other rest is decided by one bit set over those products, in units of their
    greatest common divisor."""
    blocks = {}
    for n, u in catalogue():
        if u > 0 and n != 1 << u:  # Thue-Morse is product_lengths' own factor
            blocks[n] = max(u, blocks.get(n, 0))
    target = 1 << k
    heads = sorted(product_lengths({n: u for n, u in blocks.items() if n % 3}, m, target))
    rests = set()
    def choose(i, total):
        if total and (target-total) % 3 == 0:
            rests.add(target-total)
        for i2 in range(i, len(heads)):
            if total+heads[i2] > target:
                break
            choose(i2, total+heads[i2])
    choose(0, 0)
    for rest in sorted(rests):
        if rest == 0:
            return False
        if not any(c % 3 == 0 for c in product_lengths(blocks, m, rest, threes(rest))):
            continue
        coins = sorted(c for c in product_lengths(blocks, m, rest) if c % 3 == 0)
        unit = 0
        for c in coins:
            unit = gcd(unit, c)
        if rest % unit:
            continue
        goal = rest//unit
        assert goal <= units, ('undecided', k, m)
        reach, mask = 1, (1 << goal+1)-1
        for c in coins:
            step = c//unit
            if reach >> step & 1:
                continue  # a sum of smaller products already
            while step <= goal:
                reach |= reach << step & mask
                step *= 2
        if reach >> goal & 1:
            return False
    return True


def check_columns(q=243):
    """Every Figure 2 column is the catalogue's optimum: one more order needs a least sum above 2^k mod q, or,
    where that least sum fits (modular_gaps), no sum of product lengths of that order is 2^k (no_join). Returns
    the columns that neither test settles."""
    lower = [col[0] for col in chart('pow2')['cols']]
    return [k for k in modular_gaps(q) if not no_join(k, lower[k-1]+1)]


def first_above(numerator, denominator):
    """The first Figure 2 exponent whose order exceeds numerator/denominator times it, and its join."""
    cols = chart('pow2')['cols']
    k = next(k for k, col in enumerate(cols, 1) if denominator*col[0] > numerator*k)
    m, _, (kind, parts), *_ = cols[k-1]
    assert kind == 'joins' and sum(prod(n for n, _ in factors) for factors in parts) == 1 << k
    assert min(sum(u for _, u in factors) for factors in parts) == m
    return k, m, parts


def coin_example(con, numerator=7, denominator=6):
    """The first exponent at which the coin lemma's two sequences alone beat numerator/denominator."""
    short, long_ = con.coin
    M = con.champion[1]
    s = v2(long_)
    assert v2(short) >= s and long_ == con.champion[0]
    a, b = long_ >> s, short >> s
    for k in count(1):
        for t in range(k//s, 0, -1):
            if denominator*M*t <= numerator*k:
                break
            if fills(a, b, t, 2**(k-s*t)):
                digits = coefficients(a, b, t, 2**(k-s*t))
                assert min(digits) >= 0 and sum(d*short**(t-j)*long_**j for j, d in enumerate(digits)) == 2**k
                return k, t


def coin_threshold(con):
    """The integer above (b-1)a/(a-b) for the coin lemma's normalized pair."""
    short, long_ = con.coin
    s = v2(long_)
    a, b = long_ >> s, short >> s
    return (b-1)*a//(a-b) + 1


def approximations(con, depth=2, span=100):
    """Instances of the liminf argument's step for h = 1..depth: one product of the champion's t-th power leaves
    a multiple of 2**(s t) companion**h at least (the coin bound) times companion**h a**(t-h), which the coin lemma
    fills with t-h factors before h more copies of the companion. For each h, among h < t <= h+span with the least
    such k, the t whose k exceeds t log2(N) least."""
    N, M = con.champion
    s = v2(N)
    a, c = N >> s, con.companion >> s
    assert con.companion == c << s and c % 2 and c % 3 == 0 and gcd(a, c) == 1 and c < a
    bound = (c-1)*a//(a-c) + 1
    found = []
    for h in range(1, depth+1):
        modulus = c**h
        best = None
        for t in range(h+1, h+span+1):
            least = a**t + bound*modulus*a**(t-h)
            start = (least-1).bit_length()  # the least e with 2^e >= least
            target = pow(a, t, modulus)
            e = next((e for e in range(start, start+modulus) if pow(2, e, modulus) == target), None)
            # 2^(e+st)/N^t, compared across t by its bits above the leading one
            if e is not None and (best is None or 2**e*best[2]**best[1] < 2**best[3]*a**t):
                best = (h, t, a, e)
        h, t, _, e = best
        digits = coefficients(a, c, t-h, (2**e - a**t)//modulus)
        assert min(digits) >= 0 and (2**e - a**t) % modulus == 0
        assert N**t + c**h*(1 << s*t)*sum(d*c**(t-h-j)*a**j for j, d in enumerate(digits)) == 2**(e+s*t)
        found.append((h, t, e+s*t))
    return found


def five_part(n):
    """The largest power of 5 dividing n."""
    assert n > 0
    p = 1
    while n % (5*p) == 0:
        p *= 5
    return p


def first_at_bound(con, k, t, b):
    """Expand a join of order M t at 2^k from one product b N^(t-1), copies of the companion's t-th power
    (modulo the 5-part of absorber^2) and two absorbers times the construction from seeds, or return None when
    the rest is too small or not divisible."""
    N, M = con.champion
    assert b in con.spread and t >= con.depth+2 and k > 0
    head = [b] + [N]*(t-1)
    divisor = con.absorber**2
    modulus = five_part(divisor)
    remaining = 2**k - prod(head)
    copies = remaining*pow(con.companion**t, -1, modulus) % modulus
    q, remainder = divmod(remaining - copies*con.companion**t, divisor)
    if remainder or q % (1 << con.shift*(t-2)) or q < con.threshold*N**(t-2):
        return None
    parts = [(1, head), (copies, [con.companion]*t)]
    parts.extend((c, [con.absorber]*2 + factors) for c, factors in fill(con, t-2, q))
    assert sum(c*prod(factors) for c, factors in parts) == 2**k
    return [(c, factors) for c, factors in parts if c]


def offset(con, b):
    """c_b in 0..5 with b = N 2^(c_b) modulo 9."""
    N = con.champion[0]
    c, = [c for c in range(6) if (b - N*2**c) % 9 == 0]
    return c


def earliest_firsts(con, last=4096):
    """For each spread length b, the least t at which first_at_bound gives the first of excess M t - k at the
    earliest exponent k = ceil(d/gamma): N^t < 2^k and 2^(M(k-1)) < N^(M t - 1)."""
    N, M = con.champion
    found = []
    for b in con.spread:
        for t in count(con.depth+2):
            k = (N**t).bit_length()  # the least k with 2^k > N^t
            if k > last:
                break
            if 2**(M*(k-1)) < N**(M*t-1) and first_at_bound(con, k, t, b):
                found.append((b, t, k))
                break
    return found


def spread_numbers(con):
    """2^(A_b) = n_b/D for each spread length b: n_b = den b N + num absorber^2 and D = den N^2, with
    threshold = num/den."""
    N, M = con.champion
    num, den = con.threshold.numerator, con.threshold.denominator
    return [den*b*N + num*con.absorber**2 for b in con.spread], den*N**2


def spread_density_above(con, fraction):
    """Whether sum over the spread of (u - A_b), divided by 6(M - log2 N), exceeds fraction, by integers: with
    p/q = fraction and B = len(spread), P^(Mq) N^(Bq-6Mp) < 2^(MqB-6M^2 p) D^(BMq), P the product of the n_b."""
    N, M = con.champion
    nums, D = spread_numbers(con)
    B, p, q = len(nums), fraction.numerator, fraction.denominator
    assert all(n**M*N < 2**M*D**M for n in nums), 'an empty interval'
    assert B*q >= 6*M*p
    return prod(nums)**(M*q)*N**(B*q-6*M*p) < 2**(M*q*B-6*M*M*p)*D**(B*M*q)


def check():
    con = construction()
    N, M = con.champion
    codes = page_codes()
    for n in lengths(con) + [con.absorber, con.companion, *con.coin, *con.spread]:
        for code in codes.get((n, M), []):
            check_code(n, M, code)
    blocks = catalogue()
    orders = {}
    for n, m in blocks:
        orders[n] = max(m, orders.get(n, 0))
    for n, factors in con.products:
        assert prod(factors) == n
        orders[n] = max(orders.get(n, 0), sum(orders[f] for f in factors))
    assert all(orders.get(n, 0) >= M for n in lengths(con) + [con.absorber, con.companion, *con.coin, *con.spread])

    # The coin lemma beats 7/6 for good: N^7 < 2^(6M).
    assert N**7 < 2**(6*M)
    k, t = coin_example(con)
    assert 6*M*t > 7*k

    mstar = chart('mstar')
    bounds = [(n,col[1]) for n,col in enumerate(mstar['cols'],1)]
    assert len(bounds) == mstar['nmax'] >= 4096
    # No true result can move these two gcds. A length faster than the champion is a multiple of 3, since a faster
    # length prime to 3 would be the champion. It is also a multiple of 16, since an order of 8 or more needs that, and
    # an order of at most 7 at such a rate needs n < 60, where every column is settled. The catalogued lengths that
    # beat 2/log2 3, the limit for lengths prime to 3, already have gcd 48, and a champion is a multiple of 16 prime
    # to 3. (Fable 5.2, 2026-12-08: this assertion is back after a day without it. Its removal was S34 of
    # scratch/olddata-20261207/NOTES.md, made as a fix of a wolf-crier; a reviewing sub-agent showed that it was
    # none, scratch/wolf-20261208/agentA/report.txt.)
    assert rate_gcds(blocks, N, M) == (48, 16)
    for n,m in bounds + blocks:
        assert n % 3 == 0 or N**m <= n**M, (n,m)
    check_thresholds(con)
    uniform_gap(con)
    check_sharpness(con)
    approximations(con)
    assert check_columns() == []
    first_above(7, 6)
    assert len({offset(con, b) for b in con.spread}) == len(con.spread)
    assert [b for b, _, _ in earliest_firsts(con)] == list(con.spread)
    assert spread_density_above(con, Fraction(2, 125))
    return con


if __name__ == '__main__':
    check()
