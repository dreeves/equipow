"""Verify complete physical sequences from the two directions across a reflection seam."""
from itertools import accumulate
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class SharedSeam(unittest.TestCase):
    def test_sign_sequences_and_strict_length_improvement(self):
        # Replicata: use the same order-six stencil, filler and guard at order seven.
        # Expectata: sharing the four physical residue classes shortens the center,
        # and every reconstructed sequence has exact order seven and the claimed reflection.
        # Resultata before: the old transport gave every virtual source a separate class.
        from sharedseam import example
        old=example((0,0,0,0))
        new=example((8,3,0,0))
        self.assertLess(len(new),len(old))
        self.assertEqual(len(new),62856)
        for w in (old,new):
            self.assertEqual(set(w),{-1,1})
            self.assertEqual(w[::-1],tuple(-z for z in w))
            self.assertEqual(len(w)%16,8)
            q=w
            for _ in range(7):
                self.assertEqual(sum(q),0)
                q=tuple(accumulate(q))[:-1]
            self.assertNotEqual(sum(q),0)

    def test_both_tile_phases_allow_extra_zeros(self):
        from sharedseam import example
        for K in (29,33):
            w=example((8,3,0,0),K)
            self.assertEqual(len(w)%16,8)
            sums=[sum(z*(2*i+1-len(w))**j for i,z in enumerate(w)) for j in (1,3,5,7)]
            self.assertEqual(sums[:3],[0]*3)
            self.assertNotEqual(sums[-1],0)

    def test_incompatible_guard_and_excess_debt_fail(self):
        from sharedseam import example
        for moved,K in (((18,0,0,0),27),((8,3,0,0),28)):
            with self.assertRaises(AssertionError):
                example(moved,K)

    def test_proof_links_both_integer_constructions(self):
        page=(ROOT/'index.html').read_text()
        proof=page.partition('id="shared-seam"')[2].partition('</div>')[0]
        self.assertIn('proofs/sharedseam.py',proof)
        self.assertIn('proofs/oddstencil.py',proof)
        self.assertIn('62856',proof.replace(',',''))


if __name__=='__main__':
    unittest.main()
