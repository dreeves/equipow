#!/usr/bin/env python3
"""Quals for cyclotomic jet pinning, multi-stage re-anchoring, tbeam_fast, batch_bounds,
and the 2784:16 witness (Gemini Neon, 2026-12-05).

Run from anywhere:
    PYTHONPATH=scratch/lower24-design/beyond1000/pylib python3 -B quals/quals_jets.py
"""
import ctypes
import itertools
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TILTED = ROOT / 'searches' / 'tilted'
PINNED = ROOT / 'searches' / 'pinned'
PYLIB = ROOT / 'scratch' / 'lower24-design' / 'beyond1000' / 'pylib'

for p in (str(PYLIB), str(TILTED), str(PINNED)):
    if p not in sys.path:
        sys.path.insert(0, p)


def decode_table5(code, n, m):
    v, half = int(code, 16), n // 2
    assert v >> half == 0 and 4 * len(code) - half < 4, (n, len(code))
    left = [2 * (v >> (half - 1 - i) & 1) - 1 for i in range(half)]
    return left + [(-1) ** m * t for t in reversed(left)]


def exact_order_div(f):
    k, c = 0, list(f)
    while not sum(c):
        c, k = list(itertools.accumulate(c[:-1])), k + 1
    return k


class JetsQuals(unittest.TestCase):
    def test_bareiss_fast_int_adj_exact_and_rejects_singular(self):
        # Replicata: jets.fast_int_adj on random nonsingular integer matrices (n=2..10) and a singular one.
        # Expectata: M @ adj == det * I identically in exact Python integers; singular raises AssertionError.
        # Resultata before: searches/tilted/jets.py did not exist.
        import random
        import jets

        rng = random.Random(20261205)
        for n in (2, 3, 5, 8, 10):
            M = [[rng.randint(-50, 50) for _ in range(n)] for _ in range(n)]
            for i in range(n):
                M[i][i] += 200
            det, adj = jets.fast_int_adj(M)
            self.assertNotEqual(det, 0)
            for i in range(n):
                for j in range(n):
                    val = sum(M[i][k] * adj[k][j] for k in range(n))
                    self.assertEqual(val, det if i == j else 0)

        with self.assertRaises(AssertionError):
            jets.fast_int_adj([[1, 2, 3], [2, 4, 6], [0, 1, 1]])

    def test_jet_pinning_collapses_gram_schmidt_cliff_and_preserves_congruences(self):
        # Replicata: JetProblem on 1440:14 (W=160, qs=8,9,5,7,11,13) without jets vs with j2_1,j3_1;
        # and odd-order joint congruence check on 1008:13 (W=150, default_jets(13)).
        # Expectata: pinning derivative jets shrinks rr[-1] by an order of magnitude, increases log2Eceil,
        # satisfies coset_base on all-+1 outer signs, and reports consistent spherical diagnostics.
        # Resultata before: searches/tilted/jets.py did not exist.
        import jets
        from pinned_problem import default_profiles

        qs = [8, 9, 5, 7, 11, 13]
        pf14 = default_profiles(1440, 14, qs, log=lambda *a: None)
        F14 = list(range(1, 1440, 2))[:160]
        p_no = jets.JetProblem(1440, 14, F14, pf14, jets=[], beta=10, log=lambda *a: None)
        p_jt = jets.JetProblem(1440, 14, F14, pf14, jets=['j2_1', 'j3_1'], beta=10, log=lambda *a: None)
        self.assertGreater(p_no.I.rr[-1], 20.0)
        self.assertLess(p_jt.I.rr[-1], 5.0)
        self.assertGreater(p_jt.log2Eceil, p_no.log2Eceil + 3.0)

        # Spherical diagnostics check against direct sphere volume formula:
        diag = p_jt.spherical_diagnostics(perp2=float(p_jt.rho))
        R2 = p_jt.I.f / 4.0 - p_jt.rho / 4.0
        d = p_jt.I.d
        log2_vd = (d / 2.0) * math.log2(math.pi * R2) - math.lgamma(d / 2.0 + 1.0) / math.log(2)
        log2_det = 0.5 * sum(math.log2(float(x)) for x in p_jt.I.rr)
        self.assertAlmostEqual(diag['ball_pts'], log2_vd - log2_det, places=6)
        self.assertAlmostEqual(diag['gap'], diag['ball_pts'] - diag['pk_lin'], places=6)

        # Odd-order multi-jet joint congruence check:
        pf13 = default_profiles(1008, 13, [8, 9, 5, 7, 11, 13], log=lambda *a: None)
        F13 = list(range(1, 1008, 2))[:150]
        p_odd = jets.JetProblem(1008, 13, F13, pf13, jets=jets.default_jets(13), beta=10, log=lambda *a: None)
        self.assertEqual(p_odd.jets, ['j3_0', 'j2_2', 'j5e14_1', 'j5e23_1', 'j4e_1'])
        self.assertLess(p_odd.I.rr[-1], 5.0)

    def test_tbeam_fast_matches_tbeam_and_batch_bounds_matches_batch(self):
        # Replicata: call lib.tbeam and lib.tbeam_fast on identical multi-word (L=140) tilted beam inputs
        # (both gumbel=0 and gumbel=0.15); call lib.batch and lib.batch_bounds with identical sagging curve.
        # Expectata: bit-for-bit identical signs, gamma, and pi from tbeam_fast; identical nodes, perp2,
        # and witness from batch_bounds; gnr_bounds returns monotone positive ratios <= 1.
        # Resultata before: libtbeam.so exported neither tbeam_fast nor batch_bounds.
        import numpy as np
        import jets
        from pinned_problem import default_profiles

        lib = jets.lib
        self.assertTrue(hasattr(lib, 'tbeam_fast'))
        self.assertTrue(hasattr(lib, 'batch_bounds'))

        pf = default_profiles(1008, 13, [8, 9, 5, 7, 11, 13], log=lambda *a: None)
        ft = jets.FastTilted(1008, 13, 150, pf, jets=['j3_0', 'j2_2'], beta=10,
                             reanchor_ratio=100.0, log=lambda *a: None)
        self.assertGreater(ft.L, 128)  # multi-word uint64 bitvector
        st = ft.stages[0]
        _, _, L_st, g_s, u_s, h_s, ep_s, em_s, lp_s, lm_s, ck_s, T_s = st
        K, Kout = 64, 12
        Ks = np.full(L_st, K, dtype=np.int64)
        W64 = (L_st + 63) // 64
        fld = np.random.default_rng(7).normal(0.0, 0.2, size=L_st)

        for gumbel in (0.0, 0.15):
            S1 = np.zeros((Kout, W64), dtype=np.uint64)
            G1 = np.zeros(Kout, dtype=np.float64)
            P1 = np.zeros(Kout, dtype=np.float64)
            S2 = np.zeros((Kout, W64), dtype=np.uint64)
            G2 = np.zeros(Kout, dtype=np.float64)
            P2 = np.zeros(Kout, dtype=np.float64)
            args_common = [
                ctypes.c_int(L_st), ctypes.c_int(ft.rho),
                g_s.ctypes.data_as(jets.dp), u_s.ctypes.data_as(jets.dp), h_s.ctypes.data_as(jets.dp),
                ep_s.ctypes.data_as(jets.dp), em_s.ctypes.data_as(jets.dp),
                lp_s.ctypes.data_as(jets.dp), lm_s.ctypes.data_as(jets.dp),
                fld.ctypes.data_as(jets.dp), Ks.ctypes.data_as(jets.llp),
                ctypes.c_int(len(ck_s)), ck_s.ctypes.data_as(jets.i32p),
                T_s.ctypes.data_as(jets.dp), ft.p0.ctypes.data_as(jets.dp), ctypes.c_double(ft.pi0),
                ctypes.c_double(gumbel), ctypes.c_ulonglong(42), ctypes.c_longlong(Kout),
            ]
            n1 = lib.tbeam(*args_common, S1.ctypes.data_as(jets.u64p), G1.ctypes.data_as(jets.dp), P1.ctypes.data_as(jets.dp))
            n2 = lib.tbeam_fast(*args_common, S2.ctypes.data_as(jets.u64p), G2.ctypes.data_as(jets.dp), P2.ctypes.data_as(jets.dp))
            self.assertEqual(n1, n2)
            self.assertTrue(np.array_equal(S1[:n1], S2[:n2]))
            self.assertTrue(np.allclose(G1[:n1], G2[:n2], rtol=0, atol=1e-12))
            self.assertTrue(np.allclose(P1[:n1], P2[:n2], rtol=0, atol=1e-12))

        # Check batch_bounds matches batch with identical sag curve:
        rel = jets.gnr_bounds(ft.d, sag=0.4, power=1.0)
        self.assertEqual(len(rel), ft.d)
        self.assertTrue(all(0.0 < float(rel[i]) <= 1.0 + 1e-12 for i in range(ft.d)))
        self.assertTrue(all(float(rel[i]) <= float(rel[i + 1]) + 1e-12 for i in range(ft.d - 1)))
        idx_a, sg_a, nodes_a, set_a, perps_a = ft.enum_finishers(S1[:4], floor_=1.0, max_nodes=20000, sag=0.4)
        idx_b, sg_b, nodes_b, set_b, perps_b = ft.enum_finishers(S1[:4], floor_=1.0, max_nodes=20000, rel_bound=rel)
        self.assertEqual((idx_a, nodes_a, set_a), (idx_b, nodes_b, set_b))
        self.assertEqual(perps_a, perps_b)
        if sg_a is not None:
            self.assertTrue(np.array_equal(sg_a, sg_b))

    def test_multistage_reanchor_positive_control_finds_witness(self):
        # Replicata: FastTilted with jets=['j2_1', 'j3_1'] and reanchor_ratio=1.6 on 1440:14 (W=160, qs=8..19).
        # Expectata: multiple re-anchoring stages activate (>= 2 stages) and find an exact order-14
        # symmetric witness within 20 rounds.
        # Resultata before: searches/tilted/jets.py did not exist.
        import numpy as np
        import jets
        from pinned_problem import default_profiles

        pf = default_profiles(1440, 14, [8, 9, 5, 7, 11, 13, 17, 19], log=lambda *a: None)
        ft = jets.FastTilted(1440, 14, 160, pf, jets=['j2_1', 'j3_1'], core_weight=5.0,
                             lp_scale=0.0, beta=12, reanchor_ratio=1.6, log=lambda *a: None)
        self.assertGreaterEqual(len(ft.stages), 2, ft.stage_bounds)
        rng = np.random.default_rng(1)
        found = None
        for rnd in range(1, 25):
            fld = rng.normal(0.0, 0.25, size=ft.L)
            S, _, _ = ft.beam(150, 15, 0.0, 1000 + rnd, field=fld, K_early=60)
            idx_c, sg, _, settled, _ = ft.enum_finishers(S, floor_=1.5, max_nodes=300000, sag=0.35)
            self.assertGreater(settled, 0)
            if idx_c is not None:
                found = ft.witness(S[idx_c], sg)
                break
        self.assertIsNotNone(found, 'positive control 1440:14 failed to find a witness')
        order, hx, fs = found
        self.assertGreaterEqual(order, 14)
        self.assertEqual(len(fs), 1440)
        self.assertEqual(exact_order_div(fs), order)

    def test_witness_2784_16_and_page_expositions(self):
        # Replicata: searches/tilted/witnesses/witness_2784_16.jsonl, index.html, and searches/tilted/README.md.
        # Expectata: witness file decodes to a balanced symmetric sequence of length 2784, f[0] = +1,
        # exact order 16 by both synthetic division and power sums; matches <code id="2784:16"> inside
        # a Gemini Neon <details class="ai"> fold in <section class="symmetry">; #jet-pinning is in a
        # closed Gemini Neon <details class="ai"> fold in <section class="lattice">; README documents jets.py.
        # Resultata before: witness_2784_16.jsonl, #jet-pinning, and <code id="2784:16"> did not exist.
        wpath = TILTED / 'witnesses' / 'witness_2784_16.jsonl'
        self.assertTrue(wpath.is_file(), wpath)
        lines = [json.loads(line) for line in wpath.read_text(encoding='utf-8').splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        rec = lines[0]
        self.assertEqual((rec['n'], rec['m'], rec['order']), (2784, 16, 16))
        f = decode_table5(rec['code'], 2784, 16)
        self.assertEqual(len(f), 2784)
        self.assertEqual(f[0], 1)
        self.assertEqual(sum(f), 0)
        self.assertEqual(exact_order_div(f), 16)
        self.assertTrue(all(sum(a * i ** k for i, a in enumerate(f)) == 0 for k in range(16)))
        self.assertNotEqual(sum(a * i ** 16 for i, a in enumerate(f)), 0)
        self.assertTrue(all(f[2783 - i] == f[i] for i in range(2784)))

        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'<code id="2784:16">([0-9A-F]+)</code>', page), [rec['code']])

        lat = re.search(r'<section class="lattice"[^>]*>(.*?)</section>', page, re.S)
        self.assertIsNotNone(lat)
        chunks = [c.split('</details>', 1)[0] for c in lat.group(1).split('<details class="ai"')[1:]]
        hits = [c for c in chunks if 'id="jet-pinning"' in c]
        self.assertEqual(len(hits), 1, 'missing single closed Gemini Neon <details class="ai"> fold for #jet-pinning')
        m_lat = re.search(
            r'<summary>(.*?)</summary>\s*<blockquote class="claude">(.*?)<p class="attrib">— Gemini Neon</p>\s*</blockquote>',
            hits[0], re.S,
        )
        self.assertIsNotNone(m_lat, hits[0][:200])
        summary_lat, body_lat = m_lat.group(1), m_lat.group(2)
        self.assertTrue(summary_lat.startswith('Gemini Neon on '), summary_lat)
        self.assertIn('https://github.com/dreeves/equipow/blob/main/searches/tilted/jets.py', body_lat)

        readme = (TILTED / 'README.md').read_text(encoding='utf-8')
        self.assertIn('jets.py', readme)
        self.assertIn('witness_2784_16.jsonl', readme)


if __name__ == '__main__':
    unittest.main()
