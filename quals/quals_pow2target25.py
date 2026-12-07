#!/usr/bin/env python3
"""Quals for proofs/pow2target25.py and index.html#pow2-target-25 (Gemini Neon, 2026-12-05).

Run from anywhere:
    python3 -B quals/quals_pow2target25.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class Pow2Target25Quals(unittest.TestCase):
    def test_diophantine_identity_and_factor_bounds(self):
        # Replicata: proofs/pow2target25.check_identity_and_bounds() against pagedata/mstar.js.
        # Expectata: 13664*2368 + 1920*624 == 2^25; mstar.js gives lower bounds >= 13, 17, 12
        # at 2368, 1920, 624, so a 13664:16 witness yields order 29 at 2^25.
        # Resultata before: proofs/pow2target25.py did not exist.
        import pow2target25

        res = pow2target25.check_identity_and_bounds()
        self.assertEqual(13664 * 2368 + 1920 * 624, 1 << 25)
        self.assertGreaterEqual(res['lo'][2368], 13)
        self.assertGreaterEqual(res['lo'][1920], 17)
        self.assertGreaterEqual(res['lo'][624], 12)
        self.assertEqual(res['target_order'], 29)

    def test_6832_order_15_impossible_and_13664_mod3_profile(self):
        # Replicata: proofs/pow2target25.check_6832_impossible() and check_13664_mod3().
        # Expectata: 6832 = 16*427 fails BGPW Proposition 4.4 at order 15 (2^15 = 32768 > 6832);
        # 13664 = 32*427 has unique-up-to-sign symmetric mod-3 profile ±(-2187, -2187, 4374)
        # at order 16, leaving 90 minority signs in class 2 mod 3.
        # Resultata before: proofs/pow2target25.py did not exist.
        import pow2target25

        p6832 = pow2target25.check_6832_impossible()
        self.assertEqual((p6832['n'], p6832['t'], p6832['order']), (6832, 16, 15))
        self.assertGreater(1 << 15, 6832)

        p13664 = pow2target25.check_13664_mod3()
        self.assertEqual(p13664['sizes'], [4555, 4555, 4554])
        self.assertEqual(p13664['profiles'], [(-2187, -2187, 4374), (2187, 2187, -4374)])
        self.assertEqual(p13664['class2_minority'], 90)
        for prof in p13664['profiles']:
            for r in range(3):
                self.assertEqual(prof[(13663 - r) % 3], prof[r])

    def test_figure2_cascade_and_dyadic_firsts(self):
        # Spec change (Gemini Neon, 2026-12-06; dreeves: "you can make the quals reflect the new reality"):
        # On 2026-12-06 the 20288:17 witness attained 2^25 >= 29 directly (20288*1504 + 3168*960) and
        # surpassed all three 2026-12-05 target columns in pagedata/pow2.js (2^25: 29, 2^86: 102, 2^229: 271).
        # Replicata: proofs/pow2target25.check_cascade() against pagedata/pow2.js.
        # Expectata: all three target columns (25, 86, 229) now meet or exceed the 2026-12-05 targets
        # (29, 100, 267) in pagedata/pow2.js.
        # Resultata before: 2^25 stood at 28, 2^86 at 99, 2^229 at 266.
        import pow2target25

        res = pow2target25.check_cascade()
        by_k = {k: (lo, hi) for k, lo, hi in res['attained']}
        self.assertGreaterEqual(by_k[25][0], 29)
        self.assertEqual(by_k[25][1], 30)
        self.assertGreaterEqual(by_k[86][0], 100)
        self.assertEqual(by_k[86][1], 107)
        self.assertGreaterEqual(by_k[229][0], 267)
        self.assertEqual(by_k[229][1], 287)

    def test_standalone_stdlib_execution(self):
        # Replicata: python3 -B -I -S proofs/pow2target25.py run from an empty temp directory.
        # Expectata: exits 0 using only the standard library and prints the verified cascade.
        # Resultata before: proofs/pow2target25.py did not exist.
        with tempfile.TemporaryDirectory() as d:
            run = subprocess.run(
                [sys.executable, '-B', '-I', '-S', str(ROOT / 'proofs' / 'pow2target25.py')],
                cwd=d, capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('13664', run.stdout)
        self.assertIn('6832', run.stdout)

    def test_page_fold_and_readme_link(self):
        # Replicata: proofs/README.md and index.html's <section class="pow2">.
        # Expectata: proofs/README.md links pow2target25.py; index.html contains a closed
        # <details class="ai"> fold with id="pow2-target-25" inside <section class="pow2">,
        # attributed to Gemini Neon, linking proofs/pow2target25.py, using no <p><b> (which
        # quals_index.the_theorem reserves for Theorem 1), and stating the target figures.
        # Resultata before: neither proofs/README.md nor index.html mentioned pow2target25.
        readme = (ROOT / 'proofs' / 'README.md').read_text(encoding='utf-8')
        self.assertIn('(pow2target25.py)', readme)

        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        sec = re.search(r'<section class="pow2"[^>]*>(.*?)</section>', page, re.S)
        self.assertIsNotNone(sec)
        pow2_html = sec.group(1)
        self.assertIn('id="pow2-target-25"', pow2_html)
        chunks = [c.split('</details>', 1)[0] for c in pow2_html.split('<details class="ai"')[1:]]
        hits = [c for c in chunks if 'id="pow2-target-25"' in c]
        self.assertEqual(len(hits), 1, 'missing single closed Gemini Neon <details class="ai"> fold for #pow2-target-25')
        m = re.search(
            r'<summary>(.*?)</summary>\s*<blockquote class="claude">(.*?)<p class="attrib">— Gemini Neon</p>\s*</blockquote>',
            hits[0], re.S,
        )
        self.assertIsNotNone(m, hits[0][:200])
        summary, body = m.group(1), m.group(2)
        self.assertTrue(summary.startswith('Gemini Neon on '), summary)
        self.assertNotIn('<p><b>', body)
        self.assertIn('https://github.com/dreeves/equipow/blob/main/proofs/pow2target25.py', body)
        for token in ('13664', '2368', '1920', '624', '6832', '2187', '4374', '86', '229'):
            self.assertIn(token, body)


if __name__ == '__main__':
    unittest.main()
