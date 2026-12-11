"""Countdown to the scheduled cutoff of a timed witness campaign.

    TRACK_RECORD=... python3 -B searchwatch/deadline_eta.py DIRECTORY affine|masked

Both lanes' clocks advance through preemption, sleep and tracker restarts. The last
lane deadline ends the allocation. A worker can finish its current operation after
that instant. A complete result in either lane's verified target-witness file
ends the search early. Its publication time is used for the completed duration.

Finished counts the workers' checkpointed batches (affine) or trials (masked).
The number still to try and the chance of finding a witness have no calibrated
model. The time band collapses to the known budget cutoff at every observation.
"""
import json
import os
from pathlib import Path
import sys
import time

import track


# Each worker supplies its checkpoint, start, cutoff (field plus seconds),
# finished counter and verified target-witness file. The affine worker enforces
# its original start + 86400 even after a restart. The masked worker saves both clocks.
CLOCKS = {
    'affine': ('status.json', 'started', 'started', 86400, 'batch', 'witness.json'),
    'masked': ('state.json', 'began', 'deadline', 0, 't', 'found.jsonl'),
}


def estimate(directory, now, campaign):
    checkpoint, start_key, end_key, seconds, count_key, witness = CLOCKS[campaign]
    lanes = [directory / f'lane{i}' for i in range(2)]
    if not all((lane / checkpoint).is_file() for lane in lanes):
        return None
    starts, cutoffs, found = [], [], []
    finished = 0
    for lane in lanes:
        state = json.loads((lane / checkpoint).read_text())
        start, end, count = state[start_key], state[end_key], state[count_key]
        assert track.number(start) and track.number(end) and 0 <= start < end + seconds
        assert type(count) is int and count >= 0
        starts.append(start)
        cutoffs.append(end + seconds)
        finished += count
        path = lane / witness
        if path.is_file() and path.stat().st_mtime <= now and track.lines(path):
            found.append(path.stat().st_mtime)

    start = min(starts)
    stop = min([max(cutoffs)] + found)
    assert track.number(now) and start <= now and start <= stop
    done = min(now, stop) - start
    return dict(event='estimate', basis='deadline', unit='seconds', done=done, rate=1,
                total=dict.fromkeys(track.BAND, stop - start),
                to_go=dict.fromkeys(track.BAND, max(0, stop - now)),
                prior=0.5, exists=1 if found else 0.5, finds=1 if found else None,
                pending=None, finished=finished)


if __name__ == '__main__':
    folder, campaign = sys.argv[1:]
    now = time.time()
    row = estimate(Path(folder), now, campaign)
    if row is not None:
        track.append(os.environ[track.RECORD], dict(row, time=now))
