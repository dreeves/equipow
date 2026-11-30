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
        previous=4438881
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
