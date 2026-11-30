"""Reconstruct the sparse-stencil proof of the uniform symmetric threshold."""
from math import comb
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
from quals_symrays import order
from quals_symtransport_page import fold, math, HUB


class SymmetricThreshold(unittest.TestCase):
    def test_integer_prefix_and_ternary_collision(self):
        # Read every coefficient of G, count subset-moment vectors, then use
        # the collision algorithm itself for small orders. The previous
        # construction bounded a half-moment defect by interpolation.
        from symthreshold import prefix, stencil
        for m in range(2,33):
            g = prefix(m)
            T = 1 << m.bit_length()
            self.assertEqual(len(g),T)
            self.assertTrue(all(z%2 for z in g))
            self.assertEqual(g[::-1],tuple((-1)**m*z for z in g))
            self.assertEqual(order(g),m)
            self.assertLessEqual(sum(map(abs,g)),2**m)
            self.assertLess((m**3+1)**comb(m,2),2**(m**3))
        for d in range(1,5):
            v = stencil(d)
            self.assertEqual(v[0],1)
            self.assertEqual(abs(v[-1]),1)
            self.assertTrue(set(v)<={-1,0,1})
            self.assertGreaterEqual(order(v),d)
            self.assertLessEqual(len(v),(d+1)**3)

    def test_nonreciprocal_stencil_with_holes_and_opposite_flips(self):
        # Prescribe every filler sign independently with direct integer
        # moments of the final sequence. This stencil and its reversal have
        # different supports. The all-positive filler is a failing control.
        from symthreshold import center, prefix, stencil
        for m in (3,4,5):
            v = stencil(m-1)
            # Three disjoint translates leave zero digits and asymmetric gaps.
            v = v+(0,)+v+(0,0,0)+v
            self.assertNotIn(v[::-1],(v,tuple(-z for z in v)))
            w = center(m,v)
            T = len(prefix(m))
            self.assertEqual(len(w)%(2*T),T)
            self.assertEqual(w[::-1],tuple((-1)**m*z for z in w))
            self.assertEqual(set(w),{-1,1})
            self.assertGreaterEqual(order(w),m)
            B,K,H = T//2,len(v),2**(m-1)
            c = tuple(((1 if z>0 else -1)-z)//2 for z in prefix(m)[B:])
            mutated = list(w[len(w)//2:])
            for i in range(B,len(mutated)):
                block,j = divmod(i-B,B)
                tile,b = divmod(block,K)
                digit = v[K-1-b]
                if digit==0:
                    self.assertEqual(mutated[i],(-1)**bin(tile%H).count('1'))
                    mutated[i] = 1
            self.assertTrue(any(mutated[i]!=w[len(w)//2+i] for i in range(len(mutated))))
            wrong = tuple((-1)**m*z for z in mutated[::-1])+tuple(mutated)
            self.assertLess(order(wrong),m)
            if m==5:
                self.assertTrue(min(c)<0<max(c) and max(map(abs,c))>1)

    def test_exact_sequences_in_both_length_classes(self):
        # Each right half is constructed from scratch. Test enough admissible
        # lengths to use both the empty and the odd-quotient center. A bit
        # flip destroys the order. The smallest numerical example in the
        # proof is checked against the integer length formula separately.
        from symthreshold import center, stencil, witness
        centers = {m:center(m,stencil(m-1)) for m in range(2,6)}
        self.assertEqual([len(centers[m]) for m in range(2,6)],[20,68,456,3080])
        bound = 2
        for m in range(2,6):
            T = 1 << m.bit_length()
            bound = 2*bound+len(centers[m])
            start = (bound+T-1)//T*T
            for n in range(start,start+3*T,T):
                w = witness(m,n,centers)
                self.assertEqual((len(w),order(w)),(n,m))
                self.assertEqual(w[::-1],tuple((-1)**m*z for z in w))
                self.assertEqual(order((-w[0],)+w[1:]),0)

    def test_exponents_and_statements_belong_to_the_new_proof(self):
        # Check the displayed upper bound, the matching obstruction, and
        # the sparse-geometry source. Lower bound is on the uniform
        # existence cutoff; its obstructed length is still admissible.
        body = fold('symthreshold')
        formulas = math(body)
        for step in (r'm^82^m',r'K\lem^3',r'K-1-k',r'L_m+2',r'2^m-2^v'):
            self.assertIn(step,formulas)
        for href in ('#symtransport','#exact-wrap',HUB+'proofs/symthreshold.py',
                     'https://arxiv.org/html/1912.03491v1#S4.Thmthm4'):
            self.assertIn(f'href="{href}"',body)
        self.assertIn('— Astra',body)
        for v in range(2,10):
            m = 2**v-1
            n = 2**m-2**v
            self.assertEqual(n%(2**(v+1)),2**v)
            self.assertLess(n,2**m)


if __name__ == '__main__':
    unittest.main()
