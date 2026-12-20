"""walk480: a fixed-order LP walk over the class-sum forms mod 17, 19, 23 for one (mod 7, 11, 13) key of 480:13,
written in mirror-pair variables so that the symmetric part g and the antisymmetric part h of a row can be measured.

  f_j = g_j + h_j,  f_{479-j} = g_j - h_j  (j < 240),  LP relaxation |g_j| + |h_j| <= 1  (same as f in [-1,1]^480).

A "row" is a tuple of pinned values of the first k walk coordinates.  A row is on the frontier F_k when the LP is feasible.
Frontier sizes are estimated by keeping a uniform sample of at most M rows of each stage: all children of the sampled
rows are generated, |F_{k+1}| ~ |F_k| * (#children / #parents), and M of the children are kept (uniform, without replacement).
Everything here is floating-point LP (HiGHS); nothing is an exact certificate."""
import math, time, json
import numpy as np, highspy, scipy.sparse as sp, scipy.linalg as sla
from numpy.polynomial import legendre as npleg
from flint import fmpz_mat

N = 480; H2 = 240; ORD = 13; INF = highspy.kHighsInf

def csize(M, r): return len(range(r, N, M))
def centered(x, p):
    x %= p
    return x - p if x > p // 2 else x
def pair_coeffs(w480):
    w = np.asarray(w480, float); j = np.arange(H2)
    return w[j] + w[N-1-j], w[j] - w[N-1-j]

def form_basis(p):
    """LLL-reduced basis (class weights, length p) of {w in Z^p : w = a polynomial of degree <= 12 mod p},
    with one vector dropped so that the rest, together with the all-ones vector, still generate the lattice."""
    gens = [[centered(pow(c, k, p), p) for c in range(p)] for k in range(ORD)] + [[p if i == c else 0 for i in range(p)] for c in range(p)]
    L = fmpz_mat(gens).lll()
    vecs = [[int(L[i, j]) for j in range(p)] for i in range(L.nrows())]; vecs = [v for v in vecs if any(v)]
    assert len(vecs) == p
    B = np.array(vecs, float)
    c = np.linalg.solve(B.T, np.ones(p)); ci = np.rint(c).astype(int)
    assert np.allclose(c, ci, atol=1e-6)
    cand = [i for i in range(p) if abs(ci[i]) == 1]
    assert cand, 'no unit coefficient'
    drop = max(cand, key=lambda i: sum(x*x for x in vecs[i]))
    return [vecs[i] for i in range(p) if i != drop]

def mirror_basis(p, parity):
    """LLL-reduced basis of the symmetric (parity 0) or antisymmetric (parity 1) forms mod p: class weights w with
    w(sigma c) = +w(c) or -w(c) that are polynomials of degree <= 12 mod p; for parity 0 the constant direction is removed."""
    cen = ((N-1)*pow(2, -1, p)) % p; s = [(2*cen-r) % p for r in range(p)]
    rows = [[centered(pow((r-cen) % p, k, p), p) for r in range(p)] for k in range(ORD) if k % 2 == parity]; seen = set()
    for r in range(p):
        if r in seen: continue
        seen.add(r); seen.add(s[r])
        if parity == 0:
            v = [0]*p; v[r] += p
            if s[r] != r: v[s[r]] += p
            rows.append(v)
        elif s[r] != r:
            v = [0]*p; v[r] += p; v[s[r]] -= p; rows.append(v)
    L = fmpz_mat(rows).lll()
    vecs = [[int(L[i, j]) for j in range(p)] for i in range(L.nrows())]; vecs = [v for v in vecs if any(v)]
    if parity == 1:
        assert len(vecs) == (p-1)//2
        return vecs
    assert len(vecs) == (p+1)//2
    B = np.array(vecs, float); c = np.linalg.lstsq(B.T, np.ones(p), rcond=None)[0]; ci = np.rint(c).astype(int)
    assert np.allclose(c, ci, atol=1e-6) and np.allclose(B.T @ ci, 1)
    cand = [i for i in range(len(vecs)) if abs(ci[i]) == 1]; assert cand
    drop = max(cand, key=lambda i: sum(x*x for x in vecs[i]))
    return [vecs[i] for i in range(len(vecs)) if i != drop]

def general_basis(M):
    """walk coordinates for an odd modulus M (prime power or not): an LLL-reduced basis of the dual of the lattice L(M) of residue
    profiles of integer polynomials divisible by (x-1)^13 (x+1).  Returns [(weights per class (floats), offset)], each value lying in offset + 2Z."""
    from mirror480 import lattice_red
    from flint import fmpq_mat, fmpq
    assert M % 2 == 1
    B = [vec for c, vec in lattice_red(M)]; r = len(B)
    Bz = fmpz_mat(B); G = Bz*Bz.transpose(); W = fmpq_mat(G).inv()*fmpq_mat(Bz)
    K = 1
    for i in range(r):
        for j in range(M):
            d = int(W[i, j].q); K = K*d//math.gcd(K, d)
    U = fmpz_mat([[int((W[i, j]*K).p)//int((W[i, j]*K).q) for j in range(M)] for i in range(r)]).lll()
    # a lattice vector with the parities of the class sizes
    n2 = [csize(M, c) % 2 for c in range(M)]
    A = [[B[i][c] % 2 for i in range(r)] + [n2[c]] for c in range(M)]; piv = []; row = 0
    for col in range(r):
        pr = next((q for q in range(row, M) if A[q][col]), None)
        if pr is None: continue
        A[row], A[pr] = A[pr], A[row]
        for q in range(M):
            if q != row and A[q][col]: A[q] = [x ^ y for x, y in zip(A[q], A[row])]
        piv.append(col); row += 1
    assert all(A[q][r] == 0 for q in range(row, M)), 'no lattice vector with the class-size parities'
    z = [0]*r
    for q, col in enumerate(piv): z[col] = A[q][r]
    rep = [sum(z[i]*B[i][c] for i in range(r)) for c in range(M)]
    assert all((rep[c]-n2[c]) % 2 == 0 for c in range(M))
    out = []
    for i in range(r):
        u = [int(U[i, j]) for j in range(M)]
        if not any(u): continue
        val = sum(a*b for a, b in zip(u, rep)); assert val % K == 0
        out.append(([x/K for x in u], (val//K) % 2))
    assert len(out) == r
    return out

def lattice_rep(M):
    """basis B (rows) of L(M) and a lattice vector rep with the parities of the class sizes (M odd)"""
    from mirror480 import lattice_red
    B = [vec for c, vec in lattice_red(M)]; r = len(B)
    n2 = [csize(M, c) % 2 for c in range(M)]
    A = [[B[i][c] % 2 for i in range(r)] + [n2[c]] for c in range(M)]; piv = []; row = 0
    for col in range(r):
        pr = next((q for q in range(row, M) if A[q][col]), None)
        if pr is None: continue
        A[row], A[pr] = A[pr], A[row]
        for q in range(M):
            if q != row and A[q][col]: A[q] = [x ^ y for x, y in zip(A[q], A[row])]
        piv.append(col); row += 1
    assert all(A[q][r] == 0 for q in range(row, M))
    z = [0]*r
    for q, col in enumerate(piv): z[col] = A[q][r]
    rep = [sum(z[i]*B[i][c] for i in range(r)) for c in range(M)]
    assert all((rep[c]-n2[c]) % 2 == 0 for c in range(M))
    return B, rep

def block_moment_forms(key, p=7, mults=(1, 2, 3), classes=None):
    """7-adic 'block first moment' forms at modulus p^2 = 49.  For a class c mod p and a multiplier a, the form is
        T = sum_s centered(a*s mod p) * D_{c+p*s}   (D = class sums mod p^2, s = 0..p-1).
    With the class sums mod p pinned by the key, T lies on a grid of step 2p; the offset is found from the dual lattice of L(p^2).
    Returns walk coordinates (dicts with class weights of length p^2, step and offset).  classes: default = the classes whose
    pinned sum mod p is nonzero (the sparse classes)."""
    M = p*p; B, rep = lattice_rep(M); B = np.array(B, dtype=object); nb = len(B)
    prof = key[p]; e = [int(v)//M for v in prof]; assert all(int(v) % M == 0 for v in prof)
    proj = [[int(sum(B[k][c+p*s] for s in range(p))) for c in range(p)] for k in range(nb)]
    assert all(x % M == 0 for row in proj for x in row)
    if classes is None: classes = [c for c in range(p) if prof[c] != 0]
    out = []
    for c in classes:
        for a in mults:
            t = [0]*M
            for sblk in range(p): t[c+p*sblk] = centered(a*sblk, p)
            # solve t.b_k + kappa.(proj_k/M) = 0 mod p for kappa in Z_p^p (Gaussian elimination mod p)
            A = [[(x//M) % p for x in proj[k]] + [(-int(sum(t[i]*B[k][i] for i in range(M)))) % p] for k in range(nb)]
            piv = []; row = 0
            for col in range(p):
                pr = next((q for q in range(row, nb) if A[q][col]), None)
                if pr is None: continue
                A[row], A[pr] = A[pr], A[row]; inv = pow(A[row][col], -1, p); A[row] = [(x*inv) % p for x in A[row]]
                for q in range(nb):
                    if q != row and A[q][col]:
                        f = A[q][col]; A[q] = [(x-f*y) % p for x, y in zip(A[q], A[row])]
                piv.append(col); row += 1
            assert all(A[q][p] == 0 for q in range(row, nb)), 'no dual vector of this shape'
            kappa = [0]*p
            for q, col in enumerate(piv): kappa[col] = centered(A[q][p], p)
            num = [M*t[i] + kappa[i % p] for i in range(M)]         # dual vector = num / p^3
            assert all(int(sum(num[i]*B[k][i] for i in range(M))) % (p**3) == 0 for k in range(nb))
            val = sum(num[i]*rep[i] for i in range(M)); assert val % (p**3) == 0
            offw = (val//(p**3)) % 2
            # coordinate value = T/p + kappa.e/p  in offw + 2Z   =>   T in p*offw - kappa.e + 2p Z
            off = (p*offw - sum(k_*e_ for k_, e_ in zip(kappa, e))) % (2*p)
            out.append(dict(p=M, w=t, step=2*p, off=off, grp='T%d' % M, cls=c, mult=a))
    return out

def orbits(p):
    s = [(N-1-r) % p for r in range(p)]; seen = set(); orb = []
    for r in range(p):
        if r in seen: continue
        seen.add(r); seen.add(s[r]); orb.append((r, s[r]))
    return orb

def modsolve(V, y, p):
    """solve V c = y mod p (V square, list of lists); returns None if singular"""
    n = len(V); A = [[x % p for x in row] + [yy % p] for row, yy in zip(V, y)]
    for col in range(n):
        piv = next((r for r in range(col, n) if A[r][col]), None)
        if piv is None: return None
        A[col], A[piv] = A[piv], A[col]; inv = pow(A[col][col], -1, p); A[col] = [(x*inv) % p for x in A[col]]
        for r in range(n):
            if r != col and A[r][col]:
                f = A[r][col]; A[r] = [(x - f*z) % p for x, z in zip(A[r], A[col])]
    return [A[i][n] for i in range(n)]

class Model:
    def __init__(self, key, primes=(17, 19, 23), sideprimes=(17,), log=None, basis='generic'):
        self.key = key; self.primes = primes; self.log = log or (lambda *a: None); self.basis = basis
        t = (2*np.arange(N)-(N-1))/(N-1); Q, _ = np.linalg.qr(npleg.legvander(t, ORD-1))
        rows = [Q[:, k] for k in range(ORD)]; rhs = [0.0]*ORD
        for M, prof in key.items():
            for r in range(M):
                rows.append(np.array([1.0 if j % M == r else 0.0 for j in range(N)])); rhs.append(float(prof[r]))
        A480 = np.array(rows); b = np.array(rhs)
        Ag = A480[:, :H2] + A480[:, ::-1][:, :H2]; Ah = A480[:, :H2] - A480[:, ::-1][:, :H2]
        full = np.hstack([Ag, Ah]); _, R, piv = sla.qr(full.T, pivoting=True, mode='economic')
        d = np.abs(np.diag(R)); rank = int((d > 1e-8*d[0]).sum()); keep = sorted(piv[:rank])
        self.Ag = Ag[keep]; self.Ah = Ah[keep]; self.b = b[keep]; self.nbase = len(keep)
        # walk coordinates
        self.coords = []
        for p in primes:
            if isinstance(p, str) and p[0] in 'SA' and p[1:].isdigit():
                q = int(p[1:])
                for w in mirror_basis(q, 0 if p[0] == 'S' else 1):
                    w480 = np.array([w[j % q] for j in range(N)], float); cg, ch = pair_coeffs(w480)
                    self.coords.append(dict(p=q, w=w, cg=cg, ch=ch, step=2*q, off=q*(int(round(w480.sum())) % 2), grp=p))
                continue
            if p == 'T49':
                for c in block_moment_forms(key):
                    w480 = np.array([c['w'][j % 49] for j in range(N)], float); cg, ch = pair_coeffs(w480)
                    c = dict(c); c.update(cg=cg, ch=ch); self.coords.append(c)
                continue
            if basis == 'dual' or p in (9, 25, 27, 49, 121, 169, 81, 125):
                for w, off in general_basis(p):
                    w480 = np.array([w[j % p] for j in range(N)], float); cg, ch = pair_coeffs(w480)
                    self.coords.append(dict(p=p, w=w, cg=cg, ch=ch, step=2, off=off))
                continue
            for w in (form_basis(p) if basis == 'generic' else mirror_basis(p, 1 if basis == 'anti' else 0)):
                w480 = np.array([w[j % p] for j in range(N)], float); cg, ch = pair_coeffs(w480)
                off = p*(int(round(w480.sum())) % 2)
                self.coords.append(dict(p=p, w=w, cg=cg, ch=ch, step=2*p, off=off))
        # class-pair rows (G_c and H_c) for the side primes
        self.side = {}
        for p in sideprimes:
            orb = orbits(p); cen = next(r for r, s in orb if r == s); j = np.arange(H2)
            G = []; Hh = []
            for (r, s) in orb:
                if r == s:
                    G.append(dict(orb=(r, s), row=(j % p == r).astype(float), t=0, n=csize(p, r)//2, fixed=True))
                else:
                    G.append(dict(orb=(r, s), row=((j % p == r) | (j % p == s)).astype(float), t=centered(r-cen, p), n=csize(p, r), fixed=False))
                    Hh.append(dict(orb=(r, s), row=(j % p == r).astype(float)-(j % p == s).astype(float), t=centered(r-cen, p), n=csize(p, r)))
            self.side[p] = dict(G=G, H=Hh, cen=cen)
        self._build()
        self._order_coords()

    def _build(self):
        Z = np.zeros((0, H2)); I = np.eye(H2)
        blocks = [np.hstack([I, I, I, I]), np.hstack([self.Ag, -self.Ag, self.Ah, -self.Ah])]
        lo = [np.full(H2, -INF), self.b]; hi = [np.ones(H2), self.b]
        self.r_coord = H2 + self.nbase
        C = np.array([np.concatenate([c['cg'], -c['cg'], c['ch'], -c['ch']]) for c in self.coords])
        blocks.append(C); lo.append(np.full(len(self.coords), -INF)); hi.append(np.full(len(self.coords), INF))
        r = self.r_coord + len(self.coords); self.r_side = {}
        for p, sd in self.side.items():
            zG = np.zeros(H2)
            SG = np.array([np.concatenate([g['row'], -g['row'], zG, zG]) for g in sd['G']])
            SH = np.array([np.concatenate([zG, zG, h['row'], -h['row']]) for h in sd['H']])
            self.r_side[p] = (r, r+len(SG)); blocks += [SG, SH]
            lo.append(np.full(len(SG)+len(SH), -INF)); hi.append(np.full(len(SG)+len(SH), INF)); r += len(SG)+len(SH)
        self.r_cap = r
        one = np.ones(H2); zero = np.zeros(H2)
        blocks.append(np.array([np.concatenate([one, one, zero, zero]), np.concatenate([zero, zero, one, one])]))
        lo.append(np.full(2, -INF)); hi.append(np.full(2, INF))
        self.R = np.vstack(blocks); Am = sp.csc_matrix(self.R); n = 4*H2
        lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = Am.shape[0]
        lp.col_cost_ = np.zeros(n); lp.col_lower_ = np.zeros(n); lp.col_upper_ = np.ones(n)
        lp.row_lower_ = np.concatenate(lo); lp.row_upper_ = np.concatenate(hi)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = Am.indptr; lp.a_matrix_.index_ = Am.indices; lp.a_matrix_.value_ = Am.data
        h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('presolve', 'off'); h.passModel(lp)
        self.h = h; self.n = n; self.cols = np.arange(n, dtype=np.int32); self.nlp = 0
        self.pinned = {}          # row index -> value currently pinned
        self.massG = np.concatenate([one, one, zero, zero]); self.massH = np.concatenate([zero, zero, one, one])

    # ---- low level ----
    def solve(self, cost=None, sense=1):
        c = np.zeros(self.n) if cost is None else np.asarray(cost, float)*sense
        self.h.changeColsCost(self.n, self.cols, c); self.h.run(); self.nlp += 1
        st = self.h.getModelStatus()
        if st == highspy.HighsModelStatus.kOptimal: return sense*self.h.getInfo().objective_function_value
        if st == highspy.HighsModelStatus.kInfeasible: return None
        raise RuntimeError('LP status %s' % st)
    def feasible(self): return self.solve() is not None
    def set_pins(self, pins):
        """pins: dict row index -> value; all other previously pinned rows are freed"""
        for r in list(self.pinned):
            if r not in pins: self.h.changeRowBounds(r, -INF, INF); del self.pinned[r]
        for r, v in pins.items():
            if self.pinned.get(r) != v: self.h.changeRowBounds(r, float(v), float(v)); self.pinned[r] = v
    def set_caps(self, capG=None, capH=None):
        self.h.changeRowBounds(self.r_cap, -INF, INF if capG is None else float(capG))
        self.h.changeRowBounds(self.r_cap+1, -INF, INF if capH is None else float(capH))
    def rng_row(self, r):
        lo = self.solve(self.R[r], 1)
        if lo is None: return None
        hi = self.solve(self.R[r], -1)
        return lo, hi
    def masses(self):
        a = self.solve(self.massG, 1)
        if a is None: return None
        return a, self.solve(self.massH, 1), self.solve(self.massG+self.massH, 1)

    # ---- walk coordinates ----
    def _order_coords(self):
        self.set_pins({}); self.set_caps(); wid = []
        for k, c in enumerate(self.coords):
            lo, hi = self.rng_row(self.r_coord+k); wid.append((hi-lo)/2/c['step'])
        self.rootwidth = np.array(wid); order = []
        for c in self.coords: c.setdefault('grp', c['p'])
        for p in self.primes:
            ks = [k for k, c in enumerate(self.coords) if c['grp'] == p]; order += sorted(ks, key=lambda k: wid[k])
        self.order = order      # walk stage s uses coordinate order[s]
        self.Wp = {}
        if self.basis == 'generic':
            for p in self.primes:
                if p in (9, 25, 27, 49, 121, 169, 81, 125) or isinstance(p, str): continue
                ks = [k for k in order if self.coords[k]['grp'] == p]
                M = np.array([self.coords[k]['w'] for k in ks] + [[1]*p], float); self.Wp[p] = (ks, np.linalg.inv(M))
    def value(self, r): return float(self.R[r] @ np.array(self.h.getSolution().col_value))
    def interval(self, r, cands):
        v0 = self.value(r); below = [v for v in cands if v <= v0+1e-9][::-1]; above = [v for v in cands if v > v0+1e-9]; ok = []
        for seq in (below, above):
            for v in seq:
                self.h.changeRowBounds(r, float(v), float(v)); self.pinned[r] = v
                if self.feasible(): ok.append(v)
                else: break
        self.h.changeRowBounds(r, -INF, INF); self.pinned.pop(r, None); return sorted(ok)
    def children(self, s, row):
        k = self.order[s]; r = self.r_coord+k; self.set_pins(self.row_pins(row))
        if not self.feasible(): return []
        c = self.coords[k]; st, off = c['step'], c['off']; v0 = self.value(r)
        lo = math.floor((v0-off)/st)*st+off; cands = [lo+i*st for i in range(-40, 41)]
        return self.interval(r, cands)
    def grid_values(self, k, lo, hi, eps=1e-6):
        c = self.coords[k]; st, c0 = c['step'], c['off']; v = math.ceil((lo-eps-c0)/st)*st+c0; vals = []
        while v <= hi+eps: vals.append(v); v += st
        return vals
    def row_pins(self, row):
        return {self.r_coord+self.order[s]: v for s, v in enumerate(row)}
    def profile(self, p, row):
        """class sums mod p of a row whose mod-p coordinates are all pinned"""
        ks, Minv = self.Wp[p]; pos = {k: s for s, k in enumerate(self.order)}
        vals = np.array([row[pos[k]] for k in ks] + [0.0]); D = Minv @ vals; Di = np.rint(D).astype(int)
        assert np.allclose(D, Di, atol=1e-6), D
        return Di
    def split(self, p, D):
        sd = self.side[p]; a = []; b = []
        for g in sd['G']:
            r, s = g['orb']
            if r == s: assert D[r] % 2 == 0; a.append(int(D[r])//2)
            else: assert (D[r]+D[s]) % 2 == 0; a.append(int(D[r]+D[s])//2); b.append(int(D[r]-D[s])//2)
        return tuple(a), tuple(b)
    def side_pins(self, p, a=None, b=None):
        r0, r1 = self.r_side[p]; pins = {}
        if a is not None: pins.update({r0+i: v for i, v in enumerate(a)})
        if b is not None: pins.update({r1+i: v for i, v in enumerate(b)})
        return pins
    def profile_from_split(self, p, a, b):
        D = [0]*p; q = 0
        for g, av in zip(self.side[p]['G'], a):
            r, s = g['orb']
            if r == s: D[r] = 2*av
            else: D[r] = av + b[q]; D[s] = av - b[q]; q += 1
        return D
    def coord_values(self, p, D):
        """values of the walk coordinates of modulus p (in walk order) for class sums D"""
        ks = [k for k in self.order if self.coords[k]['grp'] == p]
        return [int(round(sum(wc*dc for wc, dc in zip(self.coords[k]['w'], D)))) for k in ks]

    # ---- completions of one side given the other (class-pair sums of one prime) ----
    def completions(self, p, side, other, base_pins=None, limit=100000):
        """all lattice-consistent values of the class-pair sums of `side` ('G' or 'H') mod p that are LP-feasible together with
        the pinned sums `other` of the opposite side (and base_pins).  Returns (list of tuples, number of LPs used)."""
        sd = self.side[p]; r0, r1 = self.r_side[p]; G = sd['G']; Hh = sd['H']; nl0 = self.nlp
        pins0 = dict(base_pins or {})
        if side == 'G':
            pins0.update({r1+i: v for i, v in enumerate(other)}); items = [(r0+i, g) for i, g in enumerate(G)]
            hmap = {h['orb']: v for h, v in zip(Hh, other)}
            degs = list(range(0, p-13, 2))
        else:
            pins0.update({r0+i: v for i, v in enumerate(other)}); items = [(r1+i, h) for i, h in enumerate(Hh)]
            gmap = {g['orb']: v for g, v in zip(G, other)}
            degs = list(range(1, p-13, 2))
        nfree = len(degs)
        nonfixed = [it for it in items if not it[1].get('fixed')]; fixed = [it for it in items if it[1].get('fixed')]
        self.set_pins(pins0); self.set_caps()
        if not self.feasible(): return [], self.nlp-nl0
        wid = {}
        for r, it in nonfixed:
            lo, hi = self.rng_row(r); wid[r] = hi-lo
        nonfixed.sort(key=lambda x: wid[x[0]]); seq = nonfixed + fixed; out = []
        def parity(it):
            if side == 'G': return (it['n'] - hmap[it['orb']]) % 2
            return (it['n'] - gmap[it['orb']]) % 2
        def rec(i, pins, vals, coef):
            if len(out) >= limit: return
            if i == len(seq): out.append(tuple(vals)); return
            r, it = seq[i]; self.set_pins(pins); rr = self.rng_row(r)
            if rr is None: return
            lo, hi = rr; lo = math.ceil(lo-1e-6); hi = math.floor(hi+1e-6); cands = []
            if it.get('fixed'):
                res = (coef[0]*pow(2, -1, p)) % p
                cands = [v for v in range(lo, hi+1) if (v-res) % p == 0]
            elif i < nfree:
                par = parity(it); cands = [v for v in range(lo, hi+1) if (v-par) % 2 == 0]
            else:
                res = sum(c*pow(it['t'] % p, d, p) for c, d in zip(coef, degs)) % p; par = parity(it)
                cands = [v for v in range(lo, hi+1) if (v-res) % p == 0 and (v-par) % 2 == 0]
            for v in cands:
                pins2 = dict(pins); pins2[r] = v; vals2 = vals+[v]; coef2 = coef
                if i == nfree-1:
                    V = [[pow(seq[q][1]['t'] % p, d, p) for d in degs] for q in range(nfree)]
                    coef2 = modsolve(V, vals2, p)
                    if coef2 is None: raise RuntimeError('singular')
                rec(i+1, pins2, vals2, coef2)
        rec(0, pins0, [], None)
        # report in the canonical order of the side's rows
        pos = {r: q for q, (r, it) in enumerate(seq)}
        res = [tuple(v[pos[r]] for r, it in items) for v in out]
        return res, self.nlp-nl0

class FModel:
    """The same relaxation in the 480 sign variables f in [-1,1]^480 (no mass variables): base rows, walk coordinates and
    class-pair rows of a Model.  Zero objective throughout, so that after a change of row bounds the previous basis stays
    dual feasible and the dual simplex restarts from it."""
    def __init__(self, m):
        self.m = m
        def frow(cg, ch): return np.concatenate([(cg+ch)/2, ((cg-ch)/2)[::-1]])
        rows = [frow(m.Ag[i], m.Ah[i]) for i in range(m.nbase)]; lo = list(m.b); hi = list(m.b)
        self.r_coord = len(rows)
        for c in m.coords: rows.append(frow(c['cg'], c['ch'])); lo.append(-INF); hi.append(INF)
        self.r_side = {}; z = np.zeros(H2)
        for p, sd in m.side.items():
            r0 = len(rows)
            for g in sd['G']: rows.append(frow(g['row'], z)); lo.append(-INF); hi.append(INF)
            r1 = len(rows)
            for h in sd['H']: rows.append(frow(z, h['row'])); lo.append(-INF); hi.append(INF)
            self.r_side[p] = (r0, r1)
        self.R = np.array(rows); Am = sp.csc_matrix(self.R)
        lp = highspy.HighsLp(); lp.num_col_ = N; lp.num_row_ = Am.shape[0]
        lp.col_cost_ = np.zeros(N); lp.col_lower_ = -np.ones(N); lp.col_upper_ = np.ones(N)
        lp.row_lower_ = np.array(lo); lp.row_upper_ = np.array(hi)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = Am.indptr; lp.a_matrix_.index_ = Am.indices; lp.a_matrix_.value_ = Am.data
        h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('presolve', 'off')
        h.setOptionValue('solver', 'simplex'); h.setOptionValue('simplex_strategy', 1); h.passModel(lp)
        self.h = h; self.nlp = 0; self.pinned = {}
    def feasible(self):
        self.h.run(); self.nlp += 1; st = self.h.getModelStatus()
        if st == highspy.HighsModelStatus.kOptimal: return True
        if st == highspy.HighsModelStatus.kInfeasible: return False
        raise RuntimeError('LP status %s' % st)
    def set_pins(self, pins):
        for r in list(self.pinned):
            if r not in pins: self.h.changeRowBounds(r, -INF, INF); del self.pinned[r]
        for r, v in pins.items():
            if self.pinned.get(r) != v: self.h.changeRowBounds(r, float(v), float(v)); self.pinned[r] = v
    def pin1(self, r, v): self.h.changeRowBounds(r, float(v), float(v)); self.pinned[r] = v
    def unpin1(self, r): self.h.changeRowBounds(r, -INF, INF); self.pinned.pop(r, None)
    def value(self, r): return float(self.R[r] @ np.array(self.h.getSolution().col_value))
    def row_pins(self, row): return {self.r_coord+self.m.order[s]: v for s, v in enumerate(row)}
    def side_pins(self, p, a=None, b=None):
        r0, r1 = self.r_side[p]; pins = {}
        if a is not None: pins.update({r0+i: v for i, v in enumerate(a)})
        if b is not None: pins.update({r1+i: v for i, v in enumerate(b)})
        return pins
    def interval(self, r, cands):
        """feasible members of the sorted candidate list for row r, given that the current pins are feasible and just solved"""
        v0 = self.value(r); below = [v for v in cands if v <= v0+1e-9][::-1]; above = [v for v in cands if v > v0+1e-9]; ok = []
        for seq in (below, above):
            for v in seq:
                self.pin1(r, v)
                if self.feasible(): ok.append(v)
                else: break
        self.unpin1(r); return sorted(ok)
    def children(self, s, row):
        """grid values of walk coordinate order[s] that are LP-feasible under the pinned row (length s)"""
        k = self.m.order[s]; r = self.r_coord+k; self.set_pins(self.row_pins(row))
        if not self.feasible(): return []
        c = self.m.coords[k]; st, off = c['step'], c['off']; v0 = self.value(r)
        lo = math.floor((v0-off)/st)*st+off; cands = [lo+i*st for i in range(-40, 41)]
        return self.interval(r, cands)
    def completions(self, p, side, other, base_pins=None, limit=100000):
        """all lattice-consistent class-pair sums of `side` mod p that are LP-feasible with the sums `other` of the opposite side"""
        m = self.m; sd = m.side[p]; r0, r1 = self.r_side[p]; G = sd['G']; Hh = sd['H']; nl0 = self.nlp
        pins0 = dict(base_pins or {})
        if side == 'G':
            items = [(r0+i, g) for i, g in enumerate(G)]; degs = list(range(0, p-13, 2)); omap = None
            if other is not None:
                pins0.update({r1+i: v for i, v in enumerate(other)}); omap = {h['orb']: v for h, v in zip(Hh, other)}
        else:
            items = [(r1+i, h) for i, h in enumerate(Hh)]; degs = list(range(1, p-13, 2)); omap = None
            if other is not None:
                pins0.update({r0+i: v for i, v in enumerate(other)}); omap = {g['orb']: v for g, v in zip(G, other)}
        nfree = len(degs)
        nonfixed = [it for it in items if not it[1].get('fixed')]; fixed = [it for it in items if it[1].get('fixed')]
        seq = nonfixed + fixed; out = []
        def cap(it): return it['n'] - (abs(omap.get(it['orb'], 0)) if omap is not None else 0) if not it.get('fixed') else it['n']
        def rec(i, pins, vals, coef):
            if len(out) >= limit: return
            if i == len(seq): out.append(tuple(vals)); return
            r, it = seq[i]; n = cap(it)
            if it.get('fixed'):
                res = (coef[0]*pow(2, -1, p)) % p; cands = [v for v in range(-n, n+1) if (v-res) % p == 0]
            else:
                par = None if omap is None else (it['n'] - omap[it['orb']]) % 2
                if i < nfree: cands = [v for v in range(-n, n+1) if par is None or (v-par) % 2 == 0]
                else:
                    res = sum(c*pow(it['t'] % p, d, p) for c, d in zip(coef, degs)) % p
                    cands = [v for v in range(-n, n+1) if (v-res) % p == 0 and (par is None or (v-par) % 2 == 0)]
            if not cands: return
            self.set_pins(pins)
            if not self.feasible(): return
            for v in self.interval(r, cands):
                pins2 = dict(pins); pins2[r] = v; vals2 = vals+[v]; coef2 = coef
                if i == nfree-1:
                    V = [[pow(seq[q][1]['t'] % p, d, p) for d in degs] for q in range(nfree)]
                    coef2 = modsolve(V, vals2, p)
                    if coef2 is None: raise RuntimeError('singular')
                rec(i+1, pins2, vals2, coef2)
        rec(0, pins0, [], None)
        pos = {r: q for q, (r, it) in enumerate(seq)}
        return [tuple(v[pos[r]] for r, it in items) for v in out], self.nlp-nl0

def sample_walk_f(m, fm, M=300, seed=1, stages=None, analysis=None, tlimit=None, log=print, caps=None, checkpoint=None, track=None, rows0=None, s0=0):
    """as sample_walk, but children are found by feasibility tests in the 480-variable model fm"""
    rng = np.random.default_rng(seed); rows = [()] if rows0 is None else list(rows0); est = float(len(rows)); out = dict(stage=[], est=[], parents=[], children=[], branch=[], prime=[], analysis={})
    K = len(m.order) if stages is None else stages; t0 = time.time(); anc = None
    for s in range(s0, K+1):
        if track is not None and s == track:
            anc = {row: i for i, row in enumerate(rows)}; out['track'] = dict(stage=track, n=len(rows), children={}, sample={})
        if analysis and s in analysis:
            ta = time.time()
            try: out['analysis'][str(s)] = analysis[s](m, fm, rows, rng)
            except Exception as e:
                import traceback; out['analysis'][str(s)] = dict(error=traceback.format_exc()); log('   analysis error: %r' % (e,))
            m.set_pins({}); fm.set_pins({}); m.set_caps(*(caps or (None, None)))
            log('   analysis at stage %d: %.0fs' % (s, time.time()-ta))
        if s == K: break
        children = []; nch = []
        for row in rows:
            vals = fm.children(s, row); nch.append(len(vals)); children += [row+(v,) for v in vals]
        est *= len(children)/len(rows); p = m.coords[m.order[s]]['p']
        if anc is not None:
            cnt = [0]*len(anc)
            for ch in children: cnt[anc[ch[:track]]] += 1
            out['track']['children'][str(s+1)] = cnt
        out['stage'].append(s+1); out['est'].append(est); out['parents'].append(len(rows)); out['children'].append(len(children))
        out['branch'].append(float(np.mean(nch))); out['prime'].append(p)
        log('stage %2d (mod %d) parents %4d children %5d  branching %.3f  est |F| %.4g   %.0fs, %d LPs' % (s+1, p, len(rows), len(children), np.mean(nch), est, time.time()-t0, fm.nlp))
        if checkpoint: checkpoint(out)
        if not children: rows = []; break
        if len(children) > M:
            idx = rng.choice(len(children), M, replace=False); rows = sorted(children[i] for i in idx)
        else: rows = children
        if anc is not None:
            cnt = [0]*len(anc)
            for ch in rows: cnt[anc[ch[:track]]] += 1
            out['track']['sample'][str(s+1)] = cnt
        if tlimit and time.time()-t0 > tlimit: log('time limit'); break
    out['seconds'] = time.time()-t0; out['lps'] = fm.nlp
    if len(rows) <= 200000: out['final_rows'] = [list(r) for r in rows]
    return out

def sample_walk(m, M=300, seed=1, stages=None, analysis=None, tlimit=None, log=print):
    """fixed-size uniform sampling of each stage's frontier.  analysis: dict stage -> function(m, rows, rng) -> json-able"""
    rng = np.random.default_rng(seed); rows = [()]; est = 1.0; out = dict(stage=[], est=[], parents=[], children=[], branch=[], analysis={})
    K = len(m.order) if stages is None else stages; t0 = time.time()
    for s in range(K+1):
        if analysis and s in analysis:
            out['analysis'][str(s)] = analysis[s](m, rows, rng)
            m.set_caps()
        if s == K: break
        k = m.order[s]; r = m.r_coord+k; children = []; nch = []
        for row in rows:
            m.set_pins(m.row_pins(row)); rr = m.rng_row(r)
            if rr is None: nch.append(0); continue
            vals = m.grid_values(k, *rr); nch.append(len(vals)); children += [row+(v,) for v in vals]
        est *= len(children)/len(rows)
        out['stage'].append(s+1); out['est'].append(est); out['parents'].append(len(rows)); out['children'].append(len(children))
        out['branch'].append(float(np.mean(nch)))
        log('stage %2d (mod %d) parents %4d children %5d  branching %.3f  est |F| %.4g   %.0fs, %d LPs' % (s+1, m.coords[k]['p'], len(rows), len(children), np.mean(nch), est, time.time()-t0, m.nlp))
        if not children: break
        if len(children) > M:
            idx = rng.choice(len(children), M, replace=False); rows = [children[i] for i in idx]
        else: rows = children
        if tlimit and time.time()-t0 > tlimit: log('time limit'); break
    return out

def mass_all(caps=()):
    """joint-LP minimal masses for every sampled row, in the order of the sample"""
    def f(m, fm, rows, rng):
        res = []
        for row in rows:
            m.set_caps(); m.set_pins(m.row_pins(row)); ms = m.masses()
            res.append(None if ms is None else dict(mG=ms[0], mH=ms[1], mT=ms[2]))
        ab = None
        if 17 in m.Wp and len(rows) and len(rows[0]) >= 16:
            ab = []
            for row in rows:
                a, b = m.split(17, m.profile(17, row)); ab.append([[int(x) for x in a], [int(x) for x in b]])
        return dict(kind='mass_all', rows=res, ab=ab)
    return f

def mass_analysis(caps, nmax=100):
    """for a uniform subsample of the stage's sampled rows: joint-LP minima of |g|_1, |h|_1 and |g|_1+|h|_1, and LP feasibility under caps"""
    def f(m, fm, rows, rng):
        idx = rng.choice(len(rows), min(nmax, len(rows)), replace=False); res = []
        for i in idx:
            m.set_caps(); m.set_pins(m.row_pins(rows[i])); ms = m.masses()
            if ms is None: continue
            surv = []
            for (cg, ch) in caps:
                m.set_caps(cg, ch); surv.append(bool(m.feasible()))
            m.set_caps(); res.append(dict(mG=ms[0], mH=ms[1], mT=ms[2], surv=surv))
        return dict(kind='mass', caps=caps, rows=res, nsample=len(rows))
    return f

def z_analysis(p, nmax=60, ncross=200, nmassA=20, limB=0):
    """at the stage where all mod-p coordinates are pinned: split each sampled row's mod-p profile into the class-pair sums
    a (symmetric part) and b (antisymmetric part); count the G-profiles compatible with b and the H-profiles compatible with a
    (other moduli free); one-sided and joint minimal masses; LP feasibility of crossed pairs (a_i, b_j)."""
    def f(m, fm, rows, rng):
        idx = rng.choice(len(rows), min(nmax, len(rows)), replace=False); res = []
        for i in idx:
            row = rows[i]; D = m.profile(p, row); a, b = m.split(p, D)
            A, nl = fm.completions(p, 'G', b); Bc, nl2 = fm.completions(p, 'H', a, limit=limB) if limB else ([], 0)
            m.set_caps(); m.set_pins(m.side_pins(p, a=a)); mGa = m.solve(m.massG, 1)
            m.set_pins(m.side_pins(p, b=b)); mHb = m.solve(m.massH, 1)
            m.set_pins(m.side_pins(p, a=a, b=b)); mj = m.masses()
            massA = []
            for a2 in A[:nmassA]:
                m.set_pins(m.side_pins(p, a=a2)); massA.append(m.solve(m.massG, 1))
            res.append(dict(a=[int(x) for x in a], b=[int(x) for x in b], nA=len(A), nB=len(Bc), A=[[int(x) for x in t] for t in A[:200]],
                            mGa=mGa, mHb=mHb, mG=mj[0], mH=mj[1], mT=mj[2], massA=massA, lps=nl+nl2, lpsA=nl, B_truncated=bool(limB) and len(Bc) >= limB, a_in_A=tuple(a) in set(A)))
        cross = []
        if len(res) >= 2:
            for _ in range(ncross):
                i, j = rng.choice(len(res), 2, replace=False); a = res[i]['a']; b = res[j]['b']
                fm.set_pins(fm.side_pins(p, a=a, b=b)); feas = fm.feasible(); mT = None
                if feas:
                    m.set_pins(m.side_pins(p, a=a, b=b)); mT = m.solve(m.massG+m.massH, 1)
                cross.append(dict(i=int(i), j=int(j), feas=bool(feas), mGa=res[i]['mGa'], mHb=res[j]['mHb'], mT=mT))
        allab = []
        for row in rows:
            a, b = m.split(p, m.profile(p, row)); allab.append([[int(x) for x in a], [int(x) for x in b]])
        return dict(kind='z', p=p, rows=res, cross=cross, nsample=len(rows), allab=allab)
    return f

def run_key(name, key, M=300, seed=1, mass_stages=(4, 8, 12, 16, 20, 25, 30, 34, 40, 46, 52, 56), caps=((136, 218), (None, 200), (68, None), (68, 200)),
            zstage=True, outdir='.', nz=60, stages=None, tlimit=None, basis='generic', walkcaps=None, pairwalk=False, nmass=100, primes=(17, 19, 23), tagx=''):
    """walkcaps=(capG, capH): run the walk itself under L1 caps on the symmetric and antisymmetric parts (needs the pair model)."""
    tag = name + tagx + ('' if basis == 'generic' else '_'+basis) + ('' if not walkcaps else '_cap%s_%s' % walkcaps)
    path = '%s/walk_%s_M%d_s%d.json' % (outdir, tag, M, seed); lines = []
    def log(*a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)
    m = Model(key, log=log, basis=basis, primes=primes, sideprimes=((17,) if 17 in primes else ())); fm = m if (walkcaps or pairwalk) else FModel(m)
    m.set_pins({}); log('key', tag, 'root masses G,H,total:', [round(x, 2) for x in m.masses()])
    for p in m.primes:
        ks = [k for k in m.order if m.coords[k]['grp'] == p]
        log('group', p, 'coordinates', len(ks), 'root half-widths in grid steps:', [round(float(m.rootwidth[k]), 2) for k in ks])
    an = {}
    ma = mass_analysis([list(c) for c in caps], nmax=nmass)
    for s in mass_stages: an[s] = ma
    if zstage and basis == 'generic' and primes[0] == 17:
        za = z_analysis(17, nmax=nz)
        def both(m_, fm_, rows, rng, ma=ma, za=za):
            return dict(mass=ma(m_, fm_, rows, rng), z=za(m_, FModel(m_) if fm_ is m_ else fm_, rows, rng))
        an[16] = both
    meta = dict(key={str(k): list(v) for k, v in key.items()}, name=tag, M=M, seed=seed, basis=basis, walkcaps=walkcaps,
                rootwidth=[float(x) for x in m.rootwidth], order=[int(k) for k in m.order], primes=[str(m.coords[k]['grp']) for k in m.order])
    def checkpoint(out):
        d = dict(out); d.update(meta); d['log'] = lines; json.dump(d, open(path, 'w'))
    if walkcaps: m.set_caps(*walkcaps)
    out = sample_walk_f(m, fm, M=M, seed=seed, stages=stages, analysis=an, tlimit=tlimit, log=log, caps=walkcaps, checkpoint=checkpoint)
    out.update(meta); out['log'] = lines
    json.dump(out, open(path, 'w')); log('saved', path)
    return out
