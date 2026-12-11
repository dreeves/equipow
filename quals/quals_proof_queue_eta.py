"""Replicate the worker's queue transitions and compare forecasts with its receipts."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'searchwatch'))
from proof_queue_eta import estimate, makespan


class ProofQueueETA(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)/"campaign"
        self.d.mkdir()
        self.plan = {'36': {'0-1': 20}, '32': {'0-2': 100}}
        self.slots = patch('proof_queue_eta.proof_slots', return_value=[0])
        self.slots.start()
        self.addCleanup(self.slots.stop)
        self.start(36, 1, 2, 0)
        self.marker(1, 'pass-2', 20, 10, 40)
        self.start(36, 1, 10, 40)
        self.marker(1, 'pass-10', 20, 18, 140)
        self.start(36, 1, 60, 140)
        self.marker(1, 'complete', 20, 20, 260)

    def folder(self, i):
        path = self.d/'cases'/f'0-{i}'
        path.mkdir(parents=True, exist_ok=True)
        return path

    def start(self, e, i, cap, at):
        from datetime import datetime
        with (self.d/'run-0.log').open('a') as log:
            print(datetime.fromtimestamp(at).strftime('%F %T'), 0, e, 0, i, cap, file=log)

    def marker(self, i, name, n, verified, at):
        path = self.folder(i)/name
        path.write_text(json.dumps(dict(children=n, verified=verified))+'\n')
        os.utime(path, (at, at))

    def snapshot(self):
        (self.d/'first-pass.json').write_text(json.dumps(self.plan))
        return estimate(self.d, 1000)

    def test_forecast_for_unstarted_level_prices_all_three_caps(self):
        e = self.snapshot()
        self.assertEqual((e['basis'], e['unit'], e['done'], e['finished'], e['pending']),
                         ('proof-queue', 'cases', 20, 20, 100))
        self.assertEqual(e['total'], dict.fromkeys(('lo','median','hi'), 120))
        # 100 first trials at 2 s, 50 retries at 10 s, and 10 retries at 60 s.
        self.assertAlmostEqual(e['to_go']['median'], 1300)
        self.assertGreater(e['rate'], 0)

    def test_partial_retries_charge_only_their_unserved_budgets(self):
        self.plan['32']['0-2'] = 5
        self.start(32, 2, 2, 980)
        folder = self.folder(2)
        (folder/'imported').touch()
        with sqlite3.connect(folder/'proofs.sqlite') as db:
            db.execute('CREATE TABLE cases (j INTEGER PRIMARY KEY, cap, status)')
            db.executemany('INSERT INTO cases VALUES(?,?,?)',
                           [(-1, 2, 'timeout'), (1, 2, 'open'), (2, 2, 'timeout'),
                            (3, 10, 'timeout'), (4, 60, 'timeout')])
        e = self.snapshot()
        self.assertEqual((e['done'], e['pending']), (22, 3))
        # One untouched child, one needing 10 s, one needing 60 s.
        self.assertGreater(e['to_go']['median'], 60)
        with sqlite3.connect(folder/'proofs.sqlite') as db:
            db.execute("UPDATE cases SET cap=60 WHERE j=3")
        self.assertEqual(self.snapshot()['pending'], 2)

    def test_direct_proof_or_final_pass_credits_every_planned_child(self):
        self.marker(2, 'pass-60', 100, 4, 900)
        result = self.snapshot()
        self.assertEqual((result['done'], result['pending']), (120, 0))
        self.assertEqual(result['to_go'], dict.fromkeys(('lo','median','hi'), 0))
        self.assertGreater(result['rate'], 0)
        (self.folder(2)/'pass-60').unlink()
        self.marker(2, 'complete', 100, 1, 900)
        self.assertEqual(self.snapshot()['done'], 120)

    def test_child_cannot_run_its_own_retries_in_parallel_and_late_slot_can_stay_idle(self):
        a = [[(0, 10), (2, 20), (4, 30)], [(1, 8), (3, 1)]]
        self.assertEqual(makespan(a, [0, 0, 700]), 60)
        self.assertEqual(makespan(a, [0]), 69)
        self.assertEqual(makespan(a, [0, 30]), 68)

    def test_repeated_forecast_reuses_closed_pass_counts_and_reads_a_new_retry(self):
        self.plan['32']['0-2'] = 4
        self.start(32, 2, 2, 300)
        folder = self.folder(2)
        (folder/'imported').touch()
        dbpath = folder/'proofs.sqlite'
        with sqlite3.connect(dbpath) as db:
            db.execute('CREATE TABLE cases (j INTEGER PRIMARY KEY, cap, status)')
            db.executemany('INSERT INTO cases VALUES(?,?,?)',
                           [(2, 2, 'open'), (3, 2, 'timeout'), (4, 2, 'certified'), (5, 2, 'certified')])
        self.marker(2, 'pass-2', 4, 2, 400)
        e = self.snapshot()
        self.assertEqual(e['pending'], 1)
        with patch('proof_queue_eta.sqlite3.connect', side_effect=AssertionError('uncached sealed pass')):
            self.assertEqual(self.snapshot(), e)
        self.start(32, 2, 10, 600)
        with sqlite3.connect(dbpath) as db:
            db.execute("UPDATE cases SET cap=10,status='certified' WHERE j=3")
        self.assertEqual(self.snapshot()['pending'], 0)

    def test_another_lanes_committed_witness_ends_proof_work_without_credit_for_the_find(self):
        lane = self.d.parent/'active480-hard-20261210'/'lane0'
        lane.mkdir(parents=True)
        path = lane/'witness.json'
        path.write_bytes(b'{"signs":')
        os.utime(path, (900, 900))
        self.assertGreater(self.snapshot()['to_go']['median'], 0)
        path.write_bytes(b'{"signs":"example"}\n')
        os.utime(path, (1100, 1100))
        self.assertGreater(self.snapshot()['to_go']['median'], 0)
        os.utime(path, (900, 900))
        e = self.snapshot()
        self.assertEqual(e['to_go'], dict.fromkeys(('lo','median','hi'), 0))
        self.assertEqual((e['exists'], e['finds'], e['finished'], e['pending']), (1, 0, 20, 0))

    def test_an_outstanding_last_retry_still_costs_time_in_the_fast_scenario(self):
        (self.folder(1)/'pass-10').unlink()
        self.plan['32']['0-2'] = 1
        folder = self.folder(2)
        (folder/'imported').touch()
        with sqlite3.connect(folder/'proofs.sqlite') as db:
            db.execute('CREATE TABLE cases (j INTEGER PRIMARY KEY, cap, status)')
            db.execute("INSERT INTO cases VALUES(0,10,'timeout')")
        e = self.snapshot()
        self.assertEqual(e['pending'], 1)
        self.assertGreater(e['to_go']['lo'], 0)
        self.assertEqual(e['to_go']['median'], 60)
        self.assertLess(e['to_go']['lo'], e['to_go']['median'])

    def test_higher_cap_recovery_is_not_timed_as_an_uninterrupted_first_pass(self):
        # A stopped worker can release its parent mid-pass. Another worker which
        # already reached the later budget can finish it without a pass-2 marker.
        previous = self.snapshot()
        self.plan['36']['0-3'] = 20
        self.start(36, 3, 2, 300)
        self.start(36, 3, 10, 700)
        self.marker(3, 'complete', 20, 20, 950)
        resumed = self.snapshot()
        self.assertEqual(resumed['pending'], previous['pending'])
        self.assertEqual(resumed['done'], previous['done']+20)
        self.assertEqual(resumed['to_go'], previous['to_go'])

    def test_without_timing_or_slots_the_tracker_can_use_its_initial_estimator(self):
        self.plan = {'36': {'0-2': 20}}
        (self.d/'run-0.log').write_text('')
        self.assertIsNone(self.snapshot())
        self.plan['36']['0-1'] = 20
        with patch('proof_queue_eta.proof_slots', return_value=[]):
            self.assertIsNone(self.snapshot())


if __name__ == '__main__':
    unittest.main()
