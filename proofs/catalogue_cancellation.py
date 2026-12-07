"""Check the atomic hypotheses of index.html#catalogue-cancellation, using only Python 3."""
from collections import defaultdict
from functools import cache
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from firstdensity import base_blocks
from pow2rate import POST_7360, chart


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
    # POST_7360 witnesses are checked under the live 20288:17 norm bound in proofs/pow2_20288.py.
    return set(base_blocks()) | (codes().keys() - POST_7360)


def projection_norms():
    """N(F(z)) at a primitive cube root z, obtained from signs in the three classes."""
    norms = {}
    for (n,u), values in codes().items():
        if (n,u) in POST_7360:
            continue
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


def check():
    for (n,u), norms in projection_norms().items():
        assert max(norms)**15 * 7360**(2*u) <= (n*n*3**u)**15, (n,u)
    exceptional = {}
    for n,u in atoms():
        if n**15 < 7360**u:
            assert n%6 == 0 and n*n < 4*3**u, (n,u)
        if n%3 and n**15 < 7360**(u+1):
            assert 7360**u <= n**15, (n,u)
            if ((n+2)//3)**2 >= 3**u:
                half_codes = codes().get((n,u))
                assert half_codes, (n,u)
                for h in half_codes:
                    half = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
                    signs = half + [(-1)**u*x for x in reversed(half)]
                    assert len(signs)==n
                    c = sum(s*comb(i,u) for i,s in enumerate(signs))%3
                    assert c, (n,u)
                    exceptional[n] = c
    return exceptional


if __name__ == '__main__':
    print(sorted(check().items()))
