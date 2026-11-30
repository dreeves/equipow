"""Necessary first signed moments modulo eight at length 3360 and orders 21–23.

Run python3 -B -I -S proofs/proof3360jets.py. The proof is at index.html#class3360.
Integers in Z[z], z a primitive eighth root, use the basis 1,z,z^2,z^3.
"""
from math import comb


def product(f, g):
    return [sum(c*g[k-i] for i,c in enumerate(f) if 0 <= k-i < len(g))
            for k in range(len(f)+len(g)-1)]


def cyclic(f):
    return [sum(f[j::8])-sum(f[j+4::8]) for j in range(4)]


def half_product(a, f):
    v = cyclic(product(a, f))
    assert all(x % 2 == 0 for x in v)
    return [x//2 for x in v]


def power(m):
    return [(-1)**(m-j)*comb(m,j) for j in range(m+1)]


def differences(m, sums):
    """One representative of zF'(z), given the eight signed class sums."""
    assert m in (21,22,23) and len(sums) == 8
    assert all(sums[r] == -sums[r+4] for r in range(4))
    # A/G at z. Each factor's inverse has denominator 2, since z^4=-1.
    q = cyclic(sums)
    for inverse in [[-1,-1,-1,-1]]*m + [[1,-1,1,-1]]*2 + [[1,0,-1]]:
        q = half_product(q, inverse)
    assert all(v % 2 == 0 for v in q)
    g = product(product(power(m), [1,2,1]), [1,0,1])
    first = cyclic([i*c for i,c in enumerate(product(g, q))])
    correction = cyclic(product(g, power(23-m)))
    return [v-4*c for v,c in zip(first,correction)]


def divisible(a, k):
    """Decide (z-1)^k divisibility using (z-1)^4 = 2 times a unit."""
    modulus = 2**(k//4)
    if any(x % modulus for x in a):
        return False
    reduced = [x//modulus for x in a]
    return all(sum(comb(i,j)*reduced[i] for i in range(j,4)) % 2 == 0
               for j in range(k%4))


if __name__ == '__main__':
    for m in (21,22,23):
        predicted = differences(m, [0]*8)
        assert all(x%512 == 256 for x in predicted)
        assert divisible([x-y for x,y in zip(predicted, [-256,256,-256,256])], m+16)
