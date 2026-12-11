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
        for latest in ('proof-pass-32','deadline','masks'):
            record = [START,row(110,'lindy'),row(120,'proof-pass-36'),row(130,latest),row(140,latest)]
            e = watch.entry(('s','480:13'),[record],{17:('S',0),18:('S',0)},145,[])
            for series in ('etas','finished','pending'):
                self.assertEqual([r[0] for r in e[series]], [130,140], (latest,series))
            self.assertEqual(len(e['odds']['exists']),4)


if __name__ == '__main__':
    unittest.main()
