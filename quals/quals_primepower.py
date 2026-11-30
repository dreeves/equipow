"""Prime-power bounds at 6560, 6592 and their doubles.

Replicata: construct the prescribed polynomial for both signs of the offset,
check every residue class directly, and expand the two lower-bound words.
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
        word = [t*x for x in a for t in block]
        assert len(word) == n*len(block)
        assert next(j for j in range(15) if sum(x*i**j for i,x in enumerate(word))) == 14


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


if __name__ == '__main__':
    for name in sys.argv[1:] or [n for n in list(globals()) if n.startswith('q_')]:
        globals()[name]()
        # TODO: Identify each qual that passed.
        print('Probatum', name)
