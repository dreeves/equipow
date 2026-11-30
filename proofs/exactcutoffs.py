"""Least thresholds for exact reflected sign sequences at orders 1 through 12.

Each lower bound uses a published Figure 1 exclusion. For the upper bound
the finite part is checked on individual signs. Beyond it there is a
reflected wrap at every admissible length, using the preceding cutoff.
Run python3 -B -I -S proofs/exactcutoffs.py. Add 13 or 14 for an open bracket.
"""
from functools import cache
from itertools import chain
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalogue_cancellation import codes
from cubicedge import bounds as edge_bounds
from pow2rate import chart
from symcenters import coefficients
from symthreshold_finite import CENTERS

# The length-240 order-9 center is BGPW Table 5. At 240 and 432 the chart's
# highest-order sign sequences do not certify these two lower exact orders.
HALVES = {
    (240,9): '9666995C93C3AA5935E81CB7C2938D',
    (240,8): 'C4CF169B1671369687D8968B2EBC07',
    (432,9): '95A70E5A35AC6B524DA5394E52DA6666AB24DF0A6CC6345FA033FD',
}


def check(w,m):
    assert set(w)<={-1,1} and w[::-1]==tuple((-1)**m*z for z in w)
    jet=coefficients(w,m)
    assert jet[:m]==[0]*m and jet[m]


@cache
def halves():
    return {k:min(h) for k,h in codes().items()} | HALVES


@cache
def columns():
    return chart('mstar')['cols']


def center(m):
    return CENTERS[m-2] if m>=2 else 0


@cache
def build(n,m):
    """An exact-order sign sequence, or the empty tuple if the wraps miss."""
    if m==0:
        return (1,)*n
    T=1<<m.bit_length()
    if n<T or n%T:
        return ()
    fixed=halves().get((n,m))
    if fixed:
        h=tuple(2*int(b)-1 for b in f'{int(fixed,16):0{4*len(fixed)}b}'[:n//2])
        w=h+tuple((-1)**m*z for z in reversed(h))
        check(w,m)
        return w
    cols=columns()
    if n<=len(cols) and cols[n-1][1]<m:
        return ()
    # Above the cutoff the indicated center alone always works. At smaller
    # lengths any shorter constructed center of this order may also be used.
    first=center(m)*(n//T%2)
    for L in chain((first,),range(0,n,T)):
        if L>=n:
            continue
        p=build((n-L)//2,m-1)
        if not p:
            continue
        q=build(L,m) if L else ()
        if len(q)!=L:
            continue
        other=tuple((-1)**m*z for z in reversed(p))
        a=p+q+other
        if not coefficients(a,m)[m]:
            a=other+q+p
        check(a,m)
        return a
    return ()


def witness(n,m):
    assert 1<=m<=14 and n>=1
    w=build(n,m)
    assert len(w)==n,(n,m)
    return w


def tail(m):
    """Above the last possibly missed multiple, one standard center suffices."""
    return 2*(bounds(m-1)[1]-1)+center(m)+1


@cache
def bounds(m):
    """A proved exclusion below the threshold and covers above it."""
    if m==0:
        return 1,1
    T=1<<m.bit_length()
    L=center(m)
    assert (L==0 and m&(m-1)==0) or L%(2*T)==T
    if L:
        witness(L,m)
    end=tail(m)
    cols=columns()
    excluded=[n for n in range(T,min(end,len(cols)+1),T) if cols[n-1][1]<m]
    excluded.extend(n for n,u in edge_bounds() if n<end and n%T==0 and u<m)
    last=max(excluded,default=0)
    missing=[n for n in range(last+T,end,T) if not build(n,m)]
    return last+1,max(missing,default=last)+1


def cutoff(m):
    lo,hi=bounds(m)
    assert lo==hi,(m,lo,hi)
    return lo


def cutoffs():
    return {m:cutoff(m) for m in range(1,13)}


if __name__=='__main__':
    if len(sys.argv)==1:
        print('m E_m')
        for m,E in cutoffs().items():
            print(m,E)
    else:
        arg,=sys.argv[1:]
        m=int(arg)
        assert 1<=m<=14
        print('m lower upper')
        print(m,*bounds(m))
