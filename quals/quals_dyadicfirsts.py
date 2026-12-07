"""Verify the finite unrestricted dyadic excess bounds, independently of the catalogue optimum."""
from functools import cache
from math import comb, prod
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'proofs'))



def frozen_changes():
    """The rows that the first four odd-width seeds and then the cubic seeds change, as test_odd_width_centers... computes
    them, by today's code on the data of quals_index.BEFORE_BATCH: numbers that never move."""
    import json, subprocess
    sys.path.insert(0, str(ROOT/'quals'))
    import quals_index as qi
    code = ('import json,sys; sys.path.insert(0,"proofs"); from dyadicfirsts import seeds, closed_rows; '
            'first_four=[(622,726),(627,732),(633,739),(651,762)]; cubic=[(598,698),(603,704),(611,713),(616,719)]; '
            'regular=[s for s in seeds() if not s[3].startswith(("split-odd","split-entropy"))]; previous=closed_rows(regular); '
            'first=closed_rows(regular+[s for s in seeds() if s[3]=="split-odd" and s[:2] in first_four]); '
            'current=closed_rows(regular+[s for s in seeds() if s[3]=="split-odd" and s[:2] in cubic+first_four]); '
            'ch=lambda a,b: [(d,old[2],k) for old,(d,c,k,*_) in zip(a,b) if k!=old[2]]; '
            'print(json.dumps([ch(previous,first),ch(first,current)]))')
    with qi.frozen_tree(qi.BEFORE_BATCH) as root:
        return json.loads(subprocess.run([sys.executable,'-B','-c',code],cwd=root,capture_output=True,text=True,check=True).stdout)

FROZEN = '''
import json, sys
sys.path.insert(0, 'proofs')
import symfirsts
# That day's certificates are checked by that day's symfirsts.py, whose tails (six blocks of order 15) today's checker
# does not read: take the exponents its proofs/symfirsts.json records.
recorded = frozenset(k for row in json.load(open('proofs/symfirsts.json')) for k in row[0])
symfirsts.certified = lambda: recorded
from dyadicfirsts import closed_rows, seeds, reflected_records, reflected_excess, verify, first_possible
S = seeds()
nonsplit = [s for s in S if not s[3].startswith('split')]
regular = [s for s in S if not s[3].startswith(('split-odd', 'split-entropy'))]
first_odd = {(622, 726), (627, 732), (633, 739), (651, 762)}
first = regular + [s for s in S if s[3] == 'split-odd' and s[:2] in first_odd]
pre_entropy = [s for s in S if 'entropy' not in s[3]]
original = {(590, 689), (596, 696), (600, 701), (610, 712)}
baseline = [s for s in S if 'entropy' not in s[3] or s[:2] in original]
fillers = {(598, 699), (607, 709)}
tables = {'nonsplit': closed_rows(nonsplit), 'regular': closed_rows(regular), 'first': closed_rows(first),
          'pre_entropy': closed_rows(pre_entropy), 'baseline': closed_rows(baseline),
          'fillers': closed_rows([s for s in S if s[:2] not in fillers]), 'all': closed_rows()}
def reflected(rows, direct=None):
    records, active = reflected_records(rows, direct)
    return [len(records), len(active), max(records)-len(records)+len(active), [[k, records[k]] for k in sorted(active)]]
best = reflected_excess(tables['regular'])
out = {'rows': {name: [list(r) for r in rows] for name, rows in tables.items()},
       'reflected': {'earlier': reflected(tables['nonsplit'], nonsplit),
                     'ordinary': reflected(tables['regular'], [s for s in regular if s[3] != 'split-mirror']),
                     'regular': reflected(tables['regular'], regular),
                     'first': reflected(tables['first'], first),
                     'before': reflected(tables['pre_entropy'], [s for s in pre_entropy if s[3] != 'split-odd-mirror']),
                     'pre_entropy': reflected(tables['pre_entropy'], pre_entropy),
                     'baseline': reflected(tables['baseline'], baseline),
                     'all': reflected(tables['all'])},
       'split_best': {k: k+best[k] for k in (634, 638, 641, 646, 648, 652, 661, 665, 674, 678)},
       'brackets': [[d, first_possible(d), k] for d, c, k, *_ in verify()],
       'verify': [[d, c, k] for d, c, k, *_ in verify()]}
print(json.dumps(out))
'''


@cache
def before_gemini():
    """The tables that the pinned quals compare with, by today's dyadicfirsts.py on the data of quals_index.BEFORE_GEMINI
    (FROZEN, run in qi.frozen_tree; Opus 5.5, 2026-12-07): numbers that never move. That day's symfirsts certificates
    are taken as its proofs/symfirsts.json records them, since today's checker does not read their six-block tails."""
    import json, subprocess
    sys.path.insert(0, str(ROOT/'quals'))
    import quals_index as qi
    with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
        run = subprocess.run([sys.executable,'-B','-c',FROZEN],cwd=root,capture_output=True,text=True)
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout)


def no_later(test, today, then):
    """Today's table reaches each excess of the earlier table at the same exponent or earlier."""
    test.assertTrue(all(a[0]==b[0] and a[2]<=b[2] for a,b in zip(today,then)))
    test.assertGreaterEqual(len(today),len(then))


class DyadicFirsts(unittest.TestCase):
    def test_product_radix_has_the_sum_of_its_factors_exact_orders(self):
        # Replicata: verify the 1920 radix, then alter its order or the 960 factor's signs.
        # Expectata: 2:1 times 960:15 has exact order 16. Either alteration fails.
        # Resultata: the checker looked for a separate half-code at 1920 and raised ValueError.
        from collections import defaultdict
        from unittest.mock import patch
        from catalogue_cancellation import codes
        from dyadicfirsts import check_witness
        # Isolate the product certificate even if another exact order or code is found at 1920.
        chart={'cols':[], 'past':[[2,1,1,['example'],None], [960,15,15,['example'],None],
                                  [1920,16,18,['product',2,960],None]]}
        halves=defaultdict(set,{(960,15):codes()[960,15]})
        check_witness.cache_clear()
        self.addCleanup(check_witness.cache_clear)
        with patch('dyadicfirsts.chart',return_value=chart), patch('dyadicfirsts.codes',return_value=halves):
            for n,u in ((2,1),(960,15),(1920,16)):
                check_witness(n,u)
            for u in (15,17):
                with self.assertRaises(AssertionError):
                    check_witness(1920,u)
                self.assertNotIn((1920,u),halves)
            check_witness.cache_clear()
            with patch.dict(halves,{(960,15):{'0' * 120}}), self.assertRaises(AssertionError):
                check_witness(1920,16)

    def test_both_prefix_layouts_expose_the_actual_signed_coefficients(self):
        from dyadicfirsts import grouped_steps, prefix_coefficients, tile_coefficients
        from symthreshold import differences
        for v,r in ((5,14),(6,25),(7,43)):
            for i,(groups,tail) in enumerate(grouped_steps(v,r)):
                steps=[s for a,n in groups for _ in range(n) for s in (a,a,2*a)]
                expected=tuple(differences(steps+list(tail)))
                self.assertEqual(tuple(prefix_coefficients(groups,tail)),expected)
                self.assertEqual(tuple(tile_coefficients(v,r,(i,))),expected)
        self.assertEqual(tuple(tile_coefficients(6,25,(1,1,2)))[::-1],
                         tuple(-z for z in tile_coefficients(6,25,(1,1,2))))

    def test_split_seams_and_the_displaced_mirrors_each_replay(self):
        from dyadicfirsts import split_cases, split_recipe, seeds, check_seed
        for k,m in ((637,744),(640,748),(645,754)):
            key=f'{k}-{m}'
            stages,tail=split_cases()[key]
            v=stages[0][2]
            self.assertIn((k,m,v,'split',key),seeds())
            digits,left=split_recipe(key,k,m,v)
            self.assertEqual(tail,left)
            total,scale=0,1
            for b,n in digits:
                self.assertGreaterEqual(n,0)
                total+=scale*n
                scale*=b
            self.assertEqual(total+scale*left,1<<k)
            factors,tail,last=check_seed(k,m,v,'split',key)
            self.assertEqual(sum(j for n,j in factors)+last,m)
            self.assertEqual(tail%(1<<last),0)
        for k,m,v in ((638,745,18),(641,749,19),(646,755,17)):
            self.assertIn((k,m,v,'mirror',str(m-k)),seeds())
            factors,tail,last=check_seed(k,m,v,'mirror',str(m-k))
            self.assertEqual(sum(j for n,j in factors)+last,m-1)
        with self.assertRaises(AssertionError):
            split_recipe('637-744',636,744,18)

    def test_split_recipes_improve_the_full_earlier_product_closure(self):
        from dyadicfirsts import closed_rows, seeds
        earlier=[s for s in seeds() if not s[3].startswith('split')]
        self.assertEqual(len(earlier),312)
        old=closed_rows(earlier)
        new=closed_rows([s for s in seeds() if not s[3].startswith(('split-odd','split-entropy'))])
        expected={107,108,109,110,112,113,114,115,116,117,118,119,121,125,127,129,131}
        self.assertTrue(all(0<=a[2]-b[2]<=1 for a,b in zip(old,new)))
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
        # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
        # they are exactly those pinned here until then), and today's rows may only be earlier.
        then=before_gemini()['rows']
        self.assertEqual({d for (d,c,k,*_),row in zip(then['nonsplit'],then['regular']) if k>row[2]},expected)
        self.assertTrue(all(0<=a[2]-b[2]<=1 for a,b in zip(then['nonsplit'],then['regular'])))
        no_later(self,new,then['regular'])
        from dyadicfirsts import reflected_excess
        best=reflected_excess(new)
        pairs={634:740,638:745,641:749,646:755,648:758,652:763,661:773,665:778,674:788,678:793}
        self.assertEqual({int(k):m for k,m in before_gemini()['split_best'].items()},pairs)
        self.assertTrue(all(k+best[k]>=m for k,m in pairs.items()))

    def test_new_reflected_seams_have_one_center_and_an_exact_side_marker(self):
        from dyadicfirsts import check_seed, seeds, split_cases, split_recipe
        for k,m in ((637,744),(645,754),(660,772),(664,777),
                    (677,792),(682,798),(688,805),(696,815)):
            key=f'r{k}-{m}'
            stages,tail=split_cases()[key]
            b,u,v,parts=stages[0]
            self.assertEqual((len(parts),parts[0][2]),(1,1))
            self.assertIn((k,m,v,'split-mirror',key),seeds())
            digits,left=split_recipe(key,k,m,v,True)
            center=digits[0][1]
            side,scale=0,b//2
            for radix,n in digits[1:]:
                side+=scale*n
                scale*=radix
            self.assertEqual(center+2*(side+scale*tail),1<<k)
            factors,end,last=check_seed(k,m,v,'split-mirror',key)
            self.assertEqual(factors[0][0],b//2)
            self.assertEqual(sum(j for n,j in factors)+last,m-1)
            self.assertEqual((end,left),(tail,tail))

    def test_odd_width_centers_and_their_cubically_zero_extensions(self):
        from dyadicfirsts import seeds, check_seed, split_cases, closed_rows
        found=[]
        for k,m,v,kind,key in seeds():
            if kind!='split-odd':
                continue
            stages,tail=split_cases()[key]
            odd=[spec for _,_,_,parts in stages for _,_,_,spec in parts
                 if spec and len(spec[2])==2]
            self.assertTrue(odd)
            self.assertTrue(all(layout[0]%2 and layout[0]>1 for P,src,layout,pad,A in odd))
            factors,last,order=check_seed(k,m,v,kind,key)
            self.assertEqual((last,sum(j for _,j in factors)+order),(tail,m))
            found.append((k,m))
        first_four=[(622,726),(627,732),(633,739),(651,762)]
        cubic=[(598,698),(603,704),(611,713),(616,719)]
        self.assertEqual(found,sorted(cubic+first_four+[(601,702),(621,725),(626,731)]))
        regular=[s for s in seeds() if not s[3].startswith(('split-odd','split-entropy'))]
        previous=closed_rows(regular)
        first=closed_rows(regular+[s for s in seeds() if s[3]=='split-odd' and s[:2] in first_four])
        for k,m in cubic:
            stages,_=split_cases()[f'{k}-{m}']
            self.assertTrue(any(spec and len(spec[2])==2 and spec[2][0]%3==0
                                for _,_,_,parts in stages for _,_,_,spec in parts))
        current=closed_rows(regular+[s for s in seeds() if s[3]=='split-odd' and s[:2] in cubic+first_four])
        # 2026-12-02 (Opus 5.5; dreeves: "yes, best of both worlds is always great"): the improvements are measured
        # against tables that count the catalogue firsts, which only move earlier, so on today's data each family's
        # improvements are some of those it made on the data of the morning of 2026-12-01 (quals_index.BEFORE_BATCH),
        # where today's code must give exactly the lists below.  Until then they were pinned on the live data, and
        # excess 103's catalogue first moved from 2^617 to 2^615 that day, before the cubic seed's 2^616.
        changes=lambda a,b: [(d,old[2],k) for old,(d,c,k,*_) in zip(a,b) if k!=old[2]]
        then=frozen_changes()
        self.assertEqual(then,[[[104,623,622],[105,628,627],[106,634,633],[111,652,651]],
                               [[100,599,598],[101,604,603],[102,612,611],[103,617,616]]])
        self.assertTrue(set(changes(previous,first))<=set(map(tuple,then[0])))
        self.assertTrue(set(changes(first,current))<=set(map(tuple,then[1])))

    def test_shorter_odd_receipts_retain_the_original_exponent(self):
        from dyadicfirsts import seeds, check_seed, closed_rows
        for d,k in ((104,621),(105,626)):
            same=[s for s in seeds() if s[3]=='split-odd' and s[1]-s[0]==d]
            self.assertEqual([s[:2] for s in same],[(k,k+d),(k+1,k+1+d)])
            for row in same:
                factors,end,last=check_seed(*row)
                self.assertEqual(sum(j for b,j in factors)+last,row[1])
                self.assertEqual(end%(1<<last),0)
            previous=closed_rows([s for s in seeds() if 'entropy' not in s[3]])
            # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
            # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
            # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
            # they are exactly those pinned here until then), and today's rows may only be earlier.
            self.assertEqual(before_gemini()['rows']['pre_entropy'][d-1][2],k)
            no_later(self,previous,before_gemini()['rows']['pre_entropy'])

    def test_prime_five_prefix_shortens_the_first_for_excess_101(self):
        from dyadicfirsts import seeds, split_cases, tile_coefficients, check_seed, closed_rows
        g=tile_coefficients(5,15,(3,-5))
        self.assertEqual(len(g),96)
        self.assertTrue(all(v%2 for v in g))
        self.assertEqual(tuple(g[::-1]),tuple(-z for z in g))
        self.assertEqual([sum(g[i::3]) for i in range(3)],[0]*3)
        self.assertTrue(all(sum(s*comb(i,j) for i,s in enumerate(g))==0 for j in range(15)))
        self.assertNotEqual(sum(s*comb(i,15) for i,s in enumerate(g)),0)
        choices=[s for s in seeds() if s[1]-s[0]==101 and s[3]=='split-odd']
        self.assertEqual([row[:2] for row in choices],[(601,702),(603,704)])
        k,m,v,kind,key=choices[0]
        stages,tail=split_cases()[key]
        self.assertEqual(sum(1 for _,_,_,parts in stages for _,_,_,spec in parts
                             if spec and spec[2]==[3,-5]),51)
        factors,left,last=check_seed(*choices[0])
        self.assertEqual((tail,sum(j for b,j in factors)+last),(left,m))
        current=closed_rows([s for s in seeds() if 'entropy' not in s[3]])
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
        # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
        # they are exactly those pinned here until then), and today's rows may only be earlier.
        then=before_gemini()['rows']['pre_entropy']
        self.assertEqual(then[100][2],601)
        self.assertEqual(then[102][2:],[614,717,0,'product','2,101'])
        no_later(self,current,then)

    def test_reflected_odd_width_joins_keep_their_exact_side_and_center(self):
        from dyadicfirsts import check_seed, seeds, split_cases, split_recipe
        rows=[s for s in seeds() if s[3]=='split-odd-mirror']
        self.assertEqual({s[:2] for s in rows},
                         {(611,713),(616,719),(626,731),(633,739),(640,748),
                          (647,757),(651,762),(673,787),(691,809)})
        for k,m,v,kind,key in rows:
            data,tail=split_cases()[key]
            stages,left=split_recipe(key,k,m,v,True)
            self.assertEqual((left,len(data[0][3]),data[0][3][0][2]),(tail,1,1))
            total,scale=0,1
            for b,n in stages:
                total+=scale*n
                scale*=b
            self.assertEqual(total+scale*tail,1<<k)
            factors,last,u=check_seed(k,m,v,kind,key)
            self.assertEqual(sum(j for _,j in factors)+u,m-1)

    def test_shorter_stencils_use_their_recorded_integer_certificate(self):
        from dyadicfirsts import check_seed, seeds, split_cases, chebyshev_length, allowed_stencil
        from stencilcount import fits, levels_for
        rows=[s for s in seeds() if 'entropy' in s[3]]
        original={(590,689),(596,696),(600,701),(610,712)}
        self.assertEqual({s[:2] for s in rows},original|{(595,695),(599,700),(608,710),
                                                        (598,699),(607,709)})
        below=[]
        for k,m,v,kind,key in rows:
            stages,tail=split_cases()[key]
            r=m
            for b,u,stage_v,parts in stages:
                for atoms,offset,count,spec in parts:
                    h=r-sum(j for n,j in atoms)
                    if spec and spec[0]<chebyshev_length(h):
                        below.append((h,spec[0]))
                r-=u
            factors,left,last=check_seed(k,m,v,kind,key)
            self.assertEqual((left,sum(j for n,j in factors)+last),
                             (tail,m-kind.endswith('mirror')))
        self.assertTrue(below)
        h,P=below[0]
        self.assertTrue(fits(h,P,levels_for(h)))
        self.assertTrue(allowed_stencil(h,P,True))
        self.assertFalse(allowed_stencil(h,P,False))
        from dyadicfirsts import closed_rows
        current=closed_rows([s for s in seeds() if 'entropy' not in s[3] or s[:2] in original])
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
        # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
        # they are exactly those pinned here until then), and today's rows may only be earlier.
        then=before_gemini()['rows']['baseline']
        self.assertEqual([s[2] for s in then[98:103]],[590,596,600,609,613])
        self.assertEqual(then[101][5:],['product','2,100'])
        self.assertEqual(then[102][5:],['product','2,101'])
        no_later(self,current,then)

    def test_mixed_strides_preserve_the_previous_entropy_receipts(self):
        from dyadicfirsts import seeds, split_cases, check_seed, closed_rows
        new=[]
        for row in seeds():
            k,m,v,kind,key=row
            if 'entropy' not in kind:
                continue
            stages,tail=split_cases()[key]
            variable=[spec[2] for _,_,_,parts in stages for _,_,_,spec in parts
                      if spec and isinstance(spec[2][0],list)]
            if variable:
                new.append((k,m))
                factors,left,end=check_seed(*row)
                self.assertEqual((left,sum(j for _,j in factors)+end),(tail,m))
        self.assertEqual(new,[(595,695),(598,699),(599,700),(607,709),(608,710)])
        fillers={(598,699),(607,709)}
        current=closed_rows([s for s in seeds() if s[:2] not in fillers])
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
        # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
        # they are exactly those pinned here until then), and today's rows may only be earlier.
        then=before_gemini()['rows']['fillers']
        self.assertEqual([s[2] for s in then[98:107]],[590,595,599,608,612,621,625,632,636])
        self.assertEqual([s[6] for s in then[104:107]],['2,103','6,100','6,101'])
        no_later(self,current,then)

    def test_products_of_literal_fillers_reach_the_required_order(self):
        from dyadicfirsts import filler_length, seeds, check_seed, closed_rows
        self.assertEqual(filler_length(32,((960,1),(1440,1))),960*1440)
        with self.assertRaises(AssertionError):
            filler_length(33,((960,1),(1440,1)))
        with self.assertRaises(AssertionError):
            filler_length(15,((960,0),(1440,1)))
        for k,m in ((598,699),(607,709)):
            row,=[s for s in seeds() if s[:2]==(k,m)]
            factors,tail,last=check_seed(*row)
            self.assertEqual(sum(u for _,u in factors)+last,m)
        current=closed_rows()
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The sequences of
        # 2026-12-05 and 06 moved the catalogue firsts of these excesses before the constructions, so the table rows
        # below are pinned on before_gemini()'s tables (today's code on the data of quals_index.BEFORE_GEMINI, where
        # they are exactly those pinned here until then), and today's rows may only be earlier.
        then=before_gemini()['rows']['all']
        self.assertEqual([s[2] for s in then[98:107]],[590,595,598,607,611,620,624,632,635])
        self.assertEqual([s[6] for s in then[102:107]],['2,101','2,102','2,103','5,101','6,101'])
        no_later(self,current,then)

    def test_scaled_prefix_has_the_checked_height_and_order(self):
        # Replicata: multiply each displayed factor directly in Z[x] at small orders.
        # Expectata: the fast coefficient recurrence and the actual largest
        # prefix coefficient agree, including triples at two distinct scales.
        from dyadicfirsts import prefix_height, grouped_steps
        from symthreshold import differences
        controls=set()
        for v in (5,6,7):
            for r in range(v+1,min(41,3*(1<<v)//4+1)):
                for triples,tail in grouped_steps(v,r):
                    steps=[z for d,k in triples for _ in range(k) for z in (d,d,2*d)]+list(tail)
                    g=differences(steps)
                    self.assertEqual((len(steps),len(g)),(r,1<<v))
                    self.assertTrue(all(x%2 for x in g))
                    self.assertEqual(prefix_height(triples,tail),max(map(abs,g)))
                    controls.add(len(triples))
        self.assertTrue(any(d>=2 for d in controls))

    def test_stencil_bound_counts_actual_binomial_moment_vectors(self):
        from dyadicfirsts import stencil_length
        for r in range(4,70):
            k=stencil_length(r)
            self.assertGreater(2**k,prod(1+comb(k,j) for j in range(1,r)))

    def test_first_advanced_bound_and_a_failed_control(self):
        # Directly add every protected center and every copy of the terminal sequence.
        from dyadicfirsts import choices, recipe
        k,m,v,radices=712,831,11,(1440,240,960)
        lengths,digits,tail=recipe(k,m,v,'exact',radices)
        self.assertGreaterEqual(tail,1)
        self.assertEqual([d for _,d in digits[:3]],[32,43,13])
        scale=1
        total=0
        for n,(b,d) in zip(lengths,digits):
            total+=scale*d*n
            scale*=b
        self.assertEqual(total+scale*tail*(1<<v),1<<k)
        self.assertGreaterEqual(sum(choices()[b] for b,_ in digits)+v,m)
        with self.assertRaises(AssertionError):
            recipe(k-1,m,v,'exact',radices)
        # At 712 the gain beats the residue obstruction. The rate alone excludes
        # the preceding exponent; at 725 the stronger gain beats the rate too.
        self.assertLess(2**(15*(k-1)),7360**m)
        self.assertLess(7360**m,2**(15*k))
        self.assertLess(2**(15*725),7360**847)

    def test_mixed_length_heads_reconstruct_the_first_gain(self):
        # Decode the two actual finite sequences used at the low digit; their
        # product lengths have odd parts 127 and 1 modulo 1440.
        from dyadicfirsts import head_recipe, length
        stages,tail=head_recipe(112,670,782,15)
        self.assertEqual(stages[0][0],1440)
        n0=2032*length(11,770,'exact')+8*length(12,779,'exact')
        self.assertEqual(stages[0][1],n0)
        self.assertEqual((stages[0][1]>>15)%1440,(1<<(670-15))%1440)
        self.assertEqual((1<<(670-15))%1440,128)
        total,scale=0,1
        for b,n in stages:
            total+=scale*n
            scale*=b
        self.assertEqual(total+scale*(tail<<15),1<<670)

    def test_every_reported_bound_is_a_length_identity(self):
        from dyadicfirsts import verify
        # 2026-12-02: dreeves approved labelling the exact catalogue first and the unrestricted upper bound.
        header = (ROOT/'pagedata/dyadic-firsts.txt').read_text().splitlines()[0]
        self.assertEqual(header.split(), ['excess', 'catalogue_k_exact', 'unrestricted_k_upper_bound',
                                          'order', 'v', 'prefix', 'radices'])
        rows=verify()
        catalogue=[tuple(map(int,s.split())) for s in (ROOT/'pagedata/pow2-firsts.txt').read_text().splitlines()[1:]]
        self.assertEqual([(d,c) for d,c,*_ in rows],catalogue)
        improved=[(d,c,k) for d,c,k,*_ in rows if k<c]
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The pins below hold
        # on before_gemini()'s table (until then on today's); today the improved excesses are one unbroken range, and
        # the page's paragraph that links the table states their count and both ends.
        then=[(d,c,k) for d,c,k in before_gemini()['verify'] if k<c]
        self.assertTrue(set(range(112,687)) <= {d for d,c,k in then})
        self.assertLessEqual(dict((d,k) for d,c,k in then)[119],712)
        self.assertLessEqual(then[-1][2],3078)
        no_later(self,rows,before_gemini()['verify'])
        ds=[d for d,c,k in improved]
        self.assertEqual(ds,list(range(ds[0],ds[-1]+1)))
        import re
        page=(ROOT/'index.html').read_text()
        body,=[b for b in re.findall(r'<details class="ai">.*?</details>',page,re.S) if 'id="dyadic-sharp"' in b]
        para,=[x for x in re.findall(r'<p>(.*?)</p>',body,re.S) if 'href="pagedata/dyadic-firsts.txt"' in x]
        numbers=re.findall(r'\d+',re.sub(r'<[^>]*>','',para))
        for n in (len(improved),ds[0],ds[-1]):
            self.assertIn(str(n),numbers)

    def test_first_possible_against_the_actual_three_class_slots(self):
        from dyadicfirsts import first_possible
        # At each first, the cubic lattice fits the actual three capacities;
        # at each earlier exponent one of the required slots is too small.
        for d in (*range(1,32),112,113,542,686):
            k=first_possible(d)
            self.assertEqual((k+d)%2,1)
            for j in range(1,k+1):
                n,m=1<<j,j+d
                sizes=[(n+2-i)//3 for i in range(3)]
                odd=min(x for x in sizes if x%2)
                even,=[x for x in sizes if x%2==0]
                q=3**((m-1)//2)
                fits=odd>=q and (m%2 or even>=2*q)
                self.assertEqual(bool(fits),j==k)

    def test_command_line_reports_lower_and_upper_for_every_excess(self):
        import subprocess
        cmd=[sys.executable,'-B','-I','-S',str(ROOT/'proofs/dyadicfirsts.py'),'--brackets']
        lines=subprocess.check_output(cmd,text=True).splitlines()
        # 2026-12-02: the approved upper-bound label also applies to the command-line report.
        self.assertEqual(lines[0].split(),['excess','first_possible_k','unrestricted_k_upper_bound'])
        rows=[tuple(map(int,s.split())) for s in lines[1:]]
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. One row for each
        # excess of the catalogue's table (686 until then), the last row the table's; the pins of 2026-12-02 hold on
        # before_gemini()'s rows.
        table=[tuple(map(int,s.split()[:3])) for s in (ROOT/'pagedata/dyadic-firsts.txt').read_text().splitlines()[1:]]
        self.assertEqual([r[0] for r in rows],list(range(1,len(table)+1)))
        self.assertTrue(all(lo<=hi for _,lo,hi in rows))
        from dyadicfirsts import first_possible
        self.assertEqual(rows[-1],(table[-1][0],first_possible(table[-1][0]),table[-1][2]))
        # The older direct head at 670 remains checked after the stronger
        # product of the length-2^13 and length-2^648 sequences superseded it.
        from dyadicfirsts import closed_rows, seeds
        self.assertIn((670,782,15,'heads','112'),seeds())
        self.assertEqual(before_gemini()['rows']['nonsplit'][111][2],661)
        self.assertEqual(before_gemini()['brackets'][111],[112,433,660])
        self.assertEqual(before_gemini()['brackets'][-1],[686,2625,3078])
        self.assertTrue(all(r[2]<=b[2] for r,b in zip(rows,before_gemini()['brackets'])))

    def test_six_variable_valuation_recipes_total_their_dyadic_lengths(self):
        from dyadicfirsts import closed_rows, seeds, tile_recipe
        expected={106:634,107:638,108:641,109:646,110:648,111:652}
        # The first six reflected recipes remain individually certified even
        # where a shorter unrestricted sequence now moves the table's first.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The rows that the six
        # recipes give are pinned on before_gemini()'s table (until then on today's, where the catalogue now reaches
        # these excesses first); each recipe's v is its seed's.
        data=before_gemini()['rows']['nonsplit']
        for d,k in expected.items():
            _,cat,stored,m,v,kind,code=data[d-1]
            self.assertLess(k,int(cat))
            self.assertEqual((int(stored),int(m),kind,int(code)),(k,k+d,'mirror',d))
            seed,=[s for s in seeds() if s[:2]==(k,k+d) and s[3]=='mirror']
            self.assertEqual((seed[2],seed[4]),(v,str(d)))
            stages,tail=tile_recipe(d,k,k+d,seed[2],True)
            total,scale=0,1
            for b,n,_ in stages:
                total+=scale*n
                scale*=b
            self.assertEqual(total+scale*tail,1<<k)
            self.assertGreater(len({w for _,_,w in stages}),1)

    def test_spread_prefix_and_shorter_ternary_cutoff(self):
        from dyadicfirsts import tile_height, chebyshev_length, stencil_length
        # Multiply the defining differences and the positive parity factors
        # directly, checking every coefficient and all the required moments.
        from symthreshold import differences
        for v,r,layout in ((6,25,(1,1,2)),(7,36,(2,1,2)),(7,43,(1,1,3))):
            t,c,n=layout
            h,a=divmod(r,3)
            ds=[1]*(2*(h-c*n)+a)+[2]*(h-c*n)
            for i in range(t,t+n):
                ds+=([1<<i,1<<i,2<<i])*c
            f=differences(ds)
            rem=(1<<v)-len(f)
            self.assertGreaterEqual(rem,0)
            for i in range(rem.bit_length()):
                if rem>>i&1:
                    s=1<<i
                    f=tuple(x+y for x,y in zip((*f,*(0,)*s),(*(0,)*s,*f)))
            self.assertTrue(all(z%2 for z in f))
            self.assertEqual(len(f),1<<v)
            self.assertEqual(tile_height(v,r,layout),max(map(abs,f)))
            self.assertTrue(all(sum(z*comb(i,j) for i,z in enumerate(f))==0 for j in range(r)))
        for r in (30,200,500,760):
            P=chebyshev_length(r)
            self.assertLess(P,stencil_length(r))
            from math import factorial
            # Integer point counts for every rounded Chebyshev coordinate.
            sizes=[P+1]+[1+(4*P**(j+1))//(4**j*factorial(j)) for j in range(1,r-1)]
            self.assertLess(prod(sizes),1<<P)

    def test_the_six_new_records_have_an_exact_reflected_orientation(self):
        from dyadicfirsts import head_cases, tile_recipe, terminal_orders, check_witness
        # Every strict improvement retains the old endpoint by scaled products
        # with exact Thue–Morse, which also preserve the required reflection.
        older=(635,639,646,651,659,664)
        for d,k in enumerate((634,638,641,646,648,652),106):
            m=k+d
            rows=head_cases()[str(d)]
            stages,tail=tile_recipe(d,k,m,rows[0][2],True)
            b,u,v,parts=rows[0]
            self.assertEqual((len(parts),parts[0][1]),(1,1))
            radices=[(b//2,u-1)]+[(b,u) for b,u,v,parts in rows[1:]]
            factors,last=terminal_orders(radices,tail,m-1)
            self.assertEqual([n for n,j in factors],[n for n,j in radices])
            for n,j in factors:
                check_witness(n,j)
            self.assertEqual(sum(j for n,j in factors)+last,m-1)
            self.assertEqual(tail%(1<<last),0)
            delta=older[d-106]-k
            self.assertGreater(delta,0)
            self.assertEqual((1<<k)*(1<<delta),1<<older[d-106])
            self.assertEqual(m+delta,older[d-106]+d)
            child_length,scale=0,1
            for radix,n,_ in stages[1:]:
                child_length+=scale*n
                scale*=radix
            side_length=(b//2)*(child_length+scale*tail)
            self.assertEqual(2*side_length+stages[0][1],1<<k)

    def test_the_older_direct_recipes_also_have_exact_order(self):
        from dyadicfirsts import check_seed, terminal_orders
        # A repeated Thue–Morse tail chooses its exact order. A recorded
        # 1440:15 sequence at the same length can also reduce a 1440:16 factor.
        # Both changes leave the product length and radix digits unchanged.
        factors,last=terminal_orders([(1440,16),(960,15)],8,30)
        self.assertEqual((factors,last),([(1440,15),(960,15)],0))
        self.assertEqual(terminal_orders([(1440,16)],24,18),([(1440,16)],2))
        with self.assertRaises(AssertionError):
            terminal_orders([(240,10)],8,9)
        for case in ((670,782,15,'heads','112'),(712,831,11,'exact','1440,240,960')):
            factors,left,last=check_seed(*case)
            self.assertEqual(sum(j for n,j in factors)+last,case[1])
            self.assertEqual(left%(1<<last),0)

    def test_four_further_reflections_use_the_actual_dyadic_atom(self):
        from dyadicfirsts import closed_rows, seeds
        from symcenters import coefficients
        from catalogue_cancellation import codes
        # Decode the 8192:15 atom independently. Its signed reversal and its
        # nonzero leading moment survive products with each reflected mirror.
        halfcode=min(codes()[8192,15])
        half=[2*int(b)-1 for b in f'{int(halfcode,16):0{4*len(halfcode)}b}'[:4096]]
        w=half+[-s for s in reversed(half)]
        jet=coefficients(w,15)
        self.assertEqual(w[::-1],[-s for s in w])
        self.assertEqual(jet[:15],[0]*15)
        self.assertNotEqual(jet[15],0)
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The four products
        # with 8192:15 are pinned on before_gemini()'s table (until then on today's), and today's rows may only be
        # earlier.
        rows=before_gemini()['rows']['nonsplit']
        no_later(self,closed_rows([s for s in seeds() if not s[3].startswith('split')]),rows)
        for d,k in ((112,661),(113,665),(114,674),(115,678)):
            row=rows[d-1]
            self.assertEqual(row[2:],[k,k+d,0,'product',f'2,{d-2}'])
            self.assertEqual(row[2],13+rows[d-3][2])
            self.assertEqual(row[3],15+rows[d-3][3])

    def test_reflected_orders_cover_the_intervals_between_firsts(self):
        from dyadicfirsts import closed_rows, reflected_records
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. Every count below,
        # for each family of seeds, is pinned on before_gemini()'s tables, where today's code gives exactly the numbers
        # pinned here until then on today's data; today's counts are those that #finite-reflections states.
        R=before_gemini()['reflected']
        def check(name,counts,since,expected,pairs=False):
            self.assertEqual(R[name][:3],list(counts))
            got=[(k,m) for k,m in R[name][3] if k>=since]
            self.assertEqual(got if pairs else [k for k,m in got],expected)
        check('earlier',(557,107,2628),634,[(634,740),(638,745),(641,749),(646,755),(648,758),
                                            (652,763),(661,773),(665,778),(674,788),(678,793)],True)
        check('ordinary',(557,99,2620),634,[(634,740),(652,763)],True)
        check('regular',(557,110,2631),634,[(634,740),(637,744),(645,754),(652,763),(660,772),(664,777),
                                            (673,787),(677,792),(682,798),(688,805),(696,815),(709,830),(770,901)],True)
        # Before the four cubically zero extensions, four more catalogue
        # witnesses still attained the record. Those sign sequences survive.
        check('first',(557,106,2627),620,[637,645,660,664,673,677,682,688,696,709,770])
        check('before',(557,102,2623),598,[637,645,660,664,673,677,682,688,696,709,770])
        check('pre_entropy',(557,109,2630),598,
              [611,626,633,637,640,645,647,651,660,664,673,677,682,688,691,696,709,770])
        check('baseline',(557,107,2628),590,
              [626,633,637,640,645,647,651,660,664,673,677,682,688,691,696,709,770])
        check('all',(557,104,2625),590,[640,645,647,651,660,664,673,677,682,688,691,696,709,770])
        rows=closed_rows()
        records,active=reflected_records(rows)
        import re
        para,=re.findall(r'<p id="finite-reflections">(.*?)</p>',(ROOT/'index.html').read_text(),re.S)
        numbers=re.findall(r'\d+',re.sub(r'<[^>]*>','',para))
        start=min(k for d,c,k,*_ in rows if k<c)
        self.assertTrue(all(k<start for k in active))
        for n in (len(records),len(active),max(records)-len(records),max(records)-len(records)+len(active),
                  max(records),start):
            self.assertIn(str(n),numbers)
        # Every non-record exponent extends an earlier exact sequence by one
        # order. A repeated exponent takes the largest reported excess.
        table={0:0}
        for d,c,k,m,v,kind,bs in rows:
            table[k]=max(table.get(k,0),m-k)
        order=0
        for k in range(1,max(records)+1):
            next_order=k+max(v for j,v in table.items() if j<=k)
            if k not in records:
                self.assertEqual(next_order,order+1)
            order=next_order

    def test_all_products_and_domination_are_closed(self):
        # Independently solve unbounded knapsack by exponent budget. The index
        # is cost in this qual and required excess in the implementation.
        from dyadicfirsts import seeds
        rows=[s.split() for s in (ROOT/'pagedata/dyadic-firsts.txt').read_text().splitlines()[1:]]
        sources=[(int(r[1]),int(r[0])) for r in rows]
        sources.extend((k,m-k) for k,m,*_ in seeds())
        cap=max(int(r[2]) for r in rows)
        gain=[0]*(cap+1)
        for cost,d in sources:
            for k in range(cost,cap+1):
                gain[k]=max(gain[k],gain[k-cost]+d)
        for d,c,k,m,v,kind,bs in rows:
            d,k,m=map(int,(d,k,m))
            self.assertGreaterEqual(gain[k],d)
            self.assertLess(gain[k-1],d)
            if kind=='product':
                a,b=map(int,bs.split(','))
                self.assertEqual(a+b,d)
                self.assertEqual(k,int(rows[a-1][2])+int(rows[b-1][2]))
                self.assertEqual(m,int(rows[a-1][3])+int(rows[b-1][3]))
        self.assertGreater(sum(row[5]=='product' for row in rows),200)

    def test_both_orientations_with_a_transported_center_and_a_product_side(self):
        from symthreshold import transport, stencil
        from valuationlength import prefix
        from symfirsts import wraps
        # A root center of odd order need only vanish through degree two.
        # Form an actual side from an order-one factor and a sign-selectable
        # order-one marker, then directly evaluate both reflected orientations.
        g,_=prefix(2,3,(3,))
        center=transport(3,stencil(2),g,(1,-1,-1,1))
        for side in ((1,-1,-1,1),(-1,1,1,-1)):
            a,b,_=wraps(side,center,3)
            self.assertTrue(all(w[::-1]==tuple(-s for s in w) for w in (a,b)))
            jets=[[sum(s*comb(i,j) for i,s in enumerate(w)) for j in range(4)] for w in (a,b)]
            self.assertEqual([jet[:3] for jet in jets],[[0,0,0],[0,0,0]])
            self.assertNotEqual(jets[0][3],jets[1][3])


if __name__=='__main__':
    unittest.main()
