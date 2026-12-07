"""Quals for the powers-of-two limit and its finite witness in the Asymptotics section."""
from fractions import Fraction
from functools import cache
from math import prod
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proofs'))
sys.path.insert(0, str(ROOT / 'quals'))

# 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems", of recomputing Astra's sections on the
# sequences of 2026-12-06 and pointing the quals that Gemini Neon had pinned to the 7360:15 catalogue back at the live
# data): the quals read the champion, its construction and the page's numbers from proofs/pow2rate.py and the data.
# The numbers of the page of 2026-12-06 and before are a control: today's pow2rate.py on the data of quals_index's
# BEFORE_GEMINI (frozen()), where the champion was 7360:15. Each changed qual says what it held until then.

FROZEN = r'''
import json, sys
sys.path.insert(0, "proofs")
import pow2rate as p
con = p.construction()
N, M = con.champion
gap, table, K = p.uniform_gap(con)
lower = [0] + [col[0] for col in p.chart("pow2")["cols"]]
try:
    above = list(p.first_above(7, 6)[:2])
except StopIteration:
    above = None
earliest = p.earliest_firsts(con)
rows = [list(map(int, line.split())) for line in open("pagedata/pow2-firsts.txt").read().splitlines()[1:]]
print(json.dumps(dict(champion=con.champion, coin=con.coin, coin_example=p.coin_example(con),
    coin_threshold=p.coin_threshold(con), above=above, gcds=p.rate_gcds(p.catalogue(), N, M),
    gap=[gap, table, K, max(lower[j] for j in table)], sharpness=p.check_sharpness(con),
    approximations=p.approximations(con), earliest=earliest,
    copies=[p.first_at_bound(con, k, t, b)[1][0] for b, t, k in earliest],
    offsets=[p.offset(con, b) for b in con.spread], columns=p.check_columns(), firsts=rows)))
'''


@cache
def frozen():
    """Today's pow2rate.py on the data of BEFORE_GEMINI (about 16 s, once a run)."""
    import quals_index as qi
    with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
        out = subprocess.run([sys.executable, '-B', '-I', '-S', '-c', FROZEN], cwd=root, capture_output=True,
                             text=True, check=True).stdout
    return json.loads(out)


def proof():
    """The text of #pow2-rate without its comments."""
    page = re.sub(r'<!--.*?-->', '', (ROOT/'index.html').read_text(), flags=re.S)
    return page.split('id="pow2-rate">')[1].split('</blockquote>')[0]


def paragraphs():
    return re.findall(r'<p[^>]*>(.*?)</p>', proof(), re.S)


def formulas(text):
    """The text's formulas, without spaces."""
    return [f.replace(' ', '') for f in re.findall(r'\\\((.*?)\\\)', text, re.S)]


def among(text, found):
    """Whether text is within one of the formulas found."""
    return any(text in f for f in found)


def paragraph(formula):
    """The one paragraph of #pow2-rate with formula among its formulas (spaces removed)."""
    found = [p for p in paragraphs() if any(formula in f for f in formulas(p))]
    assert len(found) == 1, (formula, len(found))
    return found[0]


def firsts_table():
    """The rows (d, K_d) of the table that #catalogue-prefix links, and the last exponent it covers."""
    text, = re.findall(r'<p id="catalogue-prefix">(.*?)</p>', proof(), re.S)
    path, = re.findall(r'href="(pagedata/[^"]+)"', text)
    last = int(re.search(r'k\\le(\d+)', text)[1])
    return [tuple(map(int, line.split())) for line in (ROOT/path).read_text().splitlines()[1:]], last


def optima(rows, last):
    """M_k for k = 0..last from the firsts (d, K_d): the excess at k is the largest d with K_d <= k."""
    excess = [0]*(last+1)
    for d, k in rows:
        assert k <= last
        excess[k] = max(excess[k], d)
    for k in range(1, last+1):
        excess[k] = max(excess[k], excess[k-1])
    return [k+e for k, e in enumerate(excess)]


def floors(N, M, last):
    """floor(alpha k) for k = 0..last, alpha = M/log2 N: the largest m with N^m <= 2^(M k), by integers."""
    out, m, power = [], 0, 1
    for k in range(last+1):
        while power*N <= 1 << (M*k):
            m, power = m+1, power*N
        out.append(m)
    return out


def interval_failures(rows, N, M, gap):
    """The firsts (d, K) outside the interval: the construction's bound floor(alpha k) - gap reaches d at K-1, or the
    catalogue's bound floor(alpha k) does not reach it at K."""
    return [(d, K) for d, K in rows if not (2**(M*(K-1)) < N**(K-1+d+gap) and N**(K+d) <= 2**(M*K))]


def recurrences(con, n2, optimum):
    """(t, k, M_k expected) where the construction gives M t = floor(alpha k) (den 2^k >= num N^t, t >= depth,
    2^(M k) < N^(M t+1)) and where the sharpness argument gives M t - 1 (t > depth, N^t < 2^k < (n2/N) N^t, 2^k and
    N^t in different classes mod 3), through the last k of optimum."""
    N, M = con.champion
    num, den = con.threshold.numerator, con.threshold.denominator
    last = len(optimum)-1
    floor = floors(N, M, last)
    powers = [1]
    while powers[-1] < 1 << last:
        powers.append(powers[-1]*N)
    top, minus, ta, tb = [], [], 0, 0
    for k in range(1, last+1):
        while num*powers[ta+1] <= den << k:  # ta: the largest t with (num/den) N^t <= 2^k
            ta += 1
        while powers[tb+1] < 1 << k:  # tb: the largest t with N^t < 2^k
            tb += 1
        if ta >= con.depth and floor[k] == M*ta:
            top.append((ta, k, M*ta))
        if tb > con.depth and N << k < n2*powers[tb] and pow(2, k, 3) != pow(N, tb, 3):
            minus.append((tb, k, M*tb-1))
    return top, minus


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
        # Expectata: both of the champion's order, the length exactly the power of
        # two shown, its order exceeding 7k/6. A change of one bit destroys the order.
        # Resultata before: the page only reported a finite ratio of 7/6.
        # 2026-12-07 (Opus 5.5): the two lengths, their order and the identity come from the construction (until then
        # 1728:15 and 7360:15, 2^3034 and 3540, which frozen() holds).
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        short, long_ = con.coin
        page = (ROOT/'index.html').read_text()
        for n in con.coin:
            code, = re.findall(fr'<code id="{n}:{M}">([0-9A-F]+)</code>', page)
            p.check_code(n, M, code)
            with self.assertRaises(AssertionError):
                p.check_code(n, M, format(int(code,16)^1, f'0{len(code)}X'))
        k, t = p.coin_example(con)
        s = p.v2(long_)
        counts = p.coefficients(long_ >> s, short >> s, t, 2**(k-s*t))
        self.assertGreaterEqual(min(counts), 0)
        self.assertEqual(sum(d * short**(t-j) * long_**j for j,d in enumerate(counts)), 2**k)
        self.assertGreater(6*M*t, 7*k)
        old = frozen()
        self.assertEqual((old['coin'], old['coin_example'], old['coin_threshold']), ([1728, 7360], [3034, 236], 34))
        self.assertEqual(6*15*old['coin_example'][1]-7*old['coin_example'][0], 2)
        found = formulas(proof())
        bound = p.coin_threshold(con)
        for shown in (rf'm^*(2^{{{k}}})\ge{M*t}', rf'a={long_ >> s},\b={short >> s}', rf'\lt{bound}a^t',
                      rf'2^k\ge{bound}\cdot{N}^t', rf'{N}^7\lt2^{{{6*M}}}'):
            self.assertTrue(among(shown, found), shown)

    def test_rate_and_finite_example_are_in_the_proof(self):
        # Replicata: inspect the proof as a reader sees it, including the code
        # links and the reproducible finite construction. Expectata: the limit
        # bound is visible on the closed summary, and the two claims and their
        # sources appear in the fold. Resultata before: the stronger bound
        # and the finite certificate were absent.
        # 2026-12-07 (Opus 5.5): the rate, the linked lengths and their orders come from the construction (until then
        # 15/log2 7360 and the lengths 960, 1632, 1728, 7360, 7712, 7744, 7840 of order 15).
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        page = re.sub(r'<!--.*?-->', '', (ROOT/'index.html').read_text(), flags=re.S)
        section, = re.findall(r'<section class="asymptotics".*?</section>',page,re.S)
        summary, body = next((s,b) for s,b in re.findall(r'<details class="ai">\s*<summary>(.*?)</summary>(.*?)</details>',section,re.S)
                             if 'id="pow2-rate"' in b)
        self.assertIn(rf'\frac{{{M}}}{{\log_2{N}}}', ''.join(formulas(summary)))
        self.assertIn(r'c=\sup_{\substack{n>1\\3\nmidn}}\frac{m^*(n)}{\log_2n}', ''.join(formulas(body)))
        k, t = p.coin_example(con)
        self.assertTrue(among(rf'm^*(2^{{{k}}})\ge{M*t}', formulas(body)))
        # Native links lead to the appendix entries, whose actual codes must
        # be the sequences used in the proof (the site reserves code anchors for
        # named KaTeX links). Check both the destination and its data. A length
        # that is a product (5568 = 2 * 2784) is linked by its long factor's entry.
        examples = {n:code for n,code,_ in p.chart('mstar')['examples']}
        factors = dict(con.products)
        orders = dict(p.catalogue())
        linked = {max(factors.get(n, (n,))) for n in p.lengths(con) + [con.absorber, con.companion, *con.coin, *con.spread]}
        self.assertTrue(linked)
        for n in linked:
            self.assertIn(f'href="#entry-{n}"', body)
            code, = re.findall(fr'<code id="{n}:{orders[n]}">([0-9A-F]+)</code>',page)
            self.assertEqual(examples[n], code)
        self.assertIn('href="https://github.com/dreeves/equipow/blob/main/proofs/pow2rate.py"', body)

    def test_every_nearby_upper_bound_and_every_catalogued_block(self):
        # Replicata: run the proof's integer comparisons on the current chart.
        # Expectata: no upper bound up to 4096 or known longer block prime to 3
        # beats the champion. A genuine improvement turns this red for the page.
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

    def test_first_strict_finite_improvement_and_its_sequences(self):
        # Replicata: find the first column of Figure 2 whose order passes 7/6 of
        # its exponent, read its join on the page and check each sequence's code.
        # Expectata: the page shows that column, its join and the orders of its
        # products; every sequence has its stated order.
        # Resultata before: the two-block finite example was at exponent 3034.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the first is the
        # column that pow2rate.first_above finds (2^29 >= 34 since 2026-12-06), whose join the page displays, in place
        # of the order-405 join at 2^347 of four order-15 sequences (pow2rate.join347, gone with that catalogue's
        # paragraph). frozen() has no column past 7/6 in the chart of BEFORE_GEMINI.
        import pow2rate as p
        k, m, parts = p.first_above(7, 6)
        self.assertGreater(6*m, 7*k)
        codes = p.page_codes()
        for factors in parts:
            for n, u in factors:
                if n & (n-1):
                    code, = codes[(n, u)]
                    p.check_code(n, u, code)
                else:
                    self.assertEqual(n, 2**u)
        self.assertIsNone(frozen()['above'])
        text = paragraph(rf'2^{{{k}}}=')
        found = formulas(text)
        self.assertTrue(among(rf'm^*(2^{{{k}}})\ge{m}', found))
        self.assertTrue(among(rf'6\cdot{m}-7\cdot{k}={6*m-7*k}', found))
        join, = [f.split('=', 1)[1] for f in found if f.startswith(rf'2^{{{k}}}=')]
        value = lambda f: 2**int(f.removeprefix('2^').strip('{}')) if f.startswith('2^') else int(f)
        shown = [[value(f) for f in term.split(r'\cdot')] for term in join.split('+')]
        orders = [[int(u) for u in f.split('+')] for f in found if re.fullmatch(r'\d+(\+\d+)+', f)]
        self.assertEqual(sorted(sorted(zip(n, u)) for n, u in zip(shown, orders)),
                         sorted(sorted(map(tuple, factors)) for factors in parts))

    def test_modular_certificate_covers_the_whole_chart(self):
        # Replicata: run the check on each Figure 2 construction plus one
        # order, and on each at its own order as a control.
        # Expectata: all these improvements fail, while every column's own order passes.
        # Resultata before: optimality at individual chart columns was unknown.
        # Spec change (Opus 5.5, 2026-12-07): check_columns no longer appends the exponent 347 of the order-405 join
        # (its passing endpoint until then, [347]); the control at each column's own order takes its place.
        from pow2rate import catalogue, chart, check_columns, shortest_joins, shortest_products
        self.assertEqual(check_columns(), [])
        self.assertEqual(frozen()['columns'], [])
        lower = [col[0] for col in chart('pow2')['cols']]
        products = shortest_products(catalogue(), 243, max(lower))
        self.assertEqual([k for k, m in enumerate(lower, 1)
                          if shortest_joins(products[m])[(1 << k) % 243] > 1 << k], [])
        self.assertTrue(among(rf'1\lek\le{len(lower)}', formulas(proof())))

    def test_first_catalogue_excess_past_seven_sixths(self):
        # Replicata: compare the excess of the first witness past 7/6 with the
        # greatest earlier excess permitted by the certified ratio 7/6.
        # Expectata: the proof displays both integer bounds.
        # Resultata before: the first catalogue exponent for that excess was implicit.
        # 2026-12-07 (Opus 5.5): the exponent and order come from pow2rate.first_above (until then 347 and 405,
        # with the bounds 58 and 57).
        from pow2rate import first_above
        k, m, _ = first_above(7, 6)
        visible = ''.join(formulas(proof()))
        self.assertIn((str(m), str(k), str(m-k)), re.findall(r'\\delta=(\d+)-(\d+)=(\d+)', visible))
        self.assertIn((str(k-1), '6', str((k-1)//6)), re.findall(r'\\lfloor(\d+)/(\d+)\\rfloor=(\d+)', visible))
        self.assertEqual((k-1)//6, m-k-1)

    def test_first_excess_past_the_chart_and_the_interval_for_every_first(self):
        # Replicata: substitute the stated t into the construction from seeds, then
        # compare the general interval with every first in the table of firsts.
        # Expectata: the construction attains the first excess past Figure 2 at the
        # table's first exponent for it, the residue calculation excludes it one
        # exponent earlier, and both interval endpoints enclose every recorded first.
        # Resultata before: neither consequence appeared in the proof.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems", of pointing this qual, which
        # Gemini Neon had pinned to the 7360:15 catalogue's orders, back at the live data): the excess, its exponent
        # and t, the gap and the firsts come from the data (until 2026-12-06 excess 45 at 2^270 with t = 21 and the
        # interval with gap 1 at the columns of Figure 2); the interval now covers the whole table, and frozen()'s
        # table of BEFORE_GEMINI is the control at gap 1.
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        num, den = con.threshold.numerator, con.threshold.denominator
        rows, _ = firsts_table()
        cols = p.chart('pow2')['cols']
        d = 1+max(col[0]-k for k, col in enumerate(cols, 1))
        K = dict(rows)[d]
        t, rest = divmod(K+d, M)
        self.assertEqual(rest, 0)
        self.assertGreaterEqual(t, con.depth)
        self.assertGreater(den*2**K, num*N**t)
        products = p.shortest_products(p.catalogue(), 243, K-1+d)
        self.assertGreater(p.shortest_joins(products[K-1+d])[(1 << (K-1)) % 243], 1 << (K-1))
        self.assertEqual(floors(N, M, K-1)[-1], K-1+d)
        finite, = re.findall(rf'<p id="excess-{d}">(.*?)</p>', proof(), re.S)
        found = formulas(finite)
        for shown in (f't={t}', rf'{den}\cdot2^{{{K}}}\gt{num}\cdot{N}^{{{t}}}', rf'{M}\cdot{t}={M*t}',
                      rf'\delta={M*t}-{K}={d}', rf'\lfloor{K-1}\alpha\rfloor={K-1+d}'):
            self.assertTrue(among(shown, found), shown)
        self.assertIn(str(d-1), found)
        gap, _, _ = p.uniform_gap(con)
        general, = re.findall(r'<p id="first-exponent">(.*?)</p>', proof(), re.S)
        self.assertTrue(among(rf'\lceild/\gamma\rceil\leK_d\le\lceil(d+{gap})/\gamma\rceil', formulas(general)))
        self.assertEqual(interval_failures(rows, N, M, gap), [])
        self.assertTrue(interval_failures(rows, N, M, 0))
        old = frozen()
        self.assertEqual(old['gap'][0], 1)
        self.assertEqual(interval_failures(old['firsts'], *old['champion'], 1), [])
        self.assertTrue(interval_failures(old['firsts'], *old['champion'], 0))

    def test_catalogue_cutoff_including_ties_and_a_single_block(self):
        # Replicata: compute gcds above and at the asserted rate. Include
        # a one-block library, equal ratios and zero-order factors.
        # Expectata: admitting the final ratio removes the last odd common
        # prime. Resultata before: the page gave no criterion for a library.
        # 2026-12-07 (Opus 5.5): at the live champion, with the gcds that the page states (48 and 16, as at 7360:15).
        from pow2rate import catalogue, construction, rate_gcds
        N, M = construction().champion
        gcds = rate_gcds(catalogue(), N, M)
        self.assertEqual(gcds, (48, 16))
        self.assertEqual(frozen()['gcds'], [48, 16])
        self.assertEqual(rate_gcds([(2,1)], 2, 1), (0, 2))
        self.assertEqual(rate_gcds([(2,1), (4,2), (1,0), (3,0)], 4, 2), (0, 2))
        self.assertEqual(rate_gcds([(6,3), (10,3), (15,3), (2,1)], 6, 3), (0, 6))
        self.assertTrue(among(r'H_t=(b-1)a^t+bH_{t-1}', formulas(proof())))
        ratio = [rf'{M}/\log_2{N}', *map(str, gcds)]
        self.assertTrue(any(found[i:i+3] == ratio for found in map(formulas, paragraphs()) for i in range(len(found))))

    def test_earliest_catalogue_firsts_have_both_bounds(self):
        # Replicata: build the joins that pow2rate.earliest_firsts finds and compare
        # their exponents with the table of firsts and the catalogue's bound.
        # Expectata: each is the table's first for its excess, at the earliest
        # exponent that the catalogue's bound allows.
        # Resultata before: just the firsts at 270 and 347 were reported.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the sixteen
        # exponents 261..347 of excesses 43 to 58 (#catalogue-firsts and pow2rate.first_exponents), which left the page
        # with the 7360:15 catalogue, give way to the joins at the earliest exponent of #first-at-bound; frozen() holds
        # that catalogue's (K_127 = 758, K_99 = 591, K_448 = 2672, K_183 = 1092).
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        rows, _ = firsts_table()
        first = dict(rows)
        earliest = p.earliest_firsts(con)
        self.assertEqual([b for b, _, _ in earliest], list(con.spread))
        for b, t, k in earliest:
            d = M*t-k
            self.assertEqual(first[d], k)
            self.assertLess(2**(M*(k-1)), N**(k-1+d))
            self.assertLessEqual(N**(k+d), 2**(M*k))
        old = frozen()
        self.assertEqual(old['earliest'], [[7360, 59, 758], [7712, 46, 591], [7744, 208, 2672], [7840, 85, 1092]])
        self.assertEqual(old['copies'], [7, 12, 11, 22])
        self.assertEqual({d: k for d, k in old['firsts'] if d in (127, 99, 448, 183)},
                         {127: 758, 99: 591, 448: 2672, 183: 1092})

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
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems"): the joins are the
        # page's of the catalogue of 2026-12-06, the first past Figure 2 (pow2rate.fill) and those at the earliest
        # exponent (pow2rate.first_at_bound), in place of pow2rate.first_joins of the 7360:15 catalogue, which left
        # the page with it; a product's order adds its factors' (5568 = 2 * 2784 by the construction's products).
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        data = p.chart('mstar')
        orders = {n:row[0] for n,row in enumerate(data['cols'],1)}
        orders.update((n,m) for n,m,*_ in data['past'])
        orders.update((1<<k,row[0]) for k,row in enumerate(p.chart('pow2')['cols'],1))
        for n, factors in con.products:
            self.assertEqual(prod(factors), n)
            orders[n] = sum(orders[f] for f in factors)
        rows, _ = firsts_table()
        excess = {k:d for d,k in rows}
        d = 1+max(col[0]-k for k, col in enumerate(p.chart('pow2')['cols'], 1))
        K = dict(rows)[d]
        joins = {K: p.fill(con, (K+d)//M, 1 << K)}
        joins.update((k, p.first_at_bound(con, k, t, b)) for b, t, k in p.earliest_firsts(con))
        self.assertEqual(len(joins), 1+len(con.spread))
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

    def test_heads_and_thresholds_are_the_page_s(self):
        # Replicata: read the nine head values, the corrector, the pair and the
        # thresholds' recurrence from the proof, and evaluate them.
        # Expectata: they are the construction's, the heads meet every class
        # modulo 9, and the threshold holds at the two depths and by induction.
        # Resultata before: the page's numbers were checked only by the program.
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        a = N >> con.shift
        p.check_thresholds(con)
        text = paragraph('0,a^2,')
        found = formulas(text)
        nine, = [f for f in found if f.startswith('0,a^2,')]
        def value(term):
            v = 1
            for factor in term.split(r'\cdot'):
                digits, base, power = re.fullmatch(r'(\d*)(a?)(?:\^(\d+))?', factor).groups()
                power = int(power or 1)
                v *= int(digits or 1)*a**power if base else int(digits)**power
            return v
        heads = [sum(x*y for x, y in head) for head in con.heads]
        self.assertEqual(sorted(value(term) for term in nine.replace(r'\allowbreak', '').split(',')), sorted([0]+heads))
        self.assertIn(f'a={a}', found)
        recurrence, = [f for f in found if f.startswith('H_t=')]
        first, rest = recurrence.removeprefix('H_t=').split('+', 1)
        c, e = map(int, re.fullmatch(r'(\d+)a\^\{t-(\d)\}', first).groups())
        self.assertEqual(c*a**(2-e), max(heads))
        self.assertEqual(rest, rf'99\cdot{con.corrector}^t+{con.pair**2}H_{{t-2}}')
        num, den = con.threshold.numerator, con.threshold.denominator
        for shown in (rf'9\mid{con.corrector}^t', rf'\gcd({con.corrector},100)=1', rf'{con.pair**2}={con.pair}^2',
                      rf'H_1={con.pair-1}\cdot{con.odd}', f't={con.depth},{con.depth+1}', rf'{den}H_t\le{num}a^t',
                      rf't\ge{con.depth+2}', f't={con.depth+2}'):
            self.assertTrue(among(shown, found), shown)

    def test_uniform_gap_at_every_power(self):
        # Replicata: fill the 900 residues immediately above the uniform
        # threshold at each of six successive depths, for every construction
        # from seeds, and read the table of exponents j_r on the page.
        # Expectata: every fill is of products of t seeds, the table is the
        # checker's, and the bound holds with the stated gap.
        # Resultata before: the explicit all-powers estimate lost over 20 orders.
        # 2026-12-07 (Opus 5.5): pow2rate.fill and the table of each champion in place of the 7360:15 catalogue's
        # own peeling by heads_mod9 and check_uniform_bound (both gone with it); the gap, its table and its first
        # exponent come from pow2rate.uniform_gap (until then gap 1 from k = 148, which frozen() holds).
        import pow2rate as p
        for con in p.CONSTRUCTIONS.values():
            p.check_thresholds(con)
            seeds = set(p.lengths(con))
            a = con.champion[0] >> con.shift
            for t in range(con.depth, con.depth+6):
                start = -(-con.threshold.numerator*a**t // con.threshold.denominator)
                for r in range(start, start+900):
                    parts = p.fill(con, t, r << (con.shift*t))
                    self.assertTrue(all(c > 0 and len(factors) == t and set(factors) <= seeds for c, factors in parts))
                    self.assertEqual(sum(c*prod(factors) for c, factors in parts), r << (con.shift*t))
        con = p.construction()
        N, M = con.champion
        gap, table, K = p.uniform_gap(con)
        lower = [0] + [col[0] for col in p.chart('pow2')['cols']]
        found = formulas(proof())
        listed, = [f.replace(r'\allowbreak', '') for f in found if f.startswith('0,1,') and len(f.split(',')) > 3]
        tokens, shown = listed.split(','), []
        for i, x in enumerate(tokens):
            shown += range(shown[-1]+1, int(tokens[i+1])) if x == r'\ldots' else [int(x)]
        self.assertEqual(shown, table)
        num, den = con.threshold.numerator, con.threshold.denominator
        for text in (rf'\lfloor\alphak\rfloor-{gap}', rf'r=0,1,\ldots,{M-1}', rf'u_r\le{max(lower[j] for j in table)}',
                     rf'({num}\cdot2^{{j_r}})^{{{M}}}\le{den}^{{{M}}}{N}^{{u_r+{gap}}}', rf'k\ge{K}', rf't\ge{con.depth}',
                     rf'1\lek\lt{K}'):
            self.assertTrue(among(text, found), text)
        for k in p.lowest(con):
            self.assertTrue(among(rf'\lfloor{k}\alpha\rfloor-{gap}={lower[k]}', found))
        self.assertEqual(frozen()['gap'],
                         [1, [0, 1, 2, 3, 4, 69, 70, 45, 46, 34, 22, 10, 62, 37, 38], 148, 81])

    def test_three_values_through_the_table(self):
        # Replicata: compute floor(alpha k) by integers at every exponent of the
        # table of firsts and compare it with the catalogue optimum there.
        # Expectata: the optimum is floor(alpha k) less 0, 1 or the gap, all
        # occur, and the page gives the counts and the exponents of the lowest.
        # Resultata before: the counts were stated without a qual.
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        gap, _, _ = p.uniform_gap(con)
        rows, last = firsts_table()
        optimum, top = optima(rows, last), floors(N, M, last)
        drops = [top[k]-optimum[k] for k in range(1, last+1)]
        self.assertEqual(set(drops), set(range(gap+1)))
        lowest = [k for k in range(1, last+1) if top[k]-optimum[k] == gap]
        text = paragraph(rf'k={last}')
        found = formulas(text)
        self.assertIn(','.join(map(str, lowest)), found)
        plain = re.findall(r'\d+', re.sub(r'\\\(.*?\\\)', ' ', text, flags=re.S))
        for count in (drops.count(i) for i in range(gap)):
            self.assertIn(str(count), plain)

    def test_two_largest_values_recur(self):
        # Replicata: locate actual exponents in each sufficient interval through
        # the table of firsts. Expectata: each interval has the stated constant,
        # the catalogue optimum there agrees, and the page's example is one.
        # Resultata before: eventual equality with the upper integer had not been addressed.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems", of pointing this qual, which
        # Gemini Neon had pinned to the 7360:15 catalogue's orders, back at the live data): every exponent through
        # the table in either interval in place of three examples each, the runner-up and the example from the data
        # (until then 7712 and 584 at k = 501, with the optima 120 and 194 at 103 and 167, which frozen() holds).
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        n2, _ = p.check_sharpness(con)
        rows, last = firsts_table()
        optimum = optima(rows, last)
        top, minus = recurrences(con, n2, optimum)
        self.assertTrue(top and minus)
        self.assertEqual([(t, k) for t, k, m in top + minus if optimum[k] != m], [])
        text = paragraph(rf'\log_2({n2}/{N})')
        found = formulas(text)
        example = [(int(found[i-1]), int(f[2:])) for i, f in enumerate(found) if re.fullmatch(r'k=\d+', f) and found[i-1].isdigit()]
        self.assertEqual(len(example), 1)
        m, k = example[0]
        self.assertIn(((m+1)//M, k, m), minus)
        j = int(re.search(rf'\(2\^\{{(\d+)\}}/{N}\)\\lt1', ''.join(found))[1])
        self.assertGreaterEqual(p.chart('pow2')['cols'][j-1][0], M-1)
        self.assertLess(con.threshold.numerator*2**j, con.threshold.denominator*N)
        self.assertTrue(among(rf't\ge{con.depth+1}', found))
        old = frozen()
        self.assertEqual(old['sharpness'], [7712, 15])
        old_con = p.CONSTRUCTIONS[tuple(old['champion'])]
        old_optimum = optima(old['firsts'], last)
        top, minus = recurrences(old_con, old['sharpness'][0], old_optimum)
        self.assertEqual([(t, k) for t, k, m in top + minus if old_optimum[k] != m], [])
        self.assertIn((8, 103, 120), top)
        self.assertIn((13, 167, 194), minus)
        self.assertIn((39, 501, 584), minus)

    def test_two_sequences_approach_the_real_line(self):
        # Replicata: first check an entire lifted decomposition. Then check
        # the integer congruence and residual threshold of a much closer fit.
        # Expectata: a single top product plus shorter products suffices; the
        # larger example reaches floor(alpha*k) with only the original pair.
        # Resultata before: an O(1) loss still allowed a positive lower limit.
        # 2026-12-07 (Opus 5.5): the decompositions are pow2rate.approximations' for the champion and its companion
        # (until then 2^156 by 7360 and 1728 at h = 2, and pow2rate.check_approximation, gone with that catalogue;
        # frozen() holds its two instances), and the page's constant is the coin bound of that pair.
        import pow2rate as p
        con = p.construction()
        N, M = con.champion
        s = p.v2(N)
        a, c = N >> s, con.companion >> s
        found = p.approximations(con)
        self.assertEqual([h for h, _, _ in found], [1, 2])
        for h, t, k in found:
            rem = 2**(k-s*t)-a**t
            self.assertEqual(rem % c**h, 0)
            d = p.coefficients(a, c, t-h, rem//c**h)
            self.assertGreaterEqual(min(d), 0)
            self.assertEqual(2**k, N**t + sum(x*con.companion**(t-j)*N**j for j,x in enumerate(d)))
        self.assertIn([2, 12, 156], frozen()['approximations'])
        self.assertIn([1, 79, 1018], frozen()['approximations'])
        k,t = 437762,34079
        self.assertLess(7360**(15*t), 2**(15*k))
        self.assertLess(2**(15*k), 7360**(15*t+1))
        bound = (c-1)*a//(a-c)+1
        shown = formulas(proof())
        for text in (rf'\log_2(1+{bound}({c}/{a})^h)\lt\varepsilon', rf'{bound}\cdot{a}^{{t-h}}',
                     r'\liminf_{k\to\infty}(\alphak-M_k)=0'):
            self.assertTrue(among(text, shown), text)


if __name__ == '__main__':
    unittest.main()
