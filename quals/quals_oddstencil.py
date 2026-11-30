"""An odd-width ternary stencil counted from paired positions about a vacant midpoint."""
from fractions import Fraction
from itertools import product
from math import comb, prod
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'proofs'))


class OddStencil(unittest.TestCase):
    def test_order_six_example_on_actual_sites(self):
        from oddstencil import example
        w=example()
        self.assertEqual(len(w),27)
        self.assertEqual(w,w[::-1])
        self.assertEqual((w[0],w[13],w[-1]),(1,0,1))
        self.assertEqual(set(w),{-1,0,1})
        jets=[sum(z*comb(i,j) for i,z in enumerate(w)) for j in range(7)]
        self.assertEqual(jets[:6],[0]*6)
        self.assertNotEqual(jets[6],0)

    def test_one_more_parity_moment_multiplies_next_spacing_by_four(self):
        from oddstencil import paired_weight
        # With a total, the positive-site count in class 0 modulo 3 pins the
        # two residue orbits. A parity count pins the two parity classes.
        seen,without_square={},{}
        for bits in product(range(2),repeat=12):
            sites=[i for i,b in enumerate(bits,1) if b]
            moments=[sum(paired_weight(i,j) for i in sites) for j in (1,2)]
            self.assertEqual(moments[0],sum(i*i for i in sites))
            self.assertEqual(moments[1],sum(i*i*(i*i-1)//12 for i in sites))
            key=len(sites),sum(i%3==0 for i in sites),sum(i%2==0 for i in sites),moments[0]
            with_square=key+(sum((i//2)**2 for i in sites if i%2==0),)
            z=moments[1]%48
            self.assertEqual(seen.setdefault(with_square,z),z)
            without_square.setdefault(key,set()).add(z)
        self.assertTrue(any(len(v)>1 for v in without_square.values()))

    def test_exact_fraction_products_bracket_the_claimed_odd_width(self):
        from oddstencil import bound,WIDTH
        self.assertEqual(WIDTH,12599)
        # Direct binomial coefficients and rational arithmetic are independent
        # of the proof's short-mantissa upper enclosures and norm recurrence.
        primes=(2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61)
        rows=[(p,p,1+int(p in (3,5,7,11,13))) for p in primes]
        rows.extend(((4,2,1),(8,2,1),(9,3,1),(16,2,1),(25,5,1)))
        D=prod((4 if e==2 else p)**t for e,p,t in rows)
        def norm(n,j):
            return Fraction(comb(n+j,2*j+1),comb(2*j,j))
        def factor(variance,spacing):
            return Fraction(3,2)+18*variance/spacing**2
        for W in (6298,6299):
            z=factor(Fraction(W,4),1)
            for e,p,t in rows:
                n=(W+1)//2 if e==2 else (2*W+e)//e
                bins=1 if e==2 else (e-e//p)//2
                z*=prod(factor(norm(n,j)/4,1)**bins for j in range(t))
            z*=factor(norm(2*(W//2)+1,2)/2,1)
            for j in range(1,31):
                z*=factor(norm(2*W+1,2*j)/2,D if j==1 else 4*D)
            u,e=bound(W)
            enclosure=u*Fraction(2)**e
            self.assertLessEqual(z,enclosure)
            self.assertLess(enclosure,z*(1+Fraction(1,1<<37)))
            self.assertEqual(z<4**W,W==6299)
            self.assertEqual(u.bit_length()+e<=2*W,W==6299)


if __name__=='__main__':
    unittest.main()
