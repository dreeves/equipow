#!/usr/bin/env python3
"""Standalone stdlib-only checker for Gemini Neon's 2026-12-06 3-coprime witnesses,
the raised catalogue dyadic rate 17 / log2(20288) approx 1.188118, and the Figure 2
advances (index.html#witnesses-20288; the rate is index.html#pow2-rate's since Opus 5.5 merged Gemini Neon's
#pow2-rate-20288 into it on 2026-12-07).

Run from anywhere (standard library only):
    python3 -B -I -S proofs/pow2_20288.py
"""
import itertools
import json
import math
import re
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NEW_WITNESSES = (
    (6880, 15),
    (6944, 15),
    (7040, 15),
    (20288, 17),
    (20800, 17),
    (21440, 17),
    (21760, 17),
)


def load_js_json(relpath):
    txt = (ROOT / relpath).read_text(encoding='utf-8')
    m = re.search(r'=\s*(\{.*\})\s*;?\s*$', txt, re.S)
    assert m, relpath
    return json.loads(m.group(1))


def decode_half(n, m, hex_str):
    assert n % 8 == 0 and len(hex_str) == n // 8, (n, len(hex_str))
    assert hex_str == format(int(hex_str, 16), f'0{len(hex_str)}X'), (n, m)
    left = [2 * int(b) - 1 for b in format(int(hex_str, 16), f'0{n // 2}b')]
    assert left[0] == 1, (n, m)
    return left + [(-1) ** m * s for s in reversed(left)]


def exact_order_div(a):
    """Exact vanishing order at x = 1 via repeated synthetic division by (x - 1)."""
    c, m = list(a), 0
    while sum(c) == 0:
        c, m = list(itertools.accumulate(c[:-1])), m + 1
    return m


def exact_order_moments(a, upto):
    """Verify power sums vanish for j < upto and are nonzero at j = upto."""
    w = [1] * len(a)
    for j in range(upto):
        assert sum(s * x for s, x in zip(a, w)) == 0, j
        w = [x * i for i, x in enumerate(w)]
    assert sum(s * x for s, x in zip(a, w)) != 0, upto


def cubic_norm(signs):
    D = [sum(signs[r::3]) for r in range(3)]
    assert sum(D) == 0, D
    a, b = D[0] - D[2], D[1] - D[2]
    return D, a * a - a * b + b * b


def norm3_bound(n):
    assert n % 3 != 0, n
    rhs = (3 * sum(((n - r + 2) // 3) ** 2 for r in range(3))) ** 2
    m = 0
    while 3 ** (2 * m + 2) * 4 <= rhs:
        m += 1
    return m


def coefficients(a, b, t, amount):
    """Express amount = sum_{j=0}^t d[j] a^j b^{t-j} with 0 <= d[1..t] < b."""
    assert a > b > 1 and gcd(a, b) == 1 and t >= 1 and amount >= 0
    digits = []
    for j in range(t, 0, -1):
        power = a ** j
        digit = amount * pow(power, -1, b) % b
        amount, rem = divmod(amount - digit * power, b)
        assert rem == 0
        digits.append(digit)
    return [amount, *reversed(digits)]


def check_witnesses():
    """Decode and independently verify all seven new 3-coprime witnesses on index.html."""
    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    out = []
    for n, m in NEW_WITNESSES:
        matches = re.findall(rf'<code id="{n}:{m}">([0-9A-F]+)</code>', page)
        assert len(matches) == 1, (n, m, len(matches))
        h = matches[0]
        a = decode_half(n, m, h)
        assert len(a) == n and n % 3 != 0
        assert all(a[i] == (-1) ** m * a[n - 1 - i] for i in range(n))
        assert exact_order_div(a) == m
        exact_order_moments(a, m)
        D, nrm = cubic_norm(a)
        assert nrm == 3 ** m, (n, m, D, nrm)
        assert norm3_bound(n) == m, (n, m, norm3_bound(n))
        # Also verify beating 7360:15 strictly in integer arithmetic
        assert n ** 15 < 7360 ** m, (n, m)
        out.append((n, m, D, nrm))
    return out


def check_two_block_transfer():
    """Verify the two-block (20288:17, 1920:17) transfer and finite witnesses."""
    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    code1920, = re.findall(r'<code id="1920:17">([0-9A-F]+)</code>', page)
    a1920 = decode_half(1920, 17, code1920)
    assert exact_order_div(a1920) == 17

    assert 1920 == 64 * 30 and 20288 == 64 * 317 and gcd(30, 317) == 1
    assert 29 * 317 < 33 * (317 - 30)  # threshold < 33 * 20288^t

    # Finite two-block witness exceeding both 7/6 and 15/log2(7360): t=12, k=174, m=204
    d174 = coefficients(317, 30, 12, 1 << (174 - 6 * 12))
    assert min(d174) >= 0
    assert sum(c * 1920 ** (12 - j) * 20288 ** j for j, c in enumerate(d174)) == (1 << 174)
    assert 6 * 204 > 7 * 174 and (1 << (15 * 174)) < 7360 ** 204

    # Finite two-block witness exceeding Figure 2 peak ratio 102/86: t=70, k=1003, m=1190
    d1003 = coefficients(317, 30, 70, 1 << (1003 - 6 * 70))
    assert min(d1003) >= 0
    assert sum(c * 1920 ** (70 - j) * 20288 ** j for j, c in enumerate(d1003)) == (1 << 1003)
    assert 1190 * 86 > 102 * 1003

    return {'t174': (12, 174, 204), 't1003': (70, 1003, 1190)}


def champion(blocks):
    """The catalogued length n > 1 prime to 3 with the most order m per bit (m/log2 n), the least of its rate on a tie:
    the rule of proofs/pow2rate.py's champion, found here by floating point; check_live_catalogue checks it in
    integers."""
    candidates = [(n, m) for n, m in blocks if n > 1 and n % 3 and m > 0]
    N, M = max(candidates, key=lambda b: b[1] / math.log2(b[0]))
    return min((n, m) for n, m in candidates if n ** M == N ** m)


# 2026-12-07 (Opus 5.5; dreeves, of quals that each new result broke: "if there's a way to revamp these quals so this
# doesn't keep happening, without weakening them, that would be great"): SPEC CHANGE. The live catalogue is checked at
# its champion, computed, not at 20288:17, and Figure 2's columns at 2^25, 2^29, 2^86 and 2^253 at least at the orders
# that the constructions of 2026-12-06 give; quals/quals_pow2_20288.py holds this function's exact numbers of
# 2026-12-07 (champion 20288:17, gcds (48, 16), peak 102/86, columns 29, 34, 102, 300) on that day's data. Until then
# it asserted those numbers on the live data, and the cubic projection norm bound N(F(omega))^17 20288^(2u) <=
# (n^2 3^u)^17 on every code of the page and the charts, which went as a duplicate: proofs/catalogue_cancellation.py's
# check() asserts the same inequality on the same codes at the live champion (#catalogue-multilift's
# |F(z)| <= n (sqrt 3 / A)^u), and quals_catalogue_cancellation runs it. (Corrected that evening: this comment had said
# the statement left the page, which it did not, with an example, 3904:13 of norm 4 * 3^13, that the class sizes rule
# out: at 3904 order 13 forces class sums +-729 (0, 1, -1), of norm 3^13.)
def check_live_catalogue():
    """The catalogue's champion against every upper bound of Figure 1 and every catalogued length, prime to 3; the
    rate gcds and Figure 2's peak ratio; Figure 2's joins at 2^25 and 2^29 and its columns 2^25, 2^29, 2^86 and 2^253
    at least at the orders of 2026-12-06's constructions."""
    mstar = load_js_json('pagedata/mstar.js')
    pow2 = load_js_json('pagedata/pow2.js')
    page = (ROOT / 'index.html').read_text(encoding='utf-8')

    rows = dict(enumerate(mstar['cols'], 1)) | {r[0]: r[1:] for r in mstar['past']}
    blocks = [(n, col[0]) for n, col in enumerate(mstar['cols'], 1)]
    blocks += [(r[0], r[1]) for r in mstar['past']]
    blocks += [(int(n), int(m)) for n, m in re.findall(r'<code id="(\d+):(\d+)">[0-9A-F]+</code>', page)]
    blocks += [(1 << k, col[0]) for k, col in enumerate(pow2['cols'], 1)]
    bounds = [(n, col[1]) for n, col in enumerate(mstar['cols'], 1)]

    assert (20288, 17) in blocks
    N, M = champion(blocks)
    for n, m in bounds + blocks:
        assert n % 3 == 0 or N ** m <= n ** M, (n, m)

    # rate_gcds at the champion
    strict_above = [n for n, m in blocks if n > 1 and N ** m > n ** M]
    at_or_above = [n for n, m in blocks if n > 1 and N ** m >= n ** M]
    gcds = (gcd(*strict_above), gcd(*at_or_above))

    # Immediate Figure 2 joins & peak ratio
    assert 20288 * 1504 + 3168 * 960 == (1 << 25)
    assert rows[1504][0] >= 12 and rows[3168][0] >= 16 and rows[960][0] >= 15

    assert 21760 * 21440 + 2688 * 1920 * 2 + 3552 * 2112 * 8 == (1 << 29)
    assert rows[2688][0] >= 16 and rows[1920][0] >= 17 and rows[3552][0] >= 16 and rows[2112][0] >= 15
    assert 6 * 34 - 7 * 29 == 1 and (1 << (15 * 29)) < 7360 ** 34

    columns = {k: pow2['cols'][k - 1][0] for k in (25, 29, 86, 253)}
    assert columns[25] >= 29 and columns[29] >= 34 and columns[86] >= 102 and columns[253] >= 300, columns
    best_lo, best_k = max(((c[0], k) for k, c in enumerate(pow2['cols'], 1)), key=lambda x: (x[0] / x[1], -x[1]))

    return {'champion': (N, M), 'gcds': gcds, 'peak': (best_lo, best_k), 'columns': columns}


def main():
    w = check_witnesses()
    tr = check_two_block_transfer()
    cat = check_live_catalogue()
    N, M = cat['champion']
    print(f'VERIFIED: all {len(w)} new 3-coprime witnesses exact by synthetic division, moments, minimal cubic norm 3^m, and mod-3 upper bound.')
    print(f'VERIFIED: two-block (20288:17, 1920:17) transfer -> t={tr["t174"]}, t={tr["t1003"]}.')
    print(f'VERIFIED: live catalogue champion {N}:{M} (rate_gcds={cat["gcds"]}), peak Figure 2 ratio {cat["peak"][0]}/{cat["peak"][1]}.')


if __name__ == '__main__':
    main()
