"""Necessary conditions at lengths 1440, 2880, 6656 and 6688. Run python3 -B proofs/firstconditions.py.

The proof at index.html#first-conditions uses the seven class sums of an
order-17 sign sequence to determine two power sums of its five exceptional positions.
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


def multiplicity_costs(p):
    """Required exception counts in the two extreme seven-classes at length 1440."""
    assert p in (2, 3, 5)
    sizes = [len(range(a,206,p)) for a in range(p)]
    # At multiplicity seven each individual class sum vanishes mod 7. At six,
    # the two class sums in each decimated sequence agree mod 7. Their physical
    # indices are 7t and 1439-7s, so s = -1/7-t mod p.
    partner = (-pow(7,-1,p)) % p
    seventh = [4*k % 7 for k in sizes]
    sixth = [4*(k+sizes[(partner-a)%p]) % 7 for a,k in enumerate(sizes)]
    return seventh,sixth


def joint_weight(i):
    """Evaluate P((2i-1439)^2), with P'(y)=840y(y-1)^3(y-4)^3 and P(0)=0."""
    y = (2*i-1439)**2
    coeff = (0, 0, 26880, -67200, 73080, -41160, 12180, -1800, 105)
    return sum(a*y**k for k,a in enumerate(coeff))


def support_counts():
    """Count five-subsets by their third, shared residue modulo 343."""
    a,b = exception_residues()
    assert a % 7 == b  # sum binom(t,2) vanishes mod 7 in either support.
    modulus = 7**5
    for r in (1,2,3,5,6):
        assert len({joint_weight(i) % modulus for i in range(r,1440,7)}) == 1
        assert joint_weight(r) == joint_weight(1439-r)
    sums = [Counter() for _ in range(6)]
    sums[0][0,0] = 1
    for t in range(206):
        choose2 = comb(t,2)
        h = t-7*choose2-49*comb(t,3)
        # The additional 245*choose2 disappears when summed modulo 343.
        diff = 2*(joint_weight(7*t)-joint_weight(0))
        assert (diff-49*(h+245*choose2)) % modulus == 0
        for k in range(5, 0, -1):
            for (u,v), count in sums[k-1].items():
                sums[k][(u+h) % 343, (v+t*t) % 7] += count
    # Conversely, sum h = a mod 49 and sum t² = b mod 7 imply
    # sum t = a mod 7, then sum binom(t,2) = 0 mod 7, hence sum t = a mod 49.
    return [sums[5][a+49*j,b] for j in range(7)]


def subset_count():
    return sum(support_counts())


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


def rate_profiles(n):
    """Filter the mod-5 profiles using the two nearly constant mod-3 classes."""
    assert n in (6656,6688)
    sizes = [len(range(j,n,3)) for j in range(3)]
    a,b = (j for j,h in enumerate(sizes) if h%2)
    free = 3-a-b
    assert sizes[a] == sizes[b] and max(sizes) < 2*2187
    exceptions = (sizes[a]-2187)//2
    limits = []
    for r in range(5):
        row = [sum(i%5==r for i in range(j,n,3)) for j in range(3)]
        limits.append(row[free]+abs(row[a]-row[b])+2*exceptions)
    assert max(limits) < 500
    return {D for D in profiles(n,5,15) if all(abs(d)<=u for d,u in zip(D,limits))}


if __name__ == '__main__':
    counts = support_counts()
    print(exception_residues(), sum(counts), sum(x*x for x in counts))
    print(derivative_bound(1440,17), derivative_bound(2880,19))
    for n in (6656,6688):
        print(n,sorted(rate_profiles(n)))
