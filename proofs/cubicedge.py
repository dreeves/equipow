"""Cubic residue classes with very few minority signs. Use Python 3.

At order 2a the cubic sums are multiples of s=3^(a-1), congruent mod 3s.
If each size is below 3s, parity and zero sum force the even class to
have magnitude 2s and both odd classes magnitude s. At order 2a-1 each
sum is a multiple of s; below size 2s both odd classes have magnitude s.
Global negation makes the chosen sum positive. If its size is D+E, it
has exactly E/2 negative signs. Both arguments concern unrestricted sign sequences.
"""
from functools import cache
from itertools import product
from math import comb
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from primepower import cyclic, even_profiles


def content(m,q):
    """A proved common cubic divisor of (x-1)^m modulo x^q-1, q=3^j.

    In y=x-1 the coefficient binom(q,i) of the reduction of y^q has
    valuation j-v3(i), at least ceil((q-i)/(2h)) for h=q/3. The latter
    is two only for i<h. Induct on m in the cyclic quotient.
    """
    assert q>=3 and m>=0
    power=q
    while power%3==0:
        power//=3
    assert power==1
    h=q//3
    return 3**max(0,(m-h)//(2*h))


def edge(n,m,q,divisor=3):
    """Return E and the least total minority count certified in q-classes.

    For 0<E<=(divisor-1)h, a subclass with increment a above baseline
    D/h needs a/2 exceptions if a is even and (a+divisor)/2 if odd.
    At least one increment is odd unless 2h divides E.
    """
    a=(m+1)//2
    s=3**(a-1)
    D=s if m%2 else 2*s
    assert n>0 and n%2==0 and n%3 and m>=q>=3
    h=q//3
    assert divisor>=3 and D%(divisor*h)==0 and content(m,q)%divisor==0
    sizes=[(n+2-j)//3 for j in range(3)]
    assert max(sizes)<D+s
    r=next(j for j,size in enumerate(sizes) if size%2==D%2)
    E=sizes[r]-D
    assert E>=0
    # Each subclass sum is zero modulo the certified divisor. Its size
    # minus twice its minority count is that sum.
    inv=pow(2,-1,divisor)
    size,larger=divmod(sizes[r],h)
    cost=(h-larger)*(inv*size%divisor)+larger*(inv*(size+1)%divisor)
    return E,cost


@cache
def weights():
    """Period-27 weights on one cubic class that annihilate order 13."""
    data=((9,lambda t:t),(9,lambda t:comb(t,2)),(3,lambda t:comb(t,3)),
          (2187,lambda t:1-729*comb(t,4)))
    for modulus,f in data:
        w=[0]*27
        w[::3]=[f(t) for t in range(9)]
        assert all(sum((-1)**j*comb(13,j)*w[(i+j)%27] for j in range(14))%modulus==0
                   for i in range(27))
    return data


def digit_profiles(S,D):
    """Possible exception counts in the three low digits for a class of size S."""
    assert 0<=D<=S and (S-D)%2==0 and D%729==0
    for modulus,f in weights():
        assert all((f(t)-f(t%9))%modulus==0 for t in range(S))
    k=(S-D)//2
    # Signed moments of binom(t,j), for j=1,...,4. The fourth uses
    # D-729*sum(e_t*binom(t,4))=0 mod 2187.
    A,B,Y,Z=[(comb(S,j+1)-u)*pow(2,-1,q)%q
             for j,u,q in ((1,0,9),(2,0,9),(3,0,3),(4,D//729,3))]
    out=[]
    for c in range(k+1):
        for b in range(k-c+1):
            # t=x+3y; b,c count x=1,2. Y=sum y, Z=sum xy mod 3.
            if (b+2*c+3*Y-A)%9 or (c+3*(Y+Z)-B)%9:
                continue
            counts=(k-b-c,b,c)
            possible=[range(3) if size else (0,) for size in counts]
            if any(sum(y)%3==Y and (y[1]+2*y[2])%3==Z for y in product(*possible)):
                out.append(counts)
    return out


@cache
def bounds():
    out=set()
    for n in (4384,4400,4448):
        sizes=[len(range(j,n,3)) for j in range(3)]
        r=next(j for j,size in enumerate(sizes) if size%2==0)
        profile=tuple(1458 if j==r else -729 for j in range(3))
        assert even_profiles(n,7)=={profile,tuple(-x for x in profile)}
        assert not digit_profiles(sizes[r],1458)
        out.add((n,13))
    assert all(c%3==0 for c in cyclic(14,9)) and edge(4384,14,9)==(4,5)
    for n,m in ((19712,17),(19744,17),(39424,18)):
        E,cost=edge(n,m,9,9)
        assert cost>E//2
        out.add((n,m-1))
    # This upper bound has an exact order-16 lower witness.
    assert edge(39392,18,9,9)==(8,13)
    return out


SIDES={19712:(7840,),19744:(8192,960),39392:(8192,8192,1632,960)}


def reflected(n,sequences):
    """Wrap the supplied signed atoms around the specified order-16 center."""
    from symcenters import coefficients
    side=tuple(s for size in SIDES[n] for s in sequences[size])
    if n==19712:
        a=sequences[2016]
        center=a+tuple(-z for z in a)
    else:
        center=sequences[1440]
    w=side+center+side[::-1]
    if not coefficients(w,16)[16]:
        w=side+tuple(-z for z in center)+side[::-1]
    assert len(w)==n
    return w


@cache
def higher_witness(n):
    """Expand the exact-order reflected sequences at the two larger cubic boundaries."""
    from first16 import sequences
    if n==39424:
        w=higher_witness(19712)
        return w+tuple(-s for s in w)
    atoms={size:min(sequences((size,15))) for size in SIDES[n]}
    k,m=(2016,15) if n==19712 else (1440,16)
    atoms[k]=min(sequences((k,m)))
    return reflected(n,atoms)


if __name__=='__main__':
    for n,m in sorted(bounds()):
        print(n,m)
