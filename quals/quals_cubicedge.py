"""Independently check the cubic minority counts at and near a forced extreme."""
from itertools import product
from math import comb
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class CubicEdge(unittest.TestCase):
    def test_reflected_construction_accepts_independent_atoms(self):
        from cubicedge import reflected, higher_witness
        from first16 import sequences
        atoms={n:tuple(-v for v in min(sequences((n,m)))) for n,m in
               ((2016,15),(1440,16),(7840,15),(8192,15),(960,15))}
        for n in (19712,19744):
            self.assertEqual(reflected(n,atoms),tuple(-s for s in higher_witness(n)))

    def test_every_short_excess_has_the_predicted_subclass_cost(self):
        from cubicedge import edge
        for m,q in ((9,9),(13,9),(14,9),(31,27),(32,27)):
            a=(m+1)//2
            D=3**(a-1)*(1 if m%2 else 2)
            h=q//3
            for e in range(2,2*h,2):
                S=D+e
                # A class of this parity and size occurs at a neighboring
                # even length prime to three. Enumerate its q-class sizes.
                n=3*S-1 if S%2 else 3*S-2
                r=next(j for j in range(3) if len(range(j,n,3))==S)
                sizes=[len(range(j,n,q)) for j in range(r,q,3)]
                cost=sum(next(k for k in range(3) if (s-2*k)%3==0) for s in sizes)
                self.assertEqual(edge(n,m,q),(e,cost))
                self.assertEqual(cost,2*e if e<=h else 3*h-e)
                self.assertGreater(cost,e//2)

    def test_actual_neighbors_and_every_digit_pair(self):
        from cubicedge import bounds, digit_profiles
        self.assertEqual({r for r in bounds() if r[0]<=4448},{(4384,13),(4400,13),(4448,13)})
        self.assertEqual(bounds(),{(4384,13),(4400,13),(4448,13),
                                   (19712,16),(19744,16),(39424,17)})
        for t in range(100):
            x,y=t%3,t//3%3
            self.assertEqual(comb(t,2)%9,(int(x==2)+3*(x+1)*y)%9)
            self.assertEqual(comb(t,3)%3,y)
            self.assertEqual(comb(t,4)%3,x*y%3)
        self.assertFalse(digit_profiles(1466,1458))
        self.assertFalse(digit_profiles(1482,1458))
        self.assertTrue(digit_profiles(1478,1458))

    def test_lower_witnesses_are_literal_reflected_signs(self):
        from exactcutoffs import witness
        for n in (4384,4400,4448):
            w=witness(n,13)
            self.assertEqual(len(w),n)
            self.assertEqual(w[::-1],tuple(-v for v in w))
            jet=[sum(v*i**j for i,v in enumerate(w)) for j in range(14)]
            self.assertEqual(jet[:13],[0]*13)
            self.assertNotEqual(jet[13],0)

    def test_nine_divisibility_and_physical_higher_neighbors(self):
        from cubicedge import edge, higher_witness
        for n,m,e,cost in ((19712,17,10,14),(19744,17,20,19),
                           (39392,18,8,13),(39424,18,20,19)):
            self.assertEqual(edge(n,m,9,9),(e,cost))
            self.assertGreater(cost,e//2)
            u=m-1 if n!=39392 else 16
            w=higher_witness(n)
            self.assertEqual(len(w),n)
            self.assertEqual(w[::-1],tuple((-1)**u*s for s in w))
            j=[sum(s*comb(i,k) for i,s in enumerate(w)) for k in range(u+1)]
            self.assertEqual(j[:u],[0]*u)
            self.assertNotEqual(j[u],0)
        for m in (17,18):
            s=3**((m+1)//2-1)*(1 if m%2 else 2)
            for e in range(2,25,2):
                S=s+e
                n=3*S-(1 if S%2 else 2)
                _,cost=edge(n,m,9,9)
                self.assertEqual(cost>e//2,e%6!=0)

    def test_cubic_power_divisibility_and_exponential_exception_bands(self):
        from cubicedge import edge, content
        for q in (3,9,27,81):
            c=[1]+[0]*(q-1)
            for m in range(121):
                H=content(m,q)
                self.assertTrue(all(z%H==0 for z in c))
                c=[a-b for a,b in zip(c[-1:]+c[:-1],c)]
        # All counts use exact integer division, even for lengths above
        # the host machine's maximum array size.
        m=120
        H=content(m,9)
        D=2*3**59
        for e in (2,4,6,8,3*(H-1)-2,3*(H-1)):
            S=D+e
            actual,cost=edge(3*S-2,m,9,H)
            self.assertEqual(actual,e)
            self.assertEqual(cost>e//2,e%6!=0)


if __name__=='__main__':
    unittest.main()
