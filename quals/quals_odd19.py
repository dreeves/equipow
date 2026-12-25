"""Recompute the reflection obstruction and the separate archived 480:13 branch.

Before this addition neither a reproducible odd obstruction nor the conditional
branch certificate was available from the page. No qual depends on prose.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class Reflection(unittest.TestCase):
    def test_odd(self):
        import odd19
        rows, counts = odd19.raw()
        self.assertEqual(counts, [2**16 * 3**3, 284154, 14954, 794, 38, 4, 0])
        self.assertEqual(len(rows), 4)
        self.assertEqual({z[17] for z in rows}, {-2, 2})
        for z in rows:
            self.assertEqual(sum(z), 0)
            self.assertTrue(all(sum(x*i**d for i,x in enumerate(z))%19 == 0 for d in range(1,5)))
            self.assertNotEqual(sum(x*i**5 for i,x in enumerate(z))%19, 0)
            self.assertNotEqual(z[1], z[14])
        self.assertEqual(set(rows), set(odd19.orbit()))

    def test_forty_seven(self):
        import odd47
        rows = odd47.check()
        a = {0,3,4,5,7,8,9,11,14,17,18,21,24,26,27}
        b = {29-i for i in a}
        sites = set(range(30))
        self.assertEqual(rows, sorted(tuple(sorted(s)) for s in (a,b,sites-a,sites-b)))
        for row in rows:
            z = [2*(i in row)-1 for i in range(30)]
            self.assertEqual(sum(z), 0)
            self.assertTrue(all(sum(x*i**d for i,x in enumerate(z))%47==0 for d in range(1,7)))
            self.assertNotEqual(sum(x*i**7 for i,x in enumerate(z))%47, 0)
            self.assertTrue(any(x==y for x,y in zip(z,z[::-1])))
            self.assertTrue(any(x!=y for x,y in zip(z,z[::-1])))

    def test_example(self):
        import pin480
        a,b,e,proof = pin480.example()
        self.assertEqual((len(a),len(a[0]),proof[1]), (103,480,342))
        self.assertEqual(pin480.check(a,b,e,proof),
                         (386,287569301074346674,287681251277902600))
        for j in (0,2,3):
            bad = proof.copy()
            bad[j] = [0]*len(a)
            with self.assertRaises(AssertionError):
                pin480.check(a,b,e,bad)
        with self.assertRaises(AssertionError):
            pin480.check(a,b,e,[proof[0],proof[1],proof[3],proof[2]])

    def test_sign_bounds(self):
        import pin480
        # x+4y=3 forces y=1, x=-1 works. Equality in either bound is allowed.
        self.assertEqual(pin480.forced([[1,4]], [3], [0], [1]), {1:1})
        self.assertEqual(pin480.forced([[1,4]], [3], [6], [1]), {})
        self.assertEqual([pin480.gap([[1,4]], [3], [e], [-1], {0:1,1:1})
                          for e in (1,2,3)], [1,0,-1])
        with self.assertRaises(AssertionError):
            pin480.check([[1,4]], [3], [0], [[1],0,[1],[-1]])

    def test_repeated(self):
        import pin480
        a,b,e,proof = pin480.later()
        self.assertEqual(len(a),143)
        counts,margin = pin480.propagate(a,b,e,proof)
        self.assertEqual(counts,[274,26,2,14,17])
        self.assertEqual(margin,1436451755358)
        for i in range(len(proof)):
            bad = proof.copy()
            bad[i] = [0]*len(a)
            with self.assertRaises(AssertionError):
                pin480.propagate(a,b,e,bad)
        from quals_symtransport_page import fold, math
        tex = math(fold('pin480'))
        self.assertIn('+'.join(map(str,counts))+'='+str(sum(counts)),tex)
        self.assertIn(str(margin),tex)
        self.assertIn(r'\sum_{j\inF}',tex)
        self.assertIn(r'\sum_{j\notinF}',tex)

    def test_links_and_fold(self):
        from quals_symtransport_page import fold, HUB
        page=(ROOT/'index.html').read_text()
        body=fold('reflection-failure')
        self.assertEqual(body,fold('pin480'))
        self.assertIn('class="attrib"',body)
        for link in ('reflection-failure','pin480'):
            self.assertIn(f'href="#{link}"',page.split('id="symmetry-title"')[0])
            self.assertEqual(page.count(f'id="{link}"'),1)
        for path in ['odd19.py','odd47.py','reflection/odd.md','reflection/lift.md','pin480.py','pin480.json','pin480-84.json']:
            self.assertTrue((ROOT/'proofs'/path).is_file(),path)
            self.assertIn('href="'+HUB+'proofs/'+path+'"',body)
        for doc in ['50df3b76-709b-4fe2-aec9-4fb5de3b0372','ce42b40a-e657-4cda-a311-08076bc832f4']:
            self.assertIn('https://projectdiderot.com/papers/'+doc,body)
        self.assertNotIn('scratch/',body)

    def test_displayed_arithmetic(self):
        from quals_symtransport_page import fold, math
        import odd19,pin480
        tex=math(fold('reflection-failure'))
        self.assertIn('18s+5',tex)
        self.assertIn('28s+4',tex)
        self.assertIn('46s+7',tex)
        self.assertIn(str(3**2 * 5 * 7 * 11 * 13 * 17),tex)
        self.assertIn(','.join(map(str,odd19.orbit()[0])),tex)
        a,b,e,proof=pin480.example()
        for n in (proof[1],*pin480.check(a,b,e,proof)):
            self.assertIn(str(n),tex)


if __name__ == '__main__':
    unittest.main()
