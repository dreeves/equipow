"""The class-sum bounds, their proofs, and the remaining order-13 targets."""
import re
import unittest
from math import comb
from pathlib import Path

import quals_index as qi


class ClassBoundsPageQuals(unittest.TestCase):
    def test_2288_prime_profiles_follow_from_the_exception_budget(self):
        # Replicata: derive the class divisors from the folded binomial
        # coefficients and count the balanced profiles within the flip budget.
        # Expectata: the page gives the resulting mod-5 pair and both mod-7
        # counts. Resultata before: only the consequences of a witness appeared.
        from itertools import product
        from math import gcd
        n, m = 2288, 13
        def divisor(p):
            return gcd(*(sum((-1)**(m-i)*comb(m, i) for i in range(r, m+1, p))
                         for r in range(p)))
        def candidates(size, bound, step):
            return [x for x in range(-bound, bound+1) if x % step == 0 and (x-size) % 2 == 0]
        size = [len(range(r, n, 3)) for r in range(3)]
        triples = {a for a in product(*(candidates(h, h, divisor(3)) for h in size)) if sum(a) == 0}
        self.assertEqual(triples, {(729, -729, 0), (-729, 729, 0)})
        flips = (size[0] - max(a[0] for a in triples))//2
        profiles = {}
        bounds = {}
        for p in (5, 7):
            allowed = []
            caps = []
            for r in range(p):
                row = list(range(r, n, p))
                counts = [sum(i % 3 == s for i in row) for s in range(3)]
                cap = abs(counts[0]-counts[1]) + 2*flips + counts[2]
                caps.append(cap)
                allowed.append(candidates(len(row), cap, divisor(p)))
            bounds[p] = max(caps)
            profiles[p] = {a for a in product(*allowed) if sum(a) == 0}
        pair = (0, 0, 0, 125, -125)
        self.assertEqual(profiles[5], {pair, tuple(-a for a in pair)})
        antisymmetric = {a for a in profiles[7] if all(x == -a[(n-1-r) % 7] for r,x in enumerate(a))}
        self.assertEqual((len(profiles[7]), len(antisymmetric)), (50, 8))
        section, = re.findall(r'<p id="class2288-profiles">(.*?)<p id="excess-three-pair">', qi.page(), re.S)
        for result in (rf'/2={flips}',rf'={bounds[5]}',rf'={bounds[7]}',
                       r'\pm(0,0,0,125,-125)',rf'={len(profiles[7])}',rf'2^3={len(antisymmetric)}'):
            self.assertIn(result, section)
        folded = [sum((-1)**(m-i)*comb(m, i) for i in range(r, m+1, 9)) for r in range(9)]
        coarse = [sum(folded[r::3]) for r in range(3)]
        self.assertEqual(coarse, [-729, 729, 0])
        self.assertTrue(all((v + 3*(coarse[r%3]//729)) % 9 == 0 for r,v in enumerate(folded)))
        for s in (0, 1):
            sizes = [len(range(r,n,9)) for r in range(s,9,3)]
            distributions = {a for a in product(range(flips+1), repeat=3)
                             if sum(a) == flips and all((h-2*c+3) % 9 == 0 for h,c in zip(sizes,a))}
            self.assertEqual(distributions, {(3, 7, 7)})
        self.assertIn(r'(3,7,7)', section)

    def test_528_alternating_moment_tracks_the_second_residue_sum(self):
        # Replicata: apply the symmetric mod-8 formula to all known witnesses of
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
        # linked sign sequences independently. Expectata: all have the same mod-8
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
        # The two orders at 624 share a name. Each linked example must contain
        # exactly its own code, even when an earlier code is in the same entry.
        for n in (624, 1104):
            target = f'example-{n}-12'
            self.assertIn(f'href="#{target}"', fold)
            self.assertEqual(page.count(f'id="{target}"'), 1)
            (_, example), = re.findall(rf'<(p|div) id="{target}">(.*?)</\1>', page, re.S)
            self.assertEqual(re.findall(r'<code id="([^"]+)">', example), [f'{n}:12'])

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
        profiles = [a+tuple(-x for x in a) for a in product(values, repeat=4)]
        for count in (len(profiles), sum(p == p[::-1] for p in profiles)):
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
        products = {}
        for n in (4384, 4448, 6560, 6592, 13120, 13184):
            m, _, (kind, a, b), _ = rows[n]
            self.assertEqual(kind, 'product')
            left = qi.column_signs(data, a)
            right = products[b] if b in products else qi.column_signs(data, b)
            products[n] = [x*y for y in right for x in left]
            code = qi.code_of(products[n], m)
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', qi.DRAWN[0], re.S)
            self.assertIn(code, entry)

    def test_cubic_edge_join_shows_its_complete_code(self):
        qi.smallest_table()
        data = qi.mstar_data()
        m, _, witness, _ = qi.mstar_rows(data)[4400]
        # 2026-12-01 (Opus 5.5): the join the exposition names is the chart's
        # own witness, read from the data (until then pinned as 960+2480+960,
        # which 3056:13 replaced as the chart's witness that day).
        kind, a, b, c = witness
        self.assertEqual((kind, a), ('join', c))
        fold, = re.findall(r'<div class="proof-body" id="cubic-edge">(.*?)</div>', qi.page(), re.S)
        self.assertIn(rf'\({a}+{b}+{a}\)', fold)
        signs = sum((qi.column_signs(data, k) for k in witness[1:]), [])
        entry, = re.findall(r'<p\b[^>]* id="entry-4400"[^>]*>(.*?)</li>', qi.DRAWN[0], re.S)
        self.assertIn(qi.code_of(signs, m), entry)

    def test_larger_cubic_edge_codes_expand_the_reflected_constructions(self):
        qi.smallest_table()
        data = qi.mstar_data()
        published = {n: h for n,h,_ in data['examples']}
        rows = qi.mstar_rows(data)
        def bits(n):
            half = [2*int(b)-1 for b in f'{int(published[n],16):0{n//2}b}']
            return half + [(-1)**rows[n][0]*s for s in reversed(half)]
        side = bits(8192) + bits(960)
        center = bits(2016) + [-x for x in bits(2016)]
        first = bits(7840) + center + bits(7840)[::-1]
        second = side + bits(1440) + side[::-1]
        for n,m,signs in ((19712,16,first),(19744,16,second),
                         (39424,17,[v for s in first for v in (s,-s)])):
            self.assertEqual(rows[n][:2], [m,m])
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', qi.DRAWN[0], re.S)
            self.assertIn(qi.code_of(signs,m), entry)

    def test_proofs_open_from_the_appendix_and_match_the_changelog(self):
        # Replicata: render the appendix's own bound and proof links for each length.
        # Expectata: the bound leads to a single exposition with its executable checker,
        # and the changelog's latest numerical statement of the length agrees with the column.
        # Resultata before: these entries gave the old upper bounds; none linked a proof.
        qi.smallest_table()
        html = qi.DRAWN[0]
        days = qi.changelog_by_day()
        # 2026-12-01 (Opus 5.5): each length's latest statement, of any day
        # (2400's of 2026-12-01 among them; until then those of 2026-11-29 and 30).
        changes = {}
        for d, said in sorted(days.items()):
            changes |= said
        rows = qi.mstar_rows(qi.mstar_data())
        for n in (2240, 2400, 3168, 3264, 3456, 4384, 4400, 4448, 6560, 6592, 13120, 13184,
                  19712, 19744, 39424):
            lo, hi, _, (kind, path) = rows[n]
            self.assertEqual(kind, 'proof', n)
            self.assertEqual(changes[n], (lo, hi))
            entry, = re.findall(rf'<p\b[^>]* id="entry-{n}"[^>]*>(.*?)</li>', html, re.S)
            block, = re.findall(r'<div data-why="proof-file"[^>]*>(.*?)</div>', entry, re.S)
            dest, = re.findall(r'<a href="#([^"]+)">', block)
            self.assertIn(qi.REPO + path, block)
            fold, = re.findall(rf'<div class="proof-body" id="{dest}">(.*?)</div>', qi.page(), re.S)
            self.assertIn(qi.REPO + path, fold)

    def test_proofs_at_2400_and_3168_give_both_bounds(self):
        # Replicata: compare the proof summaries with their chart columns and follow the lower bounds.
        # Expectata: each summary gives the current bounds and the proof links a witness attaining its lower one.
        # Resultata before: 3168's summary still allowed order 15, and neither proof linked its strongest witness.
        page = qi.blank_comments(qi.page())
        cols = qi.mstar_data()['cols']
        for n in (2400, 3168):
            prefix, rest = page.split(f'id="class{n}"', 1)
            summary = prefix.rsplit('<summary>', 1)[1].split('</summary>', 1)[0]
            proof = rest.split('</blockquote>', 1)[0]
            lo, hi = cols[n-1][:2]
            bounds = rf'm^*({n})={lo}' if lo == hi else rf'{lo}\lem^*({n})\le{hi}'
            with self.subTest(n=n, check='summary'):
                self.assertIn(bounds, re.sub(r'\s+', '', summary))
            # Spec change (Fable 5.2, 2026-12-04; dreeves, asked whether the proofs' links to their witnesses may go
            # to the lengths' appendix entries, with this assertion to match: "sure"): the proof links the entry of
            # its length (#entry-N), which shows the witness of the lower bound and its code; the code is on the page
            # as before.  Until then the proof had to link the code itself by an ordinary link (href="#N:M"), which
            # quals_index.q_codes_are_anchors_and_names_link_to_them has ruled out since 2026-11-07 (a link to a code
            # is its name in math, and these two codes have none): Gemini's bug 1 of that day, no page passing both.
            with self.subTest(n=n, check='witness'):
                self.assertIn(f'href="#entry-{n}"', proof)
                self.assertIn(f'id="{n}:{lo}"', page)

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

    def test_order_thirteen_search_would_improve_a_power_column(self):
        # Replicata: substitute the proposed order at 2288 in the displayed
        # construction of 2^33, then multiply it by every column of Figure 2.
        # Expectata: it raises 2^33's lower bound; the paragraph shows a product
        # 2^{33+j}=2^{33}2^{j} for exactly the other columns it raises; and the
        # parts' orders, the excess at 33 and that excess's current first are
        # the data's. Resultata before: the consequence was not on the page.
        # 2026-12-01 (Opus 5.5; dreeves: "yes", to computing every column): until
        # then two columns were pinned, 2^33 and 2^94 = 2^33 2^61, which the first
        # for excess 15 at 2^93 (2400:17) left no gain.
        import json, subprocess
        fold, = re.findall(r'<p id="order13-targets">(.*?)</p>', qi.page(), re.S)
        self.assertIn(r'2^{33}=2288^2\cdot1568+240\cdot1104\cdot1440', fold)
        self.assertEqual(2288**2*1568 + 240*1104*1440, 2**33)
        shown = {(int(k), int(j)) for k, j in re.findall(r'2\^\{(\d+)\}=2\^\{33\}2\^\{(\d+)\}', fold)}
        self.assertTrue(all(k == 33+j for k, j in shown), shown)

        def raised(cols, rows):
            """The parts' orders, the lower bounds (lo[k] at 2^k) and the columns past 33 raised."""
            parts = (2*13 + cols[1568-1][0], sum(cols[n-1][0] for n in (240, 1104, 1440)))
            lo = [0] + [row[0] for row in rows]
            return parts, lo, {33+j for j in range(1, len(lo)-33) if min(parts) + lo[j] > lo[33+j]}

        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems", of pointing the
        # quals that Gemini Neon pinned on 2026-12-06 to the 7360:15 catalogue back at the live data): since the
        # sequences of that day 2^33 reaches 38, the smaller part's order, so the witness raises no column and the
        # paragraph shows no product; the parts, the column's bound and the excess are shown. Until then the witness
        # raised 2^33 (lo[33] = 37) and the qual asked for the excess's first, then 34; the data of BEFORE_GEMINI are
        # the control for that.
        parts, lo, more = raised(qi.mstar_data()['cols'], qi.pow2_data()['cols'])
        self.assertLessEqual(min(parts), lo[33])
        self.assertEqual(more, set())
        self.assertEqual(shown, set())
        excess = min(parts) - 33
        self.assertLess(next(k for k in range(1, len(lo)) if lo[k] - k >= excess), 33)
        for x in parts + (excess, lo[33]):
            self.assertIn(rf'\({x}\)', fold)
        then = lambda f: qi.at_commit(qi.BEFORE_GEMINI, 'pagedata/' + f)
        cols = json.loads(subprocess.run(['node', '-e', then('pow2.js') + '\nprocess.stdout.write(JSON.stringify(POW2))'],
                                         capture_output=True, text=True, timeout=60, check=True).stdout)['cols']
        parts, lo, more = raised(qi.mstar_of(then('mstar.js'))['cols'], cols)
        self.assertGreater(min(parts), lo[33])
        # Control: the data of 38cb052, before 2400:17, where the witness raised 2^94
        # too, which this paragraph no longer shows.
        old = lambda f: qi.at_commit(qi.BEFORE_BATCH, 'pagedata/' + f)
        node = lambda src, name: json.loads(subprocess.run(
            ['node', '-e', src + f'\nprocess.stdout.write(JSON.stringify({name}))'],
            capture_output=True, text=True, timeout=60, check=True).stdout)
        self.assertEqual(raised(qi.mstar_of(old('mstar.js'))['cols'], node(old('pow2.js'), 'POW2')['cols'])[2], {94})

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

    def test_first_at_the_earliest_catalogue_exponent(self):
        # Replicata: subtract the displayed products from 2^k and compare the
        # rest with the construction's exact threshold. Expectata: the resulting
        # join reaches the claimed excess, and the catalogue bound rules it out
        # at every earlier exponent. Resultata before: the lower endpoint had no
        # worked example beyond the chart.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the example is the
        # first that pow2rate.earliest_firsts builds for the live champion (#first-at-bound; K_86 = 458 since the
        # sequences of 2026-12-06), its lengths those of the construction, in place of #first-excess-127 (K_127 = 758
        # from 7360 and 1728, divided by 960^2), which left the page with that catalogue; quals_pow2rate's frozen
        # control holds that catalogue's firsts.
        from math import prod
        from sys import path
        path.insert(0, str(Path(qi.HERE) / 'proofs'))
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        fold, = re.findall(r'<p id="first-at-bound">(.*?)</p>', qi.page(), re.S)
        k, n, t, copies, companion, absorber = map(int, re.search(
            r'Q=\(2\^\{(\d+)\}-(\d+)\^\{(\d+)\}-(\d+)\\cdot(\d+)\^\{\3\}\)/(\d+)\^2', fold).groups())
        self.assertEqual((n, companion, absorber), (N, con.companion, con.absorber))
        self.assertEqual((N, t, k), tuple(p.earliest_firsts(con)[0]))
        q, remainder = divmod(2**k-N**t-copies*companion**t, absorber**2)
        self.assertEqual(remainder, 0)
        self.assertEqual(q % (1 << con.shift*(t-2)), 0)
        num, den = con.threshold.numerator, con.threshold.denominator
        self.assertGreaterEqual(den*q, num*N**(t-2))
        delta = M*t-k
        self.assertLess(2**(M*(k-1)), N**(k-1+delta))
        for shown in (rf'K_{{{delta}}}={k}', rf'{1 << con.shift}^{{{t-2}}}\midQ', rf'{den}Q\ge{num}\cdot{N}^{{{t-2}}}',
                      rf'2^{{{M}\cdot{k-1}}}\lt{N}^{{{k-1+delta}}}'):
            self.assertIn(shown, ''.join(re.findall(r'\\\((.*?)\\\)', fold)).replace(' ', ''))
        parts = p.first_at_bound(con, k, t, N)
        self.assertIn((copies, [companion]*t), parts)
        allowed = set(p.lengths(con)) | {N, con.absorber, con.companion}
        self.assertTrue(all(c > 0 and len(factors) == t and set(factors) <= allowed for c, factors in parts))
        self.assertEqual(sum(c*prod(factors) for c, factors in parts), 2**k)

    def test_frequency_of_earliest_catalogue_firsts(self):
        # Replicata: read the lengths and their residue offsets from the
        # density proof, and expand one join using each length. Expectata: all
        # achieve the earliest possible exponent and their disjoint
        # intervals give the stated density. Resultata before: the page gave
        # infinitude with one worked example.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the lengths, their
        # offsets, the joins and the density come from the live champion's construction (pow2rate's spread,
        # earliest_firsts, spread_numbers and spread_density_above), the density's digits from rational enclosures of
        # the logarithms (firstdensity.log_interval), in place of the four lengths of 7360:15 with their pinned joins
        # (758, 591, 2672, 1092), its 1.8% and the floating-point density, which left the page with that catalogue.
        from fractions import Fraction
        from math import prod
        from sys import path
        path.insert(0, str(Path(qi.HERE) / 'proofs'))
        import pow2rate as p
        from firstdensity import log_interval
        con = p.construction()
        N, M = con.champion
        page = qi.page()
        proof, = re.findall(r'<p id="first-density">(.*?)</p>', page, re.S)
        heads, offsets = [tuple(map(int, row.split(','))) for row in re.search(
            r'B=\\\{([0-9,]+)\\\}.*?\(c_b\)=\(([0-9,]+)\)', proof, re.S).groups()]
        self.assertEqual(heads, con.spread)
        self.assertEqual(len(set(offsets)), len(heads))
        for b, offset in zip(heads, offsets):
            self.assertEqual((N*2**offset-b) % 9, 0)
        allowed = set(p.lengths(con)) | {N, con.absorber, con.companion, *heads}
        for b, t, k in p.earliest_firsts(con):
            parts = p.first_at_bound(con, k, t, b)
            self.assertTrue(all(c > 0 and len(factors) == t and set(factors) <= allowed for c, factors in parts))
            self.assertEqual(sum(c*prod(factors) for c, factors in parts), 2**k)
            self.assertLess(2**(M*(k-1)), N**(M*t-1))
            self.assertIn(rf'K_{{{M*t-k}}}={k}', page)
        self.assertIn(rf'\frac{{\sum_{{b\in B}}(u-A_b)}}{{6({M}-L)}}', proof)
        nums, D = p.spread_numbers(con)
        L = log_interval(N)
        A = [log_interval(Fraction(n, D)) for n in nums]
        # The density sum(u - A_b)/(6(M - L)), u = 1 - L/M, falls as L or any A_b rises.
        density = lambda L, A: (len(A) - len(A)*L/M - sum(A))/(6*(M-L))
        lo, hi = density(L[1], [a[1] for a in A]), density(L[0], [a[0] for a in A])
        shown, = re.findall(r'\\approx(0\.\d+)', proof)
        places = len(shown)-2
        self.assertEqual({round(lo, places), round(hi, places)}, {Fraction(shown)})
        percent, = re.findall(r'([\d.]+)\\%', proof)
        self.assertTrue(p.spread_density_above(con, Fraction(percent)/100))

    def test_power_chart_links_to_the_firsts_beyond_its_last_column(self):
        # Replicata: follow the continuation from Figure 2's section.
        # Expectata: its target is the first of the excess after the chart's
        # last one. Resultata before: the two lists had no link between them.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the target is the
        # paragraph of the next excess's first (#excess-48 since the sequences of 2026-12-06), in place of
        # #catalogue-firsts, the 7360:15 catalogue's list of sixteen firsts that left the page with it.
        page = qi.page()
        section, = re.findall(r'<section class="pow2"[^>]*>(.*?)</section>', page, re.S)
        cols = qi.pow2_data()['cols']
        next_excess = 1+max(r[0]-k for k, r in enumerate(cols, 1))
        self.assertIn(f'href="#excess-{next_excess}"', section)
        self.assertIn('href="#first-density"', section)
        target, = re.findall(rf'<p id="excess-{next_excess}">(.*?)</p>', page, re.S)
        self.assertIn(rf'\delta=', target)
        self.assertGreaterEqual(next_excess-1, 47)

    def test_two_open_lengths_would_advance_the_first_excess_three(self):
        # Replicata: substitute the two proposed orders into the displayed sum.
        # Expectata: it reaches excess three before its current first. Resultata
        # before: only the single-length route to excess five was on the page.
        detail, = re.findall(r'<p id="excess-three-pair">(.*?)</p>', qi.page(), re.S)
        self.assertIn(r'2^{21}=2336\cdot832+2400\cdot64', detail)
        self.assertEqual(2336*832+2400*64, 2**21)
        cols = qi.mstar_data()['cols']
        # 2026-12-01 (Opus 5.5): each length open and admitting the order the
        # sum needs (until then pinned at [12, 13] and [15, 18]; 2400 is [17, 18]).
        self.assertTrue(all(cols[n-1][0] < m <= cols[n-1][1] for n, m in ((2336, 13), (2400, 18))))
        self.assertEqual(min(13+cols[832-1][0], 18+cols[64-1][0])-21, 3)
        first = next(k for k, row in enumerate(qi.pow2_data()['cols'], 1) if row[0] >= k+3)
        self.assertEqual(first, 22)
        self.assertIn(rf'\({first}\)', detail)

    def test_order_thirteen_targets_have_the_stated_consequences(self):
        # Replicata: read the proposed order-13 searches, their target cells
        # and the next threshold. Expectata: each cell is open; the examples
        # beside it are witnessed, and the two largest outstanding lengths give
        # the cutoff. Resultata before: the conditional consequences were absent.
        # 2026-12-01 (Opus 5.5): the targets read from the reduction (until then
        # pinned at 3056 and 2960, both witnessed that day).
        import quals_symmetry as sym
        page = qi.page()
        fold, = re.findall(r'<p id="order13-targets">(.*?)</p>', page, re.S)
        symmetry, = re.findall(r'<p id="order13-symmetry">(.*?)</p>', page, re.S)
        cols = qi.mstar_data()['cols']
        self.assertEqual(re.findall(r'href="#entry-(\d+)"', fold), ['2288'])
        uncovered = sym.reduction(MAXM=13, N=sym.FROM)[13][3]
        last = uncovered[-1]
        links = [int(n) for n in re.findall(r'href="#entry-(\d+)"', symmetry)]
        self.assertEqual(links[0], last)
        self.assertTrue(all(cols[n-1][0] >= 13 for n in links[1:]) and len(links) == 3)
        self.assertTrue(all(cols[n-1][:2] == [12, 13] for n in (last, 2288)))
        self.assertIn(rf'\({uncovered[-2]}\)', symmetry)
        self.assertIn(rf'\(N\le {1+uncovered[-2]}\)', symmetry)

    def test_upper_bounds_and_symmetric_search_targets(self):
        # Replicata: take the contrapositive of each join the paragraph shows, then
        # add each proposed order-16 center to the existing exact centers.
        # Expectata: the witnesses supply each summand and fill the stated tails.
        # Resultata before: none of the four trial cutoffs or the contrapositives
        # appeared in the discussion of the open cells.
        text, = re.findall(r'<p id="conditional-centers">(.*?)</p>', qi.page(), re.S)
        cols = qi.mstar_data()['cols']
        # 2026-12-01 (Opus 5.5; dreeves: "yes", to checking every join the
        # paragraph shows): each join b=a+d=... is a live contrapositive, b and
        # each a open at order 13 and each d known at order 13 or more (until then
        # the joins at 3056 were pinned; its order-13 witness of that day made them
        # vacuous, and they left the page). Control: the paragraph of 38cb052, live
        # with that commit's data and stale with today's.
        def stale(paragraph, cols):
            joins = [(int(b), int(a), int(d)) for b, rest in re.findall(r'\\\((\d+)((?:=\d+\+\d+)+)\\\)', paragraph)
                     for a, d in re.findall(r'=(\d+)\+(\d+)', rest)]
            return [(b, a, d) for b, a, d in joins
                    if not (a+d == b and cols[b-1][:2] == cols[a-1][:2] == [12, 13] and cols[d-1][0] >= 13)]

        self.assertEqual(stale(text, cols), [])
        old = lambda f: qi.at_commit(qi.BEFORE_BATCH, f)
        then, = re.findall(r'<p id="conditional-centers">(.*?)</p>', old('index.html'), re.S)
        self.assertEqual(stale(then, qi.mstar_of(old('pagedata/mstar.js'))['cols']), [])
        self.assertEqual(stale(then, cols), [(3056, 2288, 768), (3056, 2336, 720), (3056, 2384, 672)])
        # 2026-12-02 (Opus 5.5): the order-16 targets read from the chart and the center calculation. Each odd
        # multiple of 32 still open at order 16 is tried as one more center (symcenters.cutoffs(supposed)); the
        # paragraph names every such length, and for each that lowers a threshold the thresholds it would give.
        # Until then four targets were pinned with the nine sides and 7840: 2208 and 3168 giving 20033, 2592 and 2784
        # giving 20513; that day's symmetric sequences of order 16 at 3168, 3552, 3744 and 3936 are centers now.
        from sys import path
        path.insert(0, str(Path(qi.HERE) / 'proofs'))
        import symcenters
        now = symcenters.cutoffs()
        targets = [n for n in range(32, len(cols)+1, 64) if cols[n-1][0] < 16 <= cols[n-1][1]]
        lower = {c: {m: v for m, v in symcenters.cutoffs((c,)).items() if v < now[m]} for c in targets}
        figures = {int(x) for x in re.findall(r'\\\((\d+)\\\)', text)}
        self.assertTrue(targets and set(targets) <= figures, (targets, figures))
        self.assertTrue(any(lower.values()))
        self.assertEqual({v for got in lower.values() for v in got.values()}, figures - set(targets) - {16, 17, 18, 19})


if __name__ == '__main__':
    unittest.main()
