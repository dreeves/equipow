"""Independent controls on the unrestricted candidate for dyadic excess three."""
from itertools import product
import json
from math import comb
from pathlib import Path
import re
import subprocess
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))
from quals_symrays import order
from pow2rate import chart
import quals_index as qi


class FirstSixteen(unittest.TestCase):
    def test_whole_and_local_residue_budgets(self):
        from first16 import profiles,block_losses
        self.assertEqual(set(profiles(65536,19)),{(0,19683,-19683),(0,-19683,19683)})
        seen=set()
        for w in product((-1,1),repeat=8):
            if order(w)>=3:seen.add(tuple(sum(w[r::3]) for r in range(3)))
        self.assertTrue(seen and seen<=set(profiles(8,3)))
        losses,allowance=block_losses()
        self.assertEqual((losses,allowance),([3274,3274,1088,3274,3274,1088,3274,3274],4324))
        allowed=[tuple(i for i,z in enumerate(mask) if z) for mask in product((0,1),repeat=8)
                 if sum(x*z for x,z in zip(losses,mask))<=allowance]
        self.assertEqual([a for a in allowed if len(a)>=2],[(2,5)])
        full,anti=2*comb(21846,10923)*comb(21845,1081)**2,2**10924*comb(21845,1081)
        self.assertEqual((full.bit_length()-1,anti.bit_length()-1),(34243,17126))

    def test_unrestricted_half_profiles(self):
        from first16 import half_profiles
        pair=((729,9477,-10206),(-9477,-729,10206))
        for h in (13,14):
            self.assertEqual(half_profiles(h),[pair])
        self.assertFalse(half_profiles(15))
        self.assertGreater(len(half_profiles(12)),1)

    def test_singleton_period_still_has_a_false_positive(self):
        from first16 import singleton_witness
        from symthreshold import prefix
        from itertools import accumulate
        w=singleton_witness()
        self.assertEqual(len(w),65536)
        self.assertEqual(set(w),{-1,1})
        self.assertEqual(w,tuple(-s for s in reversed(w)))
        self.assertEqual([sum(w[r::3]) for r in range(3)],[0,19683,-19683])
        self.assertEqual((sum(w),sum(i*s for i,s in enumerate(w))),(0,-32768*9840))

        def divides(d,h):
            for j in range(h):
                if sum(d):
                    return False
                a=list(accumulate(-x for x in d))
                if j<h-1:
                    q,r=divmod(sum(a),len(a))
                    if r:
                        return False
                    d=[x-q for x in a]
            return True

        M=98304
        d=list(w)+[0]*(M-len(w))
        # Each coordinate fixes its only available sign. Nevertheless even
        # the parity-correct coset of a genuine order-19 integer polynomial passes.
        g=prefix(18)*(32768//32)
        base=g+tuple(-x for x in g)+(0,)*(M-len(w))
        self.assertTrue(all((a-b)%2==0 for a,b in zip(d,base)))
        self.assertTrue(divides([(a-b)//2 for a,b in zip(d,base)],19))
        self.assertTrue(divides(d,19))
        self.assertFalse(divides(d,20))

    def test_actual_sequences_and_first_exponent(self):
        from first16 import sequences
        data=chart('pow2')['cols']
        self.assertEqual(data[15][:2],[18,19])
        self.assertTrue(all(upper<=k+2 for k,(_,upper,*_) in enumerate(data[:15],1)))
        for n,m in ((32,5),(1024,11),(8192,15)):
            from first16 import profiles
            full=sequences((n,m))
            for w in full:
                self.assertEqual(order(w),m)
                self.assertIn(tuple(sum(w[r::3]) for r in range(3)),profiles(n,m))
        # Enumerate all sequences at n=16 and all antisymmetric ones at n=32.
        # Counts concern order at least m under one orientation of the pins.
        for n,m,wanted in ((16,3,4),(32,5,1)):
            D=max(v for v in profiles(n,m) if all(v[r]==-v[(n-1-r)%3] for r in range(3)))
            count=0
            for h in product((-1,1),repeat=n//2):
                w=h+tuple(-a for a in reversed(h))
                if tuple(sum(w[r::3]) for r in range(3))==D:
                    count+=order(w)>=m
            self.assertEqual(count,wanted)

    def test_bipartitions_of_nonconsecutive_binary_digits(self):
        from binaryfirst import digit_caps
        from itertools import combinations
        self.assertEqual(digit_caps(16),[18,18,18,17,17,17,17,18])
        for s in range(1,5):
            ordinary=sorted(len(range(r,1<<s,3)) for r in range(3))
            for bits in combinations(range(8),s):
                places=[sum(b*(1<<j) for j,b in zip(bits,a)) for a in product((0,1),repeat=s)]
                self.assertEqual(sorted(sum(i%3==r for i in places) for r in range(3)),ordinary)
        # A factor on the low bit and a noncontiguous factor on bits 1,3
        # really do multiply without collisions; the two signs on every
        # unused bit can be taken equal to tile the entire four-bit cube.
        A=[1,-1]
        B={0:1,2:-1,8:-1,10:1}
        signs=[sum(A[i]*z for i in range(2) for e,z in B.items() for u in (0,4)
                  if i+e+u==j) for j in range(16)]
        self.assertEqual(set(signs),{-1,1})
        self.assertEqual(order(signs),3)

    def test_nine_bit_quadratic_correlations(self):
        from binaryfirst import quadratic_limits,attainer
        self.assertEqual(quadratic_limits(),(153,19584,3))
        self.assertEqual(attainer(),(0,153,-153))
        # Exhaust every polynomial of degree at most two in four variables.
        # Verify directly that the squared-Walsh proof always produces
        # a flat spectrum on an affine subspace of the stated size.
        bits=list(product((0,1),repeat=4))
        from itertools import combinations
        terms=[(i,) for i in range(4)]+list(combinations(range(4),2))
        vals=[sum((all(x[i] for i in t)<<j) for j,t in enumerate(terms)) for x in bits]
        characters=[[(-1)**sum(a*b for a,b in zip(x,y)) for x in bits] for y in bits]
        for poly in range(1<<len(terms)):
            f=[(-1)**bin(poly&v).count('1') for v in vals]
            coeff=[sum(a*b for a,b in zip(f,row)) for row in characters]
            support=[i for i,c in enumerate(coeff) if c]
            mag={abs(c) for c in coeff if c}
            self.assertEqual(len(mag),1)
            self.assertEqual(len(support)*mag.pop()**2,16**2)
            self.assertTrue(all((x^y^support[0]) in support for x in support for y in support))
        # The phase comparison also applies to signed place weights ζ and ζ².
        for signs in product((1,-1),repeat=4):
            d=[0,0,0]
            for x in bits:
                j=sum(sign*a for sign,a in zip(signs,x))
                d[j%3]+=(-1)**comb(sum(a if sign==1 else 1-a for sign,a in zip(signs,x)),2)
            self.assertEqual(sum(d[i]**2-d[i]*d[(i+1)%3] for i in range(3)),97)

    def test_directional_nine_bit_bounds_and_49_slices(self):
        from binaryfirst import directional_limits
        self.assertEqual(directional_limits(),(306,265,35642,49))
        # Check all cube signs on the nine-bit position weights up to
        # permutation. Complementing the negatively weighted free digits
        # leaves at most one deficient residue among the other seven.
        for neg in range(1,9):
            outer=[1]*(neg-1)+[-1]*(8-neg)
            starts=[(sum(a*b for a,b in zip(x,outer))-neg)%3
                    for x in product((0,1),repeat=7)]
            self.assertEqual([starts.count(r) for r in range(3)],[42,43,43])
        # Sharply attain each of the three directional bounds with actual
        # quadratic signs (the optimal orientation may change per slice).
        from itertools import combinations
        for a in range(3):
            contrasts=[]
            for extra in (0,1):
                d=[0]*3
                for x in product((0,1),repeat=9):
                    w=sum(x)
                    d[(a+w)%3]+=(-1)**(sum(x[i]*x[j] for i,j in combinations(range(9),2))+extra*w)
                contrasts.append(abs(d[1]-d[2]))
            self.assertEqual(max(contrasts),(306,265,265)[a])

    def test_quadratic_distance_and_affine_parity_maxima(self):
        from binaryfirst import parity_weight,quadratic_distance
        self.assertEqual(quadratic_distance(),(27550,5908))
        spans={frozenset([0])}
        for x in range(1,16):
            spans.update({s|frozenset(y^x for y in s) for s in spans})
        best={}
        for s in spans:
            for offset in range(16):
                weights=[bin(i^offset).count('1') for i in s]
                parity={x%2 for x in weights}
                if len(parity)==1:
                    key=(len(s).bit_length()-1,parity.pop())
                    best[key]=max(best.get(key,0),sum(3**(j//2) for j in weights))
        self.assertEqual(best,{(r,p):parity_weight(4,r,p) for r in range(4) for p in (0,1)})
        # An explicit quadratic achieves the full 16-bit contrast bound.
        d=[0,0,0]
        for i in range(65536):
            w=bin((i^0xaaaa)>>1).count('1')
            d[i%3]+=(-1)**((i&1)+comb(w,2)+w)
        self.assertEqual(d,[0,-13775,13775])

    def test_catalogue_product_exclusions_and_controls(self):
        from first16 import exact_paths,lossless,check,maximum,jets,sequences,LEFT_OUT
        from symcenters import coefficients
        # Four signs can be built as (+,-,-,+). Its two signed length-two
        # blocks with equal contrast are a positive control for exact_paths.
        graph={((0,),(2,),(1,3)),((0,),(2,),(3,2)),((2,),(4,),(-1,-3))}
        self.assertEqual(len(exact_paths(graph,4)),2)
        self.assertFalse(exact_paths(graph-{((0,),(2,),(1,3))},4))
        # A length-2 primitive (+,-) contributes 1 and 1 to maximum
        # contrast at the two starts, with its independently chosen signs.
        self.assertEqual(lossless(4,{2:[1,2,1]})[0],2)
        # 2026-12-01 (Opus 5.5; dreeves, of the pins that each batch moves: "if
        # there's a best-of-all-worlds way to make these less wolf-crying, that
        # would be good"): on today's data the conclusion alone, the bound
        # attained and nothing left after degree 13. The counts on the way, which
        # each new sequence moves (47 eligible lengths and 3956 arcs that day, 34
        # and 2601 before it; 36 and 76, 32 and 76), are pinned on the data of the
        # morning before the batch, run by today's code.
        # 2026-12-07 (Opus 5.5; dreeves: "yes to that and fixing all the problems"): SPEC CHANGE. The search leaves
        # out first16.LEFT_OUT, the four sequences of 2026-12-06 that each raise the reflected search's maximum above
        # 19683, and carries the Taylor conditions through degree 18, all that order 19 needs. Until then it took every
        # sequence and stopped at degree 13; with 7040:15 or 21440:17, joins of the required contrast now survive
        # degrees 12 and 13 (33 edges), and none survives 15. The frozen run, today's code on the data of BEFORE_BATCH,
        # is that day's search (nothing left out, through degree 13), its counts pinned as they were. New beside it:
        # the page's reasons for leaving the four out, its list of them, and the composed jets against the expanded
        # sequences.
        for d,mirror in ((12,False),(11,True)):
            top,_,(*_,left)=check(d,mirror)
            self.assertEqual((top*(1+mirror),left),(39366,0))
        for a in LEFT_OUT:
            self.assertGreater(maximum(11,True,LEFT_OUT-{a})[0],19683)
        para,=[p for p in re.findall(r'<p>(.*?)</p>',(ROOT/'index.html').read_text(),re.S) if 'proofs/first16.py' in p]
        self.assertEqual({tuple(map(int,x)) for x in re.findall(r'\\\((\d+):(\d+)\\\)',para)},set(LEFT_OUT))
        # 2026-12-07 evening (Opus 5.5; dreeves: "if there's a way to revamp these quals so this doesn't keep happening,
        # without weakening them, that would be great"): SPEC CHANGE (S53 of scratch/olddata-20261207/NOTES.md). The
        # full-length search's highest contrast with nothing left out is a number that the paragraph states, as a
        # number in any notation, and exceeds the required 39366 (the paragraph's reason that joins of contrast 39366
        # are then not those of maximum contrast); it is 40824 on the data of AFTER_GEMINI (the frozen run below).
        # Until then 40824 was asserted on today's data, so a new sequence that raised it turned this red even with the
        # paragraph brought up to date.
        top=maximum(12,False,frozenset())[0]
        self.assertGreater(top,39366)
        self.assertIn(str(top),re.findall(r'\d+',re.sub(r'<[^>]*>',' ',para)))
        for seq in (((32,5),(1024,11)),((1024,11),(32,5)),((2,1),(32,5),(2,1))):
            expanded=set()
            for blocks in product(*(sequences(a) for a in seq)):
                w=(1,)
                for block in blocks:
                    w=tuple(z*b for b in block for z in w)
                expanded.add((tuple(coefficients(w,18)),tuple(sum(w[r::3]) for r in range(3))))
            self.assertEqual(jets(seq,18),expanded)
        with qi.frozen_tree(qi.BEFORE_BATCH) as root:
            run=subprocess.run([sys.executable,'-B','-I','-S','-c','import json,sys; sys.path.insert(0,"proofs"); '
                                'from first16 import check; '
                                'print(json.dumps([check(12,False,frozenset(),13),check(11,True,frozenset(),13)]))'],
                               cwd=root,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(run.stdout),[[39366,34,[2601,0]],[19683,32,[76,0]]])
        with qi.frozen_tree(qi.AFTER_GEMINI) as root:
            run=subprocess.run([sys.executable,'-B','-I','-S','-c','import sys; sys.path.insert(0,"proofs"); '
                                'from first16 import maximum; print(maximum(12,False,frozenset())[0])'],
                               cwd=root,capture_output=True,text=True,check=True)
        self.assertEqual(int(run.stdout),40824)
        # 2026-12-07 evening (Opus 5.5, new beside S30, for its sign-off): on the data of BEFORE_GEMINI, by today's code,
        # the search as it stood before the sequences of 2026-12-06 (nothing left out, through degree 13) reaches the
        # required contrast in both halves and leaves nothing, the claim #first16 made then.
        with qi.frozen_tree(qi.BEFORE_GEMINI) as root:
            run=subprocess.run([sys.executable,'-B','-I','-S','-c','import json,sys; sys.path.insert(0,"proofs"); '
                                'from first16 import check; '
                                'print(json.dumps([check(12,False,frozenset(),13),check(11,True,frozenset(),13)]))'],
                               cwd=root,capture_output=True,text=True,check=True)
        (top,_,(_,left)),(half,_,(_,rest))=json.loads(run.stdout)
        self.assertEqual((top,left,2*half,rest),(39366,0,39366,0))

    def test_records_and_global_scope_are_visible(self):
        page=(ROOT/'index.html').read_text()
        section,=re.findall(r'<section class="pow2".*?</section>',page,re.S)
        body,=[b for b in re.findall(r'<details class="ai">.*?</details>',section,re.S)
               if 'id="first16"' in b]
        for value in ('39366','4324','3274','1088','19683','9477','98304','9841','5908','35642','19584','153','proofs/binaryfirst.py','#fixed-moduli','#pow2-figure','proofs/first16.py','— Astra'):
            self.assertIn(value,body)


if __name__=='__main__':
    unittest.main()
