#!/usr/bin/env python3
"""Check the enclosure of the catalogue-first density in index.html#first-frequency.

All inequalities, including the rounded percentage, use rational arithmetic.
The period is certified by the product recurrence, independently of its proof
of eventual stabilization. The empty sum has length zero at residue zero.
Running the checker prints pagedata/pow2-firsts.txt, one (d,k) row per excess.
"""
from collections import deque
from fractions import Fraction
from functools import lru_cache
from math import gcd, prod

from pow2rate import catalogue, chart, check_columns, construction, fill, five_part, product_rows, shortest_joins, v2


def base_blocks():
    """Expand every derived chart atom into joins and products of shorter blocks."""
    data = chart('mstar')
    rows = dict(enumerate(data['cols'], 1)) | {r[0]: r[1:] for r in data['past']}
    kept, derived = {(2, 1)}, set()
    for n, (m, _, reason, _) in rows.items():
        parts = reason[1:]
        if reason[0] in ('join', 'product'):
            assert all(0 < x < n and x in rows for x in parts)
            lengths, orders = (sum, min) if reason[0] == 'join' else (prod, sum)
            assert lengths(parts) == n and orders(rows[x][0] for x in parts) >= m
            derived.add((n, m))
        elif m:
            kept.add((n, m))
    for k, (m, _, reason, _) in enumerate(chart('pow2')['cols'], 1):
        if reason[0] == 'thue-morse':
            assert m == k
        else:
            assert reason[0] == 'joins'
            parts = reason[1]
            assert sum(prod(n for n, _ in factors) for factors in parts) == 2**k
            assert all(sum(u for _, u in factors) >= m for factors in parts)
            assert all(n == 2**u or (n in rows and rows[n][0] >= u)
                       for factors in parts for n, u in factors)
        derived.add((2**k, m))
    return sorted(kept | {(n, m) for n, m in catalogue() if m and (n, m) not in derived})


def stationary_sums(blocks, q, champion):
    """Return normalized least sums s_j(r) and the final order of the period check."""
    N, M = champion
    assert q >= 3 and champion in blocks
    cofactor = q
    while cofactor % 3 == 0:
        cofactor //= 3
    assert cofactor == 1 and all(n % 3 == 0 or n**M >= N**u for n, u in blocks)
    largest = max(u for _, u in blocks)
    history = deque(maxlen=M)
    matches = 0
    for m, row in enumerate(product_rows(blocks, q)):
        if len(history) == M:
            old = history[0]
            equal = all(row[N*r % q] == N*old[r] for r in range(1, q))
            matches = matches+1 if equal else 0
        history.append(row)
        if matches == largest:
            break
    rows = [None]*M
    for order, row in enumerate(history, m-M+1):
        t, j = divmod(order, M)
        scale = N**t
        sums = shortest_joins(row)
        rows[j] = [Fraction(sums[r*scale % q], scale) for r in range(q)]
    return rows, m


def ln_unit(x):
    """Enclose ln(x) on [1,2] by the atanh series and its geometric tail."""
    assert 1 <= x <= 2
    z = (x-1)/(x+1)
    power, total = z, 0
    for j in range(20):
        total += 2*power/(2*j+1)
        power *= z*z
    return total, total + 2*power/(41*(1-z*z))


LN2 = ln_unit(Fraction(2))


@lru_cache(maxsize=8192)
def log_interval(x):
    """Enclose log2(x); a common denominator keeps later summation inexpensive."""
    x = Fraction(x)
    assert x > 0
    k = x.numerator.bit_length()-x.denominator.bit_length()
    if x < Fraction(2)**k:
        k -= 1
    # Bound the argument by dyadics to keep the series' rational powers small.
    grid = 2**52
    scaled = x*grid/Fraction(2)**k
    lo = ln_unit(Fraction(scaled//1, grid))[0]
    hi = ln_unit(Fraction(-(-scaled//1), grid))[1]
    a, b = LN2
    return Fraction((k+lo/b)*grid//1, grid), Fraction(-(-(k+hi/a)*grid//1), grid)


def prefixes(blocks, M):
    """b_j: the shortest catalogued length prime to 3 of order at least j whose odd part is prime to the companion, or 2^j.
    (Fable 5.2, 2026-12-10: prime to the companion since the sequence of order 13 at 2320 = 2^4 5 29: complete() takes
    copies of a product of the companion, 5568 = 2^6 3 29, modulo the odd part of b_j, which needs the two coprime.
    Until then no shortest length shared a prime with it, and b_13 stays 2368.)"""
    companion = construction().companion
    return [min([2**j]+[n for n, u in blocks if n % 3 and u >= j and gcd(n >> v2(n), companion) == 1]) for j in range(M)]


def complete(con, rest, m, h, b):
    """Fill rest at order m = M t + j with products (count, factor lengths), or return None. From the lowest bit up,
    subtract products 2^J absorber^i N^(t-i), i >= h, of valuation J + i v2(absorber) + (t-i) v2(N), with
    J = j + v2(b), until the rest is divisible by 2^(v2(b) + h v2(absorber) + s (t-h)); then copies of
    2^J companion^t modulo the odd part of b times the 5-part of absorber^h; then divide by b absorber^h, leaving a
    multiple of 2^(s (t-h)) for the construction from seeds at depth t-h. rest is a multiple of 3^h (2^k less a least
    sum in its class modulo 3^h). Factors: 2^J is Thue-Morse of order J, b a prefix of order at least j, the others
    of order M, so every product has order at least m."""
    N, M = con.champion
    t, j = divmod(m, M)
    s = con.shift
    J = j + v2(b)
    need = v2(b) + h*v2(con.absorber) + s*(t-h)
    assert rest > 0 and rest % 3**h == 0 and t >= h
    parts = []
    while rest % (1 << need):
        low = v2(rest)
        cuts = [i for i in range(h, t+1) if J + i*v2(con.absorber) + (t-i)*v2(N) == low]
        cut = [1 << J] + [con.absorber]*max(cuts, default=0) + [N]*(t-max(cuts, default=0))
        if not cuts or rest < prod(cut):
            return None
        parts.append((1, cut))
        rest -= prod(cut)
    modulus = (b >> v2(b))*five_part(con.absorber)**h
    correction = [1 << J] + [con.companion]*t
    assert gcd(prod(correction), modulus) == 1
    copies = rest*pow(prod(correction), -1, modulus) % modulus
    tail, remainder = divmod(rest - copies*prod(correction), b*con.absorber**h)
    if remainder or tail % (1 << s*(t-h)) or t-h < con.depth or tail < con.threshold*N**(t-h):
        return None
    parts.append((copies, correction))
    parts.extend((c, [b] + [con.absorber]*h + factors) for c, factors in fill(con, t-h, tail))
    return [(c, factors) for c, factors in parts if c]


def density_bounds(blocks, h):
    """Enclose the natural density with necessary and sufficient tests modulo 3^h."""
    con = construction()
    N, M = con.champion
    assert h >= 1
    q = 3**h
    rows, _ = stationary_sums(blocks, q, con.champion)
    lo_L, hi_L = log_interval(N)
    rho = Fraction(con.absorber, N)
    lower = upper = 0
    for j, (row, b) in enumerate(zip(rows, prefixes(blocks, M))):
        # complete() fills at the cost of the construction's threshold after removing h absorbers, plus at most
        # one 2-adic cut 2^(j+v2(b)) rho^i N^t for each i > j+h: its bits run from the least sum's up.
        tail = con.threshold*b*rho**h + 2**(j+v2(b))*rho**(j+h+1)/(1-rho)
        offsets = [(j-1)*L/M for L in (lo_L, hi_L)]
        for r, head in enumerate(row):
            if gcd(r, q) != 1:
                continue
            # A positive interval has width 1+(j-1)L/M-log2(length).
            if head**M*N < 2**M*N**j:
                upper += 1+max(offsets)-log_interval(head)[0]
            filled = head+tail
            if filled**M*N < 2**M*N**j:
                lower += 1+min(offsets)-log_interval(filled)[1]
    period = 2*q//3
    return lower/(period*(M-lo_L)), upper/(period*(M-hi_L))


def finite_orders(last):
    """Certify the catalogue optimum at each exponent through last using q<=243."""
    con = construction()
    N, M = con.champion
    base = [col[0] for col in chart('pow2')['cols']]
    assert last >= len(base) and check_columns() == []
    blocks = base_blocks()
    least = prefixes(blocks, M)
    orders = [0, *base]+[None]*(last-len(base))
    # Start each exponent at the largest m with N**m <= 2**(M*k), the catalogue's bound, using integers.
    pending = {}
    m, power = 0, 1
    for k in range(1, last+1):
        while power*N <= 1 << (M*k):
            m += 1
            power *= N
        if k > len(base):
            pending[k] = m
    for h in range(2, 6):
        q = 3**h
        sums, end = stationary_sums(blocks, q, con.champion)
        def head(k, m):
            t, j = divmod(m, M)
            value = sums[j][pow(2, k, q)*pow(N, -t, q) % q]*N**t
            assert value.denominator == 1
            return value.numerator
        for k in [k for k, m in pending.items() if m >= end]:
            m = pending[k]
            while head(k, m) > 2**k:  # no join of order m: try one less
                m -= 1
            pending[k] = m
            if head(k, m) == 2**k or complete(con, 2**k - head(k, m), m, h, least[m % M]):
                orders[k] = m
                del pending[k]
    assert not pending, ('undecided exponents', list(pending))
    return orders


if __name__ == '__main__':
    lo, hi = density_bounds(base_blocks(), 8)
    assert Fraction('0.0276128') < lo < hi < Fraction('0.0276129')
    orders = finite_orders(4096)
    assert orders[-1] == 4096+769
    print('d k')
    previous = 0
    for k, m in enumerate(orders):
        assert m-k >= previous
        for d in range(previous+1, m-k+1):
            print(d, k)
        previous = m-k
