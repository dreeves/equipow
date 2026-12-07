"""Compare residue parsing of signed joins/products with actual short sequences."""
from itertools import product
from math import comb
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from nestedjets import Catalogue,leading,physical,ninth_profiles,firsts
import quals_index as qi


class NestedJets(unittest.TestCase):
    def test_larger_cubic_edges_force_an_unrestricted_leading_unit(self):
        from cubicedge import higher_witness
        from nestedjets import pair_cap
        from math import gcd
        for h in (15,16):
            folded = [sum((-1)**(h-i)*comb(h,i) for i in range(r,h+1,9)) for r in range(9)]
            self.assertEqual(gcd(*folded),9)
        for n,need in ((19712,14),(19744,19),(19760,4)):
            odd = next(r for r in range(3) if len(range(r,n,3))%2)
            size = len(range(odd,n,3))
            boxes = [len(range(r,n,9)) for r in range(odd,9,3)]
            costs = [next(i for i in range(9) if (s-2*i)%9==0) for s in boxes]
            self.assertEqual(sum(costs),need)
            self.assertEqual(need>(size-6561)//2,n!=19760)
        for n in (19712,19744):
            w=higher_witness(n)
            c=sum(x*comb(i,16) for i,x in enumerate(w))
            self.assertNotEqual(c%3,0)
            self.assertNotIn(0,physical(n,16))
            self.assertNotIn((0,0),pair_cap(n,15,3))
            self.assertIn((0,c%3),pair_cap(n,15,3))

    def test_preceding_grade_of_the_subclass_unit(self):
        from nestedjets import pair_cap
        from primepower import subclass_unit
        from quals_index import column_signs,mstar_of
        data=mstar_of((ROOT/'pagedata/mstar.js').read_text())
        for n,a,d in ((248,5,5),(736,6,7),(2192,7,5)):
            h=2*(a-1)
            r,E,minimum=subclass_unit(3,a,2,d)
            self.assertEqual((E,minimum),(2,4))
            self.assertNotIn((0,0),pair_cap(n,h-1,3))
            w=column_signs(data,n)
            c=tuple(sum(v*comb(i,k) for i,v in enumerate(w))%3 for k in (h-1,h))
            self.assertIn(c,pair_cap(n,h-1,3))
            self.assertNotEqual(c,(0,0))
            for A,B in product(range(-2,3),repeat=2):
                poly=[-1,0,0,1]
                for _ in range(h-2):
                    poly=[x-y for x,y in zip([0]+poly,poly+[0])]
                poly=[B*x+(A-B)*y for x,y in zip([0]+poly,poly+[0])]
                moments=tuple(sum(v*comb(i,k) for i,v in enumerate(poly)) for k in range(h+1))
                self.assertEqual(moments,(0,)*(h-1)+(3*A,3*A+3*B))

    def test_final_two_grade_lift_uses_exact_orders(self):
        from nestedmixed import verify
        states=verify()
        # 2026-12-01 (Opus 5.5; dreeves, of the pins that each batch moves: "if
        # there's a best-of-all-worlds way to make these less wolf-crying, that
        # would be good"): on today's data the conclusion alone, pairs of exact
        # order 22 and 23 and none of order 24. The counts, which each new
        # sequence moves (225, 15 and 0 that day; 225, 12 and 0 before it), are
        # pinned on the data of the morning before the batch, run by today's code.
        # 2026-12-02 (Opus 5.5; dreeves: "yes", to the best-of-both-worlds form): on today's data the order-24 set
        # is not empty, and every pair in it needs each sequence that #nested-lift names ("length-N sequence of
        # order M"): with any one of them taken away from the sources, none is flagged.  Until then the set was
        # asserted empty, which the frozen control below still checks on the data it was proved for.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems", of recomputing
        # Astra's sections on the sequences of 2026-12-05 and 06): with those sequences the pair is flagged without
        # either named sequence alone, so each named sequence is taken away together with the sequences that
        # #mixed-lift lists as \(N:M\), the other way to keep the pair; with the listed ones alone taken away the
        # pair stays, so the named pair is a way too. Until then each named sequence alone was taken away.
        self.assertTrue(states[0] and states[1] and states[2])
        self.assertIn((0,0),states[0])
        page=(ROOT/'index.html').read_text()
        fold=page.split('id="nested-lift"',1)[1].split('</blockquote>',1)[0]
        named={(int(n),int(m)) for n,m in re.findall(r'length-(\d+) sequence of order (\d+)',fold)}
        self.assertTrue(named)
        mixed,=re.findall(r'<p id="mixed-lift">(.*?)</p>',page,re.S)
        listed={(int(n),int(m)) for n,m in re.findall(r'\\\((\d+):(\d+)\\\)',mixed)}
        self.assertTrue(listed)
        def flagged(out):
            code=('import sys; sys.path.insert(0,"proofs"); import catalogue_cancellation as cc; full=cc.atoms; '
                  f'cc.atoms=lambda: {{a for a in full() if a not in {sorted(out)}}}; import nestedjets; '
                  'nestedjets.atoms=cc.atoms; from nestedmixed import verify; print(*map(len,verify()))')
            run=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
            return int(run.stdout.split()[2])
        for n,h in sorted(named):
            self.assertEqual(flagged(listed|{(n,h)}),0,(n,h))
        self.assertGreater(flagged(listed),0)
        with qi.frozen_tree(qi.BEFORE_BATCH) as root:
            run=subprocess.run([sys.executable,'-B','-I','-S','-c','import sys; sys.path.insert(0,"proofs"); '
                                'from nestedmixed import verify; print(*map(len,verify()))'],
                               cwd=root,capture_output=True,text=True,check=True)
        self.assertEqual(run.stdout.split(),['225','12','0'])

    def test_mixed_algebra_against_literal_coefficients(self):
        from nestedmixed import signed, unpack, joined, multiplied
        import random
        rng=random.Random(210024)
        for _ in range(75):
            def terms():
                S={(0,rng.randrange(15),rng.randrange(15)) for _ in range(7)}
                S.update((1,0,rng.randrange(15)) for _ in range(3))
                if rng.randrange(2):
                    S.add((2,0,0))
                return S
            A,B=terms(),terms()
            a,l=rng.randrange(1,41),rng.randrange(4)
            want=set()
            for f,u,v in A:
                for g,s,t in B:
                    x,y=(u+s)%15,(v+t+a*s)%15
                    want.add((min(f,g),x,y))
                    if f==g==0 and x==0:
                        want.add((1,x,y))
                    if f==g and x==y==0:
                        want.add((2,0,0))
            self.assertEqual(unpack(joined(signed(A),signed(B),a%15)),want)
            p=a**l
            r=l*comb(a,2)*a**(l-1) if l else 0
            self.assertEqual(unpack(multiplied(signed(A),signed(B),p%15,(a*p)%15,r%15)),
                {(min(2,f+g),(u*s*p)%15,(v*s*p+u*t*a*p+u*s*r)%15)
                 for f,u,v in A for g,s,t in B})

    def test_fifth_caps_against_independent_integer_lattices(self):
        from fractions import Fraction
        from nestedmixed import fifths
        sys.path.insert(0,str(ROOT/'engine'))
        from residues import Budget,residue_vectors
        for n,h in ((192,9),(1056,13),(256,8),(64,5),(672,13),(960,15),(64,7),(480,13)):
            observed=set()
            for D in residue_vectors(n,5,h,None,Budget(500000),'natural'):
                # Use a primitive fifth root 1+y. Phi5(1+y)=y^4+5y^3+10y²+10y+5,
                # so the first two coefficients of the quotient are fixed mod 5.
                z=[Fraction(sum(x*comb(i,j) for i,x in enumerate(D))) for j in range(5)]
                high=z.pop()
                z=[x-high*b for x,b in zip(z,(5,10,10,5))]
                for _ in range(h):
                    c=-z[0]/5
                    z=[z[1]+10*c,z[2]+10*c,z[3]+5*c,c]
                self.assertTrue(all(x.denominator==1 for x in z))
                observed.add((int(z[0])%5,int(z[1])%5))
            self.assertEqual(observed,fifths(n,h))

    def test_mixed_caps_admit_all_short_sign_sequences(self):
        from nestedmixed import capacity, unpack
        for n in range(1,10):
            for w in product((-1,1),repeat=n):
                moments=[sum(a*comb(i,k) for i,a in enumerate(w)) for k in range(n)]
                grade=next(k for k,c in enumerate(moments) if c)
                for h in range(grade+1):
                    m=moments+[0]
                    self.assertIn((min(2,grade-h),m[h]%15,m[h+1]%15),
                                  unpack(capacity(n,h)))

    def test_unit784_by_three_rotations(self):
        from nestedjets import unit784
        from itertools import combinations_with_replacement
        W,shift,survivors=unit784()
        self.assertEqual(survivors,(24310,881,103,0))
        for j in range(27):
            row=list(W[j:]+W[:j])
            for _ in range(10):
                row=[y-x for x,y in zip(row,row[1:])]
            self.assertEqual(row[0]%2187,0)
        counts=[]
        for z in combinations_with_replacement(range(3),9):
            x=tuple(z.count(i) for i in range(3))
            if all(t%3==0 for t in x) and all(sum(shift[(t+j)%9] for t in z)%9==3
                                               for j in range(3)):
                counts.append(x)
        self.assertEqual(set(counts),{(0,3,6),(3,6,0),(6,0,3)})
        for S1,S2 in product(range(3),repeat=2):
            sums=(21-9*S1,12-9*S2,-6-9*(S1+S2))
            self.assertFalse(all(z%27==21 for z in sums))
        from quals_index import mstar_of,column_signs
        w=column_signs(mstar_of((ROOT/'pagedata/mstar.js').read_text()),784)
        self.assertTrue(all(sum(t*comb(i,j) for i,t in enumerate(w))==0 for j in range(10)))
        self.assertNotEqual(sum(t*comb(i,10) for i,t in enumerate(w))%3,0)

    def test_unit2224_by_weights_and_mixed_orders(self):
        from nestedjets import unit2224
        W, dot = unit2224()
        self.assertEqual(dot, 119556)
        for j in range(9):
            row = list(W[j:]+W[:j])*2
            for _ in range(12):
                row = [y-x for x,y in zip(row,row[1:])]
            self.assertEqual(row[0]%2187, 0)
        self.assertEqual(ninth_profiles(2224,12,12),(2*5084,0))
        # Both neighboring residue tests pass on an actual published sequence
        # at order twelve when its true cubic parent is retained.
        from quals_index import column_signs,mstar_of
        w=column_signs(mstar_of((ROOT/'pagedata/mstar.js').read_text()),2224)
        self.assertEqual(len(w),2224)
        self.assertTrue(all(sum(a*comb(i,j) for i,a in enumerate(w))==0 for j in range(12)))
        self.assertNotEqual(sum(a*comb(i,12) for i,a in enumerate(w))%3,0)
        d=tuple(sum(w[r::9]) for r in range(9))
        self.assertIsNotNone(leading(d,12))

    def test_cyclic_division_against_actual_signs(self):
        # Replicata: project all short sign sequences at their true order.
        # Expectata: the last cyclic quotient reads the physical jet modulo
        # the period; when the true jet vanishes, another division is valid.
        for f in product((-1,1),repeat=8):
            r=next(i for i in range(8) if sum(s*comb(j,i) for j,s in enumerate(f)))
            for M in (3,4,9):
                D=tuple(sum(f[j::M]) for j in range(M))
                for u in range(1,r+1):
                    self.assertEqual(leading(D,u),sum(s*comb(j,u) for j,s in enumerate(f))%M)

    def test_nested_joins_in_both_orders(self):
        # Replicata: construct the full sequences, admitting two different
        # grades at length four, arbitrary grade-zero multipliers, both
        # product orders, and joins inside products. Expectata: their
        # leading residues agree exactly with parsing to the maximum depth.
        N=12
        families={(2,1):[(1,-1)],(4,1):[(1,1,-1,-1)],(4,2):[(1,-1,-1,1)]}
        families={a:w+[tuple(-z for z in row) for row in w] for a,w in families.items()}
        def coeff(w,r):
            return sum(x*comb(i,r) for i,x in enumerate(w))%9
        raw=lambda n,h:{coeff(w,h) for w in families[n,h]}
        g=Catalogue(N,3,families,raw)
        sequences={}
        for n in range(1,N+1):
            sequences[n,0]=set(product((-1,1),repeat=n))
            for h in range(1,4):
                out={w for (a,u),ws in families.items() if a==n and u>=h for w in ws}
                for a in range(1,n):
                    out.update(x+y for x in sequences[a,h] for y in sequences[n-a,h])
                    if a>1 and n%a==0:
                        for j in range(h+1):
                            out.update(tuple(s*t for t in y for s in x)
                                       for x in sequences[a,j] for y in sequences[n//a,h-j])
                sequences[n,h]=out
                self.assertEqual(bool(out),g.contains(n,h))
                self.assertEqual({coeff(w,h) for w in out},g.jets(n,h,N))

    def test_exceptional_atoms_and_six_unrestricted_source_shapes(self):
        # Replicata: use arbitrary alternative sequences even at the lengths
        # of Thue–Morse. Expectata: the conditional coefficient obstruction
        # excludes a lift at every possible earlier exponent for excess 3.
        for n,h,fine in ((256,8,0),(2192,12,0),(2224,12,5084)):
            checked,passed=ninth_profiles(n,h)
            self.assertEqual((checked,passed),(2*fine,0))
            self.assertNotIn(0,physical(n,h))
        self.assertEqual(physical(256,8),{1,2,4,5,7,8})
        rows=firsts()
        self.assertEqual([k for k,d,v in rows],list(range(16,22)))
        self.assertTrue(all(v and 0 not in v for k,d,v in rows))
        page=(ROOT/'index.html').read_text()
        b=page.split('id="nested-lift">')[1].split('</div>')[0]
        self.assertIn('proofs/nestedjets.py',b)
        self.assertIn('href="#first16"',b)
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): at 2^21 the
        # exclusion holds only for constructions without the sources in nestedjets.LEFT_OUT (6880:15 and 20288:17
        # since the sequences of 2026-12-06), which #nested-lift names as \(N:M\); with either one back the
        # leading residues include zero. Until then it held with every source.
        from nestedjets import LEFT_OUT, jets_at
        self.assertEqual(set(LEFT_OUT),{21})
        shown={(int(n),int(m)) for n,m in re.findall(r'\\\((\d+):(\d+)\\\)',b.split('</p>')[0])}
        for k,out in LEFT_OUT.items():
            self.assertTrue(out and out<=shown,(out,shown))
            for a in out:
                self.assertIn(0,jets_at(k,out-{a}))


    def test_adjacent_coefficients_of_every_short_sequence(self):
        # Replicata: fold actual sequences at odd periods and divide cyclically.
        # Expectata: both coefficients read from the quotient equal the
        # physical Taylor coefficients, including the second at zero grade.
        from nestedjets import pair, pair_cap
        for n in range(1,10):
            for M in (3,9):
                zero=set()
                for w in product((-1,1),repeat=n):
                    coeff=[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(5)]
                    zero.add((coeff[0]%M,coeff[1]%M))
                    D=tuple(sum(w[r::M]) for r in range(M))
                    for j in range(1,4):
                        if coeff[j-1]:break
                        self.assertEqual(pair(D,j),(coeff[j]%M,coeff[j+1]%M))
                self.assertEqual(pair_cap(n,0,M),zero)

    def test_paired_parser_against_every_short_expression(self):
        # Replicata: use a genuine positive-grade source at length six.
        # Expectata: parsing the entire small grammar, including arbitrary
        # grade-zero factors, recovers exactly the independently stored sequences' jets.
        N=12
        families={(2,1):[(1,-1)],(4,2):[(1,-1,-1,1)],(6,1):[(1,1,1,-1,-1,-1)]}
        families={a:ws+[tuple(-v for v in w) for w in ws] for a,ws in families.items()}
        def coeff(w,h,M):
            return tuple(sum(v*comb(i,k) for i,v in enumerate(w))%M for k in (h,h+1))
        src=lambda n,h,M:{coeff(w,h,M) for w in families[n,h]}
        g=Catalogue(N,3,families,source_pairs=src)
        sequences={}
        for n in range(1,N+1):
            sequences[n,0]=set(product((-1,1),repeat=n))
            for h in range(1,4):
                out={w for (a,j),W in families.items() if a==n and j>=h for w in W}
                for a in range(1,n):
                    out.update(x+y for x in sequences[a,h] for y in sequences[n-a,h])
                    if a>1 and n%a==0:
                        for j in range(h+1):
                            out.update(tuple(s*t for t in y for s in x)
                                       for x in sequences[a,j] for y in sequences[n//a,h-j])
                sequences[n,h]=out
                for M in (3,9):
                    self.assertEqual(g.paired(n,h,N,M),{coeff(w,h,M) for w in out})

    def test_two_coefficient_lifts_at_the_earlier_exponents(self):
        from nestedjets import first_pairs
        rows=first_pairs()
        self.assertTrue(set(range(16,21))<={k for k,d,M,vals in rows})
        self.assertTrue(all(vals and (0,0) not in vals for k,d,M,vals in rows))


if __name__=='__main__':
    unittest.main()
