"""Qualify the rational uniform cutoff and its finite center certificate."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class Threshold27(unittest.TestCase):
    def test_finite_and_infinite_parts_meet(self):
        # Replicata: recompute every finite center and compare using integers.
        # Expectata: each admissible length beyond (27/10)^m is covered.
        # Resultata before: only the uniform base 3 was verified.
        from threshold27 import bounds
        vals=list(bounds())
        self.assertEqual(len(vals),129)
        self.assertTrue(all(b*10**m<=27**m for m,b in enumerate(vals,1)))
        self.assertLessEqual(130**8*20**130,27**130)
        self.assertLess(20*131**8,27*130**8)
        self.assertGreater(129**8*20**129,27**129)

    def test_literal_prefixes_have_odd_coefficients_and_the_required_zero(self):
        # The derivative basis here uses powers, independent of the checker’s divisions.
        from threshold27 import extras,prefixes
        for m,g in extras().items():
            self.assertTrue(all(z%2 for z in g))
            self.assertEqual(len(g)%(2<<m.bit_length()),1<<m.bit_length())
            self.assertEqual(g[::-1],tuple((-1)**m*z for z in g))
            self.assertTrue(all(sum(z*i**j for i,z in enumerate(g))==0 for j in range(m)))
            self.assertIn(g,list(prefixes(m)))

    def test_padding_preserves_the_required_length_class(self):
        # Choose cases where the filler length alone does not enforce the residue.
        from threshold27 import center_length
        from symthreshold import prefix
        from symseam import load
        for m,P,H in ((7,16,6),(9,26,14),(11,37,10)):
            T=1<<m.bit_length()
            g=prefix(m)
            want=[]
            for s in range(len(g)//2+1):
                A=H
                while A<(P-1)*load(g,s) or (len(g)+(len(g)+2*s)*P*A)%(2*T)!=T:
                    A+=H
                want.append(len(g)+(len(g)+2*s)*P*A)
            self.assertEqual(center_length(m,g,P,H),min(want))

    def test_page_links_to_the_exact_certificate(self):
        page=(ROOT/'index.html').read_text()
        block=page.partition('id="uniform-base"')[2].partition('</div>')[0]
        self.assertIn('proofs/threshold27.py',block)
        self.assertIn('27/10',block)


if __name__=='__main__':
    unittest.main()
