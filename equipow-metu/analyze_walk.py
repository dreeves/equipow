"""Summaries of the sampled-walk JSON files written by walk480.run_key."""
import json, sys, numpy as np
def summarize(path, out=print):
    d = json.load(open(path)); out('== %s  key %s  M=%d' % (d['name'], {k: v for k, v in d['key'].items() if k in ('7', '11', '13')}, d['M']))
    est = np.array(d['est']); pr = d.get('prime', d.get('primes'))
    out('stages done %d; sum over stages of est |F_k| = %.3g; peak %.3g at stage %d' % (len(est), est.sum(), est.max(), int(est.argmax())+1))
    for p in sorted(set(pr[:len(est)]), key=lambda x: pr.index(x)):
        idx = [i for i in range(len(est)) if pr[i] == p]
        out('  group %s: stages %d-%d, sum %.3g (%.0f%%), end %.3g' % (p, idx[0]+1, idx[-1]+1, est[idx].sum(), 100*est[idx].sum()/est.sum(), est[idx[-1]]))
    out('  est |F_k| by stage: ' + ' '.join('%.3g' % x for x in est))
    out('  stage  |F_k|     n   G-mass (q10 q50 q90)   H-mass (q10 q50 q90)   total (q10 q50 q90)   share of rows with total <= 235, 230, 220   survive caps')
    for s in sorted(d['analysis'], key=int):
        a = d['analysis'][s]
        if 'error' in a: out('  %s: ERROR' % s); continue
        if a.get('kind') != 'mass': a = a.get('mass', a)
        rows = a.get('rows', [])
        if not rows: continue
        mG = np.array([r['mG'] for r in rows]); mH = np.array([r['mH'] for r in rows]); mT = np.array([r['mT'] for r in rows])
        sv = np.array([r['surv'] for r in rows], float).mean(axis=0) if rows and 'surv' in rows[0] else []
        k = int(s); e = est[k-1] if k >= 1 and k <= len(est) else float('nan')
        q = lambda v: '%5.1f %5.1f %5.1f' % tuple(np.percentile(v, [10, 50, 90]))
        out('  %5d  %8.3g %4d   %s      %s      %s      %.2f %.2f %.2f      %s' % (k, e, len(rows), q(mG), q(mH), q(mT), (mT <= 235).mean(), (mT <= 230).mean(), (mT <= 220).mean(), ' '.join('%.2f' % x for x in sv)))
    return d
if __name__ == '__main__':
    for p in sys.argv[1:]: summarize(p)
