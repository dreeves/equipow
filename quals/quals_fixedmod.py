"""Compare the asymptotic fixed-modulus obstruction with literal sign-class lattices."""
from math import comb
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'proofs'),str(ROOT/'pagegen'),str(ROOT/'engine')]


class FixedMod(unittest.TestCase):
    def test_dyadic_cap_equals_the_repository_mod_three_enumeration(self):
        from fixedmod import cap,profile
        from mstar import residue3,residue_sums3
        for k in range(1,90):
            n=1<<k
            u=residue3(n)
            d=profile(k)
            self.assertEqual(cap(k),u)
            self.assertIn(d,residue_sums3(n,u))
            self.assertFalse(residue_sums3(n,u+1))
        for k in (100,255,256,1024):
            self.assertEqual(cap(k),residue3(1<<k))

    def test_rounded_vector_has_parity_capacity_and_order(self):
        from fixedmod import cap,profile,lift
        # Repeated cyclic division by x-1 independently checks the integer
        # moment lattice, including the last step where the mean is free.
        for k,M in ((96,6),(99,12),(128,18),(160,30),(150,36),(220,60)):
            n=1<<k
            m=cap(k)
            D=lift(k,M)
            self.assertEqual([sum(D[j::3]) for j in range(3)],list(profile(k)))
            self.assertEqual(sum((-1)**i*x for i,x in enumerate(D)),0)
            for i,x in enumerate(D):
                size=(n+M-1-i)//M
                self.assertTrue(abs(x)<=size and (x-size)%2==0,(k,M,i))
            for h in range(m):
                self.assertEqual(sum(D),0)
                z=0
                D=[(z:=z-x) for x in D]
                if h<m-1:
                    q,rem=divmod(sum(D),M)
                    self.assertEqual(rem,0,(k,M,h))
                    D=[x-q for x in D]
        # At 512 the mod-27 proof really does exclude the order allowed by
        # mod 3. The large-exponent theorem must admit finite exceptions.
        D=lift(9,54)
        self.assertTrue(any(abs(x)>(512+53-i)//54 for i,x in enumerate(D)))

    def test_correct_reversal_can_be_realized_by_actual_signs(self):
        from fixedmod import cap,lift
        for k,M in ((10,6),(13,6),(16,18),(96,12),(160,30)):
            n=1<<k
            m=cap(k)
            d=lift(k,M)
            self.assertTrue(all(d[i]==(-1)**m*d[(n-1-i)%M] for i in range(M)))
            if k<=16:
                counts=[(len(range(i,n,M))+x)//2 for i,x in enumerate(d)]
                signs=[0]*n
                for r in range(M):
                    if r<(n-1-r)%M:
                        for j,i in enumerate(range(r,n,M)):
                            signs[i]=1 if j<counts[r] else -1
                            signs[n-1-i]=(-1)**m*signs[i]
                self.assertEqual(set(signs),{-1,1})
                self.assertEqual([sum(signs[i::M]) for i in range(M)],d)
                self.assertEqual(signs[::-1],[(-1)**m*x for x in signs])

    def test_spectral_projectors_and_uniform_error_constant(self):
        from fixedmod import projector
        from primerates import cyclotomic
        from rayrates import reduced
        from fractions import Fraction
        for M in (6,18,24,30,60):
            divs=[e for e in range(1,M+1) if M%e==0]
            for e in divs:
                c=projector(M,e)
                for b in divs:
                    f=cyclotomic(b)
                    self.assertEqual(reduced(c,f),[M*(b==e)]+[0]*(len(f)-2))
        # e^(1/4) < (8/7)^2 by its exponential series, or
        # -2 log(1-1/8)>1/4. The larger replacement still leaves slack.
        self.assertLess(Fraction(8,7)**1024*5**256,3**509)

    def test_sparse_cyclic_rounding_preserves_all_low_components(self):
        from fixedmod import round_cyclic
        from symthreshold import differences
        from primerates import cyclotomic
        from rayrates import reduced
        from fractions import Fraction
        # H vanishes at the first, second and third roots; compare its
        # interpolation error to the exact real low-frequency projection.
        H=differences((1,2,3))
        M=30
        old=[(-1)**i*(5321+813*i*i) for i in range(M)]
        d=round_cyclic(old,H)
        self.assertTrue(all((x-y)%2==0 for x,y in zip(d,old)))
        for e in (1,2,3):
            self.assertEqual(reduced(d,cyclotomic(e)),reduced(old,cyclotomic(e)))
        from fixedmod import projector
        low=[sum(Fraction(c*old[(i-j)%M],M) for e in (1,2,3)
                 for j,c in enumerate(projector(M,e))) for i in range(M)]
        self.assertLessEqual(max(abs(x-y) for x,y in zip(d,low)),sum(map(abs,H)))

    def test_singleton_profiles_at_the_cubic_ceiling(self):
        from fixedmod import cap,opposite_halves,profile
        # Taylor expansion of 1+x^q+...+x^((count-1)q), computed from
        # the quotient of geometric sums. The sums can contain 2^112 terms.
        def geometric(count,q,h):
            a=[]
            for j in range(h):
                lower=sum(a[j-i]*comb(q,i+1) for i in range(1,min(q,j+1)))
                value,rem=divmod(comb(q*count,j+1)-lower,q)
                self.assertEqual(rem,0)
                a.append(value)
            return a

        def divisible(f,M,h):
            # Quotient by (1+t)^M-1 through degree h-2, with t=x-1.
            self.assertEqual(f[0],0)
            a=[]
            for j in range(h-1):
                lower=sum(comb(M,i+1)*a[j-i] for i in range(1,j+1))
                v,rem=divmod(f[j+1]-lower,M)
                if rem:
                    return False
                a.append(v)
            return True

        for k,q in ((16,3),(48,3),(80,9),(112,15)):
            L=2**(k-1)
            m=cap(k)
            b=opposite_halves(k,q)
            sizes=[(L+q-1-i)//q for i in range(q)]
            half=[0]*m
            for r,(h,c) in enumerate(zip(sizes,b)):
                self.assertTrue((h-c)%2==0 and abs(c)<=h)
                # In each class put its plus signs first. These are actual
                # coefficients; all its remaining positions carry minus signs.
                p=(c+h)//2
                row=[2*x-y for x,y in zip(geometric(p,q,m),geometric(h,q,m))]
                for j in range(m):
                    half[j]+=sum(comb(r,i)*row[j-i] for i in range(min(j,r)+1))
            d=[b[i]-b[(i-L)%q] for i in range(q)]
            self.assertEqual(tuple(sum(d[i::3]) for i in range(3)),profile(k))
            f=[-sum(comb(L,i)*half[j-i] for i in range(1,j+1)) for j in range(m)]
            self.assertEqual(f[1],-L*sum(b))
            self.assertNotEqual(f[1],0)
            for M in (q*L,q*2*L):
                self.assertTrue(divisible(f,M,m),(k,M))
            # Every term of f through degree m-1 is even. Subtracting
            # an actual ordinary order-m odd integer baseline changes none.
            self.assertTrue(all(x%2==0 for x in f))
            self.assertTrue(divisible([x//2 for x in f],q*L,m))
            self.assertFalse(divisible(f,abs(f[1])+1,2))

    def test_page_distinguishes_ordinary_and_parity_correct_periods(self):
        body=(ROOT/'index.html').read_text().split('id="fixed-moduli"',1)[1].split('</blockquote>',1)[0]
        self.assertIn('id="odd-period"',body)
        self.assertIn('href="#first16"',body.split('id="odd-period"',1)[1])

    def test_page_separates_class_sums_from_actual_sequences(self):
        page=(ROOT/'index.html').read_text()
        self.assertEqual(page.count('id="fixed-moduli"'),1)
        body=page.split('id="fixed-moduli"',1)[1].split('</blockquote>',1)[0]
        for link in ('#dyadic-sharp','#entry-512','https://github.com/dreeves/equipow/blob/main/proofs/fixedmod.py'):
            self.assertIn(f'href="{link}"',body)
        self.assertIn('9780521807999_excerpt.pdf',body)
        self.assertIn('— Astra',body)


if __name__=='__main__':
    unittest.main()
