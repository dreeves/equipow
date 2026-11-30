"""Exact length of a sparse sign transport with sources on both sides of the seam.

The original half has positions i+1/2. Correcting the same discrepancy at
−i−1/2 with the reflection sign leaves all required centered moments unchanged.
Padding by s gives the first s positive sources their own additional, negative
source. The ordinary signs themselves are reconstructed by symthreshold.transport.
"""
from symthreshold import differences


def _geometric(g,d,j):
    """Multiply by 1+x^d+...+x^((j-1)d) using its two-term numerator."""
    n=j*d
    result=[x-y for x,y in zip(g+[0]*n,[0]*n+g)]
    for k in range(d,len(result)):
        result[k]+=result[k-d]
    assert not any(result[-d:])
    return result[:-d]


def _pad(g,missing,j):
    """Supply the missing modulo-two multiplicity using its binary expansion."""
    assert missing>=0
    for i in range(missing.bit_length()):
        if missing>>i&1:
            g=_geometric(g,1<<i,j)
    return g


def stride_coefficients(v,r,counts):
    """Complete binary and triple-binary difference strides to length 3·2^v."""
    T=1<<v
    assert v>=1 and r>=1 and sum(c for d,c in counts)==r
    assert all(d>0 and d//(d&-d) in (1,3) and c>0 for d,c in counts)
    g=list(differences(tuple(d for d,c in counts for _ in range(c))))
    g=_pad(g,T-1-sum((d&-d)*c for d,c in counts),2)
    g=_pad(g,T-sum((d&-d)*c for d,c in counts if d%3==0),3)
    assert len(g)==3*T and all(z%2 for z in g)
    return tuple(g)


def odd_coefficients(v,r,j,t):
    """A length-j·2^v integer prefix with t of its Vandermonde triples dilated by j."""
    T=1<<v
    h,a=divmod(r,3)
    assert v>=1 and r>=1 and j>1 and j%2 and 0<=t<=h
    assert 4*h+a<T
    g=list(differences((1,1,2)*(h-t)+(j,j,2*j)*t+(1,)*a))
    g=_pad(g,T-1-4*h-a,2)
    g=_pad(g,T-4*t,j)
    assert len(g)==j*T and all(z%2 for z in g)
    return tuple(g)


def load(g,pad):
    """Largest number of stencil copies assigned to any one source."""
    b=len(g)//2
    assert b>0 and len(g)==2*b and 0<=pad<=b and all(z%2 for z in g)
    peaks=[(abs(z)-1)//2 for z in g[b:]]
    return max([(z+1)//2 for z in peaks[:pad]]+peaks[pad:])


def length(g,pad,P,H,groups):
    """Check the stated number of filler groups and return the exact length."""
    assert P>=2 and H>=2 and H%2==0 and groups>=1
    A=H*groups
    assert A>=max(1,(P-1)*load(g,pad))
    return len(g)+(len(g)+2*pad)*P*A
