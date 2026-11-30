"""Astra's exact upper bounds m*(3264) <= 16 and m*(3456) <= 17.
Run python3 -B -I -S proofs/proof3264_3456.py.

A profile gives the p sums of signs on the classes mod p. Enumerate the
profiles allowed by Lemma 4.2 and Proposition 4.3 of Buhler, Golan, Pratt and
Wagon, https://arxiv.org/html/1912.03491v1#S4.Thmthm3. For every mod-5
profile, assign each nonzero class its majority sign and leave zero-sum
classes free. The mod-5 sums determine exactly how many assigned signs
must flip. Even the smallest number of flips needed to reach a permissible
mod-7 profile exceeds the available number. No symmetry assumption is used.
"""
from itertools import product
from math import comb


def remainders(p, m):
    """The residues of all p coordinates, modulo p^ceil(m/(p-1))."""
    s, r = divmod(m, p-1)
    q = p**s
    assert p in (5, 7) and s >= 1
    if r == 0:
        # All D_i coincide mod q; sum D_i = 0 makes the common residue
        # a multiple of q/p.
        for c in range(0, q, q//p):
            yield (c,)*p
        return
    # Every D_i = q U_i. The first r binomial sums of U vanish mod p,
    # exactly when (x-1)^r divides U(x) in F_p[x]. Its quotient has
    # degree below p-r. Enumerate its coefficients and convolve.
    factor = [(-1)**(r-j)*comb(r, j) for j in range(r+1)]
    for coeff in product(range(p), repeat=p-r):
        poly = [0]*p
        for i, a in enumerate(coeff):
            for j, b in enumerate(factor):
                poly[i+j] += a*b
        yield tuple(q*(a % p) for a in poly)


def profiles(n, p, m):
    modulus = p**((m+p-2)//(p-1))
    sizes = [len(range(i, n, p)) for i in range(p)]
    half = pow(2, -1, modulus)
    for rem in remainders(p, m):
        # A class of size h has sum -h+2k. Its prescribed residue fixes
        # k mod modulus, so the admissible sums form one progression.
        choices = [range(-h + 2*((r+h)*half % modulus), h+1, 2*modulus)
                   for h, r in zip(sizes, rem)]
        for values in product(*choices):
            if sum(values) == 0:
                yield values


def flip_bounds(n, m):
    """Available flips at most, and required flips at least."""
    five = list(profiles(n, 5, m))
    seven = list(profiles(n, 7, m))
    assert five and seven
    sizes = [len(range(i, n, 5)) for i in range(5)]
    available, required = [], []
    for d in five:
        signs = [(v > 0)-(v < 0) for v in d]
        available.append(sum((h-abs(v))//2 for h, v in zip(sizes, d) if v))
        baseline = [sum(signs[i % 5] for i in range(j, n, 7)) for j in range(7)]
        free = [sum(signs[i % 5] == 0 for i in range(j, n, 7)) for j in range(7)]
        for e in seven:
            excess = [max(0, abs(w-b)-f) for w, b, f in zip(e, baseline, free)]
            assert all(x % 2 == 0 for x in excess)
            required.append(sum(excess)//2)
    return max(available), min(required)


def bounds():
    proven = set()
    for n, m in ((3264, 17), (3456, 18)):
        available, required = flip_bounds(n, m)
        assert available < required, (n, m, available, required)
        proven.add((n, m-1))
    return proven


if __name__ == '__main__':
    bounds()
