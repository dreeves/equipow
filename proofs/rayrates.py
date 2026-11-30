"""Integer checks for index.html#prime-power-rays.

The pair (p,j) minimizes phi(p^j)/log_2(p) over prime powers which never
divide a*b^k. Integer powers compare the ratios without rounding.
"""
from collections import deque
from math import gcd, isqrt, lcm


def obstruction(a,b):
    assert a>=1 and b>=2 and b%2==0
    best=None
    p=3
    while True:
        if b%p and all(p%d for d in range(2,isqrt(p)+1)):
            j=1
            while a%p**j==0:
                j+=1
            degree=(p-1)*p**(j-1)
            if best is None or best[0]**degree < p**best[2]:
                best=p,j,degree
            if j==1:
                return best[:2]
        p+=2


def orbit(p,e,w):
    """Product of 1-w*x^d in Z[x]/(x^e-1), over one joint residue period."""
    assert p>=3 and all(p%d for d in range(2,isqrt(p)+1)) and e>=1
    poly=[1]+[0]*(e-1)
    for d in range(lcm(p,e)):
        if d%p:
            poly=[c-w*poly[(h-d)%e] for h,c in enumerate(poly)]
    return poly


def reduced(poly,f):
    """Remainder at a primitive root, by exact monic polynomial division."""
    assert f[-1]==1
    a=list(poly)
    for i in reversed(range(len(a)-len(f)+1)):
        c=a[i+len(f)-1]
        for j,g in enumerate(f):
            a[i+j]-=c*g
    return a[:len(f)-1]


def residues(radix,centers):
    """A shortest sum of centers in each class of the finite cyclic group."""
    assert radix>=2 and centers and gcd(radix,*centers)==1
    parent={0:()}
    pending=deque([0])
    while pending:
        r=pending.popleft()
        for c in centers:
            t=(r+c)%radix
            if t not in parent:
                parent[t]=parent[r]+(c,)
                pending.append(t)
    assert len(parent)==radix
    return [parent[t] for t in range(radix)]


if __name__=='__main__':
    from primerates import cyclotomic
    for e in (3,6,9,15,18,25,27):
        for w in (-2,-1,1,2):
            c=sum(w**(i*(e//3)) for i in range(3)) if e%3==0 else (1-w**e)**2
            f=cyclotomic(e)
            assert reduced(orbit(3,e,w),f)==[c]+[0]*(len(f)-2)
    assert len(residues(30,(6,10,15)))==30
    for a in (1,3,15,3*5*7*11*13*17):
        p,j=obstruction(a,2)
        print(f'At lengths {a} times a power of two, the limiting prime-power bound comes from {p**j}.')
