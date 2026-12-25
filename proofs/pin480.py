"""Two conditional 480:13 exclusions by integer linear combinations.

Run python3 pin480.py beside pin480.json and pin480-84.json. Both instances
have |A f - b| <= e, f in {-1,1}^480. The first uses the archived prefix
A-45[836] of December 18. The second is unpriced row 2 (from zero) of
swift1212s6 receipt 66. It shares the first 103 coefficient rows and
allowances, with its own right side and 40 further rows.
No statement about coverage of the full search follows.
All arithmetic below is on Python integers. Each inequality allows equality.
"""
import json
from pathlib import Path


def row(a,b,e,u):
    assert len(a) == len(b) == len(e) == len(u) > 0
    assert all(type(x) is int for v in (b,e,u) for x in v) and min(e) >= 0
    w = [sum(x*y for x,y in zip(u,col)) for col in zip(*a,strict=True)]
    assert all(type(x) is int for x in w)
    return w, sum(x*y-abs(x)*z for x,y,z in zip(u,b,e))


def forced(a,b,e,u):
    w, target = row(a,b,e,u)
    slack = sum(map(abs,w)) - target
    assert slack >= 0
    # Reversing a maximizing sign loses 2 |w_i|. Ties remain possible.
    return {i:1 if x>0 else -1 for i,x in enumerate(w) if 2*abs(x)>slack}


def gap(a,b,e,u,pins):
    w, target = row(a,b,e,u)
    return target - sum(x*pins[j] if j in pins else abs(x) for j,x in enumerate(w))


def check(a,b,e,proof):
    if not __debug__:
        raise RuntimeError('assertions disabled')
    u,k,lo,hi = proof
    assert all(type(x) is int for r in a for x in r)
    pins = forced(a,b,e,u)
    assert type(k) is int and 0 <= k < len(a[0])
    # The split itself covers both signs at k, even when u already forces one.
    pins.pop(k, None)
    left = gap(a,b,e,lo,{**pins,k:-1})
    right = gap(a,b,e,hi,{**pins,k:1})
    assert min(left,right) > 0
    return len(pins),left,right


def example():
    data = json.loads(Path(__file__).with_suffix('.json').read_bytes())
    a = data['A']
    assert len(a) == 103 and all(len(r) == 480 for r in a)
    return a,data['b'],data['e'],data['proof']


def later():
    data = json.loads(Path(__file__).with_name('pin480-84.json').read_bytes())
    a,_,e,_ = example()
    a += data['extra']
    assert len(a) == 143 and all(len(r) == 480 for r in a)
    return a,data['b'],e+data['e'],data['prices']


def propagate(a,b,e,proof):
    """Substitute forced signs into every row, removing their columns."""
    if not __debug__:
        raise RuntimeError('assertions disabled')
    assert proof and all(type(x) is int for r in a for x in r)
    counts = []
    for u in proof[:-1]:
        fixed = forced(a,b,e,u)
        assert fixed
        counts.append(len(fixed))
        b = [y-sum(r[i]*s for i,s in fixed.items()) for y,r in zip(b,a,strict=True)]
        a = [[x for i,x in enumerate(r) if i not in fixed] for r in a]
    margin = gap(a,b,e,proof[-1],{})
    assert margin > 0
    return counts,margin


if __name__ == '__main__':
    print(check(*example()))
    print(propagate(*later()))
