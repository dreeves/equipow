#!/usr/bin/env python3
"""Quals for mstar.py, which computes the bounds on m*(n) behind the chart on index.html and writes mstar.js.
Run: python3 quals/quals_mstar.py [name ...]   (no arguments: all quals).

Each qual is a function q_*: a passing qual returns, a failing one raises.  Each qual's comment gives its
replicata (the setup) and expectata (what must happen); a failure's message or traceback gives the resultata
(what happened instead).  Where a qual checks mstar.py's arithmetic it does so by an independent route: orders by
synthetic division instead of power sums, the two lemma by polynomial division over GF(2), the norm lemma by exact
determinants in Z[zeta], the residue enumeration against overnight_v5.admissible, and brute force against plain
enumeration of every sequence.  Quals marked "regression" pin numbers found earlier rather than stating a property.

Spec change (dreeves, 2026-11-09, after his rename of Claude to Opus 5.5 on the page stopped mstar.py: "probably yes to
the decoupling"): mstar.NEW's credits and mstar.js's ["page", who] are the classes of the page's cells, c (the model
alone, as the comments here written before say "Claude alone"), j (with BGPW), ca (with Astra), a (Astra alone) and s
(BGPW), and no qual here spells out a word of a title or of the legend, which are the page's alone
(q_credits_are_the_cells_classes_not_their_words).
"""
import sys
sys.dont_write_bytecode = True
import os, re, json, gzip, time, random, itertools, subprocess, tempfile, traceback, math
from functools import lru_cache
import sympy as sp
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository's root, above quals/
sys.path.insert(0, os.path.join(HERE, 'pagegen'))   # mstar.py's directory since 2026-11-10 ([REF]); the root until then
ENGINE = os.path.join(HERE, 'engine')                                 # the engine's, since [FAC] stage 3b (2026-11-04)
sys.path.insert(0, ENGINE)                                            # for its modules
import mstar
import overnight_v5 as v5

EXPLICIT = ('example', 'join', 'product', 'none')        # loWhy kinds backed by a sequence built here
CHECKED_HI = ('odd', 'two', 'norm', 'residue', 'proof', 'prop44')   # hiWhy kinds proved here ('proof' since 2026-11-10: mstar.PROOFS; 'prop44' since 2026-11-11: mstar.prop44)
# The gray columns of the user's count (multiples of 16 whose m* the sources here leave open), and 1008, the one gray
# column of the lengths the chart gained on 2026-10-27, when it reached 1024
USER_GRAY = (240, 288, 384, 432, 480) + tuple(range(528, 993, 16)) + (1008,)
# The gray columns past 1024, since 2026-11-10, when the chart came to reach 2048 (dreeves's README: "[BOU] Let's try
# having Figure 1 go up to 2048"): 31 multiples of 16, those of the 60 columns there whose two and norm bound exceeds
# their explicit lo that neither the chart's residue tests (the claims of mstar.RESIDUE past 1024, found by
# scratch/bou-20261110/search.py), nor the page's Symmetry section's sequences (1040, 1072, 1136 and 1168, at 11), nor
# the page's proof at 1456 (mstar.PROOFS: q_1456_is_settled_by_its_proof) settle.
# Less 1584 and 1776 since 2026-11-11, settled at 14 by symmetric sequences of order 14 that the pinned search found
# (scratch/sym12-20261110/; the page's Symmetry section lists them): 29 were left.
# Less 23 more since that day's second round (scratch/q1920-20261111/; the Symmetry section's third list): the 14
# lengths prime to 3 from 1504 to 2032, settled at 12 by symmetric sequences of order 12 that the tilted search found;
# 1200, 1296, 1392, 1488, 1680, 1872 and 1968, settled at 14 by symmetric sequences of order 14 (the upper bound 14 at
# all but 1296 is BGPW's Proposition 4.4, q_proposition_44_keeps_odd_multiples_of_16_at_14_or_less); and 1632 and
# 1728, settled at 15 by antisymmetric sequences of order 15.  Six are left.
# Less 2016 since 10:32 that day (scratch/q1920-20261111/NOTES.md, "Round three"), settled at 15 by an antisymmetric
# sequence of order 15 that the tilted search found in a wider window (the upper bound 15 is the residue condition
# mod 5).  Five are left.
# Less 1248 since 13:25 that day, settled at 13 by Codex's proof that neither order 14 nor order 15 is possible there
# (proofs/proof1248.py: q_1248_is_settled_by_its_proof).  Four are left.
PAST_GRAY = (1056, 1104, 1440, 1920)

# Beyond the chart, two exact order-14 products and their order-15 doubles.
PAST_PRODUCTS = [[n, m, m, ['product', 2, n//2], ['proof', 'proofs/primepower.py']]
                 for n, m in ((6560, 14), (6592, 14), (13120, 15), (13184, 15))]
# The lengths past the chart that Astra's cubic-edge proofs settle, at these orders.  A row's witness is the
# generator's, read from mstar.js and rebuilt from its actual signs by q_cubic_edge_rows_have_both_unconditional_bounds
# (2026-12-01, Opus 5.5; dreeves, of the pins that each batch moves: "if there's a best-of-all-worlds way to make these
# less wolf-crying, that would be good"; until then each witness was pinned as well, and 3056:13 had changed 4400's
# that day from the join 960+2480+960 to 672+3056+672).
CUBIC_EDGE = ((4384, 13), (4400, 13), (4448, 13), (19712, 16), (19744, 16), (39424, 17))
CENTER_ROWS = [[n, m, hi, ['file', 'proofs/symcenters.py', f'pagedata/{n}.hex'], reason]
               for n, m, hi, reason in ((338784, 17, 28, ['residue', 5]), (362784, 17, 28, ['residue', 5]),
                                         (1208928, 18, 30, ['prop44']), (2186400, 19, 30, ['prop44']))]


@lru_cache(maxsize=None)
def cols():
    """mstar.py's columns, computed once per run of the quals."""
    return mstar.columns()


def cubic_edge_rows():
    """[n, m, m, witness, ['proof', 'proofs/cubicedge.py']] for each length of CUBIC_EDGE, its witness mstar.js's."""
    past = {r[0]: r for r in disk()[1]['m']['past']}
    return [[n, m, m, past[n][3], ['proof', 'proofs/cubicedge.py']] for n, m in CUBIC_EDGE]


def cubic_derived():
    """The rows of cubic_edge_rows whose witness is a product or a join of shorter sequences."""
    return [r for r in cubic_edge_rows() if r[3][0] != 'example']


@lru_cache(maxsize=None)
def disk():
    """mstar.js on disk, as the page's script sees it: run as a classic script by node in a fresh context; returns
    the file's text and {'keys': the enumerable globals it created, 'm': MSTAR}."""
    path = os.path.join(HERE, 'pagedata', 'mstar.js')
    js = open(path, encoding='utf-8').read()
    code = ("const vm = require('vm'); const ctx = vm.createContext({});"
            "vm.runInContext(require('fs').readFileSync(process.argv[1], 'utf8'), ctx);"
            "const m = JSON.parse(vm.runInContext('JSON.stringify(MSTAR)', ctx));"
            "process.stdout.write(JSON.stringify({keys: Object.keys(ctx), m: m}));")
    out = subprocess.run(['node', '-e', code, path], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return js, json.loads(out.stdout)


@lru_cache(maxsize=None)
def before_batch():
    """MSTAR as mstar.js gave it at quals_index's BEFORE_BATCH (2026-12-01, before the bandit's first batch of finds):
    the chart that today's may not be looser than (q_no_column_loosens)."""
    import quals_index as qi              # read only: BEFORE_BATCH, at_commit
    text = qi.at_commit(qi.BEFORE_BATCH, 'pagedata/mstar.js')
    return json.loads(text.split('const MSTAR = ')[1].removesuffix(';\n'))


def after_gemini():
    """MSTAR as mstar.js gave it at quals_index's AFTER_GEMINI (c255815, 2026-12-07, the recompute after Gemini Neon's
    sequences): the chart that today's may not be looser than (q_no_column_loosens)."""
    import quals_index as qi              # read only: AFTER_GEMINI, at_commit
    text = qi.at_commit(qi.AFTER_GEMINI, 'pagedata/mstar.js')
    return json.loads(text.split('const MSTAR = ')[1].removesuffix(';\n'))


def loosened(now, then):
    """The columns n of then (the first len(then) of now) whose bounds in now are looser: lo below then's or hi above."""
    assert len(now) >= len(then), (len(now), len(then))
    return [n for n, (c, d) in enumerate(zip(now, then), 1) if c[0] < d[0] or c[1] > d[1]]


def q_no_column_loosens():
    # Replicata: mstar.js's columns, and those of quals_index's AFTER_GEMINI (c255815, 2026-12-07, 4096 columns).
    # Expectata: no column's lower bound below that day's and no upper bound above it: a lower bound is a sequence and
    # an upper bound a proof, and a new result loses neither, so a generator or page edit that loses one turns this red.
    # Control: that day's columns with 480's upper bound at 14 and 1440's lower bound at 15 loosen exactly those two.
    # Resultata before: none (Opus 5.5, 2026-12-07; dreeves, of quals that each new result broke: "if there's a way to
    # revamp these quals so this doesn't keep happening, without weakening them, that would be great"): the columns of
    # 480 and 1440 were pinned to one day's bounds, which held them from loosening and from tightening alike.
    _, got = disk()
    # 2026-12-08 (Opus 5.5, after a blind review of the sign-off message asked why this qual alone compared with
    # BEFORE_BATCH, 38cb052, 2026-12-01): the columns of AFTER_GEMINI, which are tighter than BEFORE_BATCH's at 31
    # columns and looser at none, so that losing a bound found between the two (1920:17 among them) turns this red too.
    # Red first: scratch/signoff-20261207/redfirst/redfirst17.py and .out (1920's lower bound back at 16).
    now, then = got['m']['cols'], after_gemini()['cols']
    assert loosened(now, then) == [], loosened(now, then)
    looser = [list(c) for c in then]
    looser[480 - 1][1], looser[1440 - 1][0] = 14, 15
    assert loosened(looser, then) == [480, 1440], loosened(looser, then)


def divides_order(a, m):
    """Is (x-1)^m a divisor of sum_i a_i x^i?  Synthetic division by x-1, m times, in exact integers (independent of
    mstar.order's power sums)."""
    c = list(a)
    for _ in range(m):
        if sum(c) != 0: return False
        c = list(itertools.accumulate(c[:-1]))           # f = (x-1) g: g_k = -(f_0 + ... + f_k); the sign is irrelevant
    return True


def exact_order_div(a):
    m = 0
    while divides_order(a, m + 1): m += 1
    return m


def v2(n): return (n & -n).bit_length() - 1


def expect_assertion(f):
    """Run f; it must raise AssertionError.  Returns its message."""
    try:
        f()
    except AssertionError as e:
        return str(e)
    # TODO: error copy; says the expected assertion did not fire
    raise AssertionError('Claude: "the expected assertion did not fire"')


def rebuild(n, cs, ex):
    """Column n's sequence from the columns cs alone (mstar.js's data), with mstar's explicit sequences for examples."""
    lo, hi, why, _ = cs[n - 1]
    kind = why[0]
    assert kind in EXPLICIT, (n, why)
    if kind == 'none': return [1] * n
    if kind == 'example': return ex[n, why[1]]
    # a join of any number of parts, one after the other (2026-11-18: a, b, a since that day, a, b until then)
    if kind == 'join': return [t for k in why[1:] for t in rebuild(k, cs, ex)]
    fa, fb = rebuild(why[1], cs, ex), rebuild(why[2], cs, ex)
    return [s * t for t in fb for s in fa]


# ---------- sequences and their orders ----------

def q_order_by_power_sums():
    # Replicata: mstar.order on [1], [1, 1], [1, -1], the page's {1, 4} | {2, 3} as [+1, -1, -1, +1], Thue-Morse of
    # lengths 8 and 64, and 100 random sequences of lengths 2..40; then on [1, 0], [] and [1, 2].
    # Expectata: 0, 0, 1, 2, 3, 6, and on the random ones the order found by synthetic division; then AssertionError
    # for each of the last three (not a +-1 sequence).
    assert [mstar.order(a) for a in ([1], [1, 1], [1, -1], [1, -1, -1, 1])] == [0, 0, 1, 2]
    assert mstar.order(mstar.thue_morse(3)) == 3 and mstar.order(mstar.thue_morse(6)) == 6
    rng = random.Random(1)
    for _ in range(100):
        a = [rng.choice((1, -1)) for _ in range(rng.randrange(2, 41))]
        assert mstar.order(a) == exact_order_div(a), a
    for bad in ([1, 0], [], [1, 2]): expect_assertion(lambda: mstar.order(bad))


def q_join_and_product_rules():
    # Replicata: every pair of Thue-Morse sequences tau_1..tau_5 and brute-force witnesses of lengths 8..24, joined
    # (a then b) and multiplied (f_a(x) f_b(x^len a)).
    # Expectata: the join has length len a + len b and order at least the lesser order; the product has length
    # len a * len b, entries +-1, and order exactly the sum of the orders (f_b(x^a) = (x-1)^s (1+...+x^(a-1))^s H(x^a)
    # is nonzero at 1 after removing (x-1)^s).
    pieces = [mstar.thue_morse(k) for k in range(1, 6)] + [mstar.brute(n)[1] for n in (8, 12, 16, 20, 24)]
    for a, b in itertools.product(pieces, repeat=2):
        oa, ob = exact_order_div(a), exact_order_div(b)
        j, p = mstar.join(a, b), mstar.product(a, b)
        assert len(j) == len(a) + len(b) and exact_order_div(j) >= min(oa, ob)
        assert len(p) == len(a) * len(b) and set(p) <= {1, -1} and exact_order_div(p) == oa + ob


def q_brute_force_small_n():
    # Replicata: mstar.brute(n) for n = 1..BRUTE_MAX; and, for n <= 16, plain enumeration of all 2^n sequences with
    # orders by synthetic division.
    # Expectata: m*(n) = 0 for odd n, 1 for n = 2 mod 4, 2 at n = 4, 3 for n = 4 mod 8 from 12 on, and Table 2's
    # 3, 4, 4, 5 at n = 8, 16, 24, 32; each witness has length n and exact order m*(n); plain enumeration agrees.
    assert mstar.BRUTE_MAX >= 32
    want = {n: 0 if n % 2 else 1 if n % 4 == 2 else 3 for n in range(1, 33)} | {4: 2, 8: 3, 16: 4, 24: 4, 32: 5}
    for n in range(1, mstar.BRUTE_MAX + 1):
        m, a = mstar.brute(n)
        assert len(a) == n and exact_order_div(a) == m, n
        assert n > 32 or m == want[n], (n, m, want[n])
        if n <= 16:
            assert m == max(exact_order_div(s) for s in itertools.product((1, -1), repeat=n)), n


# ---------- the two lemmas ----------

def q_two_lemma():
    # Replicata: for n = 1..NMAX, the multiplicity of x+1 in (x^n - 1)/(x - 1) over GF(2), by repeated division of
    # bit-packed polynomials; and for n <= 16, the orders of all 2^n sequences.
    # Expectata: the multiplicity is 2^v - 1, v the exponent of 2 in n, which is mstar.two(n); no sequence of
    # length n <= 16 has order above two(n).
    def mult(n):
        f, k = (1 << n) - 1, 0                            # bit i is the coefficient of x^i: 1 + x + ... + x^(n-1)
        while bin(f).count('1') % 2 == 0:                 # f(1) = 0 mod 2: x + 1 divides f
            q, acc = 0, 0
            for i in range(f.bit_length() - 1, 0, -1):    # divide by x + 1 from the top: q_(i-1) = sum_(j>=i) f_j
                acc ^= (f >> i) & 1
                q |= acc << (i - 1)
            f, k = q, k + 1
        return k
    for n in range(1, mstar.NMAX + 1):
        assert mult(n) == 2 ** v2(n) - 1 == mstar.two(n), n
    for n in range(1, 17):
        assert max(exact_order_div(s) for s in itertools.product((1, -1), repeat=n)) <= mstar.two(n), n


def norm_of(S, p):
    """The norm from Q(zeta_p) to Q of sum_r S_r zeta^r: the product of its p - 1 conjugates sum_r S_r zeta^(a r),
    multiplied out in Z[x]/(x^p - 1); the product h is fixed by every conjugation, so h_1 = ... = h_(p-1) and the
    norm is h(zeta) = h_0 - h_1 (asserted)."""
    h = [1] + [0] * (p - 1)
    for a in range(1, p):
        g = [0] * p
        for r in range(p): g[a * r % p] += S[r]
        h = [sum(h[i] * g[(k - i) % p] for i in range(p)) for k in range(p)]
    assert len(set(h[1:])) <= 1, h
    return h[0] - h[-1]


def q_norm_lemma():
    # Replicata: for n = 2..12 and every sequence of order >= 1, each prime p <= 7 not dividing n: N, the norm of
    # f(zeta_p), computed exactly from the residue sums S_r as the product of the conjugates; and the same for every
    # explicit sequence of mstar.explicit() of order >= 1, p in 3, 5, 7 not dividing its length.
    # Expectata: N != 0, p^order divides N, and N^2 (p-1)^(p-1) <= (p sum_r size_r^2)^(p-1), so order <= norm(n, p).
    def check(a, p):
        n, o = len(a), exact_order_div(a)
        N = norm_of([sum(a[r::p]) for r in range(p)], p)
        sizes = [len(range(r, n, p)) for r in range(p)]
        assert N != 0 and N % p ** o == 0, (n, p, o, N)
        assert N * N * (p - 1) ** (p - 1) <= (p * sum(s * s for s in sizes)) ** (p - 1), (n, p)
        assert o <= mstar.norm(n, p), (n, p, o)
    assert norm_of([1, 0, 0], 3) == 1 and norm_of([1, -1, 0], 3) == 3 and norm_of([2, 0, 0, 0, 0], 5) == 16
    for n in range(2, 13):
        for s in itertools.product((1, -1), repeat=n):
            if sum(s) == 0:
                for p in (2, 3, 5, 7):
                    if n % p: check(list(s), p)
    for (n, label), a in mstar.explicit().items():
        if mstar.order(a) >= 1:
            for p in (3, 5, 7):
                if n % p: check(a, p)


def q_norm_formula():
    # Replicata: mstar.norm(n, p) for n = 1..NMAX and every prime p <= 31 not dividing n.
    # Expectata: the largest m >= 0 with p^(2m) (p-1)^(p-1) <= (p sum_r size_r^2)^(p-1), found by a separate search
    # from above; PRIMES are the primes up to 31.
    assert mstar.PRIMES == tuple(sp.primerange(2, 32))
    for n in range(1, mstar.NMAX + 1):
        for p in mstar.PRIMES:
            if n % p:
                rhs = (p * sum(len(range(r, n, p)) ** 2 for r in range(p))) ** (p - 1)
                m = 64
                while p ** (2 * m) * (p - 1) ** (p - 1) > rhs: m -= 1
                assert m == mstar.norm(n, p), (n, p)


# ---------- the page and the other sources ----------

def q_page_parse():
    # Replicata: mstar.page_sources on index.html as it is.
    # Expectata: Table 2 and the new-results block exactly as hand-copied into mstar.py (TABLE2, NEW, with each new
    # cell's title), the codes and the joins with their orders; Table 2 has the paper's 39 entries and NEW 70 (17 until
    # 2026-10-12, when 2^33, 2^49, 2^57 and 2^67 joined the powers of 2 and every multiple of 16 up to 992 the rest, and
    # then 2^18, 2^41, 2^48, 2^61 and 2^71, once 560 reached order 10; 55 until 2026-10-17, when 2^17, 2^27, 2^34, 2^38,
    # 2^46, 2^52 and 2^66 joined them, once 800 reached order 11; 63 from 2026-10-20, when 240 joined them, settled
    # at 10 by the search overnight_v5.py and boxsplit.py made; 68 from 2026-10-25, when 2^20, 2^30, 2^37, 2^65 and
    # 2^72 joined them, once 592, 608 and 656 reached order 10 and 848, 880, 896, 928, 944, 976 and 992 order 11;
    # 70 from 2026-10-26, when 2^43 and 2^68 joined them, once 752 and 784 reached order 10 and 832 order 11; 73 from
    # later that day, when 2^10, 2^11 and 2^12 joined them, settled at 11, 12 and 13 by Claude's example of order 11
    # at 1024; 74 from 2026-10-27, when 1008 joined them, as the chart and the table reached 1024; 75 from 2026-10-28,
    # when 2^29 joined them, once 912 reached order 12; 76 from that evening, when 2^39 joined them, once 768 reached
    # order 12; 79 from 2026-11-03, when 2^28, 2^36 and 2^47 joined them, once that day's examples moved their firsts;
    # 81 from later that day, when 2^56 and 2^58 joined them, once the search found firsts there among those examples;
    # 82 from 2026-11-08, when 288 joined them, settled at 9 by the form-tree proof; 88 since 2026-11-19, when 2^22, 2^35,
    # 2^42, 2^50, 2^55 and 2^63 joined them, the new firsts that the sequences of order 13 past the chart gave: spec change,
    # Opus 5.5, quals_index's q_sequences_past_the_chart_move_seven_firsts).
    src = mstar.page_sources(open(os.path.join(HERE, 'index.html'), encoding='utf-8').read())
    assert src['table2'] == mstar.TABLE2 and len(mstar.TABLE2) == 39
    # (Fable 5.2, 2026-11-21, with quals_index's q_powers_of_2_on_the_page_follow_pow2_js: NEW is the page's cells, however many; 88 of them until then, a count changed at every new cell.)
    assert src['new'] == mstar.NEW and mstar.NEW
    # Spec change (Fable 5.2, 2026-11-11; dreeves, of the cells whose lower bounds Fable 5.2 raised that day: "yes, please make the legend accurate"): the class
    # cf, Opus 5.5 and Fable 5.2, is among NEW's credits (quals_index's q_opus_and_fable_is_a_category_of_its_own); the set was {'s', 'c', 'j', 'a', 'ca'}.
    # Spec change (Gemini Neon, 2026-12-06; dreeves: "you can make the quals reflect the new reality"): the class
    # cg, Opus 5.5 and Gemini Neon, is among NEW's credits (quals_index's q_opus_and_gemini_is_a_category_like_claude_and_astra);
    # the set was {'s', 'c', 'j', 'a', 'ca', 'cf'}.
    assert set(who for _, _, who in mstar.NEW.values()) == {'s', 'c', 'j', 'a', 'ca', 'cf', 'cg'}
    assert [(m, h) for _, m, h in mstar.PAGE_CODES] == [(m, h) for m, h in src['codes']]
    # since 2026-10-31 the joins of codes, in place of the section "Claude's examples as sets" (dreeves: "every
    # bipartition we give should be presented the same way as an expandable hex code"): the 528 entry's f = p192 ∨
    # q336, explicit()'s sequence p192's signs then q336's, of order exactly 10, neither symmetric nor antisymmetric
    assert src['joins'] == [(m, ids) for _, m, ids in mstar.PAGE_JOINS] == [(10, ('192:9', '336:9'))], src['joins']
    hexes = {(label, m): h for label, m, h in mstar.PAGE_CODES}
    f = mstar.explicit()[528, 'equipow p192 ∨ q336']
    assert f == v5.from_hex(hexes['equipow p192', 9], 9) + v5.from_hex(hexes['equipow q336', 9], 9), f[:8]
    assert exact_order_div(f) == 10 and f != f[::-1] and f != [-t for t in reversed(f)], f[:8]
    # and the page's symmetric p528 of order 10 (since 2026-10-27; dreeves: "sure to the additional 528 bipartition"),
    # from PAGE_CODES: since 2026-10-31 the label also names the order-11 p528, which mstar.explicit keeps at that label
    p528 = [h for label, m, h in mstar.PAGE_CODES if (label, m) == ('equipow p528', 10)]
    sym = v5.from_hex(p528[0], 10)
    assert len(p528) == 1 and sym == sym[::-1] and exact_order_div(sym) == 10


def q_credits_are_the_cells_classes_not_their_words():
    # Replicata: index.html, and index.html reworded (quals_index.reworded: every title of the new results' cells and
    # every label of their legend, each word's letters reversed), each given to mstar.page_sources; mstar.NEW; and
    # mstar.js's columns.
    # Expectata (dreeves, 2026-11-09, after his rename of Claude to Opus 5.5 on the page stopped mstar.py: "it seems
    # dumb that me tweaking the prose in index.html has yielded this much work from you", then "probably yes to the
    # decoupling"): the reworded page gives the same sources as the page, so that no word of a title or of the legend
    # is data; NEW's credits are the classes of the cells (quals_index.CREDITS), each that of its cell on the page;
    # and each ["page", who] of mstar.js is NEW's credit at its n.
    # Resultata before: NEW held the titles' words, page_sources asserted them equal to the page's and told the
    # paper's cells by the words of their title, and mstar.js carried the words as ["page", who].
    import quals_index as qi              # read only: reworded, CREDITS
    text = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
    assert mstar.page_sources(qi.reworded(text)) == mstar.page_sources(text)
    cells = re.findall(r'<td class="(\w+)" title=\'[^\']*\'>(\d+|\\\(2\^\{?\d+\}?\\\))</td>', text)
    classes = {mstar.page_n(c): k for k, c in cells}
    assert {n: who for n, (_, _, who) in mstar.NEW.items()} == classes and set(classes.values()) == set(qi.CREDITS), classes
    _, got = disk()
    cited = [(n, w) for n, c in enumerate(got['m']['cols'], 1) for w in c[2:] if w[0] == 'page']
    assert cited and all(w == ['page', mstar.NEW[n][2]] for n, w in cited), cited


def q_384_settled_by_astra():
    # Replicata: the page's hand-copied result and its generated chart column after Astra's exact mod-5 proof.
    # Expectata: 384 is settled at 10, with the new upper bound attributed to Astra; 432 is the first length whose
    # upper bound still permits order 11, and it has a verified construction of that order.
    assert mstar.NEW[384] == (10, 10, 'a'), mstar.NEW[384]
    _, got = disk()
    cols = got['m']['cols']
    assert cols[383][:2] == [10, 10] and cols[383][3] == ['page', 'a'], cols[383]
    assert next(n for n, col in enumerate(cols, 1) if col[1] >= 11) == 432
    assert cols[431][0] == 11, cols[431]


def q_page_parse_is_strict():
    # Replicata: index.html with one change each: Table 2's 136 -> 7 (the first value of its block); 496's "9" (class j) ->
    # "9–10" (528's "10–12" -> "10–11" until 2026-10-31, when 528's cell became 11–12, class c, like 576's and 624's);
    # 320's title BGPW -> Claude alone; the code C27D8C -> C27D8D; that code's anchor id 48:6, its length and order
    # (2026-10-31, dreeves's README, [IND]: "make the "p320" or whatever be a hyperlink / anchor link"), dropped, -> 48:7
    # and -> 49:6; the first block table dropped.
    # Expectata: AssertionError from mstar.page_sources for each (the parse must equal the hand copy).
    html = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
    # (496's "9" found beside 512's since 2026-11-08, when 288's cell became a class j 9 too.)
    for old, new in (('<td class="j">9</td><td class="c">9</td>', '<td class="j">9–10</td><td class="c">9</td>'),
                     ('<code id="48:6">C27D8C</code>', '<code id="48:6">C27D8D</code>'),
                     ('<code id="48:6">C27D8C</code>', '<code>C27D8C</code>'),
                     ('<code id="48:6">C27D8C</code>', '<code id="48:7">C27D8C</code>'),
                     ('<code id="48:6">C27D8C</code>', '<code id="49:6">C27D8C</code>')):
        assert html.count(old) == 1, old
        expect_assertion(lambda: mstar.page_sources(html.replace(old, new)))
    # 320's credit, the class of its cell, s -> c (its title's words changed, until 2026-11-09, when the credits became
    # the classes and the titles' words the page's alone: q_credits_are_the_cells_classes_not_their_words)
    recolored, count = re.subn(r'<td class="s"( title=\'[^\']*\'>320</td>)', r'<td class="c"\1', html)
    assert count == 1, count
    expect_assertion(lambda: mstar.page_sources(recolored))
    i = html.index('<tr class="vals">', html.index('<td>136</td>'))
    j = html.index('</tr>', i)
    assert html[i:j].count('<td>6</td>') >= 1
    expect_assertion(lambda: mstar.page_sources(html[:i] + html[i:j].replace('<td>6</td>', '<td>7</td>', 1) + html[j:]))
    k = html.index('<table class="block">')
    expect_assertion(lambda: mstar.page_sources(html[:k] + html[html.index('</table>', k) + len('</table>'):]))
    # And in the new results' table, which subsumes Table 2 since 2026-10-27 (dreeves: "how about making our
    # color-coded table totally subsume the BGPW table?"): Table 2's copy of 136 -> 7; 256 dropped; 512's value -> 10,
    # 2^9's left at 9; 312 inserted after 304; 1008 dropped; the copy of 288 colored c and titled Claude alone; 2^3
    # moved after 2^4.  (288's cell is no copy since 2026-11-08, but the class j's 9 of the new results: that edit now
    # retitles it Claude alone and widens it to 9–10, which page_sources must refuse all the same.)
    paper = "<td title='any words'>"          # a cell with no class copies Table 2, whatever its title says
    for n, f in (('136', lambda ps, i: ps[:i] + [(ps[i][0], '<td>7</td>')] + ps[i + 1:]),
                 ('256', lambda ps, i: ps[:i] + ps[i + 1:]),
                 ('512', lambda ps, i: ps[:i] + [(ps[i][0], '<td class="c">10</td>')] + ps[i + 1:]),
                 ('304', lambda ps, i: ps[:i + 1] + [(f'{paper}312</td>', '<td>7</td>')] + ps[i + 1:]),
                 ('1008', lambda ps, i: ps[:i] + ps[i + 1:]),
                 ('288', lambda ps, i: ps[:i] + [("<td class=\"c\" title='any words'>288</td>", '<td class="c">9–10</td>')]
                  + ps[i + 1:]),
                 ('\\(2^3\\)', lambda ps, i: ps[:i] + [ps[i + 1], ps[i]] + ps[i + 2:])):
        edited = edit_cells(html, n, f)
        expect_assertion(lambda: mstar.page_sources(edited))
    assert mstar.page_sources(html)
    # and the join of the 528 entry (since 2026-10-31, when the joins took the sets' place): its order 10 -> 11, in its
    # data-order alone, and in it and in its label's (m = 10) both; its second code 336:9 -> 336:8, an id no code has;
    # its codes swapped; and its tag without them
    join, label = '<span data-join="192:9 336:9" data-order="10">', '<span>\\(f\\) \\((m = 10)\\):</span>'
    for edits in (((join, join.replace('"10"', '"11"')),),
                  ((join, join.replace('"10"', '"11"')), (label, label.replace('10', '11'))),
                  ((join, join.replace('336:9', '336:8')),),
                  ((join, join.replace('192:9 336:9', '336:9 192:9')),),
                  ((join, '<span>'),)):
        edited = html
        for old, new in edits:
            assert edited.count(old) == 1, old
            edited = edited.replace(old, new)
        expect_assertion(lambda: mstar.page_sources(edited))


def edit_cells(html, n, f):
    """html with the row of the new results' cell n (as the page writes it: digits, or \\(2^{k}\\)) rewritten from
    f(pairs, i): the row's (n cell, value cell) pairs, i the index of n's."""
    a = html.index('<div class="new-block">')
    for m in re.finditer(r'<table class="block">.*?</table>', html[a:], re.S):
        t = m.group(0)
        ns = re.findall(r'<td[^>]*>.*?</td>', re.search(r'<tr class="ns">(.*?)</tr>', t, re.S)[1])
        vs = re.findall(r'<td[^>]*>.*?</td>', re.search(r'<tr class="vals">(.*?)</tr>', t, re.S)[1])
        hits = [i for i, c in enumerate(ns) if re.fullmatch(rf'<td[^>]*>{re.escape(n)}</td>', c)]
        if not hits: continue
        i, = hits
        pairs = f(list(zip(ns, vs)), i)
        rows = re.sub(r'(<tr class="ns"><th[^>]*>.*?</th>).*?</tr>', lambda r: r[1] + ''.join(c for c, _ in pairs) + '</tr>',
                      t, count=1, flags=re.S)
        rows = re.sub(r'(<tr class="vals"><th[^>]*>.*?</th>).*?</tr>', lambda r: r[1] + ''.join(v for _, v in pairs) + '</tr>',
                      rows, count=1, flags=re.S)
        assert rows != t, n
        return html[:a + m.start()] + rows + html[a + m.end():]
    raise AssertionError(f'no cell {n} in the new results')


def q_explicit_sources_exact():
    # Replicata: mstar.explicit(), every explicit sequence with its label; and each source list on its own.
    # Expectata: every sequence is +-1 of its key's length; Thue-Morse tau_k has order k; BGPW's Table 4 pairs give
    # both lengths at their m; BGPW's Table 5, the page's codes and joins (its sets until 2026-10-31), and
    # overnight_v5.EXAMPLES have exactly their stated orders (by synthetic division); every EXAMPLES entry has a label;
    # no label names Stan (BGPW includes him).
    ex = mstar.explicit()
    for (n, label), a in ex.items():
        assert len(a) == n and set(a) <= {1, -1}, (n, label)
        assert 'Stan' not in label, label
    for k in range(1, 10): assert exact_order_div(mstar.thue_morse(k)) == k
    for m, ns, h in mstar.BGPW_T4:
        for n in ns: assert exact_order_div(mstar.from_rp(h, m, n)) == m, (m, n)
    for m, n, h in mstar.BGPW_T5: assert exact_order_div(mstar.from_rp(h, m, n)) == m, (m, n)
    for label, m, h in mstar.PAGE_CODES: assert exact_order_div(v5.from_hex(h, m)) == m, label
    codes = {f'{len(v5.from_hex(h, m))}:{m}': v5.from_hex(h, m) for _, m, h in mstar.PAGE_CODES}
    for label, m, ids in mstar.PAGE_JOINS: assert exact_order_div([t for i in ids for t in codes[i]]) == m, label
    assert set(mstar.EXAMPLE_LABELS) == set(v5.EXAMPLES)
    for (n, m), h in v5.EXAMPLES.items(): assert exact_order_div(v5.from_hex(h, m)) == m, (n, m)


# ---------- the columns ----------

def q_schema():
    # Replicata: mstar.js on disk: its text, and the file run as a classic script by node.
    # Expectata: comment lines, then the single statement "const MSTAR = {...};" whose object is JSON, so the file
    # defines exactly one global (node sees no other); keys nmax, mtop, mtopAt (since 2026-11-03, README [LIN]), past (since 2026-11-04: the
    # explicit sequences longer than nmax, for the table of smallest lengths, q_past_lists_the_example_of_order_16_at_1440), cols;
    # mtopAt a list of even integers above nmax, one per order from mtop on, never falling (an integer, mtop's alone, from
    # 2026-11-03 until 2026-11-04, README [M17]); nmax = 1024 (1000 until 2026-10-27, when
    # the chart reached 1024 at dreeves's and Stan Wagon's request); 1024 columns, each
    # [lo, hi, loWhy, hiWhy] with integers 0 <= lo <= hi < mtop = max hi + 1 (so row mtop is red in every column);
    # every reason has its contract form; ["none"] and ["odd"] exactly at odd n.
    # Spec change (Fable 5.2, 2026-11-11, for dreeves's README item [SYC]: "a different styling on the chart ... for
    # cells for which we know they're red conditional on the Symmetry Conjecture being true"): one more key, ifsym,
    # before cols: a list of [n, hi, file], rising in n, one per n: m*(n) <= hi if BGPW's Symmetry Conjecture holds,
    # hi from the column's lo to one below its own hi, file the program of proofs/ that checks the proofs it rests on.
    # Spec change (Opus 5.5, 2026-11-18; dreeves: "there should be no "found here" ... show the expandable hex code for
    # everything"): one more key, codes, before cols (q_every_example_has_its_code); examples in its place since that
    # night (his point 10: every example's source linked).
    js, got = disk()
    body = ''.join(line for line in js.splitlines(True) if not line.startswith('//'))
    assert body.startswith('const MSTAR = ') and body.endswith('};\n') and body.count(';') == 1, body[:80]
    assert json.loads(body[len('const MSTAR = '):-2]) == got['m'] and got['keys'] == [], got['keys']
    M = got['m']
    # nmax: 2048 since 2026-11-10 ([BOU]), 1024 from 2026-10-27 until then
    assert list(M) == ['nmax', 'mtop', 'mtopAt', 'past', 'ifsym', 'examples', 'cols'] and M['nmax'] == 4096 == mstar.NMAX and len(M['cols']) == 4096
    assert all(type(n) is int and 2 <= n <= M['nmax'] and n % 2 == 0 and type(hi) is int and M['cols'][n - 1][0] <= hi < M['cols'][n - 1][1]
               and re.fullmatch(r'proofs/[\w.]+\.py', file) and os.path.isfile(os.path.join(HERE, file)) for n, hi, file in M['ifsym']), M['ifsym']
    assert [n for n, _, _ in M['ifsym']] == sorted({n for n, _, _ in M['ifsym']}), M['ifsym']
    # Spec change (Opus 5.5, 2026-11-19; dreeves: "yes, full anti-magic, add the new entries"): past holds rows, [n, lo,
    # hi, loWhy, hiWhy], rising in n past nmax, each [lo, hi, loWhy, hiWhy] of a column's form (checked with the columns
    # below), so that each such length has its entry in the appendix (q_lengths_past_the_chart_have_rows); [n, m,
    # label] until then, m the exact order of the sequence and label its example's.
    assert all(type(n) is int and n > M['nmax'] for n, *_ in M['past']), M['past']
    assert [n for n, *_ in M['past']] == sorted({n for n, *_ in M['past']}), M['past']
    at = M['mtopAt']
    assert type(at) is list and at and all(type(n) is int and n > M['nmax'] and n % 2 == 0 for n in at), at
    assert at == sorted(at), at                  # order m + 1 at n has order m there
    T = M['mtop']
    assert type(T) is int and T == max(c[1] for c in M['cols']) + 1
    # (a join a, b, a since 2026-11-18, whose sequence is (-1)^lo-symmetric: mstar.explicit_lo; a, b until then)
    forms_lo = {'none': (), 'example': (str,), 'file': (str, str), 'join': (int, int, int), 'product': (int, int), 'table2': (),
                'page': (str,)}
    forms_hi = {'odd': (), 'two': (), 'norm': (int,), 'residue': (int,), 'proof': (str,), 'prop44': (), 'table2': (), 'page': (str,)}   # proof: since 2026-11-10 (mstar.PROOFS); prop44: since 2026-11-11 (mstar.prop44)
    for n, c in [*enumerate(M['cols'], 1), *((n, c) for n, *c in M['past'])]:   # (past's rows too since 2026-11-19)
        assert len(c) == 4, n
        lo, hi, lw, hw = c
        assert type(lo) is int and type(hi) is int and 0 <= lo <= hi, (n, c)   # (a column's hi < T: T is max hi + 1, above)
        for why, forms in ((lw, forms_lo), (hw, forms_hi)):
            assert type(why) is list and why and why[0] in forms, (n, why)
            assert tuple(type(x) for x in why[1:]) == forms[why[0]], (n, why)
        assert (lw == ['none']) == (n % 2 == 1) == (hw == ['odd']), (n, c)
        # the cells' classes; cf among them since 2026-11-11, cg since 2026-12-06 (q_page_parse's spec changes)
        assert lw[0] != 'page' or lw[1] in ('s', 'c', 'j', 'a', 'ca', 'cf', 'cg'), (n, lw)
        assert hw[0] != 'page' or hw[1] in ('s', 'c', 'j', 'a', 'ca', 'cf', 'cg'), (n, hw)


def q_every_example_has_its_code():
    # Replicata: mstar.js on disk, its codes and its columns; mstar.explicit().
    # Expectata (Opus 5.5, 2026-11-18; dreeves: "there should be no "found here". what does "here" mean? totally
    # ambiguous. show the expandable hex code for everything"): codes lists [n, code] for exactly the columns whose lower
    # bound is an example, rising in n; each code has n/8 hex digits rounded up, its bits past the left half's n/2 are
    # 0, and read in BGPW's convention at the column's lo (mstar.from_rp: the left half, then its mirror times
    # (-1)^lo) it is that example, mstar.explicit()'s sequence of length n under its label, of order exactly lo
    # (synthetic division here).  So brute force's examples are (-1)^m-symmetric (mstar.symmetric), and every example's
    # code is one the page can expand.
    # Spec change (that night; dreeves's point 10: "so many formatting and other inconsistencies"): examples, [n, code,
    # source], in place of codes, [n, code]: each example's source too, where its label links: the paper's table for
    # BGPW's, the OEIS for Thue–Morse, the repository's file for those made or held by a program, and for one of this
    # page, its entry in the appendix, #entry-n, for n not of a class (its code there, #n:lo, until later that night,
    # when that turned out to break dreeves's rule of 2026-11-07 that a link to a code is its name in math).
    # Resultata before: no codes: of the 124 examples, the 47 that the page did not show (BGPW's Tables 4 and 5,
    # Thue–Morse, brute force's and one of overnight_v5's) had a label alone.
    # Spec change (later that night, for dreeves's sign-off; his "making all witnesses conforming sounds great"): 130
    # examples, not 124: the six of mstar.FOUND that no product or join of conforming columns reaches (136, 152, 1328,
    # 1360, 1424, 1456).
    # Spec change (Opus 5.5, 2026-11-19; dreeves: "yes, full anti-magic, add the new entries"): examples lists the rows
    # whose lower bound is an example, past's rows too, as each such length has its entry: 137, the seven sequences
    # longer than NMAX among them (the columns' alone, 130, until then).
    # (139 since 2026-11-21, Fable 5.2: the sequences of order 13 at 2480 and 2512, past the chart, are in the Symmetry section; dreeves: "you can change thm 1
    # etc if you're only changing numbers".)
    _, got = disk()
    M = got['m']
    rows, ex = {**dict(enumerate(M['cols'], 1)), **{n: c for n, *c in M['past']}}, mstar.explicit()
    examples = [n for n, c in rows.items() if c[2][0] == 'example']
    # (Fable 5.2, 2026-11-21, with quals_index's q_powers_of_2_on_the_page_follow_pow2_js: however many examples there are; 139 until then, a count changed at every new sequence.)
    assert [n for n, _, _ in M['examples']] == examples and examples, (len(M['examples']), len(examples))
    for n, _, source in M['examples']:
        label = rows[n][2][1]
        assert source == mstar.SOURCES.get(label, f'#entry-{n}') and (label in mstar.SOURCES or n % 4 == 0), (n, label, source)
    for n, code, _ in M['examples']:
        lo, label = rows[n][0], rows[n][2][1]
        bits = bin(int(code, 16))[2:].zfill(4 * len(code))
        a = mstar.from_rp(code, lo, n)
        assert len(code) == -(-n // 8) and set(bits[n // 2:]) <= {'0'} and a == ex[n, label] and exact_order_div(a) == lo, (n, code)


def q_ifsym_follows_from_the_symmetric_only_proofs():
    # Replicata: mstar.ifsym_of on made-up columns and made-up sets of cells (n, m), each standing for a proof that no
    # (-1)^m-symmetric sequence of length n has order m, which rules out the (-1)^k-symmetric sequences of exact order
    # k = m, m + 2, ...; then mstar.js's ifsym on disk, mstar.symtrees() (the kept proofs that proofs/symtree.py
    # lists, each checked) and the directories of those proofs.
    # Expectata (the README's [SYC]; BGPW's conjecture: a sequence of exact order k has a (-1)^k-symmetric one of
    # exact order k beside it): for a column with bounds lo and hi, the bound if the conjecture holds is the least h
    # from lo up such that every k from h + 1 to hi is ruled out, listed as [n, h, mstar.SYMTREE] only where h < hi.
    # A proof at the column's hi alone lowers it by one; with the proof at hi - 1 too, by two; the proof at hi - 1
    # alone, by none (order hi is still open); a proof at hi - 2 covers hi but not hi - 1; proofs at orders above hi
    # or at other lengths change nothing; and a set of proofs that rules out the (-1)^lo-symmetric sequences of exact
    # order lo, where a sequence of order lo is known, refutes the conjecture (or is wrong), which is not data for
    # the chart: an assertion fails.
    # On disk: [[480, 13, 'proofs/symtree.py']], from the one kept proof, searches/formtree/cells/480_14_sym (no
    # symmetric sequence of length 480 has order 14; 2026-11-11, scratch/s480-20261111): 480:14 is the chart's first
    # cell red if the conjecture holds, and the column's own bounds are as they were, 12 to 14.
    # Resultata before: mstar.py had no ifsym_of, and mstar.js no such key.
    # Spec change (Fable 5.2, 2026-11-13: the antisymmetric search at 480:13, in the prover's fold mode, closed that
    # evening with no open node, 25,529 tasks and 72,378,773 nodes; its proof is kept as
    # searches/formtree/cells/480_13_antisym, the second line of symtree.TREES): on disk [[480, 12, 'proofs/symtree.py']],
    # from the two kept proofs (no symmetric sequence of length 480 has order 14, no antisymmetric one order 13), so
    # 480:13 is red if the conjecture holds too, and m*(480) = 12 then; the column's own bounds stay 12 to 14.
    # Spec change (Opus 5.5, 2026-11-17: the unconditional form tree at 480:14 closed, kept as
    # searches/formtree/cells/480_14, q_kept_form_trees_bound_the_chart): the column's own bounds are 12 to 13, so
    # 480:14 is red with no conjecture, and ifsym is still [[480, 12, 'proofs/symtree.py']], for 480:13 alone.
    made = [[0, 0, ['none'], ['odd']]] * 100
    def column(n, lo, hi): made[n - 1] = [lo, hi, ['example', 'x'], ['two']]
    column(48, 12, 14); column(64, 5, 9); column(80, 3, 3)
    f = mstar.SYMTREE
    assert mstar.ifsym_of(made, set()) == []
    assert mstar.ifsym_of(made, {(48, 14)}) == [[48, 13, f]]
    assert mstar.ifsym_of(made, {(48, 14), (48, 13)}) == [[48, 12, f]]
    assert mstar.ifsym_of(made, {(48, 13)}) == []
    assert mstar.ifsym_of(made, {(48, 16), (50, 14), (80, 4)}) == []
    assert mstar.ifsym_of(made, {(64, 9), (64, 8), (64, 7), (48, 14)}) == [[48, 13, f], [64, 6, f]]
    assert mstar.ifsym_of(made, {(64, 6), (64, 9)}) == [[64, 7, f]]      # 8 by the proof at 6, 9 by its own; 7 is open
    for trees in ({(64, 5), (64, 6)}, {(48, 12)}, {(64, 3)}, {(80, 3)}, {(80, 1)}):   # each rules out exact order lo: 5, 12, 5, 3, 3
        try:
            mstar.ifsym_of(made, trees)
        except AssertionError as e:
            assert 'Symmetry Conjecture' in str(e), e
        else:
            raise AssertionError(('a set of proofs that refutes the conjecture gave a bound', trees))
    # 2026-12-07 (Opus 5.5; dreeves, of quals that each new result broke: "if there's a way to revamp these quals so this
    # doesn't keep happening, without weakening them, that would be great"): SPEC CHANGE. Today's ifsym is held to
    # ifsym_of on today's columns and kept trees, and [[480, 12, f]] to ifsym_of on BEFORE_BATCH's columns with that
    # day's two trees; the kept trees include those two, and 480's column is no looser than that day's [12, 13]
    # (q_no_column_loosens). Until then today's ifsym, trees and column were held to [[480, 12, f]], {(480, 14),
    # (480, 13)} and [12, 13], so a proof or a sequence at 480, or a new kept tree, turned this red.
    _, got = disk()
    assert got['m']['ifsym'] == mstar.ifsym_of(cols(), mstar.symtrees()), got['m']['ifsym']
    assert mstar.ifsym_of(before_batch()['cols'], {(480, 14), (480, 13)}) == [[480, 12, f]]
    assert mstar.symtrees() >= {(480, 14), (480, 13)}, mstar.symtrees()


def q_mstar_js_is_current():
    # Replicata: mstar.js on disk, and mstar.js_text(mstar.columns()) generated now.
    # Expectata: the same text, which is "const MSTAR = " + the JSON object + ";" (and a comment line).
    js, got = disk()
    assert js == mstar.js_text(cols())
    assert got['m']['cols'] == [list(c) for c in cols()]


def q_columns_rebuilt():
    # Replicata: every column whose loWhy is example, join, product or none, rebuilt from mstar.js's columns alone
    # (a join from its parts' columns, recursively), with mstar.explicit() for the examples.
    # Expectata: a +-1 sequence of length n divisible by (x-1)^lo (synthetic division); a join's parts sum to n and a
    # product's multiply to n, both parts' loWhy are themselves explicit, and lo is the lesser (join) or the sum
    # (product) of the parts' lo; an example's label is in mstar.explicit() at length n.
    _, got = disk()
    cs, ex = got['m']['cols'], mstar.explicit()
    for n in range(1, mstar.NMAX + 1):
        lo, hi, why, _ = cs[n - 1]
        if why[0] not in EXPLICIT: continue
        a = rebuild(n, cs, ex)
        assert len(a) == n and set(a) <= {1, -1} and divides_order(a, lo), (n, why)
        if why[0] in ('join', 'product'):
            # (2026-11-18: a join's parts any number, a, b, a since that day; its lengths' sum and its parts' least lo)
            parts = why[1:]
            assert all(cs[k - 1][2][0] in EXPLICIT for k in parts), (n, why)
            rule = {'join': lambda: (sum(parts), min(cs[k - 1][0] for k in parts)),
                    'product': lambda: (parts[0] * parts[1], cs[parts[0] - 1][0] + cs[parts[1] - 1][0])}
            assert rule[why[0]]() == (n, lo), (n, why)


def q_every_witness_is_conforming():
    # 2026-11-18 (Opus 5.5; dreeves, of a witness neither symmetric nor antisymmetric: "for now let's call such a
    # witness "nonconforming", as in not conforming to the symmetry conjecture", and then: "making all witnesses
    # conforming sounds great").
    # Replicata: every column of mstar.js whose lower bound has a sequence behind it (none, example, join or product),
    # that sequence rebuilt from mstar.js's columns alone (rebuild); and, for a control, the join p_8 v p_44 of the
    # chart's own sequences, 52's witness until that day.
    # Expectata: each one (-1)^lo-symmetric, f_(n-1-i) = (-1)^lo f_i, as BGPW's Symmetry Conjecture has its sequences,
    # so that its code in BGPW's convention, its left half, holds it whole, and of exact order lo, as the page's click
    # on that code demands (page/codes.js: power sums equal below lo, unequal at lo); the control neither symmetric nor
    # antisymmetric, and 36's sequence, of exact order 3, not taken for one of order 2.
    # Resultata before: the joins of 871 columns (34, 36, 38, ...) were neither.
    _, got = disk()
    cs, ex = got['m']['cols'], mstar.explicit()
    mirrored = lambda a, s: all(a[-1 - i] == s * t for i, t in enumerate(a))
    holds = lambda a, lo: mirrored(a, (-1) ** lo) and exact_order_div(a) == lo
    bad = [n for n, (lo, _, why, _) in enumerate(cs, 1) if why[0] in EXPLICIT and not holds(rebuild(n, cs, ex), lo)]
    assert bad == [], (len(bad), bad[:12])
    control = rebuild(8, cs, ex) + rebuild(44, cs, ex)
    assert not mirrored(control, 1) and not mirrored(control, -1) and holds(rebuild(36, cs, ex), 3) and not holds(rebuild(36, cs, ex), 2)


def q_every_witness_starts_with_plus():
    # 2026-11-25 (Opus 5.5; dreeves, of the intro's hex codes, whose 1 bits mark one part of a witness, as BGPW's
    # characteristic function of A does: "can we make it be true that partition A of every witness is the one
    # containing 0?").
    # Replicata: every code of mstar.js's examples (the page's, BGPW's tables', the generator's, those past the
    # chart), and every column's sequence rebuilt from mstar.js's columns alone (rebuild); for a control, the code of
    # 432 with every hex digit complemented.
    # Expectata: each code's first bit 1 and each sequence's first sign +1, so that A, the part its 1 bits and +1s
    # mark, holds 0.  A product's first sign is the product of its parts' first signs and a join's is its first
    # part's, so the joins of Figure 2, of products of these sequences and Thue-Morse's, start with +1 too.  The
    # control decodes to 432's sequence negated, the same bipartition with its parts swapped, and its first bit is 0.
    # Resultata before: the codes of 400:9, 432:11 and 560:10 began with a 0 bit, and the sequences of the columns
    # 400, 432, 560, 864 (2 # 432) and 1120 (2 # 560) with -1.
    _, got = disk()
    cs, ex = got['m']['cols'], mstar.explicit()
    bad = [(n, h[:8]) for n, h, _ in got['m']['examples'] if int(h[0], 16) < 8]
    bad += [n for n, (lo, _, why, _) in enumerate(cs, 1) if why[0] in EXPLICIT and rebuild(n, cs, ex)[0] != 1]
    assert bad == [], bad
    h, = (h for n, h, _ in got['m']['examples'] if n == 432)
    flip = ''.join('%X' % (15 - int(d, 16)) for d in h)
    assert int(flip[0], 16) < 8 and v5.from_hex(flip, 11) == [-t for t in v5.from_hex(h, 11)], flip[:8]


def q_lo_reasons():
    # Replicata: every column's lo and loWhy, against the page's values and the explicit sources.
    # Expectata: a table2 or page lo equals the cited lower value, a page lo's who is mstar.EXAMPLE_BY's (whose
    # example the page's remarks credit), and the best explicit construction there is lower (else the checked one
    # would be preferred); an example's lo equals that sequence's exact order.
    _, got = disk()
    cs, ex = got['m']['cols'], mstar.explicit()
    for n, (lo, hi, why, _) in enumerate(cs, 1):
        if why[0] == 'table2': assert mstar.TABLE2[n][0] == lo, n
        if why[0] == 'page': assert mstar.NEW[n][0] == lo and mstar.EXAMPLE_BY[n] == why[1], n
        if why[0] in ('table2', 'page'): assert mstar.explicit_lo()[0][n] < lo, n
        if why[0] == 'example': assert exact_order_div(ex[n, why[1]]) == lo, n


def page_remarks():
    """{n: the rest of the page's remark (its <li> under "Where the new results come from") whose entry lists n}, for
    the n the entries write in digits."""
    html = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
    section = re.search(r'<section class="remarks">(.*?)</section>', html, re.S)[1]
    out = {}
    for ns, body in re.findall(r'<p class="entry">\\\(n = ([\d, ]+)\\\):(.*?)</li>', section, re.S):
        for n in ns.split(', '): out[int(n)] = body
    return out


def q_cited_lo_credits_whose_example():
    # Replicata: every column of mstar.js whose loWhy is ["page", who], and the page's remark whose entry lists its n.
    # Expectata: none since 2026-10-12, when mstar.FOUND made the cited lows at 352, 368, 400, 464 and 496 explicit
    # (EXAMPLE_BY is empty to match); should one come back, its remark credits the example to who, saying "example(s)
    # of order lo found by who." (a cited lo's who names whose example it is; a cited hi's, whose proof, the title).
    _, got = disk()
    remarks = page_remarks()
    cited = {n: c for n, c in enumerate(got['m']['cols'], 1) if c[2][0] == 'page'}
    assert sorted(cited) == sorted(mstar.EXAMPLE_BY) == [], sorted(cited)
    for n, (lo, hi, why, _) in cited.items():
        assert re.search(rf'\b[Ee]xamples? of order {lo} found by {re.escape(why[1])}\.', remarks[n]), (n, why, remarks[n])


def q_hi_reasons():
    # Replicata: every column's hi and hiWhy.
    # Expectata: odd at odd n with hi 0; two with hi = 2^v - 1; norm p with p prime, p not dividing n and hi =
    # norm(n, p); residue M with mstar.RESIDUE[n] = (hi + 1, a chain ending at M, a sweep); proof FILE with
    # mstar.PROOFS[n] = (hi, FILE) (since 2026-11-10: q_1456_is_settled_by_its_proof); prop44 with hi = prop44(n),
    # one less than two(n), at an n below 2^two(n) (since 2026-11-11, a spec change of that day, Fable 5.2's, on
    # dreeves's "first get the chart in sync with all the known results": BGPW's Proposition 4.4, which the chart did
    # not apply; q_proposition_44_keeps_odd_multiples_of_16_at_14_or_less); a citation equal to the
    # cited upper value; and hi is the least of all these candidates, the reason the first least in the order odd,
    # two, norm (by p), residue, proof, prop44, table2, page (so a checked one wins every tie with a citation, and
    # prop44, the newest, takes no column from an older test).
    # Spec change (Fable 5.2, 2026-11-16; dreeves, of Stan Wagon's "standard mod-3 argument" for m*(1024) <= 11, which
    # needs no root of unity: "ok, go ahead with breaking ties in favor of the mod-3 argument", then "i approve the
    # corresponding qual changes"): the residue condition mod 3, in closed form (mstar.residue3, at every even n that 3
    # does not divide), comes right after two and before the norm bound, which at p = 3 it implies; residue 3 is that
    # closed form's own bound, and no claim of mstar.RESIDUE has the chain (3,) any more (44 had it; one now would be
    # dead weight, which q_residue_claims refuses).  Until then the
    # order was odd, two, norm (by p), residue, ..., and every residue M was a claim of mstar.RESIDUE.
    _, got = disk()
    for n, (lo, hi, _, why) in enumerate(got['m']['cols'], 1):
        ranked = ([(0, ['odd'])] * (n % 2) + [(mstar.two(n), ['two'])]
                  + [(mstar.residue3(n), ['residue', 3]) for _ in [0] if n % 2 == 0 and n % 3]
                  + [(mstar.norm(n, p), ['norm', p]) for p in mstar.PRIMES if n % p]
                  + [(m - 1, ['residue', ch[-1]]) for k, (m, ch, _) in mstar.RESIDUE.items() if k == n]
                  + [(h, ['proof', file]) for k, (h, file) in mstar.PROOFS.items() if k == n]
                  + [(mstar.prop44(n), ['prop44'])]
                  + [(h, ['table2']) for k, (_, h) in mstar.TABLE2.items() if k == n and h is not None]
                  + [(h, ['page', who]) for k, (_, h, who) in mstar.NEW.items() if k == n and h is not None])
        assert hi == min(h for h, _ in ranked) and why == next(w for h, w in ranked if h == hi), (n, why, ranked)
        k = why[0]
        if k == 'odd': assert n % 2 and hi == 0
        if k == 'two': assert hi == 2 ** v2(n) - 1
        if k == 'norm': assert sp.isprime(why[1]) and n % why[1] and hi == mstar.norm(n, why[1])
        if k == 'residue' and why[1] == 3: assert n % 3 and hi == mstar.residue3(n) <= mstar.norm(n, 3), n
        if k == 'residue' and why[1] != 3: assert mstar.RESIDUE[n][0] == hi + 1 and mstar.RESIDUE[n][1][-1] == why[1], n
        if k == 'proof': assert mstar.PROOFS[n] == (hi, why[1]), n
        if k == 'prop44': assert hi == mstar.prop44(n) == 2 ** v2(n) - 2 and n < 2 ** (2 ** v2(n) - 1), n
        if k == 'table2': assert mstar.TABLE2[n][1] == hi
        if k == 'page': assert mstar.NEW[n][1] == hi and mstar.NEW[n][2] == why[1]


def q_page_agrees():
    # Replicata: every entry of Table 2 and of the new-results block with n <= NMAX, against mstar.js.
    # Expectata: an exact value v gives lo = hi = v; a range a..b (b open for "≥") contains [lo, hi].
    _, got = disk()
    cs = got['m']['cols']
    for table in (mstar.TABLE2, {n: v[:2] for n, v in mstar.NEW.items()}):
        for n, (a, b) in table.items():
            if n > mstar.NMAX: continue
            lo, hi = cs[n - 1][:2]
            assert a <= lo <= hi <= (b if b is not None else hi), (n, a, b, lo, hi)
            assert a != b or lo == hi == a, n


def q_brute_force_in_bounds():
    # Replicata: brute-forced m*(n) for n = 1..BRUTE_MAX, against mstar.js.
    # Expectata: lo = hi = m*(n) at every such n (the bounds are tight there).
    _, got = disk()
    for n in range(1, mstar.BRUTE_MAX + 1):
        assert got['m']['cols'][n - 1][:2] == [mstar.brute(n)[0]] * 2, n


def q_known_shape():
    # Replicata: mstar.js's columns, by n mod 16.
    # Expectata: odd n: lo = hi = 0; n = 2 mod 4: 1; n = 4: 2; n = 4 mod 8 from 12: 3; n = 8 mod 16: lo = hi, and 7 from
    # 200 on; every gray column (lo < hi) is among the user's 35 multiples of 16, or is 1008 (since 2026-10-27, when the
    # chart reached 1024), or one of PAST_GRAY (since 2026-11-10, when it reached 2048).
    _, got = disk()
    cs = got['m']['cols']
    for n, (lo, hi, _, _) in enumerate(cs, 1):
        if n % 2: assert lo == hi == 0, n
        elif n % 4 == 2: assert lo == hi == 1, n
        elif n % 8 == 4: assert lo == hi == (2 if n == 4 else 3), n
        elif n % 16 == 8: assert lo == hi and (n < 200 or lo == 7), n
        # (Spec change, Opus 5.5, 2026-11-29; dreeves, of a cap at 4096: "worth it": past 2048 no list: the open columns are multiples of 16, as before; which
        # of them they are is what quals_lo_reasons, q_hi_reasons and q_columns_rebuilt re-derive, and dreeves cut the list kept by hand of those up to 1024 and 2048
        # (q_gray_columns, 2026-11-22: it went red at every settled cell).)
        else: assert lo == hi or n in USER_GRAY + PAST_GRAY or (n > 2048 and n % 16 == 0), n


# q_gray_columns, cut on 2026-11-22 (Opus 5.5; dreeves, when it went red only because 1104 was settled at 14: "what was ever
# the point of that qual?", then "ok, i endorse that"): it held mstar.js's gray columns to a hand-kept list (the user's 35 of
# October less each column settled since, and PAST_GRAY past 1024), so it went red at every settled cell, while q_lo_reasons,
# q_hi_reasons and q_columns_rebuilt re-derive every column's bounds from their reasons.  PAST_GRAY stays as q_known_shape's
# allowance.


def q_results_of_2026_10_25():
    # Replicata (regression): mstar.NEW and mstar.js's columns at the n that 2026-10-25's results changed.
    # Expectata: 592, 608 and 656 settled at 10 and credited to Claude and Astra; 848, 880, 896, 928, 944, 976 and 992
    # settled at 11, Claude alone; each lo from its example on the page (["example", "equipow p" + n]); 752's hi 10,
    # Claude and Astra's, the page's (proof752.py), ["page", "ca"]; 288 still Table 2's 9 to 10.  (Until
    # 2026-10-26, when 752 reached order 10 and 832 order 11, q_results_of_2026_10_26's, 752's lo was 9, the join 192 +
    # 560, and 832's the join 240 + 592, which tied the doubling 2 x 416 and came first.)
    _, got = disk()
    cs = got['m']['cols']
    for n in (592, 608, 656): assert mstar.NEW[n] == (10, 10, 'ca') and cs[n - 1][2] == ['example', f'equipow p{n}'], n
    for n in (848, 880, 896, 928, 944, 976, 992):
        assert mstar.NEW[n] == (11, 11, 'c') and cs[n - 1][2] == ['example', f'equipow p{n}'], n
    assert mstar.NEW[752][1:] == (10, 'ca') and cs[752 - 1][1::2] == [10, ['page', 'ca']]
    # Spec change (Claude, 2026-11-08): no clause for 288, which the form-tree proof settled at 9 that day
    # (q_288_is_settled_at_9); until then this qual held it at Table 2's 9 to 10.


def q_results_of_2026_10_26():
    # Replicata (regression): mstar.NEW and mstar.js's columns at the n that 2026-10-26's results changed, and at the
    # two that stay in their grouped remark.
    # Expectata: 752 and 784 settled at 10 and credited to Claude and Astra, 832 settled at 11, Claude alone; each lo
    # from its example on the page (["example", "equipow p" + n]); each hi as before: 752's the page's (proof752.py),
    # 784's the residue condition mod 27 and 832's the norm bound mod 3 (544, 9 to 10 by the join 192 + 352 until 2026-11-03, is settled at 10 by its example:
    # q_results_of_2026_11_03; 688, 9 to 10 by the join 192 + 496 until 2026-11-01, is settled at 10 by its example: q_example_at_688_settles_it).
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[752] == (10, 10, 'ca') and cs[752 - 1] == [10, 10, ['example', 'equipow p752'], ['page', 'ca']]
    assert mstar.NEW[784] == (10, 10, 'ca') and cs[784 - 1] == [10, 10, ['example', 'equipow p784'], ['residue', 27]]
    # (2026-11-16: 832's reason is the residue condition mod 3, ahead of the norm bound since that day: q_hi_reasons)
    assert mstar.NEW[832] == (11, 11, 'c') and cs[832 - 1] == [11, 11, ['example', 'equipow p832'], ['residue', 3]]


def q_example_at_1024_is_checked():
    # Replicata: mstar.explicit()'s sequences of length 1024, mstar.NEW's entry for 2^10, and mstar.js's column 1024
    # (beyond NMAX until 2026-10-27, when the chart reached 1024).
    # Expectata (2026-10-26: Claude's lattice search found an example of order 11 at 1024, which with m*(2^9) = 9 makes
    # 2^10 the first power of 2 beyond Thue-Morse): explicit() has the page's code p1024 (until 2026-10-31 also its set
    # SClaude[11][1024], the same sequence), antisymmetric, of order exactly 11 by synthetic division here, +1 at 0,
    # and Thue-Morse tau_10; NEW[2^10] is (11, 11, 'c'), the norm bound for 3 capping it at 11, and so is
    # mstar.js's column 1024, [11, 11, ["example", "equipow p1024"], ["norm", 3]]; and doubled once and twice it
    # settles 2^11 and 2^12, NEW[2^11] (12, 12, 'c') and NEW[2^12] (13, 13, 'c').
    ex = {label: a for (n, label), a in mstar.explicit().items() if n == 1024}
    assert set(ex) == {'equipow p1024', 'Thue–Morse'}, sorted(ex)
    assert ex['Thue–Morse'] == mstar.thue_morse(10) and exact_order_div(ex['Thue–Morse']) == 10
    # (2026-11-16: column 1024's reason is the residue condition mod 3, ahead of the norm bound since that day, which
    # gives the same 11: q_hi_reasons; ["norm", 3] until then)
    assert disk()[1]['m']['cols'][1024 - 1] == [11, 11, ['example', 'equipow p1024'], ['residue', 3]]
    a = ex['equipow p1024']
    assert exact_order_div(a) == 11 and a[0] == 1, a[:8]
    assert all(a[1023 - i] == -a[i] for i in range(1024))
    assert mstar.NEW[2 ** 10] == (11, 11, 'c') and mstar.norm(1024, 3) == mstar.residue3(1024) == 11, mstar.NEW.get(2 ** 10)
    assert [mstar.NEW.get(2 ** k) for k in (11, 12)] == [(12, 12, 'c'), (13, 13, 'c')]


def q_lengths_from_1002_to_1024():
    # Replicata (regression): mstar.js's columns 1002 to 1024, which the chart gained on 2026-10-27 (dreeves, relaying
    # Stan Wagon: "could the table and the chart go up to 1024 as the natural stopping point, instead of 1000?"), and
    # mstar.RESIDUE's claim at 1008.
    # Expectata: n = 2 mod 4 is 1 and n = 4 mod 8 is 3, by joins and the two lemma; 1016 is 7, the most the two lemma
    # allows an odd multiple of 8; 1024 is 11, its example and the norm bound for 3; and 1008 is 13 (since 2026-11-03: 13 from the page's example of order 13,
    # searches/pinned/; 12 to 13 before), 12 from the page's example p1008 (2026-10-28, w12.py's symmetric example of order 12; 11 from 2026-10-27 night, w11.py's
    # antisymmetric one, and 10 before, from the join 240 + 768, the least of its two parts, 10 and 11), and order 14
    # ruled out by the residue condition mod 5 (the
    # claim (14, (5,), 'digits'), found by scratch/upto1024/residue1008.py in both sweeps, where orders 15 and 14 die
    # mod 5 at once), as at 672, 768 and 912; the two lemma and the norm bound for 5 allow 15.
    cs = disk()[1]['m']['cols']
    want = {n: [1, 1] if n % 4 == 2 else [3, 3] if n % 8 == 4 else None for n in range(1002, 1025, 2)}
    assert all(cs[n - 1][:2] == v for n, v in want.items() if v), [(n, cs[n - 1]) for n in want]
    assert cs[1016 - 1][:2] == [7, 7] and cs[1016 - 1][3] == ['two'], cs[1016 - 1]
    assert cs[1024 - 1][:2] == [11, 11] and cs[1008 - 1] == [13, 13, ['example', 'equipow p1008'], ['residue', 5]], cs[1008 - 1]
    assert [cs[n - 1][0] for n in (240, 768)] == [10, 13]          # 768's lo 11, the join's other part, until 2026-10-28; 12 until 2026-11-03
    assert mstar.RESIDUE[1008] == (14, (5,), 'digits') and mstar.two(1008) == mstar.norm(1008, 5) == 15
    assert mstar.NEW[1008] == (13, 13, 'c'), mstar.NEW.get(1008)


def q_example_at_816_raises_its_lo():
    # Replicata: mstar.NEW and mstar.js's column at 816, and mstar.NEW at 2^41.
    # Expectata (2026-10-26: Claude's lattice search, w11.py at 816 without go800f's last-orbit table, found an
    # antisymmetric example of order 11 there; 2026-10-28: w12.py found a symmetric example of order 12 there, which
    # replaced it as p816): 816 is 12, Claude alone, its lo the page's example
    # (["example", "equipow p816"]) and its hi, since 2026-11-03, its pin tree (q_pin_trees_settle_432_and_816: 12 to 14 until then, its hi the norm bound for the residue sums mod 5); and 2^41 is 46 to 50
    # (45 to 50 before), 816 being among the blocks of the first power of 2 known to beat Thue-Morse by 5.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[816] == (12, 12, 'c') and cs[816 - 1] == [12, 12, ['example', 'equipow p816'], ['page', 'c']], cs[816 - 1]
    # (Fable 5.2, 2026-11-21, with quals_index's q_powers_of_2_on_the_page_follow_pow2_js: the cell of 2^41, (46, 50, 'c') until then, is no longer asked here: its low is 47 since the sequence at 2^13, and
    # the cells of the powers of 2 are held to pow2.js there.)


def q_examples_at_720_and_1008_raise_their_lo():
    # Replicata: mstar.NEW and mstar.js's columns at 720 and 1008.
    # Expectata (2026-10-27: Claude's lattice search, w11.py at 720 and at 1008 (scratch/w1008), found antisymmetric
    # examples of order 11 there; 2026-10-28: w12.py found a symmetric example of order 12 at 1008, which replaced its
    # order-11 one as p1008; that evening Astra's faster w12 found one at 720, which replaced its order-11 one as p720;
    # 2026-11-03: searches/pinned/ found an antisymmetric example of order 13 at 1008, 12 to 13 until then, and the beam
    # campaign (scratch/beam-campaign-20261103/) one at 720, 12 to 14 until then: q_example_at_720_reaches_order_13):
    # 720 is 13 to 14 and 1008 is 13, Claude alone, each lo the page's example
    # (["example", "equipow p720"], ["example", "equipow p1008"]) and each hi still its residue claim (order 15
    # mod 16 at 720, order 14 mod 5 at 1008).
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[720] == (13, 14, 'c') and cs[720 - 1] == [13, 14, ['example', 'equipow p720'], ['residue', 16]], cs[720 - 1]
    assert mstar.NEW[1008] == (13, 13, 'c') and cs[1008 - 1] == [13, 13, ['example', 'equipow p1008'], ['residue', 5]], cs[1008 - 1]


def q_example_at_768_raises_its_lo():
    # Replicata: mstar.NEW and mstar.js's column at 768.
    # Expectata (2026-10-28 evening: Claude's lattice search w12.py found symmetric examples of order 12 at 768, seeds 1
    # and 3): 768 is 12 to 13, Claude alone, its lo the page's example (["example", "equipow p768"]; 11 before, by
    # doubling 384) and its hi still the residue condition mod 5 at order 14.
    _, got = disk()
    cs = got['m']['cols']
    # Since 2026-11-03, 13 to 13: the beam campaign's plan 6 found an example of order 13 (q_example_at_768_reaches_order_13).
    assert mstar.NEW[768] == (13, 13, 'c') and cs[768 - 1] == [13, 13, ['example', 'equipow p768'], ['residue', 5]], cs[768 - 1]


def q_example_at_912_raises_its_lo():
    # Replicata: mstar.NEW and mstar.js's column at 912.
    # Expectata (2026-10-28: Claude's lattice search w12.py, the symmetric order-12 port of w11.py, found a symmetric
    # example of order 12 at 912; 2026-11-03: searches/pinned/ found an antisymmetric example of order 13 there, 12 to 13 until then): 912 is 13, Claude alone,
    # its lo the page's example (["example", "equipow p912"]) and its hi still the residue condition mod 5 at order 14.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[912] == (13, 13, 'c') and cs[912 - 1] == [13, 13, ['example', 'equipow p912'], ['residue', 5]], cs[912 - 1]


def q_examples_at_576_and_624_raise_their_lo():
    # Replicata: mstar.NEW and mstar.js's columns at 576 and 624.
    # Expectata (2026-10-31: Claude's lattice search scratch/w11-624-576/w11.py, scratch/w13/w13.py at antisymmetric
    # order 11 with its ranked pool kept to configurations whose exact q is below h, found antisymmetric examples of
    # order 11 at 576 and 624; 2026-11-03: searches/pinned/ found symmetric examples of order 12 there, 11 to 12 until then): each is 12, Claude alone, its lo the
    # page's example (["example", "equipow p<n>"]) and its hi still the residue condition at order 13 (mod 5 at 576, mod 25 at 624).
    # Resultata before: 576 was 10 to 12, its lo the join 240 + 336, 624 was 10 to 12, its lo the join 240 + 384.
    _, got = disk()
    cs = got['m']['cols']
    for n, M in ((576, 5), (624, 25)):
        assert mstar.NEW[n] == (12, 12, 'c'), (n, mstar.NEW[n])
        assert cs[n - 1] == [12, 12, ['example', f'equipow p{n}'], ['residue', M]], (n, cs[n - 1])


def q_example_at_528_raises_its_lo():
    # Replicata: mstar.NEW and mstar.js's column at 528.
    # Expectata (2026-10-31: Claude's lattice search scratch/w11-624-576/w11.py, at antisymmetric order 11, found
    # seven antisymmetric examples of order 11 at 528, one per seed of its first batch): 528 is 11 to 12, Claude alone
    # (both bounds Claude's), its lo the page's example ["example", "equipow p528"] (the order-11 code, which
    # mstar.explicit keeps over the order-10 p528 of the same label) and its hi still the residue condition at order
    # 13 mod 5.
    # Resultata before: 528 was 10 to 12, Claude and BGPW, its lo the symmetric example p528 of order 10.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[528] == (11, 12, 'c'), mstar.NEW[528]
    assert cs[527] == [11, 12, ['example', 'equipow p528'], ['residue', 5]], cs[527]


def q_example_at_672_raises_its_lo():
    # Replicata: mstar.NEW and mstar.js's column at 672.
    # Expectata (2026-11-01: Claude's lattice search scratch/w11-624-576/w12/w12.py found a symmetric example of order
    # 12 at 672): 672 is 12 to 13, Claude alone, its lo the page's example (["example", "equipow p672"]) and its
    # hi still the residue condition at order 14 mod 5.
    # Resultata before: 672 was 11 to 13, its lo the product 2 * 336.
    _, got = disk()
    cs = got['m']['cols']
    # Since 2026-11-04, 13 to 13: searches/tilted/ found an example of order 13 (q_example_at_672_reaches_order_13).
    assert mstar.NEW[672] == (13, 13, 'c'), mstar.NEW[672]
    assert cs[671] == [13, 13, ['example', 'equipow p672'], ['residue', 5]], cs[671]


def q_example_at_688_settles_it():
    # Replicata: mstar.NEW and mstar.js's column at 688.
    # Expectata (2026-11-01: Claude's lattice search scratch/w11-624-576/w10s/w10s.py found a symmetric example of order
    # 10 at 688): 688 is settled at 10, Claude alone, its lo the page's example (["example", "equipow p688"]) and its hi
    # still the residue condition at order 11 mod 3.
    # Resultata before: 688 was 9 to 10, its lo the join 192 + 496.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[688] == (10, 10, 'c'), mstar.NEW[688]
    assert cs[687] == [10, 10, ['example', 'equipow p688'], ['residue', 3]], cs[687]


def q_results_of_2026_11_03():
    # Replicata: mstar.NEW and mstar.js's columns at the n of 2026-11-03's examples, found by the pinned search (searches/pinned/).
    # Expectata: each is settled, Claude alone, its lo the page's example (["example", "equipow p<n>"]) and its hi as before: 544 at 10 (the norm bound for 3,
    # order 11), 576 at 12 (order 13 mod 5), 624 at 12 (order 13 mod 25), 912 at 13 (order 14 mod 5), 960 at 15 (order 16 mod 7), 1008 at 13 (order 14 mod 5).
    # Resultata before: 544 was 9 to 10 (the join 192 + 352), 576 and 624 were 11 to 12, 912 and 1008 were 12 to 13, and 960 was 13 to 15 (2 * 480).
    _, got = disk()
    cs = got['m']['cols']
    # (2026-11-16: 544's reason is the residue condition mod 3, ahead of the norm bound since that day: q_hi_reasons)
    for n, m, hw in ((544, 10, ['residue', 3]), (576, 12, ['residue', 5]), (624, 12, ['residue', 25]), (912, 13, ['residue', 5]),
                     (960, 15, ['residue', 7]), (1008, 13, ['residue', 5])):
        assert mstar.NEW[n] == (m, m, 'c'), (n, mstar.NEW[n])
        assert cs[n - 1] == [m, m, ['example', f'equipow p{n}'], hw], (n, cs[n - 1])


def q_example_at_720_reaches_order_13():
    # Replicata: mstar.NEW and mstar.js's column at 720.
    # Expectata (2026-11-03: the beam campaign's lattice search, scratch/beam-campaign-20261103/, pinned_beam.py of scratch/pinned-fast-20261103/,
    # found an antisymmetric example of order 13 at 720): 720 is 13 to 14, Claude alone, its lo the page's example (["example", "equipow p720"]) and
    # its hi as before (['residue', 16]).
    # Resultata before: 720 was 12 to 14, its lo the page's example of order 12.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[720] == (13, 14, 'c') and cs[720 - 1] == [13, 14, ['example', 'equipow p720'], ['residue', 16]], cs[720 - 1]


def q_pin_trees_settle_432_and_816():
    # Replicata: mstar.NEW and mstar.js's columns at 432 and 816, and the proof files that the page cites for their upper bounds.
    # Expectata (2026-11-03: proofs/pintree_432_12.json.gz and proofs/pintree_816_13.json.gz, which proofs/pintree.py and proofs/pintree_second.py check: quals_pintree): 432 is settled at 11 and 816 at 12, Claude alone, each lo still the
    # page's example, each hi the page's proof; every n below 480 then has hi below 12, so that 480, which has an example of order 12, is the smallest length of order 12.
    # Resultata before: 432 was 11 to 12, its hi the residue condition mod 5 at order 13; 816 was 12 to 14, its hi the norm bound mod 5 at order 15.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[432] == (11, 11, 'c') and cs[432 - 1] == [11, 11, ['example', 'equipow p432'], ['page', 'c']], cs[432 - 1]
    assert mstar.NEW[816] == (12, 12, 'c') and cs[816 - 1] == [12, 12, ['example', 'equipow p816'], ['page', 'c']], cs[816 - 1]
    assert next(n for n, c in enumerate(cs, 1) if c[1] >= 12) == 480 and cs[480 - 1][0] == 12
    for name in ('pintree_432_12.json.gz', 'pintree_816_13.json.gz'): assert os.path.exists(os.path.join(HERE, 'proofs', name)), name


def q_example_at_768_reaches_order_13():
    # Replicata: mstar.NEW and mstar.js's column at 768.
    # Expectata (2026-11-03: the beam campaign's lattice search, scratch/beam-campaign-20261103/, pinned_beam.py of scratch/pinned-fast-20261103/,
    # found an antisymmetric example of order 13 at 768): 768 is 13 to 13, Claude alone, its lo the page's example (["example", "equipow p768"]) and
    # its hi as before (['residue', 5]).
    # Resultata before: 768 was 12 to 13, its lo the page's example of order 12.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[768] == (13, 13, 'c') and cs[768 - 1] == [13, 13, ['example', 'equipow p768'], ['residue', 5]], cs[768 - 1]


def q_example_at_672_reaches_order_13():
    # Replicata: mstar.NEW and mstar.js's column at 672.
    # Expectata (2026-11-04: the tilted search, searches/tilted/, found an antisymmetric example of order 13 at 672): 672 is 13 to 13,
    # Claude alone, its lo the page's example (["example", "equipow p672"]) and its hi as before (['residue', 5]).
    # Resultata before: 672 was 12 to 13, its lo the page's example of order 12.
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[672] == (13, 13, 'c') and cs[672 - 1] == [13, 13, ['example', 'equipow p672'], ['residue', 5]], cs[672 - 1]


def q_288_is_settled_at_9():
    # Replicata: mstar.NEW and mstar.js's column at 288.
    # Expectata (2026-11-08: the form-tree proof, searches/formtree/ and proofs/formtree.py, finished with no open
    # node, and proofs/formtree.py assemble accepted its verdicts: no sequence of length 288 has order 10): 288 is 9 to
    # 9, Claude and BGPW, its lo as before (the product 2 · 144 of BGPW's example, ['product', 2, 144]) and its hi the
    # page's (['page', 'j']).
    # Resultata before: 288 was 9 to 10, not among the new results, its hi BGPW's Table 2 (['table2']).
    _, got = disk()
    cs = got['m']['cols']
    assert mstar.NEW[288] == (9, 9, 'j') and cs[288 - 1] == [9, 9, ['product', 2, 144], ['page', 'j']], cs[288 - 1]


def q_1456_is_settled_by_its_proof():
    # Replicata: mstar.PROOFS, mstar.js's column 1456, and proofs/proof1456.py.
    # Expectata (dreeves, 2026-11-10, when the chart had come to reach 1456 and showed it open at order 12, against the
    # page's m*(1456) = 11 of 2026-11-07: "first get the chart in sync with all the known results"): PROOFS gives 1456
    # the upper bound 11 by proofs/proof1456.py, a file here whose length and order are 1456 and 12 and whose check of
    # its certificate passes (mstar.proved, which columns() runs); mstar.js's column 1456 is [11, 11, ["join", 432,
    # 1024], ["proof", "proofs/proof1456.py"]]; and proved refuses the same file for another length or bound.
    # Resultata before: [11, 12, ["join", 432, 1024], ["norm", 3]]: the chart knew no proof outside the page's tables.
    _, got = disk()
    # (mstar.PROOFS == {1456: ...} until 2026-11-11, when 1248 got a proof of its own: q_1248_is_settled_by_its_proof)
    assert mstar.PROOFS[1456] == (11, 'proofs/proof1456.py'), mstar.PROOFS
    assert all(os.path.isfile(os.path.join(HERE, file)) for _, file in mstar.PROOFS.values())
    # Spec change (Opus 5.5, 2026-11-18, for dreeves's sign-off; his "making all witnesses conforming sounds great"): the
    # lower bound's reason an example, the code of the antisymmetric p_240 v p_976 v -p_240 (mstar.FOUND), in place of
    # the join 432 + 1024, neither symmetric nor antisymmetric; the upper bound's, this qual's point, unchanged.
    assert got['m']['cols'][1455] == [11, 11, ['example', 'pagegen/mstar.py'], ['proof', 'proofs/proof1456.py']], got['m']['cols'][1455]
    mstar.proved(1456, 11, 'proofs/proof1456.py')
    for n, hi in ((1456, 10), (1472, 11)):
        try: mstar.proved(n, hi, 'proofs/proof1456.py')
        except AssertionError: continue
        raise AssertionError((n, hi))


def q_1248_is_settled_by_its_proof():
    # 2026-11-11 (Codex's proof, proofs/proof1248.py, checked by two more programs of Codex's and a third time by Fable 5.2, scratch/rec1248-20261111/check14.py,
    # which derives the residue profiles from the definition of order and takes from the file only its certificates' numbers; Codex: "The recording request is
    # ready: PROOFS[1248]=(13,'proofs/proof1248.py')").
    # Replicata: mstar.PROOFS, mstar.js's column 1248, and proofs/proof1248.py.
    # Expectata: PROOFS gives 1248 the upper bound 13 by proofs/proof1248.py, a file here whose length and order are 1248 and 14 and whose check of its
    # certificates passes (mstar.proved, which columns() runs); mstar.js's column 1248 is [13, 13, ["product", 2, 624], ["proof", "proofs/proof1248.py"]], its
    # lower bound the product tau_1 # p624 as before; and proved refuses the same file for another length or bound.
    # Resultata before: [13, 15, ["product", 2, 624], ["norm", 5]]: the chart left orders 14 and 15 open at 1248.
    _, got = disk()
    assert mstar.PROOFS[1248] == (13, 'proofs/proof1248.py'), mstar.PROOFS
    assert os.path.isfile(os.path.join(HERE, 'proofs/proof1248.py'))
    assert got['m']['cols'][1247] == [13, 13, ['product', 2, 624], ['proof', 'proofs/proof1248.py']], got['m']['cols'][1247]
    mstar.proved(1248, 13, 'proofs/proof1248.py')
    for n, hi in ((1248, 12), (1264, 13)):
        try: mstar.proved(n, hi, 'proofs/proof1248.py')
        except AssertionError: continue
        raise AssertionError((n, hi))


def q_residue_proofs_close_seven_cells_above_2048():
    # Replicata: the four lengths with new residue proofs on 2026-11-29.
    # Expectata: the chart uses the verified bound at each length, links its
    # checker and retains its lower construction. A stronger claim fails.
    # Resultata before: 2240, 2400, 3264 and 3456 had upper bounds 13, 21, 18, 18.
    _, got = disk()
    # 2026-12-01 (Opus 5.5; dreeves, of the pins that each batch moves: "if there's a best-of-all-worlds way to make
    # these less wolf-crying, that would be good"): each proved upper bound and its checker pinned; the lower bound
    # and its construction the generator's own from explicit sequences alone (mstar.explicit_lo), which no proof
    # changes (until then the lower bounds were pinned too, 12, 15, 16 and 16; 2400's became 17 that day by its example).
    lo_x, why_x = mstar.explicit_lo()
    cases = ((2240, 12, 'proof2240.py'), (2400, 18, 'proof2400.py'),
             (3264, 16, 'proof3264_3456.py'), (3456, 17, 'proof3264_3456.py'))
    for n, hi, name in cases:
        file = 'proofs/' + name
        assert mstar.PROOFS.get(n) == (hi, file), (n, mstar.PROOFS.get(n))
        lo, upper, lw, why = got['m']['cols'][n-1]
        assert (lo, tuple(lw), upper, why) == (lo_x[n], why_x[n], hi, ['proof', file]), (n, lo, lw, upper, why)
        mstar.proved(n, hi, file)
        expect_assertion(lambda: mstar.proved(n, hi-1, file))


def q_four_exceptions_at_3168_rule_out_order_17():
    # Replicata: column 3168 after discovering the four-exception proof.
    # Expectata: its upper bound is 16 and the checker supplies the reason.
    # Resultata before: its upper bound was 17.
    file = 'proofs/proof3168.py'
    assert mstar.PROOFS.get(3168) == (16, file)
    _, got = disk()
    _, hi, _, why = got['m']['cols'][3167]
    assert (hi, why) == (16, ['proof', file])
    mstar.proved(3168, 16, file)
    expect_assertion(lambda: mstar.proved(3168, 15, file))


def q_cubic_edge_rows_have_both_unconditional_bounds():
    # Reconstruct each off-chart row from its actual shorter chart sequences.
    # The same checker must reject every claimed stricter upper bound.
    _, got = disk()
    past = {r[0]: r for r in got['m']['past']}
    for row in cubic_edge_rows():
        n, m, hi, witness, (_, file) = row
        assert past.get(n) == row and mstar.PROOFS.get(n) == (hi, file), (n, past.get(n))
        if witness[0] == 'example':
            # Independent sign construction from the published shorter sequences.
            side = mstar.build(7840) if n == 19712 else mstar.build(8192) + mstar.build(960)
            middle = (mstar.build(2016) + [-x for x in mstar.build(2016)] if n == 19712
                      else mstar.build(1440))
            signs = side + middle + side[::-1]
        else:
            parts = [mstar.build(k) for k in witness[1:]]
            signs = ([a*b for b in parts[1] for a in parts[0]] if witness[0] == 'product'
                     else sum(parts, []))
        assert len(signs) == n and exact_order_div(signs) == m, n
        assert signs == mstar.build(n) or [-a for a in signs] == mstar.build(n), n
        mstar.proved(n, hi, file)
        expect_assertion(lambda: mstar.proved(n, hi-1, file))


def q_both_long_order_14_products_double_to_exact_order_15():
    # Replicata: reconstruct the two long products from their published
    # chart factors, verifying each successive doubling by synthetic division.
    # Expectata: the products carry the upper certificates at all four lengths.
    # Resultata before: the doubles and their proofs had no appendix rows.
    _, got = disk()
    past = {r[0]: r for r in got['m']['past']}
    for row in PAST_PRODUCTS:
        n, m, _, _, _ = row
        assert past.get(n) == row, (n, past.get(n))
        signs = mstar.build(n//2)
        product = [s*v for s in signs for v in (1, -1)]
        assert len(product) == n and exact_order_div(product) == m
        assert product == mstar.build(n) or [-v for v in product] == mstar.build(n)


def q_kept_form_trees_bound_the_chart():
    # 2026-11-17 (Opus 5.5; the unconditional form tree at 480:14 closed that evening, 253,906 tasks with no open node
    # and none refused, and is kept as searches/formtree/cells/480_14 by scratch/cell48014-20261117/manifest.py).
    # Replicata: each directory N_M of searches/formtree/cells, an unconditional proof (those named with _sym or
    # _antisym are proofs/symtree.py's: quals_symtree), proofs/formtree.py assemble on its top and its verdicts, and
    # mstar.js's column N; then the verdicts of 480_14 less their last line.
    # Expectata: 480_14 is among them; each assembles to "VERIFIED: no sequence of length N has order M", and the
    # chart's upper bound at N is below M, so no kept proof says more than the chart.  The control does not assemble:
    # the last task's start, spilled by an earlier task, then has no verdict.
    # Resultata before: the chart had 480 at 12 to 14 (the residue condition mod 7 at order 15).
    _, got = disk()
    cells = os.path.join(HERE, 'searches', 'formtree', 'cells')
    def assemble(top, verdicts):
        return subprocess.run([sys.executable, '-B', '-I', '-S', os.path.join(HERE, 'proofs', 'formtree.py'), 'assemble', top, verdicts],
                              capture_output=True, text=True, timeout=600)
    kept = sorted(tuple(map(int, d.split('_'))) for d in os.listdir(cells) if re.fullmatch(r'\d+_\d+', d))
    assert (480, 14) in kept, kept
    for n, m in kept:
        d = os.path.join(cells, f'{n}_{m}')
        [verdicts] = [os.path.join(d, f) for f in os.listdir(d) if f.startswith('verdicts.jsonl')]
        out = assemble(os.path.join(d, f'top_{n}_{m}.json.gz'), verdicts)
        assert f'VERIFIED: no sequence of length {n} has order {m}.' in out.stdout, (n, m, out.stdout[-300:], out.stderr[-300:])
        assert got['m']['cols'][n - 1][1] < m, (n, m, got['m']['cols'][n - 1])
    d = os.path.join(cells, '480_14'); path = os.path.join(d, 'verdicts.jsonl.gz')
    assert os.path.getsize(path) < 50e6, os.path.getsize(path)   # 11.4 MB as kept, 56.6 MB unpacked: nothing larger is read into memory
    with gzip.open(path, 'rt', encoding='ascii') as f: lines = f.readlines()
    with tempfile.TemporaryDirectory() as t:
        with open(os.path.join(t, 'verdicts.jsonl'), 'w', encoding='ascii') as f: f.writelines(lines[:-1])
        out = assemble(os.path.join(d, 'top_480_14.json.gz'), os.path.join(t, 'verdicts.jsonl'))
    assert out.returncode != 0 and 'no verdict for node' in out.stderr, (out.stdout[-300:], out.stderr[-300:])


def q_proposition_44_keeps_odd_multiples_of_16_at_14_or_less():
    # 2026-11-11 (Fable 5.2).
    # Replicata: mstar.prop44 at lengths n = t u, t the power of 2 in n and u odd; mstar.js's columns at the odd
    # multiples of 16; every explicit sequence whose order is t - 1.
    # Expectata: BGPW's Proposition 4.4 (their section 4; from Berend and Golan): a sequence of length n and order
    # t - 1 has |f(-1)| >= 2^(t-1), f(-1) its alternating sum, which is at most n; so order t - 1 needs n >= 2^(t-1),
    # and prop44(n) is t - 2 below that and t - 1, Divisibility's bound, from there on: 2 at 4 and 3 at 12; 6 at 8, 24
    # and 120, and 7 at 136; 14 at 16, 1200 and 32752, and 15 at 32784, the least odd multiple of 16 that could have
    # order 15.  No column of an odd multiple of 16 has hi above 14, and the six where no other test gives 14 (1200,
    # 1392, 1488, 1680, 1872 and 1968) have hi 14 with the reason ["prop44"].  What the proposition rests on is seen in
    # every explicit sequence of order t - 1 (orders 1, 3 and 7 here; none of order 15): f(-1) is an odd multiple of
    # 2^(t-1).
    # Resultata before: mstar.py had no prop44, and those six columns were [13, 15, ..., ["two"]]: the chart left order
    # 15 open where the paper it cites rules it out.
    want = {2: 1, 6: 1, 4: 2, 12: 3, 8: 6, 24: 6, 120: 6, 136: 7, 16: 14, 1200: 14, 32752: 14, 32784: 15}
    assert {n: mstar.prop44(n) for n in want} == want
    assert all(mstar.prop44(n) in (mstar.two(n) - 1, mstar.two(n)) for n in range(2, 4097, 2))
    cols = disk()[1]['m']['cols']
    odd16 = range(16, mstar.NMAX + 1, 32)
    assert all(cols[n - 1][1] <= 14 for n in odd16), [(n, cols[n - 1]) for n in odd16 if cols[n - 1][1] > 14]
    by = [n for n, c in enumerate(cols, 1) if c[3] == ['prop44']]
    # (Spec change, Opus 5.5, 2026-11-29; dreeves, of a cap at 4096: "worth it": those six are the ones up to 2048, the first of the chart's, which goes on to 4096; what else has the
    # reason is an odd multiple of 16 with hi 14 too, and q_hi_reasons holds each column's reason to the first of the tests that gives its bound.  The six were the whole list until then.)
    assert by[:6] == [1200, 1392, 1488, 1680, 1872, 1968] and all(n % 32 == 16 and cols[n - 1][1] == 14 for n in by), by
    seen = set()
    for (n, label), a in mstar.explicit().items():
        t = n & -n
        if mstar.order(a) == t - 1:
            alt = sum(v if i % 2 == 0 else -v for i, v in enumerate(a))
            assert alt % 2 ** (t - 1) == 0 and (alt // 2 ** (t - 1)) % 2 == 1 and n >= 2 ** (t - 1), (n, label, alt)
            seen.add(t - 1)
    assert seen == {1, 3, 7}, seen


def implied_bounds_missing(lo, hi):
    """[(rule, a, b)]: where the columns lo and hi (index n, from 1) lack a bound that two of them imply.  The product
    of sequences of lengths a and b has length ab and at least the sum of their orders: lo(a) + lo(b) <= lo(ab), and,
    read backwards, m*(a) <= hi(ab) - lo(b), so hi(a) + lo(b) <= hi(ab).  Their join has length a + b and at least
    the lesser order: min(lo(a), lo(b)) <= lo(a + b), and where lo(b) > hi(a + b) the lesser is a's, so
    hi(a) <= hi(a + b)."""
    N = len(lo) - 1
    return ([('product', a, b) for a in range(1, N + 1) for b in range(1, N // a + 1)
             if lo[a] + lo[b] > lo[a * b] or hi[a] + lo[b] > hi[a * b]]
            + [('join', a, b) for a in range(1, N) for b in range(1, N - a + 1)
               if min(lo[a], lo[b]) > lo[a + b] or lo[b] > hi[a + b] < hi[a]])


def q_bounds_are_closed_under_products_and_joins():
    # 2026-11-11 (Fable 5.2; dreeves, of quals_symmetry's q_every_known_order_has_its_symmetric_sequence: "yes, good qual. can you add more like that?").
    # Replicata: mstar.js's columns, [lo, hi] at every n; and four made-up columns.
    # Expectata: the chart has every bound that two of its columns imply by the product and join rules (q_join_and_product_rules), the upper bounds too, which
    # the rules give read backwards (implied_bounds_missing): a column that lacks one has a better bound for free, which the generator missed.  On made-up
    # columns for n = 1 to 4 with m* = 0, 1, 0, 2 nothing is missing; with the upper bound at 2 raised to 2 the product 2 x 2 reports it; with both bounds at
    # 4 lowered to 0 the product and the join of 2 and 2 do.
    # Resultata before: no qual held the upper bounds to these rules.
    _, got = disk()
    cols = got['m']['cols']
    assert implied_bounds_missing([None] + [c[0] for c in cols], [None] + [c[1] for c in cols]) == []
    assert implied_bounds_missing([None, 0, 1, 0, 2], [None, 0, 1, 0, 2]) == []
    assert implied_bounds_missing([None, 0, 1, 0, 2], [None, 0, 2, 0, 2]) == [('product', 2, 2)]
    assert implied_bounds_missing([None, 0, 1, 0, 0], [None, 0, 1, 0, 0]) == [('product', 2, 2), ('join', 2, 2)]


def q_past_lists_the_example_of_order_16_at_1440():
    # Replicata: mstar.js's past, its mtop and mtopAt, and mstar.explicit()'s sequences past NMAX.
    # Expectata (2026-11-04: the tilted search, searches/tilted/, found a symmetric example of order 16 at 1440, the least n past the chart
    # that its tests leave open at order 16, so a(15) = 1440 in OEIS A323395): past is [[1440, 16, "equipow p1440"]], one row [n, m, label] for
    # each explicit sequence longer than NMAX, whose exact order is m; mtop and mtopAt as before, 16 and 1440, so the least n known
    # to reach order mtop is the least n not ruled out.
    # Resultata before: mstar.js had no past, and the page's least n known to reach order 16 was the product 1920 = 960 * 2.
    # Since 2026-11-10 the chart reaches 2048 ([BOU]): 1440 is one of its columns, the example its lower bound, and no
    # explicit sequence is longer than NMAX, so past is empty; the least n known to reach order 16 is still the least
    # not ruled out, as columns now: no column before 1440 allows order 16.
    # Since 2026-11-11 (the day's second round) the page's Symmetry section has symmetric sequences of order 12 at
    # 2096, 2128 and 2192, the lengths prime to 3 past the chart that BGPW's conjecture at order 12 still owed; each is
    # longer than NMAX, so past lists those three.
    # Spec change (Opus 5.5, 2026-11-19; quals_index's q_sequences_past_the_chart_move_seven_firsts): the section has the
    # antisymmetric sequences of order 13 at 2528, 2608, 2800 and 2992 since then, past the chart too, so past lists seven.
    # Spec change (Opus 5.5, 2026-11-19; dreeves: "yes, full anti-magic, add the new entries"): past's rows are [n, lo,
    # hi, loWhy, hiWhy] since then (q_lengths_past_the_chart_have_rows), so its n, lo and label are read from them.
    _, got = disk()
    M = got['m']
    listed = [[n, lo, lw[1]] for n, lo, _, lw, _ in M['past']]
    # Spec change (Fable 5.2, 2026-11-21; dreeves: "you can change thm 1 etc if you're only changing numbers"): the section has two more antisymmetric
    # sequences of order 13 past the chart, at 2480 and 2512, since then, so past lists nine.
    # Spec change (Fable 5.2, 2026-11-21; dreeves, of replacing the pins of each day's firsts by quals that hold the page to the generated data: "that's fine, i think, if it's as much of a no-brainer question as it sounds like"; quals_index's q_powers_of_2_on_the_page_follow_pow2_js): past is held to the page's sequences longer
    # than NMAX, below, whichever they are (until then also to a literal list of them, nine that day).
    assert listed == sorted(listed), M['past']
    # 2026-12-07 (Opus 5.5; dreeves: "if there's a way to revamp these quals so this doesn't keep happening, without
    # weakening them, that would be great"): SPEC CHANGE. 1440 reaches order 16 (its example p1440 is checked below) and
    # its column is no looser than BEFORE_BATCH's [16, 17] (q_no_column_loosens; AFTER_GEMINI's [16, 17] since 2026-12-08). Until then the column was held to
    # [16, 17, ['example', 'equipow p1440']], so a proof of m*(1440) <= 16 or a sequence of order 17 there turned this red.
    # (That evening, after a blind review of the sign-off message: the lower bound's reason is held as before, which a
    # proof of m*(1440) <= 16 does not move, and with it q_lo_reasons holds lo to p1440's exact order, 16.)
    assert M['cols'][1439][0] >= 16, M['cols'][1439]
    assert M['cols'][1439][2] == ['example', 'equipow p1440'], M['cols'][1439]
    assert max(c[1] for c in M['cols'][:1439]) == 15, max(c[1] for c in M['cols'][:1439])
    far = {key: a for key, a in mstar.explicit().items() if key[0] > mstar.NMAX}
    # (sorted since 2026-11-21, Fable 5.2: past rises in n, and the page's codes past the chart no longer do, 2480 and 2512 coming after 2992)
    # 2026-11-26: 795280:15 is stored separately from the page's inline examples.
    # 2026-11-30: also list the proved products and the four Table 6 centers.
    assert sorted([[n, mstar.order(a), label] for (n, label), a in far.items()]
                  + [[n, lo, lw[1]] for n, lo, _, lw, _ in PAST_PRODUCTS]
                  + [[n, lo, lw[1]] for n, lo, _, lw, _ in cubic_derived() + CENTER_ROWS]
                  + [[n, 15, 'proofs/sym15.py'] for n in published_lengths()]) == listed, list(far)
    # 2026-12-07, later that evening (Opus 5.5; a second fact-check of the sign-off message found this pin of today's
    # data left in the qual): SPEC CHANGE, part of S36. The example of order 16 is the page's code 1440:16
    # (mstar.PAGE_CODES, held to the page by page_sources), a palindrome of exact order 16, and the column's witness
    # (explicit()'s at 'equipow p1440', where it keeps the sequence of highest order of that label) has order at least
    # 16. Until then the witness was held to order 16 and to being a palindrome, so a sequence of order 17 at 1440 on the
    # page with that label, which explicit() would keep in place of the code of order 16, turned this red.
    at = [a for (n, label), a in mstar.explicit().items() if (n, label) == (1440, 'equipow p1440')]
    assert len(at) == 1 and all(mstar.order(a) >= 16 and len(a) == 1440 for a in at), len(at)
    h, = [h for label, m, h in mstar.PAGE_CODES if (label, m) == ('equipow p1440', 16)]
    a = v5.from_hex(h, 16)
    assert len(a) == 1440 and mstar.order(a) == 16 and a == a[::-1], len(a)


def published_lengths():
    with open(os.path.join(HERE, 'proofs', 'sym15.json'), encoding='utf-8') as f:
        return sorted(row['n'] for row in json.load(f))


def q_published_rows_follow_length_order():
    # Replicata: take the lengths returned by rows(), including successive record improvements.
    # Expectata: the row iterator preserves its documented ascending order.
    # Resultata before this batch: appending shorter records returned them after the first, longer record.
    lengths = list(mstar.rows())
    assert lengths == sorted(lengths)


def q_large_witness_has_a_downloadable_code():
    # Replicata: read every published recipe, its appendix row, its hex download and its reconstructed signs.
    # Expectata: each code contains all signs of its exact-order witness, with the original download intact.
    # Resultata before 2026-11-26: only the first witness had an appendix row and a download.
    import hashlib
    from runpy import run_path
    _, got = disk()
    rows = [r for r in got['m']['past'] if r[3][0] == 'file']
    # 2026-11-30: the Table 6 centers also use file downloads. Each new
    # row and its complete sign sequence have their own independent check below.
    old = published_lengths()
    assert [r[0] for r in rows] == sorted(old + [r[0] for r in CENTER_ROWS])
    for n, m, hi, (kind, source, path), hw in (r for r in rows if r[0] in old):
        assert (m, hi, source, path, hw) == (15, mstar.two(n), 'proofs/sym15.py', f'pagedata/{n}.hex', ['two'])
        proof = run_path(os.path.join(HERE, source))
        with open(os.path.join(HERE, path), encoding='ascii') as f:
            h = f.read()
        assert re.fullmatch(r'[89A-F][0-9A-F]*\n', h) and len(h)-1 == n//8
        signs = mstar.from_rp(h[:-1], m, n)
        assert signs == proof['witness'](n) and proof['check'](signs)[:m] == [0]*m
        assert n not in {k for k, _, _ in got['m']['examples']}
    with open(os.path.join(HERE, 'pagedata', '795280.hex'), 'rb') as f:
        assert hashlib.sha256(f.read()).hexdigest() == 'ac1faac4a4a149dab255db00a4fd9a6bb1da2f6e66a8e069d0b1d75b60d47f59'


def q_table_6_centers_have_complete_downloads_and_upper_bounds():
    # Replicata: decode the four downloads and reconstruct the centers from the page's source sequences.
    # Expectata: the signs agree at every position, with the published order and the best upper bound.
    # Resultata before: the four centers had no rows or downloads.
    from pathlib import Path
    from runpy import run_path
    proof = run_path(os.path.join(HERE, 'proofs/symcenters.py'))
    _, got = disk()
    past = {r[0]: r for r in got['m']['past']}
    assert proof['ORDERS'] == {r[0]: r[1] for r in CENTER_ROWS}
    for row in CENTER_ROWS:
        n, m, hi, (_, _, path), _ = row
        assert past.get(n) == row, (n, past.get(n))
        assert hi == min([mstar.two(n), mstar.prop44(n)]
                         + [mstar.norm(n, p) for p in mstar.PRIMES if n % p]
                         + [m-1 for length, (m, _, _) in mstar.RESIDUE.items() if length == n])
        code = (Path(HERE)/path).read_text(encoding='ascii')
        assert re.fullmatch(r'[89A-F][0-9A-F]*\n', code) and len(code)-1 == n//8
        signs = mstar.from_rp(code[:-1], m, n)
        assert signs == proof['witness'](n) and proof['check'](n, signs)


def q_order_29_fails_in_an_odd_mod_5_class_of_either_center():
    # Replicata: at order 29 each mod-5 sum is divisible by 5^7. Check the
    # cyclic coefficients directly; no class of odd size can accommodate it.
    # Expectata: both rows use the resulting upper bound 28. Order 28 itself
    # passes this congruence test, by an explicit feasible mod-5 profile.
    # Resultata before: the norm bounds were 29 and 30.
    _, got = disk()
    rows = {n: (hi, hw) for n, _, hi, _, hw in got['m']['past']}
    coeff = [sum((-1)**(29-j)*math.comb(29, j) for j in range(r, 30, 5)) for r in range(5)]
    assert math.gcd(*coeff) == 5**7
    for n in (338784, 362784):
        assert rows[n] == (28, ['residue', 5]), (n, rows[n])
        sizes = [len(range(r, n, 5)) for r in range(5)]
        assert sizes[0] % 2 == 1 and sizes[0] < 5**7
        solution = [15625]*4 + [-62500]
        assert sum(solution) == 0 and len({v % 5**7 for v in solution}) == 1
        assert all(abs(v) <= h and (v-h) % 2 == 0 for v, h in zip(solution, sizes))


def q_lengths_past_the_chart_have_rows():
    # Replicata: mstar.js on disk, its past and its examples; mstar.explicit(); the chart's tests of an upper bound, each
    # called here on its own: two, the residue condition mod 3 (residue3, at an even n that 3 does not divide), the
    # norm bound at each prime of PRIMES not dividing n, and BGPW's Proposition 4.4 (prop44).
    # Expectata (Opus 5.5, 2026-11-19; dreeves: "yes, full anti-magic, add the new entries", of entries in the appendix
    # for the lengths past the chart that the page has a sequence of, so that every p_N of a derivation links to N's
    # entry): past holds one row for each length of an explicit sequence longer than NMAX, rising in n, [n, lo, hi,
    # loWhy, hiWhy], as a column of that length would have it: lo the exact order of its example (synthetic division),
    # loWhy that example; hi the least of the tests at n and hiWhy the first of them to give it, in the chart's order;
    # and examples has the example's code, as for a column (q_every_example_has_its_code).  So m*(2096) = m*(2128) =
    # 12, 12 <= m*(2192) <= 13, and m*(n) = 13 at 2528, 2608, 2800 and 2992, each upper bound the residue condition's
    # mod 3.  Control: the norm bound for 3, the bound that the residue condition comes before, leaves 13 at 2096 and
    # 2128.
    # Resultata before: past was [n, m, label] for each sequence: no upper bound past the chart, and no entry there.
    _, got = disk()
    M = got['m']
    far = sorted({n for n, _ in mstar.explicit() if n > mstar.NMAX})
    # Spec change (Opus 5.5, 2026-11-22; dreeves: "i see no reason not to record 2192:12 but tell me if those quals are non-wolfcrying", then "sure"): a length past the chart can have a claim of mstar.RESIDUE (2192's, at order
    # 13 mod 9, the first), among its tests in the chart's order, after the norm bounds; so m*(2192) = 12, where the comment above
    # has 12 <= m*(2192) <= 13.  q_residue_claims proves each claim.
    tests = lambda n: ([(mstar.two(n), ['two'])] + [(mstar.residue3(n), ['residue', 3]) for _ in [0] if n % 2 == 0 and n % 3]
                       + [(mstar.norm(n, p), ['norm', p]) for p in mstar.PRIMES if n % p]
                       + [(m - 1, ['residue', chain[-1]]) for k, (m, chain, _) in mstar.RESIDUE.items() if k == n]
                       + [(hi, hw) for k, _, hi, _, hw in cubic_edge_rows() if k == n] + [(mstar.prop44(n), ['prop44'])])
    rows = []
    for n in far:
        [(label, a)] = [(label, a) for (k, label), a in mstar.explicit().items() if k == n]
        hi, hw = min(tests(n), key=lambda t: t[0])
        rows.append([n, exact_order_div(a), hi, ['example', label], hw])
    # 2026-11-26: the file-backed example has a separate hex download, checked sign by sign above.
    # 2026-11-30: retain the exact product and certificate as well as every previous row.
    assert M['past'] == sorted(rows + PAST_PRODUCTS + cubic_derived() + CENTER_ROWS + [[n, 15, 15, ['file', 'proofs/sym15.py', f'pagedata/{n}.hex'], ['two']] for n in published_lengths()]), M['past']
    # (Fable 5.2, 2026-11-21: and m*(n) = 13 at 2480 and 2512, whose sequences the Symmetry section has since then.)
    # Spec change (Fable 5.2, 2026-11-21; dreeves, of replacing the pins of each day's firsts by quals that hold the page to the generated data: "that's fine, i think, if it's as much of a no-brainer question as it sounds like"; quals_index's q_powers_of_2_on_the_page_follow_pow2_js): the rows are held to the page's sequences and
    # the chart's tests, above, whichever they are (until then also to a literal list of the nine of that day, each upper bound the residue condition's).
    assert [n for n, _, _ in M['examples'] if n > M['nmax']] == far, [n for n, _, _ in M['examples'] if n > M['nmax']]
    assert [mstar.norm(n, 3) for n in (2096, 2128)] == [13, 13]


# ---------- residue tests ----------

def counts(n, P, W): return tuple((W[r] + len(range(r, n, P))) // 2 for r in range(P))     # +1's per class mod P


def v5_admissible(n, order, M, fixed):
    """overnight_v5.admissible at length n (its N set only for this call), as residue sums D = 2c - size."""
    saved = v5.N
    v5.N = n
    for f in v5.CACHED: f.cache_clear()
    try:
        out = v5.admissible(order, M, fixed)
        return sorted(tuple(2 * c[r] - len(range(r, n, M)) for r in range(M)) for c in out)
    finally:
        v5.N = saved
        for f in v5.CACHED: f.cache_clear()


def q_mtop_is_open_first_at_1440_past_the_chart():
    # Replicata: mstar.js's mtop and mtopAt, and mstar.mtop_at(16) computed now.
    # Expectata (dreeves's README, 2026-11-03: "[LIN] Add one more line for m=16 to the "smallest length known for each
    # order" table", then "yes, 1440 instead of ">1024" if that's all we know so far. we don't need to spend serious
    # effort tightening that"): mtopAt is the least n past NMAX that the chart's own upper-bound tests leave open at
    # order mtop = 16: two(n) and norm(n, p) for the primes of PRIMES not dividing n, then every chain of CHAINS in both
    # sweeps through chain_none at MTOP_CAP nodes, where a capped enumeration rules nothing out.  That n is 1440
    # (scratch/lin16-20261103/, 2026-11-03).  Below it: norm mod 5 rules out 1056, 1152 and 1248, and 1344 passes two
    # and norm but no vector mod 5 is admissible; at 1440, two and norm allow order 16.
    # Resultata before: mstar.js had no mtopAt, and the table's order-16 row read "> 1024".
    _, got = disk()
    M = got['m']
    # (mtopAt is a list since 2026-11-04, [M17], mtop's first: q_order_17_is_open_first_at_1440.)
    # Since 2026-11-10 the chart reaches 2048 ([BOU]) and the columns say it: none before 1440 allows order 16, 1440
    # does, and mtop is 19, the order that no n up to 2048 allows, first left open at 2400, past the chart, as
    # mtop_at(19) finds it (mtop_at searches past NMAX, so no longer from 1026).
    assert max(c[1] for c in M['cols'][:1439]) == 15 and M['cols'][1439][1] >= 16, M['cols'][1439]
    # Since 2026-11-29 the chart reaches 4096 (dreeves, of a cap at 4096: "worth it"): mtop is 25, the order that no n up to 4096 allows, 3360's upper bound 24
    # being the most (the residue condition mod 11), first left open at 6720, past the chart (Spec change, Opus 5.5; 19 and 2400 until then).
    # 2026-12-07 (Opus 5.5; dreeves: "if there's a way to revamp these quals so this doesn't keep happening, without
    # weakening them, that would be great"): SPEC CHANGE. mtop is the contract's max hi + 1 and mtopAt mtop_at(mtop)
    # (mtop is past MMAX: 1920's lo is 17), and mtop_at(25) is 6720; no column is looser than BEFORE_BATCH's (AFTER_GEMINI's
    # since 2026-12-08), whose mtop
    # was 25 (q_no_column_loosens). Until then mtop and mtopAt were held to 25 and [6720], so a lower upper bound at
    # 3360 turned this red.
    assert M['mtop'] == max(c[1] for c in M['cols']) + 1 > mstar.MMAX, M['mtop']
    assert M['mtopAt'] == [mstar.mtop_at(M['mtop'])], (M['mtop'], M['mtopAt'])
    assert mstar.mtop_at(25) == 6720
    tests = lambda n: min([mstar.two(n)] + [mstar.norm(n, p) for p in mstar.PRIMES if n % p])
    assert [mstar.norm(n, 5) for n in (1056, 1152, 1248)] == [15, 15, 15]
    assert tests(1344) >= 16 and mstar.chain_none(1344, 16, (5,), 'digits', mstar.MTOP_CAP)
    assert tests(1440) >= 16


def q_order_17_is_open_first_at_1440():
    # Replicata: mstar.js's mtop and mtopAt, mstar.MMAX, and mstar.mtop_at(16) and mstar.mtop_at(17) computed now.
    # Expectata (dreeves's README, 2026-11-04: "[M17] Let's add m=17 to the "smallest length known" table; no need for
    # much search, just whatever bounds we can find quickly"): the table runs through order MMAX = 17, and mtopAt gives
    # the least n past NMAX that the chart's own upper-bound tests leave open at each order from mtop = 16 to MMAX, as
    # mtop_at finds it: 1440 at both.  So every even n from 1026 to 1438 fails order 17 as it fails order 16, and at
    # 1440 two and norm allow order 17 (m*(1440) is 16 or 17).
    # Resultata before: mtopAt was 1440 alone, mtop's, and the table stopped at order 16.
    _, got = disk()
    M = got['m']
    # Since 2026-11-10 the chart reaches 2048 ([BOU]), so order 17 is one of its rows: no column before 1440 allows
    # order 16, and so none order 17, and 1440's upper bound is 17 (order 18 falls to the residue condition mod 7).
    # (Spec change, Opus 5.5, 2026-11-29: mtop 25, the chart reaching 4096; 19 until then.)
    # 2026-12-07 (Opus 5.5; dreeves: "if there's a way to revamp these quals so this doesn't keep happening, without
    # weakening them, that would be great"): SPEC CHANGE. mtop is above MMAX, so that order 17 is a row, and 1440's
    # upper bound is at most 17 (q_no_column_loosens holds it to BEFORE_BATCH's 17, AFTER_GEMINI's since 2026-12-08). Until then mtop was held to 25 and
    # that bound to 17, so a lower upper bound at 3360 or a proof of m*(1440) <= 16 turned this red.
    assert mstar.MMAX == 17 and M['mtop'] > mstar.MMAX, (mstar.MMAX, M['mtop'])
    assert max(c[1] for c in M['cols'][:1439]) == 15 and M['cols'][1439][1] <= 17, M['cols'][1439]
    assert min([mstar.two(1440)] + [mstar.norm(1440, p) for p in mstar.PRIMES if 1440 % p]) >= 17


def q_digits_order():
    # Replicata: mstar.digits(M) for the prime powers M up to 49 and for 6.
    # Expectata: a permutation of 0..M-1 in which, for M = p^k, the members of each class mod p^j (j < k) are
    # contiguous, the identity for a prime; AssertionError for 6.
    for M in (2, 3, 4, 5, 7, 8, 9, 11, 13, 16, 25, 27, 32, 49):
        p = min(q for q in range(2, M + 1) if M % q == 0)
        order_ = mstar.digits(M)
        assert sorted(order_) == list(range(M)) and (order_ == tuple(range(M))) == (p == M), M
        j = 1
        while p ** j < M:
            runs = [r % p ** j for r in order_]
            assert all(len(set(runs[i:i + M // p ** j])) == 1 for i in range(0, M, M // p ** j)), (M, j)
            j += 1
    expect_assertion(lambda: mstar.digits(6))


def q_residue_vectors_match_v5():
    # Replicata: mstar.residue_vectors (all of them), in each sweep of mstar.SWEEPS, and overnight_v5.admissible on
    # (n, order, M): (304, 9, 3), (512, 10, 3), (240, 11, 5), (240, 11, 7), (64, 6, 8), (48, 6, 9), (40, 5, 7),
    # (480, 13, 7); and through a parent: 304@9 mod 9 under each vector mod 3, 240@11 mod 8 under each vector mod 4,
    # 48@6 and 24@4 mod 25 under each vector mod 5, 40@5 mod 27 under each vector mod 9.
    # Expectata: the same vectors, in every sweep.
    def ours(n, m, M, parent, sweep):
        return sorted(mstar.residue_vectors(n, M, m, parent, mstar.Budget(10 ** 8), sweep))
    assert set(mstar.SWEEPS) == {'natural', 'digits'}
    for sweep in mstar.SWEEPS:
        for n, m, M in ((304, 9, 3), (512, 10, 3), (240, 11, 5), (240, 11, 7), (64, 6, 8), (48, 6, 9), (40, 5, 7),
                        (480, 13, 7)):
            assert ours(n, m, M, None, sweep) == v5_admissible(n, m, M, ()), (n, m, M, sweep)
        # (Opus 5.5, 2026-11-22; dreeves: "i see no reason not to record 2192:12 but tell me if those quals are non-wolfcrying", then "sure": five parent cases more, the lattice setups (modulus, order, plain or plus) that only
        # q_residue_controls' brute force at a claim's later moduli ran until then: mod 8 at order 6, mod 9 at orders 6, 7 and 8
        # (plain) and at order 10 (plus).  About 9 s in all.)
        for n, m, P, M in ((304, 9, 3, 9), (240, 11, 4, 8), (48, 6, 5, 25), (24, 4, 5, 25), (40, 5, 9, 27),
                           (64, 6, 4, 8), (64, 6, 3, 9), (128, 7, 3, 9), (256, 8, 3, 9), (240, 10, 3, 9)):
            for W in v5_admissible(n, m, P, ()):
                assert ours(n, m, M, (P, W), sweep) == v5_admissible(n, m, M, ((P, counts(n, P, W)),)), (n, M, W, sweep)


def q_residue_controls():
    # Spec change (Opus 5.5, 2026-11-22; dreeves: "i see no reason not to record 2192:12 but tell me if those quals are non-wolfcrying", then "sure"): (a) is every claim at a row (a column, or a length past the chart, as 2192)
    # settled at lo = m - 1 with an explicit loWhy, by one path: its first modulus enumerated as below, and each later modulus
    # followed along the sequence's own vector under its own vector of the level before (walk, 624's alone until then).  So the
    # skip list (512, 784, 1472) and 624's special case are gone, and 512, 784, 1472 and 2192 are controlled; the enumeration's
    # traversal at the later moduli is held to overnight_v5 by q_residue_vectors_match_v5, which has the lattice setups that
    # the brute-force controls at the later moduli ran until then.  The account below is of before that day.
    # Replicata: (a) every claim (m, chain, sweep) of mstar.RESIDUE at a column settled at lo = m - 1 with an explicit
    # loWhy, but 512's (at order 9 the enumeration mod 27 under Thue-Morse's own vector mod 9 passes 10^8 nodes) and,
    # since 2026-10-26, when its example of order 10 settled it, 784's (at order 10 the enumeration mod 9 under the
    # example's own vector mod 3 reaches that vector only after 2,008,362 nodes, and mod 27 under its vector mod 9
    # passes 2*10^8 nodes: scratch/record-20261025/page2/control784.py), and
    # the sequence mstar builds for that column, at order m - 1; (b) every explicit sequence of length at most 32 and
    # order m >= 3, at order m, along every chain and sweep of mstar.RESIDUE.  Each time, the sequence's residue vector
    # at each level of the chain is looked for among the enumeration in the sweep under the sequence's own vector of the
    # level before, stopping when found, at most 2*10^6 nodes per level; but at 624 mod 25, since 2026-11-03, when its example of order 12 settled it, where at order 12 the
    # enumeration under the example's own vector mod 5 passes 2*10^8 nodes with no vector listed (measured that day), each row's tests are made along the example's own
    # vector alone (walk).
    # Expectata: found at every level (so an enumeration that missed admissible vectors would fail here); at least 15
    # controls of kind (a).
    _, got = disk()
    def control(a, m, chain, sweep):
        parent = None
        for M in chain:
            D = tuple(sum(a[r::M]) for r in range(M))
            budget = mstar.Budget(2 * 10 ** 6)
            assert any(v == D for v in mstar.residue_vectors(len(a), M, m, parent, budget, sweep)), (len(a), chain, M)
            parent = (M, D)
    def walk(a, m, M, P, sweep):                 # residue_vectors' tree, followed along a's own vector mod M under its own vector mod P: climb's and place's tests
        n, D, W = len(a), [sum(a[r::M]) for r in range(M)], [sum(a[r::P]) for r in range(P)]
        B, piv = mstar.basis(M, m, sweep, n < 2 ** m)
        cls = mstar.SWEEPS[sweep](M)
        s = [(n - r + M - 1) // M for r in cls]
        room = [sum(s[t] for t in range(i) if cls[t] % P == cls[i] % P) for i in range(M)]
        part, z, j = [0] * P, [0] * len(piv), len(piv) - 1
        for i in reversed(range(M)):
            di, q = D[cls[i]], cls[i] % P
            base = sum(B[i][c] * z[c] for c in range(j + 1, len(piv)))
            if j >= 0 and piv[j] == i:
                h = B[i][j]
                z[j] = (di - base) // h
                assert base + h * z[j] == di and -((s[i] + base) // h) <= z[j] <= (s[i] - base) // h, (n, M, i)
                j -= 1
            assert base + (B[i][j + 1] * z[j + 1] if j + 1 < len(piv) and piv[j + 1] == i else 0) == di, (n, M, i)
            rest = W[q] - part[q] - di
            assert abs(di) <= s[i] and (di - s[i]) % 2 == 0 and abs(rest) <= room[i] and (rest - room[i]) % 2 == 0, (n, M, i)
            part[q] += di
        assert part == W and j == -1, (n, M, part, j)
    done = 0
    # (2026-11-16: the columns whose hi is the residue condition mod 3 in closed form, 44 of them claims (m, (3,), a
    # sweep) of mstar.RESIDUE until that day, are controlled as the claim (hi + 1, (3,), 'natural'): the enumeration
    # that q_residue_condition_mod_3_has_its_closed_form holds the closed form to finds each such column's own
    # sequence at its order)
    claims = {n: (c[1] + 1, (3,), 'natural') for n, c in enumerate(got['m']['cols'], 1) if c[3] == ['residue', 3]} | mstar.RESIDUE
    row_of = {n: c for n, c in enumerate(got['m']['cols'], 1)} | {r[0]: r[1:] for r in got['m']['past']}
    for n, (m, chain, sweep) in claims.items():
        lo, hi, why, _ = row_of[n]
        if [lo, hi] != [m - 1, m - 1] or why[0] not in EXPLICIT: continue
        a = mstar.build(n)
        assert mstar.order(a) >= m - 1, n
        control(a, m - 1, chain[:1], sweep)
        for P, M in zip(chain, chain[1:]): walk(a, m - 1, M, P, sweep)
        done += 1
    assert done >= 15, done
    for chain, sweep in sorted(set((chain, sweep) for _, chain, sweep in claims.values())):
        for (n, label), a in mstar.explicit().items():
            if n <= 32 and mstar.order(a) >= 3: control(a, mstar.order(a), chain, sweep)


def q_residue_claims():
    # Replicata: every claim (m, chain, sweep) of mstar.RESIDUE at its n, enumerated through its chain to the end with
    # no cap, by mstar.chain_none; and, independently, by overnight_v5.admissible level by level (every vector of each
    # level under every vector of the level before), for every claim but 512's and 784's, both through (3, 9, 27), where
    # v5's sweep, 'natural', runs past 5*10^6 nodes (past 3 CPU-hours at 784): the page's 512 entry proves 512's by hand
    # (Astra's typeset proof since 2026-11-20; until then also proof512.txt and proof512_short.txt), and 784's was
    # re-proved on 2026-10-12 by two other
    # enumerations, scratch/lower24-design/onecell2/full27.py (none of the 1320 admissible vectors mod 9 has a refinement
    # mod 27) and judge/chain784.py.
    # Expectata: no admissible vector at the last modulus, by both; the claim lowers hi below two and norm (none is
    # dead weight); m - 1 >= lo (a claim at or below a known example's order would be a bug).
    _, got = disk()
    assert mstar.RESIDUE[512] == (10, (3, 9, 27), 'digits')
    for n, (m, chain, sweep) in mstar.RESIDUE.items():
        assert sweep in mstar.SWEEPS and mstar.chain_none(n, m, chain, sweep, 10 ** 8), (n, m, chain)
        level = v5_admissible(n, m, chain[0], ()) if n not in (512, 784) else []
        for P, M in zip(chain, chain[1:]):
            level = [D for W in level for D in v5_admissible(n, m, M, ((P, counts(n, P, W)),))]
        assert level == [], (n, m, chain)
        assert m - 1 < min([mstar.two(n)] + [mstar.norm(n, p) for p in mstar.PRIMES if n % p]), n
        assert n % 3 == 0 or m - 1 < mstar.residue3(n), n     # (2026-11-16) nor does the closed form mod 3 give it
        # (Spec change, Opus 5.5, 2026-11-22; dreeves: "i see no reason not to record 2192:12 but tell me if those quals are non-wolfcrying", then "sure": the claim's row, a column's or a past length's; cols[n - 1] until then.)
        assert m - 1 >= ({k: c for k, c in enumerate(got['m']['cols'], 1)} | {r[0]: r[1:] for r in got['m']['past']})[n][0], n


def box_in_plain_lattice(n, M, m):
    """Brute force: every vector D of the box (|D_r| <= size(M, r), D_r = size(M, r) mod 2, sum_r D_r = 0) that lies
    in the plain lattice L(M, m), tested exactly by overnight_v5.ExactSystem on its generators x^k (x-1)^m mod
    x^M - 1 (no factor x + 1 at any n); sorted."""
    poly = [1]
    for _ in range(m): poly = [a - b for a, b in zip([0] + poly, poly + [0])]          # (x-1)^m, lowest first
    G = [[0] * M for _ in range(M)]                       # G[r][k]: coordinate r of x^k (x-1)^m mod x^M - 1
    for k in range(M):
        for t, c in enumerate(poly): G[(t + k) % M][k] += c
    es = v5.ExactSystem(G)
    sizes = [len(range(r, n, M)) for r in range(M)]
    return sorted(D for D in itertools.product(*[range(-s, s + 1, 2) for s in sizes]) if sum(D) == 0 and es.solvable(D))


def q_plus_lattice_keeps_every_vector():
    # Replicata: small cases (n, M), M a prime power, at orders m = 1..7: the brute-force box vectors in the plain
    # lattice L(M, m) (box_in_plain_lattice), against mstar.residue_vectors in each sweep, which enumerates L+(M, m)
    # (the factor x + 1 more) when n < 2^m; for M >= 4 even, also under each such vector mod M/2 as a parent.  And
    # mstar.lattice(M, m, plus) with plus False and True, M in 2, 3, 4, 5, 8, 9, 16.
    # Expectata: the same vectors every time: the refinement never removes a vector that L(M, m) admits within the box.
    # The cases have teeth: at least 3 with M even and n < 2^m hold vectors, and at least 3 with n >= 2^m hold a vector
    # with D(-1) != 0, which L+ lacks (so the condition n < 2^m matters).  L+ = L for odd M; for even M, L+ is a proper
    # sublattice, of rank M - 2 against M - 1.
    held = lost = 0
    for n, M in ((8, 2), (8, 4), (12, 4), (12, 8), (16, 4), (16, 8), (16, 16), (10, 5), (12, 3), (14, 7), (18, 9),
                 (20, 4), (24, 8)):
        for m in range(1, 8):
            want = box_in_plain_lattice(n, M, m)
            under = {}                                    # want by its sums over the classes mod M/2
            for D in want: under.setdefault(tuple(sum(D[q::M // 2]) for q in range(M // 2)), []).append(D)
            parents = box_in_plain_lattice(n, M // 2, m) if M % 2 == 0 and M >= 4 else []
            for sweep in mstar.SWEEPS:
                got = sorted(mstar.residue_vectors(n, M, m, None, mstar.Budget(10 ** 7), sweep))
                assert got == want, (n, M, m, sweep, len(got), len(want))
                for W in parents:
                    got = sorted(mstar.residue_vectors(n, M, m, (M // 2, W), mstar.Budget(10 ** 7), sweep))
                    assert got == under.get(W, []), (n, M, m, W, sweep)
            held += M % 2 == 0 and n < 2 ** m and want != []
            lost += any(sum(d * (-1) ** r for r, d in enumerate(D)) for D in want) and M % 2 == 0
    assert held >= 3 and lost >= 3, (held, lost)
    for M in (2, 3, 4, 5, 8, 9, 16):
        for m in range(1, 8):
            A, B = mstar.lattice(M, m, False), mstar.lattice(M, m, True)
            assert A.shape[1] == M - 1 and B.shape[1] == M - 1 - (M % 2 == 0) and (A == B) == (M % 2 == 1), (M, m)


def q_residue_condition_mod_3_has_its_closed_form():
    # Replicata: (a) the closed form that the page's boxes give the residue condition of the single modulus 3
    # (quals_index.mod3_sums: zero sum, each class's size and parity, D_0 = D_1 = D_2 mod 3^floor(m/2), and
    # 3^floor((m - 1)/2) dividing each D_r), against the plain lattice L(3, m) by brute force (box_in_plain_lattice) at
    # every n from 2 to 60 and at 124, 126, 128, 244, 250, 256, 488 and 512, at the orders m = 1 to 10; (b)
    # mstar.residue3(n), the generator's bound by its own copy of the closed form, at every even n up to NMAX that 3
    # does not divide, against the bound of quals_index's copy, found here going down from one past the norm bound for
    # 3; (c) at every column whose upper bound is ["residue", 3], at its hi and at hi + 1, the
    # closed form's sums against two enumerations of the lattice, mstar.residue_vectors and overnight_v5.admissible.
    # Expectata (2026-11-16; dreeves, of the boxes that state the closed form: "yes to mod-3 boxes"; and, of that
    # condition coming before the norm bound: "ok, go ahead with breaking ties in favor of the mod-3 argument"): (a)
    # the same vectors every time, so the closed form is the condition, no weaker and no stronger; control: with
    # either exponent one more, or one less, it differs from the lattice somewhere among the small cases; (b) the same
    # bound, never above the norm bound for 3, which the condition implies; (c) the same vectors by
    # all three, none at hi + 1 and some at hi, at 76 columns that day (44 were claims of mstar.RESIDUE with the chain
    # (3,) until then, and the norm bound for 3 held the other 32).
    import quals_index as qi              # read only: mod3_sums, mod3_form (the page's closed form, as its quals have it)
    small = [(n, m) for n in [*range(2, 61), 124, 126, 128, 244, 250, 256, 488, 512] for m in range(1, 11)]
    lattice = {c: box_in_plain_lattice(c[0], 3, c[1]) for c in small}
    assert all(sorted(qi.mod3_sums(n, m)) == lattice[n, m] for n, m in small)
    assert sum(1 for v in lattice.values() if v) > 100 and sum(1 for (n, m), v in lattice.items() if not v and n % 2 == 0) > 100
    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        differ = [(n, m) for n, m in small if min(m // 2 + da, (m - 1) // 2 + db) >= 0
                  and sorted(qi.mod3_form(n, m // 2 + da, (m - 1) // 2 + db)) != lattice[n, m]]
        assert len(differ) > 10, (da, db, differ)
    for n in range(2, mstar.NMAX + 1, 2):
        if n % 3 == 0: continue
        m = mstar.norm(n, 3) + 1
        assert qi.mod3_sums(n, m) == [], (n, m)
        while m and not qi.mod3_sums(n, m): m -= 1
        assert mstar.residue3(n) == m <= mstar.norm(n, 3), (n, m, mstar.residue3(n))
    _, got = disk()
    claimed = [n for n, c in enumerate(got['m']['cols'], 1) if c[3] == ['residue', 3]]
    assert len(claimed) > 60, len(claimed)
    for n in claimed:
        hi = got['m']['cols'][n - 1][1]
        for m in (hi, hi + 1):
            sums = sorted(qi.mod3_sums(n, m))
            assert sums == sorted(mstar.residue_vectors(n, 3, m, None, mstar.Budget(10 ** 7), 'natural')) == v5_admissible(n, m, 3, ()), (n, m)
        assert qi.mod3_sums(n, hi + 1) == [] and qi.mod3_sums(n, hi) != [], (n, hi)


def q_720_order_15_is_ruled_out():
    # Replicata: column 720 of mstar.js (720 = 16 * 45); mstar.RESIDUE[720], enumerated by chain_none with a cap of 10
    # nodes; the generators x^k (x-1)^15 mod x^16 - 1 of L(16, 15), and the class sizes of 720 mod 16.
    # Expectata: hi = 14 with hiWhy ["residue", 16], from the claim (15, (16,), a sweep), which the enumeration settles
    # within the 10 nodes (it uses L+, as 720 < 2^15).  Independently, BGPW's Prop. 4.4 (q = 4) in residue form: every
    # generator is odd in every coordinate and is +-2^15 at x = -1, and every class has 45 elements, so in an
    # admissible D = sum_k z_k g_k every D_r is odd, so sum_k z_k is odd, so |D(-1)| = 2^15 |sum_k +-z_k| >= 2^15 > 720,
    # while |D(-1)| <= sum_r size(16, r) = 720: there is none.
    _, got = disk()
    lo, hi, _, why = got['m']['cols'][720 - 1]
    assert (hi, why) == (14, ['residue', 16]), (lo, hi, why)
    m, chain, sweep = mstar.RESIDUE[720]
    assert (m, chain) == (15, (16,)) and mstar.chain_none(720, m, chain, sweep, 10) is True
    poly = [1]
    for _ in range(15): poly = [a - b for a, b in zip([0] + poly, poly + [0])]
    G = [[poly[(r - k) % 16] for r in range(16)] for k in range(16)]          # G[k]: x^k (x-1)^15 mod x^16 - 1
    assert all(x % 2 for g in G for x in g) and {sum(x * (-1) ** r for r, x in enumerate(g)) for g in G} == {2 ** 15, -2 ** 15}
    assert {len(range(r, 720, 16)) for r in range(16)} == {45} and 2 ** 15 > 720


def q_chain_none_fails_loudly():
    # Replicata: chain_none on 240@11 mod 13 with a cap of 10 nodes, in each sweep; and on 432@11 mod 5 (where p432
    # lives).
    # Expectata: Capped (never a silent False or True on a partial enumeration); then False with a large cap.
    for sweep in mstar.SWEEPS:
        try:
            mstar.chain_none(240, 11, (13,), sweep, 10)
        except mstar.Capped:
            pass
        else:
            # TODO: error copy; says a capped enumeration did not raise Capped
            raise AssertionError('Claude: "a capped enumeration did not raise Capped"')
        assert mstar.chain_none(432, 11, (5,), sweep, 10 ** 7) is False


def main():
    names = sys.argv[1:] or [n for n in globals() if n.startswith('q_')]
    failed = 0
    for n in names:
        t0, c0 = time.time(), time.process_time()
        try:
            globals()[n]()
            # TODO: runner line; says the named qual passed, with its seconds and this process's CPU seconds
            print(f'Claude: "PASSED" {n} ({time.time() - t0:.1f} s, {time.process_time() - c0:.1f} CPU s)', flush=True)
        except Exception:
            failed += 1
            # TODO: runner line; says the named qual failed, with its seconds and this process's CPU seconds, followed by the traceback
            print(f'Claude: "FAILED" {n} ({time.time() - t0:.1f} s, {time.process_time() - c0:.1f} CPU s)\n' + traceback.format_exc(), flush=True)
    # TODO: runner summary; says how many quals passed out of how many
    print(f'Claude: "{len(names) - failed} of {len(names)} passed"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
