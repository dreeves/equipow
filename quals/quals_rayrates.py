"""Exact controls for the prime-power bounds on each even-base ray."""
from math import gcd, lcm
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class RayRates(unittest.TestCase):
    def test_first_unavailable_prime_power_competes_with_other_primes(self):
        from rayrates import obstruction
        cases=[(1,2,(3,1)),(3,2,(5,1)),(15,2,(7,1)),(1,6,(5,1)),
               (3*5*7*11*13*17,2,(3,2)),(1,2*3*5*7*11*13*17,(19,1))]
        for a,b,expected in cases:
            p,j=obstruction(a,b)
            self.assertEqual((p,j),expected)
            self.assertTrue(all((a*b**k)%p**j for k in (1,8,17)))
            self.assertTrue(all((a*b**k)%p**(j-1)==0 for k in (1,8,17)))

    def test_shifted_rational_orbits_as_integer_polynomials(self):
        from rayrates import orbit, reduced
        from primerates import cyclotomic
        for p in (3,5):
            for e in (1,2,3,4,5,6,9,10,12,15,18,25,27):
                f=cyclotomic(e)
                for w in (-3,-1,0,1,2):
                    coefficients=orbit(p,e,w)
                    expected=sum(w**(i*(e//p)) for i in range(p)) if e%p==0 else (1-w**e)**(p-1)
                    self.assertEqual(reduced(coefficients,f),[expected]+[0]*(len(f)-2))

    def test_mixed_centers_clear_digits_with_no_single_invertible_center(self):
        from rayrates import residues
        for radix,centers in ((6,(2,3)),(30,(6,10,15)),(42,(15,21,35))):
            self.assertEqual(gcd(radix,*centers),1)
            self.assertTrue(all(gcd(radix,x)>1 for x in centers))
            ways=residues(radix,centers)
            self.assertEqual(len(ways),radix)
            for i,terms in enumerate(ways):
                self.assertEqual(sum(terms)%radix,i)
                self.assertLessEqual(len(terms),radix-1)
                self.assertTrue(set(terms)<=set(centers))

    def test_written_proof_links_its_construction_and_checker(self):
        page=(ROOT/'index.html').read_text()
        self.assertIn('id="prime-power-rays"',page)
        body=page.split('id="prime-power-rays"',1)[1].split('</blockquote>',1)[0]
        for href in ('#prime-rates','https://github.com/dreeves/equipow/blob/main/proofs/rayrates.py'):
            self.assertIn(f'href="{href}"',body)
        self.assertIn('— Astra',body)


if __name__=='__main__':
    unittest.main()
