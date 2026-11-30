"""Qualify the finite collision bound independently of its rounded integer arithmetic."""
from fractions import Fraction
from itertools import product
from math import comb, prod
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class StencilCount(unittest.TestCase):
    def test_gram_norms_against_shifted_differences(self):
        # Replicata: construct the orthogonal weights on each finite window.
        # Expectata: exact binomial norm and zero inner product with earlier
        # monomials. Resultata: the earlier bound summed the full widths.
        from stencilcount import norms
        def generalized(n,j):
            return comb(n,j) if n>=0 else (-1)**j*comb(j-n-1,j)
        for P in (7,16,41):
            for j,(upper,exp) in enumerate(norms(P,min(6,P))):
                def numerator(x):return generalized(x,j)*generalized(x-P,j)
                weights=[Fraction(sum((-1)**(j-i)*comb(j,i)*numerator(x+i)
                                      for i in range(j+1)),comb(2*j,j)) for x in range(P)]
                self.assertTrue(all(sum(w*x**i for x,w in enumerate(weights))==0 for i in range(j)))
                exact=sum(x*x for x in weights)
                self.assertEqual(exact,Fraction(comb(P+j,2*j+1),comb(2*j,j)))
                self.assertLessEqual(exact,upper*Fraction(2)**exp)
                self.assertLess(upper*Fraction(2)**exp,exact*(1+Fraction(1,1<<42)))

    def test_prime_power_transcript_controls_jets_of_binary_subsets(self):
        # Enumerate all binary subsets on 12 sites. In a transcript reveal the
        # total count and only two of the three fine bins. For matching inputs
        # and lower moments, the next Taylor coefficient must agree mod three.
        from stencilcount import groups
        self.assertEqual(list(groups(5,12,((3,1),))),[(2,4,0,1,1),(1,12,0,1,1),(1,12,1,4,3)])
        seen={}
        coarse={}
        for bits in product((0,1),repeat=12):
            data=(sum(bits),sum(bits[0::3]),sum(bits[1::3]))
            for j in range(1,5):
                c=sum(x*comb(i,j) for i,x in enumerate(bits))
                self.assertEqual(seen.setdefault((j,data),c%3),c%3)
                coarse.setdefault((j,data[0]),set()).add(c%3)
                data+= (c,)
        self.assertTrue(any(len(values)>1 for values in coarse.values()))
        with self.assertRaises((AssertionError,KeyError)):
            list(groups(7,12,((9,1),)))

    def test_integer_upper_products_enclose_independent_fractions(self):
        from stencilcount import groups,product_bound,fits
        for P in (60,100,130,180):
            r=10
            levels=((2,2),(3,1),(4,1),(5,1))
            exact=Fraction(1)
            for count,n,start,end,D in groups(r,P,levels):
                for j in range(start,end):
                    norm=Fraction(comb(n+j,2*j+1),comb(2*j,j))
                    exact*=(Fraction(3,2)+Fraction(9,2*D*D)*norm)**count
            u,e=product_bound(r,P,levels)
            self.assertLessEqual(exact,u*Fraction(2)**e)
            self.assertLess(u*Fraction(2)**e,exact*(1+Fraction(1,1<<37)))
            self.assertEqual(fits(r,P,levels),exact<4**P)
        self.assertFalse(fits(10,60,levels))
        # Independent exact fractions put the original four-depth transcript
        # above the limit at 180. A different prime-power choice certifies
        # the same 180-site positive control, and 200 works for both.
        self.assertTrue(fits(10,200,levels))
        self.assertTrue(fits(10,180,((2,1),(3,1),(4,1),(5,1),(7,1))))

    def test_the_finite_gold_argument_links_the_collision_certificate(self):
        # The published radix receipts use a shorter stencil at the first
        # improved excess. Its counting argument must be reachable there.
        page=(ROOT/'index.html').read_text()
        section=page.partition('id="stencil-entropy">')[2].partition('</div>')[0]
        self.assertIn('proofs/stencilcount.py',section)
        self.assertIn('href="#stencil-entropy"',page)
        self.assertIn('2909084',section.replace(',',''))


if __name__=='__main__':
    unittest.main()
