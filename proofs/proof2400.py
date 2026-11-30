"""Astra's exact upper bound m*(2400) <= 18. Run python3 -B -I -S proofs/proof2400.py.

Suppose (x-1)^19 divides the sign polynomial. In Z[x]/(x^7-1) one has
(x-1)^7 = 7(x-1)h, hence (x-1)^19 = 343(x-1)h^3 by applying the identity
three times. All seven class sums are therefore multiples of 343. In a
343-position class the sum is odd, so every sign there is the same.

The degree-ten polynomial P below vanishes modulo 2401 on the sole free
class. Its unsigned sums on the other six classes are (343,0,0,0,0,0)
modulo 2401. Its signed sum is consequently nonzero. But every signed
polynomial moment of degree below 19 would vanish.
"""
from math import comb

N, M = 2400, 19


def bounds():
    # (x-1)^7 - (x^7-1) has coefficients divisible by 7 and vanishes at 1.
    coeff = [(-1)**(7-j)*comb(7, j) for j in range(8)]
    coeff[0] += 1
    coeff[7] -= 1
    assert all(c % 7 == 0 for c in coeff) and sum(coeff) == 0
    assert M == 1+3*(7-1)

    classes = [range(r, N, 7) for r in range(7)]
    assert list(map(len, classes)) == [343]*6 + [342]
    def polynomial(i):
        return (i-6)**4 * (1-i**6)

    assert all(polynomial(i) % 2401 == 0 for i in classes[6])
    assert [sum(map(polynomial, c)) % 2401 for c in classes[:6]] == [343, 0, 0, 0, 0, 0]
    return {(N, M-1)}


if __name__ == '__main__':
    bounds()
