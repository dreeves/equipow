"""Reconstruct ordinary signs after partitioning a half-prefix defect across its reflection."""
from math import comb
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'proofs'))
from symthreshold import prefix,center


def thue(m):
    return tuple((-1)**bin(i).count('1') for i in range(1<<m))


class ReflectedSources(unittest.TestCase):
    def test_mixed_strides_complete_both_mod_two_multiplicities(self):
        from symseam import stride_coefficients
        from symthreshold import transport
        for v,counts in ((3,((1,2),(2,1),(3,1))), (4,((3,3),(6,1))),
                         (5,((1,3),(2,5),(4,1),(12,2)))):
            r=sum(c for d,c in counts)
            g=stride_coefficients(v,r,counts)
            self.assertEqual(len(g),3<<v)
            self.assertTrue(all(x%2 for x in g))
            self.assertEqual(g[::-1],tuple((-1)**r*x for x in g))
            self.assertEqual(tuple(sum(g[i::3]) for i in range(3)),(0,0,0))
            self.assertTrue(all(sum(z*comb(i,h) for i,z in enumerate(g))==0 for h in range(r)))
            self.assertNotEqual(sum(z*comb(i,r) for i,z in enumerate(g)),0)
        v,r,counts=3,4,((1,2),(2,1),(3,1))
        w=transport(r,thue(r-1),stride_coefficients(v,r,counts),thue(r-1))
        self.assertEqual(set(w),{-1,1})
        self.assertEqual(w,w[::-1])
        self.assertTrue(all(sum(z*comb(i,h) for i,z in enumerate(w))==0 for h in range(r)))
        for v,r,counts in ((2,2,((4,2),)),(3,1,((5,1),)),(3,2,((1,3),))):
            with self.assertRaises(AssertionError):
                stride_coefficients(v,r,counts)

    def test_odd_prefix_divisible_by_three_zeroes_all_three_cubic_sums(self):
        from symseam import odd_coefficients
        for j in (3,9,15,21):
            g=odd_coefficients(5,19,j,4)
            self.assertEqual(len(g),32*j)
            self.assertTrue(all(z%2 for z in g))
            self.assertEqual(g[::-1],tuple(-z for z in g))
            self.assertEqual(tuple(sum(g[i::3]) for i in range(3)),(0,0,0))
            self.assertTrue(all(sum(z*comb(i,h) for i,z in enumerate(g))==0 for h in range(19)))
            self.assertNotEqual(sum(z*comb(i,19) for i,z in enumerate(g)),0)

    def test_odd_prefix_has_the_claimed_length_parity_order_and_cubic_norm(self):
        from symseam import odd_coefficients
        for v,r,j,t in ((3,4,5,1),(4,9,7,2),(5,19,11,4),(6,26,13,3),(4,9,5,0)):
            g=odd_coefficients(v,r,j,t)
            self.assertEqual(len(g),j<<v)
            self.assertTrue(all(z%2 for z in g))
            self.assertEqual(g[::-1],tuple((-1)**r*z for z in g))
            self.assertTrue(all(sum(z*comb(i,h) for i,z in enumerate(g))==0 for h in range(r)))
            self.assertNotEqual(sum(z*comb(i,r) for i,z in enumerate(g)),0)
            a,b,c=(sum(g[k::3]) for k in range(3))
            self.assertEqual((a-c)**2-(a-c)*(b-c)+(b-c)**2,3**r)
            with self.assertRaises(AssertionError):
                odd_coefficients(v,r,j,1+r//3)

    def test_both_reflection_types_and_every_padding(self):
        from symthreshold import transport
        from symseam import length,load
        # A shifted, nonreciprocal stencil with holes exercises both kinds of
        # tile entries, and all leading offsets are used as virtual positions.
        for m in (4,5,6):
            g=prefix(m);b=len(g)//2
            h=thue(m-1)
            v=h+(0,0)+h+(0,)+h
            for pad in range(b+1):
                w=transport(m,v,g,h,block_padding=pad,reflected=pad)
                self.assertEqual(w[::-1],tuple((-1)**m*z for z in w))
                self.assertEqual(set(w),{-1,1})
                self.assertTrue(all(sum(z*comb(i,j) for i,z in enumerate(w))==0 for j in range(m)))
                peaks=[(abs(z)-1)//2 for z in g[b:]]
                R=max([0]+[(k+1)//2 for k in peaks[:pad]]+peaks[pad:])
                self.assertEqual(load(g,pad),R)
                P,H=len(v),len(h)
                groups=(max(1,(P-1)*R)+H-1)//H
                self.assertEqual(length(g,pad,P,H,groups),len(w))
                self.assertEqual(len(w),len(g)+2*(b+pad)*P*H*groups)
                with self.assertRaises(AssertionError):
                    length(g,pad,P,H,groups-1)
            self.assertEqual(transport(m,v,g,h,block_padding=0,reflected=0),center(m,v))

    def test_known_split_strictly_shortens_a_physical_center(self):
        from symthreshold import transport
        from symseam import length
        m=7;g=prefix(m);v=h=thue(m-1);pad=1
        positive=center(m,v)
        split=transport(m,v,g,h,block_padding=pad,reflected=pad)
        self.assertLess(len(split),len(positive))
        self.assertEqual(len(split),length(g,pad,len(v),len(h),10))
        self.assertTrue(all(sum(z*comb(i,j) for i,z in enumerate(split))==0 for j in range(m)))
        changed=(-split[0],)+split[1:]
        self.assertNotEqual(sum(changed),0)


if __name__=='__main__':
    unittest.main()
