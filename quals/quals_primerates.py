"""Independent integer checks of the Vandermonde and reflection constructions."""
from itertools import permutations
from math import comb, gcd, prod
from pathlib import Path
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from quals_symtransport_page import math,HUB
from symcenters import coefficients


class PrimeRates(unittest.TestCase):
    def test_determinant_identity_and_fifth_root_norm(self):
        # Expand a determinant by permutations at an ordinary integer. At
        # a fifth root check its absolute square by reducing in Z[x]/Phi_5.
        from primerates import kernel
        for p in (3,5,7):
            g=kernel(p)
            z=2
            f=sum(c*z**j for j,c in enumerate(g))
            v=sum((-1)**sum(a>b for i,a in enumerate(s) for b in s[i+1:])*
                  z**sum(i*j for i,j in enumerate(s)) for s in permutations(range(p)))
            shift=sum(i*(p-1-i) for i in range(p))
            self.assertEqual(abs(v),z**shift*abs(f))
            folded=[sum(g[j::p]) for j in range(p)]
            square=[sum(folded[i]*folded[(i-j)%p] for i in range(p)) for j in range(p)]
            self.assertEqual(square[1:],[square[1]]*(p-1))
            self.assertEqual(square[0]-square[1],p**p)
            m=comb(p,2)
            self.assertEqual(coefficients(g,m)[:m],[0]*m)
            self.assertNotEqual(coefficients(g,m)[m],0)

    def test_integer_prefix_parity_height_and_exact_order(self):
        from primerates import odd_period, prefix, cyclotomic
        self.assertEqual([odd_period(p) for p in (3,5,7,11)],[1,3,15,315])
        for p,v,r in ((3,4,11),(5,3,4),(5,5,15),(5,6,27),(7,7,30)):
            g,bound=prefix(p,v,r)
            self.assertEqual(len(g),odd_period(p)*2**v)
            self.assertTrue(all(n%2 for n in g))
            self.assertEqual(g[::-1],tuple((-1)**r*n for n in g))
            self.assertLessEqual(max(abs(n) for n in g)**2,bound)
            jet=coefficients(g,r)
            self.assertEqual(jet[:r],[0]*r)
            self.assertNotEqual(jet[r],0)
        self.assertEqual(cyclotomic(15),(1,-1,0,1,-1,1,0,-1,1))
        self.assertEqual(cyclotomic(9),(1,0,0,1,0,0,1))
        # Period 3·8 cannot accommodate two copies of the degree-20 kernel.
        with self.assertRaises(AssertionError):
            prefix(5,3,25)

    def test_complete_five_free_sign_sequence_and_radix(self):
        from primerates import prefix
        from sharpdyadic import digits
        from symthreshold import stencil,transport
        m,v,T=4,3,24
        g,_=prefix(5,v,m)
        tm=tuple((-1)**bin(i).count('1') for i in range(8))
        # A filler of length 40 is coprime to 3 and divisible by 2 and 5.
        w=transport(m,stencil(m-1),g,5*tm)
        self.assertEqual(len(w)%120,T)
        self.assertEqual(w[::-1],w)
        self.assertEqual(coefficients(w,m-1),[0]*m)
        self.assertEqual(gcd(len(w)//T,10),1)
        for d in range(10):
            target=d*len(w)+30*T
            self.assertEqual(digits(target,T,10,[len(w)]),([d],3))
        # The odd period matters for a fixed multiplier with only one 3.
        self.assertEqual((3*2**100)%T,0)
        self.assertNotEqual(2**100%T,0)

    def test_general_and_ray_claims_share_the_source(self):
        page=(ROOT/'index.html').read_text()
        body,=[b for b in re.findall(r'<details class="ai">.*?</details>',page,re.S)
               if 'id="prime-rates"' in b]
        for value in (r'\frac{p-1}{\log_2p}',r'4/\log_25',r'6/\log_27'):
            self.assertIn(value,math(body))
        for link in ('#symthreshold','#dyadic-sharp',HUB+'proofs/primerates.py',
                     'https://maths.nuigalway.ie/~padraig/Docs/HadamardTranslation.pdf'):
            self.assertIn(f'href="{link}"',body)
        self.assertIn('— Astra',body)


if __name__=='__main__':
    unittest.main()
