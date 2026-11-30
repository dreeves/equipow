"""Exact binary-factor and quadratic-sign bounds for index.html#first16."""
from math import comb
from fixedmod import cap


def digit_caps(k):
    """Cubic upper bounds for two disjoint groups of binary digits."""
    return [cap(s)+cap(k-s) for s in range(1,k//2+1)]


def attainer():
    """Sum the nine-bit quadratic (-1)^(j choose 2 + j) in cubic classes."""
    return tuple(sum(comb(9,j)*(-1)**(comb(j,2)+j) for j in range(r,10,3))
                 for r in range(3))


def parity_weight(n,h,parity):
    """Largest sum of 3^floor(weight/2) on an h-flat of the specified parity."""
    assert 0<=h<n and parity in (0,1)
    # Fix j ones on the h free positions. Every remaining digit except one
    # may be 1; the last digit is determined by the prescribed parity.
    def largest(j):
        top=n-h+j
        return top-(top-parity)%2
    return sum(comb(h,j)*3**(largest(j)//2) for j in range(h+1))


def rank_contrasts(n,r):
    """Contrast bounds on a real cube axis and on either rotated axis."""
    h=min(r,n-1)
    odd=2*parity_weight(n,h,1)
    # A rotated axis uses both parities with weight 3^floor(weight/2);
    # without a parity restriction all dependent digits may be set to 1.
    other=sum(comb(r,j)*3**((n-r+j)//2) for j in range(r+1))
    denom=2**(r//2)
    return odd//denom,other//denom


def quadratic_limits():
    """Exact nine-bit magnitude and a check using only its magnitude."""
    b=153
    for r in range(0,9,2):
        even,odd=[parity_weight(9,r,p) for p in (0,1)]
        pure=max(even**2,3*odd**2)
        # If parity varies, each parity slice has dimension r-1 and
        # their complex contributions are perpendicular.
        mixed=0
        if r:
            even,odd=[parity_weight(9,r-1,p) for p in (0,1)]
            mixed=even**2+3*odd**2
        assert max(pure,mixed)<=3*b*b*2**r
    assert attainer()==(0,b,-b)
    target,leaves,unrestricted=3**9,128,342
    assert (2*unrestricted)**2 < 3*(target-(leaves-2)*b)**2
    assert (3*unrestricted)**2 >= 3*(target-(leaves-3)*b)**2
    return b,leaves*b,3


def directional_limits():
    """Sharp contrasts at both starts and the resulting count of exceptions."""
    favorable,other=map(max,zip(*(rank_contrasts(9,r) for r in range(0,9,2))))
    baseline=42*favorable+86*other
    gap=2*3**9-baseline
    gain=max(342-favorable,341-other)
    assert gap%gain==0
    return favorable,other,baseline,gap//gain


def quadratic_distance():
    """Smallest contrast deficit from a quadratic at the full sixteen bits."""
    best=max(rank_contrasts(16,r)[0] for r in range(0,17,2))
    return best,(2*3**9-best)//2


if __name__=='__main__':
    print('Two-factor ceilings:',digit_caps(16))
    print('Nine-bit coefficient, 128-slice coefficient, minimum exceptions:',quadratic_limits())
    print('Two favorable/unfavorable maxima, quadratic total, minimum exceptions:',directional_limits())
    print('Maximum quadratic contrast, minimum physical distance:',quadratic_distance())
