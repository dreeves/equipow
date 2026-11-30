"""Verify ordinary signs, exact Taylor order, reflection and prescribed cyclic profiles."""
from math import comb,gcd,lcm,prod
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from symthreshold import differences,stencil,transport,center as old_center,witness
from thresholdliminf import prefix_steps


def thue(m):
    return tuple((-1)**bin(i).count('1') for i in range(1<<m))


def sums(w,q):
    return tuple(sum(w[j::q]) for j in range(q))


class NormSigns(unittest.TestCase):
    def test_order_3072_at_exponent_2532_with_the_extremal_profile(self):
        from normsigns import sufficient_length
        from sharpdyadic import center_bound,certified_length
        m,v,q=3072,12,3
        T=1<<v
        B=center_bound(v,m,m**3,1440**192)
        X=certified_length(m)
        C=T+q*(B-T)
        for k,copies in ((2531,2),(2532,4)):
            n=1<<k
            self.assertEqual((n//T)%(2*q),copies)
            bound=sufficient_length(n,T,q,B,X)
            self.assertEqual(bound,copies*C+6*X)
            self.assertEqual(n>=bound,k==2532)
        # Competing exact cubic profiles differ in their norm.
        u=3**1535
        D=(-2*u,u,u)
        a,b=D[0]-D[2],D[1]-D[2]
        self.assertEqual(a*a-a*b+b*b,3**m)
        self.assertNotEqual((a*a-a*b+b*b)%(3**(m+1)),0)
        n=1<<2532
        counts=tuple((n+2-j)//3 for j in range(3))
        self.assertEqual(tuple(z%2 for z in D),tuple(z%2 for z in counts))

    def check_signs(self,w,m):
        self.assertEqual(set(w),{-1,1})
        self.assertEqual(w[::-1],tuple((-1)**m*x for x in w))
        self.assertTrue(all(sum(x*comb(i,j) for i,x in enumerate(w))==0 for j in range(m)))
        self.assertNotEqual(sum(x*comb(i,m) for i,x in enumerate(w)),0)

    def check_cubic(self,w,m):
        d=sums(w,3)
        a,b=d[0]-d[2],d[1]-d[2]
        self.assertEqual(a*a-a*b+b*b,3**m)
        j=next(r for r in range(3) if len(range(r,len(w),3))%2==0)
        if m%2:
            self.assertEqual(d[j],0)
            self.assertEqual(sorted(d),[-3**(m//2),0,3**(m//2)])
        else:
            u=3**(m//2-1)
            self.assertEqual(abs(d[j]),2*u)
            self.assertTrue(all(2*d[r]==-d[j] for r in range(3) if r!=j))

    def test_extended_tile_uses_every_offset_and_preserves_the_period(self):
        from normsigns import protected_center
        # A nonreciprocal sparse stencil with a shift and two unequal signs
        # in the filler changes the interior of a tile if any offset is skipped.
        for m,q in ((4,3),(5,9)):
            v=stencil(m-1)
            v=v+(0,)+v+(0,0)+v
            fill=thue(m-1)
            g=differences(prefix_steps(3,m))
            C=protected_center(m,3,q,v,fill)
            self.check_signs(C,m)
            self.assertEqual(sums(C,q),sums(g,q))
            self.check_cubic(C,m)
            n0=len(g)//2;B=q*n0;K=len(v)
            ne=len(C)//2
            A,rem=divmod(ne-n0,B*K)
            self.assertEqual(rem,0)
            self.assertEqual(A%len(fill),0)
            self.assertEqual(len(C)%(2*q*len(g)),len(g))
            right=C[ne:]
            # In the leading B-n0 offsets of every block there is no flip.
            # Check every one, including the first position after the prefix.
            for a in range(A):
                for b,x in enumerate(reversed(v)):
                    i=n0+(a*K+b)*B
                    self.assertEqual(right[i:i+B-n0],(x or fill[a%len(fill)],)*(B-n0))
            self.assertNotEqual(sums((-C[0],)+C[1:],q),sums(g,q))

    def test_opposite_length_classes_and_repeated_integer_profile(self):
        from normsigns import protected_center,prescribed_signs
        # Both parities of m, both dyadic residues modulo three and every
        # term of the full mod-nine profile are verified from individual signs.
        centers={i:old_center(i,stencil(i-1)) for i in range(2,6)}
        for m,q,k in ((4,3,14),(4,3,15),(5,3,16),(5,3,17),(4,9,17)):
            T=8;n=1<<k
            g=differences(prefix_steps(3,m))
            C=protected_center(m,3,q,stencil(m-1),thue(m-1))
            j=n//T%(2*q)
            L=(n-j*len(C))//(2*q)
            side=witness(m,L,centers)
            w=prescribed_signs(m,n,T,q,C,side)
            self.assertEqual(len(w),n)
            self.check_signs(w,m)
            self.check_cubic(w,m)
            self.assertEqual(sums(w,q),sums(g*(n//T),q))
            self.assertEqual(sums(tuple(x for x in side for _ in range(q)),q),(0,)*q)

    def test_true_signs_attain_all_three_cyclotomic_norms_at_period_15(self):
        from normsigns import cyclotomic_norm,protected_center,prescribed_signs
        for d,prime in ((3,3),(5,5),(9,3),(15,1)):
            self.assertEqual(cyclotomic_norm((1,-1),d),prime)
        m,v,q=4,3,15
        C=protected_center(m,v,q,stencil(m-1),thue(m-1))
        centers={i:old_center(i,stencil(i-1)) for i in range(2,m+1)}
        for n,expected in ((1<<16,(81,625,1)),(5*len(C)+30*16,(81,0,81))):
            j=n//8%30
            side=witness(m,(n-j*len(C))//30,centers) if n==1<<16 else thue(m)
            signs=prescribed_signs(m,n,8,q,C,side)
            self.check_signs(signs,m)
            self.assertEqual(len(signs),n)
            self.assertEqual(tuple(cyclotomic_norm(signs,d) for d in (3,5,15)),expected)
            self.assertNotEqual(cyclotomic_norm((-signs[0],)+signs[1:],15),expected[-1])

    def test_one_center_matches_the_length_residue_with_minimal_block_width(self):
        from normsigns import matched_center,wrapped_center
        centers={i:old_center(i,stencil(i-1)) for i in range(2,6)}
        for m,v,q,k in ((4,3,15,16),(4,3,33,17),(5,3,9,17),(4,4,15,16)):
            T,n=1<<v,1<<k
            j=n//T%(2*q)
            g=differences(prefix_steps(v,m))*j
            b=len(g)//2
            B=next(w for w in range(b,b+q) if w%q==0)
            vector=stencil(m-1)
            fill=thue(m-1)
            h=lcm(T,len(fill))
            R=(max(map(abs,g))-1)//2
            A=h*((max(1,(len(vector)-1)*R)+h-1)//h)
            center=matched_center(m,v,q,j,vector,fill)
            self.assertEqual(len(center),j*T+2*B*len(vector)*A)
            self.assertEqual(len(center)%(2*q*T),n%(2*q*T))
            self.assertLess(B,q*b)
            self.assertEqual(sums(center,q),sums(g,q))
            self.check_signs(center,m)
            side=witness(m,(n-len(center))//(2*q),centers)
            w=wrapped_center(m,q,center,side)
            self.assertEqual(len(w),n)
            self.assertEqual(sums(w,q),sums(differences(prefix_steps(v,m))*(n//T),q))
            self.check_signs(w,m)

    def test_ordinary_jets_and_first_strict_loss_of_a_factor_of_three(self):
        from normsigns import jet_modulus,matched_center,wrapped_center
        for q in (3,9,15,45,63):
            for ell in range(15):
                expected=gcd(*(comb(q,j) for j in range(1,min(q,ell+1)+1)))
                self.assertEqual(jet_modulus(q,ell),expected)
        m,v,q,k=4,3,9,17
        n,T=1<<k,1<<v
        ds=prefix_steps(v,m)
        center=matched_center(m,v,q,n//T%(2*q),stencil(m-1),thue(m-1))
        ordinary={i:old_center(i,stencil(i-1)) for i in range(2,m+1)}
        side=witness(m,(n-len(center))//(2*q),ordinary)
        w=wrapped_center(m,q,center,side)
        template=differences(ds)*(n//T)
        diff=[sum((x-y)*comb(i,m+j) for i,(x,y) in enumerate(zip(w,template))) for j in range(7)]
        self.assertEqual(sum(y*comb(i,m) for i,y in enumerate(template)),(-1)**m*(n//T)*prod(ds))
        self.assertTrue(all(d%jet_modulus(q,j)==0 for j,d in enumerate(diff)))
        self.assertEqual([d%q for d in diff[:3]],[0,0,6])

    def test_every_residue_including_zero_is_an_exact_physical_jet(self):
        from normsigns import interpolated_prefix,matched_prefix,wrapped_center
        m,v,M,k=3,3,3,17
        T,q,n=2<<(v),27,1<<k
        centers={i:old_center(i,stencil(i-1)) for i in range(2,m+1)}
        for targets in ((0,1),(1,2),(2,0)):
            g=interpolated_prefix(m,v,n,M,targets)
            self.assertTrue(all(x%2 for x in g))
            self.assertEqual(g[::-1],tuple(-x for x in g))
            C=matched_prefix(m,g,q,n//T%(2*q),stencil(m-1),thue(m-1))
            side=witness(m,(n-len(C))//(2*q),centers)
            w=wrapped_center(m,q,C,side)
            self.assertEqual(len(w),n)
            self.check_signs(w,m)
            jets=[sum(x*comb(i,m+j) for i,x in enumerate(w)) for j in range(4)]
            self.assertEqual(tuple(jets[i]%M for i in (0,2)),targets)
            self.assertNotEqual(jets[0]%(3*M),0)
            template=g*(n//T)
            self.assertEqual([a%M for a in jets],[sum(x*comb(i,m+j) for i,x in enumerate(template))%M for j in range(4)])

    def test_scalar_prefix_realizes_all_three_targets_with_the_scaled_norm(self):
        from normsigns import scaled_prefix,matched_prefix,wrapped_center,cyclotomic_norm
        m,v,T,q,M,n=4,3,8,9,3,1<<16
        centers={i:old_center(i,stencil(i-1)) for i in range(2,m+1)}
        for target in range(M):
            g=scaled_prefix(m,v,n,M,target)
            h=g[0]
            self.assertTrue(0<h<2*M and h%2)
            C=matched_prefix(m,g,q,n//T%(2*q),stencil(m-1),thue(m-1))
            V=witness(m,(n-len(C))//(2*q),centers)
            w=wrapped_center(m,q,C,V)
            self.check_signs(w,m)
            c=sum(x*comb(i,m) for i,x in enumerate(w))
            self.assertEqual(c%M,target)
            self.assertNotEqual(c%q,0)
            self.assertEqual(cyclotomic_norm(w,3),h*h*3**m)

    def test_minimal_cyclotomic_norm_and_adjustable_unit_jet(self):
        from normsigns import unit_prefix,matched_prefix,cyclotomic_norm
        for m in (6,15,24,37):
            v=(3*m-1).bit_length();J=(m-6)//9
            lead=[]
            for t in range(3*J+3):
                g=unit_prefix(m,v,t)
                self.assertEqual(len(g),1<<v)
                self.assertTrue(all(z%2 for z in g))
                self.assertEqual(g[::-1],tuple((-1)**m*z for z in g))
                lead.append(sum(z*comb(i,m) for i,z in enumerate(g)))
                self.assertEqual(cyclotomic_norm(g,3),3**m)
                self.assertEqual(cyclotomic_norm(g,5),5**m)
            self.assertEqual(lead,[lead[0]*(1<<t) for t in range(3*J+3)])
        physical=[]
        for adjust in (0,1):
            m,v,q=6,5,3
            g=unit_prefix(m,v,adjust)
            C=matched_prefix(m,g,q,1,thue(5),thue(5))
            self.check_signs(C,m)
            self.check_cubic(C,m)
            physical.append(sum(x*comb(i,m) for i,x in enumerate(C))%q)
        self.assertEqual(set(physical),{1,2})

    def test_every_unit_modulo_17_preserves_all_the_minimum_norms(self):
        from normsigns import unit_multiplier,cyclotomic_norm,wrapped_center
        q,b,n,m=51,64,1<<16,2
        U=thue(m)*(b//(1<<m))
        residues=set()
        for a in range(1,2*q,2):
            if gcd(a,q)!=1:continue
            H=unit_multiplier(b,q,a)
            self.assertEqual(H,H[::-1])
            self.assertEqual(sum(H),2*a)
            self.assertEqual([z%2 for z in H],[1]+[0]*(b-1)+[1])
            self.assertEqual(tuple(cyclotomic_norm(H,d) for d in (3,17,51)),(1,1,1))
            residues.add(sum(H)%17)
        self.assertEqual(residues,set(range(1,17)))
        H=unit_multiplier(b,q,5)
        G=[0]*(2*b)
        for i,a in enumerate(H):
            for j,z in enumerate(U):
                G[i+j]+=a*z
        # Here K=2 already supplies half of the required dyadic factor in
        # BKA; 64 filler signs suffice for the exact target length.
        C=transport(m,(1,-1),tuple(G)*2,(1,-1)*32,block_padding=153-128)
        L,rem=divmod(n-len(C),2*q)
        self.assertEqual((len(C),L,rem),(39424,256,0))
        w=wrapped_center(m,q,C,thue(m)*(L//4))
        self.check_signs(w,m)
        c=sum(z*comb(i,m) for i,z in enumerate(w))%17
        self.assertEqual(c,11)
        self.assertNotIn(c,{s*pow(2,j,17)%17 for s in (-1,1) for j in range(8)})
        self.assertEqual(tuple(cyclotomic_norm(w,d) for d in (3,17,51)),(9,289,1))


if __name__=='__main__':
    unittest.main()
