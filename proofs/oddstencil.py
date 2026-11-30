"""Count palindromic ternary stencils of order at least 62 with zero midpoint and odd width.

Run python3 -B proofs/oddstencil.py. W independent bits occupy the pairs ±i.
For y=(x-1)^2/x the two sites have polynomial x^i+x^(-i) in y. Extra local
class moments force spacing D between possible values of its next coefficient.
The twice-entropy product must be strictly below 4^W for a collision.
"""
from math import comb
from stencilcount import ceilbin, factor, mul, norms, powup, primepart

WIDTH=12599


def paired_weight(i,j):
    """Coefficient of y^j in x^i+x^(-i), for a positive integer site i."""
    assert i>=1 and j>=0
    return comb(i+j,2*j)+comb(i+j-1,2*j)


def example():
    """An order-six stencil from two triples with equal square and fourth-power sums."""
    plus={4,9,13}
    minus={1,11,12}
    return tuple(int(abs(i) in plus)-int(abs(i) in minus) for i in range(-13,14))


def bound(W):
    """An outward enclosure of twice the entropy in exponentiated form."""
    assert W>61
    D=1
    value=factor(ceilbin(W),1)  # Total number of chosen pairs.
    for e in range(2,62):
        p=primepart(e)
        if not p or (e!=p and e not in (4,8,9,16,25)):
            continue
        t=1+int(e in (3,5,7,11,13))
        count,n=(1,(W+1)//2) if e==2 else ((e-e//p)//2,(2*W+e)//e)
        D*=(4 if e==2 else p)**t
        for x in norms(n,t):
            value=mul(value,powup(factor(x,1),count))
    # After the global square sum, fix the square sum on the even sites 2s.
    # The parity root y=-4 then has multiplicity two in the difference.
    a,e=tuple(norms(2*(W//2)+1,3))[2]
    value=mul(value,factor((a,e+1),1))
    for k,(a,e) in enumerate(norms(2*W+1,61)):
        if k and k%2==0:
            value=mul(value,factor((a,e+1),D if k==2 else 4*D))
    return value


if __name__=='__main__':
    W=(WIDTH-1)//2
    a,e=bound(W)
    assert a.bit_length()+e<=2*W
    print(f'A ternary palindrome of order at least 62 has odd width at most {WIDTH} and midpoint zero.')
