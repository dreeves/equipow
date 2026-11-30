"""Qualify the unrestricted multiplicities at the first open length of order 13."""
from itertools import combinations, product
from math import comb
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
import root480 as proof


class Multiplicity(unittest.TestCase):
    def test_class_maximum_for_actual_signs(self):
        # Replicata: enumerate a class with tied, negative and positive weights.
        # Expectata: assigning its prescribed plus signs to the largest weights
        # attains the maximum. Resultata before: the checked bound was in scratch.
        weights=(11,-4,0,11,-2,3,7)
        for k in range(len(weights)+1):
            exact=max(2*sum(weights[i] for i in selected)-sum(weights)
                      for selected in combinations(range(len(weights)),k))
            self.assertEqual(proof.class_max(sorted(weights,reverse=True),k),exact)

    def test_prime_profiles_and_the_derivative_grid(self):
        # Replicata: enumerate the odd primes' signed capacities and the
        # derivative ceiling. Expectata: the entire interval misses the first
        # nonzero grid point. Resultata before: the page showed neither bound.
        for p,m,count in ((7,13,6),(13,13,2508),(7,9,224),(7,8,1572)):
            n=480 if m==13 else 240
            rows=list(proof.profiles(n,p,m))
            self.assertEqual(len(set(rows)),count)
            self.assertTrue(all(sum(d)==0 and all((z-len(range(i,n,p)))%2==0
                                                  for i,z in enumerate(d)) for d in rows))
        self.assertEqual(proof.low_norm_elevens(),[])
        bound=proof.twice_slope_bound()
        self.assertEqual(bound,64966)
        self.assertLess(bound,2*32768)

    def test_half_profiles_at_both_neighboring_orders(self):
        # Replicata: impose mod-7 sums on the two decimations, then check the
        # moment of every constant class. Expectata: k=8 still has controls,
        # while k=9 has none. Resultata before: no public checker.
        self.assertEqual(proof.half_counts(9),(26,0))
        self.assertEqual(proof.half_counts(8),(242,20))
        # Independent low-order sign control. Every extremal class in an
        # actual sequence of order at least eight obeys the displayed congruence.
        w=[(-1)**i.bit_count() for i in range(256)]
        d=[sum(w[j::7]) for j in range(7)]
        for r in range(7):
            h=sum(t*z for t,z in enumerate(w[r::7]))
            self.assertEqual((sum(z*((a-r)**7-7*a) for a,z in enumerate(d))-49*h)%343,0)

    def test_the_gold_target_links_to_this_proof(self):
        # Replicata: follow the result for 480 from its gold-firsts discussion.
        # Expectata: both the exact replay and the surviving case are visible.
        page=(ROOT/'index.html').read_text()
        gold=page.split('id="gold-firsts">')[1].split('</div>')[0]
        self.assertIn('href="#root480"',gold)
        fold=page.split('id="root480">')[1].split('</div>')[0]
        for fact in ('proofs/root480.py','32{,}768','32{,}483',r'2\le j\le8'):
            self.assertIn(fact,fold)


if __name__=='__main__':
    unittest.main()
