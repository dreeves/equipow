"""Four unrestricted upper bounds of 2026-11-29.

Replicata: run the proof files without optional packages, compare their mod-5
and mod-7 profiles with the integer lattice, and check their two smaller
upper bounds by independent finite enumerations.
Expectata: the recorded orders are excluded; the order immediately below each
two-prime exclusion is compatible with that comparison.
Resultata before: the chart left the seven cells open and had no checker.
"""
from itertools import combinations_with_replacement, product
from math import comb
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'engine'))
from residues import residue_vectors, Budget


def proof(name):
    return runpy.run_path(str(ROOT/'proofs'/name))


def q_every_bound_has_an_isolated_checker():
    for name, expected in [('proof2240.py', {(2240, 12)}), ('proof2400.py', {(2400, 18)}),
                           ('proof3264_3456.py', {(3264, 16), (3456, 17)})]:
        subprocess.run([sys.executable, '-B', '-I', '-S', ROOT/'proofs'/name], check=True)
        assert set(proof(name)['bounds']()) == expected


def q_nine_exceptions_cannot_supply_the_2240_moments():
    # Enumerate the four binomial sums of nine residues straight from their
    # possible contributions, independently of the proof's base-three digits.
    p = proof('proof2240.py')
    moduli = (9, 9, 3, 3)
    target = p['exceptional_sums'](747)
    assert target == (0, 3, 0, 1)
    terms = [tuple(comb(t, j) % d for j, d in enumerate(moduli, 1)) for t in range(9)]
    reachable = {(0, 0, 0, 0)}
    for _ in range(9):
        reachable = {tuple((a+b) % d for a, b, d in zip(x, v, moduli)) for x in reachable for v in terms}
    assert target not in reachable
    # Nine copies of the same class give the zero signature.
    assert (0, 0, 0, 0) in reachable


def q_2400_saturated_classes_fail_centered_moments():
    assert set(proof('proof2400.py')['bounds']()) == {(2400, 18)}
    # Center the monomials at the one free class. Each free position
    # vanishes modulo 7^4 in degrees 4..9. The six constant signs could
    # not make all six moments zero even if their choices were independent.
    classes = [range(r, 2400, 7) for r in range(7)]
    rows = [[sum((i - 6)**j for i in c) % 2401 for c in classes] for j in range(4, 10)]
    assert all(row[6] == 0 for row in rows)
    possible = set(product((-1, 1), repeat=6))
    for row in rows:
        possible = {v for v in possible if sum(a*b for a,b in zip(v,row)) % 2401 == 0}
    assert not possible


def q_two_prime_profiles_match_the_cyclic_lattice():
    p = proof('proof3264_3456.py')
    for n, m in ((3264, 17), (3456, 18)):
        for order in (m-1, m):
            for prime in (5, 7):
                want = set(residue_vectors(n, prime, order, None, Budget(100000), 'natural'))
                got = list(p['profiles'](n, prime, order))
                assert len(got) == len(want) and set(got) == want, (n, prime, order)


def q_two_prime_exclusion_stops_at_the_claimed_order():
    p = proof('proof3264_3456.py')
    for n, m, expected in ((3264, 17, (56, 106)), (3456, 18, (132, 146))):
        assert p['flip_bounds'](n, m) == expected
        available, needed = p['flip_bounds'](n, m-1)
        assert needed <= available, (n, m-1, available, needed)


def q_3168_fails_the_mod_25_cyclic_lattice():
    # Replicata: orient the two mod-5 class sums as 625 and -625. Allow
    # each of their four exceptions to occupy any of its five mod-25 bins.
    # Expectata: none of the 4900 pairs of allocations works, even when the
    # other classes may have arbitrary integer entries of zero class sum.
    # Resultata before: 3168:17 was open and no checker recorded it.
    assert proof('proof3168.py')['bounds']() == {(3168, 16)}
    from math import lcm
    from sympy import Matrix
    from sympy.matrices.normalforms import hermite_normal_form
    m, q = 17, 25
    diff = [(-1)**(m-j)*comb(m, j) for j in range(m+1)] + [0]*(q-m-1)
    shifts = [[diff[(i-j) % q] for i in range(q)] for j in range(q)]
    frees = [[int(i == j)-int(i == j%5) for i in range(q)]
             for j in range(5, q) if j%5 < 3]
    # Every vector has sum zero, so the last coordinate is redundant.
    H = hermite_normal_form(Matrix([v[:-1] for v in shifts+frees]).T)
    rows = []
    for row in H.inv().tolist():
        d = lcm(*(int(c.q) for c in row))
        rows.append((d, [int(c*d) for c in row] + [0]))
    def signatures(r):
        bins = range(r, q, 5)
        return {tuple((sum(w[i]*len(range(i, 3168, q)) for i in bins)
                       - 2*sum(w[i] for i in four)) % d for d, w in rows)
                for four in combinations_with_replacement(bins, 4)}
    assert signatures(3).isdisjoint(signatures(4))


if __name__ == '__main__':
    for name in sys.argv[1:] or [k for k in list(globals()) if k.startswith('q_')]:
        globals()[name]()
        # TODO: Identify each qual that passed.
        print('Probatum', name)
