"""The leading coefficient of cost-constrained signed joins of the catalogue."""
from functools import cache
from math import comb
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))
sys.path.insert(0, str(ROOT/'quals'))


@cache
def frozen(commit=None):
    """check() and the champion by today's checker on the data of commit, quals_index's BEFORE_GEMINI unless named,
    before the sequences of 2026-12-06, when the champion was 7360:15: numbers that never move."""
    import json, subprocess
    import quals_index as qi
    code = ('import json,sys; sys.path.insert(0,"proofs"); from catalogue_cancellation import check; '
            'from pow2rate import catalogue, champion; print(json.dumps([check(), champion(catalogue())]))')
    with qi.frozen_tree(commit or qi.BEFORE_GEMINI) as root:
        out = subprocess.run([sys.executable, '-B', '-I', '-S', '-c', code], cwd=root, capture_output=True,
                             text=True, check=True).stdout
    exceptional, champion = json.loads(out)
    return {int(n): c for n, c in exceptional.items()}, tuple(champion)


class CatalogueCancellation(unittest.TestCase):
    def test_atomic_certificates_cover_the_published_sequences(self):
        # Replicata: recover the actual order-u coefficient from every near-unit code.
        # Expectata: each is a unit modulo three and every fast atom has the cubic root.
        # Resultata before: the catalogue rate bound only handled the stated join rule.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems", of recomputing Astra's sections
        # on the sequences of 2026-12-06): A is the live champion's, 20288^(1/17) since that day, and the atoms
        # needing a direct check are those the page names (until then A = 7360^(1/15), with 2192 and 2224 too, which
        # the data of BEFORE_GEMINI still give).
        from catalogue_cancellation import atoms, check
        from pow2rate import catalogue, champion, chart
        N, M = champion(catalogue())
        data = chart('mstar')
        rows = dict(enumerate(data['cols'],1)) | {n: row for n,*row in data['past']}
        codes = {(n,rows[n][0]): h for n,h,_ in data['examples']}
        codes.update({(int(n),int(u)):h for n,u,h in re.findall(
            r'<code id="(\d+):(\d+)">([A-F0-9]+)</code>', (ROOT/'index.html').read_text())})
        # The cubic-edge examples add two order-16 polynomials to the catalogue.
        exceptional = check()
        body, = re.findall(r'<div class="proof-body" id="catalogue-cancellation">(.*?)</div>',
                           (ROOT/'index.html').read_text(), re.S)
        named = [int(n) for n in re.findall(r'href="#entry-(\d+)"', body.split('id="catalogue-multilift"')[0])]
        self.assertEqual(sorted(named), sorted(exceptional))
        # 2026-12-08 (Opus 5.5; dreeves, 2026-12-07: "if there's a way to revamp these quals so this doesn't keep
        # happening, without weakening them, that would be great"): SPEC CHANGE. The residues are the page's, read from
        # the sentences that link the atoms: their figures less the atoms' lengths are the atoms' degrees and residues
        # (today "The degree-16 coefficients at 19712 and 19744 are both 1 modulo three"). Until then the residue was
        # written here, set(exceptional.values()) == {1}, so an atom with residue 2 needed this line edited.
        said = {int(x) for s in re.split(r'(?<=\.)\s+', body.split('id="catalogue-multilift"')[0])
                if 'href="#entry-' in s for x in re.findall(r'\d+', re.sub(r'<[^>]*>', ' ', s))} - set(exceptional)
        degrees = {u for n, u in atoms() if n in exceptional and n**M < N**(u+1) and ((n+2)//3)**2 >= 3**u}
        self.assertEqual(said, degrees | set(exceptional.values()))
        self.assertEqual(frozen(), ({2192: 2, 2224: 1, 19712: 1, 19744: 1}, (7360, 15)))
        # 2026-12-08 (Opus 5.5, after a blind review of the sign-off message asked why the spec change above alone kept
        # no old number on a fixed commit): the residues it held, both 1 at 19712 and 19744, on the data of
        # AFTER_GEMINI (c255815) by today's checker, as S31, S33 and S53 keep theirs (S34 keeps its own on
        # BEFORE_GEMINI's, a70c447, through quals_pow2rate.frozen()). Red first:
        # scratch/signoff-20261207/redfirst/redfirst18.py and .out (BEFORE_GEMINI's data in its place).
        import quals_index as qi
        self.assertEqual(frozen(qi.AFTER_GEMINI), ({19712: 1, 19744: 1}, (20288, 17)))
        for n,u in atoms():
            if n % 3 and n**M < N**(u+1):
                h = codes[n,u]
                a = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
                a += [(-1)**u*x for x in a[::-1]]
                self.assertEqual(len(a),n)
                self.assertNotEqual(sum(x*comb(i,u) for i,x in enumerate(a))%3,0)
            if n**M < N**u:
                self.assertEqual(n%3,0)
                # The cubic root condition reduces to equality of the three residue sums.
                h = codes[n,u]
                a = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
                a += [(-1)**u*x for x in a[::-1]]
                self.assertEqual([sum(a[r::3]) for r in range(3)],[0]*3)

    def test_signed_leading_coefficient_and_a_real_cancellation(self):
        from pow2rate import chart
        from symcenters import coefficients
        from catalogue_cancellation import check
        check()
        codes = {n:h for n,h,_ in chart('mstar')['examples']}
        def decode(n):
            left = [2*int(v)-1 for v in f'{int(codes[n],16):0{n//2}b}']
            return left + [-x for x in left[::-1]]
        unit, fast = map(decode,(7360,1728))
        for sign in (-1,1):
            for order in ((unit,[sign*x for x in fast]),([sign*x for x in fast],unit)):
                jet=coefficients(order[0]+order[1],16)
                self.assertEqual(jet[:15],[0]*15)
                self.assertNotEqual(jet[15]%3,0)
        # Two unit copies can lift order by one just beyond the theorem's length range.
        doubled=coefficients(unit+[-x for x in unit],17)
        self.assertEqual(doubled[:16],[0]*16)
        self.assertNotEqual(doubled[16],0)
        self.assertLess((7360+1728)**15,7360**16)
        self.assertGreater((2*7360)**15,7360**16)

    def test_cubic_norm_bound_covers_every_atom_and_download(self):
        # Replicata: reconstruct F(z) by summing the actual signs by residue.
        # Expectata: the bound handles both exceptional nonzero divisible-length projections,
        # and a two-order gain below A^(u+2) permits exactly one positive norm.
        # 2026-12-07 (Opus 5.5): the bound and A's two inequalities at the live champion (until then 7360:15).
        from catalogue_cancellation import projection_norms, atoms
        from pow2rate import catalogue, champion
        N, M = champion(catalogue())
        norms = projection_norms()
        self.assertEqual(set(norms),atoms())
        self.assertEqual(norms[7360,15],{3**15})
        self.assertEqual(norms[530544,15],{4*3**15})
        self.assertEqual(norms[531984,15],{4*3**15})
        self.assertEqual(norms[338784,17],{0})
        self.assertTrue(all(max(V)**M * N**(2*u) <= (n*n*3**u)**M
                            for (n,u),V in norms.items()))
        # 2026-12-07 night (Opus 5.5, new, for the sign-off of S32 of scratch/olddata-20261207/NOTES.md): the bound
        # runs on more than 100 codes, the floor that quals_pow2_20288 held its copy of this check to until S32 cut it.
        from catalogue_cancellation import codes
        self.assertGreater(sum(map(len, codes().values())), 100)
        self.assertTrue(9**M < N**4 < 18**M)
        self.assertTrue(9**15 < 7360**4 < 18**15)
        text=(ROOT/'index.html').read_text()
        self.assertIn('id="catalogue-multilift"',text)
        self.assertIn(r'3^{h/2}',text.split('id="catalogue-multilift"')[1].split('</p>')[0])

    def test_the_signed_proof_links_the_checker_and_examples(self):
        page=(ROOT/'index.html').read_text()
        body,=re.findall(r'<div class="proof-body" id="catalogue-cancellation">(.*?)</div>',page,re.S)
        self.assertTrue(body.strip().startswith('<p>“') and body.strip().endswith('”</p>'))
        self.assertIn('href="#pow2-rate"',body)
        self.assertIn('/proofs/catalogue_cancellation.py"',body)
        # 2026-12-07 (Opus 5.5): the entries of the atoms that check() checks directly (until then 2192 and 2224
        # too, which need no direct check at A = 20288^(1/17)).
        from catalogue_cancellation import check
        for n in check():
            self.assertIn(f'href="#entry-{n}"',body)

    def test_the_page_states_the_champion_s_a(self):
        # Replicata: read every formula A=N^{1/M} of #catalogue-cancellation (#catalogue-multilift is inside it), and
        # compute the catalogue's champion (pow2rate.champion: the length prime to 3 with the most order per bit).
        # Expectata: the page states A once, at the champion's N and M, so the theorem and the bound that the quals
        # above check at the champion's A are the ones the page states.
        # Resultata before: those quals take A from the data (since 2026-12-07), so a page still stating an earlier
        # champion's A passed them all (Opus 5.5, 2026-12-07, new, red first on the page with A = 7360^{1/15}).
        import quals_index as qi
        from pow2rate import catalogue, champion
        stated = lambda page: [(int(n), int(m)) for n, m in re.findall(r'A=(\d+)\^\{1/(\d+)\}', ''.join(re.findall(
            r'<div class="proof-body" id="catalogue-cancellation">(.*?)</div>', page, re.S)).replace(' ', ''))]
        self.assertEqual(stated((ROOT/'index.html').read_text()), [champion(catalogue())])
        # Control: the page of BEFORE_GEMINI states the champion of its own data, 7360:15 (frozen()'s).
        self.assertEqual(stated(qi.at_commit(qi.BEFORE_GEMINI, 'index.html')), [frozen()[1]])


    def test_the_facts_hold_at_every_atom_whatever_the_constant(self):
        # Replicata: decode the full signs of every code of the catalogue here, and compute the leading coefficient
        # c_u modulo 3 (by Lucas's theorem C(i,u) mod 3 depends on i mod 27 when u < 27, so 27 class sums give it) and
        # |F(z)|^2 at a primitive cube root z (from the three class sums).
        # Expectata: the four facts that the page's statement with any 1 < B < 2 in place of A rests on. c_u is a unit
        # modulo 3 at every atom of length prime to 3, and divisible by 3 at every atom with 3 | n and n < 2^u.
        # |F(z)|^2 = 3^u at every atom of length prime to 3, and |F(z)| <= n (sqrt 3 / 2)^u at every atom with 3 | n.
        # The checker's below_two() accepts its own two tables (leading(), which sums s_i C(i,u) outright, and
        # projection_norms()), they agree with the ones computed here, and it refuses each of four made-up entries that
        # break one fact each.
        # Resultata before: the checker held the two facts and the bound at the champion's A alone, so the page could
        # state its theorem only there, and for constructions that use none of the fastest atoms it stated less than
        # it had before them (S46 and S47 of scratch/recompute-20261206/NOTES.md). (Fable 5.2, 2026-12-09, new; red
        # first: scratch/general-b-20261209/red.out.)
        from catalogue_cancellation import atoms, below_two, codes, leading, projection_norms
        self.assertLess(sum(n*len(hs) for (n, u), hs in codes().items()), 40_000_000)
        leads, norms = {}, {}
        for (n, u), hs in codes().items():
            self.assertLess(u, 27)
            leads[n, u], norms[n, u] = set(), set()
            for h in hs:
                half = [2*int(b)-1 for b in f'{int(h,16):0{4*len(h)}b}'[:n//2]]
                s = half + [(-1)**u*x for x in half[::-1]]
                self.assertEqual(len(s), n)
                leads[n, u].add(sum(comb(r, u)*sum(s[r::27]) for r in range(27)) % 3)
                D = [sum(s[r::3]) for r in range(3)]
                norms[n, u].add(D[0]**2 + D[1]**2 + D[2]**2 - D[0]*D[1] - D[0]*D[2] - D[1]*D[2])
        self.assertEqual(set(leads), atoms())
        self.assertGreater(len(leads), 100)
        self.assertEqual([a for a in leads if a[0] % 3 and 0 in leads[a]], [])
        self.assertEqual([(n, u) for n, u in leads if n % 3 == 0 and n < 2**u and leads[n, u] != {0}], [])
        self.assertEqual([(n, u) for n, u in norms if n % 3 and norms[n, u] != {3**u}], [])
        self.assertEqual([(n, u) for n, u in norms if n % 3 == 0 and max(norms[n, u])*4**u > n*n*3**u], [])
        # Both kinds of atom, and both sides of 2^u among the lengths divisible by 3, are there to be checked.
        self.assertTrue(any(n % 3 for n, u in leads) and any(n % 3 == 0 and n < 2**u for n, u in leads)
                        and any(n % 3 == 0 and n >= 2**u and max(norms[n, u]) for n, u in leads))
        self.assertEqual((leading(), projection_norms()), (leads, norms))
        below_two(leads, norms)
        # Controls: made-up entries in place of the atoms' own at 2192:12 and 528:10, each breaking one fact (a
        # length prime to 3 with 3 | c_u; one with |F(z)|^2 = 7 * 3^u; a length divisible by 3 and below 2^u with c_u
        # a unit; one with |F(z)| above the bound), and last a made-up pair of entries that breaks none.
        for atom, lead, norm in (((2192, 12), {0}, {3**12}), ((2192, 12), {1}, {7*3**12}),
                                 ((528, 10), {1}, {0}), ((528, 10), {0}, {4*3**11})):
            with self.assertRaises(AssertionError) as refused:
                below_two(leads | {atom: lead}, norms | {atom: norm})
            self.assertEqual(refused.exception.args, (atom,))
        below_two(leads | {(2192, 12): {2}, (528, 10): {0}}, norms | {(2192, 12): {3**12}, (528, 10): {0}})

    def test_a_slower_constant_covers_constructions_without_the_fastest_atoms(self):
        # Replicata: join 7360:15 with three copies of 1728:15, in each of the four places of 7360:15 and with each
        # of the eight choices of the copies' signs (length 12544, assigned order 15); and multiply 7360:15 by the
        # sequence +,- (length 14720, assigned order 16). Take B = 7360^(1/15).
        # Expectata: the page's statement with B in place of A applies (the one atom of length prime to 3 that the
        # joins use, 7360:15, has n >= B^u, as has the sequence +,- of order 1; both lengths are prime to 3 and below
        # B^(u+1)), so c_u is a unit modulo 3 at each, and |F(z)| <= n (sqrt 3 / B)^u. The joins' length is past the
        # champion's cutoff, so the theorem at the champion's A says nothing of them.
        # Resultata before: the page stated the theorem and the bound at the champion's A alone (20288^(1/17) since
        # the sequences of 2026-12-06), which covers assigned order 15 below 11321 where 7360^(1/15) had covered it
        # below 13326. (Fable 5.2, 2026-12-09, new. Not red first: these instances were true before the page stated
        # them. Control: the doubled sequence read as a join of 7360:15 with its negation has assigned order 15 and
        # length past B^16, and its c_15 is 0, so the cutoff matters.)
        from itertools import product
        from catalogue_cancellation import check
        from pow2rate import catalogue, champion, chart
        from symcenters import coefficients
        check()
        N, M = champion(catalogue())
        codes = {n: h for n, h, _ in chart('mstar')['examples']}
        def decode(n, u):
            left = [2*int(v)-1 for v in f'{int(codes[n],16):0{n//2}b}']
            return left + [(-1)**u*x for x in left[::-1]]
        unit, fast = decode(7360, 15), decode(1728, 15)
        def norm(s):
            D = [sum(s[r::3]) for r in range(3)]
            return D[0]**2 + D[1]**2 + D[2]**2 - D[0]*D[1] - D[0]*D[2] - D[1]*D[2]
        n, u = 7360 + 3*1728, 15
        self.assertTrue(n % 3 and 7360**u <= n**15 < 7360**(u+1) and n**M >= N**(u+1))
        seen = 0
        for place, signs in product(range(4), product((-1, 1), repeat=3)):
            parts = [[sign*x for x in fast] for sign in signs]
            parts.insert(place, unit)
            join = sum(parts, [])
            jet = coefficients(join, u)
            self.assertEqual((len(join), jet[:u]), (n, [0]*u))
            self.assertNotEqual(jet[u] % 3, 0)
            self.assertLessEqual(norm(join)*7360**2, n*n*3**u)
            seen += 1
        self.assertEqual(seen, 32)
        n, u = 2*7360, 16
        self.assertTrue(n % 3 and 7360**u <= n**15 < 7360**(u+1) and 2**15 >= 7360)
        doubled = unit + [-x for x in unit]
        jet = coefficients(doubled, u)
        self.assertEqual(jet[:u], [0]*u)
        self.assertGreater(n**15, 7360**u)
        self.assertNotEqual(jet[u] % 3, 0)
        self.assertLessEqual(norm(doubled)**15*7360**(2*u), (n*n*3**u)**15)


if __name__ == '__main__':
    unittest.main()
