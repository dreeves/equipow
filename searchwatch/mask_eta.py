"""Wall time to finish the two bounded 528:12 lists, given their journal prefixes.

Each worker visits score strata in bit-reversal order. Consecutive blocks of
completed masks sample those strata and retain their shared CPU conditions. The
forecast applies their empirical seconds per mask to the outstanding mask count.
It uses at most 128 masks per block, at most the remaining count, and at least
eight blocks once eight observations exist. At most the last 1,024 observations
supply rates, so a change in laptop load eventually replaces the old timings.
An unfinished mask stays outstanding until it emits a receipt.

The 10th, 50th and 90th percentiles describe different continuations of the
observed pace. At each percentile, the slower of the two concurrent finishes
determines completion. These scenarios pair fast with fast and slow with slow
across workers sharing the laptop. This is a forecast of list exhaustion.
The witness file records an actual early stop. If it arrives before any timed
receipt, its terminal observation counts seconds since enumeration began. The
finished count always counts mask receipts. Throughput supplies no witness odds.
"""
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
from lindy import IGNORANT
import track


def profile(directory, rank, now):
    journals = list(directory.glob(f'rank{rank:02}-*.jsonl'))
    if not journals:
        return 0, 0, []
    journal, = journals
    count = int(journal.stem.split('-')[-1])
    rows = [r for r in track.lines(journal) if r['time'] <= now]
    assert count > 0 and all(0 <= r['i'] < count for r in rows)
    assert len({r['i'] for r in rows}) == len(rows) == len({r['mask'] for r in rows})
    assert len({r['digest'] for r in rows}) <= 1
    events = []
    for log in directory.glob(f'lane{rank}-*.log'):
        with log.open('rb') as f:
            events.extend(json.loads(s) for s in f if s.startswith(b'{') and s.endswith(b'\n'))
    phases = [e for e in events if e['phase'] in ('enumeration', 'compact-enumeration') and e['time'] <= now]
    if not phases:
        return count, len(rows), []
    phase = max(phases, key=lambda e: e['time'])
    assert phase['rank'] == rank and all(r['digest'] == phase['digest'] for r in rows)
    if phase['phase'] == 'enumeration':
        assert count == phase['candidates']
        previous = phase['previous']
    else:
        previous = phase['first']
    assert sum(r['time'] <= phase['time'] for r in rows) == previous
    ticks = [phase['time']] + [r['time'] for r in rows[previous:]]
    assert all(a < b for a, b in zip(ticks, ticks[1:]))
    return count, len(rows), ticks


def pace(ticks, remaining):
    """Empirical seconds per mask over recent contiguous blocks of equal size."""
    n = len(ticks)-1
    width = min(128, remaining or 128, max(1, n//8))
    blocks = min(n, 1024)//width
    endpoints = np.asarray(ticks[-blocks*width-1::width])
    return np.quantile(np.diff(endpoints)/width, (0.1, 0.5, 0.9))


def estimate(directory, now):
    directory = Path(directory)
    path = directory / 'found.jsonl'
    hits = [r['time'] for r in track.lines(path) if r['time'] <= now] if path.exists() else []
    cutoff = min([now] + hits)
    lanes = [profile(directory, rank, cutoff) for rank in (4, 14)]
    if not hits and any(len(ticks) < 3 for _, _, ticks in lanes):
        return None
    done = sum(n for _, n, _ in lanes)
    left = [(count-n) * (not hits) for count, n, _ in lanes]
    speeds = [(pending, pace(ticks, pending)) for (_, _, ticks), pending in zip(lanes, left) if len(ticks) >= 2]
    go = np.max([np.zeros(3)] + [pending * s for pending, s in speeds], axis=0)
    running = [s for pending, s in speeds if pending]
    measured = [s for _, s in speeds]
    unit, work = 'masks', done
    rate = sum(float(1/s[1]) for s in (running or measured))
    if not speeds:   # A first-mask hit has an observed duration but no measured masks per second.
        unit, work, rate = 'seconds', cutoff - min(t[0] for _, _, t in lanes if t), 1
    total = work + sum(left)
    return dict(event='estimate', basis='masks', unit=unit, done=work, rate=rate,
                total=dict(lo=total, median=total, hi=total),
                to_go=dict(zip(('lo', 'median', 'hi'), map(float, go))),
                prior=IGNORANT, exists=1 if hits else IGNORANT,
                finds=None if any(left) else int(bool(hits)), pending=sum(left), finished=done)


if __name__ == '__main__':
    directory, = sys.argv[1:]
    now = time.time()
    result = estimate(directory, now)
    if result is not None:
        track.append(os.environ[track.RECORD], dict(result, time=now))
