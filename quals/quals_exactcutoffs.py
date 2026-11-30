"""Check the least thresholds for exact reflected orders at small m."""
from math import comb
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class ExactCutoffs(unittest.TestCase):
    def test_all_cutoffs_and_last_exclusions(self):
        from exactcutoffs import cutoffs
        from pow2rate import chart
        expected=[1,1,5,9,25,57,185,177,305,513,785,1473]
        self.assertEqual(list(cutoffs().values()),expected)
        for m,E in enumerate(expected,1):
            if E>1:
                self.assertEqual((E-1)%(1<<m.bit_length()),0)
                self.assertLess(chart('mstar')['cols'][E-2][1],m)

    def test_exact_sign_sequences_on_both_sides_of_the_tail_boundary(self):
        from exactcutoffs import witness, cutoffs, tail
        for m,E in cutoffs().items():
            T=1<<m.bit_length()
            B=tail(m)
            # Direct power sums include the first nonzero one. Verify also
            # both parities of the quotient beyond the finite table.
            lengths={((E+T-1)//T)*T,((B+T-1)//T)*T,((B+T-1)//T+1)*T}
            for n in lengths:
                w=witness(n,m)
                self.assertEqual((len(w),w[::-1]),(n,tuple((-1)**m*x for x in w)))
                self.assertEqual(set(w),{-1,1})
                jet=[sum(x*i**j for i,x in enumerate(w)) for j in range(m+1)]
                self.assertEqual(jet[:m],[0]*m)
                self.assertNotEqual(jet[m],0)

    def test_exact_orders_where_the_chart_sequence_has_higher_order(self):
        from exactcutoffs import witness
        for n,m in ((240,8),(432,9),(528,9),(864,10)):
            w=witness(n,m)
            self.assertEqual(w[::-1],tuple((-1)**m*x for x in w))
            jet=[sum(x*comb(i,j) for i,x in enumerate(w)) for j in range(m+1)]
            self.assertEqual(jet[:m],[0]*m)
            self.assertNotEqual(jet[m],0)

    def test_isolated_public_checker(self):
        cmd=[sys.executable,'-B','-I','-S',str(ROOT/'proofs/exactcutoffs.py')]
        rows=subprocess.check_output(cmd,cwd='/',text=True).splitlines()
        self.assertEqual([tuple(map(int,l.split())) for l in rows[1:]],
                         [(m,E) for m,E in enumerate([1,1,5,9,25,57,185,177,305,513,785,1473],1)])

    def test_open_order_thirteen_is_bracketed_by_an_exclusion_and_a_tail(self):
        from exactcutoffs import bounds, tail, witness
        self.assertEqual(bounds(13),(2241,3057))
        self.assertEqual(tail(13),3953)
        cmd=[sys.executable,'-B','-I','-S',str(ROOT/'proofs/exactcutoffs.py'),'13']
        self.assertEqual(subprocess.check_output(cmd,cwd='/',text=True).splitlines()[-1],
                         '13 2241 3057')
        for n in range(3072,4001,16):
            w=witness(n,13)
            self.assertEqual(w[::-1],tuple(-x for x in w))
            jet=[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(14)]
            self.assertEqual(jet[:13],[0]*13)
            self.assertNotEqual(jet[13],0)

    def test_order_fourteen_uses_the_exclusion_beyond_the_chart_and_exact_sides(self):
        from exactcutoffs import bounds, tail, witness
        from cubicedge import bounds as edges
        self.assertIn((4448,13),edges())
        self.assertEqual(bounds(14),(4449,6113))
        self.assertEqual(tail(14),7313)
        for n in (6128,6144,7312,7328,7344):
            w=witness(n,14)
            self.assertEqual(w,w[::-1])
            jets=[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(15)]
            self.assertTrue(all(z==0 for z in jets[:14]))
            self.assertNotEqual(jets[14],0)


if __name__=='__main__':
    unittest.main()
