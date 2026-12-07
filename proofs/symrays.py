"""Integer checks for the exact-order argument in index.html#symrays.

Run python3 -B proofs/symrays.py from a checkout. The symbolic doubling
argument works for any input sign sequence, including one of exact order zero.
"""
from functools import lru_cache
from math import prod
from pathlib import Path
import re

from pow2rate import chart, check_code


def folds(signs,m):
    """Three sign sequences at double the length for an input of exact order m."""
    p = tuple(signs)
    assert p and m>=0 and all(abs(s)==1 for s in p)
    reverse = tuple((-1)**m*s for s in p[::-1])
    opposite = tuple(-s for s in reverse)
    return p+reverse,p+opposite,opposite+p


def diagonal_doublings(j,D,k,d):
    """Use q copies of a block of length 2**j and order j+D, followed by folds."""
    assert min(j,D,d)>0
    q = (d+D-1)//D
    keep = q*D-d
    raise_order = k-q*j-keep
    assert raise_order>=0 and k>q*j
    return q,keep,raise_order


@lru_cache(None)
def chart_intervals():
    """Certify [0,lo] as exact orders through the finite part of the proof."""
    page = (Path(__file__).resolve().parents[1]/'index.html').read_text()
    half_codes = {(int(n),int(m)):h for n,m,h in
             re.findall(r'<code id="(\d+):(\d+)">([0-9A-F]+)</code>',page)}
    ms = chart('mstar')
    rows = dict(enumerate(ms['cols'],1))
    rows.update((n,row) for n,*row in ms['past'])
    for n,h,_ in ms['examples']:
        half_codes.setdefault((n,rows[n][0]),h)

    @lru_cache(None)
    def check_atom(n,m):
        if n==2**m:
            return  # Thue–Morse.
        if (n,m) in half_codes:
            check_code(n,m,half_codes[n,m])
            return
        assert rows[n][:2]==[m,m], (n,m)

    for n in (960,1632,7360,7712,7744,7840):
        check_atom(n,15)
    lower = [0]
    for k,(lo,hi,why,_) in enumerate(chart('pow2')['cols'][:148],1):
        # Doubling gives every order through previous+1. A single missing
        # top is supplied by signing the recorded join to attain its minimum.
        step = lo-lower[-1]
        assert step in (1,2), (k,step)
        if step==2:
            assert why[0]=='joins'
            terms = why[1]
            assert sum(prod(n for n,m in term) for term in terms)==2**k
            assert min(sum(m for n,m in term) for term in terms)==lo
            for term in terms:
                for n,m in term:
                    check_atom(n,m)
        assert 2**(15*k)<7360**(lo+2)
        lower.append(lo)
    assert len(lower)==149 and lower[148]>=170
    return lower


def residue_seeds(lower):
    """Choose a certified exact order for each residue used by the six-block bound."""
    seeds = [(j,u) for j,u in enumerate(lower) if u<=81 and
             (29*2**j)**15<=25**15*7360**(u+1)]
    return [next((j,u) for j,u in seeds if u%15==r) for r in range(15)]


if __name__ == '__main__':
    seeds = residue_seeds(chart_intervals())
    print('Exact orders through exponent 148 and all fifteen large-order residues verified.')
    print(seeds)
