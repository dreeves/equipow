"""Integer examples for index.html#threshold-concentration."""
from math import isqrt
from primerates import complete_prefix


def parameters(b):
    """Least L with L*(sqrt(3)/2)^b >= 16, computed by exact integers."""
    assert b>=2
    n,d=256*4**b,3**b
    return isqrt((n-1)//d)+1


def check():
    for b in range(2,65):
        L=parameters(b)
        assert (L-1)**2*3**b < 256*4**b <= L**2*3**b
        assert 4*9**b < 3**(b+1)*4**b
    g,bound=complete_prefix(3,4,12,(1,3,1,3,2),4**5)
    assert len(g)==48 and all(x%2 for x in g) and g==g[::-1]
    assert all(sum(x*i**h for i,x in enumerate(g))==0 for h in range(12))
    assert sum(x*i**12 for i,x in enumerate(g)) and max(map(abs,g))**2<=bound


if __name__=='__main__':
    check()
    print('Verified both circle estimates and the signed integer prefix example.')
