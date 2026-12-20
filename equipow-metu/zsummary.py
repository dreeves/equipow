import json, sys, numpy as np
from collections import Counter
def zsum(path):
    d=json.load(open(path)); a16=d['analysis']['16']
    if 'error' in a16: print(a16['error']); return
    z=a16['z']; rows=z['rows']
    print('==',d['name'],': rows analysed',len(rows),' of sample',z['nsample'])
    nA=np.array([r['nA'] for r in rows]); print('|A(b)| distribution:',sorted(Counter(nA.tolist()).items()))
    print('E[1/|A(b)|] = %.3f  -> |F_16| / |proj_H F_16| ~ %.2f ; mean |A| over sampled rows %.1f'%((1/nA).mean(), 1/(1/nA).mean(), nA.mean()))
    sa=np.array([sum(abs(x) for x in r['a']) for r in rows]); print('sum|a| quantiles (0,10,50,90,100):',np.percentile(sa,[0,10,50,90,100]))
    for nm in ('mGa','mHb','mG','mH','mT'):
        v=np.array([r[nm] for r in rows]); print('%4s q0 q10 q50 q90 q100: '%nm, np.round(np.percentile(v,[0,10,50,90,100]),1))
    gap=np.array([r['mT']-r['mGa']-r['mHb'] for r in rows]); print('conflict term mT - mGa - mHb:',np.round(np.percentile(gap,[0,10,50,90,100]),1))
    BG=np.array([240-r['mH'] for r in rows]); print('G budget 240 - mH(joint):',np.round(np.percentile(BG,[0,10,50,90,100]),1),'  excess over sum|a|:',np.round(np.percentile(BG-sa,[0,10,50,90,100]),1))
    cr=z['cross']; feas=np.array([c['feas'] for c in cr]); print('crossed pairs LP-feasible: %d of %d'%(feas.sum(),len(cr)))
    s=np.array([c['mGa']+c['mHb'] for c in cr])
    if (~feas).any(): print('  infeasible crossed pairs with mGa+mHb <= 240: %d of %d'%(((s<=240)&(~feas)).sum(),(~feas).sum()))
    ab=z['allab']; print('distinct a in sample: %d of %d; distinct b: %d; rows with a=0: %d'%(len(set(tuple(x[0]) for x in ab)),len(ab),len(set(tuple(x[1]) for x in ab)),sum(1 for x in ab if not any(x[0]))))
    return d
if __name__=='__main__':
    for p in sys.argv[1:]: zsum(p)
