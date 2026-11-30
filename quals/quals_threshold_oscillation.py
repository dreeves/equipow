"""Check the constructions relating the uniform symmetric threshold to the dyadic rate."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from quals_symrays import order
from quals_symtransport_page import fold, math as formulas, HUB


class ThresholdOscillation(unittest.TestCase):
    def test_prefix_length_parity_order_and_analytic_height(self):
        # Replicata: include both ends of the allowed order interval at each
        # power of two. Expectata: a sequence of odd integers, with the predicted
        # order and coefficient bound; an even exponent in the wrong slot
        # would destroy the coefficient parities.
        from thresholdliminf import prefix_steps
        for v in range(3,7):
            T=1<<v
            for r in range(v,3*T//4+1):
                steps=prefix_steps(v,r)
                self.assertEqual((len(steps),sum(steps)),(r,T-1))
                self.assertTrue(all(d>0 and d&(d-1)==0 for d in steps))
                coeff=[1]
                for d in steps:
                    new=[0]*(len(coeff)+d)
                    for i,x in enumerate(coeff):
                        new[i]+=x
                        new[i+d]-=x
                    coeff=new
                self.assertTrue(all(x%2 for x in coeff))
                self.assertEqual(order(coeff),r)
                h=(r-v)//3
                a=r-3*h
                self.assertLessEqual(max(map(abs,coeff))**2,27**h*4**a)
        # 27-256 y³(1-y)=(4y-3)²(16y²+8y+3) on [0,1].
        for den in range(1,20):
            for n in range(den+1):
                self.assertEqual(27*den**4-256*n**3*(den-n),
                                 (4*n-3*den)**2*(16*n*n+8*n*den+3*den**2))

    def test_transport_accepts_a_different_even_sequence(self):
        # Replicata: use three copies of a short sign sequence as the tile period
        # and force holes in the stencil. Check actual signs and moments.
        from symthreshold import stencil, transport, differences
        from thresholdliminf import prefix_steps
        g=differences(prefix_steps(3,4))
        base=stencil(3)
        st=base+(0,0)+base
        w0=(1,-1,-1,1,-1,1,1,-1)
        self.assertEqual(order(w0),3)
        w=transport(4,st,g,3*w0)
        self.assertEqual(len(w)%16,8)
        self.assertEqual(w,w[::-1])
        self.assertEqual(set(w),{-1,1})
        self.assertGreaterEqual(order(w),4)
        self.assertLess(order(w[:3]+(-w[3],)+w[4:]),4)

    def test_every_binary_residue_and_dyadic_marker(self):
        # Replicata: use non-dyadic lengths, one of each valuation, and an
        # exact sequence of dyadic length as the last summand. Each residue must
        # be achieved once; subtracting a selected length fixes that bit.
        from thresholdliminf import residue_fill, parameters
        coins=(40,48,160,64)
        D=128
        for n in range(sum(coins)+D,sum(coins)+3*D,8):
            chosen,copies=residue_fill(n,3,coins)
            self.assertEqual(sum(chosen)+D*copies,n)
            self.assertGreaterEqual(copies,1)
        for v in range(4,10):
            for m in (2**(v-1),3*2**(v-2)):
                for order_needed in (m-1,m):
                    for j,u in ((1,1),(3,3),(13,15),(180,210)):
                        U=(order_needed//u)*j+order_needed%u
                        for b in range(v,U):
                            t,r,d=parameters(v,b,order_needed,j,u)
                            self.assertGreaterEqual(t*u+r,order_needed)
                            self.assertEqual(v+j*t+d,b)
                            self.assertGreaterEqual(d,0)
                            self.assertLessEqual(r,m)
        with self.assertRaises(AssertionError):
            residue_fill(1000,3,(40,40,160,64))

    def test_limiting_rates_and_exact_constructions_on_page(self):
        body=fold('threshold-oscillation')
        for claim in (r'1/c',r'3T/4',r'3\sqrt3'):
            self.assertIn(claim,formulas(body))
        for href in ('#symthreshold','#pow2-rate',HUB+'proofs/thresholdliminf.py'):
            self.assertIn(f'href="{href}"',body)
        self.assertIn('— Astra',body)


if __name__=='__main__':
    unittest.main()
