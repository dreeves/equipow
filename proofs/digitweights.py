"""Physical order restrictions for rules depending on Hamming weights of digit groups.

A translated radial rule has one sign for each Hamming weight after complementing
chosen input bits. For two groups at length 65536, the mod-three contrast forces
all signed bit weights within each group to agree modulo three. Complementing
whole groups then puts every surviving rule in the same coordinate convention.
"""
from itertools import combinations
from math import comb

K=16
N=1<<K
# Complement odd-numbered positions (starting at bit zero). In the new bits y,
# the original index is OFFSET + sum((-2)^j y_j). All steps are one modulo three.
OFFSET=sum(1<<j for j in range(1,K,2))
STEPS=tuple((-2)**j for j in range(K))


def radial_order(signs):
    """First nonzero Walsh level, equal to the exact order for every translation."""
    assert signs and all(abs(s)==1 for s in signs)
    k=len(signs)-1
    def coefficient(h):
        return sum((-1)**a*comb(h,a)*comb(k-h,b)*signs[a+b]
                   for a in range(h+1) for b in range(k-h+1))
    return next(h for h in range(k+1) if coefficient(h))


def swap_pairs(a,b,mask):
    """Number of swapped pairs whose actual residues are 1 and 2."""
    assert 0<=a<b<K and 0<=mask<N
    counts=[1,0,0]
    for j in set(range(K))-{a,b}:
        counts=[counts[r]+counts[(r-(1<<j))%3] for r in range(3)]
    pair=(1<<a)|(1<<b)
    x=((1<<a)^mask)&pair
    y=x^pair
    return sum(counts[r] for r in range(3) if {(r+x)%3,(r+y)%3}=={1,2})


def orbits(h,r):
    """Size of each orbit (i,j) in cubic class r, for groups of h and K-h digits."""
    return [(comb(h,i)*comb(K-h,j),i,j) for i in range(h+1)
            for j in range(K-h+1) if (OFFSET+i+j)%3==r]


def supports(orbits,total):
    """Subsets of whole orbits with a prescribed total number of positions."""
    choices=sorted((item for item in orbits if item[0]<=total),reverse=True)
    tail=[0]*(len(choices)+1)
    for i in reversed(range(len(choices))):
        tail[i]=tail[i+1]+choices[i][0]
    def choose(i,needed,used):
        if needed==0:
            yield used
            return
        if needed>tail[i]:
            return
        w,a,b=choices[i]
        yield from choose(i+1,needed,used)
        if w<=needed:
            yield from choose(i+1,needed-w,used+((a,b),))
    return choose(0,total,())


def exception_weights(h,selected):
    """Orbit counts with zero, one, or two specified bits required to be set."""
    def ways(n,j):
        return comb(n,j) if 0<=j<=n else 0
    return tuple(sum(ways(h-u,a-u)*ways(K-h-v,b-v) for a,b in selected)
                 for u,v in ((0,0),(1,0),(0,1),(2,0),(0,2),(1,1)))


def group_values(group):
    """Sums and squared sums of the signed binary steps in each group."""
    u=sum(STEPS[j] for j in group)
    p=sum(STEPS[j]**2 for j in group)
    return u,sum(STEPS)-u,p,sum(x*x for x in STEPS)-p


def moments(weights,groups):
    """Sum 1, i, i^2 over all exception positions exactly."""
    n,a,b,aa,bb,ab=weights
    u,v,p,q=groups
    delta=a*u+b*v
    sq=a*p+b*q+aa*(u*u-p)+bb*(v*v-q)+2*ab*u*v
    return n,n*OFFSET+delta,n*OFFSET**2+2*OFFSET*delta+sq


def candidates():
    """First/second moment survivors and each remaining signed third moment mod 2187."""
    modulus=3**8
    total1=sum(range(1,N,3))
    total2=sum(i*i for i in range(1,N,3))
    count,residues=[],[]
    for h in range(K//2+1):
        # Other orientations follow by negation; complementing all input bits
        # interchanges residues 1 and 2. Class zero must split exactly in half.
        n1=n2=0
        if next(supports(orbits(h,0),10923),None) is not None:
            records=[(exception_weights(h,e),frozenset(e)) for e in supports(orbits(h,1),1081)]
            buckets={}
            for group in combinations(range(K),h):
                values=group_values(group)
                u=values[0]%modulus
                if u not in buckets:
                    v=(sum(STEPS)-u)%modulus
                    buckets[u]=[(w,e) for w,e in records
                                if (2*(w[0]*OFFSET+w[1]*u+w[2]*v)-total1)%modulus==0]
                for w,e in buckets[u]:
                    n1+=1
                    n,s1,s2=moments(w,values)
                    assert n==1081 and (2*s1-total1)%modulus==0
                    if (2*s2-total2)%modulus:
                        continue
                    n2+=1
                    mask=sum(1<<j for j in group)
                    def sign(i):
                        y=i^OFFSET
                        a=(y&mask).bit_count()
                        return 1-2*((a,y.bit_count()-a) in e)
                    residues.append(sum(sign(i)*i**3 for i in range(1,N,3))%2187)
        count.append((n1,n2))
    return count,residues


if __name__=='__main__':
    counts,residues=candidates()
    assert all(residues) and len(residues)==sum(b for a,b in counts)
    print(counts, residues)
