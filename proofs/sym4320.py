#!/usr/bin/env python3
"""Standalone stdlib-only proof checker for the parity obstruction to BGPW's Symmetry Conjecture
at n = 4320, m = 20, the antisymmetric quadratic Gauss-sum profile at 4320:21, and the uniqueness
of n = 4320 across the small Gauss-sum obstruction families (Gemini Neon, 2026-12-05).

Run from anywhere (standard library only):
    python3 -B -I -S proofs/sym4320.py

Claims verified in exact integer arithmetic:
1. Parity obstruction (general p == 3 mod 4, specializing to p = 7, s = 3, n = 4320):
   No symmetric Littlewood polynomial of length n = 4320 = 7*617 + 1 has order >= 19
   (and in particular none has order >= 20).
2. Antisymmetric Gauss-sum admissibility at n = 4320, m = 21:
   D_r = -343 * (r/7) satisfies sum D_r = 0, D_{(n-1-r) mod 7} = -D_r, parity and magnitude
   bounds |D_r| <= sizes[r], the exact cyclotomic identity (sum (r/7) x^r)^2 == -7 mod Phi_7(x)
   (hence D(zeta_7)^2 = -7^7 and exact p_7-valuation 21), and binomial vanishing mod 7 through
   degree 2 (nonzero at degree 3).
3. Family uniqueness for p in {3, 7, 11} and s in {1, 2, 3}:
   For p = 3, m_obs = 2s + 1 > 2s = m_even never obstructs the even order below m_anti.
   Among all p in {7, 11}, s in {1, 2, 3} and all odd k in [p^s, 2*p^s - 2] with
   period(m_anti) | (p*k + 1), n = 4320 at (p=7, s=3, m_anti=21) is the unique length surviving
   BGPW Divisibility, BGPW Proposition 4.4, cyclotomic norm bounds, and mod-3/mod-5 divisibility.
   In particular, at (p=7, s=3) the only multiples of 96 are 2976, 3648, and 4320, and mod-5
   divisibility by 5^5 = 3125 kills 2976 (odd class size 595) and 3648 (odd class size 729).
"""
from math import comb, gcd


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def poly_mod_xm_minus_1(coeffs, m):
    out = [0] * m
    for i, c in enumerate(coeffs):
        out[i % m] += c
    return out


def x_minus_1_pow_mod(p, order):
    """Exact coefficients of (x - 1)^order modulo x^p - 1."""
    assert p >= 2 and order >= 1, (p, order)
    coeffs = [(-1) ** (order - j) * comb(order, j) for j in range(order + 1)]
    return poly_mod_xm_minus_1(coeffs, p)


def legendre(r, p):
    """Legendre symbol (r / p) for odd prime p."""
    assert p >= 3 and is_prime(p), p
    r %= p
    if r == 0:
        return 0
    v = pow(r, (p - 1) // 2, p)
    assert v in (1, p - 1), (r, p, v)
    return 1 if v == 1 else -1


def check_parity_obstruction(p, s, n):
    """Verify the symmetric parity obstruction at prime p == 3 (mod 4), s >= 1, n = p*k + 1.

    Requires k odd and p^s <= k < 2*p^s - 1, giving class sizes [k+1, k, ..., k] and proving
    no symmetric Littlewood polynomial of length n has order >= s*(p - 1) + 1.
    """
    assert is_prime(p) and p % 4 == 3, f'require prime p == 3 mod 4, got {p}'
    assert s >= 1, s
    assert (n - 1) % p == 0, (n, p)
    k = (n - 1) // p
    div = p ** s
    assert k % 2 == 1, f'require odd k = (n - 1)/p, got {k}'
    assert div <= k < 2 * div - 1, f'require {div} <= k < {2 * div - 1}, got k={k}'

    m_obs = s * (p - 1) + 1
    v = x_minus_1_pow_mod(p, m_obs)
    assert sum(v) == 0 and all(c % div == 0 for c in v), (p, m_obs, div, v)

    sizes = [len(range(r, n, p)) for r in range(p)]
    assert sizes == [k + 1] + [k] * (p - 1), sizes
    half = (p - 1) // 2
    assert half % 2 == 1, half
    for r in range(1, half + 1):
        assert (n - 1 - r) % p == p - r
        assert sizes[r] == sizes[p - r] == k

    # Symmetry pairs D_{p - r} = D_r for r = 1..half. Since k is odd and k < 2*p^s - 1 < 3*p^s,
    # each odd multiple D_r of p^s with |D_r| <= k lies in {-p^s, +p^s}.
    # The sum of `half` (odd) terms in {-1, +1} is odd, hence nonzero, so
    # |D_0| = 2 * p^s * |sum_{r=1}^half (D_r / p^s)| >= 2 * p^s > k + 1 = sizes[0].
    assert 2 * div > sizes[0], (2 * div, sizes[0])
    if half <= 10:
        for mask in range(1 << half):
            s_half = sum(div if (mask >> i) & 1 else -div for i in range(half))
            d0 = -2 * s_half
            assert abs(d0) >= 2 * div > sizes[0], (mask, d0, sizes[0])

    return {
        'n': n, 'p': p, 's': s, 'k': k, 'm_obs': m_obs,
        'divisor': div, 'sizes': sizes, 'min_abs_d0': 2 * div,
    }


def check_gauss_sum_profile(p, s, n):
    """Verify exact admissibility and p_p-valuation of the antisymmetric quadratic Gauss-sum profile."""
    assert is_prime(p) and p % 4 == 3, p
    assert s >= 1 and (n - 1) % p == 0, (p, s, n)
    k = (n - 1) // p
    div = p ** s
    assert k % 2 == 1 and k >= div, (k, div)

    half = (p - 1) // 2
    m_anti = s * (p - 1) + half
    assert m_anti % 2 == 1, m_anti

    sizes = [len(range(r, n, p)) for r in range(p)]
    leg = [legendre(r, p) for r in range(p)]
    D = [-div * u for u in leg]
    assert sum(D) == 0
    for r in range(p):
        assert D[(n - 1 - r) % p] == -D[r], (r, D)
        assert abs(D[r]) <= sizes[r], (r, D[r], sizes[r])
        assert (sizes[r] - D[r]) % 2 == 0, (r, D[r], sizes[r])

    # Exact polynomial identity in Z[x]/(Phi_p(x)): (sum (r/p) x^r)^2 == -p.
    sq = [0] * (2 * p - 1)
    for i in range(p):
        for j in range(p):
            sq[i + j] += leg[i] * leg[j]
    sq_cyc = poly_mod_xm_minus_1(sq, p)
    sq_mod_phi = [c - sq_cyc[p - 1] for c in sq_cyc[:p - 1]]
    assert sq_mod_phi == [-p] + [0] * (p - 2), (p, sq_mod_phi)

    # Equivalently, U(x) = -sum (r/p) x^r has exact order (p - 1)/2 at x = 1 over F_p.
    U = [-u for u in leg]
    for j in range(half):
        assert sum(U[r] * comb(r, j) for r in range(p)) % p == 0, (p, j)
    assert sum(U[r] * comb(r, half) for r in range(p)) % p != 0, (p, half)

    return {
        'n': n, 'p': p, 's': s, 'm_anti': m_anti, 'D': D,
        'sizes': sizes, 'sq_mod_phi': sq_mod_phi,
    }


def check_forced_profile(p, s, n):
    """Return the first order forcing the profile (up to sign), the unrestricted
    upper bound, the profile, and the minimum number of pairs violating the
    opposite reflection law guaranteed by the class sums.

    Let p be an odd prime, h=(p-1)/2, d=p^s, and n=pk+e, where e is ±1,
    k is odd, d <= k, and k+e < 2d. Put L=floor(h/2)+1. At order at least
    s(p-1)+L every sign polynomial has class sums ±d χ(r-r0), where χ is
    the quadratic character and 2r0=n-1 mod p. Its order is at most s(p-1)+h.

    Indeed, in Z[x]/(x^p-1) one has (x-1)^p=p(x-1)H: subtract x^p-1 and
    divide by p, then evaluate at one. Induction makes (x-1)^(s(p-1)+1)
    divisible by d. Each class sum is therefore a multiple of d. The fixed
    class r0 has even size k+e < 2d and sum zero. The other p-1 classes have
    odd size k < 3d, hence sums ±d. Exactly h are positive since F(1)=0.

    At a primitive pth root w, use the valuation v(w-1)=1. Then v(p)=p-1
    by p=product(1-w^j) over 1 <= j < p, each factor a unit times w-1.
    Write z_a for the translated class sums divided by d and U(x)=sum z_a x^a.
    Since F(w)=d w^r0 U(w), v(U(w)) >= L. Its first L Taylor coefficients
    vanish mod p: the first nonzero one below L would give the valuation,
    as L < p-1. Binomial coefficients through degree L-1 give the same
    conditions as powers. Thus sum_a z_a a^j=0 mod p for j < L.

    For 1 <= j < L the sum of jth powers over all nonzero residues vanishes
    too, so it vanishes separately on each sign set. By Newton's identities
    their monic root polynomials are X^h+A and X^h+B with deg A,B <= h-L.
    Their product is X^(2h)-1. Since deg AB < h, comparing degrees >= h
    gives A+B=0, then AB=-1. Thus A and B are the opposite constants ±1:
    the two sets are the nonzero squares and nonsquares.

    For χ(a)=a^h mod p the first nonzero power sum has degree h, since
    sum_{a≠0} a^(2h)=-1 mod p. This gives v(U(w))=h and the upper bound.
    The prescribed sums have reflection sign χ(-1)=(-1)^h. In each of
    the h nonzero class pairs their discrepancy from the opposite law
    is 2d. Each violating coefficient pair accounts for at most two units.
    """
    assert is_prime(p) and p % 2 and s >= 1, (p, s)
    k = (n + p//2) // p
    e = n - p*k
    d = p**s
    assert abs(e) == 1 and k % 2 and d <= k and k+e < 2*d, (p, s, n)
    h = (p-1)//2
    base = s*(p-1)
    assert gcd(*x_minus_1_pow_mod(p, base+1)) % d == 0
    fixed = (n-1)*pow(2, -1, p) % p
    character = tuple(legendre(r-fixed, p) for r in range(p))
    moments = [sum(z*comb(r, j) for r, z in enumerate(character)) % p for j in range(h+1)]
    assert moments[:h] == [0]*h and moments[h] != 0
    return base + h//2 + 1, base + h, tuple(d*z for z in character), h*d


def norm_bound_ok(n, m, q):
    """Necessary cyclotomic norm condition at prime q not dividing n: q^m <= (sum D_r^2...) <= n^(q-1),
    tightened for q = 3 by |F(zeta_3)|^2 <= 3 * ceil(n/3)^2 (exact integer test q^m <= n^(q-1))."""
    assert is_prime(q) and n % q != 0
    if q == 3:
        m3 = (n + 2) // 3
        return 3 ** m <= 3 * m3 * m3
    return q ** m <= n ** (q - 1)


def prop44_bound(n):
    """BGPW Proposition 4.4 upper bound on order at length n."""
    t = n & -n
    return t - 2 if n < (1 << (t - 1)) else t - 1


def verify_family_uniqueness():
    """Scan p in {3, 7, 11}, s in {1, 2, 3} for admissible Gauss-sum parity obstruction candidates."""
    for s in (1, 2, 3):
        m_obs = 2 * s + 1
        m_anti = 2 * s + 1
        m_even = m_anti - 1
        assert m_obs > m_even, (s, m_obs, m_even)

    survivors = []
    details = {}
    for p in (7, 11):
        for s in (1, 2, 3):
            m_obs = s * (p - 1) + 1
            m_anti = s * (p - 1) + (p - 1) // 2
            m_even = m_anti - 1
            assert m_obs <= m_even
            per = 1 << m_anti.bit_length()
            rows = []
            for k in range(p ** s, 2 * (p ** s) - 1):
                if k % 2 == 0:
                    continue
                n = p * k + 1
                if n % per != 0:
                    continue
                reasons = []
                if prop44_bound(n) < m_anti:
                    reasons.append(f'prop44={prop44_bound(n)}')
                for q in (3, 5, 7, 11, 13, 17, 19, 23, 29):
                    if n % q == 0:
                        continue
                    if not norm_bound_ok(n, m_anti, q):
                        reasons.append(f'norm({q})')
                    if q in (3, 5):
                        g = gcd(*x_minus_1_pow_mod(q, m_anti))
                        odd_sz = [len(range(r, n, q)) for r in range(q) if len(range(r, n, q)) % 2 == 1]
                        if odd_sz and min(odd_sz) < g:
                            reasons.append(f'mod{q}_gcd={g}>odd_sz={min(odd_sz)}')
                rows.append({'n': n, 'k': k, 'reasons': reasons})
                if not reasons:
                    survivors.append((p, s, n, m_anti))
            details[(p, s)] = rows

    assert survivors == [(7, 3, 4320, 21)], survivors
    return {'survivors': survivors, 'details': details}


def main():
    obs = check_parity_obstruction(7, 3, 4320)
    gs = check_gauss_sum_profile(7, 3, 4320)
    fam = verify_family_uniqueness()
    first, last, row, mismatches = check_forced_profile(7, 3, 4320)
    assert tuple(-d for d in row) == tuple(gs['D'])
    assert (first, last, mismatches) == (20, 21, 1029)
    print(f"PROVED: No symmetric Littlewood polynomial of length {obs['n']} has order >= {obs['m_obs']} "
          f"(k={obs['k']} odd, 7^3={obs['divisor']}, |D_0|>={obs['min_abs_d0']}>{obs['sizes'][0]}).")
    print(f"PROVED: Antisymmetric Gauss-sum profile D={gs['D']} at length {gs['n']} has "
          f"D(zeta_7)^2 = -7^7 and exact p_7-valuation {gs['m_anti']}.")
    print(f"PROVED: Unique admissible survivor across p in {{3,7,11}}, s in {{1,2,3}}: {fam['survivors'][0]}.")
    # TODO: Report the unrestricted upper bound and the minimum number of unequal reversed pairs.
    print(f"m*(4320) ≤ {last}. Pro m ≥ {first}, saltem {mismatches} paria signa contraria habent.")


if __name__ == '__main__':
    main()
