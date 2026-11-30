"""Unrestricted upper bounds at 6560, 6592 and their doubles. Run python3 -B -I -S proofs/primepower.py.

Let p be an odd prime, a >= 2 and n = p^a +/- d, with odd 0 < d < p.
Put m = 1+(a-1)(p-1) and suppose an order-m sign sequence exists.
In Z[x]/(x^p-1), (x-1)^p = p(x-1)h: subtract x^p-1, divide the
result by p coefficientwise, and evaluate at 1. Induction then gives
(x-1)^m = p^(a-1)(x-1)h^(a-1). Every mod-p class sum is a multiple of
s = p^(a-1). Each of the p-d classes of size s has odd sum, hence has
constant signs. The other d classes have sizes s-1 or s+1.

For every integer polynomial P, sum_{t=0}^{s-1} P(r+pt) = s P(r) mod p^a.
Indeed, the p lifts of y mod p^(a-1) are y+k p^(a-1). Taylor expansion
mod p^a gives P(y) + k p^(a-1) P'(y) at each. The linear
terms sum to zero since p divides 0+...+(p-1). Induct from a=1.

Choose one constant class r. Give P a root of multiplicity a at each of
the d residues of size s-1 or s+1, and a simple root at every constant residue
except r. Its signed sum is +/-s P(r) mod p^a, nonzero because P(r) is a
unit mod p. Thus deg(P) = (a-1)d+p-1 cannot be less than m. Whenever it
is less, m*(n) <= m-1. At 6560 = 3^8-1 this gives the upper bound 14.

There is a stronger conclusion when deg(P) < h = (a-1)(p-1). Every
length-n Littlewood polynomial F divisible by (x-1)^h has leading Taylor coefficient
c_h prime to p. Otherwise F - (c_h/p)(x^p-1)(x-1)^(h-1) is an integer
polynomial divisible by (x-1)^(h+1) with exactly F's residue sums modulo
p. Those sums force the constant classes above. The signed P-moment of
the original polynomial F must vanish because deg(P) < h, yet the same moment
is nonzero modulo p^a. This applies, for example, at 624:12 and 2400:18.

At 6592, order 15 forces 2197 signs in class 1 mod 3 to sum to +/-2187.
The five minority signs cannot supply class 4 mod 9: it has 732 signs,
and its sum must be a multiple of 9 by the same cyclic expansion mod
x^9-1. Its size is even, so the sum has magnitude at most 720.

For a >= 4 there is also no order 2a at n = 2*3^a-2. Put s=3^(a-1)
and S=1+x+x^2. Mod x^3-1, (x-1)^2 = S-3x and (x-1)S=0, so
(x-1)^(2a) = (-3)^(a-1)(S-3x^a). The three sums are congruent mod 3s,
and sum to zero, so each is a multiple of s. Classes 1 and 2 have 2s-1
signs each: their sums are +/-s, of the same sign by the congruence.
All 2s signs in class 0 are consequently constant. Put one root at each
r+3j for r=1,2 and 0<=j<a-1. At i=r+3t the factors belonging to r give
3^(a-1) times a product of a-1 consecutive integers, divisible by 3^a.
Thus the signed moment of this degree-(2a-2) polynomial reduces to its
sum on class 0. That class is two full copies of the residues 0 mod 3
modulo 3^a. The preceding average gives +/-2s P(0), nonzero mod 3^a.

More generally, let p be an odd prime, a >= p+1 and n=(p-1)(p^a +/- 1).
At order a(p-1), BGPW Proposition 4.3 says the p sums are congruent
mod p^a, hence are multiples of s=p^(a-1) by their zero total. One
class has (p-1)s signs, the others (p-1)s +/- 1. On the latter the
scaled sums are odd, at most p-2 in magnitude, and congruent mod p:
they agree since their differences are multiples of 2p. Their common
value is +/-1 by the size of the remaining class, which saturates.
Give P the roots r+pj, 0 <= j < a-1, in every free class r. Their
a-1 consecutive factors are divisible by p^(a-1)(a-1)!, hence by p^a.
On the constant class r0, the preceding average gives signed sum
+/-(p-1)s P(r0), nonzero mod p^a. Its degree (p-1)(a-1) is too small.

At 13184 the same order-16 congruence forces the 4394 signs in class 2
mod 3 to sum to +/-4374. Their mod-9 subclasses of sizes 1465,1465,1464
need 8,8,3 minority signs to attain sums divisible by 9, more than ten.
"""
from math import comb, gcd, isqrt, prod


def polynomial(p, a, offset):
    """Return the isolated residue and the integer roots, with multiplicity."""
    assert p >= 3 and p % 2 and all(p % i for i in range(2, isqrt(p)+1))
    assert a >= 2 and 0 < abs(offset) < p and offset % 2
    size = p**(a-1)
    n = p*size + offset
    fixed = [r for r in range(p) if (n+p-1-r)//p == size]
    free = sorted(set(range(p))-set(fixed))
    assert len(free) == abs(offset)
    roots = tuple(free)*a + tuple(fixed[1:])
    assert len(roots) == (a-1)*abs(offset)+p-1 < 1+(a-1)*(p-1)
    return fixed[0], roots


def cyclic(m, q):
    """Coefficients of (x-1)^m reduced mod x^q-1, in increasing degree."""
    return [sum((-1)**(m-j)*comb(m,j) for j in range(r, m+1, q)) for r in range(q)]


def leading_unit(p, a, offset):
    """Return (length, order, isolated class contribution modulo p^a)."""
    r0, roots = polynomial(p, a, offset)
    h = (a-1)*(p-1)
    assert len(roots) < h
    n, size = p**a + offset, p**(a-1)
    assert gcd(*cyclic(h+1, p)) == size
    for r in range(p):
        s = (n+p-1-r)//p
        if s != size:
            assert roots.count(r) >= a
        else:
            assert (r in roots) == (r != r0)
    residue = size*prod(r0-r for r in roots) % p**a
    assert gcd(residue, p**a) == size
    return n, h, residue


def subclass_unit(p, a, j, d):
    """At n=p^a+d, 3|c_h in the cubic examples, or p|c_h in general, contradicts the subbin sizes.

    Here h=(a-1)(p-1), p < d < p^j, and h+1 >= p^j. Subtracting the
    same integer correction as in leading_unit forces every p-class sum
    to be a multiple of s=p^(a-1). As d is coprime to p, one class has
    size s+E with E even and 2 <= E < p^(j-1); its odd sum is +/-s.
    Its E/2 exceptions must cover E subbins of size 1 mod p. Indeed
    modulo p the original sign polynomial has order h+1, so x^(p^j)-1
    divides it there. Each of these E subbins therefore needs at least
    (p+1)/2 exceptions. The same argument applies one grade earlier if
    both c_(h-1) and c_h vanish mod p. In that case subtract
    (x^p-1)(x-1)^(h-2)(A+B(x-1)) with A=c_(h-1)/p and
    B=(c_h-C(p,2)A)/p, integral for odd p. The original polynomial still has
    order h+1 mod p. Return the class, excess size E and total demand.
    """
    assert p >= 3 and p%2 and all(p%i for i in range(2,isqrt(p)+1))
    assert j >= 2 and a >= j+1 and (a-1)*(p-1)+1 >= p**j
    assert p < d < p**j and d%2 and d%p
    n, s = p**a+d, p**(a-1)
    r = next(r for r in range(p) if ((n+p-1-r)//p)%2)
    E = (n+p-1-r)//p-s
    assert 2 <= E < p**(j-1) and E%2 == 0 and s+E < 2*s
    assert s//p**(j-1)%p == 0
    minimum = E*((p+1)//2)
    assert minimum > E//2
    return r, E, minimum


def saturated_roots(p, a, r0):
    """Integer roots for all classes except the constant class of (p-1)(p^a +/- 1)."""
    assert p >= 3 and p % 2 and all(p % i for i in range(2, isqrt(p)+1))
    assert a >= p+1 and r0 in (0, p-1)
    return tuple(r+p*j for r in range(p) if r != r0 for j in range(a-1))


def double_roots(a):
    """Integer roots for the two nonsaturated classes of length 2*3^a-2."""
    return saturated_roots(3, a, 0)


def even_profiles(n, a):
    """The complete mod-3 profiles at even order 2a, by the congruence above."""
    scale = 3**(a-1)
    sizes = [len(range(r, n, 3)) for r in range(3)]
    choices = [[d for d in range(-size, size+1, 2) if d % scale == 0] for size in sizes]
    return {(u,v,w) for u in choices[0] for v in choices[1] for w in choices[2]
            if u+v+w == 0 and (u-v) % (3*scale) == (v-w) % (3*scale) == 0}


def bounds():
    assert gcd(*cyclic(15, 3)) == 2187
    target, roots = polynomial(3, 8, -1)
    assert target == 0 and len(roots) == 9
    def value(i, factors):
        return prod(i-r for r in factors) % 6561
    assert all(value(i, roots) == 0 for i in range(2, 6560, 3))
    assert [sum(value(i, roots) for i in range(r, 6560, 3)) % 6561 for r in (0, 1)] == [4374, 0]

    assert gcd(*cyclic(15, 9)) == 9
    size = len(range(1, 6592, 3))
    subsize = len(range(4, 6592, 9))
    assert size == 2197 and subsize == 732
    assert (size-2187)//2 == 5 < (subsize % 18)//2 == 6

    assert cyclic(16, 3) == [-2187, -2187, 4374]
    assert even_profiles(13120, 8) == {(4374,-2187,-2187), (-4374,2187,2187)}
    roots = double_roots(8)
    assert len(roots) == 14 < 16
    assert all(value(i, roots) == 0 for i in range(13120) if i % 3)
    assert sum(value(i, roots) for i in range(0, 13120, 3)) % 6561 != 0

    assert even_profiles(13184, 8) == {(-2187,-2187,4374), (2187,2187,-4374)}
    assert gcd(*cyclic(16, 9)) == 9
    sizes = [len(range(r, 13184, 9)) for r in (2,5,8)]
    # Removing one minority sign reduces a class sum by two. Its least
    # cost k solves size-2k = 0 mod 9, so k = 5*size mod 9.
    costs = [5*size % 9 for size in sizes]
    assert costs == [8,8,3] and sum(costs) > (sum(sizes)-4374)//2 == 10
    return {(6560, 14), (6592, 14), (13120, 15), (13184, 15)}


if __name__ == '__main__':
    bounds()
    for case in ((3, 4, -1), (5, 4, -1), (7, 4, -1), (3, 8, -1)):
        leading_unit(*case)
    for case in ((3,6,2,7),(3,7,2,5),(3,14,3,17),(5,7,2,7)):
        subclass_unit(*case)
