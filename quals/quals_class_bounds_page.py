"""The class-sum bounds, their proofs, and the remaining order-13 targets."""
import re
import unittest
from math import comb
from pathlib import Path

import quals_index as qi


class ClassBoundsPageQuals(unittest.TestCase):
    def test_528_alternating_moment_tracks_the_second_residue_sum(self):
        # Replicata: apply the symmetric mod-8 formula to all known words of
        # order 12 at odd multiples of 16 whose four-class projection is zero.
        # Expectata: both signs of the residue and several choices of a,b occur.
        # Resultata before: only one eight-class profile was covered on the page.
        page = qi.page()
        fold, = re.findall(r'<div class="proof-body" id="class528-derivative">(.*?)</div>', page, re.S)
        self.assertIn(r'X\equiv2048b\pmod{32768}', fold)
        seen = set()
        for ns, code in re.findall(r'<code id="(\d+):12">([0-9A-F]+)</code>', page):
            n = int(ns)
            half = [2*int(bit)-1 for bit in f'{int(code,16):0{n//2}b}']
            f = half+half[::-1]
            D = [sum(f[r::8]) for r in range(8)]
            a, b = D[:2]
            if n % 32 == 16 and a % 8 == b % 8 == 4 and D == [a,b,-b,-a,-a,-b,b,a]:
                X = sum((-1)**j*j*z for j, z in enumerate(f))
                self.assertEqual((X-2048*b) % 32768, 0)
                seen.add((a, b))
        self.assertTrue({(4, 4), (-4, -4), (12, -4), (4, -12)} <= seen)

    def test_open_length_entries_link_their_necessary_conditions(self):
        # Replicata: look up each open length in the rendered appendix.
        # Expectata: its entry links to the proof, which links back to it.
        # Resultata before: the entry gave no way to find the restriction.
        qi.smallest_table()
        for n, name in ((528, 'class528-derivative'), (3360, 'class3360')):
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', qi.DRAWN[0], re.S)
            self.assertIn(f'href="#{name}"', entry)
            proof, = re.findall(rf'<div class="proof-body" id="{name}">(.*?)</div>', qi.page(), re.S)
            self.assertIn(f'href="#entry-{n}"', proof)

    def test_528_derivative_congruence_and_known_controls(self):
        # Replicata: expand the displayed odd polynomial, then decode the two
        # linked sign words independently. Expectata: all have the same mod-8
        # profile and derivative residue, with both representative values attained.
        # Resultata before: the page gave no derivative residue for this profile.
        page = qi.page()
        fold, = re.findall(r'<div class="proof-body" id="class528-derivative">(.*?)</div>', page, re.S)
        def derivative(f):
            return sum((-1)**j*j*z for j, z in enumerate(f))
        profile = [4, 4, -4, -4, -4, -4, 4, 4]
        tail = [0]*513
        tail[0], tail[1], tail[3] = 99-33, 70, -70
        for j in range(0, 513, 16):
            tail[j] += 1
        poly = [0]*528
        for j in range(13):
            for k in range(4):
                for h, z in enumerate(tail):
                    poly[j+k+h] += (-1)**j*comb(12, j)*z
        self.assertTrue(all(z % 2 for z in poly))
        self.assertEqual([sum(poly[r::8]) for r in range(8)], profile)
        self.assertTrue(all(sum(j**k*z for j, z in enumerate(poly)) == 0 for k in range(12)))
        modulus = 2*2**12*2*2
        self.assertEqual(derivative(poly), -8192*99)
        self.assertIn(rf'X\equiv{derivative(poly) % modulus}\pmod{{{modulus}}}', fold)
        for n, X in ((624, 8192), (1104, -24576)):
            code, = re.findall(rf'<code id="{n}:12">([0-9A-F]+)</code>', page)
            half = [2*int(bit)-1 for bit in f'{int(code,16):0{n//2}b}']
            f = half+half[::-1]
            self.assertEqual(([sum(f[r::8]) for r in range(8)], derivative(f)), (profile, X))
            self.assertEqual((X-derivative(poly)) % modulus, 0)
        # The named code uses its usual KaTeX link. The other word has no
        # p_N name. Its ordinary link lands on the line containing that code.
        self.assertIn(r'\href{#624:12}{p_{624}}', fold)
        self.assertIn('href="#word-1104-12"', fold)
        line, = re.findall(r'<p id="word-1104-12">(.*?)</p>', page, re.S)
        self.assertIn('<code id="1104:12">', line)

    def test_3360_modulo_eight_profile_counts(self):
        # Replicata: reduce the product G and (x-1)^3 G modulo x^4+1 and 256.
        # Expectata: doubling G gives zero and the cubic multiple gives four
        # identical half-modulus coefficients, forcing the displayed class counts.
        # Resultata before: the page gave no mod-8 restriction at this length.
        from itertools import product
        fold, = re.findall(r'<div class="proof-body" id="class3360">(.*?)</div>', qi.page(), re.S)
        def reduction(m):
            v = [0]*4
            for j in range(m+1):
                for u in range(3):
                    for w in (0, 2):
                        k = j+u+w
                        v[k % 4] += (-1)**(k//4+m-j)*comb(m, j)*comb(2, u)
            return [x % 256 for x in v]
        self.assertTrue(all(2*x % 256 == 0 for x in reduction(24)))
        self.assertEqual(reduction(27), [128]*4)
        size = 3360//8
        values = [x for x in range(-size, size+1, 2) if 2*x % 256 == 128]
        words = [a+tuple(-x for x in a) for a in product(values, repeat=4)]
        for count in (len(words), sum(w == w[::-1] for w in words)):
            self.assertIn(rf'\({count}\)', fold)

    def test_3360_derivative_profiles_follow_from_the_cyclic_coefficients(self):
        # Replicata: expand x d/dx [(x-1)^m (1+x+x^2)] by the binomial theorem.
        # Expectata: the displayed multipliers give the complete possible
        # profiles after parity and the exact extremal sum on a balanced class.
        # Resultata before: the page did not give this restriction at 3360.
        from itertools import permutations, product
        from math import gcd
        fold, = re.findall(r'<div class="proof-body" id="class3360">(.*?)</div>', qi.page(), re.S)
        maximum = sum(range(3*560, 3360, 3))-sum(range(0, 3*560, 3))
        self.assertIn(str(maximum), fold)
        for m in (23, 24):
            v = [0]*3
            for j in range(m+1):
                for s in range(3):
                    v[(j+s) % 3] += (j+s)*(-1)**(m-j)*comb(m, j)
            d = gcd(*v)
            self.assertEqual(tuple(x//d for x in v), (1, 1, -2) if m == 23 else (-1, 0, 1))
            cap = maximum//(2*d)
            step = gcd(v[1]-v[0], v[2]-v[1])//d
            allowed = range(-cap, cap+1)
            profiles = {a for a in product(allowed, repeat=3)
                        if sum(a) == 0 and (a[0]-a[1]) % step == (a[1]-a[2]) % step == 0}
            extra = set(permutations((1, 1, -2))) | set(permutations((-1, -1, 2)))
            self.assertEqual(profiles, {(0, 0, 0)} | (extra if m == 23 else set()))
        self.assertIn(r'\Phi_3^2\mid F', fold)
        self.assertIn(str(2*3**11), fold)
        self.assertIn('href="#entry-3360"', fold)
        lo, hi, *_ = qi.mstar_data()['cols'][3360-1]
        self.assertTrue(lo < 24 <= hi)

    def test_modulo_nine_hand_proofs_link_the_two_residue_bounds(self):
        # Replicata: follow the bound in each generated residue proof to the
        # shared hand argument, and its return link to that precise bound's entry.
        # Expectata: the larger class budget cannot cover the displayed subclasses.
        # Resultata before: both proofs led only to the exhaustive lattice check.
        qi.smallest_table()
        html = qi.DRAWN[0]
        page = qi.page()
        for n, m, r, parent, subs in ((736, 11, 1, 243, (1,)), (1472, 12, 2, 486, (5, 8))):
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', html, re.S)
            box, = re.findall(r'<div data-why="proof-residue"[^>]*>(.*?)</div>', entry, re.S)
            target, = re.findall(r'<a href="#([^"]+)">', box)
            fold, = re.findall(rf'<div class="proof-body" id="{target}">(.*?)</div>', page, re.S)
            self.assertIn(f'data-residue="{m}" href="#entry-{n}"', fold)
            self.assertIn(f'id="entry-{n}"', html)
            self.assertIn(qi.REPO + 'pagegen/mstar.py', box)
            size = len(range(r, n, 3))
            available = (size-parent)//2
            costs = []
            for j in subs:
                h = len(range(j, n, 9))
                largest = max(v for v in range(h, -1, -2) if v % 3 == 0)
                costs.append((h-largest)//2)
                self.assertIn(str(h), fold)
                self.assertIn(str(largest), fold)
            self.assertGreater(sum(costs), available)
            self.assertTrue(all(sum((-1)**(9-k)*comb(9, k) for k in range(j, 10, 9)) % 3 == 0
                                for j in range(9)))

    def test_past_products_show_their_complete_codes(self):
        # Replicata: open the real appendix where a product's length, then one of
        # its factors, is beyond the chart. Expectata: the displayed code is the
        # product of the factor signs. Resultata before: the first such product
        # indexed past the column array and the appendix stopped rendering.
        qi.smallest_table()
        data = qi.mstar_data()
        rows = qi.mstar_rows(data)
        words = {}
        for n in (6560, 6592, 13120, 13184):
            m, _, (kind, a, b), _ = rows[n]
            self.assertEqual(kind, 'product')
            left = qi.column_signs(data, a)
            right = words[b] if b in words else qi.column_signs(data, b)
            words[n] = [x*y for y in right for x in left]
            code = qi.code_of(words[n], m)
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', qi.DRAWN[0], re.S)
            self.assertIn(code, entry)

    def test_proofs_open_from_the_appendix_and_match_the_changelog(self):
        # Replicata: render the appendix's own bound and proof links for each length.
        # Expectata: the bound leads to a single exposition with its executable checker,
        # and the day's numerical statement agrees with the column.
        # Resultata before: these entries gave the old upper bounds; none linked a proof.
        qi.smallest_table()
        html = qi.DRAWN[0]
        days = qi.changelog_by_day()
        changes = days['2026-11-29'] | days['2026-11-30']
        rows = qi.mstar_rows(qi.mstar_data())
        for n in (2240, 2400, 3168, 3264, 3456, 6560, 6592, 13120, 13184):
            lo, hi, _, (kind, path) = rows[n]
            self.assertEqual(kind, 'proof', n)
            self.assertEqual(changes[n], (lo, hi))
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', html, re.S)
            block, = re.findall(r'<div data-why="proof-file"[^>]*>(.*?)</div>', entry, re.S)
            dest, = re.findall(r'<a href="#([^"]+)">', block)
            self.assertIn(qi.REPO + path, block)
            fold, = re.findall(rf'<div class="proof-body" id="{dest}">(.*?)</div>', qi.page(), re.S)
            self.assertIn(qi.REPO + path, fold)

    def test_displayed_moment_and_flip_certificates(self):
        # Replicata: read the exceptional binomial sums, polynomial sums and flip
        # budgets shown in the expositions. Expectata: they equal integer arithmetic.
        # Resultata before: none of the three certificates appeared on the page.
        from sys import path
        path.insert(0, str(Path(qi.HERE) / 'proofs'))
        from proof3264_3456 import flip_bounds
        def formulae(anchor):
            fold, = re.findall(rf'<div class="proof-body" id="{anchor}">(.*?)</div>', qi.page(), re.S)
            return [re.sub(r'\s+', '', f) for f in re.findall(r'\\\((.*?)\\\)', fold, re.S)]
        target = tuple((comb(747, j+1)-s)*pow(2, -1, d) % d
                       for j, (s, d) in enumerate(zip((0, 0, 0, 1), (9, 9, 3, 3)), 1))
        self.assertIn(str(target).replace(' ', ''), formulae('class2240'))
        sums = tuple(sum((i-6)**4*(1-i**6) for i in range(j, 2400, 7)) % 2401 for j in range(7))
        self.assertIn(str(sums).replace(' ', ''), formulae('class2400'))
        target = tuple((sum(t**j for t in range(633))-s)*3 % 5 for j, s in enumerate((0, 0, 4), 1))
        self.assertIn(str(target).replace(' ', ''), formulae('class3168'))
        self.assertIn(r'6560=3^8-1', formulae('class-prime-powers'))
        self.assertIn(r'm^*((p-1)(p^a\pm1))\lea(p-1)-1', formulae('class-prime-powers'))
        self.assertIn(r'a\gep+1', formulae('class-prime-powers'))
        sizes = (len(range(1, 6592, 3)), len(range(4, 6592, 9)))
        divisibility = 9
        max_sum = max(v for v in range(sizes[1], -1, -2) if v % divisibility == 0)
        self.assertIn(rf'({sizes[1]}-{max_sum})/2=6', formulae('class-prime-powers'))
        for n, m in ((3264, 17), (3456, 18)):
            available, required = flip_bounds(n, m)
            self.assertIn(rf'{available}\lt{required}', formulae('class3264-3456'))

    def test_order_thirteen_search_would_improve_two_power_columns(self):
        # Replicata: substitute the proposed order at 2288 in the two displayed
        # constructions. Expectata: each clears the published lower bound by one.
        # Resultata before: neither consequence was on the page.
        fold, = re.findall(r'<p id="order13-targets">(.*?)</p>', qi.page(), re.S)
        cols = qi.mstar_data()['cols']
        self.assertIn(r'2^{33}=2288^2\cdot1568+240\cdot1104\cdot1440', fold)
        self.assertEqual(2288**2*1568 + 240*1104*1440, 2**33)
        order = min(2*13 + cols[1568-1][0], sum(cols[n-1][0] for n in (240, 1104, 1440)))
        data = qi.pow2_data()['cols']
        self.assertEqual((order, order+data[61-1][0]), (38, 109))
        self.assertEqual((order-data[33-1][0], order+data[61-1][0]-data[94-1][0]), (1, 1))
        self.assertIn(r'2^{94}=2^{33}2^{61}', fold)

    def test_first_length_targets_agree_with_the_chart(self):
        # Replicata: take the first open and witnessed lengths from the chart.
        # Expectata: the exclusions and proposed searches beside Table 3 use
        # those same lengths. Resultata before: their consequences were absent.
        fold, = re.findall(r'<div id="gold-firsts">(.*?)</div>', qi.page(), re.S)
        cols = qi.mstar_data()['cols']
        def first(m, bound):
            return next(n for n, row in enumerate(cols, 1) if row[bound] >= m)
        firsts = [first(m, 1) for m in (19, 20, 21)]
        self.assertIn(r'\(' + ','.join(map(str, firsts)) + r'\)', fold)
        self.assertIn('href="#class2400"', fold)
        for m in (13, 17):
            lower, known = first(m, 1), first(m, 0)
            self.assertIn(f'href="#entry-{lower}"', fold)
            self.assertIn(rf'\({known}\)', fold)
        earlier = [n for n, row in enumerate(cols[:first(13, 0)-1], 1) if row[1] >= 13]
        self.assertEqual(earlier, [480])
        self.assertIn('href="#order13-targets"', fold)

    def test_first_excess_127_attains_its_earliest_catalogue_exponent(self):
        # Replicata: subtract the displayed products from 2^k and compare the
        # rest with the six-word construction's exact threshold. Expectata:
        # the resulting word reaches the claimed excess, and the catalogue
        # bound rules it out at every earlier exponent. Resultata before:
        # the lower endpoint had no worked example beyond the chart.
        fold, = re.findall(r'<p id="first-excess-127">(.*?)</p>', qi.page(), re.S)
        k, t, copies = map(int, re.search(
            r'Q=\(2\^\{(\d+)\}-7360\^\{(\d+)\}-(\d+)\\cdot1728\^\{\2\}\)/960\^2', fold).groups())
        q, remainder = divmod(2**k-7360**t-copies*1728**t, 960**2)
        self.assertEqual(remainder, 0)
        self.assertEqual(q % 32**(t-2), 0)
        self.assertGreaterEqual(25*q, 29*7360**(t-2))
        delta = 15*t-k
        self.assertEqual((k, delta), (758, 127))
        self.assertLess(2**(15*(k-1)), 7360**(k-1+delta))
        self.assertIn(rf'K_{{{delta}}}={k}', fold)

    def test_two_open_lengths_would_advance_the_first_excess_three(self):
        # Replicata: substitute the two proposed orders into the displayed sum.
        # Expectata: it reaches excess three before its current first. Resultata
        # before: only the single-length route to excess five was on the page.
        detail, = re.findall(r'<p id="excess-three-pair">(.*?)</p>', qi.page(), re.S)
        self.assertIn(r'2^{21}=2336\cdot832+2400\cdot64', detail)
        self.assertEqual(2336*832+2400*64, 2**21)
        cols = qi.mstar_data()['cols']
        self.assertEqual([cols[n-1][:2] for n in (2336, 2400)], [[12, 13], [15, 18]])
        self.assertEqual(min(13+cols[832-1][0], 18+cols[64-1][0])-21, 3)
        first = next(k for k, row in enumerate(qi.pow2_data()['cols'], 1) if row[0] >= k+3)
        self.assertEqual(first, 22)
        self.assertIn(rf'\({first}\)', detail)

    def test_order_thirteen_targets_have_the_stated_consequences(self):
        # Replicata: read the two proposed order-13 searches, their target cells
        # and the next threshold. Expectata: each cell is open; the additions are
        # witnessed, and the two largest outstanding lengths give the cutoffs.
        # Resultata before: the conditional consequences were absent.
        import quals_symmetry as sym
        page = qi.page()
        fold, = re.findall(r'<p id="order13-targets">(.*?)</p>', page, re.S)
        symmetry, = re.findall(r'<p id="order13-symmetry">(.*?)</p>', page, re.S)
        cols = qi.mstar_data()['cols']
        self.assertEqual(re.findall(r'href="#entry-(\d+)"', fold), ['2288'])
        self.assertEqual(re.findall(r'href="#entry-(\d+)"', symmetry), ['3056', '2992', '3088'])
        self.assertTrue(all(cols[n-1][0] >= 13 for n in (2992, 3088)))
        targets = [3056, 2288]
        self.assertTrue(all(cols[n-1][:2] == [12, 13] for n in targets))
        for n in (2960, 3056):
            add = n-2288
            self.assertIn(rf'\({n}=2288+{add}\)', fold)
            self.assertGreaterEqual(cols[add-1][0], 13)
        uncovered = sym.reduction(MAXM=13, N=sym.FROM)[13][3]
        self.assertEqual(uncovered[-2:], [2960, 3056])
        self.assertIn(rf'\(N\le {1+uncovered[-2]}\)', symmetry)

    def test_upper_bounds_and_symmetric_search_targets(self):
        # Replicata: take the contrapositive of each proposed join at 3056, then
        # add each proposed order-16 center to the existing exact centers.
        # Expectata: the words supply each summand and fill the stated tails.
        # Resultata before: none of the four trial cutoffs or the contrapositives
        # appeared in the discussion of the open cells.
        text, = re.findall(r'<p id="conditional-centers">(.*?)</p>', qi.page(), re.S)
        cols = qi.mstar_data()['cols']
        for n in (2288, 2336, 2384):
            delta = 3056-n
            self.assertIn(f'{n}+{delta}', text)
            self.assertGreaterEqual(cols[delta-1][0],13)
            self.assertEqual(cols[n-1][:2], [12, 13])
        sides = [960, 1440, 1632, 1728, 2016, 2784, 7360, 7712, 7840, 8192]
        rows = qi.mstar_rows(qi.mstar_data())
        self.assertTrue(all(rows[n][0] >= 15 for n in sides))
        limit = 24000
        sums = {0}
        for s in sides:
            for n in range(s, limit+1, 32):
                if n-s in sums:
                    sums.add(n)
        for c, cutoff in ((2208,20033),(3168,20033),(2592,20513),(2784,20513)):
            self.assertIn(str(c), text)
            self.assertIn(str(cutoff), text)
            self.assertEqual(cols[c-1][:2], [15,16])
            centers = [1440, c] + [2*s for s in sides]
            covered = {2*s+j for s in sums for j in centers}
            self.assertEqual(1+max(set(range(32, limit+1, 32))-covered), cutoff)
            self.assertTrue(all(n in covered for n in range(limit-1920+32, limit+1,32)))


if __name__ == '__main__':
    unittest.main()
