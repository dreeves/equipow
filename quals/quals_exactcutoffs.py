"""Check the least thresholds for exact reflected orders at small m."""
from math import comb
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


def frozen():
    """bounds(13), tail(13), bounds(14) and tail(14) by today's checker on the data
    of the morning of 2026-12-01, before the bandit's first batch (quals_index's
    BEFORE_BATCH): numbers that never move."""
    import json
    sys.path.insert(0,str(ROOT/'quals'))
    import quals_index as qi
    with qi.frozen_tree(qi.BEFORE_BATCH) as root:
        code=('import json,sys; sys.path.insert(0,"proofs"); from exactcutoffs import bounds,tail; '
              'print(json.dumps([bounds(13),tail(13),bounds(14),tail(14)]))')
        return json.loads(subprocess.run([sys.executable,'-B','-I','-S','-c',code],cwd=root,
                                         capture_output=True,text=True,check=True).stdout)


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
        from pow2rate import chart
        # 2026-12-01 (Opus 5.5; dreeves, of the pins that each batch moves: "if
        # there's a best-of-all-worlds way to make these less wolf-crying, that
        # would be good"): on today's data the bracket's form, open, below it an
        # exclusion of Figure 1 and the public checker printing the same; and
        # witnesses from its upper end to past the tail. Its numbers, which each
        # new sequence moves (2241 to 2705 that day, 2241 to 3057 before it), are
        # pinned on the data of the morning before the batch, run by today's code.
        lo,hi=bounds(13)
        self.assertLess(lo,hi)
        self.assertLess(chart('mstar')['cols'][lo-2][1],13)
        cmd=[sys.executable,'-B','-I','-S',str(ROOT/'proofs/exactcutoffs.py'),'13']
        self.assertEqual(subprocess.check_output(cmd,cwd='/',text=True).splitlines()[-1],
                         f'13 {lo} {hi}')
        self.assertEqual(frozen(),[[2241,3057],3953,[4449,6113],7313])
        for n in range(-(-hi//16)*16,tail(13)+3*16,16):
            w=witness(n,13)
            self.assertEqual(w[::-1],tuple(-x for x in w))
            jet=[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(14)]
            self.assertEqual(jet[:13],[0]*13)
            self.assertNotEqual(jet[13],0)

    def test_order_fourteen_uses_the_exclusion_beyond_the_chart_and_exact_sides(self):
        from exactcutoffs import bounds, tail, witness
        from cubicedge import bounds as edges
        self.assertIn((4448,13),edges())
        # 2026-12-01 (Opus 5.5; dreeves, as at order 13): on today's data the
        # bracket open, below it that exclusion beyond the chart, and witnesses at
        # its upper end and about the tail; its numbers (4449 to 5873 and the tail
        # 6609 that day, 4449 to 6113 and 7313 before it) pinned on the data of the
        # morning before the batch, by today's code (frozen(), at order 13).
        lo,hi=bounds(14)
        self.assertLess(lo,hi)
        self.assertIn((lo-1,13),edges())
        first,past=-(-hi//16)*16,-(-tail(14)//16)*16
        for n in (first,first+16,past-16,past,past+16):
            w=witness(n,14)
            self.assertEqual(w,w[::-1])
            jets=[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(15)]
            self.assertTrue(all(z==0 for z in jets[:14]))
            self.assertNotEqual(jets[14],0)

    def test_page_brackets_at_orders_13_and_14_follow_the_checker(self):
        # Replicata: index.html's list between the exact-cutoffs heading and the
        # reflection heading, one item an order whose cutoff is open, its first
        # number the order; and this checker's bounds, tail and center there.
        # Expectata: an item's numbers of three digits or more are the excluded
        # length, the first admissible length past the last missing one, and at
        # order 14 also the last length the checker builds below the tail and the
        # center past it; nothing else.
        # Resultata before (2026-12-01, Opus 5.5): the page gave 3072, and 6128
        # through 7328, the brackets of before the sequences of that day.
        import re
        from exactcutoffs import bounds, center, tail
        page=(ROOT/'index.html').read_text()
        part,=re.findall(r'id="exact-cutoffs".*?id="cutoff-reflection"',page,re.S)
        items=re.findall(r'<li>(.*?)</li>',re.search(r'<ul>(.*?)</ul>',part,re.S).group(1),re.S)
        said={}
        for item in items:
            numbers=[int(x) for x in re.findall(r'\d+',re.sub(r'<[^>]*>','',item))]
            said[numbers[0]]={x for x in numbers if x>=100}
        up=lambda x,T: -(-x//T)*T
        want={}
        for m in (13,14):
            lo,hi=bounds(m)
            self.assertLess(lo,hi)
            want[m]={lo-1,up(hi,16)}
        want[14]|={up(tail(14),16)-16,center(14)}
        self.assertEqual(said,want)


if __name__=='__main__':
    unittest.main()
