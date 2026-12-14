"""Separate certified children from exhausted cases in the 480:13 queue."""
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'searchwatch'))
from proof_queue_eta import estimate


class Counts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/'campaign'
        self.plan = {'36': {'0-1': 4}, '32': {'0-2': 8, '0-3': 3}, '28': {'0-4': 6}}
        self.marker('0-1', 'complete', 4, 1)
        (self.root/'run-0.log').write_text(f'{datetime.fromtimestamp(100):%F %T} 0 36 0 1 2\n')
        slots = {'0': dict(run='mixed480-13-fixture', state='running')}
        (self.root/'relay-status.json').write_text(json.dumps(dict(slots=slots)))

    def marker(self, key, name, n, verified):
        path = self.root/'cases'/key/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(children=n, verified=verified))+'\n')
        os.utime(path, (108, 108))

    def receipts(self, key, *rows):
        folder = self.root/'cases'/key
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'imported').touch()
        path = folder/'proofs.sqlite'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS cases (j INTEGER PRIMARY KEY, cap, status)')
            db.executemany('INSERT OR REPLACE INTO cases VALUES (?,?,?)', rows)
        return path

    def check(self, certified, unresolved, pending, unstarted):
        (self.root/'first-pass.json').write_text(json.dumps(self.plan))
        row = estimate(self.root, 1000)
        for field in ('certified', 'unresolved', 'unstarted'):
            self.assertIs(type(row[field]), int)
        self.assertEqual((row['certified'], row['unresolved'], row['pending'], row['unstarted']),
                         (certified, unresolved, pending, unstarted))
        self.assertEqual(row['done'], certified + unresolved)
        self.assertEqual(row['finished'], row['done'])

    def test_direct_proof_covers_children_even_before_the_complete_marker(self):
        self.check(4, 0, 17, 17)
        self.receipts('0-2', (-1, 2, 'certified'), (0, 0, 'certified'))
        self.check(12, 0, 9, 6)

    def test_a_level_starts_with_its_first_child_receipt_even_if_only_a_retry_is_due(self):
        self.receipts('0-3', (-1, 2, 'timeout'))
        self.check(4, 0, 17, 17)
        self.receipts('0-3', (7, 2, 'timeout'))
        self.check(4, 0, 17, 6)
        self.receipts('0-4', (33, 0, 'certified'))
        self.check(5, 0, 16, 0)

    def test_only_final_timeouts_and_open_cases_are_retired_without_a_proof(self):
        self.receipts('0-2', (-1, 2, 'open'), (4, 0, 'certified'), (7, 2, 'open'),
                      (8, 2, 'timeout'), (9, 10, 'timeout'), (12, 60, 'timeout'),
                      (15, 10, 'certified'), (20, 60, 'open'))
        self.check(6, 3, 12, 6)
        self.receipts('0-2', (8, 10, 'open'), (9, 60, 'certified'))
        self.check(7, 4, 10, 6)

    def test_final_marker_without_database_keeps_the_uncertified_remainder(self):
        self.marker('0-2', 'pass-60', 8, 3)
        self.marker('0-3', 'complete', 3, 1)
        self.marker('0-4', 'pass-60', 6, 0)
        (self.root/'queue-spent').touch()
        self.check(10, 11, 0, 0)

    def test_a_sealed_pass_reuses_its_counts_until_the_next_retry(self):
        self.receipts('0-3', (3, 2, 'certified'), (4, 2, 'timeout'), (5, 2, 'open'))
        self.marker('0-3', 'pass-2', 3, 1)
        self.check(5, 1, 15, 6)
        with patch('proof_queue_eta.sqlite3.connect', side_effect=AssertionError):
            self.check(5, 1, 15, 6)
        self.receipts('0-3', (4, 10, 'certified'))
        self.check(6, 1, 14, 6)

    def test_a_legacy_pass_cache_cannot_split_proved_from_open(self):
        path = self.receipts('0-3', (0, 2, 'certified'), (1, 2, 'open'), (2, 2, 'timeout'))
        self.marker('0-3', 'pass-2', 3, 1)
        m, d = (path.parent/'pass-2').stat(), path.stat()
        identity = [3, 2, m.st_ino, m.st_size, m.st_mtime_ns, d.st_ino, d.st_size, d.st_mtime_ns]
        counts = [[3, 0, 0], [1, 0, 0], [0, 1, 0]]
        (self.root/'proof-queue-counts.json').write_text(json.dumps({'0-3': [identity, counts]}))
        self.check(5, 1, 15, 6)

    def test_a_witness_elsewhere_cancels_the_queue_without_certifying_it(self):
        path = self.root.parent/'active480-hard-20261210/lane0/witness.json'
        path.parent.mkdir(parents=True)
        path.write_text('{"signs":"example"}\n')
        os.utime(path, (900, 900))
        self.check(4, 0, 0, 0)


if __name__ == '__main__':
    unittest.main()
