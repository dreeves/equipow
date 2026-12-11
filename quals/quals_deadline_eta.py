"""Quals for the wall-clock budgets of the two timed witness searches."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'searchwatch'))
from deadline_eta import estimate
import track


class Deadline(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.lanes = [self.directory / f'lane{i}' for i in range(2)]
        for lane in self.lanes:
            lane.mkdir()

    def write(self, filename, *states):
        for lane, state in zip(self.lanes, states):
            (lane / filename).write_text(json.dumps(state) + '\n')

    def test_restarted_workers_keep_the_original_budget_and_count_wall_time_once(self):
        self.write('status.json', dict(started=100, batch=7), dict(started=115, batch=4))
        e = estimate(self.directory, 3700, 'affine')
        self.assertEqual((e['basis'], e['unit'], e['done'], e['rate']), ('deadline', 'seconds', 3600, 1))
        self.assertEqual(e['total'], dict.fromkeys(track.BAND, 86415))
        self.assertEqual(e['to_go'], dict.fromkeys(track.BAND, 82815))
        self.assertEqual((e['finished'], e['pending'], e['prior'], e['exists'], e['finds']), (11, None, 0.5, 0.5, None))
        self.assertEqual(set(e) | {'time'}, track.ESTIMATE)

    def test_masked_workers_use_their_saved_cutoffs_even_at_a_sleep_or_late_poll(self):
        self.write('state.json', dict(began=30, deadline=500, t=3), dict(began=40, deadline=900, t=6))
        halfway = estimate(self.directory, 700, 'masked')
        self.assertEqual((halfway['to_go']['median'], halfway['finished']), (200, 9))
        late = estimate(self.directory, 1000, 'masked')
        self.assertEqual(late['to_go'], dict.fromkeys(track.BAND, 0))
        self.assertEqual(late['done'], 870)
        self.assertIsNone(late['finds'])

    def test_wait_for_both_initial_checkpoints_and_reject_a_backwards_clock(self):
        self.write('state.json', dict(began=30, deadline=500, t=3))
        self.assertIsNone(estimate(self.directory, 100, 'masked'))
        self.write('state.json', dict(began=30, deadline=500, t=3), dict(began=40, deadline=20, t=1))
        with self.assertRaises(AssertionError):
            estimate(self.directory, 100, 'masked')

    def test_only_a_complete_target_witness_finishes_the_campaign_early(self):
        self.write('state.json', dict(began=30, deadline=500, t=3, best={'control': {'level': 10}}),
                   dict(began=40, deadline=900, t=6))
        found = self.lanes[1] / 'found.jsonl'
        found.write_text('{"n":4320')
        e = estimate(self.directory, 100, 'masked')
        self.assertEqual((e['exists'], e['finds'], e['to_go']['median']), (0.5, None, 800))
        found.write_text('{"n":4320,"order":20}\n')
        os.utime(found, (90, 90))
        e = estimate(self.directory, 100, 'masked')
        self.assertEqual((e['exists'], e['finds'], e['done']), (1, 1, 60))
        self.assertEqual(e['total'], dict.fromkeys(track.BAND, 60))
        self.assertEqual(e['to_go'], dict.fromkeys(track.BAND, 0))


if __name__ == '__main__':
    unittest.main()
