"""Integer constructions for index.html#threshold-oscillation (Python 3)."""
from math import comb
from symthreshold import differences


def prefix_steps(v, r):
    """Return r powers of two summing to 2^v-1, with many triples (1,1,2)."""
    T = 1 << v
    assert v >= 3 and v <= r <= 3*T//4
    h = (r-v)//3
    a = r-3*h
    D = T-1-4*h
    parts = [1 << i for i in range(v) if D & (1 << i)]
    assert len(parts) <= a <= D
    while len(parts) < a:
        # Any non-unit part splits into two equal powers, gaining one term.
        n = max(parts)
        assert n >= 2
        parts.remove(n)
        parts.extend([n//2, n//2])
    return (1,1,2)*h + tuple(parts)


def parameters(v, b, m, j, u):
    """Use t order-u dyadic blocks, a fixed-valuation center, then d doublings."""
    assert min(v, m, j, u) >= 1 and b >= v
    t = min((b-v)//j, m//u)
    return t, m-t*u, b-v-t*j


def residue_fill(n, v, coins):
    """Fix one binary digit per coin, then fill the multiple of 2^U left over."""
    D = 1 << (v+len(coins))
    assert n % (1 << v) == 0 and n >= sum(coins)+D
    chosen = []
    for b, length in enumerate(coins, v):
        assert length > 0 and (length & -length) == 1 << b
        take = (n >> b) & 1
        chosen.extend([length]*take)
        n -= take*length
    copies, rem = divmod(n,D)
    assert rem == 0 and copies >= 1
    return chosen, copies


def check():
    for v in range(3,8):
        T = 1 << v
        for r in range(v,3*T//4+1):
            g = differences(prefix_steps(v,r))
            h = (r-v)//3
            assert len(g)==T and all(n%2 for n in g)
            assert max(map(abs,g))**2 <= 27**h*4**(r-3*h)
            assert sum(c*comb(i,r) for i,c in enumerate(g)) != 0
    # The even filler uses powers of the verified length-1440 order-16 sequence.
    assert 1440**2 < 3**16
    coins = [40,48,160,64]
    for n in range(sum(coins)+128,sum(coins)+256,8):
        selected,copies = residue_fill(n,3,coins)
        assert sum(selected)+128*copies == n


if __name__=='__main__':
    check()
    print('Verified the integer prefixes through period 128 and every binary residue of the example.')
