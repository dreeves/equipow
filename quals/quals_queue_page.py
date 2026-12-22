"""Render the split between a forecast, measured throughput and actual exclusions."""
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
        facts: Object.fromEntries(['measured','minutes','certified','unresolved','unstarted',
                  'work-rate','estimate-note','prior-note'].map(k =>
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

    def test_both_rates_and_the_verdict_breakdown_are_visible_in_the_brief_too(self):
        for r in self.observations:
            proof,flat,short,other = r['boxes']
            facts = proof['facts']
            for k,value in [('measured','2.89'),('minutes','60'),('work-rate','0.546'),
                            ('certified','584,253'),('unresolved','1,822'),('unstarted','121,044')]:
                self.assertEqual(facts[k],value,k)
            self.assertTrue(facts['estimate-note'])
            self.assertTrue(all(any(x in line for line in r['briefs'])
                                for x in ('2.89','0.546','584,253','1,822')))
            self.assertEqual(flat['facts']['measured'],'0')
            self.assertEqual(flat['facts']['unresolved'],'0')
            self.assertEqual(short['facts']['measured'],'—')
            self.assertEqual(short['facts']['work-rate'],'—')
            self.assertEqual(short['now'],'1')
            self.assertIsNone(other['facts']['certified'])
            self.assertIsNone(other['facts']['estimate-note'])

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
      lines: Object.fromEntries([...b.querySelectorAll('line[data-pace]')].map(l =>
        [l.dataset.pace, ['x1','y1','x2','y2'].map(a => attr(l,a))])),
      markers: [...b.querySelectorAll('.progress-eta .queue-pivot,.progress-pending .queue-pivot,.progress-cpu .queue-pivot')].map(l => attr(l,'x1')),
      rates: [...b.querySelectorAll('[data-hourly]')].map(e => e.textContent),
      axis: attr(b.querySelector('.progress-pending line.axis'), 'y1'),
      tip: b.querySelector('.progress-eta [data-stamp]').dataset.time,
      last: ['cx','cy'].map(a => attr(b.querySelector('.progress-pending circle.mark'),a))
    }));
    hover('.progress-eta', mid);
    result.midTime = +box.querySelector('.progress-eta [data-stamp]').dataset.time;
    const projection = () => Object.fromEntries([...box.querySelectorAll('[data-projection]')]
      .map(e => [e.dataset.projection, e.textContent]));
    const pending = box.querySelector('.progress-pending svg'), bounds = pending.getBoundingClientRect();
    result.before = projection();
    for (const name of ['pending','eta']) {
      const svg = box.querySelector('.progress-'+name+' svg');
      svg.dispatchEvent(new MouseEvent('mousemove', {clientX: bounds.left+mid, bubbles: true}));
      result[name+'Projection'] = projection();
      result[name+'Time'] = +pending.querySelector('[data-stamp]').dataset.time;
      svg.dispatchEvent(new MouseEvent('mouseleave', {bubbles: true}));
    }
    result.after = projection();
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

    def test_hover_in_the_future_reads_both_scenarios_then_restores_the_observation(self):
        for r in self.observations:
            self.assertEqual(r['before'],r['after'])
            self.assertFalse(any(r['after'].values()))
            for name in ('pending','eta'):
                self.assertAlmostEqual(r[name+'Time'],page.MADE+30*86400,delta=18000)
                values = r[name+'Projection']
                self.assertEqual(values['recent'],'0')
                expected = 24000 * (1 - (r[name+'Time']-page.MADE)/(60*86400))
                self.assertAlmostEqual(float(values['forecast'].replace(',','')),expected,delta=.51)

    def test_projections_start_at_the_observation_and_stop_at_zero_or_the_horizon(self):
        for r in self.observations:
            fast,flat,short,slow = r['plots']
            end = r['span']['axes']['eta'][1]
            x,y = fast['last']
            for p in r['plots']:
                self.assertEqual(p['lines']['forecast'], [x,y,end,p['axis']])
            self.assertEqual(fast['lines']['recent'][:2],[x,y])
            self.assertAlmostEqual(fast['lines']['recent'][2], x+(end-x)/6, delta=.02)
            self.assertEqual(fast['lines']['recent'][3],fast['axis'])
            self.assertEqual(flat['lines']['recent'],[x,y,end,y])
            self.assertNotIn('recent', short['lines'])
            self.assertAlmostEqual(slow['lines']['recent'][3], y+.3*(slow['axis']-y), delta=.02)
            self.assertCountEqual(fast['rates'],['100','16.7'])

if __name__ == '__main__':
    unittest.main()
