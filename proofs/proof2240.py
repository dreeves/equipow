"""Astra's exact upper bound m*(2240) <= 12. Run python3 -B -I -S proofs/proof2240.py.

Let F have 2240 signs and suppose (x-1)^13 divides F. Write e_t for the
sign at 3t+1, 0 <= t < 747. Each periodic weight below vanishes off that
class and has zero thirteenth finite difference modulo its modulus. Its dot
product with every shift of (x-1)^13, and hence with F, vanishes there.

The first weight forces sum(e_t) = +/-729 by size and parity. Choose +729
by global negation. Nine signs differ from +1. The next four weights fix
the sums of binom(t,j), j=1..4, over these nine positions, modulo 9,9,3,3.
Writing t = x+3y mod 9 gives incompatible congruences for the two digits.
See the appendix entry at length 2240 for the argument.
"""
from math import comb

N, M = 2240, 13
MODULI = (9, 9, 3, 3)


def exceptional_sums(size):
    """Binomial moments of the negative signs on the class with signed sum +729."""
    signed = (0, 0, 0, 1)
    return tuple((comb(size, j+1)-moment) * pow(2, -1, d) % d
                 for j, (moment, d) in enumerate(zip(signed, MODULI), 1))


def bounds():
    size = len(range(1, N, 3))
    weights = ((729, lambda t: 1), (9, lambda t: t), (9, lambda t: comb(t, 2)),
               (3, lambda t: comb(t, 3)), (2187, lambda t: 1-729*comb(t, 4)))
    for d, weight in weights:
        period = [0]*27
        period[1::3] = [weight(t) for t in range(9)]
        assert all((weight(t)-period[(3*t+1) % 27]) % d == 0 for t in range(size))
        assert all(sum((-1)**j*comb(M, j)*period[(i+j) % 27] for j in range(M+1)) % d == 0
                   for i in range(27))

    # The last weight gives 729 - 729 sum(e_t binom(t,4)) = 0 mod 2187.
    assert [v for v in range(-size, size+1, 2) if v % 729 == 0] == [-729, 729]
    flips = (size-729)//2
    assert flips == 9 and exceptional_sums(size) == (0, 3, 0, 1)
    for t in range(size):
        x, y = t % 3, t//3 % 3
        assert comb(t, 2) % 9 == (int(x == 2)+3*x*y+3*y) % 9
        assert comb(t, 3) % 3 == y and comb(t, 4) % 3 == x*y % 3

    # Sum y = 0, sum xy = 1 mod 3. With b,c the counts of x=1,2, the
    # first and second moments give b+2c = 0 and c+3 = 3 mod 9.
    possibilities = [(b, c) for c in range(flips+1) for b in range(flips-c+1)
                     if c % 9 == 0 and (b+2*c) % 9 == 0]
    assert possibilities == [(0, 0), (9, 0), (0, 9)]
    # In each case x is constant, so sum xy = x sum y = 0 mod 3.
    return {(N, M-1)}


if __name__ == '__main__':
    bounds()
