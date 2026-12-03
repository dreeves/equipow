"""Finite certificates and counting consequences of the uniform exact-order threshold."""
import json
import re
import sys
import unittest
from fractions import Fraction
from math import ceil, comb, prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))
PAGE = (ROOT / 'index.html').read_text()
DATA = json.loads(re.search(r'\{.*\}', (ROOT/'pagedata/mstar.js').read_text(), re.S)[0])


def fold(anchor):
    folds = re.findall(r'<details class="ai"[^>]*>.*?</details>', PAGE, re.S)
    matching = [f for f in folds if f'id="{anchor}"' in f]
    assert len(matching) == 1, (anchor, len(matching))
    return matching[0]


class ThresholdCorollaries(unittest.TestCase):
    def test_uniform_cutoff_is_defined_at_first_use_and_reachable_from_both_results(self):
        # Replicata: open the proof on its own, or follow either changelog fragment.
        # Expectata: the first cutoff symbol is defined there and each result links to it.
        # Resultata before: the first symbol was E_{13}; its definition was in another fold.
        section = re.sub(r'<!--.*?-->', '', fold('three-bound'), flags=re.S)
        body = section.partition('id="three-bound"')[2]
        definition = re.search(r'<dfn\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</dfn>', body, re.S)
        self.assertIsNotNone(definition, 'no local definition of E_m')
        self.assertIn('E_m', definition[2])
        self.assertNotRegex(body[:definition.start()], r'\bE_(?:m|\d|\{)')
        for target in ('exact-cutoffs', 'uniform-base'):
            with self.subTest(target=target):
                entry = body.partition(f'id="{target}"')[2]
                subsection = re.split(r'<h[1-6]\b', entry, maxsplit=1)[0]
                self.assertIn(f'href="#{definition[1]}"', subsection)

    def test_displayed_small_order_cutoffs_match_the_exact_witness_checker(self):
        # 2026-11-30: dreeves approved one lookup in Table 6. Expand its order
        # ranges and match its E_m values to the checker, as for the former proof table.
        from exactcutoffs import cutoffs
        from quals_symmetry import account, from_table
        exact = cutoffs()
        rows = [(m, int(re.sub(r'\\[()]|\{,\}|,|\s+', '', e)))
                for a, z, _, e in from_table(account(PAGE))[:-1]
                for m in range(a, z + 1) if m in exact]
        self.assertCountEqual(rows, exact.items())

    def test_displayed_length_divisors_cover_each_order(self):
        # Replicata: match the order ranges with the sequence of T values in the proof.
        # Expectata: every order has the least power of two greater than itself.
        # Resultata before: the old table gave no divisor for orders 13 through 31.
        section = fold('exact-cutoffs').split('id="exact-cutoffs"', 1)[1].split('<h4', 1)[0]
        numbered = r'T\s*=\s*([\d\s,]+)'
        paragraphs = [p for p in re.findall(r'<p\b[^>]*>(.*?)</p>', section, re.S)
                      if re.search(numbered, p)]
        self.assertEqual(len(paragraphs), 1, 'no unique list of divisors at the exact cutoffs')
        paragraph = re.sub(r'<[^>]+>', '', paragraphs[0])
        values = re.search(numbered, paragraph)
        divisors = map(int, values[1].split(','))
        ranges = re.findall(r'(\d+)(?:\s*[-–]\s*(\d+))?', paragraph[:values.start()])
        displayed = [(m, t) for (a, z), t in zip(ranges, divisors, strict=True)
                     for m in range(int(a), int(z or a) + 1)]
        self.assertEqual(displayed, [(m, 1 << m.bit_length()) for m in range(1, 32)])

    def test_displayed_center_cutoffs_use_the_shortest_verified_constructions(self):
        # Replicata: pair each displayed order with its sufficient cutoff.
        # Expectata: the pairs use the shorter constructions at orders 30 and 31.
        # Resultata before: the numbered list still gave both superseded cutoffs.
        from centerlifts import shorter
        from symthreshold_finite import center_cutoffs
        from quals_symmetry import account, from_table
        lengths = {m: n for m, (n, _) in shorter().items()}
        # 2026-11-30: dreeves approved moving the same twelve values to Table 6.
        rows = [(m, n) for a, z, n, _ in from_table(account(PAGE))[:-1]
                for m in range(a, z + 1) if m in lengths]
        self.assertCountEqual(rows, center_cutoffs(lengths).items())

    def test_worked_order_20_example_starts_at_the_published_order_19_cutoff(self):
        # Replicata: compare the starting value and the result in the worked
        # example with the same two rows of Table 6.
        # Expectata: both agree after a shorter center improves the bound.
        # Resultata before: the example gave 4,438,881 and calculated with 4,420,961.
        from quals_symcenters import table_cells
        table = {m: int(n.replace(',', '')) for m, n, _ in table_cells(PAGE)
                 if m in ('19', '20')}
        example = fold('three-bound').split('id="cutoff-reflection"', 1)[1]
        example = re.sub(r'<[^>]*>|\{,\}|,|\\\(|\\\)', '', example)
        for m in ('19', '20'):
            [value] = re.findall(rf'U_\{{{m}\}}=\s*(\d+)', example)
            self.assertEqual(int(value), table[m])

    def test_order_32_doubling_uses_order_31_from_the_table(self):
        # Replicata: at the first order grouped into the uniform row the
        # length divisor doubles, so the exact sides need no center.
        # Expectata: the individual bound given with the uniform row comes
        # from the current order-31 cutoff and beats the uniform formula.
        # Resultata before: this directly available stronger bound was absent.
        from quals_symcenters import table_cells
        [b] = [int(n.replace(',', '')) for m, n, _ in table_cells(PAGE) if m == '31']
        proof = fold('three-bound').split('id="uniform-base"', 1)[1].split('<h4', 1)[0]
        ungrouped = re.sub(r'<[^>]*>|\{,\}|,|\\\(|\\\)', '', proof)
        [value] = re.findall(r'E_\{32\}\\le[^=]*=\s*(\d+)', ungrouped)
        self.assertEqual(int(value), 2*(b-1)+1)
        self.assertLess(int(value) * 10**32, 27**32)

    def test_three_to_the_order_covers_every_admissible_length(self):
        # Replicata: start with the twelve physical centers, then recompute
        # the reflection recurrence through the analytic handoff at 89.
        # Expectata: every finite row fits 3^m. Each precursor and each
        # cutoff in the page's examples agrees with the arithmetic proof.
        # Resultata before: the all-orders finite certificate guaranteed 4^m.
        from centerlifts import receipts
        from symthreshold_finite import three_bounds, center_cutoffs
        centers={m:n for m,(n,_) in receipts().items()}
        bounds=list(three_bounds(centers))
        self.assertEqual(len(bounds),88)
        self.assertTrue(all(b<=3**m for m,b in enumerate(bounds,1)))
        self.assertLessEqual(89**8*2**89,3**89)
        self.assertLess(2*90**8,3*89**8)
        cutoffs=center_cutoffs(centers)
        # 2026-12-02 (Opus 5.5): order 19's threshold read from the center calculation (4438881 written until then).
        from symcenters import cutoffs as order16to19
        previous=order16to19()[19]
        for m,n in sorted(centers.items()):
            self.assertEqual(n%64,32)
            self.assertEqual(cutoffs[m],n+2*(previous-1)+1)
            previous=cutoffs[m]
        proof=fold('three-bound')
        self.assertTrue(all(str(v) in proof.replace(',','').replace('<wbr>','')
                            for v in (centers[20],cutoffs[20],centers[31],cutoffs[31])))
        self.assertIn('proofs/centerlifts.py',proof)

    def test_small_centers_are_actual_sign_sequences(self):
        # Replicata: decode every nonempty center used to start the recurrence.
        # Expectata: the cited half determines a sign sequence of the required reflection and order.
        # Resultata before: the new absolute constant had no finite certificate.
        from symthreshold_finite import CENTERS
        from symcenters import coefficients
        codes = {n: h for n, h, _ in DATA['examples']}
        page = {(int(n),int(m)):h for n,m,h in re.findall(r'<code id="(\d+):(\d+)">([A-F0-9]+)</code>', PAGE)}
        # BGPW Table 5 (arXiv v1); the chart uses a different length-240 sequence of order 10.
        page[240,9] = '9666995C93C3AA5935E81CB7C2938D'
        for m,n in enumerate(CENTERS,2):
            if n == 0:
                self.assertEqual(m&(m-1),0)
                continue
            T = 1<<m.bit_length()
            self.assertEqual(n%(2*T),T)
            h = (ROOT/f'pagedata/{n}.hex').read_text().strip() if n>4096 else page.get((n,m),codes[n])
            half = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
            signs = half+[(-1)**m*s for s in reversed(half)]
            self.assertEqual(len(signs),n)
            jet = coefficients(signs,m)
            self.assertEqual(jet[:m],[0]*m)
            self.assertNotEqual(jet[m],0)

    def test_exact_finite_certificate_and_analytic_handoff(self):
        # Calculate G's coefficients by binomial convolution, independently of the product checker.
        from symthreshold_finite import bounds, CENTERS
        b = 2
        expected = [b]
        for n in CENTERS:
            b=2*b+n
            expected.append(b)
        for m in range(20,44):
            T = 1<<m.bit_length()
            q = T-1-m
            g = [sum((-1)**(i-j)*comb(q,j)*comb(m-q,i-2*j)
                     for j in range(q+1) if 0<=i-2*j<=m-q) for i in range(T)]
            K = 5*m*m
            self.assertLess(prod(1+comb(K,j) for j in range(1,m)),2**K)
            H = 1<<(m-1)
            R = (max(map(abs,g))-1)//2
            A = H*ceil(Fraction((K-1)*R,H))
            expected.append(2*expected[-1]+T*(1+K*A))
        self.assertEqual(list(bounds()),expected)
        self.assertEqual(expected[18:20], [19046368,1006671052768])
        self.assertTrue(all(x<=4**m for m,x in enumerate(expected,1)))
        self.assertTrue(43**8>2**43 and 44**8<=2**44 and 45**8<2*44**8)

    def test_signed_expositions_link_the_proof_and_quantitative_inputs(self):
        for anchor in ('symthreshold-finite','order-distribution'):
            section = fold(anchor)
            self.assertIn('href="#symthreshold"',section)
            self.assertRegex(section, r'<blockquote class="claude">\s*<div[^>]*>\s*<p>“')
            self.assertRegex(section,r'”</p>\s*</div>\s*<p class="attrib">— Astra</p>\s*</blockquote>')
        finite = fold('symthreshold-finite')
        self.assertIn('/proofs/symthreshold_finite.py"',finite)
        self.assertIn('href="#symcenters"',finite)
        self.assertIn('href="#sym15"',finite)
        self.assertIn('href="#symmetry-title"',fold('order-distribution'))

    def test_chart_interval_and_dyadic_oscillation(self):
        # Replicata: average every Figure 1 column, and bracket the normalized
        # exceptional-length count at three interior phases by exact dyadic counts.
        section = fold('order-distribution')
        cols = DATA['cols']
        sums = [sum(row[k] for row in cols) for k in (0,1)]
        for total in sums:
            self.assertIn(rf'\frac{{{total}}}{{{len(cols)}}}',section)
        self.assertLess(sums[0],sums[1])
        for theta in (Fraction(5,4),Fraction(3,2),Fraction(7,4)):
            w = 1 << 12
            k = int(theta*w)
            X = 1<<k
            # All multiples of 2w are obstructed; smaller classes saturate after (w-1)^8 2^(w-1).
            self.assertLess(X,1<<(2*w-1))
            lost = (w-1)**8 * (1<<(w-1))
            lo = Fraction((X//(2*w))*k, X)
            hi = lo + Fraction(lost*k, X)
            self.assertEqual(lo,theta/2)
            self.assertLess(hi-lo,Fraction(1,10**100))


if __name__ == '__main__':
    unittest.main()
