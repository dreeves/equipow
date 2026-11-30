"""Direct controls for the centered sequences at the catalogue's excess records."""
from itertools import product
from math import prod
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
from quals_symrays import order
from quals_symtransport_page import fold, HUB


class SymmetricFirsts(unittest.TestCase):
    def test_center_or_side_selects_the_exact_order(self):
        # Enumerate all signs independently. Swapping the two sides and
        # changing the sign of the center each need an actual control.
        from symfirsts import wraps
        forced = set()
        for b in range(1,7):
            for q in product((-1,1),repeat=b):
                m = order(q)
                s = (-1)**m
                if q != tuple(s*z for z in q[::-1]):
                    continue
                for a in range(6):
                    for p in product((-1,1),repeat=a):
                        if p and order(p) < m-1:
                            continue
                        sequences = wraps(p,q,m)
                        self.assertTrue(all(w == tuple(s*z for z in reversed(w)) for w in sequences))
                        self.assertTrue(any(order(w) == m for w in sequences))
                        if order(sequences[0]) > m:
                            forced.add(bool(p and order(p)==m-1))
        self.assertEqual(forced,{False,True})

    def test_sparse_and_uniform_six_block_tails(self):
        # Reconstruct every summand of lengths below and above the uniform
        # theorem, with an incongruent length next to each valid input.
        from symfirsts import six_products
        for t in (0,1,2,3,6,9):
            for n in (960,1632,7360):
                target = n**t
                parts = list(six_products(t,target))
                self.assertEqual(sum(c*prod(a**v for a,v in factors) for c,factors in parts),target)
                self.assertTrue(all(c>0 and sum(v for a,v in factors)==t for c,factors in parts))
                self.assertTrue(all(v>=0 and a in (960,1632,7360,7712,7744,7840)
                                    for c,factors in parts for a,v in factors))
                if t:
                    with self.assertRaises(AssertionError):
                        list(six_products(t,target+1))
        with self.assertRaises(AssertionError):
            list(six_products(1,32))

    def test_exact_atoms_and_all_record_certificates(self):
        from symfirsts import firsts, check, certified, check_atom
        missing = {22,37,45,50,61,69,151,424,1201,1694,1837,2256,2972,3783}
        got = certified()
        self.assertEqual(set(firsts())-got,missing)
        self.assertEqual((sum(k<=256 for k in got),len(got),4096-len(missing)),(35,672,4082))
        rows = json.loads((ROOT/'proofs/symfirsts.json').read_text())
        ks,drop,center,sides,tail = next(r for r in rows if 34 in r[0])
        # Removing one compulsory side term, or overstating the order of a
        # center, must invalidate the certificate.
        with self.assertRaises(AssertionError):
            check(34,firsts()[34],drop,center,sides[:-1],tail)
        with self.assertRaises(AssertionError):
            check_atom(848,12)
        with self.assertRaises(AssertionError):
            check(34,firsts()[34]-1,drop,center,sides,tail)

    def test_six_further_firsts_by_the_uniform_order_bound(self):
        from symfirsts import firsts, certified, by_transport
        from sharpdyadic import certified_length
        extra = by_transport()
        self.assertEqual(extra,{1201,1694,1837,2256,2972,3783})
        self.assertTrue(all(2**(k-1)>=certified_length(firsts()[k]-1) for k in extra))
        self.assertGreater(certified_length(firsts()[424]-1),2**423)
        known = certified()|extra
        missing = sorted(set(firsts())-known)
        self.assertEqual(missing,[22,37,45,50,61,69,151,424])
        body = fold('symfirsts')
        for number in (len(known),4096-len(missing)):
            self.assertIn(str(number),body)
        self.assertIn('href="#dyadic-sharp"',body)

    def test_visible_report_matches_certificates(self):
        from symfirsts import firsts, certified
        body = fold('symfirsts')
        missing = sorted(set(firsts())-certified())
        self.assertIn(','.join(map(str,missing)),body.replace(' ',''))
        self.assertIn(str(4096-len(missing)),body)
        self.assertIn(str(len(certified())),body)
        self.assertIn('— Astra',body)
        for where in ('#catalogue-prefix','#exact-wrap',HUB+'proofs/symfirsts.py',HUB+'proofs/symfirsts.json'):
            self.assertIn(f'href="{where}"',body)


if __name__=='__main__':
    unittest.main()
