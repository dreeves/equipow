"""Read one search without loading unrelated runs into each estimator."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import weakref
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'searchwatch'))
import track


class Search(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.procs = {23: ('R', 10)}
        processes = patch.object(track, 'processes', return_value=self.procs)
        processes.start()
        self.addCleanup(processes.stop)

    def record(self, file, name, t=10, label='a', target='480:13', tail=b''):
        line = dict(event='start', name=name, time=t, pid=23, tracker=24, search=label,
                    target=target, adopted=False, command='job', estimator='est', cwd='/', found=None)
        path = self.home/file
        path.write_bytes(json.dumps(line).encode() + b'\n' + tail)
        return path

    def test_selected_records_once(self):
        # Identical labels and identical targets each occur elsewhere. A filename can suggest either.
        me = self.record('misc.jsonl', 'z')
        other = self.record('another.jsonl', 'j')
        self.record('a-480-13.jsonl', 'k', label='b')
        self.record('a-other.jsonl', 'a', target='480:12')
        with patch.object(track, 'lines', wraps=track.lines) as read:
            runs, spans = track.search_of(me, 20)
        self.assertCountEqual([Path(c.args[0]) for c in read.call_args_list], [me, other])
        self.assertEqual([r[0]['name'] for r in runs], ['j', 'z'])
        self.assertEqual(spans, [[10, 20]])
        self.assertEqual(len(track.searches(self.home)), 3)

    def test_unrelated_body_is_not_decoded(self):
        # A damaged estimate outside the selected search used to stop this forecast too.
        me = self.record('ok.jsonl', 'ok')
        self.record('other.jsonl', 'other', label='b', tail=b'{\n')
        self.assertEqual(track.search_of(me, 15), ([track.lines(me)], [[10, 15]]))
        with self.assertRaises(json.JSONDecodeError):
            track.searches(self.home)

    def test_selected_body_still_checked(self):
        me = self.record('a.jsonl', 'a')
        self.record('b.jsonl', 'b', tail=b'{"event":"estimate"}\n')
        with self.assertRaises(AssertionError):
            track.search_of(me, 15)
        self.record('b.jsonl', 'b', tail=b'{\n')
        with self.assertRaises(json.JSONDecodeError):
            track.search_of(me, 15)

    def test_passes_and_partial_tail(self):
        a = self.record('x.jsonl', 'a', 2, tail=b'{"event":"end","time":5,"status":0}\n')
        b = self.record('b.jsonl', 'b', tail=b'{"event":"pause","time":12}\n{"event"')
        runs, spans = track.search_of(str(b), 17)
        self.assertEqual(runs, [track.lines(a), track.lines(b)])
        self.assertEqual(spans, [[2, 5], [10, 17]])
        self.assertEqual(track.state(runs[1], self.procs), 'running')
        self.assertEqual(track.state(runs[1], {}), 'paused')

    def test_running_starts(self):
        # The walk needs running commands in start order, including ties and a pause still in progress.
        a = self.record('a.jsonl', 'z', tail=b'{"event":"pause","time":11}\n{"event"')
        self.record('b.jsonl', 'a')
        self.record('c.jsonl', 'r', 9)
        self.record('d.jsonl', 'closed', tail=b'{"event":"end","time":13,"status":0}\n')
        self.record('e.jsonl', 'other', label='b', tail=b'{\n')
        for procs in ({23: ('R', 9)}, {23: ('T', 9)}, {24: ('R', 10)}, {23: ('R', 11)}, {}):
            self.procs.clear()
            self.procs.update(procs)
            runs, _ = track.search_of(a, 16)
            expected = [r[0] for r in runs if track.state(r, procs) == 'running']
            self.assertEqual(track.running_starts(a), expected)

    def test_running_starts_checks_even_closed_runs(self):
        a = self.record('a.jsonl', 'a')
        self.record('b.jsonl', 'b', tail=b'{"event":"estimate"}\n{"event":"end","time":12,"status":0}\n')
        with self.assertRaises(AssertionError):
            track.running_starts(a)

    def test_release_histories(self):
        # Retaining every checked record in each simultaneous forecast multiplies the peak by run count.
        class Record(list):
            pass
        seen = weakref.WeakValueDictionary()
        sizes = []
        read = track.lines
        def observe(path):
            r = Record(read(path))
            seen[path] = r
            sizes.append(len(seen))
            return r

        for i in range(12):
            a = self.record(f'{i}.jsonl', f'r{i}')
        with patch.object(track, 'lines', observe):
            self.assertEqual(len(track.running_starts(a)), 12)
        self.assertEqual(len(sizes), 12)
        self.assertLessEqual(max(sizes), 2)


if __name__ == '__main__':
    unittest.main()
