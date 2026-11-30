"""Construct the all-odd prefixes in index.html#valuation-length, with exact arithmetic."""
from math import comb, lcm
from symthreshold import differences


def prefix(v, m, steps):
    """Complete a difference product modulo two and lift its quotient to 0/1."""
    assert v>0 and all(d>0 for d in steps)
    q=lcm(*(d//(d&-d) for d in steps))
    T=1<<v
    a=m-len(steps)
    deficit=T-1-sum(d&-d for d in steps)
    assert 0<=deficit<T
    parts=[1<<i for i in range(v) if deficit&(1<<i)]
    assert len(parts)<=a<=deficit
    while len(parts)<a:
        largest=max(parts)
        parts.remove(largest)
        parts.extend((largest//2,largest//2))
    f=differences((*steps,*(q*d for d in parts)))
    divisor=sum((c%2)<<i for i,c in enumerate(f))
    remainder=(1<<(q*T))-1
    # Monic division in F_2[x]. Each selected shift is a 1 in the quotient.
    shifts=[]
    while remainder:
        i=remainder.bit_length()-divisor.bit_length()
        assert i>=0
        shifts.append(i)
        remainder^=divisor<<i
    quotient=[0]*(shifts[0]+1)
    coeffs=[0]*(q*T)
    for i in shifts:
        quotient[i]=1
        for j,c in enumerate(f):
            coeffs[i+j]+=c
    return tuple(coeffs),tuple(quotient)


def marked_center(m, center, marker):
    """Attach an exact-order marker to both ends with the required reflection."""
    sign=(-1)**m
    assert center[::-1]==tuple(sign*z for z in center)
    right=tuple(sign*z for z in reversed(marker))
    for orientation in (1,-1):
        coeffs=tuple(orientation*z for z in marker)+center+tuple(orientation*z for z in right)
        if sum(z*comb(i,m) for i,z in enumerate(coeffs)):
            return coeffs
    raise AssertionError('The marker has zero leading coefficient.')


if __name__=='__main__':
    for v,m,steps in ((6,24,(6,1,3)*6),(5,21,(2,1,3,5)*4),(6,24,(6,1,9)*5)):
        coeffs,quotient=prefix(v,m,steps)
        assert all(z%2 for z in coeffs) and sum(quotient)%2
        assert coeffs[::-1]==tuple((-1)**m*z for z in coeffs)
        jet=[sum(z*comb(i,j) for i,z in enumerate(coeffs)) for j in range(m+1)]
        assert jet[:-1]==[0]*m and jet[-1]
        print(f'order {m}, odd prefix length {len(coeffs)}, binary quotient weight {sum(quotient)}')
