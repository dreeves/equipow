"""Check the signed odd-multiple-of-32 centers of orders 20 through 31.

Run python3 -B -I -S proofs/centerlifts.py [ORDER ...] from any directory.
Each output row is the exact order, length and first nonzero Taylor coefficient.
--shorter selects the shorter order-30 and order-31 centers.
--physical ORDER also streams the actual signs in both directions.
--refresh PATH ... reads discovery receipts, verifies their helper lengths and
coefficients and the entire updated chain, and prints the compact JSON to stdout.
The discovery code and its packages are not needed.
"""
from functools import cache
from math import comb, factorial
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from catalogue_cancellation import codes
from symcenters import ORDERS, INVERT


def freeze(node):
    return tuple(map(freeze,node)) if isinstance(node,list) else node


@cache
def receipts():
    data=json.loads(Path(__file__).with_suffix('.json').read_text())
    return {int(m):freeze(row) for m,row in data.items()}


@cache
def shorter():
    """Retain the original chain through 29 and use the two shorter sides."""
    extras=json.loads(Path(__file__).with_name('centerlifts_short.json').read_text())
    assert set(extras)=={'30','31'}
    return receipts() | {int(m):freeze(row) for m,row in extras.items()}


@cache
def atom_bits(n,s,index):
    """BGPW half-code, with bit 0 read as +1 as in the discovery receipts."""
    assert n%2==0 and s>=0 and index>=0
    h=sorted(codes()[n,s])[index]
    assert n//2<=4*len(h)<n//2+4
    digits=f'{int(h,16):0{4*len(h)}b}'
    assert '1' not in digits[n//2:]
    half=digits[:n//2].encode().translate(bytes.maketrans(b'01',b'\0\1'))
    return half+(half[::-1].translate(INVERT) if s%2 else half[::-1])


@cache
def initial(m):
    n,=(n for n,u in ORDERS.items() if u==m)
    return n,m,0


def neg(summary):
    return summary[0],tuple(-a for a in summary[1])


class Arithmetic:
    """Store a sign sequence by its length and its moments, with moment j equal to the sum of sign times i^j."""
    def __init__(self,degree,data=None):
        self.degree=degree
        self.data=receipts() if data is None else data
        self.zero=(0,tuple(0 for _ in range(degree+1)))
        self.binomial=[tuple(comb(j,i) for i in range(j+1)) for j in range(degree+1)]

    def shift(self,mu,d):
        powers=[1]
        for _ in range(self.degree):
            powers.append(powers[-1]*d)
        return tuple(sum(c*mu[i]*powers[j-i] for i,c in enumerate(row) if mu[i])
                     for j,row in enumerate(self.binomial))

    def join(self,P,Q):
        n,a=P
        k,b=Q
        return n+k,tuple(x+y for x,y in zip(a,self.shift(b,n)))

    def reverse(self,P):
        n,a=P
        return n,self.shift(tuple((-1)**i*z for i,z in enumerate(a)),n-1)

    def repeat(self,P,count):
        assert count!=0
        result=self.zero
        term=P if count>0 else neg(P)
        k=abs(count)
        while k:
            if k&1:
                result=self.join(result,term)
            k//=2
            if k:
                term=self.join(term,term)
        return result

    def differences(self,mu,steps):
        for d in steps:
            mu=tuple(x-y for x,y in zip(mu,self.shift(mu,d)))
        return mu

    def stretch(self,mu,width):
        assert width>=1
        dilated=tuple(z*width**i for i,z in enumerate(mu))
        shifts=[self.shift(dilated,i) for i in range(width)]
        return dilated,tuple(map(sum,zip(*shifts)))

    @cache
    def helper(self,expr):
        op,*args=expr
        if type(op)==int:
            n,s,_=expr
            mu=atom_moments(expr,self.degree)
            return n,mu
        if op=='scale':
            width,src=args
            n,mu=self.helper(src)
            return n*width,self.stretch(mu,width)[1]
        if op=='tm':
            outer,inner,src=args
            assert min(outer,inner)>=0
            n,mu=self.helper(src)
            mu=self.differences(mu,[n<<i for i in range(outer)])
            mu=tuple(z*(1<<inner)**i for i,z in enumerate(mu))
            return n<<(outer+inner),self.differences(mu,[1<<i for i in range(inner)])
        assert op=='flip'
        width,mask,t,src=args
        assert t>=1 and 0<=mask<1<<t and bin(mask).count('1')<width
        n,mu=self.helper(src)
        dilated,stretched=self.stretch(mu,width)
        steps=[(n*width)<<i for i in range(t)]
        full=self.differences(stretched,steps)
        selected=self.differences(dilated,[d+((mask>>i)&1) for i,d in enumerate(steps)])
        return (n*width)<<t,tuple(a-2*b for a,b in zip(full,selected))

    @cache
    def center(self,m):
        if m in (18,19):
            return self.helper(initial(m))
        n,terms=self.data[m]
        h=m-2
        middle=self.center(h)
        assert middle[1][h] and not any(middle[1][:h])
        side=self.zero
        for count,recipe in terms:
            w=self.helper(recipe)
            assert w[1][h] and not any(w[1][:h])
            side=self.join(side,self.repeat(w,count))
        assert side[1][h]*2==-middle[1][h]
        reflected=self.reverse(side)
        out=self.join(self.join(side,middle),neg(reflected) if m%2 else reflected)
        assert out[0]==n and n%64==32
        assert not any(out[1][:m]) and out[1][m],m
        return out


@cache
def atom_moments(expr,degree):
    """Evaluate raw bits at x=1 by Horner, then convert to ordinary powers."""
    n,s,_=expr
    assert s<=degree
    c=[0]*(degree+1)
    for b in reversed(atom_bits(*expr)):
        for j in range(degree,0,-1):
            c[j]+=c[j-1]
        c[0]+=1-2*b
    assert not any(c[:s]) and c[s]
    # x binom(x,j) = j binom(x,j) + (j+1) binom(x,j+1).
    coeff=[1]
    moments=[]
    for j in range(degree+1):
        moments.append(sum(z*t for z,t in zip(coeff,c)))
        coeff=[0]+[i*(a+b) for i,(a,b) in enumerate(zip(coeff,coeff[1:]+[0]),1)]
    return tuple(moments)


def verify(orders=None,data=None):
    rows=receipts() if data is None else data
    selected=sorted(rows if orders is None else orders)
    arithmetic=Arithmetic(max(selected),rows)
    result={}
    for m in selected:
        n,mu=arithmetic.center(m)
        c,rem=divmod(mu[m],factorial(m))
        assert not rem and c
        result[m]=n,c
    return result


@cache
def bitreader(expr):
    """Length and a physical bit lookup independent of the moment operations."""
    op,*args=expr
    if type(op)==int:
        raw=atom_bits(*expr)
        return len(raw),raw.__getitem__
    n,get=bitreader(args[-1])
    if op=='scale':
        width=args[0]
        assert width>0
        return n*width,lambda i:get(i//width)
    if op=='tm':
        outer,inner,_=args
        assert min(outer,inner)>=0
        def read(i):
            j,r=divmod(i,1<<inner)
            a,b=divmod(j,n)
            return get(b)^((bin(a).count('1')+bin(r).count('1'))%2)
        return n<<(outer+inner),read
    assert op=='flip'
    width,mask,t,_=args
    assert t>=1 and 0<=mask<1<<t and bin(mask).count('1')<width
    def read(i):
        a,j=divmod(i,n*width)
        b,r=divmod(j,width)
        selected=r==bin(a&mask).count('1')
        return get(b)^(bin(a).count('1')%2)^selected
    return (n*width)<<t,read


def helper_bits(expr):
    n,get=bitreader(expr)
    return bytes(get(i) for i in range(n))


def physical(m):
    """Directly check reflected bits and Horner coefficients without storing the signs."""
    cap=32768
    @cache
    def small(expr):
        return helper_bits(expr)
    def emit(expr,back):
        n,get=bitreader(expr)
        for lo in range(0,n,cap):
            hi=min(n,lo+cap)
            positions=range(n-1-lo,n-1-hi,-1) if back else range(lo,hi)
            yield bytes(get(i) for i in positions) if n>cap else (small(expr)[::-1] if back else small(expr))
    def chunks(u,back,inv):
        if u in (18,19):
            for b in emit(initial(u),back):
                yield b.translate(INVERT) if inv else b
            return
        _,side=receipts()[u]
        for right in (back,not back):
            # When reading the whole sequence backwards, the two sides have
            # their original within-side order and the opposite polarity.
            sideback=right^back
            for count,expr in (reversed(side) if sideback else side):
                for _ in range(abs(count)):
                    for b in emit(expr,sideback):
                        yield b.translate(INVERT) if inv^(count<0)^(right and u%2) else b
            if right==back:
                yield from chunks(u-2,back,inv)
    forward=chunks(m,False,False)
    backward=chunks(m,True,False)
    n=0
    jets=[0]*(m+1)
    for b in forward:
        tail=next(backward)
        assert b==(tail.translate(INVERT) if m%2 else tail)
        n+=len(b)
        for bit in tail:
            for j in range(m,0,-1):
                jets[j]+=jets[j-1]
            jets[0]+=1-2*bit
    assert next(backward,None) is None and not any(jets[:m]) and jets[m]
    return n,jets[m]


def normalized(expr):
    """All helper operations are linear, so a nested minus goes in the copy count."""
    if all(type(i)==int for i in expr):
        assert len(expr)==3
        return 1,tuple(expr)
    op,*args=expr
    sign,src=normalized(args[-1])
    if op==-1:
        assert len(args)==1
        return -sign,src
    return sign,(op,*args[:-1],src)


def refresh(paths):
    rows=dict(receipts())
    checks=[]
    for path in paths:
        cost,n,h,a,items=json.loads(Path(path).read_text())
        side=[]
        for count,size,c,expr in items:
            sign,recipe=normalized(expr)
            side.append((count*sign,recipe))
            checks.append((recipe,size,h,sign*c))
        rows[h+2]=(n+2*cost,tuple(side))
    arithmetic=Arithmetic(max(rows),rows)
    for recipe,n,h,c in checks:
        size,mu=arithmetic.helper(recipe)
        assert size==n and mu[h]==factorial(h)*c and not any(mu[:h])
    for path in paths:
        _,n,h,a,_=json.loads(Path(path).read_text())
        size,mu=arithmetic.center(h)
        assert size==n and mu[h]==factorial(h)*a
    for m in rows:
        arithmetic.center(m)
    return '{\n'+',\n'.join(f'"{m}":'+json.dumps(rows[m],separators=(',',':'))
                             for m in sorted(rows))+'\n}'


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('orders',type=int,nargs='*')
    group=cli.add_mutually_exclusive_group()
    group.add_argument('--shorter',action='store_true')
    group.add_argument('--physical',type=int,metavar='ORDER')
    group.add_argument('--refresh',nargs='+',metavar='PATH')
    args=cli.parse_args()
    if args.refresh:
        print(refresh(args.refresh))
    elif args.physical:
        result=physical(args.physical)
        assert result==verify([args.physical])[args.physical]
        print(args.physical,*result)
    else:
        for m,(n,c) in verify(args.orders or None,shorter() if args.shorter else receipts()).items():
            print(m,n,c)
