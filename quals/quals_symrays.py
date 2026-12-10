"""Quals for the exact-order doubling arguments in the Symmetry section."""
from itertools import product
from math import log2, prod
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from pow2rate import CONSTRUCTIONS, chart, construction, fill, uniform_gap
from quals_symtransport_page import fold, math, HUB


def frozen():
    """chart_intervals() by today's checker on the data of quals_index's BEFORE_GEMINI, before the sequences of
    2026-12-06, when the champion was 7360:15 and the gap 1 from exponent 148: numbers that never move."""
    import json, subprocess
    sys.path.insert(0, str(ROOT/'quals'))
    import quals_index as qi
    code = ('import json,sys; sys.path.insert(0,"proofs"); from symrays import chart_intervals; '
            'print(json.dumps(chart_intervals()))')
    with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
        return json.loads(subprocess.run([sys.executable, '-B', '-I', '-S', '-c', code], cwd=root,
                                         capture_output=True, text=True, check=True).stdout)


# test_uniform_exact_constructions's expansion by today's code in a tree that quals_index.frozen_tree makes, from the
# construction's own first order, M depth + max u (residue_seeds: every order from it on is a join of the construction;
# #symrays states it as the start of the construction's range): the champion, its gap and K, that first order, and each
# (h, m) expanded at the four scales.
FILL = r'''
import json, sys
from math import prod
sys.path.insert(0, "proofs")
from pow2rate import construction, fill, uniform_gap
from symrays import chart_intervals, residue_seeds
con = construction()
N, M = con.champion
gap, _, K = uniform_gap(con)
lower = chart_intervals()
bases = residue_seeds(lower)
first = M*con.depth + max(u for j, u in bases)
done = []
for h in (K, K+34, 347, 758):
    top = 0
    while N**(top+gap+1) <= 2**(M*h):
        top += 1
    for m in range(max(first, top-M-1), top+1):
        j, u = bases[m % M]
        t, rem = divmod(m-u, M)
        assert rem == 0 and t >= con.depth, (h, m)
        parts = fill(con, t, 2**(h-j))
        assert 2**j*sum(c*prod(factors) for c, factors in parts) == 2**h, (h, m)
        assert {u+M*len(factors) for c, factors in parts} == {m}, (h, m)
        done.append([h, m])
print(json.dumps(dict(champion=con.champion, gap=gap, K=K, first=first, done=done)))
'''


def order(signs):
    for j in range(len(signs)):
        if sum(s*i**j for i,s in enumerate(signs)):
            return j
    raise AssertionError('A sign polynomial is nonzero.')


def rate_floor(M, N, x):
    """floor(M x / log2 N), exactly: the largest j with N^j <= 2^(M x)."""
    j = int(M*x/log2(N))
    while N**j > 2**(M*x):
        j -= 1
    while N**(j+1) <= 2**(M*x):
        j += 1
    return j


def stated_range(con):
    """#symrays's theorem's range at 2^k, for the construction con: every m <= max(k, floor(alpha(k-1)) - (gap - 1))
    and, for k <= K + 1 (K the last exponent of the proof's chart paragraph), every m <= l_{k-1} + 1, with l_h Figure
    2's lower bound at 2^h and l_0 = 0."""
    N, M = con.champion
    gap, _, K = uniform_gap(con)
    lower = [0] + [col[0] for col in chart('pow2')['cols']]
    return lambda k: max(k, rate_floor(M, N, k-1) - (gap-1), lower[k-1] + 1 if k <= K + 1 else 0)


class SymmetryRays(unittest.TestCase):
    def test_both_fold_orientations(self):
        # Replicata: fold every sequence of 1..9 signs, including constants.
        # Expectata: one fold keeps the order, one of the other two adds
        # exactly one, and each has its specified symmetry. Resultata
        # before: using just one orientation sometimes added three.
        from symrays import folds
        failures = set()
        for n in range(1,10):
            for p in product((-1,1), repeat=n):
                m = order(p)
                kept,left,right = folds(p,m)
                for signs,target in ((kept,m),(left,m+1),(right,m+1)):
                    self.assertEqual(signs[::-1],tuple((-1)**target*s for s in signs))
                self.assertEqual(order(kept),m)
                raised = [order(left),order(right)]
                self.assertEqual(min(raised),m+1)
                failures.update(i for i,v in enumerate(raised) if v>m+1)
        self.assertEqual(failures,{0,1})

    def test_dyadic_and_other_lengths_by_enumeration(self):
        # Replicata: enumerate spectra and their correctly symmetric subset
        # on four rays. Expectata: the two inherited orders are always in
        # that subset. Resultata before: only fixed-order tails were given.
        from symrays import folds
        for a,last in ((1,4),(3,2),(5,1),(6,1)):
            prior = {}
            for k in range(last+1):
                n = a*2**k
                all_orders, symmetric = {},set()
                for signs in product((-1,1), repeat=n-1):
                    p = (1,)+signs
                    m = order(p)
                    all_orders[m] = p
                    if p[::-1]==tuple((-1)**m*s for s in p):
                        symmetric.add(m)
                self.assertTrue(set(range(k+1)) <= symmetric)
                for j,p in prior.items():
                    self.assertTrue({j,j+1} <= symmetric)
                    self.assertEqual({j,j+1}, {order(w) for w in folds(p,j)} & {j,j+1})
                prior = all_orders

    def test_at_least_order_uses_both_top_parities(self):
        # BGPW allow a witness above the requested order. Whenever the
        # maximum rises by one, the two folds of last length's maximum
        # cover every requested parity, even if lower exact orders have gaps.
        from symrays import folds
        for n in range(1,8):
            sequences = product((-1,1),repeat=n)
            best = max(sequences,key=order)
            m = order(best)
            doubled = max(map(order,product((-1,1),repeat=2*n)))
            if doubled == m+1:
                candidates = folds(best,m)
                for target in range(doubled+1):
                    self.assertTrue(any(order(w)>=target and
                        w[::-1]==tuple((-1)**target*s for s in w) for w in candidates))
        self.assertIn('id="ray-maxima"',fold('symrays'))

    def test_signing_and_finite_interior(self):
        # Replicata: sign a join whose unchanged signs cancel, verify each
        # finite first from its recorded product, and check every finite
        # lower endpoint used in the extension to all exponents.
        # Expectata: cancellation is avoidable and the interval has no holes.
        from symrays import chart_intervals
        p = (1,-1)
        self.assertEqual(order(p+tuple(-s for s in p)),2)
        self.assertEqual(order(p+p),1)
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems", of recomputing Astra's sections
        # on the sequences of 2026-12-06): the interval runs to the exponent K from which the construction from
        # seeds applies, with the gap of the live champion (K = 128 and gap 2 since that day); until then K = 148,
        # gap 1 and 7360:15, which frozen() keeps.
        lower = chart_intervals()
        self.assertEqual(lower[10:15],[11,12,13,15,16])
        con = construction()
        N, M = con.champion
        gap, _, K = uniform_gap(con)
        self.assertEqual(len(lower), K+1)
        self.assertTrue(all(N**(m+gap+1) > 2**(M*h) for h,m in enumerate(lower)))
        cols = chart('pow2')['cols']
        self.assertEqual(lower[1:],[v[0] for v in cols[:K]])
        old = frozen()
        self.assertEqual(len(old), 149)
        self.assertGreaterEqual(old[148],170)
        self.assertTrue(all(7360**(m+2) > 2**(15*h) for h,m in enumerate(old)))

    def test_the_interior_of_every_construction_holds_today(self):
        # Replicata: for every construction of proofs/pow2rate.py (the champion's and 7360:15's), its uniform gap and
        # the exponent K it applies from on today's data, and Figure 2's columns up to K.
        # Expectata: each column h up to K has N^(m+gap+1) > 2^(M h), the interior that #symrays's range needs at that
        # construction's rate, as test_signing_and_finite_interior asks of the champion's, and 7360:15's gap is 1; so
        # the range #symrays stated at 7360:15's rate before 2026-12-06 (gap 1) still holds today, beside the one it
        # states now.
        # Resultata before: #symrays moved to 20288:17's rate (S43 of scratch/recompute-20261206/NOTES.md), and the old
        # range was checked only on BEFORE_GEMINI's data (Opus 5.5, 2026-12-07, new, red first on Figure 2 with the
        # column 2^20 two orders lower).
        lower = [0] + [col[0] for col in chart('pow2')['cols']]
        self.assertEqual(uniform_gap(CONSTRUCTIONS[7360, 15])[0], 1)
        for con in CONSTRUCTIONS.values():
            N, M = con.champion
            gap, _, K = uniform_gap(con)
            self.assertEqual([h for h, m in enumerate(lower[:K+1]) if N**(m+gap+1) <= 2**(M*h)], [], con.champion)

    def test_uniform_exact_constructions(self):
        # Replicata: expand the actual join of the construction from seeds for
        # every target residue at the threshold and three higher scales.
        # Expectata: the sum has the prescribed length and each term has exact order.
        # 2026-12-07 (Opus 5.5): pow2rate.fill of the live champion's construction (the five seeds of 2026-12-06)
        # in place of six_block_join of 7360:15's, gone with it; the scales start at its K (until then 148) and the
        # orders run from one past the interval's to floor(alpha h) - gap.
        from symrays import chart_intervals, residue_seeds
        con = construction()
        N, M = con.champion
        gap, _, K = uniform_gap(con)
        lower = chart_intervals()
        bases = residue_seeds(lower)
        # The orders start at the construction's own first order, M depth + max u, as the frozen script FILL does.
        # Until 2026-12-08 they started one past the chart's last order, lower[K] + 1 = 152, which left the first
        # scale, h = K = 128, with no order at all: the threshold case, t equal to the construction's depth, was
        # expanded nowhere for the live champion. (Fable 5.2; a reviewing sub-agent found it,
        # scratch/wolf-20261208/agentC/report.txt.)
        first = M*con.depth + max(u for j,u in bases)
        expanded = 0
        for h in (K,K+34,347,758):
            top = 0
            while N**(top+gap+1) <= 2**(M*h):
                top += 1
            expanded += len(range(max(first,top-M-1),top+1)) > 0
            for m in range(max(first,top-M-1),top+1):
                j,u = bases[m%M]
                t,rem = divmod(m-u,M)
                self.assertEqual(rem,0)
                self.assertGreaterEqual(t,con.depth)
                parts = fill(con,t,2**(h-j))
                self.assertEqual(2**j*sum(c*prod(factors) for c,factors in parts),2**h)
                self.assertEqual({u+M*len(factors) for c,factors in parts},{m})
        self.assertEqual(expanded, 4)

    def test_the_page_states_the_champion_s_range(self):
        # Replicata: read #symrays's formulas: the theorem's range and alpha, and the paragraph that carries the
        # interval on by the construction from seeds. Compute each number from the live champion's construction: its
        # gap and K (pow2rate.uniform_gap), its first order M depth + max u (symrays.residue_seeds), its threshold and
        # the power of two its products are multiples of.
        # Expectata: the page states alpha = M/log2 N, the range floor(alpha(k-1)) - (gap - 1) each time, and the
        # construction's numbers as computed, so a new champion or a new gap turns this red until #symrays is restated.
        # Resultata before: the quals above check the live champion's construction, but none read the rate, the range
        # or the numbers that #symrays states, so a page left at an earlier champion passed them all (Opus 5.5,
        # 2026-12-07, new, red first on the page with alpha, the range's 1 or K changed).
        from symrays import chart_intervals, residue_seeds
        con = construction()
        N, M = con.champion
        gap, _, K = uniform_gap(con)
        seeds = residue_seeds(chart_intervals())
        top_u = max(u for j, u in seeds)
        first = M*con.depth + top_u
        num, den = con.threshold.numerator, con.threshold.denominator
        formulas = math(fold('symrays'))
        ranges = re.findall(r'\\lfloor\\alpha\(k-1\)\\rfloor(?:-(\d+))?', formulas)
        self.assertTrue(ranges)
        self.assertEqual({int(c or 0) for c in ranges}, {gap-1})
        for shown in (rf'\alpha={M}/\log_2{N}', rf'h\ge{K}', rf'M\le{first-1}', rf'{first}\leM\le\lfloor\alphah\rfloor-{gap}',
                      rf'r=M\bmod{M}', rf'u_r\le{top_u}', rf't=(M-u_r)/{M}\ge{con.depth}',
                      rf'({num}\cdot2^{{j_r}})^{{{M}}}\le{den}^{{{M}}}{N}^{{u_r+{gap}}}',
                      rf'2^{{h-j_r}}\ge({num}/{den}){N}^t', rf'{1 << con.shift}^t', rf'{M}t'):
            self.assertIn(shown, formulas)

    def test_the_theorem_states_at_least_its_range_before_gemini(self):
        # Replicata: read #symrays's theorem today, every m <= max(k, floor(alpha(k-1)) - (gap - 1)) and, for k <= K + 1
        # (K the last exponent of the proof's chart paragraph, "1 <= h <= K"), every m <= l_{k-1} + 1, with l_h Figure
        # 2's lower bound at 2^h and l_0 = 0; and the theorem as BEFORE_GEMINI (a70c447) stated it, every
        # m <= floor(alpha0 (k-1)) - (gap0 - 1). Compare the two ranges at every k, exactly: floor(M x / log2 N) is the
        # largest j with N^j <= 2^(M x), and past the k at which alpha - alpha0 (bounded below by two integer powers)
        # makes up the difference of the two offsets, the rates alone decide it.
        # Expectata: the page states the clause with the proof's cutoff, and at every k today's range reaches the old.
        # Resultata before: the theorem's range fell from floor(alpha0(k-1)) to max(k, floor(alpha(k-1)) - 1) with the
        # sequences of 2026-12-06, one order lower at 16 exponents from k = 13 to 43 (S43 of
        # scratch/recompute-20261206/NOTES.md), and no qual held the theorem to the range it stated before (Opus 5.5,
        # 2026-12-08, new, red first on the page without the clause and with its cutoff past the proof's chart
        # paragraph, and on Figure 2 with the column 2^20 one order lower).
        from fractions import Fraction
        from math import ceil
        sys.path.insert(0, str(ROOT/'quals'))
        import quals_index as qi
        con = construction()
        N, M = con.champion
        gap, _, K = uniform_gap(con)
        reach = stated_range(con)
        with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
            old = math(fold('symrays', root))
        (M0, N0), = {(int(a), int(b)) for a, b in re.findall(r'\\alpha=(\d+)/\\log_2(\d+)', old)}
        offset0, = {int(c or 0) for c in re.findall(r'\\lfloor\\alpha\(k-1\)\\rfloor(?:-(\d+))?', old)}
        q = 10**4
        gain = Fraction(M*q, (N**q).bit_length()) - Fraction(M0*q, (N0**q).bit_length() - 1)
        self.assertGreater(gain, 0)
        top = max(K + 1, ceil(Fraction(gap - 1 - offset0) / gain) + 1)
        self.assertEqual([k for k in range(1, top+1) if reach(k) < rate_floor(M0, N0, k-1) - offset0], [])
        # The clause's cutoff K + 1 among the numbers of the theorem's formulas (the fold's first paragraph), and the
        # chart paragraph's K among those of the fold's. Until 2026-12-08 08:34 this asked for the formulas
        # 1\leh\leK, k\leK+1, m\lel_{k-1}+1 and l_0=0 as written, so that a change of notation alone, l written \ell,
        # turned it red (persona13 of the sign-off message; scratch/signoff-20261207/redfirst/redfirst26.py and .out);
        # from then to 09:12 for K and K + 1 anywhere in the fold, so that the theorem without its clause passed
        # while the proof's last paragraph kept the cutoff (fact-check 36; Fable 5.2, redfirst27.py and .out).
        body = fold('symrays')
        # (whole numbers only: the digits of a decimal, as of the theorem's 73.81%, are no number of its formulas)
        numbers = lambda text: {int(x) for x in re.findall(r'(?<![\d.])\d+(?![\d.])', math(text))}
        theorem = re.findall(r'<p[^>]*>(.*?)</p>', body, re.S)[0]
        self.assertIn(K + 1, numbers(theorem))
        self.assertIn(K, numbers(body))

    def test_uniform_exact_constructions_before_gemini(self):
        # Replicata: run test_uniform_exact_constructions's expansion (FILL) by today's code on the data of
        # BEFORE_GEMINI (a70c447), when the champion was 7360:15.
        # Expectata: that day's construction has gap 1 from K = 148 and its own first order 171 (#symrays then: "For
        # 171 <= M <= floor(alpha h) - 1"), and at the scales 148, 182, 347 and 758 every order from 171 or 16 below
        # the top to floor(alpha h) - 1 is a join of products of the required exact order, as that qual asked of the
        # six-block join until 2026-12-07.
        # Resultata before: that qual expands today's champion's construction since then (S45 of
        # scratch/recompute-20261206/NOTES.md), and that day's construction at its scales was expanded nowhere (Opus 5.5,
        # 2026-12-07, new, red first with BEFORE_GEMINI pointed at AFTER_GEMINI and with fill's first product dropped).
        import json, subprocess
        sys.path.insert(0, str(ROOT/'quals'))
        import quals_index as qi
        with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
            out = json.loads(subprocess.run([sys.executable, '-B', '-I', '-S', '-c', FILL], cwd=root,
                                            capture_output=True, text=True, check=True).stdout)
        self.assertEqual((out['champion'], out['gap'], out['K'], out['first']), ([7360, 15], 1, 148, 171))
        self.assertEqual(sorted({h for h, m in out['done']}), [148, 182, 347, 758])

    def test_sparse_exceptional_lengths_in_every_interval(self):
        # Any possible exception must have log2(n)<C*m and m<2^v2(n).
        # Enumerate this necessary condition with several artificial C's.
        # Outside the short initial segment, all surviving integers must be
        # multiples of the same power of two, independently of interval start.
        body = fold('symrays')
        self.assertIn('href="#symtransport"',body)
        self.assertIn(r'O(H/\logH)',math(body))
        for C in (1,2,7):
            for exponent in range(2,9):
                H = 4**exponent
                denominator = 1
                while C*denominator<=exponent:
                    denominator *= 2
                for start in (1,H//3,8*H+13):
                    candidates = [n for n in range(start,start+H+1)
                                  if n>=2**exponent and
                                  (n.bit_length()-1)//C < (n & -n)-1]
                    self.assertTrue(all(n%denominator==0 for n in candidates))
                    self.assertLessEqual(len(candidates),H//denominator+1)

    def test_diagonal_doublings_and_displayed_density(self):
        # Replicata: use an order-15 sequence at exponent 13 and slope 8/7.
        # Expectata: every allowed excess is reached with at least one fold.
        # Read the signed proof and check its density and source links.
        from symrays import diagonal_doublings
        for k in range(211,251):
            for d in range(1,k//7+1):
                copies,keep,raise_order = diagonal_doublings(13,2,k,d)
                self.assertEqual(13*copies+keep+raise_order,k)
                self.assertEqual(15*copies+raise_order,k+d)
                self.assertGreaterEqual(keep,0)
                self.assertGreaterEqual(raise_order,0)
                self.assertGreater(keep+raise_order,0)
        body = fold('symrays')
        formulas = math(body)
        self.assertIn(r'2-c',formulas)
        self.assertIn(r'\lfloor\alpha(k-1)\rfloor',formulas)
        self.assertIn(f'{100*(2-2/log2(3)):.2f}',body)
        self.assertIn('— Astra',body)
        for href in ('#exact-wrap','#pow2-rate','https://arxiv.org/html/1912.03491v1#S6',
                     HUB+'proofs/symrays.py'):
            self.assertIn(f'href="{href}"',body)


if __name__ == '__main__':
    unittest.main()
