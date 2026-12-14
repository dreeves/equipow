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


if __name__ == '__main__':
    unittest.main()
