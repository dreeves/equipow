"""Finite part of the odd reflection obstruction. Run with Python 3.

After rotation, classes 0..15 have odd sizes and 16..18 have even sizes.
Check balance over Z, then ordinary moments of degrees 1..5 over F_19.
The existence argument is separate, in reflection/odd.md.
"""
from itertools import product
from math import comb


def orbit():
    z = (1,-1,-1,1,1,1,-1,1,-1,1,1,-1,1,1,1,1,-2,-2,-2)
    rev = tuple(z[(15-i)%19] for i in range(19))
    return [z, rev, tuple(-x for x in z), tuple(-x for x in rev)]


def moments(z):
    return tuple(sum(x*i**d for i,x in enumerate(z)) for d in range(1,6))


def raw():
    counts = [0]*7
    rows = []
    tails = [(b, sum(b), moments((0,)*16+b)) for b in product((-2,0,2), repeat=3)]
    for a in product((-1,1), repeat=16):
        size, values = sum(a), moments(a)
        for b, extra, right in tails:
            counts[0] += 1
            if size + extra:
                continue
            counts[1] += 1
            for d,(x,y) in enumerate(zip(values,right),1):
                if (x+y)%19:
                    break
                counts[d+1] += 1
                if d == 4:
                    rows.append(a+b)
    return rows, counts


def check():
    assert __debug__
    rows, counts = raw()
    assert counts == [1769472,284154,14954,794,38,4,0]
    assert len(set(rows)) == 4 and set(rows) == set(orbit())
    assert all(z[17] and z[1] != z[14] for z in rows)
    assert [sum(x*comb(i,d) for i,x in enumerate(orbit()[0])) for d in range(6)] == [
        0,-38,-456,-2774,-10982,-31288]
    # Theorem 3. The last prime power below the cutoff and the first above it.
    for p,e in ((3,2),(5,1),(7,1),(11,1),(13,1),(17,1)):
        assert 19**((p-1)*p**(e-1)) < p**18 < 19**((p-1)*p**e)
    assert 19**8 < 2**36 < 19**16
    return counts


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions disabled')
    print(check())
