"""The ETA of one finite first pass, under the live proof workers' allocation."""
import datetime
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'searchwatch'))
from proof_pass_eta import estimate, forecast, progress


class ProofPassETA(unittest.TestCase):
    def test_child_counts_and_unequal_parent_sizes_set_the_finish(self):
        one = forecast(32, 20, [4, 16], [2, 2], 1)
        two = forecast(32, 20, [4, 16], [2, 2], 2)
        self.assertEqual((one['done'], one['pending'], one['finished']), (20, 20, 20))
        self.assertEqual(one['total'], dict(lo=40, median=40, hi=40))
        self.assertEqual(one['to_go']['median'], 40)
        self.assertEqual(two['to_go']['median'], 32)
        self.assertEqual(two['rate'], 20/32)
        self.assertEqual(two['basis'], 'proof-pass-32')
        self.assertIsNone(two['finds'])

    def test_observed_speed_spread_and_scarce_evidence(self):
        self.assertIsNone(forecast(32, 4, [12], [], 2))
        self.assertIsNone(forecast(32, 4, [12], [1], 2))
        self.assertIsNone(forecast(32, 4, [12], [1, 3], 0))
        band = forecast(32, 4, [12], [1, 2, 8], 1)['to_go']
        self.assertLess(band['lo'], band['median'])
        self.assertLess(band['median'], band['hi'])
        self.assertEqual(forecast(32, 20, [], [1, 3], 0)['to_go'], dict(lo=0, median=0, hi=0))

    def test_a_marker_is_not_committed_until_its_json_line_ends(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            marker = parent/'pass-2'
            marker.write_bytes(b'{"children":')
            self.assertEqual(progress(parent, 7, 42), (0, 42))
            marker.write_text(json.dumps({'children': 7}) + '\n')
            self.assertEqual(progress(parent, 7, 42)[0], 7)

    def test_an_overlap_stays_on_the_earlier_first_pass_until_it_finishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/'first-pass.json').write_text(json.dumps({
                '36': {'0-1':2,'0-2':2,'0-3':2}, '32': {'0-4':2,'0-5':2}}))
            (base/'relay-status.json').write_text(json.dumps(
                {'slots': {'0': {'run':'mixed480-13-live', 'state':'running'}}}))
            t = datetime.datetime.now().timestamp()
            def stamp(dt):
                return f'{datetime.datetime.fromtimestamp(t+dt):%F %T}'
            lines = [f'{stamp(-100+i)} 0 {e} 0 {i} 2\n' for i,e in enumerate([36,36,36,32,32],1)]
            (base/'run-0.log').write_text(''.join(lines))
            for i in (1,2,4,5,3):
                folder = base/'cases'/f'0-{i}'
                folder.mkdir(parents=True)
                if i != 3:
                    (folder/'pass-2').write_text('{"children":2}\n')
            row = estimate(base,t+1)
            self.assertEqual((row['basis'],row['pending']), ('proof-pass-36',2))
            (folder/'pass-2').write_text('{"children":2}\n')
            row = estimate(base,t+1)
            self.assertEqual((row['basis'],row['pending'],row['to_go']['median']), ('proof-pass-32',0,0))

    def test_real_receipts_include_timeouts_and_exclude_the_root_and_other_energies(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/'first-pass.json').write_text(json.dumps({'36': {'0-8': 42}, '32': {'0-1': 3, '6-2': 6, '12-3': 5}}))
            (base/'relay-status.json').write_text(json.dumps({'slots': {
                '0': {'run':'mixed480-13-foo', 'state':'running'},
                '1': {'run':'mixed480-13-bar', 'state':'running'},
                '2': {'run':'mask4320', 'state':'running'}}}))
            t = datetime.datetime.now().timestamp()
            def log(slot, rows):
                lines = [f'{datetime.datetime.fromtimestamp(t + dt):%F %T} {slot} {energy} {z} {i} {cap}\n'
                         for dt, energy, z, i, cap in rows]
                (base/f'run-{slot}.log').write_text(''.join(lines))
            log(0, [(-300,36,0,8,2), (-30,32,0,1,2), (-5,32,0,1,10)])
            log(1, [(-15,32,6,2,2)])
            earlier = base/'cases/0-8'
            earlier.mkdir(parents=True)
            (earlier/'complete').write_text(json.dumps({'children':42}) + '\n')
            full = base/'cases/0-1'
            full.mkdir(parents=True)
            m = full/'pass-2'
            m.write_text(json.dumps({'children':3, 'verified':2, 'z':0, 'i':1}) + '\n')
            partial = base/'cases/6-2'
            partial.mkdir()
            with sqlite3.connect(partial/'proofs.sqlite') as db:
                db.execute('create table cases(j integer primary key, status text)')
                db.executemany('insert into cases values (?,?)', [(-1,'timeout'),(0,'open'),(2,'timeout'),(4,'certified')])
            (partial/'imported').touch()
            r = estimate(base,t+1)
            self.assertEqual((r['done'],r['pending'],r['basis']), (6,8,'proof-pass-32'))
            self.assertEqual(r['total']['median'],14)
            self.assertIsNone(r['finds'])


if __name__ == '__main__':
    unittest.main()
