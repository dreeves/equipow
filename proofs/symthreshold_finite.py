"""Integer certificates for E_m <= 4^m and the stronger E_m <= 3^m."""
from math import comb, prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from symthreshold import differences, prefix

# An odd-quotient center per order from 2 through 19, from the page and BGPW
# Tables 4 and 5. At a power of two the admissibility period doubles, so a
# half-length already meets the previous period and the empty center suffices.
CENTERS = (0, 12, 0, 56, 104, 200, 0, 240, 240, 432, 912, 1008, 1200,
           530544, 0, 338784, 1208928, 2186400)


def bounds():
    """Bounds on the thresholds E_1,...,E_43 from exact-order reflection."""
    threshold = 2
    yield threshold
    for m, length in enumerate(CENTERS, 2):
        T = 1 << m.bit_length()
        assert (length == 0 and m & (m-1) == 0) or length % (2*T) == T
        threshold = 2*threshold + length
        yield threshold
    for m in range(20, 44):
        K = 5*m*m
        assert prod(1+comb(K, j) for j in range(1, m)) < 2**K
        g = prefix(m)
        R = (max(map(abs, g))-1)//2
        H = 1 << (m-1)
        A = H*(((K-1)*R+H-1)//H)
        threshold = 2*threshold + len(g)*(1+K*A)
        yield threshold


def center_cutoffs(centers):
    """One more than the last possible uncovered length at each new order."""
    from symcenters import cutoffs
    assert sorted(centers)==list(range(20,32))
    last=cutoffs()[19]-1
    result={}
    for m,length in sorted(centers.items()):
        assert last%32==0 and length%64==32
        last=length+2*last
        result[m]=last+1
    return result


def three_bounds(centers):
    """The uniform all-length bound, including all 88 finite inequalities."""
    assert sorted(centers)==list(range(20,32))
    threshold=2
    yield threshold
    for length in (*CENTERS,*(centers[m] for m in range(20,32))):
        threshold=2*threshold+length
        yield threshold
    for m in range(32,89):
        length=0
        if m & (m-1):
            g=prefix(m)
            P=5*m*m
            if m<=40:
                # Signed dyadic differences: 2m-49+44-m+4+1=m
                # factors, with total degree 63.
                g=differences([1]*(2*m-49)+[2]*(44-m)+[4]*4+[8])
                P=(33*m*m+7)//8
            # Moments in the integer-valued basis binom(i-a_j,j).
            # Hockey-stick summation gives the total absolute weight below.
            ranges=[]
            for j in range(m-1):
                a=(P-j)//2
                ranges.append(1+comb(a+j,j+1)+comb(P-a,j+1))
            assert prod(ranges)<1<<P
            assert len(g)==1<<m.bit_length() and all(z%2 for z in g)
            H=1440**((m+14)//16)
            R=(max(map(abs,g))-1)//2
            A=H*max(1,((P-1)*R+H-1)//H)
            length=len(g)*(1+P*A)
        threshold=2*threshold+length
        assert threshold<=3**m
        yield threshold
    assert 89**8*2**89<=3**89 and 2*90**8<3*89**8


if __name__ == '__main__':
    for m, threshold in enumerate(bounds(), 1):
        assert threshold <= 4**m, m
        print(m, threshold)
    assert 44**8 <= 2**44 and 45**8 < 2*44**8
    from centerlifts import verify
    centers={m:n for m,(n,c) in verify().items()}
    for m,threshold in enumerate(three_bounds(centers),1):
        assert threshold<=3**m
    print('Verified the all-orders bound 3^m and the twelve explicit center cutoffs.')
    print(center_cutoffs(centers))
