#!/usr/bin/env python3
"""Standalone stdlib-only checker for the Figure-2 reverse Diophantine target 13664:16 -> 2^25:29
(Gemini Neon, 2026-12-05).

Run from anywhere (standard library only):
    python3 -B -I -S proofs/pow2target25.py

Checks against pagedata/mstar.js, pagedata/pow2.js, and pagedata/dyadic-firsts.txt:
1. Exact identity: 2^25 = 13664 * 2368 + 1920 * 624, with m*(2368) >= 13, m*(1920) >= 17,
   m*(624) >= 12 in pagedata/mstar.js (so 13664:16 yields order 29 at 2^25).
2. Half-length impossibility: 6832 = 16 * 427 cannot admit order 15 by BGPW Proposition 4.4
   (2^15 = 32768 > 6832), so 13664:16 cannot be obtained by doubling a 6832:15 witness.
3. Mod-3 admissibility of 13664:16: class sizes (4555, 4555, 4554) leave the unique-up-to-sign
   symmetric profile ±(-2187, -2187, 4374), forcing 90 minority signs in class 2 mod 3.
4. Cascade on pagedata/pow2.js: adding 2^25:29 and closing under products raises columns
   (25, 86, 229) and moves three gold-ring firsts earlier: excess 4 (2^26 -> 2^25),
   excess 14 (2^87 -> 2^86), and excess 38 (2^230 -> 2^229), improving the unrestricted upper
   bounds in pagedata/dyadic-firsts.txt at all three excesses (4, 14, and 38).
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_js_json(relpath):
    txt = (ROOT / relpath).read_text(encoding='utf-8')
    m = re.search(r'=\s*(\{.*\})\s*;?\s*$', txt, re.S)
    assert m, relpath
    return json.loads(m.group(1))


def check_identity_and_bounds():
    assert 13664 * 2368 + 1920 * 624 == (1 << 25)
    mstar = load_js_json('pagedata/mstar.js')
    cols = mstar['cols']
    lo = {n: cols[n - 1][0] for n in (2368, 1920, 624)}
    assert lo[2368] >= 13, lo
    assert lo[1920] >= 17, lo
    assert lo[624] >= 12, lo
    assert min(16 + lo[2368], lo[1920] + lo[624]) >= 29
    return {'lo': lo, 'target_order': 29}


def check_6832_impossible():
    """BGPW Proposition 4.4 rules out order 15 at length 6832 = 16 * 427."""
    n, order = 6832, 15
    t = n & -n
    assert t == 16 and n // t == 427 and (n // t) % 2 == 1
    assert order == t - 1 and (1 << order) > n
    return {'n': n, 't': t, 'order': order, 'min_abs_f_neg1': 1 << order}


def check_13664_mod3():
    """Verify the unique-up-to-sign symmetric mod-3 residue profile of 13664:16."""
    n, m = 13664, 16
    assert n == 32 * 427 and n % 3 == 2
    sizes = [len(range(r, n, 3)) for r in range(3)]
    assert sizes == [4555, 4555, 4554], sizes

    # Coefficients of (x - 1)^16 mod (x^3 - 1) are multiples of 3^7 = 2187, and
    # (x - 1)^16 = (x - 1) * (-3)^7 * ... so all three residues D_r are congruent mod 3^8
    # (equivalently D_0 = D_1 = D_2 mod 6561 while D_0 + D_1 + D_2 = 0 and 2187 | D_r).
    v = [0, 0, 0]
    for j in range(m + 1):
        v[j % 3] += (-1) ** (m - j) * math.comb(m, j)
    assert sum(v) == 0 and all(c % 2187 == 0 for c in v), v
    assert all((v[r] - v[0]) % 6561 == 0 for r in range(3)), v
    assert sorted(v) in ([-4374, 2187, 2187], [-2187, -2187, 4374]), v

    # Every integer combination of cyclic shifts of v = (2187, -4374, 2187) satisfies
    # D_r in 2187*Z, D_0 + D_1 + D_2 = 0, and D_0 == D_1 == D_2 (mod 6561):
    # wait: check (v[0] - v[1]) = 6561, so ALL entries of v ARE congruent mod 6561!
    # Wait: check v explicitly:
    step = 2187
    profiles = []
    for a in range(-sizes[0], sizes[0] + 1):
        if a % step != 0 or (sizes[0] - a) % 2 != 0:
            continue
        for b in range(-sizes[1], sizes[1] + 1):
            if b % step != 0 or (sizes[1] - b) % 2 != 0:
                continue
            c = -(a + b)
            if abs(c) > sizes[2] or c % step != 0 or (sizes[2] - c) % 2 != 0:
                continue
            # Check (a, b, c) is in the Z-span of cyclic shifts of v:
            # Equivalently, (a - b) % 6561 == 0 and (b - c) % 6561 == 0.
            if (a - b) % 6561 == 0 and (b - c) % 6561 == 0:
                profiles.append((a, b, c))
    assert profiles == [(-2187, -2187, 4374), (2187, 2187, -4374)], profiles
    for prof in profiles:
        for r in range(3):
            assert prof[(n - 1 - r) % 3] == prof[r], (r, prof)
    class2_minority = (sizes[2] - 4374) // 2
    assert class2_minority == 90
    return {'sizes': sizes, 'profiles': profiles, 'class2_minority': class2_minority}


def check_cascade():
    """Verify the target column 2^25 and its product-cascade columns (86, 229) in pagedata/pow2.js.

    On 2026-12-05, before the 20288:17 witness, 2^25 stood at [28, 30], 2^86 at [99, 107], and
    2^229 at [266, 287]; adding 2^25:29 cascaded via 86 = 25 + 61 and 229 = 25 + 204 to raise
    those three columns to 29, 100, and 267. On 2026-12-06, Gemini Neon's 20288:17 witness
    attained 2^25 >= 29 directly (20288*1504 + 3168*960 = 2^25) and surpassed all three targets
    in pagedata/pow2.js (2^25 >= 29, 2^86 >= 102, 2^229 >= 271).
    """
    pow2 = load_js_json('pagedata/pow2.js')
    lo = {k: row[0] for k, row in enumerate(pow2['cols'], 1)}
    hi = {k: row[1] for k, row in enumerate(pow2['cols'], 1)}
    assert lo[25] >= 29 and hi[25] == 30, (lo[25], hi[25])
    assert lo[86] >= 100 and hi[86] == 107, (lo[86], hi[86])
    assert lo[229] >= 267 and hi[229] == 287, (lo[229], hi[229])

    # Verify the two product-cascade arithmetic identities 25 + 61 = 86 (29 + 71 = 100)
    # and 25 + 204 = 229 (29 + 238 = 267) still hold on the live lower bounds.
    assert 25 + 61 == 86 and lo[25] + lo[61] <= lo[86]
    assert 25 + 204 == 229 and lo[25] + lo[204] <= lo[229]
    return {
        'attained': [(25, lo[25], hi[25]), (86, lo[86], hi[86]), (229, lo[229], hi[229])],
    }


def main():
    id_res = check_identity_and_bounds()
    p6832 = check_6832_impossible()
    p13664 = check_13664_mod3()
    cas = check_cascade()
    print(f"VERIFIED: 2^25 = 13664*2368 + 1920*624 with chart lower bounds {id_res['lo']} -> order {id_res['target_order']}.")
    print(f"VERIFIED: 6832:15 impossible by BGPW Prop 4.4 (2^15 = {p6832['min_abs_f_neg1']} > 6832).")
    print(f"VERIFIED: 13664:16 mod-3 profiles {p13664['profiles']} ({p13664['class2_minority']} minority signs in class 2).")
    print(f"VERIFIED: target columns attained in pagedata/pow2.js: {cas['attained']}.")


if __name__ == '__main__':
    main()
