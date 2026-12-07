"""Qualify the comparison between the cube-root norm and the constructive lower bound."""
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from quals_symrays import order
from quals_symtransport_page import math, HUB


class SharpDyadic(unittest.TestCase):
    def test_the_conjecture_links_its_proof_and_both_upper_bounds(self):
        # 2026-12-03: the inline Astra quotation now points directly to the
        # limit proof. Claude's account also identifies both upper bounds.
        # Originally the conjecture and both upper bounds lacked these links.
        page = re.sub(r'<!--.*?-->', '', (ROOT/'index.html').read_text(), flags=re.S)
        section = page.split('id="asymptotics-title">', 1)[1].split('</section>', 1)[0]
        opening = section.split('<details', 1)[0]
        note = opening.partition('Astra adds: “')[2].partition('”')[0]
        self.assertIn('href="#dyadic-sharp"', note)
        quote = section.split('<blockquote class="claude">', 1)[1].split('</blockquote>', 1)[0]
        self.assertIn('href="#dyadic-sharp"', quote)
        self.assertIn('https://doi.org/10.1090/S0025-5718-97-00892-2', quote)
        self.assertIn('href="#norm-bound"', quote)
        self.assertIn('id="norm-bound"', page)

    def test_an_actual_three_free_center_for_each_small_order(self):
        # Build full sign sequences with prescribed odd prefixes at a fixed
        # period and an even filler divisible by three. A false conclusion
        # about divisibility would make the 3-free transfer unavailable.
        from sharpdyadic import center_bound
        from symthreshold import differences, stencil, transport
        from thresholdliminf import prefix_steps
        for r in range(3,7):
            v=3
            g=differences(prefix_steps(v,r))
            st=stencil(r-1) if r<6 else tuple((-1)**i.bit_count() for i in range(32))
            free=3*tuple((-1)**i.bit_count() for i in range(1<<(r-1)))
            w=transport(r,st,g,free)
            self.assertLessEqual(len(w),center_bound(v,r,len(st),len(free)))
            self.assertEqual(len(w)%24,8)
            self.assertEqual(w[::-1],tuple((-1)**r*x for x in w))
            self.assertGreaterEqual(order(w),r)

    def test_base_digits_give_exact_lengths_and_signs(self):
        # Check every residue twice in a small base. Genuine length-six
        # blocks and the constructed centers realize the chosen digits.
        from sharpdyadic import digits, threshold
        from symthreshold import differences, stencil, transport
        from thresholdliminf import prefix_steps
        T,m,v,B,u=8,5,3,6,1
        centers=[]
        for r in (5,4):
            filler=3*tuple((-1)**i.bit_count() for i in range(1<<(r-1)))
            centers.append(transport(r,stencil(r-1),differences(prefix_steps(v,r)),filler))
        lens=list(map(len,centers))
        start=threshold(T,B,lens)
        cases=set()
        for n in range(start,start+2*T*B**2,T):
            ds,count=digits(n,T,B,lens)
            self.assertEqual(sum(x*B**j*lens[j] for j,x in enumerate(ds))+count*T*B**2,n)
            self.assertGreaterEqual(count,1)
            cases.add(tuple(ds))
        self.assertEqual(len(cases),B**2)
        # Exercise each end-to-end step on one actual join, not just the lengths.
        # Choose a short member of the same residue with a reserved exact sequence.
        tm=tuple((-1)**i.bit_count() for i in range(T))
        six=(1,1,1,-1,-1,-1)
        def times(w,a):
            return tuple(i*j for j in a for i in w)
        blocks=[centers[0],times(centers[1],six)]
        marker=times(times(tm,six),six)
        self.assertEqual(order(marker),m)
        n=sum(map(len,blocks))+len(marker)
        ds,copies=digits(n,T,B,lens)
        self.assertEqual((ds,copies),([1,1],1))
        left=sum(blocks,())
        results=[order(left+tuple(sign*x for x in marker)) for sign in (1,-1)]
        self.assertEqual(min(results),m)

    def test_fixed_padded_lengths_are_actual_lengths(self):
        # Finite radix certificates prescribe a length before finding the
        # collision. Right-padding with zeros and prescribing extra whole
        # filler periods must realize that exact length with the same moments.
        from symthreshold import differences, stencil, transport
        from thresholdliminf import prefix_steps
        g=differences(prefix_steps(3,4))
        st=stencil(3)+(0,)*5
        free=3*(1,-1,-1,1,-1,1,1,-1)
        count=3*len(free)
        w=transport(4,st,g,free,count)
        self.assertEqual(len(w),8*(1+len(st)*count))
        self.assertEqual(w,w[::-1])
        self.assertGreaterEqual(order(w),4)

    def test_norm_height_and_upper_bound_really_beat_the_catalogue(self):
        from sharpdyadic import certified_length
        from pow2rate import construction
        from quals_dyadicfirsts import before_gemini
        self.assertLess(1440**2,3**16)
        self.assertLess(1728**2,3**15)
        # A direct finite check of a new excess, using only integers. The
        # exact finite pair and the computed digits are checked separately.
        m=3072
        X=certified_length(m)
        k=(X-1).bit_length()
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The catalogue's
        # uniform bound is its champion's (20288:17 now; until then 7360:15 was written here, which this implies), and
        # excess 542's catalogue first, 3234 until then, is pinned on before_gemini()'s table, today's code on the data
        # of quals_index.BEFORE_GEMINI. Today: that first is later than 2530, and #dyadic-sharp's first paragraph
        # states it with the exponent, the order and the excess.
        N,M=construction().champion
        self.assertLess(2**(M*k),N**m)
        self.assertTrue(2**(k-1)<X<=2**k)
        self.assertEqual((k,m-k),(2530,542))
        self.assertEqual({d:c for d,c,_ in before_gemini()['verify']}[m-k],3234)
        catalogue=dict(tuple(map(int,line.split())) for line in
                       (ROOT/'pagedata/pow2-firsts.txt').read_text().splitlines()[1:])
        self.assertGreater(catalogue[m-k],k)
        first=(ROOT/'index.html').read_text().split('id="dyadic-sharp">')[1].split('</p>')[0]
        numbers=re.findall(r'\d+',first)
        for n in (k,m,m-k,catalogue[m-k]):
            self.assertIn(str(n),numbers)

    def test_finite_firsts_are_reachable_from_the_figure_and_proof(self):
        page=(ROOT/'index.html').read_text()
        figure=page[page.index('<b>Theorem 1.'):page.index('id="gaps-table"')]
        self.assertIn('href="#dyadic-sharp"',figure)
        proof=page.split('id="dyadic-sharp">',1)[1].split('</blockquote>',1)[0]
        for href in ('pagedata/dyadic-firsts.txt',HUB+'proofs/dyadicfirsts.py'):
            self.assertIn(f'href="{href}"',proof)
        rows=[line.split() for line in (ROOT/'pagedata/dyadic-firsts.txt').read_text().splitlines()[1:]]
        gains=[tuple(map(int,row[:4])) for row in rows if int(row[2])<int(row[1])]
        # Nov 30: the six new constructions add requirements. Every previously
        # qualified excess still beats its original catalogue record.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue's firsts, so the improved excesses are 185 through 769 today. The pins
        # below hold on before_gemini()'s table (today's code on the data of quals_index.BEFORE_GEMINI; until then on
        # today's), excess 112's pair (672, 660) among them, which the proof stated then. Today: the improved excesses
        # are one range, every improved row's order is at least its exponent plus its excess, and the proof states
        # both ends' numbers.
        from quals_dyadicfirsts import before_gemini
        then={d:(c,k) for d,c,k in before_gemini()['verify'] if k<c}
        self.assertEqual([d for d in sorted(then) if d>=112],list(range(112,687)))
        for d,k in enumerate((635,639,646,651,659,664),106):
            self.assertLessEqual(then[d][1],k)
        self.assertEqual(then[112],(672,660))
        ds=[r[0] for r in gains]
        self.assertEqual(ds,list(range(ds[0],ds[-1]+1)))
        for passage in (proof,figure):
            self.assertIn(f'{gains[0][0]} through {gains[-1][0]}',passage)
        self.assertIn(str(len(gains)),proof)
        self.assertTrue(all(m>=new+d for d,old,new,m in gains))
        for d,old,new,m in (gains[0],gains[-1]):
            self.assertTrue(all(str(n) in proof for n in (d,old,new)))

    def test_local_window_of_simultaneous_symmetry(self):
        # Replicata: bracket the exact-order interior at k and the cubic
        # ceiling H doublings later. Expectata: each failing exponent needs
        # a different newly attained excess. A one-unit stronger input on
        # either end is demonstrably false for these integer comparisons.
        from sharpdyadic import symmetry_window
        k,H,m,U=32768,4096,41188,46517
        self.assertEqual(symmetry_window(k,H,m,U),2863)
        for bad_m,bad_U in ((m+1,U),(m,U-1)):
            with self.assertRaises(AssertionError):
                symmetry_window(k,H,bad_m,bad_U)
        page=(ROOT/'index.html').read_text()
        claim=page.split('id="symmetry-windows">')[1].split('</div>')[0]
        self.assertTrue(all(str(v) in claim for v in (m,U,2863)))

    def test_new_table_reflections_are_counted_at_the_table_order(self):
        # Replicata: compare the reflection passage with the finite table.
        # Expectata: the ten first improved exponents agree, and counts of
        # record and intermediate exponents can be reproduced from the page.
        # Resultata before: the page stopped after the first six.
        rows=[line.split() for line in (ROOT/'pagedata/dyadic-firsts.txt').read_text().splitlines()[1:]]
        claim=(ROOT/'index.html').read_text().split('id="finite-reflections">')[1].split('</p>')[0]
        numbers=list(map(int,re.findall(r'\b\d+\b',claim)))
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The improvements
        # begin at excess 185 today, and no improved exponent has a reflected witness at the table order, so the passage
        # names where they begin, not ten of their exponents. The ten upper exponents of excesses 106 through 115, which
        # it stated until then, are pinned on before_gemini()'s table (today's code on the data of
        # quals_index.BEFORE_GEMINI).
        from quals_dyadicfirsts import before_gemini
        then={d:k for d,c,k in before_gemini()['verify']}
        self.assertEqual([then[d] for d in range(106,116)],[632,635,640,645,647,651,660,664,673,677])
        self.assertIn(min(int(row[2]) for row in rows if int(row[2])<int(row[1])),numbers)
        self.assertIn(len({int(row[2]) for row in rows}),numbers)
        self.assertIn('--reflections',claim)

    def test_cubic_norm_witness_and_double_lift_have_their_checkers(self):
        # Replicata: find the numerical example in the physical-sign proof and
        # the finite two-coefficient exclusions in the cancellation proof.
        # Expectata: the finite bounds and the two different checkers are
        # reachable from the corresponding calculation. Resultata: absent.
        page=(ROOT/'index.html').read_text()
        checked=page.split('id="prescribed-norm">')[1].split('</div>')[0]
        self.assertTrue(all(str(n) in checked for n in (2532,3072,1535)))
        self.assertIn(HUB+'proofs/normsigns.py',checked)
        nested=page.split('id="nested-lift">')[1].split('</div>')[0]
        self.assertIn('id="double-lift"',nested)
        self.assertIn(HUB+'proofs/nestedjets.py',nested)

    def test_boolean_degree_correlation_bound(self):
        # Replicata: enumerate all Boolean sign rules on three digits and
        # evaluate each associated polynomial at a primitive cube root exactly.
        # Expectata: degree d limits its cubic norm, even after adding a
        # constant to any rule. The known 3078th-exponent construction
        # already exceeds the degree-two limit. Resultata before: only a
        # finite quadratic calculation at exponent sixteen was presented.
        from sharpdyadic import degree_allows_norm
        for truth in range(256):
            signs=[1-2*(truth>>i&1) for i in range(8)]
            anf=[truth>>i&1 for i in range(8)]
            for bit in (1,2,4):
                for i in range(8):
                    if i&bit:
                        anf[i]^=anf[i^bit]
            d=max((i.bit_count() for i,z in enumerate(anf) if z),default=0)
            a,b,c=(sum(signs[j::3]) for j in range(3))
            norm=(a-c)**2-(a-c)*(b-c)+(b-c)**2
            self.assertTrue(degree_allows_norm(3,max(d,1),norm))
        self.assertFalse(degree_allows_norm(3078,2,3**3764))
        self.assertTrue(degree_allows_norm(3078,3,3**3764))
        page=(ROOT/'index.html').read_text()
        body=page.split('id="gold-degree">')[1].split('</div>')[0]
        self.assertIn('theoryofcomputing.org/articles/v004a007',body)
        self.assertIn('href="#first16"',body)

    def test_finite_refinements_connect_their_physical_certificates(self):
        # Replicata: follow the finite firsts proof, the residue construction,
        # and the 752 entry. Expectata: each stronger statement has its own
        # reproducible example. Resultata: the first draft ended before them.
        page=(ROOT/'index.html').read_text()
        def passage(anchor):
            return page.partition(f'id="{anchor}">')[2].partition('</p>')[0]
        self.assertIn(HUB+'proofs/symseam.py',passage('split-seam'))
        self.assertIn('409608',passage('split-seam').replace(',',''))
        self.assertIn(HUB+'quals/quals_normsigns.py',passage('prescribed-jets'))
        self.assertIn('2192',passage('subclass-unit'))
        self.assertIn('736',passage('subclass-unit'))
        self.assertIn(HUB+'proofs/proof752.py',passage('leading-752'))
        self.assertIn('href="#leading-752"',page)
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The count before the
        # odd-width constructions, 2631, is pinned on before_gemini()'s table (today's code on the data of
        # quals_index.BEFORE_GEMINI; until then on today's page). Today the passage states the checker's count without
        # them, which is now also its count with them.
        from quals_dyadicfirsts import before_gemini
        from dyadicfirsts import seeds, closed_rows, reflected_records
        self.assertEqual(before_gemini()['reflected']['regular'][2],2631)
        regular=[s for s in seeds() if not s[3].startswith(('split-odd','split-entropy'))]
        records,active=reflected_records(closed_rows(regular),regular)
        self.assertIn(str(max(records)-len(records)+len(active)),
                      re.findall(r'\d+',passage('finite-reflections').replace(',','')))

    def test_rate_and_firsts_are_stated_with_their_scope(self):
        page=(ROOT/'index.html').read_text()
        body,=[b for b in re.findall(r'<details class="ai">.*?</details>',page,re.S) if 'id="dyadic-sharp"' in b]
        for claim in (r'2/\log_23',r'O(\logk)',r'O(\logd)'):
            self.assertIn(claim,math(body))
        for href in ('#pow2-rate','#threshold-oscillation','#symthreshold',HUB+'proofs/sharpdyadic.py'):
            self.assertIn(f'href="{href}"',body)
        self.assertIn('— Astra',body)

if __name__=='__main__':
    unittest.main()
