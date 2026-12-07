"""Quals for the exact-order doubling arguments in the Symmetry section."""
from itertools import product
from math import log2, prod
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from pow2rate import chart, construction, fill, uniform_gap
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


def order(signs):
    for j in range(len(signs)):
        if sum(s*i**j for i,s in enumerate(signs)):
            return j
    raise AssertionError('A sign polynomial is nonzero.')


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
        for h in (K,K+34,347,758):
            top = 0
            while N**(top+gap+1) <= 2**(M*h):
                top += 1
            for m in range(max(lower[K]+1,top-M-1),top+1):
                j,u = bases[m%M]
                t,rem = divmod(m-u,M)
                self.assertEqual(rem,0)
                self.assertGreaterEqual(t,con.depth)
                parts = fill(con,t,2**(h-j))
                self.assertEqual(2**j*sum(c*prod(factors) for c,factors in parts),2**h)
                self.assertEqual({u+M*len(factors) for c,factors in parts},{m})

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
