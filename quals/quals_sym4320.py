#!/usr/bin/env python3
"""Quals for proofs/sym4320.py and index.html#sym4320 (Gemini Neon, 2026-12-05).

Run from anywhere:
    python3 -B quals/quals_sym4320.py
"""
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class Sym4320Quals(unittest.TestCase):
    def test_parity_obstruction_4320_order_19_and_20(self):
        # Replicata: proofs/sym4320.py on (p=7, s=3, n=4320) and invalid anti-Postel inputs.
        # Expectata: proves no symmetric Littlewood polynomial of length 4320 has order >= 19
        # (hence none has order >= 20), independently verified by (x-1)^19 mod (x^7-1) and
        # exhaustive 2^3 check of (D_1, D_2, D_3) in {-343, 343}^3; invalid inputs assert.
        # Resultata before: proofs/sym4320.py did not exist.
        import sym4320

        res = sym4320.check_parity_obstruction(7, 3, 4320)
        self.assertEqual((res['n'], res['p'], res['s'], res['k'], res['m_obs'], res['divisor']),
                         (4320, 7, 3, 617, 19, 343))
        self.assertEqual(res['sizes'], [618, 617, 617, 617, 617, 617, 617])
        for order in (19, 20):
            coeffs = [0] * 7
            for j in range(order + 1):
                coeffs[j % 7] += (-1) ** (order - j) * math.comb(order, j)
            self.assertEqual(sum(coeffs), 0)
            self.assertTrue(all(c % 343 == 0 for c in coeffs), (order, coeffs))
        for d1 in (-343, 343):
            for d2 in (-343, 343):
                for d3 in (-343, 343):
                    self.assertGreaterEqual(abs(-2 * (d1 + d2 + d3)), 686)
                    self.assertGreater(abs(-2 * (d1 + d2 + d3)), 618)

        # Anti-Postel controls: invalid prime, even k, or k too large must fail loudly.
        with self.assertRaises(AssertionError):
            sym4320.check_parity_obstruction(5, 2, 5 * 25 + 1)
        with self.assertRaises(AssertionError):
            sym4320.check_parity_obstruction(7, 3, 7 * 616 + 1)
        with self.assertRaises(AssertionError):
            sym4320.check_parity_obstruction(7, 3, 7 * 687 + 1)

    def test_gauss_sum_antisymmetric_4320_order_21_and_general_p11(self):
        # Replicata: proofs/sym4320.py Gauss-sum check at (7, 3, 4320) and control (11, 1, 144).
        # Expectata: D_r = -p^s (r/p) is antisymmetric under j -> n-1-j, respects class parity and
        # magnitude bounds, satisfies (sum (r/p) x^r)^2 == -p (mod Phi_p(x)), and has exact
        # p_p-valuation s(p-1) + (p-1)/2 (21 at p=7,s=3; 15 at p=11,s=1).
        # Resultata before: proofs/sym4320.py did not exist.
        import sym4320

        res = sym4320.check_gauss_sum_profile(7, 3, 4320)
        self.assertEqual(res['m_anti'], 21)
        self.assertEqual(res['D'], [0, -343, -343, 343, -343, 343, 343])
        self.assertEqual(sum(res['D']), 0)
        for r in range(7):
            self.assertEqual(res['D'][(4319 - r) % 7], -res['D'][r])
            self.assertLessEqual(abs(res['D'][r]), res['sizes'][r])
            self.assertEqual((res['sizes'][r] - res['D'][r]) % 2, 0)
        # Verify exact binomial vanishing order mod 7 on U = D / 343:
        U = [d // 343 for d in res['D']]
        for j in range(3):
            self.assertEqual(sum(U[r] * math.comb(r, j) for r in range(7)) % 7, 0)
        self.assertNotEqual(sum(U[r] * math.comb(r, 3) for r in range(7)) % 7, 0)

        # General p = 11 control (even though 144 fails BGPW Prop 4.4 globally, its mod-11 Gauss sum holds):
        res11 = sym4320.check_gauss_sum_profile(11, 1, 144)
        self.assertEqual(res11['m_anti'], 15)
        self.assertEqual(res11['sq_mod_phi'], [-11] + [0] * 9)

    def test_forced_profiles_without_a_symmetry_assumption(self):
        # Replicata: enumerate every physically possible prime profile by the
        # binomial congruences in root480, including both length offsets.
        # Expectata: exactly two opposite profiles survive throughout the
        # stated range, and both disappear one order above its upper bound.
        # Resultata before: the checker certified only a proposed profile.
        from root480 import profiles
        from sym4320 import check_forced_profile

        for p, s, n, first, last in ((7, 3, 4320, 20, 21),
                                      (13, 1, 168, 16, 18), (13, 1, 170, 16, 18)):
            start, stop, row, mismatches = check_forced_profile(p, s, n)
            self.assertEqual((start, stop), (first, last))
            for m in range(first, last+1):
                self.assertEqual(set(profiles(n, p, m)), {row, tuple(-d for d in row)})
            self.assertEqual(profiles(n, p, last+1), ())
            sign = (-1)**((p-1)//2)
            self.assertEqual(4*mismatches, sum(abs(d + sign*row[(n-1-r) % p])
                                               for r, d in enumerate(row)))
        self.assertEqual(check_forced_profile(7, 3, 4320)[3], 1029)
        # At the excluded endpoint, the actual length-16 Thue–Morse
        # polynomial has order four and profile (6,-3,-3) modulo three.
        with self.assertRaises(AssertionError):
            check_forced_profile(3, 1, 16)

    def test_uniqueness_of_4320_across_small_gauss_families(self):
        # Replicata: proofs/sym4320.verify_family_uniqueness() scanning p in {3, 7, 11}, s in {1, 2, 3}.
        # Expectata: p=3 never obstructs the even order below m_anti; among all odd k in [p^s, 2*p^s-2]
        # with period(m_anti) | (p*k+1) for p in {7, 11}, s in {1, 2, 3}, n=4320 at (7, 3) is the UNIQUE
        # survivor of Divisibility, Prop 4.4, norm, and mod-3/mod-5 divisibility (with 2976 and 3648
        # specifically killed mod 5 by 5^5 = 3125).
        # Resultata before: proofs/sym4320.py did not exist.
        import sym4320

        report = sym4320.verify_family_uniqueness()
        self.assertEqual(report['survivors'], [(7, 3, 4320, 21)])
        killed_7_3 = {row['n']: row['reasons'] for row in report['details'][(7, 3)] if row['reasons']}
        self.assertIn(2976, killed_7_3)
        self.assertIn(3648, killed_7_3)
        self.assertTrue(any('mod5' in r for r in killed_7_3[2976]), killed_7_3[2976])
        self.assertTrue(any('mod5' in r for r in killed_7_3[3648]), killed_7_3[3648])

    def test_standalone_stdlib_execution(self):
        # Replicata: python3 -B -I -S proofs/sym4320.py in an empty temporary directory.
        # Expectata: exits 0 with zero external dependencies and prints the verified conclusions.
        # Resultata before: proofs/sym4320.py did not exist.
        with tempfile.TemporaryDirectory() as d:
            run = subprocess.run(
                [sys.executable, '-B', '-I', '-S', str(ROOT / 'proofs' / 'sym4320.py')],
                cwd=d, capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('4320', run.stdout)
        self.assertIn('343', run.stdout)
        self.assertIn('686', run.stdout)

    def test_page_fold_and_readme_link(self):
        # Replicata: proofs/README.md and index.html's <section class="symmetry">.
        # Expectata: proofs/README.md links sym4320.py; index.html contains a closed <details class="ai">
        # fold with id="sym4320" inside <section class="symmetry">, attributed to Gemini Neon, linking
        # proofs/sym4320.py, containing no <code> tags and no literal m^*(4320) \le formula.
        # Resultata before: neither proofs/README.md nor index.html mentioned sym4320.
        readme = (ROOT / 'proofs' / 'README.md').read_text(encoding='utf-8')
        self.assertIn('(sym4320.py)', readme)

        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        sec = re.search(r'<section class="symmetry"[^>]*>(.*?)</section>', page, re.S)
        self.assertIsNotNone(sec)
        sym_html = sec.group(1)
        self.assertIn('id="sym4320"', sym_html)
        chunks = [c.split('</details>', 1)[0] for c in sym_html.split('<details class="ai"')[1:]]
        hits = [c for c in chunks if 'id="sym4320"' in c]
        self.assertEqual(len(hits), 1, 'missing single closed Gemini Neon <details class="ai"> fold for #sym4320')
        m = re.search(
            r'<summary>(.*?)</summary>\s*<blockquote class="claude">(.*?)<p class="attrib">— Gemini Neon</p>\s*</blockquote>',
            hits[0], re.S,
        )
        self.assertIsNotNone(m, hits[0][:200])
        summary, body = m.group(1), m.group(2)
        self.assertTrue(summary.startswith('Gemini Neon on '), summary)
        self.assertNotIn('<code', body)
        self.assertNotIn(r'm^*(4320) \le', body)
        self.assertIn('https://github.com/dreeves/equipow/blob/main/proofs/sym4320.py', body)
        for token in ('4320', '617', '343', '686', '2976', '3648'):
            self.assertIn(token, body)


if __name__ == '__main__':
    unittest.main()
