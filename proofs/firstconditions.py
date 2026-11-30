"""Necessary conditions at lengths 1440 and 2880. Run python3 -B proofs/firstconditions.py.

The proof at index.html#first-conditions uses the seven class sums of an
order-17 word to determine two power sums of its five exceptional positions.
The alternating first moment vanishes at both lengths under the stated orders.
"""
from collections import Counter
from math import comb, gcd

from proof3264_3456 import profiles


def exception_residues():
    """Return the first moment mod 49 and the second mod 7 of the five indices t."""
    n, m = 1440, 17
    D = (196, 98, 0, -98, -196, 49, -49)
    assert set(profiles(n, 7, m)) == {D, tuple(-x for x in D)}
    # F0=(x-1)^17 G has exactly D as its sums by residue modulo seven.
    G = (-1065, -1065, 0, 1328, 1919, 1328, 0)
    F0 = [sum(a*(-1)**(m-i+j)*comb(m, i-j) for j,a in enumerate(G) if 0 <= i-j <= m)
          for i in range(m+len(G))]
    assert tuple(sum(F0[r::7]) for r in range(7)) == D
    size = len(range(0, n, 7))
    assert (size-D[0])//2 == 5 and size-D[0] == 10
    residues = []
    for power, modulus in ((1,49), (2,7)):
        signed = sum(t**power*x for t,x in enumerate(F0[::7]))
        unsigned = sum(t**power for t in range(size))
        residues.append((unsigned-signed)*pow(2, -1, modulus) % modulus)
    return tuple(residues)


def subset_count():
    """Count all five-subsets satisfying the two congruences."""
    sums = [Counter() for _ in range(6)]
    sums[0][0,0] = 1
    for t in range(206):
        for k in range(5, 0, -1):
            for (a,b), count in sums[k-1].items():
                sums[k][(a+t) % 49, (b+t*t) % 7] += count
    return sums[5][exception_residues()]


def derivative_bound(n, m):
    """Compute the largest magnitude and a divisor of the alternating moment."""
    assert (n, m) in ((1440, 17), (2880, 19))
    assert n < 2**m and (n & -n)-1 >= m+4
    # Reduce (x-1)^m(x+1) modulo x²+1 in the Gaussian integers.
    t = [(-1)**(m-i)*comb(m, i) for i in range(m+1)]
    coeff = [a+b for a,b in zip(t+[0], [0]+t)]
    gaussian = [sum((-1)**(i//2)*coeff[i] for i in range(r, len(coeff), 2)) for r in range(2)]
    assert gcd(*gaussian) > n//4
    maximum, divisor = 4*(n//4)**2, 2**(m+2)
    assert maximum < divisor
    return maximum, divisor


if __name__ == '__main__':
    print(exception_residues(), subset_count())
    print(derivative_bound(1440,17), derivative_bound(2880,19))
