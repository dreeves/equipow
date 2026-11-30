"""Sign sequences preserving the class sums of an odd Vandermonde prefix.

For an odd period q divisible by three, transport keeps each correction in
one class modulo q. The final sign sequence has the same class sums as copies of
the integer prefix throughout its length. At lengths prime to three its cubic
norm is exactly 3^m. A single residue-matched center gives the bound linear
in q. The simpler repeated-center bound verifies the exponent-2532 example.
The page theorems supply the short stencil, order-(m-1) filler and order-m
side at arbitrary large orders.
"""
from math import comb,gcd,lcm,prod
from primerates import cyclotomic
from symthreshold import differences,stencil,transport
from thresholdliminf import prefix_steps


def protected_center(m,v,q,stencil_signs,filler):
    """Protect all q classes of the symmetric prefix in the physical signs."""
    assert q>0 and q%6==3
    g=differences(prefix_steps(v,m))
    return transport(m,stencil_signs,g,filler,block_padding=(q-1)*(len(g)//2))


def matched_center(m,v,q,copies,stencil_signs,filler):
    """Preserve the period of all prefix copies in one width-rounded center."""
    return matched_prefix(m,differences(prefix_steps(v,m)),q,copies,stencil_signs,filler)


def matched_prefix(m,prefix,q,copies,stencil_signs,filler):
    """Transport any odd, correctly reflected integer prefix of dyadic length."""
    T=len(prefix)
    assert T>0 and T&(T-1)==0
    assert q>0 and q%6==3 and 0<copies<2*q and copies%3
    g=prefix*copies
    # The number of tiles must be divisible by T as well as the filler length.
    filler=filler*(T//gcd(T,len(filler)))
    padding=(-(len(g)//2))%q
    return transport(m,stencil_signs,g,filler,block_padding=padding)


def prescribed_signs(m,n,T,q,center,side):
    """Assemble actual signs using any order-m side of the required length."""
    assert m>=2 and q>0 and q%6==3 and n%3 and n%T==0
    assert len(center)%(2*q*T)==T
    copies=(n//T)%(2*q)
    assert 1<=copies<2*q and n==copies*len(center)+2*q*len(side)
    return wrapped_center(m,q,center*copies,side)


def wrapped_center(m,q,center,side):
    """Add two reflected order-m sides with zero sums in every q-class."""
    assert m>=2 and q>0 and q%6==3
    assert all(abs(s)==1 for s in side) and all(abs(s)==1 for s in center)
    assert all(sum(s*i**h for i,s in enumerate(side))==0 for h in range(m))
    signs=tuple(s for s in side for _ in range(q))
    return signs+center+tuple((-1)**m*s for s in reversed(signs))


def sufficient_length(n,T,q,center_bound,side_bound):
    """Sufficient length in n's residue, from the original width-one bounds."""
    assert T>0 and T&(T-1)==0 and n>0 and n%T==0 and n%3
    assert q>0 and q%6==3 and center_bound>=T and side_bound>0
    # Widening all tiles by q keeps the original T signs and multiplies
    # the number of appended signs by q, with the same number of tiles.
    protected=T+q*(center_bound-T)
    copies=(n//T)%(2*q)
    return copies*protected+2*q*side_bound


def cyclotomic_norm(signs,d):
    """Multiply all primitive conjugates in the cyclic ring, then reduce by Phi_d."""
    assert d>1 and len(signs)>0
    sums=[sum(signs[r::d]) for r in range(d)]
    product=[1]+[0]*(d-1)
    for j in (j for j in range(1,d) if gcd(j,d)==1):
        product=[sum(product[(r-j*i)%d]*a for i,a in enumerate(sums)) for r in range(d)]
    phi=cyclotomic(d)
    for k in range(d-len(phi),-1,-1):
        c=product[k+len(phi)-1]
        for i,a in enumerate(phi):
            product[k+i]-=c*a
    assert not any(product[1:])
    return product[0]


def jet_modulus(q,ell):
    """Divisor of the ordinary Taylor differences through degree m+ell."""
    assert q>=1 and ell>=0
    return q//gcd(q,lcm(*range(1,ell+2)))


def scaled_prefix(m,v,n,M,target):
    """Use an odd scalar below 2M to prescribe one exact leading residue."""
    T=1<<v
    steps=prefix_steps(v,m)
    assert M>1 and M%2 and 0<=target<M and n%T==0 and gcd(n//T,3*M)==1
    c=(-1)**m*(n//T)*prod(steps)
    h=1+2*((target-c)*pow(2*c,-1,M)%M)
    return tuple(h*z for z in differences(steps))


def interpolated_prefix(m,v,n,M,targets):
    """Set the independent Taylor coefficients at degrees m,m+2,... modulo M."""
    b=1<<v
    T=2*b
    ell=len(targets)-1
    assert M>1 and M%2 and n>=T and n%T==0 and gcd(n//T,3*M)==1
    assert 0<=ell<=b//2 and all(0<=t<M for t in targets)
    g=differences(prefix_steps(v,m))
    # Jets of S_(n/T)(x^T) from (x^T-1)S=x^n-1.
    copies=[]
    for h in range(2*ell+1):
        value=comb(n,h+1)-sum(comb(T,j+1)*copies[h-j] for j in range(1,h+1))
        s,rem=divmod(value,T)
        assert rem==0
        copies.append(s)
    kernel=[sum(x*comb(i,m+h) for i,x in enumerate(g)) for h in range(2*ell+1)]
    base=[sum(kernel[j]*copies[h-j] for j in range(h+1)) for h in range(2*ell+1)]
    inv=pow(2*base[0],-1,M)
    # H=1+x^b plus reciprocal corrections centered at b/2.
    H=[1]+[0]*(b-1)+[1]
    for t,target in enumerate(targets):
        h=2*t
        jets=[sum(a*comb(i,j) for i,a in enumerate(H)) for j in range(h+1)]
        actual=sum(base[h-j]*x for j,x in enumerate(jets))
        c=(target-actual)*inv%M
        for j in range(h+1):
            H[b//2-t+j]+=2*c*(-1)**j*comb(h,j)
    out=[0]*T
    for i,a in enumerate(H):
        if a:
            for j,z in enumerate(g):
                out[i+j]+=a*z
    assert all(z%2 for z in out)
    return tuple(out)


def unit_prefix(m,v,adjust):
    """Choose consecutive dyadic leading coefficients with minimal odd norms."""
    J,left=divmod(m-6,9)
    T=1<<v
    assert m>=6 and T>=3*m and 0<=adjust<=3*J+2
    high,raw=divmod(adjust,3)
    steps=(2,2,4)*(3*high)+((1,1,2)*2+(4,4,8))*(J-high)
    steps+=(2,2,2)*raw+(1,1,4)*(2-raw)+(1,)*left
    g=list(differences(steps))
    missing=T-len(g)
    for i in range(missing.bit_length()):
        if missing>>i&1:
            d=1<<i
            g=[a+b for a,b in zip(g+[0]*d,[0]*d+g)]
    assert len(g)==T and all(z%2 for z in g)
    return tuple(g)


def unit_multiplier(b,q,a):
    """A reciprocal degree-b multiplier with H(1)=2a and unit odd norms."""
    assert b>q and b&(b-1)==0 and q>1 and q%2
    assert 1<=a<2*q and gcd(a,2*q)==1
    inverse=pow(a,-1,2*q)
    # Cyclic coefficient vectors of the centered sums L_a(x)^2 L_inverse(x^(2a)).
    row=[1]+[0]*(q-1)
    for size,step in ((a,1),(a,1),(inverse,2*a)):
        radius=size//2
        window=sum(row[j*step%q] for j in range(-radius,radius+1))
        new=[0]*q
        for i in range(q):
            new[i*step%q]=window
            window+=row[(i+1+radius)*step%q]-row[(i-radius)*step%q]
        row=new
    common,rem=divmod(a*a*inverse-a,q)
    assert rem==0 and common%2==0 and sum(row)==a*a*inverse
    row=[value-common for value in row]
    row[0]-=1
    assert all(value%2==0 for value in row)
    H=[1]+[0]*(b-1)+[1]
    for i in range(-(q//2),q//2+1):
        H[b//2+i]+=row[(i-b//2)%q]+row[(i+b//2)%q]
    assert H==H[::-1] and sum(H)==2*a
    return tuple(H)


if __name__=='__main__':
    from math import comb
    from sharpdyadic import center_bound,certified_length
    for m in (4,5):
        q=3
        filler=tuple((-1)**bin(i).count('1') for i in range(1<<(m-1)))
        c=protected_center(m,3,q,stencil(m-1),filler)
        D=[sum(c[r::3]) for r in range(3)]
        a,b=D[0]-D[2],D[1]-D[2]
        assert a*a-a*b+b*b==3**m
        assert all(sum(s*comb(i,j) for i,s in enumerate(c))==0 for j in range(m))
        print(f'Order {m}, symmetric sign convention {(-1)**m:+}, length {len(c)}, cubic sums {D}.')
    m,v,q=3072,12,3
    B=center_bound(v,m,m**3,1440**192)
    X=certified_length(m)
    assert (1<<2532)>=sufficient_length(1<<2532,1<<v,q,B,X)
    print('At exponent 2532, exact order 3072 is attained with cubic norm 3^3072.')
