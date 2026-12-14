"""Recorded proof progress, independent of the cost forecast."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'searchwatch'))
import watch
import track
from quals_watch import start, estimate, end


def row(t, count, **more):
    return dict(estimate(t, count, 10000, 1000, exists=.5, basis='proof-queue',
                         unit='cases', rate=.7, pending=10000-count, finished=count),
                total=dict.fromkeys(('median','lo','hi'),10000), **more)


def worker(name, t, pid):
    return start(name,'formtree','480:13',t,pid)


def entry(*records):
    return watch.entry(('formtree','480:13'),list(records),{17:('S',0)},5200,[])


class QueueDisplay(unittest.TestCase):
    def test_one_queue_can_have_old_and_detailed_estimates(self):
        # Previously the exact record format rejected the three new counts.
        a = row(1000, 1000)
        b = row(5100, 8100, certified=8000, unresolved=100, unstarted=1800)
        r = [worker('q',800,17),a,b]
        self.assertEqual(track.checked(r),r)
        e = entry(r)
        self.assertEqual(e['work']['rate'],.7)
        q = e['work']['queue']
        self.assertEqual([q[k] for k in ('certified','unresolved','unstarted')],[8000,100,1800])
        self.assertFalse(q['reports'])
        self.assertEqual(e['odds']['prior'],.5)
        self.assertEqual(e['odds']['exists'],[])
        self.assertEqual(e['odds']['finds'],[])
        self.assertEqual(e['pending'][-1][2],1900)

    def test_only_a_complete_consistent_breakdown_is_accepted(self):
        a = row(1000,9000,certified=8500,unresolved=500,unstarted=700)
        r = [worker('q',800,17),a]
        self.assertEqual(track.checked(r),r)
        for change in [dict(certified=8501),dict(unresolved=-1,certified=9001),
                       dict(unstarted=1001),dict(unstarted=True),dict(unstarted=1.5),
                       dict(unresolved=None),dict(basis='masks'),dict(unit='nodes'),
                       dict(typo=1),dict(finished=8000),dict(pending=900)]:
            with self.assertRaises(AssertionError):
                track.checked([r[0],dict(a,**change)])
        for field in ('certified','unresolved','unstarted'):
            with self.assertRaises(AssertionError):
                track.checked([r[0],{k:v for k,v in a.items() if k!=field}])

    def test_rate_uses_one_shared_active_clock_even_across_a_restart(self):
        # 1100..2300 + 2700..5100 = 3600 s. Two workers share one counter.
        a = [worker('a',1000,16),row(1100,100),row(1110,150),end(2300)]
        b = [worker('b',2700,17),row(3000,900),row(5100,7300)]
        c = [worker('c',3000,18),row(5099,7299),end(5101)]
        e = entry(a,b,c)
        q = e['work']['queue']
        self.assertEqual((q['measured'],q['seconds']),(2,3600))
        self.assertNotIn('certified',q)
        self.assertEqual(e['work']['rate'],.7)

    def test_short_history_is_missing_but_measured_zero_is_real(self):
        a = [worker('a',800,17),row(1000,20),row(5100,20)]
        a[0]['found'] = '/nonexistent/unused'
        a[1]['basis'] = 'proof-pass-36'
        self.assertIsNone(entry(a)['work']['queue']['measured'])
        a.insert(2,row(1500,20))
        self.assertEqual(entry(a)['work']['queue']['measured'],0)
        self.assertTrue(entry(a)['work']['queue']['reports'])

    def test_earlier_observations_are_not_independent_worker_progress(self):
        # Thinning for a plot can discard the exact anchor of the last hour.
        a = [worker('q',500,17)] + [row(t,t) for t in range(600,5101)]
        self.assertEqual(entry(a)['work']['queue']['measured'],1)
        a[-1].update(exists=1,finds=0,pending=0,rate=1,to_go=dict.fromkeys(('lo','median','hi'),0))
        e = entry(a)
        self.assertEqual(e['odds']['exists'][-1][-1],1)
        self.assertEqual(e['odds']['finds'][-1][-1],0)

    def test_prior_alone_does_not_erase_a_real_probability_model(self):
        a = [worker('q',800,17),row(1000,100),row(5100,110)]
        a[-1].update(basis='formtree',unit='nodes',finds=.5)
        e = entry(a)
        self.assertNotIn('queue',e['work'])
        self.assertEqual(len(e['odds']['exists']),2)
        self.assertEqual(e['odds']['finds'][-1][-1],.5)

    def test_serving_the_last_case_neither_proves_absence_nor_predicts_another_case_per_second(self):
        # The scheduler encodes zero remaining work with a placeholder positive rate.
        r = row(5100,10000,certified=9900,unresolved=100,unstarted=0)
        r.update(finds=0,rate=1,to_go=dict.fromkeys(('lo','median','hi'),0))
        e = entry([worker('q',1000,17),r])
        self.assertEqual(e['odds']['exists'],[])
        self.assertEqual(e['odds']['finds'],[])
        self.assertEqual(e['work']['queue']['pending'],0)
        r.update(exists=1,done=9900,finished=9900,certified=9800)
        self.assertEqual(entry([worker('q',1000,17),r])['work']['queue']['pending'],0)


if __name__ == '__main__':
    unittest.main()
