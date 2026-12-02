"""Expand and check the four short centers in index.html#symcenters.

symcenters.json names a center and a signed list of side blocks for each
length. Each source N:M is the page's BGPW code for the first half. Doubling uses
P(x)(1-x^N); inner doubling uses (1-x)P(x^2). Stretching repeats each
sign. A flip uses an outer Thue–Morse sequence on the stretched sequences,
changing one sign in every run of equal copies. The signed side, center
and reflected side give an explicit Littlewood polynomial, independently
checked below by integer Taylor coefficients. No search library is needed.

Run python3 -B -I -S proofs/symcenters.py from any directory.
"""
from functools import cache
from heapq import heappop, heappush
from math import gcd, inf
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
RECIPES = {int(n): r for n, r in json.loads(Path(__file__).with_suffix('.json').read_text()).items()}
ORDERS = {n: r['order'] for n, r in RECIPES.items()}

# Internally 0 represents -1 and 1 represents +1.
INVERT = bytes.maketrans(bytes((0, 1)), bytes((1, 0)))


@cache
def page_codes():
    matches = re.findall(r'<code id="(\d+:\d+)">([0-9A-F]+)</code>', (ROOT / 'index.html').read_text())
    assert len(dict(matches)) == len(matches)
    return dict(matches)


@cache
def code(key):
    n, m = map(int, key.split(':'))
    digits = page_codes()[key]
    half = bytes(int(b) for b in f'{int(digits, 16):0{4*len(digits)}b}'[:n//2])
    assert len(half) * 2 == n
    return half + signed(half[::-1], (-1)**m)


def signed(bits, sign):
    assert sign in (-1, 1)
    return bits.translate(INVERT) if sign < 0 else bits


def double(source):
    bits = block(source)
    return bits + bits.translate(INVERT)


def inner(source):
    bits = block(source)
    result = bytearray(2*len(bits))
    result[::2], result[1::2] = bits, bits.translate(INVERT)
    return bytes(result)


def stretch(width, source):
    assert width >= 1
    return b''.join(bytes([b])*width for b in block(source))


def flip(width, offsets, source):
    """In outer block t, the chosen offset is the sum for its set binary digits."""
    assert offsets and all(i in (0, 1) for i in offsets) and sum(offsets) < width
    base = stretch(width, source)
    pieces = []
    for t in range(1 << len(offsets)):
        part = bytearray(signed(base, (-1)**t.bit_count()))
        j = sum(offset for h, offset in enumerate(offsets) if t & (1 << h))
        part[j::width] = part[j::width].translate(INVERT)
        pieces.append(part)
    return b''.join(pieces)


@cache
def pieces(n):
    recipe = RECIPES[n]
    # Each multiplicity's absolute value is the number of copies. Its sign
    # chooses the block or its negative. A zero contributes no information.
    assert all(u for u, _ in recipe['side'])
    side = b''.join(signed(block(source), u//abs(u))*abs(u) for u, source in recipe['side'])
    return side, block(recipe['center'])


@cache
def center(n):
    side, middle = pieces(n)
    result = side + middle + signed(side[::-1], (-1)**ORDERS[n])
    assert len(result) == n and result == signed(result[::-1], (-1)**ORDERS[n])
    return result


def block(source):
    if isinstance(source, str):
        return code(source)
    op, *args = source
    return {'double': double, 'inner': inner, 'stretch': stretch, 'flip': flip, 'center': center}[op](*args)


def witness(n):
    """The actual signs in index order, normalized so the initial one is +1."""
    bits = center(n)
    return [1-2*(b ^ bits[0]) for b in bits]


def coefficients(signs, m):
    """The coefficients of y^0 through y^m in F(1+y), by Horner's rule."""
    jet = [0]*(m+1)
    for sign in reversed(signs):
        for k in range(m, 0, -1):
            jet[k] += jet[k-1]
        jet[0] += sign
    return jet


def check(n, signs):
    m = ORDERS[n]
    assert n % 64 == 32 and len(signs) == n and signs[0] == 1 and set(signs) == {-1, 1}
    assert all(a == (-1)**m*b for a, b in zip(signs, reversed(signs)))
    jet = coefficients(signs, m)
    assert jet[:m] == [0]*m and jet[m] != 0, (n, m, jet)
    return jet[m]


def check_progression(n):
    """The side P and middle Q cancel in degree m-2 in every regenerated sequence."""
    side, middle = pieces(n)
    j = ORDERS[n]-2
    p, q = [coefficients([2*b-1 for b in bits], j) for bits in (side, middle)]
    assert p[:j] == q[:j] == [0]*j and q[j] != 0 and 2*p[j] == -q[j]
    assert middle == signed(middle[::-1], (-1)**j)
    # Inserting Q,-Q to regenerate once changes the degree-m coefficient by
    # the slope of its affine function of t (index.html#symcenters). All later
    # coefficients have the initial one's exact 2-adic valuation.
    m = ORDERS[n]
    again = side + middle + signed(middle, -1) + middle + signed(side[::-1], (-1)**m)
    jets = [coefficients([2*b-1 for b in bits], m) for bits in (center(n), again)]
    assert all(v[:m] == [0]*m for v in jets)
    first = jets[0][m]
    change = jets[1][m]-first
    assert 0 < (first & -first) < (change & -change)
    return 2*len(middle)


def least_sums(generators):
    """Least nonnegative sum in every residue modulo the smallest generator."""
    step = min(generators)
    edges = {}
    for g in generators:
        r = g % step
        edges[r] = min(g, edges.get(r, g))
    dist = [0] + [inf]*(step-1)
    queue = [(0, 0)]
    while queue:
        value, r = heappop(queue)
        if value != dist[r]:
            continue
        for increment, g in edges.items():
            dest = (r+increment) % step
            if value+g < dist[dest]:
                dist[dest] = value+g
                heappush(queue, (dist[dest], dest))
    assert all(d < inf for d in dist)
    return dist


def starts(length, difference, period):
    """First term of a progression in each residue it reaches."""
    return [length + j*difference for j in range(period//gcd(period, difference))]


# Symmetric sequences of exact order 16 on the page at odd multiples of 32: centers of order 16 besides 1440 and the
# doubles of the sides (2026-12-02, Opus 5.5: the tilted search's of that day; each is checked from its code by
# page_center, as check does the recipes').
PAGE_CENTERS = (3168, 3552, 3744, 3936)


def page_center(n):
    signs = [2*b - 1 for b in code(f'{n}:16')]
    assert n % 64 == 32 and len(signs) == n and signs[0] == 1 and signs == signs[::-1]
    jet = coefficients(signs, 16)
    assert jet[:16] == [0]*16 and jet[16] != 0, n
    return jet[16]


def cutoffs(supposed=()):
    """Table 6: lengths in units of 32 inside the recurrence.  supposed: lengths of symmetric order-16 centers that are
    not known, for the page's conditional targets (#conditional-centers); Table 6's own thresholds take none."""
    side_lengths = (960, 1440, 1632, 1728, 2016, 2784, 7360, 7712, 8192)
    sides = {n//32 for n in side_lengths}
    # Exact-order centers of each symmetry: 1440:16 and its successive doubles,
    # plus the doubles of the order-15 side sequences. An exact center lets either
    # sign be used, so at least one choice keeps the degree-m coefficient nonzero.
    families = {m: [(45*2**(m-16), 0)] for m in range(16, 20)}
    families[16].extend((2*g, 0) for g in sides)
    assert all(page_center(n) for n in PAGE_CENTERS)
    families[16].extend((n//32, 0) for n in PAGE_CENTERS + tuple(supposed))
    for n, m in ORDERS.items():
        period = 2*len(pieces(n)[1])
        assert n % 32 == period % 32 == 0
        families[m].append((n//32, period//32))
    bounds = {}
    for m, families_m in families.items():
        least = least_sums(sides)
        step = 2*len(least)
        centers = {c for n, d in families_m for c in starts(n, d, step)}
        first = [min(c + 2*least[((r-c)//2) % len(least)]
                     for c in centers if (r-c) % 2 == 0) for r in range(step)]
        bounds[m] = 32*(max(first)-step) + 1
        # Unrestricted sides at the next order may also use the higher-order
        # families. The least generator period limits the required prefixes.
        higher = [f for order, group in families.items() if order >= m for f in group]
        base = {2*x for x in sides} | {n for n, _ in higher}
        sides = base | {v for n, d in higher for v in starts(n, d, min(base))}
    return bounds


if __name__ == '__main__':
    for length in ORDERS:
        print(length, ORDERS[length], check(length, witness(length)), check_progression(length), flush=True)
    print(cutoffs())
