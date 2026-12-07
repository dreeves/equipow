"""Direct controls for the centered sequences at the catalogue's excess records."""
from itertools import product
from math import prod
from pathlib import Path
import json
import re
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

    def test_tails_are_filled_by_the_catalogue_construction(self):
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The six-block tail
        # (six_products, of 7360:15) went with that champion; a tail is firstdensity.complete's fill now. Until then this
        # qual rebuilt six_products' summands at t = 0, 1, 2, 3, 6, 9 with an incongruent length beside each. Now:
        # rebuild every summand of a spread of the certificates' tails, with an odd remainder beside each, which no
        # product of the construction has.
        from symfirsts import firsts, factorization, seed_orders
        from firstdensity import complete
        from pow2rate import construction
        con = construction()
        rows = json.loads((ROOT/'proofs/symfirsts.json').read_text())
        tails = [(k,drop,center,sides,tail) for ks,drop,center,sides,tail in rows for k in ks if tail]
        self.assertGreater(len(tails),100)
        for k,drop,center,sides,tail in tails[::len(tails)//12]:
            m = firsts()[k]
            p = m-drop
            n = factorization(center,m)[0]+sum(2*c*factorization(f,p)[0] for c,f in sides)
            left = ((1<<k)-n)//2
            h,b,u = tail
            parts = complete(con,left,p,h,b)
            self.assertEqual(sum(c*prod(f) for c,f in parts),left)
            orders = seed_orders()|{b:u}
            for c,factors in parts:
                self.assertGreater(c,0)
                self.assertTrue(all(f in orders or f&(f-1)==0 for f in factors))
                self.assertGreaterEqual(sum(orders[f] if f in orders else f.bit_length()-1 for f in factors),p)
            self.assertIsNone(complete(con,left+3**h,p,h,b))

    def test_exact_atoms_and_all_record_certificates(self):
        from symfirsts import firsts, check, certified, check_atom, by_transport
        got = certified()
        # 2026-12-01 (Opus 5.5; dreeves, "ok fine", to asserting the real claim
        # strictly and the page's split as the checker computes it): centered
        # certificates and transport together leave exactly the eight firsts
        # through 424, so 4088 exponents. Which first takes which proof is no
        # longer pinned here (until then the firsts the centered certificates miss
        # and the counts (35, 672, 4082); 2400:17 moved 1397, 1672 and 3085 to
        # transport that day, (35, 669, 4079)); test_visible_report_matches_certificates
        # holds the page's split to the checker.
        # 2026-12-02 (Opus 5.5): nine, 843 among them (eight until then): that day's sequences moved excess 141's
        # catalogue first from 2^844, which had a centered certificate, to 2^843, where symtail.py and symcert.py
        # find none and transport does not reach (scratch/grind-20261201/NOTES.md).
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved most firsts, and the certificates were made anew on that catalogue
        # (scratch/recompute-20261206/symfirsts/). The firsts left are read from the page, which lists those the
        # centered certificates miss and, apart, those transport reaches; test_visible_report_matches_certificates
        # and test_further_firsts_by_the_uniform_order_bound hold both lists to the checker, so a certificate lost or a
        # first moved still turns this red. Until then pinned here: [22,37,45,50,61,69,151,424,843]. The control's
        # exponent was the page's example, 34, no longer a first; it is now the least exponent whose certificate has
        # a center with a listed factor and at least two side terms.
        body = fold('symfirsts')
        shown, = [list(map(int,x.split(','))) for x in re.findall(r'<p>([\d,]+)\.</p>',body.replace(' ',''))]
        lists = [[int(k) for k in x.replace('\\allowbreak','').split(',')]
                 for x in re.findall(r'\\\(k=((?:\d|,|\\allowbreak)+)\\\)',body)]
        transported, = [l for l in lists if len(l)>1]
        self.assertEqual(sorted(set(firsts())-got-by_transport()),[k for k in shown if k not in transported])
        rows = json.loads((ROOT/'proofs/symfirsts.json').read_text())
        k = min(k for ks,drop,center,sides,tail in rows for k in ks if len(center)>1 and len(sides)>1)
        ks,drop,center,sides,tail = next(r for r in rows if k in r[0])
        check(k,firsts()[k],drop,center,sides,tail)
        n,u = center[1]
        # Removing one compulsory side term, or overstating the order of a
        # center, must invalidate the certificate.
        with self.assertRaises(AssertionError):
            check(k,firsts()[k],drop,center,sides[:-1],tail)
        with self.assertRaises(AssertionError):
            check_atom(n,u+1)
        with self.assertRaises(AssertionError):
            check(k,firsts()[k]-1,drop,center,sides,tail)

    def test_worked_example_is_a_certificate(self):
        # 2026-12-07 (Opus 5.5): the fold's worked example against the certificate at its exponent, factor by factor
        # (its example at 34 had stopped being a first unnoticed). The example is the paragraph with 2|P|+|Q|=2^k.
        from symfirsts import firsts, check_atom
        from pow2rate import construction
        N,M = construction().champion
        para, = [x for x in fold('symfirsts').split('<p>') if '2|P|+|Q|=2^{' in x]
        f = re.findall(r'\\\((.*?)\\\)',para)
        k = int(re.fullmatch(r'2\|P\|\+\|Q\|=2\^\{(\d+)\}',f[-1]).group(1))
        self.assertEqual(f[0],f'k={k}')
        m = firsts()[k]
        rows = json.loads((ROOT/'proofs/symfirsts.json').read_text())
        ks,drop,center,sides,tail = next(r for r in rows if k in r[0])
        self.assertEqual(tail,[])
        def expand(factors,order):
            offset,*rest = factors
            return sorted([(N,M)]*(order//M+offset)+[tuple(a) for a in rest])
        def read(lengths,orders):
            terms = [list(map(int,t.split('\\cdot'))) for t in lengths.split('+')]
            self.assertEqual(len(terms),len(orders))
            return [sorted(zip(t,map(int,o.split('+')))) for t,o in zip(terms,orders)]
        total,_,stated = f[3].partition('=')
        self.assertEqual(int(stated),m)
        self.assertEqual(read(f[1],[total]),[expand(center,m)])
        self.assertEqual(sorted(read(f[2],f[4:-1])),
                         sorted(expand(fs,m-drop) for c,fs in sides for _ in range(c)))
        for n,u in read(f[1],[total])[0]+[a for t in read(f[2],f[4:-1]) for a in t]:
            check_atom(n,u)
        self.assertEqual(sum(prod(n for n,u in t) for t in read(f[1],[total]))
                         +2*sum(prod(n for n,u in t) for t in read(f[2],f[4:-1])),2**k)

    def test_further_firsts_by_the_uniform_order_bound(self):
        from symfirsts import firsts, certified, by_transport
        from sharpdyadic import certified_length
        extra = by_transport()
        # 2026-12-01 (Opus 5.5; as above): the page lists them as the checker finds
        # them (until then pinned, 1201, 1694, 1837, 2256, 2972, 3783, and 1397, 1672
        # and 3085 since that day).
        lists = [[int(k) for k in s.replace('\\allowbreak','').split(',')]
                 for s in re.findall(r'\\\(k=((?:\d|,|\\allowbreak)+)\\\)', fold('symfirsts'))]
        self.assertIn(sorted(extra),lists)
        self.assertTrue(all(2**(k-1)>=certified_length(firsts()[k]-1) for k in extra))
        known = certified()|extra
        missing = sorted(set(firsts())-known)
        # 2026-12-07 (Opus 5.5; as above): SPEC CHANGE. The largest first left unresolved is not reached by transport
        # either, and the list left is test_exact_atoms_and_all_record_certificates's, read from the page; until then
        # pinned here (424 and [22,37,45,50,61,69,151,424,843]).
        self.assertGreater(certified_length(firsts()[max(missing)]-1),2**(max(missing)-1))
        body = fold('symfirsts')
        for number in (len(known),4096-len(missing)):
            self.assertIn(str(number),body)
        self.assertIn([max(missing)],lists)
        self.assertIn('href="#dyadic-sharp"',body)

    def test_visible_report_matches_certificates(self):
        from symfirsts import firsts, certified
        from pow2rate import chart
        body = fold('symfirsts')
        missing = sorted(set(firsts())-certified())
        self.assertIn(','.join(map(str,missing)),body.replace(' ',''))
        self.assertIn(str(4096-len(missing)),body)
        self.assertIn(str(len(certified())),body)
        # 2026-12-01 (Opus 5.5): the split inside Figure 2 and past it, as computed
        # (35 of 42 and 634 of 644 that day).
        kmax = len(chart('pow2')['cols'])
        inside = [k for k in firsts() if k<=kmax]
        done = [k for k in inside if k in certified()]
        for number in (len(done),len(inside),len(certified())-len(done),len(firsts())-len(inside)):
            self.assertIn(str(number),body)
        self.assertIn('— Astra',body)
        for where in ('#catalogue-prefix','#exact-wrap',HUB+'proofs/symfirsts.py',HUB+'proofs/symfirsts.json'):
            self.assertIn(f'href="{where}"',body)


if __name__=='__main__':
    unittest.main()
