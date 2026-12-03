"""The short symmetric centers for orders 17, 18 and 19 in Table 6."""
import html
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))
# The direct order-16 centers included in the earlier December 2 calculation.
DECEMBER_2_CENTERS = (3168, 3552, 3744, 3936)


def table_cells(text):
    """The three displayed cells of each Table 6 body row, in source TeX."""
    [table] = re.findall(r'<caption\b[^>]*\bid="symmetry-table"[^>]*>.*?</table>', text, re.S)
    [body] = re.findall(r'<tbody\b[^>]*>(.*?)</tbody>', table, re.S)
    rows = [[html.unescape(re.sub(r'<[^>]+>', '', cell)).strip()
             for cell in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', row, re.S)]
            for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', body, re.S)]
    assert rows and all(len(row) == 3 for row in rows), rows
    return rows


class SymmetricCenterQuals(unittest.TestCase):
    def test_order_17_uses_its_shortest_published_odd_center(self):
        # Replicata: read the exact order-17 codes and apply the one-center
        # reflection bound to the preceding cutoff. An odd multiple of 32
        # covers the residue that doubling alone misses.
        # Expectata: the full calculation does at least as well.
        # Resultata before: length 2400 was available, but the checker used
        # 338784 as its shortest center in that residue.
        import symcenters as proof
        candidates = [n for n, m in (map(int, key.split(':')) for key in proof.page_codes())
                      if m == 17 and n % 64 == 32]
        n = min(candidates)
        signs = [2*b-1 for b in proof.code(f'{n}:17')]
        self.assertEqual(signs, [-b for b in reversed(signs)])
        jet = proof.coefficients(signs, 17)
        self.assertEqual(jet[:17], [0]*17)
        self.assertNotEqual(jet[17], 0)
        bounds = proof.cutoffs()
        self.assertLessEqual(bounds[17], n + 2*(bounds[16]-1) + 1)

    def test_center_proof_reports_the_last_gaps_and_defines_the_cutoff_it_bounds(self):
        # Replicata: enter the result from the changelog, then read the last
        # gaps reported in the proof and follow its cutoff definition.
        # Expectata: each of the four gaps is one below the corresponding
        # table entry, and the proof links to the definition of E_m.
        # Resultata before: #symcenters had no route to the definition.
        text = (ROOT / 'index.html').read_text()
        proof = text.split('id="symcenters"', 1)[1].split('</blockquote>', 1)[0]
        rows = [int(n.replace(',', '')) for m, n, _ in table_cells(text)
                if m in ('16', '17', '18', '19')]
        numbers = {int(value) for value in re.findall(r'\d+', proof)}
        self.assertTrue(all(n-1 in numbers for n in rows))
        self.assertIn('href="#exact-order-cutoff"', proof)

    def test_every_center_has_the_claimed_order_and_symmetry(self):
        # Replicata: expand the published recipes, including the center used inside the order-19 one.
        # Expectata: odd multiples of 32, exact leading moment, matching reflection at every position.
        # Resultata before: the only published centers for these guarantees were exponentially longer.
        import symcenters as proof
        self.assertEqual(set(proof.ORDERS.values()), {17, 18, 19})
        for n, m in proof.ORDERS.items():
            signs = proof.witness(n)
            self.assertEqual(len(signs), n)
            self.assertEqual((n % 64, signs[0], set(signs)), (32, 1, {-1, 1}))
            self.assertTrue(all(x == (-1)**m*y for x, y in zip(signs, reversed(signs))))
            self.assertNotEqual(proof.check(n, signs), 0)
            self.assertEqual(proof.check_progression(n) % 64, 0)

    def test_checker_handles_lower_order_and_both_leading_signs(self):
        # Replicata: perturb one end of a small Thue–Morse sequence, then reverse its sign.
        # Expectata: the binomial moments match direct summation, including nonzero early entries.
        # Resultata before: there was no checker for these long center sequences.
        from symcenters import coefficients
        for signs in ([1, -1, -1, 1], [-1, 1, 1, -1], [-1, -1, -1, 1], [1]*6):
            want = [sum(x*math.comb(i,k) for i,x in enumerate(signs)) for k in range(5)]
            self.assertEqual(coefficients(signs, 4), want)

    def test_exact_order_by_exchanging_reflected_sides(self):
        # Replicata: swap the sides around an empty or higher-order center.
        # Expectata: their degree-m coefficients differ by the explicit nonzero
        # term, giving exact order even when one orientation overshoots.
        # Resultata before: the proof only covered an exact nonempty center.
        from itertools import product
        import symtransport
        from symcenters import coefficients
        text = (ROOT / 'index.html').read_text()
        paragraph, = re.findall(r'<p id="exact-wrap">(.*?)</p>', text, re.S)
        self.assertIn(r'(1-x^{a+b})(P-sP^*)', paragraph)
        controls = set()
        for length in range(1, 9):
            for side in product((-1, 1), repeat=length):
                jet = coefficients(side, length)
                m = next(j+1 for j,z in enumerate(jet) if z)
                s = (-1)**m
                other = tuple(s*v for v in reversed(side))
                high = (1,)
                for _ in range(m+2):
                    high += tuple(-x for x in high)
                for middle in ((), high):
                    u = coefficients(side+middle+other, m)
                    v = coefficients(other+middle+side, m)
                    self.assertEqual(u[:m], [0]*m)
                    self.assertEqual(v[:m], [0]*m)
                    self.assertEqual(u[m]-v[m], -2*(length+len(middle))*jet[m-1])
                    controls.add((u[m] == 0, v[m] == 0))
        self.assertTrue({(True, False), (False, True)} <= controls)
        # 2026-12-02 (Opus 5.5): the order-19 threshold read from the checker (4438881 until then, written here).
        from symcenters import cutoffs
        bound = symtransport.seed_length(20) + 2*(cutoffs()[19]-1) + 1
        self.assertIn(f'{bound:,}', paragraph.replace('<wbr>', ''))

    def test_page_centers_are_symmetric_of_exact_order_16(self):
        # Replicata: decode the four original order-16 page centers (DECEMBER_2_CENTERS) by the
        # paper's Table 5 convention, apart from the checker's own decoding.
        # Expectata: a symmetric sequence of its length, an odd multiple of 32, first sign +1, whose power sums vanish
        # below degree 16 and not at 16.  Control: the same sequence with one mirror pair flipped fails.
        # Resultata before (2026-12-02, Opus 5.5): the checker had no centers of order 16 but 1440's.
        text = (ROOT / 'index.html').read_text()
        def order(signs):
            return next(k for k in range(40) if sum(s*i**k for i, s in enumerate(signs)))
        for n in DECEMBER_2_CENTERS:
            digits, = re.findall(rf'<code id="{n}:16">([0-9A-F]+)</code>', text)
            half = [1 if b == '1' else -1 for b in f'{int(digits, 16):0{4*len(digits)}b}'[:n//2]]
            signs = half + half[::-1]
            self.assertEqual((len(signs), n % 64, signs[0]), (n, 32, 1))
            self.assertEqual(order(signs), 16)
            flipped = list(signs)
            flipped[1], flipped[-2] = -flipped[1], -flipped[-2]
            self.assertLess(order(flipped), 16)

    def test_table_thresholds_follow_the_checked_center_lengths(self):
        # Replicata: read the four rows and reconstruct the reflection bound using the checker inputs.
        # Expectata: the previous cutoff and an available center imply each displayed cutoff.
        # Resultata before: Table 6 still used the general exponential centers.
        import symcenters as proof
        text = (ROOT / 'index.html').read_text()
        table, = re.findall(r'<caption id="symmetry-table">.*?</table>', text, re.S)
        # 2026-11-30: Table 6 now also displays E_m. Keep checking N, in the second cell.
        rows = {int(m): int(n.replace(',', '')) for m, n, _ in table_cells(table) if re.fullmatch(r'1[6-9]', m)}
        self.assertEqual(rows, proof.cutoffs())
        # Independent bitsets fill all sums in a finite interval and verify a
        # full period past each last gap.
        def check_gaps(want, side, centers, progressions):
            limit = 150000
            mask = (1 << (limit+1))-1

            def close(bits, g):
                step = g
                while step <= limit:
                    bits |= bits << step
                    bits &= mask
                    step *= 2
                return bits

            for m, n, step in progressions:
                centers[m].update(range(n//32, limit+1, step//32))
            for m in range(16, 20):
                present = sum(1 << c for c in centers[m])
                for g in side:
                    present = close(present, 2*g)
                last_gap = (mask ^ present).bit_length()-1
                self.assertGreaterEqual(limit - last_gap, 2*min(side))
                self.assertEqual(want[m], 32*last_gap+1)
                choices = {2*g for g in side} | set.union(*(v for k,v in centers.items() if k >= m))
                attainable, side = 1, []
                for g in sorted(choices):
                    if not (attainable >> g) & 1:
                        side.append(g)
                        attainable = close(attainable, g)

        side = [n//32 for n in (960, 1440, 1632, 1728, 2016, 2784, 7360, 7712, 8192)]
        centers = {m: {45*2**(m-16)} for m in range(16, 20)}
        centers[16].update(2*g for g in side)
        # 2026-12-02 (Opus 5.5): the checker's other centers of order 16, the page's symmetric sequences of exact order 16
        # at odd multiples of 32 (symcenters.PAGE_CENTERS; none until then).
        centers[16].update(n//32 for n in DECEMBER_2_CENTERS)
        earlier = ((17, 338784, 4800), (17, 362784, 9024),
                   (18, 1208928, 2880), (19, 2186400, 725568))
        check_gaps({16: 20033, 17: 377249, 18: 1288737, 19: 4420961}, side, centers, earlier)

        # Spec change approved by dreeves, 2026-12-02: check the current table with all the published
        # witnesses. The preceding comparison retains the original nine sides
        # and four direct order-16 centers on their historical inputs.
        from catalogue_cancellation import codes
        live = {m: {n//32 for n, order in codes() if order == m and n % 32 == 0}
                for m in range(15, 20)}
        live[15].add(2784//32)
        for m in range(16, 20):
            live[m].update(2*g for g in live[m-1])
        progressions = [(m, n, 2*len(proof.pieces(n)[1])) for n, m in proof.ORDERS.items()]
        check_gaps(rows, sorted(live[15]), live, progressions)
        for m in (17, 18, 19):
            center = min(n for n,k in proof.ORDERS.items() if k == m)
            self.assertLessEqual(rows[m], center + 64*((rows[m-1]-1)//32) + 1)
            self.assertRegex(table, rf'<tr data-proof="symcenters"><td>{m}</td>')
        self.assertIn('id="symcenters"', text)
        self.assertIn('href="https://github.com/dreeves/equipow/blob/main/proofs/symcenters.py"', text)


if __name__ == '__main__':
    unittest.main()
