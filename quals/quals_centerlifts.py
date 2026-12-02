"""Check the signed center chains without using the search or its Taylor arithmetic."""
from math import comb
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'proofs'))


class CenterLifts(unittest.TestCase):
    def test_every_operation_matches_literal_signs(self):
        from centerlifts import Arithmetic, helper_bits, freeze
        # The masks include zero, repeated 1s, and a width exceeding their sum.
        # Multiplying a polynomial by the wrong shift changes these moments.
        import symcenters
        key='48:6'
        n,s=map(int,key.split(':'))
        source=[n,s,0]
        def explicit_flip(w,offsets):
            raw=symcenters.stretch(w,key)
            pieces=[]
            for t in range(1<<len(offsets)):
                flip=sum(j for i,j in enumerate(offsets) if t&(1<<i))
                pieces.append(bytes(b^(bin(t).count('1')%2)^(i%w==flip) for i,b in enumerate(raw)))
            return b''.join(pieces)
        inputs=[(source,symcenters.code(key)),
                (['scale',3,source],symcenters.stretch(3,key)),
                (['tm',2,1,source],symcenters.inner(['double',['double',key]])),
                (['flip',3,0,2,source],explicit_flip(3,(0,0))),
                (['flip',4,3,3,source],explicit_flip(4,(1,1,0))),
                (['scale',5,['tm',1,0,source]],symcenters.stretch(5,['double',key]))]
        arithmetic=Arithmetic(12)
        for expression,expected in inputs:
            expr=freeze(expression)
            self.assertEqual(helper_bits(expr),expected)
            length_and_moments=arithmetic.helper(expr)
            self.assertEqual(length_and_moments[0],len(expected))
            for j in range(13):
                self.assertEqual(length_and_moments[1][j],sum((1-2*b)*i**j for i,b in enumerate(expected)))
        for expr in (['flip',2,7,3,source],['flip',4,8,3,source],['scale',0,source]):
            with self.assertRaises(AssertionError):
                arithmetic.helper(freeze(expr))

    def test_signed_repeats_and_reflection(self):
        from centerlifts import Arithmetic
        arithmetic=Arithmetic(9)
        base=(3,(1,)+tuple(2**j-1 for j in range(1,10))) # signs +,-,+
        for count in (1,-1,2,-3,9):
            expected=([1,-1,1] if count>0 else [-1,1,-1])*abs(count)
            other=arithmetic.repeat(base,count)
            joined=arithmetic.join(other,base)
            self.assertEqual(joined[0],len(expected)+3)
            for got,raw in ((other,expected),(joined,expected+[1,-1,1]),
                            (arithmetic.reverse(joined),(expected+[1,-1,1])[::-1])):
                self.assertEqual(got[1],tuple(sum(c*i**j for i,c in enumerate(raw)) for j in range(10)))

    def test_all_twelve_centers_reach_their_next_two_orders(self):
        from centerlifts import verify
        lengths=[9964128,16222368,47132256,278515872,1502400096,2430685344,
                 6036229728,29601222816,127458774624,526483509408,
                 1643013901920,12999302369440]
        result=verify()
        self.assertEqual(list(result),list(range(20,32)))
        for (order,(n,c)),want in zip(result.items(),lengths):
            self.assertEqual(n,want)
            self.assertEqual(n%64,32)
            self.assertNotEqual(c,0)
        self.assertEqual(result[31][1]%2,1)

    def test_shorter_centers_keep_exact_order_and_reduce_the_final_cutoffs(self):
        # Replicata: replay both shorter sides against the original centers at 28 and 29.
        # Expectata: their first surviving moments and lengths certify the improved cutoffs.
        # Resultata before: only the longer original pair could be selected.
        from centerlifts import receipts, shorter, verify
        from symthreshold_finite import center_cutoffs
        old=receipts()
        rows=shorter()
        self.assertEqual({m for m in old if old[m]!=rows[m]}, {30,31})
        verified=verify([30,31],rows)
        self.assertEqual([n for n,c in verified.values()],[438222884448,6686199566496])
        self.assertTrue(all(c for n,c in verified.values()))
        upper=center_cutoffs({m:n for m,(n,_) in rows.items()})
        # 2026-12-02 (Opus 5.5): order 29's cutoff read from the same calculation (1072721473761 written until then).
        self.assertEqual(upper[30],438222884448+2*(upper[29]-1)+1)
        self.assertEqual(upper[31],6686199566496+2*(upper[30]-1)+1)

    def test_a_changed_side_sign_and_wrong_length_are_rejected(self):
        from centerlifts import Arithmetic,receipts
        rows=receipts().copy()
        n,side=rows[20]
        count,src=side[0]
        for wrong in ((n,((-count,src),)+side[1:]),(n+64,side)):
            with self.assertRaises(AssertionError):
                Arithmetic(20,{**rows,20:wrong}).center(20)

    def test_command_runs_outside_the_checkout_in_isolated_python(self):
        cmd=[sys.executable,'-B','-I','-S',str(ROOT/'proofs/centerlifts.py'),'20']
        result=subprocess.run(cmd,cwd='/',capture_output=True,text=True,check=True)
        nums=list(map(int,result.stdout.split()))
        self.assertEqual(nums[:2],[20,9964128])
        self.assertNotEqual(nums[2],0)


if __name__=='__main__':
    unittest.main()
