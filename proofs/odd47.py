"""A second odd maximum, 46s+7. See reflection/odd.md for the hypotheses.

Thirty nonzero class sums, scaled to signs. Join two blocks of fifteen by
the six binomial moments modulo 47 and by the exact number of positives.
"""
from math import comb, prod


def halves(start):
    rows = [((0,)*6, ())]
    for i in range(start,start+15):
        column = [comb(i,d) for d in range(1,7)]
        rows += [(tuple((x+y)%47 for x,y in zip(v,column)),a+(i,)) for v,a in rows]
    return rows


def survivors():
    left = {}
    for v,a in halves(0):
        left.setdefault((len(a),v),[]).append(a)
    # Twice the moments on the positive sites must equal the all-ones moments.
    target = [24*comb(30,d+1) for d in range(1,7)]  # 2*24 = 1 mod 47
    out = []
    for v,b in halves(15):
        key = (15-len(b),tuple((x-y)%47 for x,y in zip(target,v)))
        out.extend(a+b for a in left.get(key,[]))
    return sorted(out)


def check():
    rows = survivors()
    assert len(set(rows)) == len(rows) == 4
    for a in rows:
        assert len(a) == 15
        z = [2*(i in a)-1 for i in range(30)]
        assert z != z[::-1] and z != [-x for x in z[::-1]]
        assert all(sum(x*comb(i,d) for i,x in enumerate(z))%47 == 0 for d in range(7))
        assert sum(x*comb(i,7) for i,x in enumerate(z))%47 != 0
    # The constants a_p, J and h of Theorem 3, by integer comparisons.
    primes = [q for q in range(3,47,2) if all(q%j for j in range(2,q))]
    for q in primes:
        e = 1+(q==3)
        assert 47**((q-1)*q**(e-1)) < q**46 < 47**((q-1)*q**e)
    assert 3*prod(primes) == 19624141997505045
    assert 47**16 < 2**92 < 47**32
    return rows


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions disabled')
    for a in check():
        print(a)
