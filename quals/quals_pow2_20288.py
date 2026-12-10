#!/usr/bin/env python3
"""Quals for proofs/pow2_20288.py and index.html#witnesses-20288 (Gemini Neon, 2026-12-06; index.html#pow2-rate-20288
until Opus 5.5 merged it into #pow2-rate on 2026-12-07).

Run from anywhere:
    python3 -B quals/quals_pow2_20288.py
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))
sys.path.insert(0, str(ROOT / 'quals'))

# 2026-12-07 (Opus 5.5; dreeves, of quals that each new result broke: "if there's a way to revamp these quals so this
# doesn't keep happening, without weakening them, that would be great"): the live data are held to the champion that
# proofs/pow2rate.py computes and to the page's statement of it; the numbers of 2026-12-07 are a control, today's
# pow2_20288.py on the data of quals_index's AFTER_GEMINI (frozen()).

FROZEN = r'''
import json, sys
sys.path.insert(0, "proofs")
import pow2_20288 as p
print(json.dumps(p.check_live_catalogue()))
'''


def standalone(root):
    """The stdout of root's proofs/pow2_20288.py, run under python3 -B -I -S from an empty directory."""
    with tempfile.TemporaryDirectory() as d:
        run = subprocess.run([sys.executable, '-B', '-I', '-S', str(Path(root) / 'proofs' / 'pow2_20288.py')],
                             cwd=d, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return run.stdout


@cache
def frozen():
    """Today's pow2_20288.py on the data of AFTER_GEMINI: check_live_catalogue()'s numbers (JSON) and the
    standalone run's stdout."""
    import quals_index as qi
    with qi.frozen_tree(qi.AFTER_GEMINI) as root:
        out = subprocess.run([sys.executable, '-B', '-I', '-S', '-c', FROZEN], cwd=root, capture_output=True,
                             text=True, check=True).stdout
        return json.loads(out), standalone(root)


def rates(text):
    """Each (m, n) of a formula m/log_2 n in text."""
    return [(int(m), int(n)) for m, n in re.findall(r'(\d+)/\\log_2\s*(\d+)', text)]


def witnesses_paragraph():
    """The paragraph of #witnesses-20288 that names the seven sequences, without comments."""
    page = re.sub(r'<!--.*?-->', '', (ROOT / 'index.html').read_text(encoding='utf-8'), flags=re.S)
    return page.split('<div id="witnesses-20288">')[1].split('</p>')[0]


class Pow2_20288Quals(unittest.TestCase):
    def test_seven_witnesses_exact_and_bitflip_control(self):
        # Replicata: decode all seven 2026-12-06 3-coprime witnesses from index.html and check
        # exact order, antisymmetry, minimal cubic norm 3^m, and mod-3 upper bound; then flip
        # one bit of 20288:17 as a negative control.
        # Expectata: all seven pass both synthetic division and moment checks; the bit-flipped
        # control fails exact order 17.
        # Resultata before: none of the seven witnesses existed in index.html.
        import pow2_20288 as p

        res = p.check_witnesses()
        self.assertEqual([r[:2] for r in res], list(p.NEW_WITNESSES))
        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        code, = re.findall(r'<code id="20288:17">([0-9A-F]+)</code>', page)
        flipped = format(int(code, 16) ^ 1, f'0{len(code)}X')
        a_bad = p.decode_half(20288, 17, flipped)
        self.assertLess(p.exact_order_div(a_bad), 17)

    def test_two_block_transfer_and_live_catalogue_rate(self):
        # Replicata: check the two-block (20288:17, 1920:17) transfer and live catalogue bounds.
        # Expectata: t=12, k=174 (m=204) and t=70, k=1003 (m=1190) are exact nonnegative joins;
        # every 3-coprime length in mstar.js (lo and hi through 4096, plus past), index.html,
        # and pow2.js obeys N^m <= n^M at the catalogue's champion N:M, which proofs/pow2rate.py
        # computes too, with its rate_gcds, and which #witnesses-20288 names as the catalogue rate.
        # Resultata before: the catalogue champion was 7360:15 (rate 15/log2(7360) approx 1.168).
        # 2026-12-07 (Opus 5.5; dreeves: "if there's a way to revamp these quals so this doesn't keep happening,
        # without weakening them, that would be great"): SPEC CHANGE. On the live data the champion and its gcds are
        # pow2rate.py's, and the paragraph's catalogue rate is the champion's; the exact numbers (champion 20288:17,
        # gcds (48, 16), peak 102/86, Figure 2's columns 2^25 = 29, 2^29 = 34, 2^86 = 102, 2^253 = 300) are held on
        # the data of AFTER_GEMINI (frozen()). Until then this asserted the gcds and the peak on the live data, the
        # checker the columns and the champion 20288:17 (so a better sequence or join turned it red), and at least 100
        # codes checked by the cubic projection norm bound, a duplicate of proofs/catalogue_cancellation.py's check at
        # the live champion, which quals_catalogue_cancellation runs (pow2_20288.py's comment). The page's statements of
        # the peak are quals_index.q_asymptotics_states_the_records_in_the_data's.
        import pow2_20288 as p
        import pow2rate

        tr = p.check_two_block_transfer()
        self.assertEqual(tr['t174'], (12, 174, 204))
        self.assertEqual(tr['t1003'], (70, 1003, 1190))
        cat = p.check_live_catalogue()
        blocks = pow2rate.catalogue()
        N, M = pow2rate.champion(blocks)
        self.assertEqual(cat['champion'], (N, M))
        self.assertEqual(cat['gcds'], pow2rate.rate_gcds(blocks, N, M))
        paragraph = witnesses_paragraph()
        self.assertIn('<a href="#pow2-rate">', paragraph)
        self.assertIn((M, N), rates(paragraph))
        old, _ = frozen()
        self.assertEqual(old['champion'], [20288, 17])
        self.assertEqual(old['gcds'], [48, 16])
        self.assertEqual(old['peak'], [102, 86])
        self.assertEqual(old['columns'], {'25': 29, '29': 34, '86': 102, '253': 300})

    def test_standalone_stdlib_execution(self):
        # Replicata: run proofs/pow2_20288.py under python3 -B -I -S from an empty temp dir.
        # Expectata: exits 0 using only the standard library.
        # Resultata before: proofs/pow2_20288.py did not exist.
        # 2026-12-07 (Opus 5.5; the spec change above): the output names the live champion and peak; 20288:17 and
        # 102/86 are asked of the run on the data of AFTER_GEMINI. Until then they were asked of the live run.
        import pow2_20288 as p

        out = standalone(ROOT)
        cat = p.check_live_catalogue()
        self.assertIn('{}:{}'.format(*cat['champion']), out)
        self.assertIn('{}/{}'.format(*cat['peak']), out)
        _, old = frozen()
        self.assertIn('20288:17', old)
        self.assertIn('102/86', old)

    def test_page_folds_and_readme_link(self):
        # Replicata: proofs/README.md and index.html's <section class="symmetry"> and
        # <section class="asymptotics">.
        # Expectata: proofs/README.md links pow2_20288.py; index.html contains closed Gemini Neon
        # <details class="ai"> folds for #witnesses-20288 and #pow2-rate-20288 linking
        # proofs/pow2_20288.py and stating the exact new records.
        # Resultata before: neither fold existed.
        readme = (ROOT / 'proofs' / 'README.md').read_text(encoding='utf-8')
        self.assertIn('(pow2_20288.py)', readme)

        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. Gemini Neon's fold
        # #pow2-rate-20288 restated Astra's #pow2-rate for the new champion; it was merged into #pow2-rate, whose
        # numbers quals_pow2rate holds to proofs/pow2rate.py. Until then this loop also asked for that fold, in
        # <section class="asymptotics">, with the tokens 20288, 1920, 102/86, 2^{25}, 2^{29} and pow2_20288.py.
        for sec_cls, fid, tokens in (
            ('symmetry', 'witnesses-20288', ('6880:15', '20288:17', '21760:17', 'pow2_20288.py')),
        ):
            sec = re.search(rf'<section class="{sec_cls}"[^>]*>(.*?)</section>', page, re.S)
            self.assertIsNotNone(sec, sec_cls)
            chunks = [c.split('</details>', 1)[0] for c in sec.group(1).split('<details class="ai"')[1:]]
            hits = [c for c in chunks if f'id="{fid}"' in c]
            self.assertEqual(len(hits), 1, fid)
            m = re.search(
                r'<summary>(.*?)</summary>\s*<blockquote class="claude">(.*?)<p class="attrib">— Gemini Neon</p>\s*</blockquote>',
                hits[0], re.S,
            )
            self.assertIsNotNone(m, fid)
            self.assertTrue(m.group(1).startswith('Gemini Neon on '), m.group(1))
            for tok in tokens:
                self.assertIn(tok, m.group(2))


if __name__ == '__main__':
    unittest.main()
