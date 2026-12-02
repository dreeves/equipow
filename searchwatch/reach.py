#!/usr/bin/env python3
"""Opus 5.5's reading of a cell (2026-12-01): an arm of bandit.py's (whose vocabulary this uses), printed as the line of arms.jsonl that it is.

    PYTHONPATH=scratch/lower24-design/beyond1000/pylib python3 -B searchwatch/reach.py N M W >> searchwatch/arms.jsonl

Nothing is searched: the setup of one tilted run, with the settings of a pull, and one call of its beam without noise.

  top       log2 of the solutions that the tilted model gives the coset it likes best (the leading Gaussian count).
  exists    the prior chance that a sequence exists, CAP times 1 - exp(-2^c), c log2 of the model's count of all the sequences with the
            run's residue pins.  CAP is for the cells that a count calls certain and a congruence nobody has tried may yet exclude (of 157
            decided cells near the ends of the rows, one, 3168:17, had a count of 2^413 and none: scratch/joe-20261201/NOTES.md).
  setup     the wall hours of the setup, on the Mac as it was.

Quals: quals_bandit.py
"""
import sys
sys.dont_write_bytecode = True
import os, json, math, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository's root, above searchwatch/
CAP = 0.95


def reading(n, m, W, pins):
    sys.path.insert(0, os.path.join(HERE, 'searches', 'tilted'))
    from tilted import Tilted
    from pinned_problem import default_profiles
    from entropy import estimate
    t0 = time.time()
    t = Tilted(n, m, W, 1.1, default_profiles(n, m, pins, log=lambda *x: None), log=lambda *x: None)
    setup = time.time() - t0
    gamma = t.beam(300, 30, 0.0, 1)[1]
    count = estimate(t.R, t.R.sign_logdet())[0]
    return dict(n=n, m=m, W=W, d=t.d, top=round(float(t.E0 - min(gamma) / (2 * math.log(2))), 1), setup=round(setup / 3600, 4),
                exists=float('%.3g' % (CAP * -math.expm1(-2.0 ** min(count, 60.0)))), before=0.0, pow2=[])


if __name__ == '__main__':
    import bandit
    print(json.dumps(reading(*map(int, sys.argv[1:4]), [int(q) for q in bandit.PINS.split(',')])))
