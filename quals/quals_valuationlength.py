"""Check parity completion and exact-order signs at a prescribed valuation."""
from math import comb, lcm
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
from quals_symtransport_page import fold, HUB
from symthreshold import stencil, transport


def taylor(signs, order):
    return tuple(sum(c*comb(i,j) for i,c in enumerate(signs)) for j in range(order+1))


class ValuationLength(unittest.TestCase):
    def test_binary_quotient_supplies_every_coefficient(self):
        from valuationlength import prefix
        for steps, v, m in (((6,1,3)*6,6,24), ((2,1,3,5)*4,5,21),
                            ((6,1,9)*5,6,24), ((3,),2,3)):
            g, quotient = prefix(v,m,steps)
            q = lcm(*(d//(d&-d) for d in steps))
            self.assertEqual(len(g),q*(1<<v))
            self.assertTrue(all(z%2 for z in g))
            self.assertTrue(set(quotient)<={0,1})
            self.assertEqual(quotient,quotient[::-1])
            self.assertEqual(sum(quotient)%2,1)
            self.assertEqual(g[::-1],tuple((-1)**m*z for z in g))
            jet=taylor(g,m)
            self.assertEqual(jet[:-1],(0,)*m)
            self.assertNotEqual(jet[-1],0)

    def test_signed_wrap_selects_an_exact_orientation(self):
        from valuationlength import prefix, marked_center
        m,v=3,2
        g,_=prefix(v,m,(3,))
        marker=tuple((-1)**bin(i).count('1') for i in range(1<<m))
        c=transport(m,stencil(m-1),g,(1,-1,-1,1))
        for center in (c,marker+marker,tuple(-s for s in marker+marker)):
            w=marked_center(m,center,marker)
            self.assertEqual(len(w),len(center)+2*len(marker))
            self.assertEqual(w[::-1],tuple(-s for s in w))
            self.assertEqual(taylor(w,m)[:-1],(0,)*m)
            self.assertNotEqual(taylor(w,m)[-1],0)
        w=marked_center(m,c,marker)
        self.assertEqual(len(w)&-len(w),1<<v)
        self.assertEqual(set(w),{-1,1})

    def test_reader_can_reach_the_construction(self):
        body=fold('valuation-length')
        for href in ('#symthreshold','#dyadic-sharp',HUB+'proofs/valuationlength.py'):
            self.assertIn(f'href="{href}"',body)
        self.assertIn('— Astra',body)


if __name__=='__main__':
    unittest.main()
