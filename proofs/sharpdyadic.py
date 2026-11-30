"""Integer checks for the sharp dyadic rate and the logarithmic error bound.

The bounds on transported lengths only enter threshold(). The radix digits,
in contrast, always use the actual lengths of the constructed centers.
"""
from math import gcd, isqrt


def center_bound(v, r, K, H):
    """Upper bound for the length using a stencil of length <=K and filler H."""
    T = 1 << v
    assert v >= 3 and v <= r <= 3*T//4 and K >= 2 and H % 6 == 0 and H > 0
    h = (r-v)//3
    a = r-3*h
    height = isqrt(27**h*4**a)
    R = (height-1)//2   # all coefficients of the odd prefix are odd
    tiles = H*((max(1,(K-1)*R)+H-1)//H)
    return T*(1+K*tiles)


def threshold(T, radix, lengths):
    """Length sufficient for every digit choice, including one exact last block."""
    return (radix-1)*sum(radix**j*n for j,n in enumerate(lengths)) + T*radix**len(lengths)


def digits(n, T, radix, lengths):
    """Subtract actual center lengths, least significant radix digit first."""
    assert radix >= 2 and n > 0 and n%T == 0
    left = n//T
    out = []
    for length in lengths:
        core, rem = divmod(length,T)
        assert rem == 0 and gcd(core,radix)==1
        digit = left*pow(core,-1,radix)%radix
        left, rem = divmod(left-digit*core,radix)
        assert rem == 0
        out.append(digit)
    assert left >= 1
    return out,left


def certified_length(m):
    """The worst-digit bound for exact order m at multiples of the chosen T."""
    assert m >= 3
    # The residue modulo 15 fits as an exact Thue-Morse order at length T.
    v = max(3, ((4*m+2)//3-1).bit_length(), m%15)
    T = 1 << v
    lengths = []
    r = m
    while r > v:
        H = 1440**((r+14)//16)  # ceil((r-1)/16) for the zero slots
        lengths.append(center_bound(v,r,r**3,H))
        r -= 15
    assert 0 <= r <= v, 'the exact terminal order must fit at length T'
    return threshold(T,1728,lengths)


def degree_allows_norm(k,d,norm):
    """The rational relaxation sqrt(3)/2 < 7/8 of the Boolean degree bound."""
    assert k>=1 and 1<=d<=k and norm>=0
    q=1<<(d-1)
    return norm**q * (8*q)**(2*k) <= (4**q*(8*q-1)**2)**k


def symmetry_window(k,h,m,upper):
    """Lower bound on good exponents in (k,k+h] from two exact inequalities."""
    assert k>=32768 and h>0 and 16384<=m<=2*k
    assert (m**29 * 3**(2*m) << 64) <= 1<<(4*k)
    assert 1<<(2*(k+h)) < 3**(upper+1)
    # Final excess is at most upper-k-h. All excesses through m-k
    # were already available at the start and persist with symmetry.
    return max(0,2*h+m-upper)


if __name__=='__main__':
    m = 3072
    X = certified_length(m)
    k = (X-1).bit_length()
    assert 2**(15*k) < 7360**m and 3**m <= 4**k
    print(f'At exponent {k}, unrestricted order is at least {m}, giving excess at least {m-k}.')
    print('Simultaneously symmetric exponents guaranteed in the 4096-exponent window:',
          symmetry_window(32768,4096,41188,46517))
