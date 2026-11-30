"""Residue restrictions on the first possible lengths at orders 17, 19, and 20."""
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class FirstConditions(unittest.TestCase):
    def test_both_orientations_and_the_five_position_count(self):
        # Replicata: enumerate all bounded seven-class vectors and match every
        # ordered split of five positions into two, a middle, and two.
        # Expectata: both sign orientations and the independent subset count
        # agree with the checker. Resultata before: neither was on the page.
        import firstconditions as fc
        D = (196, 98, 0, -98, -196, 49, -49)
        sizes = [len(range(r, 1440, 7)) for r in range(7)]
        vals = [[x for x in range(-h, h+1, 2) if x % 49 == 0] for h in sizes]
        possible = {v for v in product(*vals) if sum(v) == 0 and all(
            sum(comb(j, i)*v[j] for j in range(i, 7)) % 343 == 0 for i in range(5))}
        self.assertEqual(possible, {D, tuple(-x for x in D)})
        self.assertEqual(fc.exception_residues(), (12, 5))
        pairs = Counter()
        total = 0
        for c in range(2, sizes[0]-2):
            for a in range(c-1):
                pairs[(a+c-1) % 49, (a*a+(c-1)**2) % 7] += 1
            for d,e in combinations(range(c+1, sizes[0]), 2):
                total += pairs[(12-c-d-e) % 49, (5-c*c-d*d-e*e) % 7]
        self.assertEqual(total, 7499010)
        self.assertEqual(fc.subset_count(), total)

    def test_double_root_bounds_and_the_page_links(self):
        # Replicata: compute the Gaussian factors without a root routine and
        # compare the extremal derivative of the two balanced parity classes.
        # Expectata: both lengths force the derivative to vanish; the linked
        # proof and checker are reachable. Resultata before: both were absent.
        import firstconditions as fc
        page = (ROOT/'index.html').read_text()
        gold, = re.findall(r'<div id="gold-firsts">(.*?)</div>', page, re.S)
        fold, = re.findall(r'<div id="first-conditions">(.*?)</div>', page, re.S)
        self.assertIn('href="#first-conditions"', gold)
        self.assertIn('proofs/firstconditions.py', fold)
        self.assertIn('7{,}499{,}010', fold)
        for n,m in ((1440,17), (2880,19)):
            value = (1j-1)**m*(1j+1)
            self.assertEqual(abs(value), 2**((m+1)//2))
            even = list(range(0, n, 2))
            maximum = 2*(sum(even[n//4:])-sum(even[:n//4]))
            self.assertEqual(fc.derivative_bound(n,m), (maximum,2**(m+2)))
            self.assertLess(maximum, 2**(m+2))
            self.assertIn(f'href="#entry-{n}"', fold)


if __name__ == '__main__':
    unittest.main()
