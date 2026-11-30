"""Astra's bound m*(3168) <= 16. Run python3 -B -I -S proofs/proof3168.py.

At order 17, each class sum mod 5 is divisible by 625, as the first
periodic weight verifies, together with its translates. Size, parity and
total sum leave the five sums (0,0,0,625,-625) up to sign. Four of the
633 signs e_t on class 5t+3 are negative.

A weight whose seventeenth differences vanish mod d has dot product zero
mod d with every shift of (x-1)^17 and hence with the whole polynomial.
The next two weights give sum e_t t = sum e_t t^2 = 0 mod 5. The last gives
-1875 + 1250 sum e_t binom(t,3) = 0 mod 3125. Since 6 binom(t,3) =
t^3 - 3t^2 + 2t, the signed cubic sum is 4 mod 5. Consequently the four
negative positions must have power sums (4,0,0) mod 5 in degrees 1,2,3.
None of the 70 multisets of four residues realizes those three sums.
"""
from itertools import combinations_with_replacement
from math import comb

N, M = 3168, 17


def bounds():
    constants = (1, -2, -1, -3, 0)
    weights = ((625, lambda i: int(i % 5 == 0)),
               (5, lambda i: (i % 5 == 3)*(i//5)),
               (5, lambda i: (i % 5 == 3)*(i//5)**2),
               (3125, lambda i: constants[i % 5] + 1250*(i % 5 == 3)*comb(i//5, 3)))
    for d, weight in weights:
        period = [weight(i) for i in range(25)]
        assert all((weight(i)-period[i % 25]) % d == 0 for i in range(N))
        assert all(sum((-1)**j*comb(M, j)*period[(i+j) % 25] for j in range(M+1)) % d == 0
                   for i in range(25))

    sizes = [len(range(r, N, 5)) for r in range(5)]
    assert sizes == [634, 634, 634, 633, 633]
    choices = [[v for v in range(-s, s+1, 2) if v % 625 == 0] for s in sizes]
    assert choices == [[0], [0], [0], [-625, 625], [-625, 625]]
    sums = (0, 0, 0, 625, -625)
    term = sum(c*v for c, v in zip(constants, sums))
    assert term == -1875 and [k for k in range(5) if (term+1250*k) % 3125 == 0] == [4]

    size = sizes[3]
    signs = (0, 0, 4)
    target = tuple((sum(t**j for t in range(size))-s)*3 % 5 for j, s in enumerate(signs, 1))
    flips = (size-sums[3])//2
    assert target == (4, 0, 0) and flips == 4
    powers = {tuple(sum(t**j for t in four) % 5 for j in range(1, 4))
              for four in combinations_with_replacement(range(5), flips)}
    assert target not in powers
    return {(N, M-1)}


if __name__ == '__main__':
    bounds()
