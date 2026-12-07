"""Quals for the powers-of-two limit and its finite witness in the Asymptotics section."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))


class PowerOfTwoRate(unittest.TestCase):
    def test_normal_form_decides_geometric_sums(self):
        # Replicata: form every sum through the Frobenius number and beyond it
        # for small geometric progressions, by reachability and by base-b digits.
        # Expectata: the two decisions agree, including the last missing number.
        # Resultata before: there was no checker for the digit construction.
        from pow2rate import coefficients
        for a, b in ((3, 2), (5, 3), (7, 4)):
            for t in range(1, 5):
                coins = [a**j * b**(t-j) for j in range(t+1)]
                last = (b-1)*sum(coins[1:]) - coins[0]
                reachable = {0}
                for r in range(1, last + 2*coins[0]+1):
                    if any(r-c in reachable for c in coins):
                        reachable.add(r)
                self.assertEqual(last, max(set(range(last+coins[0]+1))-reachable))
                for r in range(last+2*coins[0]+1):
                    d = coefficients(a,b,t,r)
                    self.assertEqual((t+1, r), (len(d), sum(x*c for x,c in zip(d,coins))))
                    self.assertTrue(all(0 <= x < b for x in d[1:]))
                    self.assertEqual(min(d) >= 0, r in reachable, (a,b,t,r))

    def test_published_sequences_and_length_identity(self):
        # Replicata: read the two sequences signed on the page, then calculate the
        # normalized coefficients of the length shown in the proof.
        # Expectata: orders 15 and 15, length exactly 2^3034, order at least
        # 3540, exceeding 7k/6. A change of one bit destroys order 15.
        # Resultata before: the page only reported a finite ratio of 7/6.
        import pow2rate as p
        page = (ROOT/'index.html').read_text()
        for n in (1728, 7360):
            code, = re.findall(fr'<code id="{n}:15">([0-9A-F]+)</code>', page)
            p.check_code(n, 15, code)
            with self.assertRaises(AssertionError):
                p.check_code(n, 15, format(int(code,16)^1, f'0{len(code)}X'))
        counts = p.coefficients(115,27,236,2**(3034-6*236))
        self.assertGreaterEqual(min(counts), 0)
        self.assertEqual(sum(d * 1728**(236-j) * 7360**j for j,d in enumerate(counts)), 2**3034)
        self.assertEqual(6*15*236-7*3034, 2)

    def test_rate_and_finite_example_are_in_the_proof(self):
        # Replicata: inspect the proof as a reader sees it, including both code
        # links and the reproducible finite construction. Expectata: the limit
        # bound is visible on the closed summary, and the two claims and their
        # sources appear in the fold. Resultata before: the stronger bound
        # and the finite certificate were absent.
        page = re.sub(r'<!--.*?-->', '', (ROOT/'index.html').read_text(), flags=re.S)
        section, = re.findall(r'<section class="asymptotics".*?</section>',page,re.S)
        summary, body = next((s,b) for s,b in re.findall(r'<details class="ai">\s*<summary>(.*?)</summary>(.*?)</details>',section,re.S)
                             if 'id="pow2-rate"' in b)
        formulas = lambda txt: ''.join(re.findall(r'\\\((.*?)\\\)',txt,re.S)).replace(' ','')
        self.assertIn(r'c\ge\frac{15}{\log_27360}', formulas(summary))
        self.assertIn(r'c=\sup_{\substack{n>1\\3\nmidn}}\frac{m^*(n)}{\log_2n}', formulas(body))
        self.assertIn(r'm^*(2^{3034})\ge3540', formulas(body))
        # Native links lead to the appendix entries, whose actual codes must
        # be the sequences used in the proof (the site reserves code anchors for
        # named KaTeX links). Check both the destination and its data.
        from pow2rate import chart
        examples = {n:code for n,code,_ in chart('mstar')['examples']}
        for n in (960,1632,1728,7360,7712,7744,7840):
            self.assertIn(f'href="#entry-{n}"', body)
            code, = re.findall(fr'<code id="{n}:15">([0-9A-F]+)</code>',page)
            self.assertEqual(examples[n], code)
        self.assertIn('href="https://github.com/dreeves/equipow/blob/main/proofs/pow2rate.py"', body)

    def test_every_nearby_upper_bound_and_every_catalogued_block(self):
        # Replicata: run the proof's integer comparisons on the current chart.
        # Expectata: no upper bound up to 4096 or known longer block prime to 3
        # beats 7360:15. A genuine improvement turns this red for the page.
        # Resultata before: the prose only compared upper bounds through 2048.
        from pow2rate import check
        check()

    def test_shortest_products_and_joins_in_residue_classes(self):
        # Replicata: exhaust all integer lengths up to 500, with factors of
        # order 1 at length 2 and order 2 at lengths 3 and 7, allowing any
        # zero-order factor. For each order and residue find the first product
        # and first sum of products. Expectata: the modular recurrence gives
        # both firsts. Resultata before: the catalogue had no such checker.
        from pow2rate import shortest_joins, shortest_products
        blocks = [(2, 1), (3, 2), (7, 2)]
        order = [0] * 501
        for n in range(1, len(order)):
            order[n] = max([0] + [order[n//a]+m for a,m in blocks if n%a == 0])
        for q in (3, 4, 9):
            products = shortest_products(blocks, q, 5)
            for m in range(1, 6):
                coins = [n for n in range(1, len(order)) if order[n] >= m]
                firsts = [min(n for n in coins if n%q == r) for r in range(q)]
                self.assertEqual(products[m], firsts)
                possible = {0}
                for n in range(1, len(order)):
                    if any(n - coin in possible for coin in coins):
                        possible.add(n)
                self.assertEqual(shortest_joins(firsts),
                                 [min(n for n in possible if n%q == r) for r in range(q)])

    def test_first_strict_finite_improvement_and_its_four_sequences(self):
        # Replicata: check the four sign sequences, build the order-405 join
        # and look for the exponents allowed by the independent mod-9 bound.
        # Expectata: 347 is the first exponent whose catalogue ratio exceeds
        # 7/6 and the page states the finite result. Resultata before: the
        # two-block finite example was at exponent 3034.
        import pow2rate as p
        page = (ROOT/'index.html').read_text()
        lengths = [960, 1728, 7360, 7712]
        for n in lengths:
            code, = re.findall(fr'<code id="{n}:15">([0-9A-F]+)</code>', page)
            p.check_code(n, 15, code)
        join = p.join347()
        self.assertTrue(all(set(factors) <= set(lengths) and len(factors) == 27 and count > 0
                            for count, factors in join))
        from math import prod
        self.assertEqual(sum(count*prod(factors) for count,factors in join), 1 << 347)
        self.assertEqual(6*405-7*347, 1)
        body = page.split('id="pow2-rate">')[1].split('</blockquote>')[0]
        self.assertIn(r'm^*(2^{347})\ge405', re.sub(r'<!--.*?-->', '', body, flags=re.S))

    def test_modular_certificate_covers_the_whole_chart(self):
        # Replicata: run the check on each Figure 2 construction plus one
        # order, and inspect its successful endpoint. Expectata: all these
        # improvements fail, while the strict ratio passes at 347.
        # Resultata before: optimality at individual chart columns was unknown.
        from pow2rate import check_columns
        self.assertEqual(check_columns(), [347])

    def test_first_catalogue_excess_at_347(self):
        # Replicata: compare the excess of the order-405 witness with the
        # greatest earlier excess permitted by the certified ratio 7/6.
        # Expectata: the proof displays both integer bounds, 58 and 57.
        # Resultata before: the first catalogue exponent for excess 58 was implicit.
        page = (ROOT/'index.html').read_text()
        proof = page.split('id="pow2-rate">')[1].split('</blockquote>')[0]
        visible = re.sub(r'<!--.*?-->', '', proof, flags=re.S).replace(' ', '')
        k, m = 347, 405
        self.assertIn((str(m), str(k), str(m-k)),
                      re.findall(r'\\delta=(\d+)-(\d+)=(\d+)', visible))
        self.assertIn((str(k-1), '6', str((k-1)//6)),
                      re.findall(r'\\lfloor(\d+)/(\d+)\\rfloor=(\d+)', visible))

    def test_first_excess_45_and_the_interval_for_every_first(self):
        # Replicata: substitute t = 21 into the six-block construction, then
        # compare the general interval with every first in the plotted data.
        # Expectata: the construction attains 45 at the first allowable
        # exponent and both interval endpoints enclose every recorded first.
        # Resultata before: neither consequence appeared in the proof.
        from pow2rate import pow2_7360_orders
        page = (ROOT/'index.html').read_text()
        finite, = re.findall(r'<p id="excess-45">(.*?)</p>', page, re.S)
        k, t = 270, 21
        self.assertGreater(25*2**k, 29*7360**t)
        self.assertEqual((15*t-k, (k-1)//6), (45, 44))
        self.assertIn(r'25\cdot2^{270}>29\cdot7360^{21}', finite)
        self.assertIn(r'\delta=315-270=45', finite)
        general, = re.findall(r'<p id="first-exponent">(.*?)</p>', page, re.S)
        self.assertIn(r'\lceil d/\gamma\rceil\le K_d\le\lceil(d+1)/\gamma\rceil', general)
        # Spec change (Gemini Neon, 2026-12-06; dreeves: "you can make the quals reflect the new reality"):
        # check the 7360:15 interval against the 7360:15-catalogue orders (pagedata/pow2-firsts.txt);
        # live 20288:17-catalogue chart bounds are checked by quals_pow2_20288.py and quals_pow2.py.
        excess = [m-j for j, m in enumerate(pow2_7360_orders(), 1)]
        for d in range(1, max(excess)+1):
            j = next(j for j, value in enumerate(excess, 1) if value >= d)
            self.assertLess(2**(15*(j-1)), 7360**(j+d))
            self.assertLessEqual(7360**(j+d), 2**(15*j))

    def test_catalogue_cutoff_including_ties_and_a_single_block(self):
        # Replicata: compute gcds above and at the asserted rate. Include
        # a one-block library, equal ratios and zero-order factors.
        # Expectata: admitting the final ratio removes the last odd common
        # prime. Resultata before: the page gave no criterion for a library.
        from pow2rate import catalogue, rate_gcds
        self.assertEqual(rate_gcds(catalogue(), 7360, 15), (48, 16))
        self.assertEqual(rate_gcds([(2,1)], 2, 1), (0, 2))
        self.assertEqual(rate_gcds([(2,1), (4,2), (1,0), (3,0)], 4, 2), (0, 2))
        self.assertEqual(rate_gcds([(6,3), (10,3), (15,3), (2,1)], 6, 3), (0, 6))
        body = (ROOT/'index.html').read_text().split('id="pow2-rate">')[1].split('</blockquote>')[0]
        self.assertIn(r'H_t=(b-1)a^t+bH_{t-1}', re.sub(r'<!--.*?-->', '', body, flags=re.S))

    def test_next_sixteen_catalogue_firsts_have_both_bounds(self):
        # Replicata: construct orders after the chart and exclude the same
        # excess immediately before each first. Expectata: the sixteen
        # exponents printed in their order agree with the two certificates.
        # Resultata before: just the firsts at 270 and 347 were reported.
        from pow2rate import first_exponents
        page = (ROOT/'index.html').read_text()
        paragraph, = re.findall(r'<p id="catalogue-firsts">(.*?)</p>', page, re.S)
        printed, = re.findall(r'\\\((261,.*?)\\\)', paragraph)
        exponents = list(map(int, re.findall(r'\d+', printed)))
        self.assertEqual(len(exponents), 16)
        self.assertEqual(first_exponents(), exponents)

    def test_new_joins_sum_to_their_power_with_verified_factor_orders(self):
        # Replicata: evaluate every product of the new joins using
        # factor orders from the two chart datasets, then concatenate them.
        # Expectata: exact powers of two, each at a catalogue first of
        # pagedata/pow2-firsts.txt and reaching that first's excess.
        # Resultata before: the five mixed-order joins had no certificate.
        # 2026-12-01 (Opus 5.5; dreeves, of the pins that each batch moves: "if
        # there's a best-of-all-worlds way to make these less wolf-crying, that
        # would be good"): the exponents and excesses read from the firsts file,
        # until then pinned (last as 261:43, 270:45, 283:47, 289:48, 294:49,
        # 314:52, 318:53, 342:57; 314:52, a join of 22 products, came that day
        # with 2400:17). Control: the least join, its excess one more, is flagged.
        from math import prod
        from pow2rate import chart, first_joins
        data = chart('mstar')
        orders = {n:row[0] for n,row in enumerate(data['cols'],1)}
        orders.update((n,m) for n,m,*_ in data['past'])
        orders.update((1<<k,row[0]) for k,row in enumerate(chart('pow2')['cols'],1))
        rows = (ROOT/'pagedata/pow2-firsts.txt').read_text().splitlines()[1:]
        excess = {k:d for d,k in (map(int,row.split()) for row in rows)}
        joins = first_joins()
        self.assertTrue(joins)
        for k,parts in joins.items():
            self.assertTrue(all(count > 0 for count,factors in parts))
            self.assertEqual(sum(count*prod(factors) for count,factors in parts), 1<<k)
        reached = {k:min(sum(orders[n] for n in factors) for _,factors in parts) for k,parts in joins.items()}
        wrong = lambda excess: [k for k in joins if k not in excess or reached[k] != k+excess[k]]
        self.assertEqual(wrong(excess), [])
        k = min(joins)
        self.assertEqual(wrong({**excess, k:excess[k]+1}), [k])

    def test_alphabet_with_no_coprime_pair(self):
        # Replicata: take 6,10,15 and all its t-factor products. Enumerate
        # sums through one full period above the inductive threshold.
        # Expectata: the threshold works even though each pair shares a
        # prime. Resultata before: the page only treated a coprime pair.
        coins, threshold = {1}, 0
        for t in range(1,4):
            coins = {c*a for c in coins for a in (6,10,15)}
            threshold = 5*15**t + 6*threshold
            reachable = {0}
            for n in range(1,threshold + 6**t):
                if any(n-a in reachable for a in coins):
                    reachable.add(n)
            self.assertTrue(all(n in reachable for n in range(threshold, threshold + 6**t)))

    def test_one_order_gap_at_every_power(self):
        # Replicata: check the 900 residues immediately above the uniform
        # threshold at each of six successive depths. Peel two factors at
        # a time, then solve the final depth directly. Expectata: every step
        # leaves a nonnegative representable amount and both parities work.
        # Resultata before: the explicit all-powers estimate lost over 20 orders.
        from pow2rate import heads_mod9, check_uniform_bound
        atoms = (30,51,230,241,242,245)
        direct = [0] + [float('inf')]*29
        for _ in range(29):
            direct = [min([v] + [x + direct[(r-x)%30] for x in atoms])
                      for r,v in enumerate(direct)]
        for t in range(6,12):
            start = (29*230**t + 24)//25
            for amount in range(start,start+900):
                h = amount
                for j in range(t,1,-2):
                    heads = heads_mod9(j)
                    self.assertEqual({z%9 for z in heads}, set(range(9)))
                    z, = [v for v in heads if v%9 == h%9]
                    e = (h-z)*pow(51**j,-1,100)%100
                    h, rem = divmod(h-z-e*51**j,900)
                    self.assertEqual(rem, 0)
                    self.assertGreaterEqual(h, 0)
                if t%2:
                    self.assertGreaterEqual(h, direct[h%30])
        check_uniform_bound()
        page = (ROOT/'index.html').read_text().split('id="pow2-rate">')[1].split('</blockquote>')[0]
        self.assertIn(r'\lfloor\alpha k\rfloor-1', re.sub(r'<!--.*?-->', '', page, flags=re.S))

    def test_both_values_recur(self):
        # Replicata: locate actual exponents in each sufficient interval,
        # including examples past the chart. Expectata: each interval has
        # the stated constant, and two intervals inside the chart agree
        # with the exact catalogue optimum. Resultata before: eventual
        # equality with the upper integer had not been addressed.
        from pow2rate import check_sharpness, pow2_7360_orders
        check_sharpness()
        for t,k in ((13,167), (39,501), (65,835)):
            self.assertEqual(k%2, 1)
            self.assertLess(7360**t, 2**k)
            self.assertLess(2**k*7360, 7712*7360**t)
        for t,k in ((8,103), (9,116), (10,129)):
            self.assertLessEqual(29*7360**t, 25*2**k)
            self.assertLess(2**(15*k), 7360**(15*t+1))
        # Spec change (Gemini Neon, 2026-12-06; dreeves: "you can make the quals reflect the new reality"):
        # check the 7360:15-catalogue optima at k=103,167 (120, 194); live chart now reaches 121 and 197.
        rows = pow2_7360_orders()
        self.assertEqual((rows[102], rows[166]), (120,194))

    def test_two_sequences_approach_the_real_line(self):
        # Replicata: first check an entire lifted decomposition. Then check
        # the integer congruence and residual threshold of a much closer fit.
        # Expectata: a single top product plus shorter products suffices; the
        # larger example reaches floor(alpha*k) with only the original pair.
        # Resultata before: an O(1) loss still allowed a positive lower limit.
        from pow2rate import coefficients, check_approximation
        h,t,k = 2,12,156
        rem = 2**(k-6*t)-115**t
        d = coefficients(115,27,t-h,rem//27**h)
        self.assertGreaterEqual(min(d), 0)
        self.assertEqual(2**k, 7360**t + sum(x*1728**(t-j)*7360**j for j,x in enumerate(d)))
        check_approximation()
        k,t = 437762,34079
        self.assertLess(7360**(15*t), 2**(15*k))
        self.assertLess(2**(15*k), 7360**(15*t+1))
        body = (ROOT/'index.html').read_text().split('id="pow2-rate">')[1].split('</blockquote>')[0]
        self.assertIn(r'\liminf_{k\to\infty}(\alpha k-M_k)=0', re.sub(r'<!--.*?-->', '', body, flags=re.S))


if __name__ == '__main__':
    unittest.main()
