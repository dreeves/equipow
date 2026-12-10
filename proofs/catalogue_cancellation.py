"""Check the atomic hypotheses of index.html#catalogue-cancellation, using only Python 3."""
from collections import defaultdict
from functools import cache
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from firstdensity import base_blocks
from pow2rate import catalogue, champion, chart


@cache
def codes():
    """All explicit first-half codes, retaining different sign sequences at the same length and order."""
    data = chart('mstar')
    rows = dict(enumerate(data['cols'], 1)) | {n: row for n, *row in data['past']}
    by_order = defaultdict(set)
    for n, h, _ in data['examples']:
        by_order[n, rows[n][0]].add(h)
    root = Path(__file__).resolve().parents[1]
    for n,u,_,reason,_ in data['past']:
        if reason[0] == 'file':
            by_order[n,u].add((root/reason[2]).read_text().strip())
    page = (root/'index.html').read_text()
    for n, u, h in re.findall(r'<code id="(\d+):(\d+)">([A-F0-9]+)</code>', page):
        by_order[int(n), int(u)].add(h)
    return by_order


def atoms():
    # The other chart entries are formal joins and products checked by base_blocks().
    return set(base_blocks()) | codes().keys()


def projection_norms():
    """N(F(z)) at a primitive cube root z, obtained from signs in the three classes."""
    norms = {}
    for (n,u), values in codes().items():
        found = set()
        for h in values:
            bits = f'{int(h,16):0{4*len(h)}b}'[:n//2]
            assert 2*len(bits) == n
            half = [2*bits[r::3].count('1')-len(bits[r::3]) for r in range(3)]
            D = [half[r]+(-1)**u*half[(n-1-r)%3] for r in range(3)]
            assert sum(D)==0
            a, b = D[0]-D[2], D[1]-D[2]
            found.add(a*a-a*b+b*b)
        norms[n,u] = found
    assert set(norms)==atoms()
    return norms


@cache
def leading():
    """The residues modulo 3 of the leading coefficient c_u = [y^u]F(1+y), the sum of s_i C(i,u), over the codes at
    each n:u, from the full signs."""
    found = {}
    for (n,u), values in codes().items():
        found[n,u] = set()
        for h in values:
            half = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
            signs = half + [(-1)**u*x for x in reversed(half)]
            assert len(signs)==n
            found[n,u].add(sum(s*comb(i,u) for i,s in enumerate(signs))%3)
    return found


def below_two(leads, norms):
    """The facts at every atom that give the page's theorem and bound with any 1 < B < 2 in place of A, for a
    construction whose atoms of length prime to 3 all have n >= B^u. They name no champion. leads is leading()'s
    table and norms projection_norms()'s."""
    assert set(leads)==set(norms)
    for (n,u), found in norms.items():
        # The one branch: the page's statement treats lengths prime to 3 and lengths divisible by 3 apart.
        if n%3:
            assert 0 not in leads[n,u], (n,u)             # c_u is a unit modulo 3
            assert found == {3**u}, (n,u)                 # |F(z)|^2 = 3^u: at most n^2 (3/B^2)^u when n >= B^u
        else:
            assert n >= 2**u or leads[n,u] == {0}, (n,u)  # 3 | c_u below 2^u, so below B^u
            assert max(found)*4**u <= n*n*3**u, (n,u)     # |F(z)| <= n (sqrt 3 / 2)^u, below n (sqrt 3 / B)^u


def check():
    """With A = N^(1/M) for the catalogue's champion N:M, the two facts of the page at every atom, and the leading
    coefficient modulo 3 at the atoms that need a direct check; and below_two()'s facts, for any constant."""
    leads = leading()
    below_two(leads, projection_norms())
    N, M = champion(catalogue())
    for (n,u), norms in projection_norms().items():
        assert max(norms)**M * N**(2*u) <= (n*n*3**u)**M, (n,u)
    exceptional = {}
    for n,u in atoms():
        if n**M < N**u:
            assert n%6 == 0 and n*n < 4*3**u, (n,u)
        if n%3 and n**M < N**(u+1):
            assert N**u <= n**M, (n,u)
            if ((n+2)//3)**2 >= 3**u:
                assert leads.get((n,u)), (n,u)
                for c in leads[n,u]:
                    assert c, (n,u)
                    exceptional[n] = c
    # sqrt(3) < A and A^4 < 18: the bounds of the multilift paragraph.
    assert 3**M < N**2 and N**4 < 18**M
    return exceptional


if __name__ == '__main__':
    print(sorted(check().items()))
