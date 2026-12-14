"""A checkpoint names exactly the children still meant to go straight from 2 s to 60 s."""
from contextlib import closing
import json
import sqlite3
import unittest
from unittest.mock import patch

import quals_proof_queue_eta as fixture
import proof_queue_eta as eta


class SelectiveRetry(unittest.TestCase):
    def setUp(self):
        self.f = fixture.ProofQueueETA()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.f.plan['24'] = self.f.plan.pop('32')
        self.f.plan['24']['0-2'] = 4
        self.folder = self.f.folder(2)
        (self.folder/'imported').touch()
        self.file = self.f.d/'skip-10.json'
        with closing(sqlite3.connect(self.folder/'proofs.sqlite')) as db:
            db.execute('CREATE TABLE cases (j INTEGER PRIMARY KEY, cap, status)')
        self.record((0,2,'certified'), (2,2,'timeout'), (4,2,'timeout'), (8,2,'timeout'))
        self.f.start(24,2,2,300)
        self.f.marker(2,'pass-2',4,1,308)

    def record(self, *rows):
        with closing(sqlite3.connect(self.folder/'proofs.sqlite')) as db, db:
            db.executemany('INSERT OR REPLACE INTO cases VALUES(?,?,?)',rows)

    def test_a_cached_two_second_pass_reprices_only_the_frozen_timeouts(self):
        # The calibration level's next attempt costs 10 s then a 1/5 chance of 60 s.
        before = self.f.snapshot()
        self.assertEqual(before['to_go']['median'],66)
        self.file.write_text(json.dumps({'0-2':[2,8]}))
        after = self.f.snapshot()
        self.assertEqual(after['to_go']['median'],142)
        for key in ('done','certified','unresolved','pending','unstarted','total'):
            self.assertEqual(after[key],before[key],key)
        with patch('proof_queue_eta.sqlite3.connect', side_effect=AssertionError):
            self.assertEqual(self.f.snapshot(),after)
        self.file.write_text(json.dumps({'0-2':[4]}))
        self.assertEqual(self.f.snapshot()['to_go']['median'],104)

    def test_skipping_is_not_a_ten_second_attempt_or_a_ten_second_timeout(self):
        self.file.write_text(json.dumps({'0-2':[2,8]}))
        self.f.start(24,2,10,310)
        self.record((4,10,'certified'))
        self.f.marker(2,'pass-10',4,2,317)
        result=self.f.snapshot()
        self.assertEqual((result['pending'],result['to_go']['median']),(2,120))
        self.f.start(24,2,60,320)
        self.record((2,60,'timeout'))
        result=self.f.snapshot()
        self.assertEqual((result['pending'],result['unresolved'],result['to_go']['median']),(1,1,60))
        self.record((8,60,'certified'))
        result=self.f.snapshot()
        self.assertEqual((result['pending'],result['certified'],result['unresolved']),(0,23,1))

    def test_both_routes_promote_once_per_timeout_actually_observed(self):
        # A final timeout at 2, a second timeout at 4, and a child still
        # awaiting its 60 s retry from the first pass at 8.
        self.record((2,60,'timeout'),(4,10,'timeout'))
        observed=eta.receipt_counts(self.folder,4,eta.markers(self.folder,4),[2,8])
        self.assertEqual(observed,([4,1,1],[3,1,0],[0,0,2],1))

    def test_previously_tried_ten_second_cases_still_count_even_after_replacement(self):
        self.file.write_text(json.dumps({'0-2':[2]}))
        self.f.start(24,2,10,310)
        self.record((4,10,'timeout'),(8,10,'certified'))
        self.f.marker(2,'pass-10',4,2,330)
        self.f.start(24,2,60,340)
        self.record((2,60,'certified'),(4,60,'certified'))
        # Another parent still needs its 10 s trial. Two historical trials at
        # that budget cost 20 s and only one of them needed a final attempt.
        self.f.plan['24']['0-3']=1
        other=self.f.folder(3)
        (other/'imported').touch()
        with closing(sqlite3.connect(other/'proofs.sqlite')) as db, db:
            db.execute('CREATE TABLE cases (j INTEGER PRIMARY KEY, cap, status)')
            db.execute("INSERT INTO cases VALUES (2,2,'timeout')")
        self.assertEqual(self.f.snapshot()['to_go']['median'],40)
        self.f.marker(2,'complete',4,4,460)
        self.assertEqual(self.f.snapshot()['to_go']['median'],40)

    def test_unknown_and_ineligible_skip_records_fail_loudly(self):
        for bad in ({'0-1':[2]}, {'0-9':[2]}, {'0-2':[2,2]}, {'0-2':[True]},
                    {'0-2':[2.0]}, {'0-2':[-1]}, {'0-2':[5]}, {'0-2':[0]}):
            self.file.write_text(json.dumps(bad))
            with self.assertRaises(AssertionError,msg=str(bad)):
                self.f.snapshot()
        self.record((2,10,'timeout'))
        self.file.write_text(json.dumps({'0-2':[2]}))
        with self.assertRaises(AssertionError):
            self.f.snapshot()


if __name__=='__main__':
    unittest.main()
