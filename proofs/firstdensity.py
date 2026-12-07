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

from pow2rate import POST_7360, catalogue, chart, check_columns, pow2_7360_orders, product_rows, shortest_joins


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
        elif m and (n, m) not in POST_7360:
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
    derived.update((2**k, m) for k, m in enumerate(pow2_7360_orders(), 1))
    return sorted(kept | {(n, m) for n, m in catalogue() if m and (n, m) not in derived})


def stationary_sums(blocks, q):
    """Return normalized least sums s_j(r) and the final order of the period check."""
    assert q >= 3 and (7360, 15) in blocks
    cofactor = q
    while cofactor % 3 == 0:
        cofactor //= 3
    assert cofactor == 1 and all(n % 3 == 0 or n**15 >= 7360**u for n, u in blocks)
    largest = max(u for _, u in blocks)
    history = deque(maxlen=15)
    matches = 0
    for m, row in enumerate(product_rows(blocks, q)):
        if len(history) == 15:
            old = history[0]
            equal = all(row[7360*r % q] == 7360*old[r] for r in range(1, q))
            matches = matches+1 if equal else 0
        history.append(row)
        if matches == largest:
            break
    rows = [None]*15
    for order, row in enumerate(history, m-14):
        t, j = divmod(order, 15)
        scale = 7360**t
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


def density_bounds(blocks, h):
    """Enclose the natural density with necessary and sufficient tests modulo 3^h."""
    assert h >= 1 and (2368, 13) in blocks
    q = 3**h
    rows, _ = stationary_sums(blocks, q)
    lo_L, hi_L = log_interval(7360)
    lower = upper = 0
    for j, row in enumerate(rows):
        # The side prefix supplies the last j orders after removing h factors
        # of length 960. For j=13, an order-13 sequence of length prime to 3 is shorter.
        prefix = 2368 if j == 13 else 2**j
        tail = Fraction(29*prefix, 25)*Fraction(960, 7360)**h
        offsets = [(j-1)*L/15 for L in (lo_L, hi_L)]
        for r, head in enumerate(row):
            if gcd(r, q) != 1:
                continue
            # A positive interval has width 1+(j-1)L/15-log2(length).
            if head**15*7360 < 2**15*7360**j:
                upper += 1+max(offsets)-log_interval(head)[0]
            filled = head+tail
            if filled**15*7360 < 2**15*7360**j:
                lower += 1+min(offsets)-log_interval(filled)[1]
    period = 2*q//3
    return lower/(period*(15-lo_L)), upper/(period*(15-hi_L))


def finite_orders(last):
    """Certify the catalogue optimum at each exponent through last using q≤243."""
    base = pow2_7360_orders()
    assert last >= len(base) and check_columns() == [347]
    blocks = base_blocks()
    prefixes = [min([2**j]+[n for n, u in blocks if n % 3 and u >= j]) for j in range(15)]
    orders = [0, *base]+[None]*(last-len(base))
    # The all-exponent bound leaves just m and m-1. Update the largest m
    # satisfying 7360**m <= 2**(15*k) using integers.
    pending = {}
    m, power = 0, 1
    for k in range(1, last+1):
        while power*7360 <= 1 << (15*k):
            m += 1
            power *= 7360
        if k > len(base):
            pending[k] = m
    for h in range(2, 6):
        q = 3**h
        sums, end = stationary_sums(blocks, q)
        for k, m in tuple(pending.items()):
            if m < end:
                continue
            t, j = divmod(m, 15)
            r = pow(2, k, q)*pow(7360, -t, q) % q
            head = sums[j][r]*7360**t
            assert head.denominator == 1
            remaining = 2**k-head.numerator
            if remaining < 0:
                orders[k] = m-1
            elif remaining == 0:
                orders[k] = m
            elif t >= h+6:
                b = prefixes[j]
                odd_part = b//gcd(b, 2**j)  # The chosen prefix b is at most 2**j.
                modulus = odd_part*5**h
                correction = 2**j*1728**t
                copies = remaining*pow(correction, -1, modulus) % modulus
                tail, rem = divmod(remaining-copies*correction, b*960**h)
                if rem == 0 and tail % 32**(t-h) == 0 and 25*tail >= 29*7360**(t-h):
                    orders[k] = m
            if orders[k] is not None:
                del pending[k]
    assert not pending, ('undecided exponents', list(pending))
    return orders


if __name__ == '__main__':
    lo, hi = density_bounds(base_blocks(), 8)
    assert Fraction('0.0309136') < lo < hi < Fraction('0.0309137')
    orders = finite_orders(4096)
    assert orders[-1] == 4096+686
    print('d k')
    previous = 0
    for k, m in enumerate(orders):
        assert m-k >= previous
        for d in range(previous+1, m-k+1):
            print(d, k)
        previous = m-k
