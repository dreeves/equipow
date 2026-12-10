"""Independent arithmetic and page quals for the density of earliest firsts."""
from fractions import Fraction
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
sys.path.insert(0, str(ROOT/'quals'))

# Today's finite_orders on the data of a tree that quals_index.frozen_tree makes: the scan through the exponent that
# #catalogue-prefix names, the table it links, and Figure 2's number of columns.
SCAN = r'''
import json, re, sys
sys.path.insert(0, "proofs")
from firstdensity import finite_orders
from pow2rate import chart
text, = re.findall(r'<p id="catalogue-prefix">(.*?)</p>', open("index.html").read(), re.S)
path, = re.findall(r'href="(pagedata/[^"]+)"', text)
last = int(re.search(r'k\\le(\d+)', text)[1])
table = [list(map(int, line.split())) for line in open(path).read().splitlines()[1:]]
print(json.dumps(dict(orders=finite_orders(last), table=table, columns=len(chart("pow2")["cols"]))))
'''

# Today's density_bounds on the data of a tree that quals_index.frozen_tree makes, at q = 3^2 and at q = 3^h for the h
# of the command line, with the champion of that tree's catalogue.
DENSITY = r'''
import json, sys
sys.path.insert(0, "proofs")
from firstdensity import base_blocks, density_bounds
from pow2rate import catalogue, champion
blocks = base_blocks()
h = int(sys.argv[1])
print(json.dumps(dict(champion=champion(catalogue()), early=[str(x) for x in density_bounds(blocks, 2)],
                      fine=[str(x) for x in density_bounds(blocks, h)])))
'''


class FirstDensity(unittest.TestCase):
    def test_the_figure_quotes_the_percentage_proved_at_its_link(self):
        # The number beside Figure 2 referred to the previous catalogue.
        # Round both certified endpoints to the precision quoted in the link.
        page = (ROOT/'index.html').read_text()
        link, = re.findall(r'<a href="#first-frequency">([^<]+%)\s*[^<]*</a>', page)
        value, = re.findall(r'(\d+\.\d+)%', link)
        proof, = re.findall(r'<p id="first-frequency">(.*?)</p>', page, re.S)
        bounds = re.search(r'([\d.]+)\\%\\lt D\\lt([\d.]+)\\%', proof).groups()
        places = len(value.split('.')[1])
        self.assertEqual({round(Fraction(x), places) for x in bounds}, {Fraction(value)})

    def test_product_period_predicts_future_residue_sums(self):
        # Replicata: certify a period in an alphabet with a cheap late factor;
        # continue the original finite convolution independently afterwards.
        # Expectata: every predicted residue sum equals its finite optimum.
        # Resultata before: the site knew just a lower density.
        from firstdensity import stationary_sums
        from math import inf
        q = 9
        blocks = [(2, 1), (7360, 15), (1728, 15), (3*7360**4, 93)]
        # 2026-12-07 (Opus 5.5): stationary_sums takes the champion since the catalogue's moved to 20288:17 on
        # 2026-12-06; this alphabet's is 7360:15, as before.
        rows, end = stationary_sums(blocks, q, (7360, 15))
        finite = [[q, *range(1, q)]]
        for m in range(1, end+31):
            row = [inf]*q
            for n, u in blocks:
                for r, cost in enumerate(finite[max(0, m-u)]):
                    row[n*r % q] = min(row[n*r % q], n*cost)
            finite.append(row)
            if m >= end:
                sums = [0]+[inf]*(q-1)
                for _ in range(q-1):
                    sums = [min(sums[r], *(row[s]+sums[(r-s) % q] for s in range(q))) for r in range(q)]
                t, j = divmod(m, 15)
                self.assertEqual([rows[j][r]*7360**t for r in range(q)],
                                 [sums[r*pow(7360, t, q) % q] for r in range(q)])

    def test_composite_atoms_do_not_change_residue_sums(self):
        # Replicata: admit every chart row as an atom, then expand the derived
        # ones. Expectata: their shortest modular joins agree at every order.
        from firstdensity import base_blocks
        from pow2rate import catalogue, shortest_products, shortest_joins
        def profile(blocks):
            return [shortest_joins(r) for r in shortest_products(blocks, 9, 93)]
        self.assertEqual(profile(base_blocks()), profile(catalogue()))

    def test_period_requires_a_power_of_three(self):
        # Replicata: request a period at a modulus outside the proof.
        # Expectata: reject it before searching. Resultata before: the
        # checker attempted a recurrence whose termination was unproved.
        from firstdensity import stationary_sums
        with self.assertRaises(AssertionError):
            stationary_sums([(2, 1), (7360, 15)], 7, (7360, 15))  # the champion as an argument since 2026-12-07

    def test_rational_logarithm_interval(self):
        # Replicata: compare the enclosure with rational powers on both sides
        # of one, including powers of two. Expectata: integer exponentiation
        # verifies both rounded endpoints.
        from firstdensity import log_interval
        for x in (Fraction(1, 3), Fraction(1, 4), Fraction(1), Fraction(7, 3), Fraction(7360)):
            lo, hi = log_interval(x)
            self.assertLess(hi-lo, Fraction(1, 10**9))
            scale = 2048
            self.assertLessEqual(Fraction(2)**(lo*scale//1), x**scale)
            self.assertLessEqual(x**scale, Fraction(2)**(-(-hi*scale//1)))

    def test_published_density_encloses_the_exact_bounds(self):
        # Replicata: read the stated modulus and decimal endpoints, then
        # recompute from the catalogue using rational interval arithmetic.
        # Expectata: both progressions enclose the same density and the finer
        # one supports the digits on the page. Resultata before: only the
        # elementary 1.8 percent lower bound was known.
        from firstdensity import base_blocks, density_bounds
        page = (ROOT/'index.html').read_text()
        proof, = re.findall(r'<p id="first-frequency">(.*?)</p>', page, re.S)
        lo, hi = map(Fraction, re.search(r'([\d.]+)\\%\\lt D\\lt([\d.]+)\\%', proof).groups())
        h = int(re.search(r'q=3\^\{?(\d+)\}?', proof)[1])
        blocks = base_blocks()
        early = density_bounds(blocks, 2)
        a, b = density_bounds(blocks, h)
        self.assertLess(early[0], a)
        self.assertLess(b, early[1])
        self.assertLess(lo/100, a)
        self.assertLess(a, b)
        self.assertLess(b, hi/100)
        self.assertLess(hi-lo, Fraction(1, 10000))

    def test_the_density_enclosure_before_gemini(self):
        # Replicata: on the data of BEFORE_GEMINI (a70c447), when the champion was 7360:15, read #first-frequency's
        # modulus and decimal endpoints from that day's page, and recompute both progressions with today's
        # density_bounds (DENSITY), as test_published_density_encloses_the_exact_bounds does for today's page.
        # Expectata: that day's enclosure, 3.09136% < D < 3.09137% at q = 3^8, holds by today's code.
        # Resultata before: the density qual reads today's page and champion (S52 of
        # scratch/recompute-20261206/NOTES.md), and that day's enclosure was checked nowhere (Opus 5.5, 2026-12-07
        # night, new, after a fact-check of the sign-off message; red first on that day's page with the upper end
        # moved down to the lower).
        import json, subprocess
        import quals_index as qi
        proof, = re.findall(r'<p id="first-frequency">(.*?)</p>', qi.at_commit(qi.BEFORE_GEMINI, 'index.html'), re.S)
        lo, hi = map(Fraction, re.search(r'([\d.]+)\\%\\lt D\\lt([\d.]+)\\%', proof).groups())
        h = int(re.search(r'q=3\^\{?(\d+)\}?', proof)[1])
        with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
            out = json.loads(subprocess.run([sys.executable, '-B', '-I', '-S', '-c', DENSITY, str(h)], cwd=root,
                                            capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out['champion'], [7360, 15])
        (e0, e1), (a, b) = [[Fraction(x) for x in pair] for pair in (out['early'], out['fine'])]
        self.assertLess(e0, a)
        self.assertLess(b, e1)
        self.assertLess(lo/100, a)
        self.assertLess(a, b)
        self.assertLess(b, hi/100)
        self.assertLess(hi-lo, Fraction(1, 10000))

    def test_every_new_first_has_its_witness_and_predecessor(self):
        # Replicata: determine which order of the one-order interval occurs
        # in each column, and obtain the record sequence by first occurrence.
        # Expectata: all published rows equal that independent scan, with
        # the earlier sixteen agreeing with their direct joins. Resultata
        # before: consecutive firsts were certified only through excess 58.
        # Spec change (Opus 5.5, 2026-12-07; dreeves: "yes to that and fixing all the problems", of pointing the
        # quals that Gemini Neon pinned on 2026-12-06 to the 7360:15 catalogue back at the live data): the orders
        # through Figure 2 are its lower bounds again, as before that day. The sixteen direct joins of excesses 43
        # to 58 (pow2rate.first_exponents) left the page with that catalogue; in their place the firsts that
        # pow2rate.earliest_firsts builds at the earliest exponent (#first-at-bound) must be this scan's firsts.
        from firstdensity import finite_orders
        from pow2rate import chart, construction, earliest_firsts
        page = (ROOT/'index.html').read_text()
        proof, = re.findall(r'<p id="catalogue-prefix">(.*?)</p>', page, re.S)
        path, = re.findall(r'href="(pagedata/[^"]+)"', proof)
        last = int(re.search(r'k\\le(\d+)', proof)[1])
        orders = finite_orders(last)
        chart_orders = [r[0] for r in chart('pow2')['cols']]
        self.assertEqual(orders[:len(chart_orders)+1], [0]+chart_orders)
        firsts = {}
        for k, m in enumerate(orders):
            for d in range(1+len(firsts), 1+m-k):
                firsts[d] = k
        table = [tuple(map(int, line.split())) for line in (ROOT/path).read_text().splitlines()[1:]]
        self.assertEqual(table, list(firsts.items()))
        con = construction()
        built = {con.champion[1]*t-k: k for _, t, k in earliest_firsts(con)}
        self.assertTrue(built)
        self.assertEqual({d: firsts[d] for d in built}, built)
        self.assertIn(rf'K_{{{max(firsts)}}}={firsts[max(firsts)]}', proof)

    def test_the_table_before_gemini_is_today_s_scan(self):
        # Replicata: run today's finite_orders (SCAN) on the data of BEFORE_GEMINI (a70c447), when the champion was
        # 7360:15, and read that day's page.
        # Expectata: the scan's firsts are that day's pagedata/pow2-firsts.txt; the exponents that #catalogue-firsts
        # listed for the excesses after Figure 2's last are the scan's firsts of those excesses; and the first exponent
        # whose optimum exceeds 7/6 of it is the one #pow2-rate worked out, delta = m - k and floor((k-1)/6).
        # Resultata before: those two passages of that day were checked nowhere since 2026-12-07 (S23 and S44 of
        # scratch/recompute-20261206/NOTES.md), and that day's table, which quals_pow2rate's checks before Gemini
        # read, was not held to today's scan (Opus 5.5, 2026-12-07, new, red first on that day's page with one
        # exponent or the delta changed, and on that day's table with one row changed).
        import json, subprocess
        import quals_index as qi
        with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
            out = json.loads(subprocess.run([sys.executable, '-B', '-I', '-S', '-c', SCAN], cwd=root,
                                            capture_output=True, text=True, check=True).stdout)
        orders = out['orders']
        firsts = {}
        for k, m in enumerate(orders):
            for d in range(1+len(firsts), 1+m-k):
                firsts[d] = k
        self.assertEqual(out['table'], [[d, k] for d, k in firsts.items()])
        page = qi.at_commit(qi.BEFORE_GEMINI, 'index.html')
        text, = re.findall(r'<p id="catalogue-firsts">(.*?)</p>', page, re.S)
        found = [f.replace(r'\allowbreak', '') for f in re.findall(r'\\\((.*?)\\\)', text)]
        listed, = [list(map(int, f.split(','))) for f in found if ',' in f]
        start = 1+max(m-k for k, m in enumerate(orders[:out['columns']+1]))
        self.assertEqual(listed, [firsts[d] for d in range(start, start+len(listed))])
        self.assertIn(str(start), found)
        self.assertIn(str(start+len(listed)-1), found)
        k = next(k for k, m in enumerate(orders) if 6*m > 7*k)
        m = orders[k]
        proof = re.sub(r'<!--.*?-->', '', page, flags=re.S).split('id="pow2-rate">')[1].split('</blockquote>')[0]
        visible = proof.replace(' ', '')
        self.assertIn((str(m), str(k), str(m-k)), re.findall(r'\\delta=(\d+)-(\d+)=(\d+)', visible))
        self.assertIn((str(k-1), '6', str((k-1)//6)), re.findall(r'\\lfloor(\d+)/(\d+)\\rfloor=(\d+)', visible))
        self.assertEqual((k-1)//6, m-k-1)


if __name__ == '__main__':
    unittest.main()
