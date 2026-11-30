"""Check the short odd-multiple center and the coverage of all four length residues."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from quals_symrays import order
from quals_symtransport_page import fold,math


class ThresholdConcentration(unittest.TestCase):
    def test_circle_bounds_and_degree_budget(self):
        # All numerical inequalities in the two circle regions are rational
        # after squaring. The spare multiple-at-one degree covers each even step.
        from thresholdconcentration import parameters
        for b in (2,3,5,10,20,35):
            L=parameters(b)
            self.assertGreaterEqual((L*L)*3**b,256*4**b)
            self.assertLess(4*9**b,3**(b+1)*4**b)
            for v in (20,30,40):
                T=1<<v
                m=(b*T)//(b+1)
                h=(m-v)//((b+1)*L)
                a=m-h*(b+1)*L
                self.assertGreaterEqual(a,v)
                self.assertGreaterEqual(T-1-h*(b+2)*L,a)
                self.assertLessEqual(h*b*L,T)

    def test_actual_odd_prefix_and_four_centers(self):
        # Take a short odd step pair 1,3 and a single even step. It gives a
        # small degree-qT prefix on which the full repair and exact wrap can
        # be checked without constructing the asymptotic kernel's large lcm.
        from primerates import complete_prefix
        g,bound=complete_prefix(3,4,12,(1,3,1,3,2),4**5)
        self.assertEqual(len(g),48)
        self.assertTrue(all(x%2 for x in g))
        self.assertEqual(g,g[::-1])
        self.assertEqual(order(g),12)
        self.assertLessEqual(max(map(abs,g))**2,bound)
        # A symmetric even-order sequence of length 12 and a true order-one
        # side cover all four residues of the length divided by four.
        q=(1,-1,-1,1,1,-1,-1,1,1,-1,-1,1)
        self.assertEqual(order(q),2)
        T=4
        for n in range(48,96,4):
            d=(n//T)*pow(len(q)//T,-1,4)%4
            L=(n-d*len(q))//2
            self.assertEqual(L%(2*T),0)
            p=(1,)*(L//2)+(-1,)*(L//2)
            w=p+q*d+p[::-1]
            other=p[::-1]+q*d+p
            self.assertEqual(w,w[::-1])
            self.assertEqual(min(order(w),order(other)),2)

    def test_density_theorem_and_the_mersenne_barrier(self):
        body=fold('threshold-oscillation')
        self.assertIn('id="threshold-concentration"',body)
        self.assertIn('proofs/thresholdconcentration.py',body)
        self.assertIn(r'4T',math(body))


if __name__=='__main__':
    unittest.main()
