#!/usr/bin/env python3
"""Quals for lattice_search.wl, the Mathematica version of Claude's lattice search, and for the section of index.html
that explains the search (Stan Wagon asked for both, 2026-10-14).  Run: python3 -B quals/quals_lattice_search.py
[name ...] (no arguments: all quals).

Each qual is a function q_*: a passing qual returns, a failing one raises.  Each qual's comment gives its replicata (the
setup) and expectata (what must happen); a failure's message or traceback gives the resultata (what happened instead).
The quals of the .wl run it with wolframscript, in one kernel for all of them (see run), and check what it returns by
independent routes: exact power sums here, brute force over every sign vector where that is small, and the counts
known from the literature.
"""
import sys
sys.dont_write_bytecode = True
import os, re, json, html, time, shutil, tempfile, itertools, traceback, subprocess
from fractions import Fraction
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository's root, above quals/
INDEX = os.path.join(HERE, 'index.html')
WL = os.path.join(HERE, 'proofs', 'lattice_search.wl')    # in proofs/ since [FAC] stage 3a (2026-10-31)
WL_URL = 'https://raw.githubusercontent.com/dreeves/equipow/main/proofs/lattice_search.wl'
# The calls the section lists, in its order, with what each returns: (call, number of sequences, complete).  Why each
# is right:
#   6, 2, 0: order 2 needs 4 | n; here the equations already have no integer solution (with a = 2y - 1 they ask that
#            y_0 + ... + y_5 = 3 and sum_i y_i (2i - 5) = 0, of opposite parities).
#   32, 5, 0: Thue-Morse and its negation (Thue-Morse is the only partition for k <= 5: Roth, Siegel and Vardy 1994;
#            Boyd 1997).
#   48, 6, 1: Table 5's p48 and its negation; q_wl_exhaustive_agrees_with_brute_force checks all 2^24.
#   64, 6, 0: Boyd's 3 partitions (2002), each as a sequence and its negation.
#   112, 7, -1: the order-7 partition of {0, ..., 111} is unique (the page's counts section), and Table 5's is
#            antisymmetric.
#   320, 11, -1: m*(320) = 9 (the new results' table).
#   96, 7, -1 and 144, 8, 1, pruned: one sequence each, as "Want" -> 1 asks (seeded, so the same every run).
CALLS = (('latticeSearch[6, 2, 0]', 0, True),
         ('latticeSearch[32, 5, 0, "Want" -> Infinity]', 2, True),
         ('latticeSearch[48, 6, 1, "Want" -> Infinity]', 2, True),
         ('latticeSearch[64, 6, 0, "Want" -> Infinity]', 6, True),
         ('latticeSearch[112, 7, -1, "Want" -> Infinity, "MaxNodes" -> 10^9]', 2, True),
         ('latticeSearch[320, 11, -1, "Want" -> Infinity]', 0, True),
         ('latticeSearch[96, 7, -1]', 1, False),
         ('latticeSearch[144, 8, 1, "Pruning" -> 0.1]', 1, False))
# Calls only the quals make: the exhaustive runs the brute force checks.
EXTRA = ('latticeSearch[16, 4, 0, "Want" -> Infinity]',)
# Known examples, as hex codes in the paper's Table 5 convention, with (n, order, symmetry): Table 5's p48 and p112, and
# Claude's p320 (index.html's remarks).
KNOWN = (('C27D8C', 48, 6, 1), ('A5994DB29B45A0', 112, 7, -1), ('B24B649ED92CD2C36496CB2DB6295D974138BA41', 320, 9, -1))
# The searches the section describes, with the lattice dimension it states: (length, d, how d comes about).  For a
# direct search d = h - floor(m/2), h = n/2 free signs; 336 has one more equation (the matching); 560's direct search
# would have had 275, and its search with residue sums fixed had 145 free signs under 16 equations; 800's (2026-10-17,
# scratch/est800/t800/go800f.py and mitm9.py) would have had 395 and had 133 free signs under 14 equations.
DIMS = ((144, 68, 72 - 8 // 2), (240, 115, 120 - 10 // 2), (320, 156, 160 - 9 // 2), (336, 163, 168 - 9 // 2 - 1),
        (432, 211, 216 - 11 // 2), (480, 234, 240 - 12 // 2), (560, 275, 280 - 10 // 2), (560, 129, 145 - 16),
        (800, 395, 400 - 11 // 2), (800, 119, 133 - 14))
RUNS = {}                                     # what run() returned, by its code, made once per process


def page(): return open(INDEX, encoding='utf-8').read()


def section():
    """The section's HTML, from <section class="lattice" to its </section>."""
    m = re.search(r'<section class="lattice" aria-labelledby="lattice-title">.*?</section>', page(), re.S)
    assert m, 'no <section class="lattice" aria-labelledby="lattice-title">'
    return m.group(0)


def order(f):
    """The order of f: how many of its power sums sum_i f_i i^k, k = 0, 1, ..., vanish, with positions from 0 and
    0^0 = 1, in exact integers."""
    k = 0
    while sum(x * i ** k for i, x in enumerate(f)) == 0: k += 1
    return k


def from_hex(hx, m):
    left = [1 if b == '1' else -1 for b in bin(int(hx, 16))[2:].zfill(4 * len(hx))]
    return left + [(-1) ** m * x for x in reversed(left)]


def script(*lines, timeout=3600):
    """wolframscript's run of a script of these lines (a temporary file, so each line is read only after the one before
    it ran: a single -code string is read whole, before a Get in it, which leaves its names in Global`)."""
    d = tempfile.mkdtemp(prefix='lattice-quals-')
    path = os.path.join(d, 'run.wls')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    p = subprocess.run(['wolframscript', '-file', path], capture_output=True, text=True, timeout=timeout)
    shutil.rmtree(d)
    assert 'not activated' not in p.stdout + p.stderr, seats()
    return p


def seats():
    """Why a kernel may not start: the license allows 6 kernels at once ($MaxLicenseProcesses, 2026-10-14), and every
    open session of an app with the Wolfram MCP server (Claude Code, Claude desktop, Codex) holds one.  The Wolfram
    kernels running, each with the app that started it."""
    ps = subprocess.run(['ps', '-axo', 'pid=,ppid=,lstart=,command='], capture_output=True, text=True).stdout
    rows = [l.split(None, 7) for l in ps.splitlines()]
    cmd = {r[0]: r[7] for r in rows if len(r) == 8}
    kernels = [r for r in rows if len(r) == 8 and re.match(r'/Applications/Wolfram\.app/Contents/MacOS/(wolfram|WolframKernel)\b', r[7])
               and 'playerpass' not in r[7]]
    listing = '\n'.join(f'  pid {r[0]}, started {" ".join(r[2:7])}, by {cmd.get(r[1], "?")[:90]}' for r in kernels)
    # TODO: failure message; says Mathematica would not start, probably because all 6 kernel seats are taken, lists the
    # Wolfram kernels running with the app that started each, and says to stop stale ones or close those apps' sessions
    return ('Claude: "Mathematica would not start: all 6 kernel seats may be taken. Kernels running:"\n' + listing +
            '\nClaude: "Stop stale ones, such as old MCP servers, with kill -KILL, or close their apps\' sessions."')


def run(code):
    """code's result in the Mathematica kernel, after Get[lattice_search.wl], as JSON: code must Print one JSON line
    last.  wolframscript runs once per distinct code."""
    if code not in RUNS:
        p = script(f'Get["{WL}"];', code)
        lines = p.stdout.strip().splitlines()
        assert p.returncode == 0 and lines and lines[-1].startswith(('[', '{')), (p.returncode, p.stdout[-3000:],
                                                                                   p.stderr[-3000:])
        RUNS[code] = json.loads(lines[-1])
    return RUNS[code]


def results():
    """{call: (sequences, sets, complete, dimension as text, trials, nodes, seconds)} for CALLS and EXTRA, from one
    kernel."""
    calls = [c for c, *_ in CALLS] + list(EXTRA)
    body = ', '.join(f'With[{{r = {c}}}, {{r["solutions"], r["sets"], r["complete"], ToString[r["dimension"]], '
                     f'r["trials"], r["nodes"], r["seconds"]}}]' for c in calls)
    out = run(f'Print[ExportString[{{{body}}}, "JSON", "Compact" -> True]]')
    assert len(out) == len(calls), out
    return dict(zip(calls, out))


# ---------------------------------------------------------------------------------------------------------------------
# The section of index.html
#
# Removed on 2026-11-09: q_section_follows_counts_and_precedes_progress, which held the section right after the one on
# partitions at powers of 2 (counts) and right before Search progress.  It had been red since 2026-11-03, when the
# pin-tree section went in between.  dreeves, 2026-11-09: "that sounds like a stupid qual, right? i might rearrange
# sections and there's no reason to cry wolf about that, is there?"  There is none: no style and no script depends on
# the order of the page's sections, and where they stand is his.  That the section is on the page is asserted by
# section(), which the quals below read.

def q_section_links_the_wl():
    # Replicata: the section's links, and the repository's files.
    # Expectata: one link to lattice_search.wl, at its raw GitHub address (as the page linked proof512.wl until 2026-11-20), and the
    # file is in the repository's working directory.
    links = re.findall(r'href="([^"]*lattice_search[^"]*)"', section())
    assert links == [WL_URL], links
    assert os.path.isfile(WL)


def q_lattice_search_explains_the_radius_at_first_use():
    # Replicata: start with the first explanation of the lattice search, before the worked example.
    # Expectata: it gives the required distance and links the example where the minimum exceeds it.
    # Resultata before: the explanation identified every shortest vector with a sign solution.
    intro = section().split('</blockquote>', 1)[0]
    assert r'\sqrt{h}' in intro and 'href="#lattice-radius"' in intro


def q_lattice_radius_distinguishes_an_empty_sign_search():
    # Replicata: recover the odd vector and the claimed minimum from the page, then check the symmetric
    # order-4 moment equations for every odd vector that could attain that minimum or improve on it.
    # Expectata: the published vector is shortest; no sign vector qualifies. At length 16 the same
    # equations do admit signs with squared norm h, including both orientations of Thue–Morse.
    from math import isqrt
    example = re.search(r'<div[^>]* id="lattice-radius"[^>]*>(.*?)</div>', section(), re.S)
    assert example, 'Missing the counterexample to unrestricted shortest-vector recovery.'
    example = example.group(1)
    n, m = (int(re.search(rf'\\\({key}=(\d+)\\\)', example).group(1)) for key in ('n', 'm'))
    vector = tuple(map(int, re.search(r'\\\(a=\(([-\d, ]+)\)\\\)', example).group(1).split(',')))
    minimum = int(re.search(r'\\\(\\lVert a\\rVert\^2=(\d+)\\\)', example).group(1))

    def moments(half):
        signs = half + half[::-1]
        return [sum(sign * i**k for i, sign in enumerate(signs)) for k in range(m)]

    h = n // 2
    assert (n, m) == (8, 4) and len(vector) == h and moments(vector) == [0] * m, vector
    bound = isqrt(minimum)
    odds = [i for i in range(-bound, bound + 1) if i % 2]
    shortest = min(sum(a*a for a in v) for v in itertools.product(odds, repeat=h) if not any(moments(v)))
    assert sum(a*a for a in vector) == shortest == minimum and minimum > h, (vector, minimum, shortest)
    assert all(any(moments(v)) for v in itertools.product((-1, 1), repeat=h))
    half = tuple((-1)**bin(i).count('1') for i in range(8))
    for control in (half, tuple(-v for v in half)):
        assert moments(control) == [0] * m and sum(a*a for a in control) == len(control), control


def call_items():
    """{call: what its item says after it} for the items of the section's list of calls (<ul class="calls">), each
    starting with its call in <code>, in the list's order."""
    items = re.findall(r'<li>(.*?)</li>', re.search(r'<ul class="calls">(.*?)</ul>', section(), re.S).group(1), re.S)
    found = [re.match(r'<code>(.*?)</code>(.*)', item, re.S) for item in items]
    assert all(found), items
    return {html.unescape(m.group(1)): m.group(2) for m in found}


def numbers(text):
    """The numbers that stand alone in text (HTML): outside its math, its codes and its tags, as whole tokens, a
    sentence's mark after one or not."""
    bare = re.sub(r'\\\(.*?\\\)|<code>.*?</code>|<[^>]+>', ' ', text, flags=re.S)
    return [int(t.rstrip('.,;:')) for t in bare.split() if t.rstrip('.,;:').isdigit()]


def q_section_lists_the_calls_and_their_results():
    # Replicata: the items of the section's list of calls (<ul class="calls">).
    # Expectata: one item per call of CALLS, in order: the call in <code>, then what it returned; where CALLS has
    # sequences for it, their number stands in the item, as a number alone.
    # Spec change (Claude, 2026-11-09; dreeves that day: "we need more quals for substantive things and fewer quals
    # enforcing words on the page", and "i stand by the point about quals enforcing specific prose on the page being
    # pretty useless"): until then each item had to read ": complete, " when its run is exhaustive, and then "no
    # sequences", "1 sequence" or "N sequences".  That the page calls an exhaustive run complete, and a run without
    # sequences so, is said in words alone and is no longer checked here; q_wl_calls_return_what_the_section_says
    # still holds CALLS itself to what lattice_search.wl returns.
    said = call_items()
    assert list(said) == [call for call, _, _ in CALLS], list(said)
    for call, count, _ in CALLS:
        assert count == 0 or count in numbers(said[call]), (call, count, said[call])


def q_section_states_the_dimensions():
    # Replicata: the items of the section's list of searches (<ul class="searches">), each starting with its length in
    # <b>.
    # Expectata: for each (length, d) of DIMS, an item starting with <b>length</b> says \(d = d\), and each d is the
    # count DIMS gives for it.
    items = re.findall(r'<li>(.*?)</li>', re.search(r'<ul class="searches">(.*?)</ul>', section(), re.S).group(1), re.S)
    for n, d, count in DIMS:
        assert d == count, (n, d, count)
        mine = [it for it in items if it.startswith(f'<b>{n}</b>')]
        assert len(mine) == 1 and f'\\(d = {d}\\)' in mine[0], (n, d, mine)


def q_order_one_returns_every_antisymmetric_sequence():
    # Replicata: request every order-1 antisymmetric sequence at lengths 2 and 4. The moment rows vanish
    # identically on this symmetry, so the integer kernel has full dimension.
    # Expectata: each possible first half occurs exactly once, and both enumerations finish.
    code = ('Print[ExportString[Table[CheckAbort[With[{r=latticeSearch[n,1,-1,"Want"->Infinity]},'
            '{r["solutions"],r["complete"]}],"aborted"],{n,{2,4}}],"JSON","Compact"->True]]')
    results = run(code)
    assert len(results) == 2, results
    for n, actual in zip((2, 4), results):
        sequences = [list(v) + [-a for a in reversed(v)] for v in itertools.product((-1, 1), repeat=n//2)]
        assert actual == [sorted(sequences), True], (n, actual)


def q_cut_off_search_is_not_complete():
    # Replicata: latticeSearch[112, 7, -1, "Want" -> Infinity, "MaxNodes" -> 10^6, "TimeLimit" -> 1], an unpruned
    # search of a tree of 285 million nodes that holds 2 sequences (CALLS), cut off.
    # Expectata: every trial stops at 10^6 nodes, and "complete" is False, so an empty list from a cut-off search does
    # not read as proof that there are none (Stan Wagon read an empty result at 240, order 10, as "no solution",
    # 2026-10-16).
    call = 'latticeSearch[112, 7, -1, "Want" -> Infinity, "MaxNodes" -> 10^6, "TimeLimit" -> 1]'
    comp, trials, nodes = run(f'With[{{r = {call}}}, Print[ExportString[{{r["complete"], r["trials"], r["nodes"]}}, '
                              f'"JSON", "Compact" -> True]]]')
    assert comp is False and trials >= 1 and nodes == trials * 10 ** 6, (comp, trials, nodes)


# ---------------------------------------------------------------------------------------------------------------------
# lattice_search.wl

def q_wl_calls_return_what_the_section_says():
    # Replicata: each call of CALLS, in one Mathematica kernel.
    # Expectata: as many distinct sequences as CALLS says, "complete" as CALLS says, and the dimension
    # Missing[NoIntegerSolution] exactly for 6, 2, 0, a number for the others; the run at 320 ends after at most 100
    # nodes, as the section says ("after a few nodes"), and the run at 112 after 285 million, rounded (seeded, so the
    # same every run of one Mathematica version).
    R = results()
    assert R['latticeSearch[320, 11, -1, "Want" -> Infinity]'][5] <= 100, R['latticeSearch[320, 11, -1, "Want" -> Infinity]'][5]
    n112 = R['latticeSearch[112, 7, -1, "Want" -> Infinity, "MaxNodes" -> 10^9]'][5]
    # (the 285 as a number alone in the call's item; the words "285 million nodes" until 2026-11-09)
    assert round(n112 / 10 ** 6) == 285 and 285 in numbers(call_items()['latticeSearch[112, 7, -1, "Want" -> Infinity, "MaxNodes" -> 10^9]']), n112
    for call, count, complete in CALLS:
        sols, sets, comp, dim, trials, nodes, secs = R[call]
        assert len(sols) == count and len({tuple(f) for f in sols}) == count, (call, len(sols))
        assert comp is complete, (call, comp)
        assert (dim == 'Missing[NoIntegerSolution]') == (call == 'latticeSearch[6, 2, 0]'), (call, dim)
        assert dim == 'Missing[NoIntegerSolution]' or int(dim) >= 1, (call, dim)


def q_wl_sequences_check_out():
    # Replicata: every sequence the calls of CALLS and EXTRA return, and their "sets".
    # Expectata: each is a list of n signs +1 and -1, has the symmetry asked for, and has order at least m by exact
    # power sums here; its set is the half of {0, ..., n - 1} where it has the sign it has at 0; and the set a complete
    # run returns is closed under negation (a sequence and its negation have the same order).
    R = results()
    for call, (sols, sets, comp, *_) in R.items():
        assert sets == [[i for i, x in enumerate(f) if x == f[0]] for f in sols], call
        n, m, s = (int(x) for x in re.match(r'latticeSearch\[(\d+), (\d+), (-?\d+)', call).groups())
        for f in sols:
            assert len(f) == n and set(f) <= {1, -1}, (call, f)
            assert s == 0 or f == [s * x for x in reversed(f)], (call, f)
            assert order(f) >= m, (call, order(f))
        if comp: assert {tuple(-x for x in f) for f in sols} == {tuple(f) for f in sols}, call


def q_wl_exhaustive_agrees_with_brute_force():
    # Replicata: the complete runs at 16, 4, 0 (EXTRA) and 48, 6, 1; and every sign vector of length 16, and every
    # symmetric one of length 48 (2^24 left halves), tested here with exact integer power sums.
    # Expectata: the runs return exactly the sequences of order at least 4 and 6 that the brute force finds: Thue-Morse
    # and its negation at 16; Table 5's p48 and its negation at 48.
    R = results()
    brute16 = {f for f in itertools.product((1, -1), repeat=16) if order(f) >= 4}
    assert {tuple(f) for f in R['latticeSearch[16, 4, 0, "Want" -> Infinity]'][0]} == brute16, brute16
    tm = tuple((-1) ** bin(i).count('1') for i in range(16))
    assert brute16 == {tm, tuple(-x for x in tm)}
    x = np.arange(24, dtype=np.int64)
    Wf = np.stack([x ** k + (47 - x) ** k for k in range(6)])   # f = (a, a reversed): sum_j f_j j^k = a . Wf[k]
    assert int(Wf.max()) < 2 ** 40
    low = ((np.arange(2 ** 12, dtype=np.int64)[:, None] >> np.arange(12)[None, :]) & 1) * 2 - 1
    brute48 = set()
    for high in low:                                            # the 2^24 left halves, 2^12 at a time
        halves = np.concatenate([np.broadcast_to(high, (2 ** 12, 12)), low], axis=1)
        brute48 |= {tuple(a + a[::-1]) for a in halves[np.all(halves @ Wf.T == 0, axis=1)].tolist()}
    assert all(order(f) >= 6 for f in brute48)
    assert {tuple(f) for f in R['latticeSearch[48, 6, 1, "Want" -> Infinity]'][0]} == brute48, len(brute48)
    p48 = tuple(from_hex('C27D8C', 6))
    assert brute48 == {p48, tuple(-v for v in p48)}


def q_wl_known_examples_lie_in_the_coset():
    # Replicata: latticeSystem for each example of KNOWN (n, its order, its symmetry): its P, the basis B of 2K and t.
    # Expectata: the example's free signs a (its first n/2) satisfy P.a == f, and a - t is an integer combination of
    # the rows of B (solved here in exact rationals): the example is one of the vectors the enumeration looks for.
    calls = [f'latticeSystem[{n}, {m}, {s}]' for _, n, m, s in KNOWN]
    body = ', '.join(f'With[{{y = {c}}}, {{y["P"], y["B"], y["t"]}}]' for c in calls)
    out = run(f'Print[ExportString[{{{body}}}, "JSON", "Compact" -> True]]')
    for (hx, n, m, s), (P, B, t) in zip(KNOWN, out):
        f = from_hex(hx, m)
        assert order(f) == m, (n, order(f))
        a = f[:n // 2]
        assert [sum(r * x for r, x in zip(row, a)) for row in P] == f, n
        G = [[Fraction(sum(u * v for u, v in zip(b1, b2))) for b2 in B] for b1 in B]
        rhs = [Fraction(sum(u * (ai - ti) for u, ai, ti in zip(b, a, t))) for b in B]
        c = solve(G, rhs)
        assert all(x.denominator == 1 for x in c), n
        assert [ti + sum(int(ck) * b[j] for ck, b in zip(c, B)) for j, ti in enumerate(t)] == a, n


def solve(G, b):
    """The solution of the square system G.x == b, exactly (Gauss-Jordan over Fractions)."""
    k = len(G)
    A = [row[:] + [y] for row, y in zip(G, b)]
    for c in range(k):
        p = next(i for i in range(c, k) if A[i][c] != 0)
        A[c], A[p] = A[p], A[c]
        A[c] = [x / A[c][c] for x in A[c]]
        for i in range(k):
            if i != c and A[i][c] != 0: A[i] = [x - A[i][c] * y for x, y in zip(A[i], A[c])]
    return [A[i][k] for i in range(k)]


def q_wl_exports_only_its_two_functions():
    # Replicata: Names["LatticeSearch`*"] after Get[lattice_search.wl], and Stan's package's order[A_] defined first.
    # Expectata: the context exports latticeSearch and latticeSystem only, and a Global` order defined before Get still
    # gives its own answer afterwards (the .wl's helpers live in LatticeSearch`Private`).
    p = script('order[A_] := "stan";', f'Get["{WL}"];',
               'Print[ExportString[{Sort[Names["LatticeSearch`*"]], order[{0, 3}]}, "JSON", "Compact" -> True]]',
               timeout=600)
    lines = p.stdout.strip().splitlines()
    assert p.returncode == 0 and lines, (p.returncode, p.stdout[-3000:], p.stderr[-3000:])
    assert json.loads(lines[-1]) == [['latticeSearch', 'latticeSystem'], 'stan'], lines[-1]


def q_wl_fails_loudly():
    # Replicata: latticeSearch[7, 3, 0] (an odd length) in Mathematica, inside CheckAbort.
    # Expectata: it aborts, after the message latticeSearch::fail naming the check that failed, instead of returning
    # anything.
    p = script(f'Get["{WL}"];', 'Print[CheckAbort[latticeSearch[7, 3, 0], "aborted"]]', timeout=600)
    out = re.sub(r'\s+', ' ', p.stdout + p.stderr)
    assert 'latticeSearch::fail: Check failed: n is even, m >= 1, and s is -1, 0 or 1' in out, out
    assert p.stdout.strip().splitlines()[-1] == 'aborted', p.stdout


def main():
    names = sys.argv[1:] or [n for n in globals() if n.startswith('q_')]
    failed = 0
    for n in names:
        t0, c0 = time.time(), time.process_time()
        try:
            globals()[n]()
            # TODO: runner line; says the named qual passed, with its seconds and this process's CPU seconds
            print(f'Claude: "PASSED" {n} ({time.time() - t0:.1f} s, {time.process_time() - c0:.1f} CPU s)', flush=True)
        except Exception:
            failed += 1
            # TODO: runner line; says the named qual failed, with its seconds and this process's CPU seconds, followed by the traceback
            print(f'Claude: "FAILED" {n} ({time.time() - t0:.1f} s, {time.process_time() - c0:.1f} CPU s)\n' + traceback.format_exc(), flush=True)
    # TODO: runner summary; says how many quals passed out of how many
    print(f'Claude: "{len(names) - failed} of {len(names)} passed"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
