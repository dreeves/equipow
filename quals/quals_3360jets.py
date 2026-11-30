"""The actual cyclic sums and first moments must agree with the displayed first-derivative coset."""
from itertools import product
from math import comb
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
import proof3360jets as jets


class JetQuals(unittest.TestCase):
    def test_zero_class_sums_force_four_nonzero_differences(self):
        # Replicata: set all eight sums to zero and recompute the smallest
        # first differences in each coordinate. The order-23 subset is smaller.
        fold, = re.findall(r'<div class="proof-body" id="class3360">(.*?)</div>',
                           (ROOT/'index.html').read_text(), re.S)
        for m, count in ((21, 8), (22, 4), (23, 2)):
            delta = jets.differences(m, [0]*8)
            self.assertEqual([a%512 for a in delta], [256]*4)
            allowed = [v for v in product((-256,256),repeat=4)
                       if jets.divisible([x-y for x,y in zip(v,delta)], m+16)]
            self.assertEqual(len(allowed), count)
            if m == 23:
                for v in allowed:
                    self.assertTrue(all(x == -y for x,y in zip(v,v[1:])))
        self.assertIn('256', fold)
        self.assertIn('512', fold)
        self.assertIn('proof3360jets.py', fold)

    def test_derivative_of_integer_multiples_by_direct_class_sums(self):
        # Replicata: vary both coefficients of the eighth-root jet on an
        # integral basis of shifts; each polynomial has the required parity
        # after division by (x-1)^m(x+1)^2(x^2+1).
        for m in (21,22,23):
            g = [0]*(m+5)
            for i,j,k in product(range(m+1),range(3),(0,2)):
                g[i+j+k] += (-1)**(m-i)*comb(m,i)*comb(2,j)
            for shift in range(16):
                h = [comb(27-m,i)%2 for i in range(28-m)] + [0]*16
                h[shift] += 2
                f = [0]*(len(g)+len(h)-1)
                for i,a in enumerate(g):
                    for j,b in enumerate(h):
                        f[i+j] += a*b
                sums = [sum(f[r::8]) for r in range(8)]
                moments = [sum(i*f[i] for i in range(r,len(f),8)) for r in range(8)]
                pred = jets.differences(m, sums)
                gap = [moments[r]-moments[r+4]-v for r,v in enumerate(pred)]
                self.assertTrue(jets.divisible(gap, m+16))
                gap[0] += 256
                self.assertFalse(jets.divisible(gap, m+16))


if __name__ == '__main__':
    unittest.main()
