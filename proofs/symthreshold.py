"""Reconstruct signs for the proof at index.html#symthreshold.

Python 3, standard library only. Running this file checks the small examples.
The general proof bounds the sequence length. Finding a ternary stencil by enumerating
subsets can take exponential time in the number of available positions.
"""


def prefix(m):
    """The odd integer coefficients of (1-x)^(m-q) (1-x²)^q."""
    assert m>=2
    T = 1 << m.bit_length()
    q = T-1-m
    g = differences([1]*(m-q) + [2]*q)
    assert len(g)==T and all(z%2 for z in g)
    return g


def differences(steps):
    """Integer coefficients of the product of 1-x^step for the given steps."""
    g = [1]
    for step in steps:
        assert step >= 1
        left, right = g+[0]*step, [0]*step+g
        g = [a-b for a,b in zip(left,right)]
    return tuple(g)


def stencil(d):
    """Subtract two 0/1 sequences with equal moments through degree d-1."""
    assert d>=1
    seen = {(0,)*d: 0}
    for i in range((d+1)**3):
        shift = tuple(i**h for h in range(d))
        added = {tuple(a+b for a,b in zip(v,shift)): mask | (1<<i)
                 for v,mask in seen.items()}
        for v,mask in added.items():
            if v in seen:
                other = seen[v]
                difference = mask ^ other
                first = (difference & -difference).bit_length()-1
                signs = [((mask>>j)&1)-((other>>j)&1) for j in range(first,i+1)]
                return tuple(signs[0]*s for s in signs)
        seen.update(added)
    raise AssertionError('Subset moments exceed the pigeonhole bound.')


def center(m,v):
    """Build the symmetric/antisymmetric center with odd quotient by T."""
    return transport(m,v,prefix(m),tuple((-1)**bin(i).count('1') for i in range(1<<(m-1))))


def transport(m,v,g,filler,min_tiles=0,block_padding=0,reflected=0):
    """Use padding for optional virtual sources across the reflection seam."""
    half_length,K,H = len(g)//2,len(v),len(filler)
    assert isinstance(block_padding,int) and block_padding>=0
    assert 0<=reflected<=min(half_length,block_padding)
    B=half_length+block_padding
    assert len(g)==2*half_length and all(x%2 for x in g) and g[::-1]==tuple((-1)**m*x for x in g)
    assert H>0 and H%2==0 and all(abs(x)==1 for x in filler)
    assert all(sum(x*i**j for i,x in enumerate(filler))==0 for j in range(m-1))
    assert all(sum(x*i**j for i,x in enumerate(g))==0 for j in range(m))
    assert min_tiles>=0 and v[0]==1 and all(abs(s)<=1 and isinstance(s,int) for s in v)
    assert all(sum(s*k**h for k,s in enumerate(v))==0 for h in range(m-1))
    half = [1 if z>0 else -1 for z in g[half_length:]]
    c = [(e-z)//2 for e,z in zip(half,g[half_length:])]
    # A centered monomial of the required parity at -i-1/2 equals its
    # value at i+1/2 times (-1)^m. Move half a source across that seam.
    moved = [(abs(z)//2)*(1 if z>=0 else -1) for z in c[:reflected]]
    positive = [z-a for z,a in zip(c[:reflected],moved)] + c[reflected:]
    c = [(-1)**m*a for a in reversed(moved)] + positive
    R = max(map(abs,c))
    # A nonzero reversed stencil contributes zero moments in its own tile.
    # A zero digit takes its cancelling signs from consecutive whole tiles.
    needed = max(1,min_tiles,(K-1)*R)
    tile_count = H*((needed+H-1)//H)
    # The initial physical sources and virtual sources occupy one suffix.
    orientation = [1]*(B-half_length-reflected)+[-1 if z>0 else 1 for z in c]
    for tile in range(tile_count):
        free = filler[tile%H]
        for digit in reversed(v):
            half.extend(sign*digit if digit else free for sign in orientation)
    flipped = set()
    for j,z in enumerate(c,-reflected):
        for r in range(1,abs(z)+1):
            stride = B*(K*r-1)
            for k,digit in enumerate(v[1:],1):
                if digit:
                    pos = j+k*stride
                    assert max(half_length,j+B)<=pos<len(half) and pos not in flipped
                    assert half[pos]==orientation[B-half_length+j]*digit
                    flipped.add(pos)
                    half[pos] *= -1
    return tuple((-1)**m*s for s in reversed(half))+tuple(half)


def witness(m,n,centers):
    """Exact-order sign sequence at an admissible length above the recursive bound in the proof."""
    T = 1 << m.bit_length()
    assert m>=1 and n>=T and n%T==0
    if m==1:
        return (1,)*(n//2)+(-1,)*(n//2)
    q = centers[m] if (n//T)%2 else ()
    assert n>=len(q) and (n-len(q))%(2*T)==0
    p = witness(m-1,(n-len(q))//2,centers)
    other = tuple((-1)**m*s for s in reversed(p))
    candidate = p+q+other
    if sum(s*i**m for i,s in enumerate(candidate)):
        return candidate
    return other+q+p


if __name__=='__main__':
    centers = {}
    bound = 2
    for m in range(2,6):
        v = stencil(m-1)
        centers[m] = center(m,v)
        bound = 2*bound+len(centers[m])
        T = 1 << m.bit_length()
        n = T*((bound+T-1)//T)
        w = witness(m,n,centers)
        assert w[::-1]==tuple((-1)**m*s for s in w)
        moments = [sum(s*i**h for i,s in enumerate(w)) for h in range(m+1)]
        assert len(w)==n and not any(moments[:m]) and moments[m]
        print(f'order {m}, stencil length {len(v)}, center length {len(centers[m])}, exact example length {n}')
