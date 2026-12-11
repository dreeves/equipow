"""Quals for the completion forecast of the bounded 528 coset lists."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'searchwatch'))
import mask_eta


class MaskETA(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)

    def lane(self, rank, times, *, start=100, previous=0, count=16):
        phase = dict(phase='enumeration', rank=rank, time=start, previous=previous,
                     candidates=count, digest=str(rank))
        (self.d / f'lane{rank}-strata.log').write_text(json.dumps(phase) + '\n')
        path = self.d / f'rank{rank:02}-{count}.jsonl'
        rows = [dict(time=t, i=i, mask=i + 50, digest=str(rank))
                for i, t in enumerate(times)]
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
        return path

    def test_parallel_lists_follow_the_slower_finish_and_count_resumed_masks_once(self):
        self.lane(4, [8] + list(range(102, 132, 2)), previous=1)
        self.lane(14, range(101, 117))
        e = mask_eta.estimate(self.d, 116)
        self.assertEqual((e['finished'], e['pending']), (25, 7))
        self.assertEqual(e['total'], dict.fromkeys(('lo', 'median', 'hi'), 32))
        self.assertEqual(e['to_go'], dict.fromkeys(('lo', 'median', 'hi'), 14))
        self.assertEqual(e['rate'], .5)
        self.assertTrue(mask_eta.track.number(e['rate']))
        self.assertIsNone(e['finds'])
        self.assertEqual(e['prior'], e['exists'])

    def test_variable_costs_give_a_band_and_completed_lists_report_zero(self):
        times = [100 + sum(([1, 1, 3, 3] * 4)[:i]) for i in range(1, 17)]
        self.lane(4, times)
        self.lane(14, range(101, 117))
        e = mask_eta.estimate(self.d, 116)
        self.assertLess(e['to_go']['lo'], e['to_go']['hi'])
        e = mask_eta.estimate(self.d, 1000)
        self.assertEqual((e['done'], e['pending']), (32, 0))
        self.assertEqual(e['to_go'], dict.fromkeys(('lo', 'median', 'hi'), 0))
        self.assertEqual(e['finds'], 0)
        self.assertLess(e['exists'], 1)

    def test_early_witness_ends_the_search_and_later_receipts_do_not_leak(self):
        self.lane(4, range(101,117))
        self.lane(14, range(101,117))
        (self.d / 'found.jsonl').write_text(json.dumps(dict(time=112)) + '\n')
        self.assertIsNone(mask_eta.estimate(self.d, 100))
        self.assertEqual(mask_eta.estimate(self.d, 107)['done'], 14)
        e = mask_eta.estimate(self.d, 112)
        self.assertEqual((e['finds'], e['exists'], e['pending'], e['done']), (1, 1, 0, 24))
        self.assertEqual(e['total']['median'], 24)

    def test_witness_during_warmup_ends_at_publication_even_before_the_next_receipt(self):
        self.lane(4, [103, 106])
        self.lane(14, [89, 115], start=113, previous=1)
        hit = self.d / 'found.jsonl'
        for when, unit, done, finished, rate in [(102, 'seconds', 2, 1, 1),
                                                  (104, 'masks', 2, 2, 1/3)]:
            hit.write_text(json.dumps(dict(time=when)) + '\n')
            e = mask_eta.estimate(self.d, 150)
            self.assertEqual((e['unit'], e['done'], e['finished'], e['pending']), (unit, done, finished, 0))
            self.assertEqual((e['exists'], e['finds'], e['rate']), (1, 1, rate))
            self.assertEqual(e['to_go'], dict.fromkeys(('lo', 'median', 'hi'), 0))
            self.assertEqual(e['total'], dict.fromkeys(('lo', 'median', 'hi'), done))

    def test_repeated_mask_or_changed_digest_is_rejected_and_partial_tail_ignored(self):
        path = self.lane(4, range(101, 107))
        self.lane(14, range(101, 107))
        good = path.read_text()
        path.write_text(good + '{"i":')
        self.assertEqual(mask_eta.estimate(self.d, 107)['done'], 12)
        for change in [dict(i=6, mask=50), dict(i=0, mask=56), dict(i=6, mask=56, digest='wrong')]:
            row = dict(time=107, digest='4') | change
            path.write_text(good + json.dumps(row) + '\n')
            with self.assertRaises(AssertionError):
                mask_eta.estimate(self.d, 107)


if __name__ == '__main__':
    unittest.main()
