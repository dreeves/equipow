"""Quals for selecting a campaign's forecast on its existing tracker and dashboard."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'searchwatch'))
import lindy
import track
import watch

START = dict(event='start', name='r', search='s', target='480:13', command='job', estimator='lindy.py',
             cwd='/', pid=17, tracker=18, adopted=False, found=None, time=100)


class RelayCapacity(unittest.TestCase):
    def test_only_running_proof_slots_and_published_handoffs_supply_capacity(self):
        from campaign_eta import proof_slots
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            # Two slots prove now, one timed search will hand off in 80 seconds,
            # and one is finishing its last operation after its cutoff.
            slots = {str(i): dict(run=name, state=state) for i, (name, state) in enumerate([
                ('mixed480-13-a','running'), ('mixed480-13-b','running'),
                ('timed','running'), ('overdue','running'), ('unbudgeted','running'),
                ('mixed480-13-c','paused'), ('frozen','frozen')])}
            (folder/'relay-status.json').write_text(json.dumps(dict(slots=slots)))
            for name, basis, seconds in [('timed','deadline',100), ('overdue','deadline',10),
                                         ('unbudgeted','lindy',1)]:
                estimate = dict(event='estimate', time=100, basis=basis, to_go={'median':seconds})
                future = dict(estimate, time=130, basis='lindy')
                (folder/f'{name}.jsonl').write_text(json.dumps(estimate)+'\n'+json.dumps(future)+'\n')
            with patch.object(track, 'RUNS', tmp):
                self.assertEqual(sorted(proof_slots(folder, 120)), [0, 0, 0, 80])


class Forecast(unittest.TestCase):
    def test_a_running_lindy_tracker_can_activate_a_measured_forecast_without_rewriting_its_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'r.jsonl'
            config = Path(tmp)/'model.json'
            config.write_text(json.dumps(dict(method='proof-pass', directory='.')))
            old = dict(lindy.estimate(20), time=120)
            model = dict(event='model', path=str(config), sha256=hashlib.sha256(config.read_bytes()).hexdigest(), time=130)
            prefix = ''.join(json.dumps(v)+'\n' for v in (START, old, model))
            path.write_text(prefix)
            new = dict(lindy.estimate(42), basis='proof-pass-32', unit='cases')
            with patch('proof_pass_eta.estimate', return_value=new) as forecast:
                lindy.observe(path, 150)
            forecast.assert_called_once_with(Path(tmp), 150)
            self.assertTrue(path.read_text().startswith(prefix))
            self.assertEqual(track.checked(track.lines(path))[-1], dict(new, time=150))
            config.write_text(config.read_text()+' ')
            with self.assertRaises(AssertionError):
                lindy.observe(path, 160)
            self.assertEqual(len(track.lines(path)), 4)

    def test_only_current_milestone_forecasts_share_the_eta_and_case_graphs(self):
        def row(t, basis):
            return dict(lindy.estimate(t-100), time=t, basis=basis, finished=3, pending=7)
        for latest in ('proof-pass-32','deadline','masks','proof-queue'):
            record = [START,row(110,'lindy'),row(120,'proof-pass-36'),row(130,latest),row(140,latest)]
            e = watch.entry(('s','480:13'),[record],{17:('S',0),18:('S',0)},145,[])
            for series in ('etas','finished','pending'):
                self.assertEqual([r[0] for r in e[series]], [130,140], (latest,series))
            self.assertEqual(len(e['odds']['exists']),4)

    def test_falling_back_to_age_cannot_turn_a_finished_pass_into_a_whole_search_eta(self):
        bases = ['lindy','proof-pass-32','proof-queue','lindy']
        rows = [dict(lindy.estimate(t-100), time=t, basis=b) for t,b in zip(range(110,150,10),bases)]
        e = watch.entry(('s','480:13'), [[START,*rows]], {17:('S',0),18:('S',0)}, 145, [])
        self.assertEqual([r[0] for r in e['etas']], [110,140])
        self.assertEqual(len(e['odds']['exists']),4)


if __name__ == '__main__':
    unittest.main()
