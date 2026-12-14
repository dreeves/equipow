"""Wall seconds until the mixed 480:13 workers finish their scheduled queue.

The stored plan lists every parent, including levels that have never started.
Each child needs its first trial and another trial only after a timeout, up to
the worker's final cap. A direct parent certificate finishes all its children.
The forecast is conditional on continuing the run without finding a witness.

For each cap, observed parent wall seconds divided by attempts give its cost,
and the fraction of attempts that timed out gives the fraction promoted to the
next cap. The central estimates pool the counts within one level. An unseen
level borrows the nearest measured level separately for each quantity. Before
a retry cap has timings, the fast scenario assumes the fresh attempt takes
the preceding budget again. The central and slow scenarios use its full budget.
Before any promotion outcomes are observed at a cap we provision every retry.
The fast and slow scenarios use the 10th and 90th percentiles across parents,
extended to include the pooled estimate. For extrapolation to an unmeasured
level the slow scenario allows every trial to take its budget and time out.
These are cost scenarios without a measured coverage probability.

Only a whole, singly dispatched pass supplies a duration. Committed partial
receipts still count as progress and as observed promotion outcomes. Measurements
are live snapshots: SQLite replaces each child's old receipt when it is retried.

Certified children have their own proof or a proof of their parent. Unresolved
children have no further trial scheduled after an open verdict or a final
timeout. Together these make up done. Unstarted counts pending children in
levels without a single child receipt, counting imports and parent proofs.

skip-10.json freezes the level-24 children whose next attempt after a two-second
timeout goes straight to sixty seconds. Each listed child has already had its
first trial. The promotion samples still pool all actual attempts at each cap
within a level, including those made before the schedule changed.
"""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from heapq import heapify, heappop, heappush
import json
import re
import sqlite3
from statistics import quantiles
from tempfile import NamedTemporaryFile
from pathlib import Path

import track

from campaign_eta import proof_slots
from lindy import IGNORANT


CAPS = (2, 10, 60)


def dispatches(directory):
    """The timestamp of each acquired parent/cap in the workers' append-only logs."""
    visits = defaultdict(list)
    pattern = r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) \d+ (\d+) (\d+) (\d+) (2|10|60)'
    for path in (*directory.glob('run-*.log'), *directory.glob('mixed480-13-relay-*.log')):
        for line in path.read_text().splitlines():
            m = re.fullmatch(pattern, line)
            if m:
                at, energy, z, i, cap = m.groups()
                visits[int(energy), f'{z}-{i}', int(cap)].append(datetime.fromisoformat(at).timestamp())
    return visits


def markers(folder, n):
    """A worker writes its complete or pass marker after the SQLite commit."""
    seen = {}
    for name in ('pass-2', 'pass-10', 'pass-60', 'complete'):
        path = folder/name
        if path.is_file():
            with path.open('rb') as f:
                line = f.readline()
            if line.endswith(b'\n'):
                row = json.loads(line)
                assert row['children'] == n and row['verified'] >= 0, row
                seen[name] = (row['verified'], path.stat().st_mtime)
    return seen


def receipt_counts(folder, n, marks, skip=()):
    """Per cap: attempts observed, promotions observed, and children awaiting a trial."""
    # The fourth item counts certified children across all caps.
    if 'complete' in marks and not skip:
        # At a proved parent no child was left open. Each earlier marker's
        # uncertified count is exactly the number that needed its next budget.
        attempts = [n] + [n-marks[k][0] if k in marks else 0 for k in ('pass-2','pass-10')]
        return attempts, attempts[1:] + [0], [0, 0, 0], n
    attempts, promoted, awaiting = [0, 0, 0], [0, 0, 0], [n, 0, 0]
    if not (folder/'imported').exists():
        assert not skip
        return attempts, promoted, awaiting, 0
    uri = (folder/'proofs.sqlite').resolve().as_uri() + '?mode=ro'
    bypass = set(skip)
    with closing(sqlite3.connect(uri, uri=True)) as db:
        counts = Counter((cap, status, j in bypass) for j, cap, status in
                         db.execute('SELECT j, cap, status FROM cases WHERE j>=0'))
        direct = db.execute("SELECT count(*) FROM cases WHERE j=-1 AND status='certified'").fetchone()[0]
    assert sum(count for (_, _, skipped), count in counts.items() if skipped) == len(skip)
    if direct:
        assert not skip
        return [n, 0, 0], promoted, [0, 0, 0], n
    for (cap, status, skipped), count in counts.items():
        assert cap in (0, *CAPS) and status in ('certified', 'open', 'timeout')
        assert cap != 0 or status == 'certified'  # Imported proof.
        assert not skipped or (cap, status) == (2, 'timeout') or cap == 60
        route = (0, 2) if skipped else (0, 1, 2)
        stage = route.index(CAPS.index(cap or CAPS[0]))
        awaiting[0] -= count
        for j in route[:stage + 1]:
            attempts[j] += count
        for j in route[:stage]:
            promoted[j] += count
        if status == 'timeout' and stage + 1 < len(route):
            promoted[route[stage]] += count
            awaiting[route[stage + 1]] += count
    assert min(awaiting) >= 0 and sum(awaiting) <= n
    certified = sum(count for (_, status, _), count in counts.items() if status == 'certified')
    return attempts, promoted, awaiting, certified


def cache_key(folder, n, marks, trips, skip=()):
    """Reuse only a sealed pass with unchanged marker and quiescent rollback-mode database."""
    if 'complete' in marks or not marks or not (folder/'imported').is_file():
        return None
    cap = max(c for c in CAPS if f'pass-{c}' in marks)
    if any(trips[j] for j in CAPS if j > cap):
        return None
    path = folder/'proofs.sqlite'
    if any(Path(str(path) + suffix).exists() for suffix in ('-wal','-journal')):
        return None
    receipt, db = (folder/f'pass-{cap}').stat(), path.stat()
    # Older counts do not distinguish a proof from a case left open.
    return ['certified', n, cap, receipt.st_ino, receipt.st_size, receipt.st_mtime_ns,
            db.st_ino, db.st_size, db.st_mtime_ns, *skip]


def scenarios(samples, energy, fast, unmeasured):
    """Return fast, pooled, slow values for one cap's cost or promotion fraction."""
    if not samples:
        return (fast, unmeasured, unmeasured)
    nearest = min(samples, key=lambda e: abs(e-energy))
    data = samples[nearest]
    mean = sum(x for x, n in data) / sum(n for x, n in data)
    ratios = [x/n for x, n in data]
    cuts = quantiles(ratios, n=10, method='inclusive') if len(data) > 1 else ratios
    high = max(mean, cuts[-1], unmeasured if nearest != energy else 0)
    return min(mean, cuts[0]), mean, high


def makespan(chains, slots):
    """Run the first eligible job in worker order, unlocking its next cap on finish."""
    # A job is (dispatch priority, wall seconds). Concurrent workers may advance
    # to a later level while another worker still holds a parent at an earlier one.
    workers = list(slots)
    heapify(workers)
    ready = [(jobs[0][0], i, 0) for i, jobs in enumerate(chains) if jobs]
    heapify(ready)
    later = []
    end = 0
    while ready or later:
        start = heappop(workers)
        if not ready:
            start = max(start, later[0][0])
        while later and later[0][0] <= start:
            _, job = heappop(later)
            heappush(ready, job)
        _, i, j = heappop(ready)
        jobs = chains[i]
        finish = start + jobs[j][1]
        heappush(workers, finish)
        end = max(end, finish)
        if j+1 < len(jobs):
            heappush(later, (finish, (jobs[j+1][0], i, j+1)))
    return end


def estimate(directory, now):
    plan = json.loads((directory/'first-pass.json').read_text())
    path = directory/'skip-10.json'
    skips = json.loads(path.read_text()) if path.is_file() else {}
    assert type(skips) is dict and skips.keys() <= plan.get('24', {}).keys()
    assert all(type(js) is list and js and all(type(j) is int and j >= 0 for j in js)
               and js == sorted(set(js)) for js in skips.values())
    total = sum(sum(group.values()) for group in plan.values())
    starts = dispatches(directory)
    # (sum of wall seconds, attempts) and (timeouts, attempts) per parent.
    costs = [defaultdict(list) for _ in CAPS]
    promotions = [defaultdict(list) for _ in CAPS]
    groups = []
    certified = 0
    awaiting_first = defaultdict(int)
    # Only derived counts, outside the proof tree. Concurrent estimators may
    # replace one another's file; a missed key merely causes another SQL read.
    cache_path = directory/'proof-queue-counts.json'
    cache = json.loads(cache_path.read_text()) if cache_path.is_file() else {}
    updates = {}
    spent = (directory/'queue-spent').is_file()
    hits = (directory.parent/'active480-hard-20261210').glob('lane*/witness.json')
    won = any(path.stat().st_mtime <= now and track.lines(path) for path in hits)
    for energy in sorted(map(int, plan), reverse=True):
        for order, (key, n) in enumerate(plan[str(energy)].items()):
            folder = directory/'cases'/key
            skip = skips.get(key, ())
            marks = markers(folder, n)
            if 'pass-60' in marks and not (folder/'imported').exists():
                assert not skip
                # The final marker alone is sufficient to credit the full group.
                proved = marks['pass-60'][0]
                assert type(proved) is int and 0 <= proved <= n
                certified += proved
                continue
            trips = {cap: starts[energy, key, cap] for cap in CAPS}
            identity = cache_key(folder, n, marks, trips, skip)
            cached = cache.get(key)
            if cached and cached[0] == identity:
                counts = cached[1]
            else:
                counts = receipt_counts(folder, n, marks, skip)
                if identity and identity == cache_key(folder, n, marks, trips, skip):
                    updates[key] = [identity, counts]
            attempts, advance, awaiting, proved = counts
            certified += proved
            # A later worker can acquire an interrupted lower-cap parent. Without
            # the preceding marker the per-cap attempt counts are unrecoverable.
            last_dispatch = max((cap for cap in CAPS if trips[cap]), default=0)
            gap = next((cap for cap in CAPS if cap < last_dispatch and f'pass-{cap}' not in marks), None)
            for j, (cap, count) in enumerate(zip(CAPS, attempts)):
                if count and (gap is None or cap < gap):
                    promotions[j][energy].append((advance[j], count))
                    marker = marks.get(f'pass-{cap}', marks.get('complete'))
                    if marker and len(trips[cap]) == 1 and marker[1] > trips[cap][0]:
                        costs[j][energy].append((marker[1]-trips[cap][0], count))
            if any(awaiting):
                groups.append((energy, order, awaiting))
                awaiting_first[energy] += awaiting[0]
    if updates:
        with NamedTemporaryFile(mode='w', dir=directory, delete=False) as temp:
            json.dump(cache | updates, temp)
        Path(temp.name).replace(cache_path)
    pending = sum(sum(n) for _, _, n in groups)
    done = total - pending
    assert 0 <= certified <= done
    assert not spent or not pending, (spent, pending)
    slots = proof_slots(directory, now)
    if pending and not won and (not slots or not costs[0]):
        return None
    # Work remaining at each cap includes the predicted timeouts of its predecessor.
    curves = [[], [], []]
    profiles = {}
    for energy, order, awaiting in groups:
        if energy not in profiles:
            profiles[energy] = [(scenarios(c, energy, previous, cap), scenarios(p, energy, 0, 1))
                                for previous, cap, c, p in zip((0, *CAPS), CAPS, costs, promotions)]
        for s, curve in enumerate(curves):
            jobs = []
            retry = 0
            for j, (current, (cost, fraction)) in enumerate(zip(awaiting, profiles[energy])):
                count = current + retry
                if count and cost[s]:
                    jobs.append(((-energy, j, order), count*cost[s]))
                retry = count * fraction[s]
            curve.append(jobs)
    go = [makespan(curve, slots) for curve in curves] if pending and not won else [0, 0, 0]
    # List scheduling with precedence can reorder parents between scenarios.
    band = dict(lo=min(go), median=go[1], hi=max(go))
    rate = pending/go[1] if go[1] else 1.
    unstarted = sum(n for energy, n in awaiting_first.items() if n == sum(plan[str(energy)].values()))
    return dict(event='estimate', basis='proof-queue', unit='cases',
                done=done, rate=rate, total=dict.fromkeys(band, total),
                to_go=band, prior=IGNORANT, exists=1 if won else IGNORANT,
                finds=0 if won or not pending else None,
                pending=0 if won else pending, finished=done,
                certified=certified, unresolved=done-certified, unstarted=0 if won else unstarted)
