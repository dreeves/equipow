"""The multiplicity at -1 of any 480:13 Littlewood polynomial is between two and eight.

Run python3 -B proofs/root480.py. The derivative estimate and decimation
argument were first checked in the November 23 unrestricted 480 search.
Their derivations are at index.html#root480.
"""
from functools import cache
from itertools import product
from math import comb


@cache
def profiles(n,p,m):
    """Prime class sums in their physical capacities and order-m residue grid."""
    k,s=divmod(m-1,p-1)
    q=p**k
    sizes=[len(range(i,n,p)) for i in range(p)]
    choices=[range(-h,h+1,2) for h in sizes]
    allowed=[tuple(d for d in row if d%q==0) for row in choices]
    out=[]
    for head in product(*allowed[:-1]):
        d=head+(-sum(head),)
        if d[-1] in allowed[-1] and all(sum(z//q*comb(i,j) for i,z in enumerate(d))%p==0
                                       for j in range(1,s+1)):
            out.append(d)
    return tuple(out)


def low_norm_elevens():
    """Rule out every normalized 11-profile with squared length less than 12."""
    sizes=[len(range(i,480,11)) for i in range(11)]
    rows=[tuple(z for z in range(-3,4) if (z-h)%2==0) for h in sizes]
    def visit(d,left):
        if len(d)==11:
            if sum(d)==0 and all(sum(comb(i,j)*z for i,z in enumerate(d))%11==0 for j in (1,2)):
                yield d
            return
        for z in rows[len(d)]:
            if z*z<=left:
                yield from visit(d+(z,),left-z*z)
    return list(visit((),11))


def class_max(ordered,k):
    """Largest signed total with exactly k plus signs, weights descending."""
    return 2*sum(ordered[:k])-sum(ordered)


def twice_slope_bound():
    sizes=[len(range(r,480,11)) for r in range(11)]
    options=[tuple(g for g in range(-4,5) if abs(11*g)<=h and (h-g)%2==0) for h in sizes]
    slope=[(2*i-479)*(2*(i%2)-1) for i in range(480)]
    assert not low_norm_elevens()
    largest=0
    for d in profiles(480,7,13):
        h=[c+7*d[i%7] for i,c in enumerate(slope)]
        dcost=7*sum(z*z for z in d)
        for e in profiles(480,13,13):
            w=[a+13*e[i%13] for i,a in enumerate(h)]
            base=-dcost-13*sum(z*z for z in e)
            bound=base+sum(map(abs,w))
            if bound>=65536:
                bound=base-480*12
                for r,options_r in enumerate(options):
                    ordered=sorted(w[r::11],reverse=True)
                    bound+=max(class_max(ordered,(sizes[r]+11*g)//2)+480*g*g for g in options_r)
            largest=max(largest,bound)
    return largest


def half_counts(k):
    """Compatible ordered pairs of physical mod-7 profiles, before/after the jet."""
    def passes(d):
        return all(sum(z*((a-r)**7-7*a) for a,z in enumerate(d))%343==0
                   for r in range(7) if abs(d[r])==len(range(r,240,7)))
    def placed(d,j):
        return tuple(d[(4*(i-j))%7] for i in range(7))
    ds=profiles(240,7,k)
    even={placed(d,0):passes(d) for d in ds}
    odd={placed(d,1):passes(d) for d in ds}
    both=left=0
    for full in profiles(480,7,13):
        for e,ok in even.items():
            o=tuple(x-y for x,y in zip(full,e))
            if o in odd:
                both+=1
                left+=ok and odd[o]
    return both,left


if __name__=='__main__':
    bound=twice_slope_bound()
    print('Upper bound on twice the absolute alternating first moment:',bound)
    assert bound<65536
    for k in (8,9):
        counts=half_counts(k)
        print('Multiplicity',k,'compatible profiles before and after the local moment check:',*counts)
        assert (counts[1]==0)==(k==9)
