"""Prime-power bounds at 6560, 6592 and their doubles.

Replicata: construct the prescribed polynomial for both signs of the offset,
check every residue class directly, and expand the two lower-bound sequences.
Expectata: exactly one nonzero signed class contribution modulo p^a, the
strict degree inequality is essential, and both lower bounds are attained.
Resultata before: neither length had a checked upper bound on the page.
"""
from math import prod
from pathlib import Path
import re
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / 'proofs' / 'primepower.py'


def q_bounds_run_in_isolation():
    subprocess.run([sys.executable, '-B', '-I', '-S', PROOF], check=True)
    # 2026-11-30: the same checker also certifies both doubles.
    assert runpy.run_path(str(PROOF))['bounds']() == {(6560, 14), (6592, 14), (13120, 15), (13184, 15)}


def q_each_sign_and_offset_isolates_a_class():
    polynomial = runpy.run_path(str(PROOF))['polynomial']
    for p, a, d in ((3, 4, 1), (3, 8, 1), (5, 4, 1), (7, 4, 1), (7, 4, 3)):
        for offset in (-d, d):
            target, roots = polynomial(p, a, offset)
            P = lambda x: prod(x-r for r in roots)
            n, scale = p**a + offset, p**(a-1)
            assert len(roots) < 1 + (p-1)*(a-1)
            for r in range(p):
                values = [P(i) % p**a for i in range(r, n, p)]
                if len(values) != scale:
                    assert not any(values)
                assert (sum(values) % p**a != 0) == (r == target)


def q_boundary_does_not_exclude_thue_morse():
    # 3²−1 = 8 really has order 3. Here the degree equals the assumed order.
    a = [(-1)**i.bit_count() for i in range(8)]
    assert all(sum(x*i**j for i,x in enumerate(a)) == 0 for j in range(3))
    assert sum(x*i**3 for i,x in enumerate(a)) != 0
    try:
        runpy.run_path(str(PROOF))['polynomial'](3, 2, -1)
    except AssertionError:
        return
    raise AssertionError('3^2-1')


def q_both_products_have_exact_order_14():
    page = (ROOT / 'index.html').read_text()
    for n, old_order, block in ((3280, 13, (1,-1)), (1648, 12, (1,-1,-1,1))):
        [h] = re.findall(fr'<code id="{n}:{old_order}">([0-9A-F]+)</code>', page)
        a = [2*int(x)-1 for x in f'{int(h,16):0{n//2}b}']
        a += [(-1)**old_order*x for x in reversed(a)]
        signs = [t*x for x in a for t in block]
        assert len(signs) == n*len(block)
        assert next(j for j in range(15) if sum(x*i**j for i,x in enumerate(signs))) == 14


def q_both_doubles_have_the_forced_mod_3_shape():
    # Enumerate directly with the cyclic relation: order 2a gives three
    # congruent coordinates mod 3^a, with class-size parities and zero sum.
    for a in (4, 5, 6, 7, 8):
        scale = 3**(a-1)
        for n in ([2*3**a-2, 13184] if a == 8 else [2*3**a-2]):
            sizes = [len(range(r, n, 3)) for r in range(3)]
            cls = sizes.index(next(size for size in sizes if size % 2 == 0))
            profiles = set()
            for d in range(-sizes[0], sizes[0]+1, 2):
                for e in range(d - (d+sizes[1])//(3*scale)*(3*scale), sizes[1]+1, 3*scale):
                    f = -d-e
                    if (e-sizes[1]) % 2 == 0 and abs(f) <= sizes[2] and (d-f) % (3*scale) == 0:
                        profiles.add((d,e,f))
            assert len(profiles) == 2 and {v[cls] for v in profiles} == {-2*scale, 2*scale}


def q_even_order_family_annihilates_both_free_classes():
    factors = runpy.run_path(str(PROOF))['double_roots']
    for a in range(4, 9):
        q = 3**a
        roots = factors(a)
        assert len(roots) < 2*a
        weight = lambda i: prod(i-r for r in roots) % q
        n = 2*q-2
        assert all(weight(i) == 0 for i in range(n) if i % 3)
        assert sum(weight(i) for i in range(0, n, 3)) % q != 0


def q_both_offsets_have_the_prime_five_certificate():
    # Replicata: compute the cyclic coefficients by repeated convolution,
    # enumerate every bounded signed profile, then evaluate the moment at
    # every index of the two off-chart lengths 4(5^6 ± 1).
    # Expectata: both possible profiles saturate the unique even-sized class,
    # and the degree-20 polynomial has nonzero signed sum modulo 5^6.
    # Resultata before: the root construction covered only p=3, negative offset.
    from itertools import product
    from math import gcd
    roots = runpy.run_path(str(PROOF))['saturated_roots']
    p, a = 5, 6
    q, m = p**a, a*(p-1)
    cc = [1, 0, 0, 0, 0]
    for _ in range(m):
        cc = [cc[(r-1) % p] - cc[r] for r in range(p)]
    assert gcd(*cc) == q//p and len({x % q for x in cc}) == 1
    for sign, r0 in ((-1, 0), (1, p-1)):
        n = (p-1)*(q+sign)
        sizes = [len(range(r, n, p)) for r in range(p)]
        choices = [range(-h, h+1, 2) for h in sizes]
        profiles = [v for k in range(0, q, q//p)
                    for v in product(*[[x for x in ds if x % q == k] for ds in choices])
                    if sum(v) == 0]
        assert len(profiles) == 2 and {v[r0] for v in profiles} == {-sizes[r0], sizes[r0]}
        factors = roots(p, a, r0)
        assert len(factors) == 20 < m
        weight = lambda i: prod(i-r for r in factors) % q
        assert all(weight(i) == 0 for i in range(n) if i % p != r0)
        assert sum(weight(i) for i in range(r0, n, p)) % q == 3125


def q_mod_9_subclasses_require_nineteen_minority_signs():
    n = 13184
    least = []
    for r in (2, 5, 8):
        size = len(range(r, n, 9))
        least.append(next(k for k in range(size+1) if (size-2*k) % 9 == 0))
    assert least == [8, 8, 3] and sum(least) > 10


def q_leading_unit_checks_each_physical_class_and_the_strict_edge():
    # The class-isolating weight must vanish at the original order h.
    from math import comb
    f=runpy.run_path(str(PROOF))
    for p,a,offset in ((3,4,-1),(5,4,-1),(7,4,-1),(3,8,-1),(5,4,1),(7,4,3)):
        n=p**a+offset
        h=(a-1)*(p-1)
        target,roots=f['polynomial'](p,a,offset)
        weight=lambda i: prod(i-z for z in roots)
        sums=[sum(weight(i) for i in range(r,n,p))%p**a for r in range(p)]
        assert f['leading_unit'](p,a,offset)==(n,h,sums[target])
        assert sums[target] and all(not v for r,v in enumerate(sums) if r!=target)
        for r in range(p):
            if len(range(r,n,p))!=p**(a-1):
                assert all(weight(i)%p**a==0 for i in range(r,n,p))
    # The original order-(h+1) bound at this edge permits a degree-h
    # weight. It cannot establish the stronger leading-coefficient claim.
    _,roots=f['polynomial'](3,3,-1)
    assert len(roots)==4
    try:
        f['leading_unit'](3,3,-1)
    except AssertionError:
        pass
    else:
        raise AssertionError('degree equal to the original order')
    thue=[(-1)**i.bit_count() for i in range(8)]
    assert sum(x*comb(i,2) for i,x in enumerate(thue))==0


def q_leading_units_match_three_genuine_sequences():
    from math import comb
    from quals_index import column_signs,mstar_data
    d=mstar_data()
    page=(ROOT/'index.html').read_text()
    [code]=re.findall(r'<code id="3280:13">([0-9A-F]+)</code>',page)
    half=[2*int(x)-1 for x in f'{int(code,16):01640b}']
    base=half+[-x for x in reversed(half)]
    double=[v for x in base for v in (x,-x)]
    for n,h,p,w in [(80,6,3,column_signs(d,80)),(624,12,5,column_signs(d,624)),(6560,14,3,double)]:
        assert len(w)==n
        assert all(sum(x*comb(i,j) for i,x in enumerate(w))==0 for j in range(h))
        assert sum(x*comb(i,h) for i,x in enumerate(w))%p


def q_subclasses_force_units_at_736_and_2192_and_at_other_primes():
    from itertools import product
    from math import comb
    proof=runpy.run_path(str(PROOF))
    for p,a,j,d in ((3,6,2,7),(3,7,2,5),(3,14,3,17),(5,7,2,7),(5,7,2,19),
                     (7,9,2,33)):
        h=(a-1)*(p-1)
        n=p**a+d
        r,E,minimum=proof['subclass_unit'](p,a,j,d)
        sizes=[len(range(i,n,p**j)) for i in range(r,p**j,p)]
        assert 2*(sum(sizes)//2)+1==sum(sizes)==p**(a-1)+E
        # Direct least numbers of exceptions for all subbins, independent of the proof formula.
        assert minimum==sum(next(e for e in range(p) if (s-2*e)%p==0) for s in sizes)>E//2
        assert all(x%p**(a-1)==0 for x in proof['cyclic'](h+1,p))
        assert all(comb(p**j,k)%p==0 for k in range(1,p**j))
    # Below the first usable ninth-class order, the actual length-32 order-five
    # Thue–Morse polynomial can be viewed at order four; c4 is zero.
    w=[(-1)**i.bit_count() for i in range(32)]
    assert all(sum(v*comb(i,k) for i,v in enumerate(w))==0 for k in range(5))
    try:
        proof['subclass_unit'](3,3,2,5)
    except AssertionError:
        pass
    else:
        raise AssertionError('coarse residue at insufficient order')
    from quals_index import mstar_data,column_signs
    data=mstar_data()
    for n,h in ((736,10),(2192,12)):
        signs=column_signs(data,n)
        assert len(signs)==n and all(sum(x*comb(i,k) for i,x in enumerate(signs))==0 for k in range(h))
        assert sum(x*comb(i,h) for i,x in enumerate(signs))%3


if __name__ == '__main__':
    for name in sys.argv[1:] or [n for n in list(globals()) if n.startswith('q_')]:
        globals()[name]()
        # TODO: Identify each qual that passed.
        print('Probatum', name)
