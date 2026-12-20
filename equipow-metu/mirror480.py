
"""mirror480: experiments on the mirror (symmetric/antisymmetric) decomposition of a hypothetical 480:13 sequence.
f = g + h on mirror pairs j <-> 479-j:  f_j = g_j + h_j, f_{479-j} = g_j - h_j, (g_j,h_j) in {(+-1,0),(0,+-1)}.
G (symmetric part) has even centered moments 0..12 = 0; H (antisymmetric part) has odd centered moments 1..11 = 0."""
import math, time, numpy as np, highspy
from math import gcd
from numpy.polynomial import legendre as npleg
from flint import fmpz_mat
INF = highspy.kHighsInf
N, ORD = 480, 13
H2 = N // 2

def size(M, r, n=N): return len(range(r, n, M))
def centered(x, p):
    x %= p
    return x - p if x > p // 2 else x

# ---------- residue lattices and profiles ----------
def generator(m, e):
    g = [1]
    for _ in range(m): g = [(g[i-1] if i > 0 else 0) - (g[i] if i < len(g) else 0) for i in range(len(g)+1)]
    for _ in range(e): g = [(g[i-1] if i > 0 else 0) + (g[i] if i < len(g) else 0) for i in range(len(g)+1)]
    return g
def reduced(poly, M):
    out = [0]*M
    for i, c in enumerate(poly): out[i % M] += c
    return out
def hnf_rows(vs):
    vs = [list(v) for v in vs if any(v)]; M = len(vs[0]); basis = []
    for c in reversed(range(M)):
        while True:
            live = [v for v in vs if v[c]]
            if len(live) <= 1: break
            pivot = min(live, key=lambda v: abs(v[c]))
            for v in live:
                if v is not pivot:
                    q = v[c] // pivot[c]
                    if q:
                        for i in range(M): v[i] -= q*pivot[i]
        live = [v for v in vs if v[c]]
        if live:
            v = live[0]; vs = [w for w in vs if w is not v]
            basis.append((c, [-x for x in v] if v[c] < 0 else v))
    basis.reverse(); return basis
def reduce_basis(B):
    B = [(c, list(b)) for c, b in B]
    for i in range(len(B)):
        c, b = B[i]
        for k in range(i-1, -1, -1):
            ck, bk = B[k]; q = b[ck] // bk[ck]; r = b[ck] - q*bk[ck]
            if r*2 > bk[ck]: q += 1
            if q:
                for t in range(len(b)): b[t] -= q*bk[t]
    return B
_L = {}
def lattice_red(M, m=ORD, e=1):
    if (M, m, e) not in _L:
        g = reduced(generator(m, e), M)
        _L[(M, m, e)] = reduce_basis(hnf_rows([[g[(r-s) % M] for r in range(M)] for s in range(M)]))
    return _L[(M, m, e)]
def profiles(M, extra=None, parity=True, m=ORD, e=1):
    B = lattice_red(M, m, e); sz = [size(M, r) for r in range(M)]; out = []; order = list(reversed(B))
    def rec(k, v):
        if k == len(order):
            for r in range(M):
                if abs(v[r]) > sz[r] or (parity and (v[r]-sz[r]) % 2): return
            if extra is None or extra(v): out.append(tuple(v))
            return
        c, b = order[k]; p = b[c]; lo = -((sz[c]+v[c])//p); hi = (sz[c]-v[c])//p
        for t in range(lo, hi+1):
            val = v[c]+t*p
            if parity and (val-sz[c]) % 2: continue
            rec(k+1, [v[i]+t*b[i] for i in range(M)] if t else v)
    rec(0, [0]*M); return out

def sigma_map(M): return [(N-1-r) % M for r in range(M)]
def orbits(M):
    s = sigma_map(M); seen = set(); orb = []
    for r in range(M):
        if r in seen: continue
        seen.add(r); seen.add(s[r]); orb.append((r, s[r]))
    return orb
def side_pins_from_case(pins):
    pg = {}; ph = {}
    for M, v in pins.items():
        dg = {}; dh = {}
        for (r, s) in orbits(M):
            dg[r] = (v[r]+v[s])//2
            if r != s: dh[r] = (v[r]-v[s])//2
        pg[M] = dg; ph[M] = dh
    return pg, ph

# ---------- forms ----------
def form_lattice_basis(p, parity, cen):
    degs = [k for k in range(0, ORD) if parity is None or k % 2 == parity]; rows = []
    for k in degs: rows.append([centered(pow((r-cen) % p, k, p), p) for r in range(p)])
    s = [(2*cen-r) % p for r in range(p)]; seen = set()
    for r in range(p):
        if r in seen: continue
        seen.add(r); seen.add(s[r])
        if parity == 0:
            v = [0]*p; v[r] += p
            if s[r] != r: v[s[r]] += p
            rows.append(v)
        elif parity == 1:
            if s[r] == r: continue
            v = [0]*p; v[r] += p; v[s[r]] -= p; rows.append(v)
    return rows
def short_forms(p, parity, nkeep=40):
    cen = ((N-1)*pow(2, -1, p)) % p
    Lr = fmpz_mat(form_lattice_basis(p, parity, cen)).lll()
    vecs = [[int(Lr[i, j]) for j in range(p)] for i in range(Lr.nrows())]; vecs = [v for v in vecs if any(v)]
    out = {}
    def add(v):
        if all(x % p == v[0] % p for x in v): return
        g = 0
        for x in v: g = gcd(g, abs(x))
        v = tuple(x//g for x in v); sgn = next(1 if x > 0 else -1 for x in v if x); v = tuple(sgn*x for x in v)
        out[v] = sum(x*x for x in v)
    for v in vecs: add(v)
    nb = len(vecs)
    for i in range(nb):
        for j in range(i+1, nb):
            add([a+b for a, b in zip(vecs[i], vecs[j])]); add([a-b for a, b in zip(vecs[i], vecs[j])])
    return sorted(out, key=lambda v: out[v])[:nkeep]

# ---------- one-sided constraint rows over mirror pairs ----------
def side_rows(side, sidepins):
    """rows over pair variables x_j (j=0..239): moments of the side's parity (orthonormalised), then class-sum rows with integer pins."""
    j = np.arange(H2); t = (2*j-(N-1))/(N-1)
    degs = list(range(0, ORD, 2)) if side == 'G' else list(range(1, ORD, 2))
    Q, _ = np.linalg.qr(npleg.legvander(t, max(degs))[:, degs])
    rows = [Q.T]; rhs = [np.zeros(len(degs))]; sgn = 1 if side == 'G' else -1
    for M, d in sidepins.items():
        for r, val in d.items():
            row = np.array([(1 if jj % M == r else 0)+sgn*(1 if (N-1-jj) % M == r else 0) for jj in range(H2)], float)
            rows.append(row[None, :]); rhs.append(np.array([float(val)]))
    A = np.vstack(rows); b = np.concatenate(rhs)
    keep = []; cur = np.zeros((0, H2))
    for i in range(A.shape[0]):
        test = np.vstack([cur, A[i]])
        if np.linalg.matrix_rank(test, tol=1e-8) > cur.shape[0]: keep.append(i); cur = test
    return A[keep], b[keep]
def form_row_side(side, p, w):
    sgn = 1 if side == 'G' else -1
    return np.array([w[jj % p]+sgn*w[(N-1-jj) % p] for jj in range(H2)], float)

class SideLP:
    """LP over x = xp - xm, xp,xm in [0,1]^240, base equalities, free form rows (pinned on demand), optional L1 budget sum(xp+xm) <= cap."""
    def __init__(self, side, sidepins, forms, cap=None, cap_weights=None, extra_rows=None):
        self.side = side; self.forms = forms
        A, b = side_rows(side, sidepins)
        if extra_rows is not None:
            A = np.vstack([A, extra_rows]); b = np.concatenate([b, np.zeros(len(extra_rows))])
        self.nbase = A.shape[0]
        FR = np.array([form_row_side(side, p, w) for p, w in forms]) if forms else np.zeros((0, H2)); self.FR = FR
        self.cw = np.ones(H2) if cap_weights is None else np.asarray(cap_weights, float)
        rows = [np.hstack([A, -A]), np.hstack([FR, -FR])]; lo = [b, np.full(len(forms), -INF)]; hi = [b, np.full(len(forms), INF)]
        self.caprow = None
        if cap is not None:
            rows.append(np.concatenate([self.cw, self.cw])[None, :]); lo.append(np.array([-INF])); hi.append(np.array([float(cap)])); self.caprow = self.nbase+len(forms)
        import scipy.sparse as sp
        Am = sp.csc_matrix(np.vstack(rows)); n = 2*H2
        lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = Am.shape[0]
        lp.col_cost_ = np.zeros(n); lp.col_lower_ = np.zeros(n); lp.col_upper_ = np.ones(n)
        lp.row_lower_ = np.concatenate(lo); lp.row_upper_ = np.concatenate(hi)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = Am.indptr; lp.a_matrix_.index_ = Am.indices; lp.a_matrix_.value_ = Am.data
        h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('presolve', 'off'); h.passModel(lp)
        self.h = h; self.nlp = 0; self.n = n
        self.grid = [(2*p, 0) for p, w in forms]      # (anti)symmetric forms: values in 2p Z
        self.cols = np.arange(n, dtype=np.int32)
    def set_cap(self, cap): self.h.changeRowBounds(self.caprow, -INF, float(cap))
    def pin(self, k, v): self.h.changeRowBounds(self.nbase+k, float(v), float(v))
    def unpin(self, k): self.h.changeRowBounds(self.nbase+k, -INF, INF)
    def solve(self, cost=None, sense=1):
        c = np.zeros(self.n) if cost is None else np.asarray(cost, float)*sense
        self.h.changeColsCost(self.n, self.cols, c); self.h.run(); self.nlp += 1
        st = self.h.getModelStatus()
        if st == highspy.HighsModelStatus.kOptimal: return sense*self.h.getInfo().objective_function_value
        if st == highspy.HighsModelStatus.kInfeasible: return None
        raise RuntimeError('LP status %s' % st)
    def feasible(self): return self.solve() is not None
    def minmass(self, weights=None):
        w = self.cw if weights is None else np.asarray(weights, float)
        return self.solve(np.concatenate([w, w]), 1)
    def rng(self, k):
        row = np.concatenate([self.FR[k], -self.FR[k]])
        lo = self.solve(row, 1)
        if lo is None: return None
        hi = self.solve(row, -1)
        return lo, hi
    def grid_values(self, k, lo, hi, eps=1e-6):
        st, c0 = self.grid[k]; v = math.ceil((lo-eps-c0)/st)*st+c0; vals = []
        while v <= hi+eps: vals.append(v); v += st
        return vals

class Tree:
    """Depth-first form tree on a SideLP.  Counts nodes; a node is closed when the LP is infeasible or some form has no grid value in its range."""
    def __init__(self, lp, scan=8, node_limit=10**7, time_limit=1e9, sym_break=False):
        self.lp = lp; self.scan = scan; self.nodes = 0; self.closed = 0; self.open = 0; self.maxdepth = 0
        self.node_limit = node_limit; self.t0 = time.time(); self.time_limit = time_limit; self.aborted = False; self.sym_break = sym_break
        self.open_examples = []
    def run(self):
        self.rec({}, {}, 0, True); return self
    def rec(self, pinned, hint, depth, symmetric_node):
        """pinned: dict k->v (already applied to the LP by the caller); hint: dict k->number of grid values at the parent."""
        lp = self.lp
        if self.nodes >= self.node_limit or time.time()-self.t0 > self.time_limit: self.aborted = True; return
        self.nodes += 1; self.maxdepth = max(self.maxdepth, depth)
        fixed_here = []
        def undo():
            for k in fixed_here: lp.unpin(k); del pinned[k]
        if not lp.feasible(): self.closed += 1; return
        cand = [k for k in range(len(lp.forms)) if k not in pinned]
        cand.sort(key=lambda k: hint.get(k, 99))
        best = None; newhint = dict(hint); tested = 0; i = 0
        while i < len(cand):
            k = cand[i]; i += 1
            if k in pinned: continue
            if tested >= self.scan and best is not None and hint.get(k, 99) > 2: break
            r = lp.rng(k); tested += 1
            if r is None: self.closed += 1; undo(); return
            vals = lp.grid_values(k, *r); newhint[k] = len(vals)
            if len(vals) == 0: self.closed += 1; undo(); return
            if len(vals) == 1:
                lp.pin(k, vals[0]); pinned[k] = vals[0]; fixed_here.append(k)
                if not lp.feasible(): self.closed += 1; undo(); return
                continue
            if best is None or len(vals) < len(best[1]): best = (k, vals)
        if best is None:
            # every form pinned, still feasible
            self.open += 1
            if len(self.open_examples) < 20: self.open_examples.append(dict(pinned))
            undo(); return
        k, vals = best
        if self.sym_break and symmetric_node:
            vals = [v for v in vals if v >= 0]
        for v in vals:
            lp.pin(k, v); pinned[k] = v
            self.rec(pinned, newhint, depth+1, symmetric_node and v == 0)
            lp.unpin(k); del pinned[k]
            if self.aborted: break
        undo()


def knuth_dive(lp, rng, scan=8, maxdepth=400):
    """One random dive (Knuth's estimator).  Returns (estimated node count, estimated closed leaves, estimated open leaves, depth).
    At each split a child is chosen uniformly; the weight multiplies by the number of children."""
    pinned = {}; hint = {}; w = 1.0; est = 0.0; est_closed = 0.0; est_open = 0.0; depth = 0
    try:
        while True:
            est += w
            if not lp.feasible(): est_closed += w; break
            cand = [k for k in range(len(lp.forms)) if k not in pinned]; cand.sort(key=lambda k: hint.get(k, 99))
            best = None; tested = 0; closed = False
            for k in cand:
                if k in pinned: continue
                if tested >= scan and best is not None and hint.get(k, 99) > 2: break
                r = lp.rng(k); tested += 1
                if r is None: closed = True; break
                vals = lp.grid_values(k, *r); hint[k] = len(vals)
                if len(vals) == 0: closed = True; break
                if len(vals) == 1:
                    lp.pin(k, vals[0]); pinned[k] = vals[0]
                    if not lp.feasible(): closed = True; break
                    continue
                if best is None or len(vals) < len(best[1]): best = (k, vals)
            if closed: est_closed += w; break
            if best is None: est_open += w; break
            k, vals = best
            v = vals[int(rng.integers(len(vals)))]; w *= len(vals)
            lp.pin(k, v); pinned[k] = v; depth += 1
            if depth >= maxdepth: est_open += w; break
    finally:
        for k in list(pinned): lp.unpin(k)
    return est, est_closed, est_open, depth

def knuth(lp, ndives, seed=0, scan=8, time_limit=1e9):
    rng = np.random.default_rng(seed); t0 = time.time(); E = []; C = []; O = []; D = []
    for i in range(ndives):
        e, c, o, d = knuth_dive(lp, rng, scan=scan); E.append(e); C.append(c); O.append(o); D.append(d)
        if time.time()-t0 > time_limit: break
    E = np.array(E); O = np.array(O)
    return dict(dives=len(E), nodes_mean=float(E.mean()), nodes_se=float(E.std(ddof=1)/math.sqrt(len(E))) if len(E) > 1 else float('nan'),
                open_mean=float(O.mean()), depth_mean=float(np.mean(D)), nodes_median=float(np.median(E)), top_share=float(E.max()/E.sum()), seconds=time.time()-t0)


class JointMirrorLP:
    """Joint LP in mirror variables (gp,gm,hp,hm) in [0,1]^240 each, with pair capacity gp+gm+hp+hm <= 1,
    G rows on gp-gm, H rows on hp-hm, symmetric forms (act on g), antisymmetric forms (act on h), and optional L1 caps on g and h."""
    def __init__(self, pins, gforms, hforms, extraG=None):
        import scipy.sparse as sp
        pg, ph = side_pins_from_case(pins)
        AG, bG = side_rows('G', pg); AH, bH = side_rows('H', ph)
        if extraG is not None:
            AG = np.vstack([AG, extraG]); bG = np.concatenate([bG, np.zeros(len(extraG))])
        FG = np.array([form_row_side('G', p, w) for p, w in gforms]) if gforms else np.zeros((0, H2))
        FH = np.array([form_row_side('H', p, w) for p, w in hforms]) if hforms else np.zeros((0, H2))
        self.forms = [('G', p, w) for p, w in gforms]+[('H', p, w) for p, w in hforms]
        Z = lambda r: np.zeros((r, H2))
        blocks = [np.hstack([AG, -AG, Z(len(AG)), Z(len(AG))]), np.hstack([Z(len(AH)), Z(len(AH)), AH, -AH]),
                  np.hstack([FG, -FG, Z(len(FG)), Z(len(FG))]), np.hstack([Z(len(FH)), Z(len(FH)), FH, -FH])]
        self.nbase = len(AG)+len(AH); nf = len(FG)+len(FH)
        self.FR = np.vstack([blocks[2], blocks[3]])
        I = np.eye(H2)
        capblock = np.hstack([I, I, I, I])
        capG = np.concatenate([np.ones(2*H2), np.zeros(2*H2)])[None, :]; capH = np.concatenate([np.zeros(2*H2), np.ones(2*H2)])[None, :]
        A = sp.csc_matrix(np.vstack(blocks+[capblock, capG, capH]))
        lo = np.concatenate([bG, bH, np.full(nf, -INF), np.full(H2, -INF), [-INF, -INF]])
        hi = np.concatenate([bG, bH, np.full(nf, INF), np.ones(H2), [INF, INF]])
        self.rowG = self.nbase+nf+H2; self.rowH = self.rowG+1
        n = 4*H2
        lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = A.shape[0]
        lp.col_cost_ = np.zeros(n); lp.col_lower_ = np.zeros(n); lp.col_upper_ = np.ones(n)
        lp.row_lower_ = lo; lp.row_upper_ = hi
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = A.indptr; lp.a_matrix_.index_ = A.indices; lp.a_matrix_.value_ = A.data
        h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('presolve', 'off'); h.passModel(lp)
        self.h = h; self.nlp = 0; self.n = n; self.cols = np.arange(n, dtype=np.int32)
        self.grid = [(2*p, 0) for (_, p, w) in self.forms]
    def add_cap(self, side, weights, bound):
        """append a row  sum_j weights_j |x_j| <= bound  for x = g ('G') or h ('H'); returns its row index (so it can be relaxed with set_row)."""
        w = np.asarray(weights, float); z = np.zeros(2*H2)
        row = np.concatenate([w, w, z]) if side == 'G' else np.concatenate([z, w, w])
        idx = np.nonzero(row)[0].astype(np.int32)
        self.h.addRow(-INF, float(bound), len(idx), idx, row[idx])
        self.nrows_extra = getattr(self, 'nrows_extra', 0)+1
        return self.h.getNumRow()-1
    def set_row(self, r, bound): self.h.changeRowBounds(r, -INF, INF if bound is None else float(bound))
    def set_caps(self, capG=None, capH=None):
        self.h.changeRowBounds(self.rowG, -INF, INF if capG is None else float(capG))
        self.h.changeRowBounds(self.rowH, -INF, INF if capH is None else float(capH))
    def pin(self, k, v): self.h.changeRowBounds(self.nbase+k, float(v), float(v))
    def unpin(self, k): self.h.changeRowBounds(self.nbase+k, -INF, INF)
    def solve(self, cost=None, sense=1):
        c = np.zeros(self.n) if cost is None else np.asarray(cost, float)*sense
        self.h.changeColsCost(self.n, self.cols, c); self.h.run(); self.nlp += 1
        st = self.h.getModelStatus()
        if st == highspy.HighsModelStatus.kOptimal: return sense*self.h.getInfo().objective_function_value
        if st == highspy.HighsModelStatus.kInfeasible: return None
        raise RuntimeError('LP status %s' % st)
    def feasible(self): return self.solve() is not None
    def masses(self):
        cg = np.concatenate([np.ones(2*H2), np.zeros(2*H2)]); ch = np.concatenate([np.zeros(2*H2), np.ones(2*H2)])
        return self.solve(cg, 1), self.solve(ch, 1), self.solve(cg+ch, 1)
    def rng(self, k):
        lo = self.solve(self.FR[k], 1)
        if lo is None: return None
        hi = self.solve(self.FR[k], -1)
        return lo, hi
    def grid_values(self, k, lo, hi, eps=1e-6):
        st, c0 = self.grid[k]; v = math.ceil((lo-eps-c0)/st)*st+c0; vals = []
        while v <= hi+eps: vals.append(v); v += st
        return vals

def knuth_dive_paired(lp, rng, caps_list, scan=8, maxdepth=400):
    """One Knuth dive in the tree WITHOUT caps; along the way, for each caps pair in caps_list, record until which point the node stays feasible WITH those caps.
    Returns est_nodes (uncut), and for each caps pair the estimated node count of the static subtree that survives the caps."""
    pinned = {}; hint = {}; w = 1.0; est = 0.0; depth = 0
    alive = [True]*len(caps_list); est_c = [0.0]*len(caps_list)
    try:
        while True:
            lp.set_caps(None, None)
            feas = lp.feasible()
            est += w
            # capped feasibility at this node
            for i, (cg, ch) in enumerate(caps_list):
                if alive[i]:
                    est_c[i] += w
                    lp.set_caps(cg, ch)
                    if not lp.feasible(): alive[i] = False
            lp.set_caps(None, None)
            if not feas: break
            cand = [k for k in range(len(lp.forms)) if k not in pinned]; cand.sort(key=lambda k: hint.get(k, 99))
            best = None; tested = 0; closed = False
            for k in cand:
                if k in pinned: continue
                if tested >= scan and best is not None and hint.get(k, 99) > 2: break
                r = lp.rng(k); tested += 1
                if r is None: closed = True; break
                vals = lp.grid_values(k, *r); hint[k] = len(vals)
                if len(vals) == 0: closed = True; break
                if len(vals) == 1:
                    lp.pin(k, vals[0]); pinned[k] = vals[0]
                    if not lp.feasible(): closed = True; break
                    continue
                if best is None or len(vals) < len(best[1]): best = (k, vals)
            if closed or best is None: break
            k, vals = best
            v = vals[int(rng.integers(len(vals)))]; w *= len(vals)
            lp.pin(k, v); pinned[k] = v; depth += 1
            if depth >= maxdepth: break
    finally:
        for k in list(pinned): lp.unpin(k)
        lp.set_caps(None, None)
    return est, est_c, depth
