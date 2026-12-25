"""Render processed cases, their verdicts and the separate time forecast."""
import copy
import unittest
from unittest.mock import patch
import quals_searches_page as page


def queue():
    r = copy.deepcopy(page.TREE)
    r.update(basis='proof-queue', work=dict(unit='cases',done=586075,rate=.545995,
             total=page.band(784986,784986,784986),
             queue=dict(measured=2.887053,seconds=3600.21,certified=584253,
                        unresolved=1822,unstarted=121044,pending=198911,reports=False)))
    r['odds'].update(exists=[],finds=[])
    r['pending'][-1][-1] = 198911
    r['cpu'][-1][3:] = [.6765,.2775,.046]
    return r


def render(width):
    proof = queue()
    flat = queue()
    flat['search'] = 'flat'
    flat['work']['queue'].update(measured=0, reports=True, unresolved=0, certified=586075, unstarted=0)
    flat['cpu'][-1][3:] = [.334,.333,.333]
    short = queue()
    short['search'] = 'short'
    short['work']['queue'].update(measured=None,seconds=None)
    short['work']['queue'].update(pending=0,unstarted=0)
    short['work']['rate'] = 1
    short['to_go'] = page.band(0,0,0)
    short['pending'][-1][-1] = 0
    short['odds'].update(exists=[[page.MADE,short['so_far'],1]],finds=[[page.MADE,short['so_far'],0]])
    short['cpu'][-1][3:] = [.999,-.009,.010]
    marker = "        label: q('[data-program]').textContent,"
    read = r"""
        facts: Object.fromEntries(['bar-done','bar-range','certified','unresolved','prior-note'].map(k =>
                  [k, shown(q('[data-'+k+']')) ? q('[data-'+k+']').textContent.trim() : null])),
        hits: q('[data-attempt-count="found"]').textContent,
        cpuPercents: [...box.querySelectorAll('[data-cpu-share]')].map(e=>parseInt(e.textContent)),
"""
    assert page.HARNESS.count(marker)==1
    with patch.object(page,'HARNESS',page.HARNESS.replace(marker,read+marker)):
        return page.render(width,dict(page.SEARCHES,runs=[proof,flat,short,page.TREE]))


class QueuePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observations = [render(w) for w in (390,1280)]

    def test_case_counts_and_verdicts_stand_alone_in_the_caption_and_brief(self):
        # Dreeves, Dec 24. A positive, zero or missing sample used to insert
        # a parenthetical with two rates between the processed count and total.
        for r in self.observations:
            proof,flat,short,other = r['boxes']
            for box,certified,unresolved in ((proof,'584,253','1,822'),(flat,'586,075','0'),(short,'584,253','1,822')):
                fields = ['bar-done','bar-range','certified','unresolved']
                counts = ['586,075','784,986',certified,unresolved]
                self.assertEqual([box['facts'][k] for k in fields],counts)
                self.assertEqual(page.numbers(box['caption']),counts)
                self.assertNotIn('(',box['caption'])
                self.assertIn(box['caption'],r['briefs'])
            self.assertEqual(short['now'],'1')
            self.assertIsNone(other['facts']['certified'])

    def test_missing_reporting_and_unmodelled_odds_are_not_observed_zero_or_a_posterior(self):
        for r in self.observations:
            proof,flat,short,other = r['boxes']
            self.assertEqual((proof['prior'],proof['now'],proof['hits']),('0.5','—','—'))
            self.assertTrue(proof['facts']['prior-note'])
            self.assertFalse(proof['parts']['odds'])
            self.assertEqual(flat['hits'],'0')
            self.assertEqual(other['now'],'0.48')
            self.assertIsNone(other['facts']['prior-note'])

    def test_whole_cpu_shares_partition_capacity_even_with_sample_skew(self):
        for r in self.observations:
            for box in r['boxes']:
                shares = box['cpuPercents']
                self.assertEqual(sum(shares),100)
                self.assertGreaterEqual(min(shares),0)
            self.assertEqual(r['boxes'][0]['cpuPercents'],[68,28,4])
            self.assertEqual(r['boxes'][-1]['cpuPercents'],[70,20,10])
        self.assertLessEqual(self.observations[0]['width'],390)



class QueuePlots(unittest.TestCase):
    """Four days of history and sixty ahead used to leave just 6% for all observations."""
    @classmethod
    def setUpClass(cls):
        runs = []
        for name, rate in [('a', 100), ('b', 0), ('c', None), ('d', 5)]:
            r = queue()
            day = 86400
            r.update(search=name, so_far=4*day, rates=[], to_go=page.band(60*day, 50*day, 70*day))
            r['work'].update(done=48000, total=page.band(72000,72000,72000), rate=24000/(60*day))
            r['work']['queue'].update(measured=None if rate is None else rate/3600,
                seconds=None if rate is None else 3600, pending=24000, certified=48000, unresolved=0, unstarted=0)
            r['etas'] = [[page.MADE+(i-4)*day, i*day, 60*day, 50*day, 70*day] for i in (0,2,4)]
            r['pending'] = [[t,x,72000-i*24000] for i,(t,x,*_) in enumerate(r['etas'])]
            r['finished'] = [[t,x,72000-y] for t,x,y in r['pending']]
            r['cpu'] = [[0,48,page.MADE-2*day,.5,.4,.1], [48,96,page.MADE,.6,.3,.1]]
            runs.append(r)
        mark = '    result.width = document.documentElement.scrollWidth;'
        extra = r"""
    const attr = (e, a) => +e.getAttribute(a);
    const ahead = box.querySelector('[data-ahead]');
    const mid = (attr(ahead, 'x1') + attr(ahead, 'x2')) / 2;
    result.mid = hover('.progress-eta', mid);
    result.plots = [...section.querySelectorAll('.progress-runs .progress-run')].map(b => ({
      markers: [...b.querySelectorAll('.progress-eta .queue-pivot,.progress-pending .queue-pivot,.progress-cpu .queue-pivot')].map(l => attr(l,'x1')),
      tip: b.querySelector('.progress-eta [data-stamp]').dataset.time
    }));
    hover('.progress-eta', mid);
    result.midTime = +box.querySelector('.progress-eta [data-stamp]').dataset.time;
"""
        assert page.HARNESS.count(mark) == 1
        with patch.object(page,'HARNESS',page.HARNESS.replace(mark,extra+mark)):
            cls.observations = [page.render(w,dict(page.SEARCHES,runs=runs)) for w in (390,1280)]

    def test_history_and_forecast_share_the_plot_and_hover_keeps_calendar_time(self):
        for r in self.observations:
            l, end = r['span']['axes']['eta']
            x = (l+end)/2
            for i, v in enumerate(r['etaXs'][0]):
                self.assertAlmostEqual(v, l+(x-l)*i/2, delta=.02)
            self.assertEqual(len(r['plots'][0]['markers']), 3)
            for mark in r['plots'][0]['markers']:
                self.assertAlmostEqual(mark, x, delta=.02)
            self.assertAlmostEqual(r['midTime'], page.MADE+30*86400, delta=18000)
            self.assertLessEqual(abs(r['mid']['cross']-(x+end)/2),1.1)
        self.assertLessEqual(self.observations[0]['width'], 390)

if __name__ == '__main__':
    unittest.main()
