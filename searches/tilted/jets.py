#!/usr/bin/env python3
"""Cyclotomic-jet-pinned, multi-stage exact-reanchored tilted search (Gemini Neon, 2026-12-05).

Extensions over searches/tilted/tilted.py:
1. Cyclotomic derivative jet pinning (--jets): pins first/second derivatives at small roots of unity
   (f'(-1), f'(omega), f'(zeta_5) for even m; f'(omega), f''(-1), f'(zeta_5), f'(i) for odd m),
   eliminating top-of-tree Gram-Schmidt cliffs via joint-congruence 5D LLL/Babai reduction.
2. Multi-stage exact re-anchoring (--reanchor): recomputes exact arbitrary-precision residual
   p_c = L_c^{-1} r_c at stage boundaries whenever coordinate scale drops by reanchor_ratio,
   preventing float64 catastrophic amplification across (n / (2W))^(m-1).
3. Zero-copy parent-pointer beam (tbeam_fast) and custom pruning profiles (batch_bounds, gnr_bounds).
4. Sum-first exact residual (solve_finisher_z) avoiding per-column int64 overflow, plus exact
   spherical enumeration-gap diagnostics (--diagnose).

Usage (with fpylll on PYTHONPATH):
    python3 -B searches/tilted/jets.py n m W qs [options]
"""
import argparse
import ctypes
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'pinned')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mpmath as mp
import numpy as np
from fpylll import IntegerMatrix, LLL
from pinned_lattice import Lattice, kernel
from pinned_model import moment_col
from pinned_problem import default_profiles, exact_order, hexcode, independent_rows, pin_table, sequence, small_factors

mp.mp.dps = 400

lib = ctypes.CDLL(os.path.join(HERE, 'libtbeam.so'))
lib.tbeam.restype = ctypes.c_longlong
lib.tbeam_fast.restype = ctypes.c_longlong
lib.batch.restype = ctypes.c_longlong
lib.batch_bounds.restype = ctypes.c_longlong
dp = ctypes.POINTER(ctypes.c_double)
u64p = ctypes.POINTER(ctypes.c_uint64)
i32p = ctypes.POINTER(ctypes.c_int32)
i8p = ctypes.POINTER(ctypes.c_int8)
llp = ctypes.POINTER(ctypes.c_longlong)
i64p = ctypes.POINTER(ctypes.c_int64)


def fast_int_adj(M):
    """Exact (det, adj) of integer matrix M with M @ adj = det * I, by Bareiss fraction-free elimination."""
    n = len(M)
    assert n > 0 and all(len(row) == n for row in M), 'matrix must be nonempty square'
    A = [list(row) + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(M)]
    sign = 1
    prev = 1
    for k in range(n):
        p = next((i for i in range(k, n) if A[i][k] != 0), None)
        assert p is not None, 'singular matrix in fast_int_adj'
        if p != k:
            A[k], A[p] = A[p], A[k]
            sign = -sign
        piv = A[k][k]
        Ak = A[k]
        for i in range(n):
            if i == k:
                continue
            Ai = A[i]
            aik = Ai[k]
            if aik == 0:
                for j in range(k + 1, 2 * n):
                    Ai[j] = (piv * Ai[j]) // prev
            else:
                for j in range(k + 1, 2 * n):
                    Ai[j] = (piv * Ai[j] - aik * Ak[j]) // prev
                Ai[k] = 0
        prev = piv
    det = sign * prev
    adj = [[sign * A[i][n + j] for j in range(n)] for i in range(n)]
    # Anti-Postel spot check on corners and midpoint:
    for i in (0, n // 2, n - 1):
        for j in (0, n // 2, n - 1):
            v = sum(M[i][k] * adj[k][j] for k in range(n))
            assert v == (det if i == j else 0), f'fast_int_adj check failed at ({i},{j})'
    return det, adj


JET_WEIGHTS = {
    'j2_1': lambda x: (1 if x % 4 == 1 else -1) * x,
    'j3_1': lambda x: (0 if x % 3 == 0 else (1 if x % 3 == 1 else -1)) * x,
    'j5a_1': lambda x: (1 if x % 5 == 1 else (-1 if x % 5 == 4 else 0)) * x,
    'j5b_1': lambda x: (1 if x % 5 == 2 else (-1 if x % 5 == 3 else 0)) * x,
    'j2_3': lambda x: (1 if x % 4 == 1 else -1) * (x ** 3),
    'j3_0': lambda x: (1 if x % 3 == 0 else 0) * x,
    'j2_2': lambda x: (1 if x % 4 == 1 else -1) * (x * x),
    'j4e_1': lambda x: (1 if x % 8 in (1, 7) else -1) * x,
    'j5e14_1': lambda x: (1 if x % 5 in (1, 4) else 0) * x,
    'j5e23_1': lambda x: (1 if x % 5 in (2, 3) else 0) * x,
}


def jet_row_values(kind, xs):
    """Exact integer weights for a cyclotomic derivative jet on odd centered coordinates xs."""
    assert kind in JET_WEIGHTS, f'unknown jet kind: {kind}'
    fn = JET_WEIGHTS[kind]
    return [fn(x) for x in xs]


def default_jets(m):
    if m % 2 == 0:
        return ['j2_1', 'j3_1', 'j5a_1', 'j5b_1']
    return ['j3_0', 'j2_2', 'j5e14_1', 'j5e23_1', 'j4e_1']


def gnr_bounds(d, sag=0.0, power=1.0):
    """Relative pruning ratios in (0, 1] for batch_bounds: ((k+1)/d)^power * (1 - sag*(1 - (k+1)/d))."""
    assert d >= 1 and power > 0.0 and sag < 1.0, (d, sag, power)
    x = np.arange(1, d + 1, dtype=np.float64) / float(d)
    rel = (x ** power) * (1.0 - sag * (1.0 - x))
    return np.ascontiguousarray(np.clip(rel, 1e-12, 1.0), dtype=np.float64)


def column_lattice_lll(A, f):
    """Column lattice basis, transform U, det, adj of integer matrix A (rho x f)."""
    rho = len(A)
    maxv = max(abs(v) for row in A for v in row)
    big = 1 << (maxv.bit_length() + 140)
    Ms = IntegerMatrix(f, rho + f)
    for i in range(f):
        for j in range(rho):
            Ms[i, j] = A[j][i] * big
        Ms[i, rho + i] = 1
    LLL.reduction(Ms, delta=0.99)
    basis, U = [], []
    for i in range(f):
        v = list(Ms[i])
        if any(v[:rho]):
            basis.append([w // big for w in v[:rho]])
            U.append(v[rho:])
    assert len(basis) == rho, f'expected {rho} basis rows, got {len(basis)}'
    det, adj = fast_int_adj(basis)
    return basis, U, det, adj


def solve_jet_targets(n, m, F, Fx, mom, pins, jets, log=print):
    """Compute exact admissible jet targets closest to 0 via joint image lattice LLL + Babai reduction."""
    if not jets:
        return []
    r = m // 2
    A_base_F = [[mom[x][j] for x in F] for j in range(r)] + [[p['row'].get(x, 0) for x in F] for p in pins]
    keep0 = independent_rows(A_base_F)
    A0 = [A_base_F[i] for i in keep0]
    rho0, f = len(A0), len(F)
    A_base_X = [[mom[x][j] for x in Fx] for j in range(r)] + [[p['row'].get(x, 0) for x in Fx] for p in pins]
    targ0_raw = [0] * r + [p['target'] for p in pins]

    _, U0, det0, adj0 = column_lattice_lll(A0, f)
    Sum0 = [sum(row) for row in A0]
    tau0 = [targ0_raw[i] - sum(A_base_X[i]) for i in keep0]
    v0 = [t + s for t, s in zip(tau0, Sum0)]
    assert all(w % 2 == 0 for w in v0), 'base parity failed'
    v0 = [w // 2 for w in v0]
    w0 = [sum(v0[i] * adj0[i][j] for i in range(rho0)) for j in range(rho0)]
    assert all(t % det0 == 0 for t in w0), 'base congruence failed'
    w0 = [t // det0 for t in w0]
    a0_F = [2 * sum(w0[k] * U0[k][i] for k in range(rho0)) - 1 for i in range(f)]
    for i in range(rho0):
        assert sum(A0[i][k] * a0_F[k] for k in range(f)) == tau0[i]

    K0 = kernel(A0, f)
    k_j = len(jets)
    wFs = [jet_row_values(kind, F) for kind in jets]
    wXs = [jet_row_values(kind, Fx) for kind in jets]
    cur_vec = [sum(a * w for a, w in zip(a0_F, wFs[j])) + sum(wXs[j]) for j in range(k_j)]
    M_im = IntegerMatrix(len(K0), k_j)
    for r_i, row in enumerate(K0):
        for j in range(k_j):
            M_im[r_i, j] = sum(b * w for b, w in zip(row, wFs[j]))
    LLL.reduction(M_im, delta=0.99)
    B_jets = [list(M_im[r_i]) for r_i in range(len(K0)) if any(M_im[r_i])]
    assert len(B_jets) == k_j, f'dependent jet rows on K0: {len(B_jets)} vs {k_j}'

    B2 = np.array([[2 * v for v in row] for row in B_jets], dtype=np.float64)
    Q_j = np.zeros_like(B2)
    rr_j = np.zeros(k_j)
    for i in range(k_j):
        v = B2[i].copy()
        for prev in range(i):
            v -= (Q_j[prev] @ v) * Q_j[prev]
        rr_j[i] = float(v @ v)
        Q_j[i] = v / math.sqrt(rr_j[i])

    targets = list(cur_vec)
    for _ in range(50):
        tf = np.array([float(v) for v in targets])
        changed = False
        for i in range(k_j - 1, -1, -1):
            c = int(round(float(tf @ Q_j[i]) / math.sqrt(rr_j[i])))
            if c:
                changed = True
                targets = [t - 2 * c * b for t, b in zip(targets, B_jets[i])]
                tf = tf - c * B2[i]
        if not changed:
            break
    for j, kind in enumerate(jets):
        g = math.gcd(*(int(M_im[r_i, j]) for r_i in range(len(K0))))
        log(f'  jet {kind:8s}: gcd_K={g} {small_factors(g)}, joint_target={targets[j]}')
    return targets


class JetProblem:
    """Problem supporting arbitrary cyclotomic derivative jet rows, ordered [moments, jets, pins]."""

    def __init__(self, n, m, F, profiles, jets=(), beta=20, log=print):
        t0 = time.time()
        self.n, self.m = n, m
        self.r, self.s = (m // 2, 1) if m % 2 == 0 else (m // 2, -1)
        self.xs = list(range(1, n, 2))
        self.F = list(F)
        Fset = set(F)
        self.Fx = [x for x in self.xs if x not in Fset]
        self.mom = {x: moment_col(x, self.r, self.s) for x in self.xs}
        self.pins = []
        for q, D in profiles:
            self.pins += pin_table(n, q, self.s, D)
        for p in self.pins:
            onF = any(x in p['row'] for x in self.F)
            onX = any(x in p['row'] for x in self.Fx)
            p['kind'] = 'shared' if onF and onX else ('F' if onF else 'X')
        self.hard = [p for p in self.pins if p['kind'] == 'X']
        assert not self.hard, f'hard rows outside F: {len(self.hard)}'
        Fvis = [p for p in self.pins if p['kind'] != 'X']

        self.jets = list(jets)
        self.jet_targets = solve_jet_targets(n, m, self.F, self.Fx, self.mom, Fvis, self.jets, log=log) if self.jets else []
        self.jet_maps = [dict(zip(self.xs, jet_row_values(kind, self.xs))) for kind in self.jets]

        A_raw = (
            [[self.mom[x][j] for x in self.F] for j in range(self.r)]
            + [[jm[x] for x in self.F] for jm in self.jet_maps]
            + [[p['row'].get(x, 0) for x in self.F] for p in Fvis]
        )
        vis_raw = (
            [('mom', j) for j in range(self.r)]
            + [('jet', k) for k in range(len(self.jets))]
            + [('pin', p) for p in Fvis]
        )
        keep = independent_rows(A_raw)
        n_mp_raw = self.r + len(self.jets)
        assert keep[:n_mp_raw] == list(range(n_mp_raw)), 'moment or jet row became dependent on F'
        self.r_mp = n_mp_raw
        self.vis = [vis_raw[i] for i in keep]
        self.A = [A_raw[i] for i in keep]
        self.rho = len(self.A)
        f = len(self.F)

        self.I = Lattice(kernel(self.A, f), beta=beta)
        assert self.I.d == f - self.rho
        _, self.U, self.det, self.adj = column_lattice_lll(self.A, f)
        self.Sum = [sum(row) for row in self.A]

        log2_detK = float(0.5 * np.sum(np.log2(self.I.rr)))
        self.log2Eceil = f + self.rho - (self.rho / 2) * math.log2(2 * math.pi) - log2_detK

        # Anti-Postel: verify all-+1 outer signs satisfy all joint congruences and sample Fx columns lie in Lambda_F.
        tau_ones = list(self.vis_target())
        for x in self.Fx:
            col = self.vis_col(x)
            for i in range(self.rho):
                tau_ones[i] -= col[i]
        assert self.coset_base(tau_ones) is not None, 'joint jet targets failed coset_base check'

        bad_cols = 0
        for x in self.Fx[:50]:
            col = self.vis_col(x)
            w = [sum(col[i] * self.adj[i][j] for i in range(self.rho)) for j in range(self.rho)]
            if any(t % self.det for t in w):
                bad_cols += 1
        assert bad_cols == 0, f'{bad_cols}/50 Fx columns outside Lambda_F (W too small for recurrence)'

        log(f'JetProblem n={n} m={m} f={f} rho={self.rho} (r_mp={self.r_mp}) d={self.I.d} |Fx|={len(self.Fx)} '
            f'jets={self.jets} det={small_factors(abs(self.det))} '
            f'log2Eceil={self.log2Eceil:.1f} rr[-4:]={np.round(self.I.rr[-4:], 2)} setup {time.time()-t0:.1f}s')

    def vis_col(self, x):
        out = []
        for kind, obj in self.vis:
            if kind == 'mom':
                out.append(self.mom[x][obj])
            elif kind == 'jet':
                out.append(self.jet_maps[obj][x])
            else:
                out.append(obj['row'].get(x, 0))
        return out

    def vis_target(self):
        out = []
        for kind, obj in self.vis:
            if kind == 'mom':
                out.append(0)
            elif kind == 'jet':
                out.append(self.jet_targets[obj])
            else:
                out.append(obj['target'])
        return out

    def coset_base(self, tau):
        v = [t + s for t, s in zip(tau, self.Sum)]
        if any(w % 2 for w in v):
            return None
        v = [w // 2 for w in v]
        w = [sum(v[i] * self.adj[i][j] for i in range(self.rho)) for j in range(self.rho)]
        if any(t % self.det for t in w):
            return None
        w = [t // self.det for t in w]
        return [2 * sum(w[k] * self.U[k][i] for k in range(self.rho)) - 1 for i in range(self.I.f)]

    def spherical_diagnostics(self, perp2=None):
        """Exact Gaussian-heuristic BallPts, linear-pruning peak PkLin, and enumeration gap BallPts - PkLin."""
        if perp2 is None:
            perp2 = float(self.rho)
        R2 = self.I.f / 4.0 - perp2 / 4.0
        assert R2 > 0.0, (self.I.f, perp2)
        d = self.I.d
        rr = self.I.rr
        log2_pi = math.log2(math.pi)
        ln2 = math.log(2.0)

        def log2_vol(k, r2):
            return 0.5 * k * (log2_pi + math.log2(r2)) - math.lgamma(0.5 * k + 1.0) / ln2

        log2_det_prefix = 0.0
        pk_lin = -1e9
        pk_depth = 0
        for k in range(1, d + 1):
            log2_det_prefix += 0.5 * math.log2(float(rr[d - k]))
            rk2 = (k / float(d)) * R2
            nodes_k = log2_vol(k, rk2) - log2_det_prefix
            if nodes_k > pk_lin:
                pk_lin = nodes_k
                pk_depth = k
        ball_pts = log2_vol(d, R2) - log2_det_prefix
        return {
            'R2': R2,
            'perp2': perp2,
            'ball_pts': ball_pts,
            'pk_lin': pk_lin,
            'pk_depth': pk_depth,
            'gap': ball_pts - pk_lin,
            'rr_tail': [float(v) for v in rr[-4:]],
        }


def solve_weighted_tilt_rows(P, core_weight=5.0, tol=1e-9, maxit=250):
    """Max-entropy tilt on all rows of P (moments + jets + pins), upweighting the core F."""
    xs = P.xs
    Fset = set(P.F)
    wts = np.array([core_weight if x in Fset else 1.0 for x in xs], dtype=np.float64)
    inv_w = 1.0 / wts

    X = np.array(xs, dtype=np.float64) / float(P.n)
    poly_rows, poly_b = [], []
    targ_all = P.vis_target()
    for idx in range(P.r_mp):
        kind, obj = P.vis[idx]
        if kind == 'mom':
            deg = 2 * obj + (0 if P.s == 1 else 1)
            poly_rows.append(X ** deg)
            poly_b.append(0.0)
        else:
            raw = np.array([float(P.jet_maps[obj][x]) for x in xs], dtype=np.float64)
            sc = float(np.max(np.abs(raw)))
            poly_rows.append(raw / sc)
            poly_b.append(float(targ_all[idx]) / sc)
    Pmat = np.array(poly_rows, dtype=np.float64)
    Q, R_qr = np.linalg.qr(Pmat.T)
    qb = np.linalg.solve(R_qr.T, np.array(poly_b, dtype=np.float64))

    pin_rows, pin_b = [], []
    for idx in range(P.r_mp, P.rho):
        _, obj = P.vis[idx]
        pin_rows.append([float(obj['row'].get(x, 0)) for x in xs])
        pin_b.append(float(targ_all[idx]))
    if pin_rows:
        Fmat = np.vstack([Q.T, np.array(pin_rows, dtype=np.float64)])
        b = np.concatenate([qb, np.array(pin_b, dtype=np.float64)])
    else:
        Fmat, b = Q.T, qb

    lam = np.zeros(P.rho, dtype=np.float64)

    def phi(l):
        x = (Fmat.T @ l) * inv_w
        return float(np.sum(wts * np.logaddexp(x, -x))) - float(l @ b)

    cur = phi(lam)
    for _ in range(maxit):
        x = (Fmat.T @ lam) * inv_w
        t = np.tanh(x)
        g = Fmat @ t - b
        if np.linalg.norm(g) < tol:
            break
        w = (1.0 - t * t) * inv_w
        H = (Fmat * w) @ Fmat.T + 1e-12 * np.eye(P.rho)
        step = np.linalg.solve(H, -g)
        a = 1.0
        while a > 1e-8:
            new = phi(lam + a * step)
            if new < cur + 1e-4 * a * (g @ step):
                break
            a /= 2.0
        if a <= 1e-8:
            break
        lam = lam + a * step
        cur = phi(lam)
        if cur < -1e9 or abs(lam).max() > 1e6:
            return None
    x = (Fmat.T @ lam) * inv_w
    t = np.tanh(x)
    g = float(np.linalg.norm(Fmat @ t - b))
    if g > 1e-4:
        return None
    p = np.clip((1.0 + t) / 2.0, 1e-300, 1.0 - 1e-15)
    S_nat = float(-np.sum(p * np.log(p) + (1.0 - p) * np.log(1.0 - p)))
    return dict(S=S_nat, t=t, lam=lam, resid=g)


class FastTilted:
    """Multi-stage exact-reanchored tilted search with cyclotomic derivative jets."""

    def __init__(self, n, m, W, profile, jets=(), core_weight=5.0, lp_scale=0.0, beta=20,
                 reanchor_ratio=2.5, checkpoint_every=None, log=print):
        self.n, self.m = n, m
        t0 = time.time()
        F = list(range(1, n, 2))[:W]
        self.P = P = JetProblem(n, m, F, profile, jets=jets, beta=beta, log=log)
        self.rho, self.f, self.d = P.rho, P.I.f, P.I.d
        self.r_mp = P.r_mp
        self.q_pin = self.rho - self.r_mp

        sol = solve_weighted_tilt_rows(P, core_weight=core_weight)
        assert sol is not None, 'weighted tilt infeasible (with jets)'
        self.t = dict(zip(P.xs, sol['t']))
        self.Sbits = sol['S'] / math.log(2)
        t1 = time.time()

        xs = sorted(P.Fx, reverse=True)
        self.xs = xs
        self.L = L = len(xs)
        rho, r_mp, q_pin = self.rho, self.r_mp, self.q_pin
        self.cols = [P.vis_col(x) for x in xs]
        self.vis_target = P.vis_target()

        SCALE_W = 1 << 53
        wF_int = [int(round((1.0 - self.t[x] ** 2) * SCALE_W)) for x in F]
        tt = np.array([self.t[x] for x in xs], dtype=np.float64)
        w = np.maximum(1.0 - tt * tt, 1e-15)
        w_int = [max(1, int(round(float(wi) * SCALE_W))) for wi in w]
        sw = np.sqrt(w)

        cur = [[0] * rho for _ in range(rho)]
        nz_F = [[(i, P.A[i][k]) for i in range(rho) if P.A[i][k]] for k in range(self.f)]
        for k in range(self.f):
            wk = wF_int[k]
            nz = nz_F[k]
            for a_idx, (i, ci) in enumerate(nz):
                ti = ci * wk
                row_i = cur[i]
                for b_idx in range(a_idx + 1):
                    j, cj = nz[b_idx]
                    v = ti * cj
                    row_i[j] += v
                    if j < i:
                        cur[j][i] += v

        inv_scale = mp.mpf(1) / SCALE_W

        if checkpoint_every is not None:
            cks = list(range(0, L, checkpoint_every))
        else:
            cks = [0]
            while cks[-1] < L:
                rem = L - cks[-1]
                step = 12 if rem <= 800 else max(12, int(rem * 0.015))
                nxt = cks[-1] + step
                if nxt >= L:
                    break
                cks.append(nxt)
        cks_set = set(cks)

        def block_factor(cur_mat):
            A_mp = mp.matrix(r_mp, r_mp)
            for i in range(r_mp):
                for j in range(r_mp):
                    A_mp[i, j] = cur_mat[i][j] * inv_scale
            LA = mp.cholesky(A_mp)
            UA = [[mp.mpf(0)] * (i + 1) for i in range(r_mp)]
            for i in range(r_mp):
                d_ii = LA[i, i]
                UA[i][i] = mp.mpf(1) / d_ii
                for j in range(i):
                    UA[i][j] = -mp.fsum(LA[i, k] * UA[k][j] for k in range(j, i)) / d_ii
            if q_pin == 0:
                return LA, UA, np.zeros((0, r_mp)), np.zeros((0, 0)), np.zeros((0, 0))
            L21f = np.empty((q_pin, r_mp), dtype=np.float64)
            for i in range(q_pin):
                row_b = cur_mat[r_mp + i]
                b_mp = [row_b[k] * inv_scale for k in range(r_mp)]
                for j in range(r_mp):
                    u_j = UA[j]
                    L21f[i, j] = float(mp.fsum(b_mp[k] * u_j[k] for k in range(j + 1)))
            Cf = np.empty((q_pin, q_pin), dtype=np.float64)
            inv_sc_f = 1.0 / float(SCALE_W)
            for i in range(q_pin):
                row_c = cur_mat[r_mp + i]
                for j in range(i + 1):
                    v = float(row_c[r_mp + j]) * inv_sc_f
                    Cf[i, j] = v
                    Cf[j, i] = v
            S_pin = Cf - L21f @ L21f.T
            Ls_pin = np.linalg.cholesky(S_pin)
            Us_pin = np.linalg.solve(Ls_pin, np.eye(q_pin, dtype=np.float64))
            return LA, UA, L21f, Ls_pin, Us_pin

        fac_L = block_factor(cur)
        LA_L, _, _, Ls_pin_L, _ = fac_L
        logdet_A = float(2 * mp.fsum(mp.log(LA_L[i, i], 2) for i in range(r_mp)))
        logdet_S = float(2 * np.sum(np.log2(np.diag(Ls_pin_L)))) if q_pin else 0.0
        self.logdetSw = logdet_A + logdet_S

        Facs = {L: fac_L}
        nz_cols = [[(i, col[i]) for i in range(rho) if col[i]] for col in self.cols]
        nz_mom = [[(i, ci) for i, ci in nz if i < r_mp] for nz in nz_cols]
        nz_pin = [[(i - r_mp, ci) for i, ci in nz if i >= r_mp] for nz in nz_cols]
        for l in range(L - 1, -1, -1):
            wl = w_int[l]
            nz = nz_cols[l]
            for idx_a, (i, ci) in enumerate(nz):
                ti = ci * wl
                row_i = cur[i]
                for idx_b in range(idx_a + 1):
                    j, cj = nz[idx_b]
                    v = ti * cj
                    row_i[j] += v
                    if j < i:
                        cur[j][i] += v
            if l in cks_set:
                Facs[l] = block_factor(cur)

        self.g = np.zeros((L, rho), dtype=np.float64)
        self.u = np.zeros((L, rho), dtype=np.float64)
        self.h = np.zeros(L, dtype=np.float64)
        self.cklev = []
        Ts = []
        B_SHIFT = 1400
        B_SCALE = mp.mpf(1 << B_SHIFT)

        def int_to_f64_shifted(val):
            if val == 0:
                return 0.0
            bl = val.bit_length()
            if bl > 60:
                sh = bl - 60
                return math.ldexp(float(val >> sh), sh - B_SHIFT)
            return math.ldexp(float(val), -B_SHIFT)

        for si, c in enumerate(cks):
            e = cks[si + 1] if si + 1 < len(cks) else L
            LA_c, UA_c, L21_c, Ls_c, Us_c = Facs[c]
            ua_int = [[int(mp.nint(UA_c[i][j] * B_SCALE)) for j in range(i + 1)] for i in range(r_mp)]
            M = np.eye(rho, dtype=np.float64)
            col_pin_buf = np.zeros(q_pin, dtype=np.float64)
            for l in range(c, e):
                sq = float(sw[l])
                y_mom = np.empty(r_mp, dtype=np.float64)
                nzm = nz_mom[l]
                for i in range(r_mp):
                    ui = ua_int[i]
                    acc = 0
                    for j, cj in nzm:
                        if j <= i:
                            acc += ui[j] * cj
                    y_mom[i] = int_to_f64_shifted(acc)
                if q_pin:
                    col_pin_buf.fill(0.0)
                    for i_p, cj in nz_pin[l]:
                        col_pin_buf[i_p] = float(cj)
                    y_pin = Us_c @ (col_pin_buf - L21_c @ y_mom)
                    gw = np.concatenate([y_mom, y_pin]) * sq
                else:
                    gw = y_mom * sq
                uu = M @ gw
                q = float(gw @ uu)
                den = 1.0 - q
                assert den > 1e-9, f'checkpoint step too wide at l={l}, q={q}'
                M += np.outer(uu, uu) / den
                self.g[l] = gw
                self.u[l] = uu
                self.h[l] = q
            if e < L:
                LA_e, _, L21_e, Ls_e, _ = Facs[e]
                T11 = np.zeros((r_mp, r_mp), dtype=np.float64)
                for i in range(r_mp):
                    ui = UA_c[i]
                    for j in range(i + 1):
                        T11[i, j] = float(mp.fsum(ui[k] * LA_e[k, j] for k in range(j, i + 1)))
                M_tr = np.zeros((rho, rho), dtype=np.float64)
                M_tr[:r_mp, :r_mp] = T11
                if q_pin:
                    M_tr[r_mp:, :r_mp] = Us_c @ (L21_e - L21_c @ T11)
                    M_tr[r_mp:, r_mp:] = Us_c @ Ls_e
                self.cklev.append(e - 1)
                Ts.append(M_tr.T.copy())

        self.stage_bounds = [0]
        if reanchor_ratio > 1.0 and L > 0:
            last_x = float(xs[0])
            x_end = float(xs[-1])
            for c in cks[1:]:
                xc = float(xs[c])
                if last_x / xc >= reanchor_ratio and xc / x_end >= 1.35:
                    self.stage_bounds.append(c)
                    last_x = xc
        self.stage_bounds.append(L)

        base_F = [mp.mpf(self.vis_target[i]) for i in range(rho)]
        for x in F:
            tx = mp.mpf(float(self.t[x]))
            if tx:
                col = P.vis_col(x)
                for i in range(rho):
                    if col[i]:
                        base_F[i] -= tx * col[i]
        sb_set = set(self.stage_bounds[:-1])
        self.stage_tail = {}
        self.stage_fac = {}
        acc_tail = list(base_F)
        for l in range(L - 1, -1, -1):
            tx = mp.mpf(float(self.t[xs[l]]))
            if tx:
                for i, ci in nz_cols[l]:
                    acc_tail[i] -= tx * ci
            if l in sb_set:
                self.stage_tail[l] = list(acc_tail)
                _, UA_c, L21_c, _, Us_c = Facs[l]
                self.stage_fac[l] = (UA_c, L21_c, Us_c)

        self.p0 = self._whiten_at(0, self.stage_tail[0])
        self.pi0 = float(self.p0 @ self.p0)
        self.cklev = np.array(self.cklev, dtype=np.int32)
        self.T = np.ascontiguousarray(np.array(Ts, dtype=np.float64)) if Ts else np.zeros((0, rho, rho))
        self.ep = np.ascontiguousarray((1.0 - tt) / sw)
        self.em = np.ascontiguousarray((-1.0 - tt) / sw)
        self.lp = np.ascontiguousarray(lp_scale * (-2.0 * np.log(np.maximum((1.0 + tt) / 2.0, 1e-300))))
        self.lm = np.ascontiguousarray(lp_scale * (-2.0 * np.log(np.maximum((1.0 - tt) / 2.0, 1e-300))))
        self.g = np.ascontiguousarray(self.g)
        self.u = np.ascontiguousarray(self.u)
        self.h = np.ascontiguousarray(self.h)

        self.stages = []
        for s_idx in range(len(self.stage_bounds) - 1):
            a_st, b_st = self.stage_bounds[s_idx], self.stage_bounds[s_idx + 1]
            mask = (self.cklev >= a_st) & (self.cklev < b_st - 1)
            st_ck = np.ascontiguousarray(self.cklev[mask] - a_st, dtype=np.int32)
            st_T = np.ascontiguousarray(self.T[mask], dtype=np.float64) if np.any(mask) else np.zeros((0, rho, rho))
            self.stages.append((
                a_st, b_st, b_st - a_st,
                np.ascontiguousarray(self.g[a_st:b_st]),
                np.ascontiguousarray(self.u[a_st:b_st]),
                np.ascontiguousarray(self.h[a_st:b_st]),
                np.ascontiguousarray(self.ep[a_st:b_st]),
                np.ascontiguousarray(self.em[a_st:b_st]),
                np.ascontiguousarray(self.lp[a_st:b_st]),
                np.ascontiguousarray(self.lm[a_st:b_st]),
                st_ck, st_T,
            ))

        self.E0 = (self.Sbits - rho / 2 * math.log2(2 * math.pi) + rho
                   + float(mp.log(abs(mp.mpf(P.det)), 2)) - self.logdetSw / 2)
        I = P.I
        self.Q = np.ascontiguousarray(I.Q)
        self.mu = np.ascontiguousarray(I.mu)
        self.rr = np.ascontiguousarray(I.rr)
        self.B = np.ascontiguousarray(I.B)
        self.Bf = I.B.astype(np.float64)
        self.sq = np.sqrt(I.rr)
        self.nz_cols = nz_cols
        log(f'FastTilted n={n} m={m} W={W} cw={core_weight}: f={self.f} rho={rho} d={self.d} L={L} '
            f'ncks={len(cks)} stages={self.stage_bounds}; S={self.Sbits:.1f} bits; E0={self.E0:.1f}; '
            f'pi0={self.pi0:.2e}; lattice={t1-t0:.1f}s, levels={time.time()-t1:.1f}s')

    def _whiten_at(self, c, r_vec):
        UA_c, L21_c, Us_c = self.stage_fac[c]
        r_mp = self.r_mp
        p_mom = np.array([float(mp.fsum(UA_c[i][j] * r_vec[j] for j in range(i + 1))) for i in range(r_mp)], dtype=np.float64)
        if self.q_pin:
            r_pin = np.array([float(r_vec[r_mp + i]) for i in range(self.q_pin)], dtype=np.float64)
            p_pin = Us_c @ (r_pin - L21_c @ p_mom)
            return np.concatenate([p_mom, p_pin])
        return p_mom

    def beam(self, K, Kout, gumbel, seed, field=None, K_early=None):
        """Multi-stage exact-reanchored beam via tbeam_fast."""
        L = self.L
        if field is None:
            field = np.zeros(L, dtype=np.float64)
        if K_early is None:
            K_early = min(K, 80)

        p_cur = np.ascontiguousarray(self.p0, dtype=np.float64)
        pi_cur = float(self.pi0)
        prefix_sum = [0] * self.rho
        prefix_signs = []
        n_stages = len(self.stages)

        for s_idx, (a_st, b_st, L_st, g_s, u_s, h_s, ep_s, em_s, lp_s, lm_s, ck_s, T_s) in enumerate(self.stages):
            is_last = (s_idx == n_stages - 1)
            k_use = K if is_last else K_early
            kout_use = Kout if is_last else 1
            Ks = np.full(L_st, k_use, dtype=np.int64)
            W64 = (L_st + 63) // 64
            S_st = np.zeros((kout_use, W64), dtype=np.uint64)
            G_st = np.zeros(kout_use, dtype=np.float64)
            Pi_st = np.zeros(kout_use, dtype=np.float64)
            fld_s = np.ascontiguousarray(field[a_st:b_st], dtype=np.float64)
            n_out = lib.tbeam_fast(
                ctypes.c_int(L_st), ctypes.c_int(self.rho),
                g_s.ctypes.data_as(dp), u_s.ctypes.data_as(dp), h_s.ctypes.data_as(dp),
                ep_s.ctypes.data_as(dp), em_s.ctypes.data_as(dp),
                lp_s.ctypes.data_as(dp), lm_s.ctypes.data_as(dp),
                fld_s.ctypes.data_as(dp), Ks.ctypes.data_as(llp),
                ctypes.c_int(len(ck_s)), ck_s.ctypes.data_as(i32p),
                T_s.ctypes.data_as(dp), p_cur.ctypes.data_as(dp), ctypes.c_double(pi_cur),
                ctypes.c_double(gumbel), ctypes.c_ulonglong(seed + s_idx * 999983), ctypes.c_longlong(kout_use),
                S_st.ctypes.data_as(u64p), G_st.ctypes.data_as(dp), Pi_st.ctypes.data_as(dp),
            )
            if not is_last:
                row = S_st[0]
                for dl in range(L_st):
                    sgn = 1 if (int(row[dl // 64]) >> (dl % 64)) & 1 else -1
                    prefix_signs.append(sgn)
                    for i, ci in self.nz_cols[a_st + dl]:
                        prefix_sum[i] += sgn * ci
                tail = self.stage_tail[b_st]
                r_exact = [tail[i] - prefix_sum[i] for i in range(self.rho)]
                p_cur = np.ascontiguousarray(self._whiten_at(b_st, r_exact), dtype=np.float64)
                pi_cur = float(p_cur @ p_cur)
            else:
                W64_full = (L + 63) // 64
                S_full = np.zeros((n_out, W64_full), dtype=np.uint64)
                tmpl = np.zeros(W64_full, dtype=np.uint64)
                for l_idx, sgn in enumerate(prefix_signs):
                    if sgn == 1:
                        tmpl[l_idx // 64] |= np.uint64(1) << np.uint64(l_idx % 64)
                for r_i in range(n_out):
                    S_full[r_i] = tmpl
                    row = S_st[r_i]
                    for dl in range(L_st):
                        if (int(row[dl // 64]) >> (dl % 64)) & 1:
                            l_full = a_st + dl
                            S_full[r_i, l_full // 64] |= np.uint64(1) << np.uint64(l_full % 64)
                return S_full, G_st[:n_out], Pi_st[:n_out]

    def solve_finisher_z(self, row):
        tau = list(self.vis_target)
        for l in range(self.L):
            sgn = 1 if (int(row[l // 64]) >> (l % 64)) & 1 else -1
            for i, ci in self.nz_cols[l]:
                tau[i] -= sgn * ci
        a1 = self.P.coset_base(tau)
        if a1 is None:
            return None
        z = [v + 1 for v in a1]
        I = self.P.I
        Bf, sq = self.Bf, self.sq
        for _ in range(400):
            af = np.array([float(v) for v in z])
            changed = False
            for i in range(I.d - 1, -1, -1):
                c = float((af / 2.0) @ I.Q[i]) / sq[i]
                if abs(c) >= 0.5:
                    c_ = int(round(c))
                    changed = True
                    z = [v - 2 * c_ * r for v, r in zip(z, I.K[i])]
                    af = af - 2.0 * float(c_) * Bf[i]
            if not changed:
                break
        if max(abs(v) for v in z) >= 2 ** 62:
            return None
        return np.array([v // 2 for v in z], dtype=np.int64)

    def enum_finishers(self, S, floor_, max_nodes, sag=0.4, tail=0.0, rel_bound=None):
        dummy_signs = np.zeros(1, dtype=np.uint64)
        dummy_zx = np.zeros(1, dtype=np.int64)
        out_sol = np.zeros((1, self.f), dtype=np.int8)
        out_idx = np.zeros(1, dtype=np.int64)
        st = np.zeros(4, dtype=np.float64)
        perp = np.zeros(1, dtype=np.float64)
        tot_nodes, settled, perps = 0, 0, []
        rel_arr = np.ascontiguousarray(rel_bound, dtype=np.float64) if rel_bound is not None else None
        if rel_arr is not None:
            assert len(rel_arr) == self.d, (len(rel_arr), self.d)
        for idx_c in range(len(S)):
            z0 = self.solve_finisher_z(S[idx_c])
            if z0 is None:
                continue
            settled += 1
            if rel_arr is not None:
                k = lib.batch_bounds(
                    ctypes.c_int(0), ctypes.c_int(self.f), ctypes.c_int(self.d),
                    dummy_signs.ctypes.data_as(u64p), ctypes.c_longlong(1),
                    dummy_zx.ctypes.data_as(i64p), z0.ctypes.data_as(i64p),
                    self.B.ctypes.data_as(i32p), self.mu.ctypes.data_as(dp),
                    self.rr.ctypes.data_as(dp), self.Q.ctypes.data_as(dp),
                    rel_arr.ctypes.data_as(dp), ctypes.c_double(floor_),
                    ctypes.c_longlong(int(max_nodes)), ctypes.c_longlong(1),
                    out_sol.ctypes.data_as(i8p), out_idx.ctypes.data_as(llp),
                    st.ctypes.data_as(dp), perp.ctypes.data_as(dp),
                )
            else:
                k = lib.batch(
                    ctypes.c_int(0), ctypes.c_int(self.f), ctypes.c_int(self.d),
                    dummy_signs.ctypes.data_as(u64p), ctypes.c_longlong(1),
                    dummy_zx.ctypes.data_as(i64p), z0.ctypes.data_as(i64p),
                    self.B.ctypes.data_as(i32p), self.mu.ctypes.data_as(dp),
                    self.rr.ctypes.data_as(dp), self.Q.ctypes.data_as(dp),
                    ctypes.c_double(floor_), ctypes.c_double(sag), ctypes.c_double(tail),
                    ctypes.c_longlong(int(max_nodes)), ctypes.c_longlong(1),
                    out_sol.ctypes.data_as(i8p), out_idx.ctypes.data_as(llp),
                    st.ctypes.data_as(dp), perp.ctypes.data_as(dp),
                )
            tot_nodes += int(st[1])
            perps.append(float(perp[0]))
            if k > 0:
                return idx_c, out_sol[0].copy(), tot_nodes, settled, perps
        return None, None, tot_nodes, settled, perps

    def witness(self, row, sg):
        s_ = 1 if self.m % 2 == 0 else -1
        b = {x: (1 if (int(row[l // 64]) >> (l % 64)) & 1 else -1) for l, x in enumerate(self.xs)}
        b.update({x: int(v) for x, v in zip(self.P.F, sg)})
        fs = sequence(self.n, s_, b)
        o = exact_order(fs)
        assert o >= self.m, o
        return o, hexcode(fs, self.n), fs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('n', type=int)
    ap.add_argument('m', type=int)
    ap.add_argument('W', type=int)
    ap.add_argument('qs', type=str)
    ap.add_argument('--jets', type=str, default='auto', help='comma list, "auto", or "none"')
    ap.add_argument('--K', type=int, default=300)
    ap.add_argument('--K-early', type=int, default=80)
    ap.add_argument('--kout', type=int, default=20)
    ap.add_argument('--seconds', type=float, default=120.0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--floor', type=float, default=2.0)
    ap.add_argument('--sag', type=float, default=0.0)
    ap.add_argument('--power', type=float, default=1.0)
    ap.add_argument('--tail', type=float, default=0.0)
    ap.add_argument('--field', type=float, default=0.25)
    ap.add_argument('--maxnodes', type=float, default=5e6)
    ap.add_argument('--cw', type=float, default=5.0)
    ap.add_argument('--lp-scale', type=float, default=0.0)
    ap.add_argument('--reanchor', type=float, default=2.5)
    ap.add_argument('--beta', type=int, default=20)
    ap.add_argument('--diagnose', action='store_true', help='print spherical BallPts/PkLin/Gap and exit')
    ap.add_argument('--out', type=str, default='')
    args = ap.parse_args()

    qs = [int(x) for x in args.qs.split(',') if x]
    if args.jets == 'none':
        jets = []
    elif args.jets == 'auto':
        jets = default_jets(args.m)
    else:
        jets = [x.strip() for x in args.jets.split(',') if x.strip()]

    pf = default_profiles(args.n, args.m, qs, log=print)
    if args.diagnose:
        F = list(range(1, args.n, 2))[:args.W]
        prob = JetProblem(args.n, args.m, F, pf, jets=jets, beta=args.beta)
        diag = prob.spherical_diagnostics()
        print(f"DIAG n={args.n} m={args.m} W={args.W} d={prob.I.d} BallPts={diag['ball_pts']:+.2f} "
              f"PkLin={diag['pk_lin']:+.2f} (depth={diag['pk_depth']}) Gap={diag['gap']:+.2f} "
              f"rr[-4:]={[round(v, 2) for v in diag['rr_tail']]}")
        return

    ft = FastTilted(args.n, args.m, args.W, pf, jets=jets, core_weight=args.cw,
                    lp_scale=args.lp_scale, beta=args.beta, reanchor_ratio=args.reanchor)
    rel_bound = gnr_bounds(ft.d, sag=args.sag, power=args.power) if args.power != 1.0 else None

    rng = np.random.default_rng(args.seed)
    t0 = time.time()
    rnd = 0
    while time.time() - t0 < args.seconds:
        rnd += 1
        fld = rng.normal(0.0, args.field, size=ft.L) if args.field > 0 else np.zeros(ft.L)
        tb = time.time()
        S, G, Pi = ft.beam(args.K, args.kout, 0.0, args.seed * 1000003 + rnd, field=fld, K_early=args.K_early)
        t_beam = time.time() - tb
        te = time.time()
        idx_c, sg, nodes, settled, perps = ft.enum_finishers(
            S, args.floor, args.maxnodes, sag=args.sag, tail=args.tail, rel_bound=rel_bound,
        )
        t_enum = time.time() - te
        min_perp = min(perps) if perps else float('inf')
        coset_log2E = ft.P.log2Eceil - min_perp / (2 * math.log(2)) if perps else float('-inf')
        print(f'round {rnd:3d}: beam={t_beam:.2f}s enum={t_enum:.2f}s settled={settled}/{len(S)} '
              f'min_pi={Pi[0]:.2f} min_perp={min_perp:.2f} coset_log2E={coset_log2E:+.1f} nodes={nodes}', flush=True)
        if idx_c is not None:
            o, hx, fs = ft.witness(S[idx_c], sg)
            print(f'FOUND!! n={args.n} exact_order={o} hex_len={len(hx)}', flush=True)
            if args.out:
                with open(args.out, 'w', encoding='utf-8') as fp:
                    fp.write(f'{args.n} {o} {hx}\n')
                print(f'Saved to {args.out}', flush=True)
            return
    print('Time limit reached, no witness yet.')


if __name__ == '__main__':
    main()
