"""Construct feasible dyadic sign-class sums at a fixed modulus.

The cap and the three parent sums need only Python. The finite cyclotomic
lifts use SymPy over the rationals; the final vectors consist of integers.
"""
from itertools import permutations


def floor_log3_pow2(k):
    n=1<<k
    lo,hi=0,k+1
    while hi-lo>1:
        h=(lo+hi)//2
        if 3**h<=n:
            lo=h
        else:
            hi=h
    return lo


def cap(k):
    """Largest order allowed at length 2^k by its three class sums."""
    assert k>=1
    if k<=4:
        return k
    return floor_log3_pow2(k)+floor_log3_pow2(k-1)


def profile(k):
    """A mod-three profile attaining the cap, with smallest maximum entry."""
    m=cap(k)
    n=1<<k
    q=3**((m-1)//2)
    shapes=[(-q,0,q)] if m%2 else [(q,q,-2*q),(-3*q,0,3*q)]
    sizes=[(n+2-i)//3 for i in range(3)]
    for shape in shapes:
        for d in permutations(shape):
            if all(abs(a)<=b and (a-b)%2==0 for a,b in zip(d,sizes)):
                return d
    raise AssertionError((k,m,sizes))


def projector(M,e):
    """The integer polynomial taking value M only at primitive e-th roots."""
    assert M>=1 and e>=1 and M%e==0
    # Sum of the Ramanujan sums over divisors d of q is q when q|i,
    # and zero otherwise, by geometric summation over all q-th roots.
    sums={}
    for q in range(1,e+1):
        if e%q==0:
            sums[q]=[q*(i%q==0)-sum(row[i] for d,row in sums.items() if q%d==0)
                     for i in range(e)]
    return sums[e]*(M//e)


def round_cyclic(values,H):
    """Keep the components killed by H; round away the others in physical coordinates."""
    from sympy import Poly, QQ, symbols
    x=symbols('x')
    M=len(values)
    as_poly=lambda c: Poly.from_list(list(reversed(c)),x,domain=QQ)
    P,B=as_poly(values),as_poly(H)
    circle=Poly(x**M-1,x,domain=QQ)
    high=circle.exquo(circle.gcd(B))
    assert high.degree()>0
    real=((-P*(2*B).invert(high))%high)
    rounded=as_poly([round(real.nth(i)) for i in range(real.degree()+1)] if real else [0])
    out=(P+2*B*rounded)%circle
    return [int(out.nth(i)) for i in range(M)]


def lift(k,M):
    """Round the primitive-root components of a parity-correct lattice vector."""
    from sympy import Poly, QQ, cyclotomic_poly, divisors, symbols
    x=symbols('x')
    poly=lambda p: Poly(p,x,domain=QQ)
    n=1<<k
    m=cap(k)
    assert M%6==0 and n>=m+2
    circle=poly(x**M-1)
    # In characteristic two, each binary digit contributes 1+x^(2^j).
    q=[1]+[0]*(M-1)
    power=n-m-2
    step=1
    while power:
        if power%2:
            q=[c^q[(i-step)%M] for i,c in enumerate(q)]
        power//=2
        step=2*step%M
    seed=((poly(x-1)**m)*poly(x+1))%circle
    def reflected(f):
        f=f%circle
        return poly(sum((-1)**m*f.nth(i)*x**((n-1-i)%M) for i in range(M)))
    P=(seed*poly(sum(c*x**i for i,c in enumerate(q))))%circle
    assert P==reflected(P)
    cube=poly(x*x+x+1)
    desired=poly(sum(c*x**i for i,c in enumerate(profile(k))))
    change=(((desired-P)*seed.invert(cube))%cube)*QQ(1,2)
    assert all(c.q==1 for c in change.all_coeffs())
    h=(2*(n-2-m))%3
    scalar=(change*poly(x**((-h)%3)))%cube
    assert scalar.degree()<=0
    # The trace of -z at a primitive cube root is 1.
    adjust=-2*seed*scalar*poly(x**((h+1)%3))
    P=(P+adjust+reflected(adjust))%circle
    for e in divisors(M):
        if e<=3:
            continue
        f=poly(cyclotomic_poly(e,x))
        prime=f.eval(1)
        blocks,rem=divmod(m,f.degree())
        # For a non-prime-power conductor, x-1 is a unit at this component.
        short=(poly(x-1)**rem)*prime**blocks if prime>1 else poly(1)
        basis=2*circle.exquo(f)*short
        target=((P*basis.invert(f))%f)*QQ(1,2)
        nearest=poly(sum(round(target.nth(i))*x**i for i in range(f.degree())))
        adjust=-basis*nearest
        P=(P+adjust+reflected(adjust))%circle
    d=[P.nth(i) for i in range(M)]
    assert all(c.q==1 for c in d)
    return [int(c) for c in d]


def opposite_halves(k,q):
    """Integrate the full profile at a fixed odd period to get a signed half.

    For large enough k (depending on q), these counts fit in length 2^(k-1).
    Put each class's plus signs first and use the opposite half for the
    remainder. Its true first moment is nonzero. The uniform varying-q
    estimate on the page applies the spectral rounding to the half directly.
    """
    assert q%2==1 and q%3==0
    L=1<<(k-1)
    d=lift(k,2*q)
    parent=[d[j]+d[j+q] for j in range(q)]
    assert sum(parent)==0
    b=[0]*q
    j=0
    for _ in range(1,q):
        i=(j+L)%q
        b[i]=b[j]+parent[i]
        j=i
    assert parent[0]==-b[j]
    lower,upper,total=min(b),max(b),sum(b)
    midpoint=-(upper+lower)//2
    size=(L+q-1)//q
    # Translating all counts leaves every difference unchanged; pick a
    # centered admissible parity with nonzero total to force true order one.
    shift=min((t for t in range(midpoint-3,midpoint+4)
               if (t-size)%2==0 and total+q*t),
              key=lambda t:max(abs(lower+t),abs(upper+t)))
    counts=[x+shift for x in b]
    assert all(abs(x)<=(L+q-1-j)//q and (x-(L+q-1-j)//q)%2==0
               for j,x in enumerate(counts))
    return counts


if __name__=='__main__':
    for k,M in ((96,6),(128,18),(160,30),(220,60)):
        d=lift(k,M)
        slack=min(((1<<k)+M-1-i)//M-abs(c) for i,c in enumerate(d))
        assert slack>=0
        print(f'Exponent {k}, order {cap(k)}, period {M}, smallest spare class capacity {slack}.')
