"""Independent literal sign, weight and cubic controls on the digit-count obstructions."""
from itertools import combinations, product
from math import comb
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class DigitWeights(unittest.TestCase):
    def test_order_of_every_translated_radial_rule_on_four_digits(self):
        # Make each rule and complement each possible set of input digits.
        # The first surviving Taylor coefficient must be at the first
        # nonzero symmetric Walsh level, including constants and parity.
        from digitweights import radial_order
        k=4
        for signs in product((-1,1),repeat=k+1):
            rank=radial_order(signs)
            for mask in range(1<<k):
                w=[signs[(i^mask).bit_count()] for i in range(1<<k)]
                z=next(j for j in range(k+1) if sum(s*comb(i,j) for i,s in enumerate(w)))
                self.assertEqual(rank,z)

    def test_the_opposite_swap_forces_too_many_disagreements(self):
        # Enumerate the two-cycles of one mixed swap in the ordinary bits
        # and one after a complement. Reversing the prescribed orientation
        # leaves the forced disagreements invariant.
        from digitweights import swap_pairs
        for a,b,mask in ((0,1,0),(1,6,0),(2,6,4),(2,6,0)):
            conflicts=0
            for y in range(1<<16):
                if (y>>a&1,y>>b&1)!=(0,1):
                    continue
                i=y^mask
                j=i^(1<<a)^(1<<b)
                conflicts+=set((i%3,j%3))=={1,2}
            self.assertEqual(conflicts,swap_pairs(a,b,mask))
            if conflicts:
                self.assertGreater(conflicts,2*1081)

    def test_exception_moments_for_physical_classes(self):
        from digitweights import exception_weights,group_values,moments
        for group,orbits in [((2,7,11),[(1,1),(3,2)]),((1,5,9,14),[(0,2),(2,3),(4,1)])]:
            mask=sum(1<<j for j in group)
            positions=[]
            for i in range(65536):
                y=i^43690
                a=(y&mask).bit_count()
                if (a,y.bit_count()-a) in orbits:
                    positions.append(i)
            self.assertEqual(moments(exception_weights(len(group),orbits),group_values(group)),
                             (len(positions),sum(positions),sum(i*i for i in positions)))

    def test_all_two_group_supports_fail_by_the_third_moment(self):
        from digitweights import candidates
        counts,residues=candidates()
        self.assertEqual(counts,[(0,0),(0,0),(0,0),(0,0),(6,0),(0,0),(1022,0),(3040,5),(0,0)])
        self.assertEqual(sorted(residues),[81,1053,1296,1620,1620])
        self.assertFalse(any(x%2187==0 for x in residues))
        page=(ROOT/'index.html').read_text()
        proof=page.partition('id="digit-counts">')[2].partition('</div>')[0]
        self.assertIn('proofs/digitweights.py',proof)
        self.assertIn('2187',proof)


if __name__=='__main__':
    unittest.main()
