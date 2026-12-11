#!/usr/bin/env python3
"""Wall time to finish the first capped pass at the active mod-11 energy.

Prepare the size of each parent from the same schedule as the workers once:
    python3 -B searchwatch/proof_pass_eta.py --prepare DIR
The tracker can then run searchwatch/proof_pass_eta.py DIR. An attempted
child counts whether certified, open or timed out. A direct parent proof
serves all its children. The milestone counts the first pass only. Other
workers may already be doing 10- and 60-second retries. Overlapping energies
keep the earlier unfinished first pass. When all
started first passes have ended, zero refers to the latest one. The ETA
assumes the currently running proof workers stay allocated.

The last 24 distinct parents timed at this energy, including partial parents,
supply empirical 10th, 50th and 90th percentiles of seconds per case. The band
describes scenarios at those speeds. The small and early samples within an
energy can differ systematically from the larger, later parents.
"""
from datetime import datetime
import heapq
import json
import os
from pathlib import Path
import re
import sqlite3
from statistics import median, quantiles
import sys
import time

import track
from lindy import IGNORANT


def prepare(directory):
    """Keep native solver dependencies and residue enumeration off the forecast path."""
    sys.path.insert(0, str(directory.resolve()))
    import campaign
    plan = {}
    for energy, cap, z, i, children in campaign.scheduled_caps():
        if cap == 2:
            plan.setdefault(energy, {})[f'{z}-{i}'] = len(children)
    with (directory/'first-pass.json').open('x') as f:
        json.dump(plan, f)


def forecast(energy, done, outstanding, costs, workers):
    """Price the indivisible parent workloads in their scheduled order."""
    if len(costs) < 2 or (outstanding and workers == 0):
        return None
    assert done >= 0 and workers >= 0 and all(n > 0 for n in outstanding)
    assert all(c > 0 for c in costs)
    pending = sum(outstanding)
    total = done + pending
    loads = [0] * max(workers, 1)
    for cases in outstanding:
        heapq.heapreplace(loads, loads[0] + cases)
    deciles = quantiles(costs, n=10, method='inclusive')
    mid = median(costs)
    span = max(loads)
    return dict(event='estimate', basis=f'proof-pass-{energy}', unit='cases',
                done=done, rate=(pending/span if span else max(workers, 1))/mid,
                total=dict(lo=total, median=total, hi=total),
                to_go=dict(lo=span*deciles[0], median=span*mid, hi=span*deciles[-1]),
                prior=IGNORANT, exists=IGNORANT, finds=None, pending=pending, finished=done)


def visits(directory):
    """The worker prints date, local time, slot, energy, profile pair and cap upon acquiring its lock."""
    starts = {}
    pattern = r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\d+) (\d+) (\d+) (\d+) 2'
    for log in (*directory.glob('run-*.log'), *directory.glob('mixed480-13-relay-*.log')):
        for line in log.read_text().splitlines():
            match = re.fullmatch(pattern, line)
            if match:
                stamp, slot, energy, z, i = match.groups()
                starts.setdefault(int(energy), {}).setdefault(f'{z}-{i}', []).append(
                    (datetime.fromisoformat(stamp).timestamp(), slot))
    return starts


def first_pass_end(folder, n):
    """The earliest committed marker that proves the first pass was served."""
    markers = [m for m in (folder/'pass-2', folder/'complete') if m.is_file()]
    for marker in sorted(markers, key=lambda p: p.stat().st_mtime):
        line = marker.read_bytes()
        if line.endswith(b'\n'):
            assert json.loads(line)['children'] == n
            return marker.stat().st_mtime
    return None


def progress(folder, n, now):
    """A finished first pass has a marker; an active pass has a committed row per attempted child."""
    end = first_pass_end(folder, n)
    if end is not None:
        return n, end
    if not (folder/'imported').exists():
        return 0, now
    # Each child is a primary key. The additional row j=-1 is the parent trial.
    path = (folder/'proofs.sqlite').resolve().as_uri() + '?mode=ro'
    with sqlite3.connect(path, uri=True) as db:
        rows, direct = db.execute("""
            SELECT count(*) FILTER (WHERE j >= 0),
                   count(*) FILTER (WHERE j = -1 AND status = 'certified') FROM cases
        """).fetchone()
    assert rows <= n and direct in (0, 1)
    return (n if direct else rows), now


def estimate(directory, now):
    starts = visits(directory)
    if not starts:
        return None
    plans = json.loads((directory/'first-pass.json').read_text())
    energies = sorted(starts, reverse=True)
    cases = directory/'cases'
    energy = next((e for e in energies[:-1]
                   if any(first_pass_end(cases/k, n) is None for k,n in plans[str(e)].items())),
                  energies[-1])
    plan = plans[str(energy)]
    workers = sum(s['run'].startswith('mixed480-13-') and s['state'] == 'running'
                  for s in json.loads((directory/'relay-status.json').read_text())['slots'].values())
    done, observations, active, waiting = 0, [], [], []
    for key, n in plan.items():
        seen = starts[energy].get(key, [])
        attempted, end = progress(directory/'cases'/key, n, now)
        done += attempted
        if attempted < n:
            (active if seen else waiting).append(n-attempted)
        # A second dispatch can include a gap of unknown duration. Count its
        # receipts, but measure elapsed time only for a single dispatch.
        if attempted and len(seen) == 1 and end > seen[0][0]:
            observations.append((end, (end-seen[0][0])/attempted))
    costs = [c for _, c in sorted(observations)[-24:]]
    return forecast(energy, done, active + waiting, costs, workers)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--prepare']:
        assert len(sys.argv) == 3
        prepare(Path(sys.argv[2]))
    else:
        assert len(sys.argv) == 2
        now = time.time()
        result = estimate(Path(sys.argv[1]), now)
        if result is not None:
            track.append(os.environ[track.RECORD], dict(result, time=now))
