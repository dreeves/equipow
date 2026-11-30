"""Residue restrictions on the first possible lengths at orders 17, 19, and 20."""
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class FirstConditions(unittest.TestCase):
    def test_both_orientations_and_the_five_position_count(self):
        # Replicata: enumerate all bounded seven-class vectors and match every
        # ordered split of five positions into two, a middle, and two.
        # Expectata: both sign orientations and the independent subset count
        # agree with the checker. Resultata before: neither was on the page.
        import firstconditions as fc
        D = (196, 98, 0, -98, -196, 49, -49)
        sizes = [len(range(r, 1440, 7)) for r in range(7)]
        vals = [[x for x in range(-h, h+1, 2) if x % 49 == 0] for h in sizes]
        possible = {v for v in product(*vals) if sum(v) == 0 and all(
            sum(comb(j, i)*v[j] for j in range(i, 7)) % 343 == 0 for i in range(5))}
        self.assertEqual(possible, {D, tuple(-x for x in D)})
        self.assertEqual(fc.exception_residues(), (12, 5))
        pairs = Counter()
        total = 0
        for c in range(2, sizes[0]-2):
            for a in range(c-1):
                pairs[(a+c-1) % 49, (a*a+(c-1)**2) % 7] += 1
            for d,e in combinations(range(c+1, sizes[0]), 2):
                total += pairs[(12-c-d-e) % 49, (5-c*c-d*d-e*e) % 7]
        self.assertEqual(total, 7499010)
        self.assertEqual(fc.subset_count(), total)

    def test_joint_condition_is_a_degree_sixteen_moment(self):
        # Replicata: integrate the specified derivative independently, and
        # split five-element sets around their middle index to count each
        # common residue. Expectata: the integer moment and join constraint
        # agree. Resultata before: only the separate conditions were shown.
        import firstconditions as fc
        derivative = [0, 840]
        for r in (1,1,1,4,4,4):
            derivative = [a-r*b for a,b in zip([0]+derivative, derivative+[0])]
        self.assertTrue(all(c % (j+1) == 0 for j,c in enumerate(derivative)))
        coeff = [0]+[c//(j+1) for j,c in enumerate(derivative)]
        for i in range(1440):
            y = (2*i-1439)**2
            self.assertEqual(fc.joint_weight(i), sum(c*y**j for j,c in enumerate(coeff)))
        h = [t-7*t*(t-1)//2-49*t*(t-1)*(t-2)//6 for t in range(206)]
        pairs = {}
        bins = Counter()
        for c in range(2,204):
            for a in range(c-1):
                u = ((a+c-1) % 49, (a*a+(c-1)**2) % 7)
                pairs.setdefault(u, Counter())[(h[a]+h[c-1]) % 343] += 1
            for d,e in combinations(range(c+1,206), 2):
                first, second = (12-c-d-e) % 49, (5-c*c-d*d-e*e) % 7
                third = h[c]+h[d]+h[e]
                for r,count in pairs.get((first,second), {}).items():
                    bins[(third+r) % 343] += count
        self.assertEqual(fc.support_counts(), [bins[12+49*j] for j in range(7)])
        self.assertEqual(sum(x*x for x in bins.values()), 8033593194040)
        page = (ROOT/'index.html').read_text()
        fold, = re.findall(r'<div id="first-conditions">(.*?)</div>', page, re.S)
        self.assertIn(r'\pmod{343}', fold)
        self.assertIn('unrestricted', fold.lower())

    def test_cyclotomic_multiplicities_at_length_1440(self):
        # Replicata: put five exceptions in each of the two long seven-classes
        # and enumerate their counts in every decimated polynomial.
        # Expectata: degree seven is impossible for p=2,3,5; at degree six,
        # the actual two distributions are linked and none survives at p=5.
        # Resultata before: only the lower multiplicity at minus one was recorded.
        from firstconditions import multiplicity_costs
        from symcenters import code
        from itertools import combinations_with_replacement
        for p in (2,3,5):
            sizes=[len(range(a,206,p)) for a in range(p)]
            # Choose which residues contain all five exceptions, allowing repetitions.
            possibilities=[tuple(d.count(j) for j in range(p))
                           for d in combinations_with_replacement(range(p),5)]
            order7=[x for x in possibilities if all((s-2*v)%7==0 for s,v in zip(sizes,x))]
            self.assertFalse(order7)
            b=[next(b for b in range(p) if (1439-7*b-7*a)%p==0) for a in range(p)]
            degree6={tuple(x[a]+y[b[a]] for a in range(p)) for x in possibilities for y in possibilities
                     if all((sizes[a]-2*x[a]+sizes[b[a]]-2*y[b[a]])%7==0 for a in range(p))}
            seventh,sixth=multiplicity_costs(p)
            self.assertEqual(sum(seventh),12)
            self.assertEqual(degree6, {(5,5)} if p==2 else {(2,6,2)} if p==3 else set())
            self.assertTrue(not degree6 or tuple(sixth) in degree6)
            self.assertEqual(sum(sixth), 24 if p==5 else 10)
        # Nearby positive control: evaluate Taylor coefficients at the primitive
        # roots of the published sequence of exact order 16, directly from its bits.
        signs=[2*b-1 for b in code('1440:16')]
        for p,want in ((2,3),(3,2),(5,1)):
            def nonzero(h):
                d=[sum(signs[i]*comb(i,h) for i in range(j,len(signs),p)) for j in range(p)]
                return len(set(d))>1
            self.assertEqual(next(h for h in range(want+1) if nonzero(h)),want)
        page=(ROOT/'index.html').read_text()
        self.assertIn('id="first-root-multiplicities"',page)

    def test_three_moduli_at_2288_exclude_two_large_coordinates(self):
        # Replicata: evaluate each combined direction with 17 exceptions
        # chosen optimally in each rare class, then check three known sequences.
        # Expectata: all eight sharp bounds miss 1018. Resultata before:
        # the simultaneous inequality and its small antisymmetric profile were absent.
        n=2288
        for a,b,z in product((-1,1),repeat=3):
            w=[(a,b,-a,-b)[i%4]+(0,0,0,z,-z)[i%5] for i in range(n)]
            self.assertEqual(sum(w[:20]),0)
            self.assertEqual(sum(map(abs,w[:20])),20)
            exact=sum(map(abs,w[2::3]))
            for r,sg in enumerate((1,-1)):
                row=sorted(sg*x for x in w[r::3])
                exact+=sum(row)-2*sum(row[:17])
            self.assertLessEqual(exact,912)
            self.assertLess(912,4*192+2*125)
        page=(ROOT/'index.html').read_text()
        for n in (2608,2800,2992):
            h,=re.findall(fr'<code id="{n}:13">([0-9A-F]+)</code>',page)
            left=[2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
            w=left+[-x for x in left[::-1]]
            q=[sum(w[j::4]) for j in range(4)]
            self.assertEqual(q,[q[0],q[0],-q[0],-q[0]])
            self.assertEqual(abs(q[0]),64)
        self.assertIn('id="class2288-four"',page)

    def test_two_open_rate_lengths_have_four_unrestricted_profiles(self):
        # Replicata: divide the reduced polynomial fifteen times in Z[zeta_5].
        # Expectata: its four admissible bounded vectors appear at each length.
        # Resultata before: neither the computation nor its page fold existed.
        import firstconditions as fc
        def divisible(D):
            c = [v-D[-1] for v in D[:-1]]
            for _ in range(15):
                if sum(c) % 5:
                    return False
                z = -sum(c)//5
                a = -c[0]-z
                b = a-z-c[1]
                k = b-z-c[2]
                self.assertEqual(k-2*z,c[3])
                c = [a,b,k,z]
            return True
        expected = {6656: [(0,1,-3,3,-1),(0,3,1,-1,-3)],
                    6688: [(-2,-2,-2,3,3),(-2,0,2,-1,1)]}
        for n,base in expected.items():
            vectors = {tuple(z*125*v for v in w) for z,w in product((-1,1),base)}
            sizes = [len(range(r,n,5)) for r in range(5)]
            actual = set()
            for c in range(0,125,25):
                vals = [[v for v in range(-499,500) if v % 125 == c and (v-h)%2 == 0] for h in sizes]
                actual.update(D for D in product(*vals) if sum(D)==0 and divisible(D))
            self.assertEqual(vectors,actual)
            self.assertEqual(fc.rate_profiles(n),vectors)
        page=(ROOT/'index.html').read_text()
        fold,=re.findall(r'<div class="proof-body" id="rate-profiles">(.*?)</div>',page,re.S)
        for n in expected:
            self.assertIn(str(n),fold)
        self.assertIn('proofs/firstconditions.py',fold)
        self.assertIn('href="#pow2-rate"',fold)

    def test_double_root_bounds_and_the_page_links(self):
        # Replicata: compute the Gaussian factors without a root routine and
        # compare the extremal derivative of the two balanced parity classes.
        # Expectata: both lengths force the derivative to vanish; the linked
        # proof and checker are reachable. Resultata before: both were absent.
        import firstconditions as fc
        page = (ROOT/'index.html').read_text()
        gold, = re.findall(r'<div id="gold-firsts">(.*?)</div>', page, re.S)
        fold, = re.findall(r'<div id="first-conditions">(.*?)</div>', page, re.S)
        self.assertIn('href="#first-conditions"', gold)
        self.assertIn('proofs/firstconditions.py', fold)
        self.assertIn('7{,}499{,}010', fold)
        for n,m in ((1440,17), (2880,19)):
            value = (1j-1)**m*(1j+1)
            self.assertEqual(abs(value), 2**((m+1)//2))
            even = list(range(0, n, 2))
            maximum = 2*(sum(even[n//4:])-sum(even[:n//4]))
            self.assertEqual(fc.derivative_bound(n,m), (maximum,2**(m+2)))
            self.assertLess(maximum, 2**(m+2))
            self.assertIn(f'href="#entry-{n}"', fold)


if __name__ == '__main__':
    unittest.main()
