#!/usr/bin/env python3
"""Fable 5.2's quals for the tracked searches' boxes in index.html's section "Search progress", in the real page in
headless Chrome (2026-11-11; dreeves: "sounds like obviously yes, that we want to see different searches on the same
cell separately", "what happened to the probability graph?", "we used to have a progress bar", and "the search
progress code seems like a shitshow; can you revamp it? ... anti-magic anti-magic anti-magic").  Run from the repo:
    python3 -B quals/quals_searches_page.py [name ...]
Each qual is a function q_*: a passing qual returns, a failing one raises; each comment gives its replicata and
expectata; a failure's message or traceback gives the resultata.  The page is given a made-up pagedata/progress.js
(SEARCHES: entries as searchwatch/watch.py writes them).
"""
import sys
sys.dont_write_bytecode = True
import copy, html, json, os, re, shutil, tempfile, time, traceback
from pathlib import Path
import quals_index as page

MADE = 1794450000
band = lambda m, lo, hi: dict(median=m, lo=lo, hi=hi)


def entry(search, n, order, state, outcome, basis, work, so_far, to_go, runs, dots, exists, pending, finished, rates, finds=(None, None, None)):
    """An entry as watch.py writes it: three estimates, a third of its time so far apart, the last at MADE, with these nodes
    pending and these recorded nodes/s rates (None: none measured).  (Until 2026-11-12 five minutes apart: a pixel or two on a
    chart of tens of hours, too close for a pointer to tell apart.)"""
    times = [MADE - round(2 * so_far / 3), MADE - round(so_far / 3), MADE]
    return dict(search=search, n=n, order=order, state=state, outcome=outcome, so_far=so_far, runs=runs,
                statuses=['settled', 'open', 'pending', 'running'], depth=0, keys=[f'{n}:{order}'], groups=[dots],
                counts={s: dots.count(str(i)) for i, s in enumerate(['settled', 'open', 'pending', 'running'])},
                to_go=to_go, basis=basis, work=work,
                etas=[[t, so_far - (MADE - t), to_go['median'] + (MADE - t), to_go['lo'] + (MADE - t), to_go['hi'] + (MADE - t)] for t in times],
                odds=dict(prior=0.5, since=MADE - so_far, exists=[[t, so_far - (MADE - t), p] for t, p in zip(times, exists)],
                          finds=[[t, so_far - (MADE - t), p] for t, p in zip(times, finds) if p is not None]),   # finds: 2026-11-27, a row for each estimate that states it
                cpu=[[(so_far - 120) / 3600, (so_far - 60) / 3600, MADE - 60, 0.6, 0.3, 0.1], [(so_far - 60) / 3600, so_far / 3600, MADE, 0.7, 0.2, 0.1]],
                pending=[[t, so_far - (MADE - t), k] for t, k in zip(times, pending) if k is not None],
                finished=[[t, so_far - (MADE - t), k] for t, k in zip(times, finished) if k is not None],
                rates=[[t, so_far - (MADE - t), k] for t, k in zip(times, rates) if k is not None], stale=None)


TREE = entry('formtree', 480, 14, 'running', None, 'formtree', dict(unit='nodes', done=4200000, rate=510.25, total=band(9.1e7, 2.2e7, 4.1e8)),
             11000.0, band(170000.0, 35000.0, 800000.0), dict(runs=4, running=1, frozen=0, ended=2, aborted=1, paused=0, found=0), '0103', [0.49, 0.485, 0.48],
             [700, 740, 760], [3000, 3600, 4100], [250.5, 780.75, 510.25], finds=[0.49, 0.485, 0.48])   # a form tree finds a witness if one exists
TILT = entry('tilt', 2016, 15, 'running', None, 'lindy', dict(unit='seconds', done=3600.0, rate=1.0, total=band(7200.0, 4000.0, 36000.0)),
             3600.0, band(3600.0, 400.0, 32400.0), dict(runs=2, running=2, frozen=0, ended=0, aborted=0, paused=0, found=0), '33', [0.5, 0.5, 0.5],
             [None] * 3, [None] * 3, [None] * 3)
SYM = entry('formtree-sym', 480, 14, 'ended', 'none', 'formtree', dict(unit='nodes', done=145427, rate=35.5, total=band(145427, 145427, 145427)),
            4100.0, band(0.0, 0.0, 0.0), dict(runs=4, running=0, frozen=0, ended=2, aborted=2, paused=0, found=0), '1100', [0.3, 0.1, 0.0],
            [30, 10, 0], [120, 160, 170], [10.25, 50.75, 35.5], finds=[0.3, 0.1, 0.0])
OLDTILT = dict(entry('tilt', 1104, 14, 'ended', None, 'lindy', dict(unit='seconds', done=1500.0, rate=1.0, total=band(3000.0, 1666.0, 15000.0)),
                     1500.0, band(1500.0, 166.0, 13500.0), dict(runs=3, running=0, frozen=0, ended=2, aborted=1, paused=0, found=0), '001', [0.5, 0.5, 0.5],
                     [None] * 3, [None] * 3, [None] * 3))
SEARCHES = dict(made=MADE, runs=[SYM, TREE, OLDTILT, TILT])           # as the watcher lists them: not by state

HARNESS = r"""<script>
(async () => {
  const result = {}, errs = [], sleep = ms => new Promise(r => setTimeout(r, ms));
  addEventListener('error', e => errs.push(String(e.message || e.error)));
  try {
    const section = document.querySelector('section.progress');
    section.querySelector('details').open = true;
    let quiet = 0;
    for (let n = 0; quiet < 3 && n < 120; n++) {
      await sleep(50);
      const settled = window.progressView.data || !section.querySelector('.progress-missing').hidden;
      quiet = settled && !document.head.querySelector('script[src^="pagedata/progress.js"]') ? quiet + 1 : 0;
    }
    if (quiet < 3) throw Error('snapshot');
    for (const d of section.querySelectorAll('.progress-runs .progress-run details')) d.open = true;
    await sleep(100);
    const shown = e => !!e && e.checkVisibility();
    const rect = e => { const r = e.getBoundingClientRect(); return {x: r.x, width: r.width, right: r.right}; };
    result.made = section.querySelector('[data-made]').textContent;
    result.age = section.querySelector('[data-age]').textContent;
    result.missing = shown(section.querySelector('.progress-missing'));
    result.boxes = [...section.querySelectorAll('.progress-runs .progress-run')].map(box => {
      const q = s => box.querySelector(s), part = name => q(`[data-bar="${name}"]`);
      // a graph of a count over time (the nodes pending, the node rates: 2026-11-14), by the parts each has alike
      const count = sel => { const f = q(sel), c = s => f.querySelector(s);
        return {empty: !shown(c('svg')), opacity: +getComputedStyle(c('svg')).opacity,
                line: (c('[data-count-line]').getAttribute('points') || '').trim().split(/\s+/).filter(Boolean).map(p => p.split(',').map(Number)),
                ticks: [...f.querySelectorAll('[data-count-ticks] text.ytick')].map(t => [t.textContent, +t.getAttribute('y')]),
                axis: +(c('[data-count-grid] line.axis') || {getAttribute: () => NaN}).getAttribute('y1')}; };
      return {
        label: q('[data-program]').textContent, n: q('[data-n]').textContent, order: q('[data-order]').textContent,
        state: [...box.querySelectorAll('.progress-run-state [data-label]')].filter(shown).map(e => e.dataset.label),
        parts: {bar: shown(q('.progress-work')), eta: shown(q('.progress-eta svg')), status: shown(q('.progress-status')), cpu: shown(q('.progress-cpu svg')),
                pending: shown(q('.progress-pending svg')), rates: shown(q('.progress-rates svg')), runs: shown(q('[data-track-line]')),
                dots: shown(q('canvas')), odds: shown(q('.progress-odds svg'))},
        titles: {cpu: shown(q('.progress-cpu-key')), pending: shown(q('.progress-pending-title')),
                 rates: shown(q('.progress-rates-title')), odds: shown(q('.progress-odds-title'))},
        priorShown: [shown(q('[data-odds-prior]')), shown(q('[data-finds-prior]'))],
        pending: count('.progress-pending'), rates: count('.progress-rates'),
        extras: box.querySelectorAll('.progress-pool, [data-stages], .progress-key, [data-pool-tip]').length,
        lindy: shown(q('[data-lindy]')),
        scope: q('.progress-status [data-eta-scope]')?.textContent.trim() ?? null,
        tipScope: q('[data-tip] [data-eta-scope]')?.textContent.trim() ?? null,
        end: q('[data-state="running"] [data-done]').textContent,
        toGo: q('[data-state="running"] [data-to-go]').textContent,
        tipEnd: q('[data-tip] [data-done]').textContent,
        caption: q('.progress-bar-caption').textContent.replace(/\s+/g, ' ').trim(), total: q('.progress-bar-caption [data-bar-range]')?.textContent ?? null,
        bar: rect(q('.progress-bar')), done: rect(part('done')), band: rect(part('band')), median: rect(part('median')),
        ticks: [...q('[data-bar="ticks"]').children].map(e => e.textContent),
        tickRects: [...part('ticks').children].map(rect),
        status: [...box.querySelectorAll('.progress-status [data-state]')].filter(shown).map(e => e.innerText.replace(/\s+/g, ' ').trim()),
        statusState: [...box.querySelectorAll('.progress-status [data-state]')].filter(shown).map(e => e.dataset.state),
        result: (() => {
          const a = [...box.querySelectorAll('.progress-status [data-result]')].find(shown);
          return a ? {href: a.getAttribute('href'), disabled: a.getAttribute('aria-disabled'), text: a.textContent.trim()} : null;
        })(),
        runsLine: q('[data-track-line]').textContent.replace(/\s+/g, ' ').trim(),
        hint: q('[data-readout]').textContent.replace(/\s+/g, ' ').trim(),
        prior: q('[data-odds-prior]').textContent,
        now: q('[data-odds-now]')?.textContent ?? null,
        // the prior line from the prior's number on, its words before it left unread (2026-11-13)
        oddsTail: (() => { let t = '', e = q('[data-odds-prior]'); for (; e; e = e.nextSibling) t += e.textContent; return t.replace(/\s+/g, ' ').trim(); })(),
        oddsPoints: q('[data-exists-line]').getAttribute('points').trim().split(/\s+/).filter(Boolean).length,
        findsPoints: q('[data-finds-line]').getAttribute('points').trim().split(/\s+/).filter(Boolean).length,
        findsNow: q('[data-finds-now]').textContent,
        findsPrior: q('[data-finds-prior]')?.textContent ?? null,
        oddsOrder: [...q('.progress-odds').children].map(e => e.matches('svg') ? 'graph' : e.matches('.progress-odds-title') ? 'title' : e.matches('.progress-finds-title') ? 'own' : e.querySelector('[data-odds-prior]') ? 'prior' : 'other'),
        // each line's swatch: its color, whether it ends its line, after that line's last number, and whether it has a size
        swatches: ['exists', 'finds'].map(k => { const w = q('.progress-odds-key.progress-odds-' + k); return w && [getComputedStyle(w).backgroundColor, w.parentElement.lastElementChild === w && w.previousElementSibling.matches('b'), w.getBoundingClientRect().width > 4]; }),
        strokes: [getComputedStyle(q('[data-exists-line]')).stroke, getComputedStyle(q('[data-finds-line]')).stroke],
        oddsEmpty: !shown(q('.progress-odds svg')),
        etaPoints: q('[data-togo]').getAttribute('points').trim().split(/\s+/).filter(Boolean).length,
        cpuBands: q('[data-cpu-bands]').children.length,
        canvas: q('canvas').width * q('canvas').height > 0,
      };
    });
    const wants = await new Promise(done => window.progressView.want(480n, 14, nodes => done(nodes)));
    // a brief's words as a box shows them: without the parts marked hidden
    const words = e => { const c = e.cloneNode(true); for (const h of c.querySelectorAll('[hidden]')) h.remove(); return c.textContent.replace(/\s+/g, ' ').trim(); };
    result.briefs = wants.map(e => typeof e === 'string' ? e : words(e));
    const none = await new Promise(done => window.progressView.want(7n, 3, nodes => done(nodes)));
    result.none = none.map(e => typeof e === 'string' ? e : e.textContent);
    result.etaXs = window.progressView.layouts.map(L => L.etaXs);
    result.pendingXs = window.progressView.layouts.map(L => L.pendingXs);
    result.rateXs = window.progressView.layouts.map(L => L.rateXs);
    result.oddsXs = window.progressView.layouts.map(L => L.oddsXs);
    // each graph's span (2026-11-12): its axis line's ends, its y labels' places, the ETA chart's purple guide, and the column
    const tree = section.querySelector('.progress-runs .progress-run'), one = (sel, a) => +tree.querySelector(sel).getAttribute(a);
    result.span = tree && {column: document.querySelector('section.mstar').getBoundingClientRect().width, svg: tree.querySelector('.progress-eta svg').getBoundingClientRect().width,
                   axes: Object.fromEntries(['eta', 'cpu', 'pending', 'rates', 'odds'].map(k => [k, [one(`.progress-${k} line.axis`, 'x1'), one(`.progress-${k} line.axis`, 'x2')]])),
                   // each graph's y axis line or lines, [x1, x2], and the ETA chart's slashes at its break, [x1, x2, visibility]
                   yaxes: Object.fromEntries(['eta', 'cpu', 'pending', 'rates', 'odds'].map(k => [k, [...tree.querySelectorAll(`.progress-${k} line.yaxis`)].map(l => [+l.getAttribute('x1'), +l.getAttribute('x2')])])),
                   breaks: [...tree.querySelectorAll('.progress-eta line.break')].map(l => [+l.getAttribute('x1'), +l.getAttribute('x2'), l.getAttribute('visibility')]),
                   // each value label's x, its anchor, and its ink's left and right edges as drawn; each hour label's anchor
                   ylabels: [...tree.querySelectorAll('svg text.ytick')].map(t => { const b = t.getBBox(); return [+t.getAttribute('x'), t.getAttribute('text-anchor'), b.x, b.x + b.width]; }),
                   xanchors: [...tree.querySelectorAll('svg text.xtick')].map(t => t.getAttribute('text-anchor')),
                   guide: tree.querySelector('.progress-eta [data-guide]').getAttribute('points').trim().split(/\s+/).map(p => p.split(',').map(Number)),
                   // each chart's drawing against its size as it shows: [viewBox width, shown width, viewBox height, shown height]
                   scale: ['eta', 'cpu', 'pending', 'rates', 'odds'].map(k => { const v = tree.querySelector(`.progress-${k} svg`), b = v.getBoundingClientRect();
                                                                       return [v.viewBox.baseVal.width, b.width, v.viewBox.baseVal.height, b.height]; })};
    result.figureText = getComputedStyle(document.getElementById('mstar-readout')).fontSize;   // Figure 1's readout, as its legend's
    // the words of each graph, with where they sit against it and their size (2026-11-12)
    const after = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
    const size = e => e && getComputedStyle(e).fontSize;
    result.words = [...section.querySelectorAll('.progress-runs .progress-run')].map(box => {
      const q = s => box.querySelector(s);
      const below = {bar: [q('.progress-bar'), q('.progress-bar-caption')], eta: [q('.progress-eta svg'), q('.progress-status')],
                     hint: [q('canvas'), q('[data-readout]')]};
      const above = {tip: [q('.progress-tip'), q('.progress-eta svg')], cpu: [q('.progress-cpu-key'), q('.progress-cpu svg')],
                     pending: [q('.progress-pending-title'), q('.progress-pending svg')], rates: [q('.progress-rates-title'), q('.progress-rates svg')],
                     runs: [q('[data-track-line]'), q('canvas')],
                     prior: [q('.progress-odds > p'), q('.progress-odds svg')], title: [q('.progress-odds-title'), q('.progress-odds svg')]};
      return {below: Object.fromEntries(Object.entries(below).map(([k, [g, w]]) => [k, after(g, w)])),
              above: Object.fromEntries(Object.entries(above).map(([k, [w, g]]) => [k, after(w, g)])),
              sizes: Object.fromEntries(Object.entries({bar: q('.progress-bar-caption'), tip: q('.progress-tip'), status: q('.progress-status'),
                                                         lindy: q('[data-lindy]'), cpu: q('.progress-cpu-key'), pending: q('.progress-pending-title'),
                                                         rates: q('.progress-rates-title'),
                                                         runs: q('[data-track-line]'), hint: q('[data-readout]'), prior: q('.progress-odds > p'),
                                                         title: q('.progress-odds-title')}).map(([k, e]) => [k, size(e)])),
              ticks: ['.progress-bar-axis > span', '.progress-eta text.xtick', '.progress-cpu text.xtick', '.progress-pending text.xtick',
                      '.progress-rates text.xtick', '.progress-odds text.xtick'].map(s => [...box.querySelectorAll(s)].map(e => e.textContent)),
              tickSizes: ['.progress-bar-axis > span', '.progress-eta text.xtick', '.progress-cpu text.xtick', '.progress-pending text.xtick',
                          '.progress-rates text.xtick'].map(s => size(q(s))),
              tipHeight: q('.progress-tip').getBoundingClientRect().height, statusHeight: q('.progress-status').getBoundingClientRect().height};
    });
    // hovers over the running form tree's three aligned charts: each at its second point, then away
    const box = section.querySelector('.progress-runs .progress-run'), L = window.progressView.layouts[0];
    const hover = (sel, x = 0) => {   // an empty series is probed at the left margin
      const svg = box.querySelector(sel + ' svg'), b = svg.getBoundingClientRect();
      if (!shown(svg)) return null;
      svg.dispatchEvent(new MouseEvent('mousemove', {clientX: b.left + x * b.width / svg.viewBox.baseVal.width, clientY: b.top + b.height / 2, bubbles: true}));
      const g = box.querySelector(sel + ' [data-stamp]'), text = g.querySelector('text'), cross = box.querySelector(sel + ' line.cross');
      const ticks = [...box.querySelectorAll(sel + ' text.xtick')];
      const read = {width: svg.viewBox.baseVal.width, shown: g.getAttribute('visibility') === 'visible', text: text.textContent, x: +text.getAttribute('x'), y: +text.getAttribute('y'),
                    cross: +cross.getAttribute('x1'), tickY: ticks.length ? +ticks[0].getAttribute('y') : null,
                    box: (r => [+r.getAttribute('x'), +r.getAttribute('width')])(g.querySelector('rect')),
                    tip: box.querySelector('[data-tip]').innerText.replace(/\s+/g, ' ').trim(),
                    cpu: box.querySelector('.progress-cpu-key').innerText.replace(/\s+/g, ' ').trim(),
                    now: box.querySelector('[data-odds-now]')?.textContent ?? null, finds: box.querySelector('[data-finds-now]').textContent,
                    counts: ['pending', 'rates'].map(k => box.querySelector(`.progress-${k} [data-count-now]`)?.textContent ?? null),
                    stamps: [...box.querySelectorAll('.progress-eta svg, .progress-cpu svg, .progress-pending svg, .progress-rates svg, .progress-odds svg')].map(s =>
                      s.querySelector('[data-stamp] text').textContent),
                    otherVisible: [...section.querySelectorAll('.progress-run')].filter(b => b !== box).reduce((n,b) => n + b.querySelectorAll('svg line.cross[visibility="visible"]').length, 0),
                    linked: [...box.querySelectorAll('.progress-eta svg, .progress-cpu svg, .progress-pending svg, .progress-rates svg, .progress-odds svg')].map(s => {
                      const c = s.querySelector('line.cross'); return [c.getAttribute('visibility'), +c.getAttribute('x1')]; })};
      svg.dispatchEvent(new MouseEvent('mouseleave', {bubbles: true}));
      read.after = {shown: g.getAttribute('visibility') === 'visible', now: box.querySelector('[data-odds-now]')?.textContent ?? null, finds: box.querySelector('[data-finds-now]').textContent,
                    counts: ['pending', 'rates'].map(k => box.querySelector(`.progress-${k} [data-count-now]`)?.textContent ?? null),
                    visible: box.querySelectorAll('svg line.cross[visibility="visible"]').length};
      return read;
    };
    result.hovers = box && {eta: shown(box.querySelector('.progress-eta')) && hover('.progress-eta', L.etaXs[1]), cpu: hover('.progress-cpu', (L.etaXs[0] + L.etaXs[1]) / 2),
                            pending: hover('.progress-pending', L.pendingXs[1]), rates: hover('.progress-rates', L.rateXs[1]),
                            odds: hover('.progress-odds', L.oddsXs[1])};   // none on a page with no box
    const future = box && box.querySelector('.progress-pending svg'), futureBox = future && future.getBoundingClientRect();
    if (future) {
      const axis = box.querySelector('.progress-pending line.axis');
      const x = (+axis.getAttribute('x1') + 3 * +axis.getAttribute('x2')) / 4;
      future.dispatchEvent(new MouseEvent('mousemove', {
        clientX: futureBox.left + x * futureBox.width / future.viewBox.baseVal.width,
        clientY: futureBox.top + futureBox.height / 2, bubbles: true}));
      result.futureHover = {x, stamps: [...box.querySelectorAll('.progress-eta svg, .progress-cpu svg, .progress-pending svg, .progress-rates svg, .progress-odds svg')]
        .map(svg => svg.querySelector('[data-stamp] text').textContent),
        crosses: [...box.querySelectorAll('svg line.cross[visibility="visible"]')].map(c => +c.getAttribute('x1'))};
      future.dispatchEvent(new MouseEvent('mouseleave', {bubbles: true}));
    }
    result.oddsFirst = box && hover('.progress-odds', L.oddsXs[0]);   // the probability graph's first point, for its readout
    result.leftOfPlot = box && hover('.progress-eta', 0);
    const pending = box && box.querySelector('.progress-pending svg'), pendingBox = pending && pending.getBoundingClientRect();
    if (pending && L.pendingXs.length > 1) {
      const line = pending.querySelector('[data-count-trend]');
      const axis = box.querySelector('.progress-pending line.axis');
      const read = () => ({points: (line.getAttribute('points') || '').trim().split(' ').filter(Boolean).map(p => p.split(',').map(Number)),
                          strokeDasharray: getComputedStyle(line).strokeDasharray});
      const click = x => pending.dispatchEvent(new MouseEvent('click', {
        clientX: pendingBox.left + x * pendingBox.width / pending.viewBox.baseVal.width,
        clientY: pendingBox.top + pendingBox.height / 2, bubbles: true}));
      click(0);
      const atLeftMargin = read();
      click((+axis.getAttribute('x1') + L.pendingXs[0]) / 2);
      const beforeFirst = read();
      click(L.pendingXs[0]);
      const atPoint = read();
      click(L.pendingXs.at(-1));
      const atLatest = read();
      click((L.pendingXs.at(-1) + L.etaXs.at(-1)) / 2);
      const afterLatest = read();
      click((L.pendingXs[0] + L.pendingXs[1]) / 2);
      const shown = read();
      click((+axis.getAttribute('x2') + L.pendingXs.at(-1)) / 2);
      result.trend = {atLeftMargin, beforeFirst, atPoint, atLatest, afterLatest, shown, removed: read()};
    } else if (pending && L.pendingXs.length === 1) {
      const line = pending.querySelector('[data-count-trend]');
      const read = () => ({points: (line.getAttribute('points') || '').trim().split(' ').filter(Boolean).map(p => p.split(',').map(Number)),
                          strokeDasharray: getComputedStyle(line).strokeDasharray});
      const click = x => pending.dispatchEvent(new MouseEvent('click', {
        clientX: pendingBox.left + x * pendingBox.width / pending.viewBox.baseVal.width,
        clientY: pendingBox.top + pendingBox.height / 2, bubbles: true}));
      click(0);
      const atLeftMargin = read();
      click(L.pendingXs[0]);
      const atPoint = read();
      result.singlePointTrend = {atLeftMargin, atPoint};
    }
    result.width = document.documentElement.scrollWidth;
  } catch (e) { result.error = String(e.stack || e); }
  result.errs = errs;
  parent.postMessage(JSON.stringify(result), '*');
})();
</script>"""


def render(width, searches=SEARCHES):
    """The harness's report on the page at width (CSS px), in an iframe (page.HOST), with searches as its progress.js
    (None: no such file)."""
    with tempfile.TemporaryDirectory(prefix='searches-page-quals-') as d:
        source = page.page().replace('<head>\n', '<head>\n' + page.PROGRESS_REMEMBERED + f'<script>window.PROGRESS_CLOCK = () => {MADE + 75};</script>\n')
        Path(d, 'index.html').write_text(source.replace('</body>', HARNESS + '</body>'))
        page.copy_page_dir(d)
        shutil.copy(page.DATA, page.data_file(d, 'mstar.js'))
        shutil.copy(page.POW2, page.data_file(d, 'pow2.js'))
        if searches is not None: Path(page.data_file(d, 'progress.js')).write_text('progressData(' + json.dumps(searches) + ');\n')
        Path(d, 'host.html').write_text(page.HOST.replace('__WIDTH__', str(width)))
        dom = page.chrome(d, [f'--window-size={max(width, 500) + 40},1100', '--force-device-scale-factor=1', '--virtual-time-budget=15000',
                              '--dump-dom', 'file://' + str(Path(d, 'host.html'))])
        found = re.search(r'<pre id="harness-out">(.*?)</pre>', dom, re.S)
        assert found, dom[-2000:]
        result = json.loads(html.unescape(found[1]))
        assert 'error' not in result, result['error']
        assert not result.get('errs'), result['errs']
        return result


def numbers(text):
    """A caption's numbers, in order (a range, lo–hi, one), its words left out: what a qual holds a caption to, since its words
    are dreeves's to change (2026-11-12)."""
    return re.findall(r'\d[\d,.]*[KMBT]?(?:–\d[\d,.]*[KMBT]?)?', text)


REPORTS = {}
def report(width):
    if width not in REPORTS: REPORTS[width] = render(width)
    return REPORTS[width]


def q_every_search_has_its_box_and_every_box_the_same_parts():
    # Replicata: the page, 1280 px wide, its section "Search progress" open, with SEARCHES as pagedata/progress.js,
    # four searches as the watcher lists them (by label and target): formtree-sym at 480:14, ended with outcome none;
    # formtree at 480:14, running, of basis formtree, its work in nodes; tilt at 1104:14, ended with no outcome, of
    # basis lindy, its work in seconds; tilt at 2016:15, running, of basis lindy; the clock 75 s after the snapshot.
    # Expectata (dreeves, 2026-11-11: "sounds like obviously yes, that we want to see different searches on the same
    # cell separately"; "what happened to the probability graph?"; "we used to have a progress bar"): the section's
    # line gives the snapshot's time and its age, 1m 15s; one box per search, the running ones first, else in the
    # data's order: formtree 480 14, tilt 2016
    # 15, formtree-sym 480 14, tilt 1104 14, so the two searches at 480:14 each have their own; their states read
    # running, running, completed, aborted.  Every box shows the same parts: the work bar, the ETA chart, the status
    # line, the CPU chart, the runs' line, the dots and the probability graph; none has a pool chart, a stages line
    # or a status key.  Every ETA chart has its three estimates, every CPU chart its bands, every probability graph a
    # line through its three points (none grayed for want of a history), under the prior 0.5.  (The graphs of nodes
    # pending and, since 2026-11-12, evening, of tasks finished are among the parts too: dreeves, "sure, let's get the
    # count of finished tasks over time".)
    # Spec change, 2026-11-14: nodes/s replaces tasks finished at dreeves's request; the common layout stays.
    # Since 2026-12-11 a chart without observations is hidden along with its title.
    r = report(1280)
    assert r['made'] == page.stamp(MADE) and r['age'].replace(' ', ' ') == '1m 15s' and not r['missing'], (r['made'], r['age'], r['missing'])
    boxes = r['boxes']
    assert [(b['label'], b['n'], b['order']) for b in boxes] == [('formtree', '480', '14'), ('tilt', '2016', '15'), ('formtree-sym', '480', '14'),
                                                                ('tilt', '1104', '14')], boxes
    assert [b['state'] for b in boxes] == [['running'], ['running'], ['completed'], ['aborted']], [b['state'] for b in boxes]
    for b in boxes:
        absent = {'pending','rates'} if b['label'] == 'tilt' else set()
        assert {k for k,v in b['parts'].items() if not v} == absent and b['extras'] == 0, (b['label'], b['parts'], b['extras'])
        assert (b['etaPoints'], b['oddsPoints'], b['oddsEmpty'], b['prior'], b['canvas']) == (3, 3, False, '0.5', True) and b['cpuBands'] >= 3, b
    assert r['width'] <= 1280, r['width']


def q_each_box_graphs_its_nodes_pending():
    # Replicata: the same page, at 1280 px: formtree's estimates count 700, 740 and 760 nodes pending; the completed
    # formtree-sym's 30, 10 and 0; the two tilt searches' none (lindy.py's estimates count no nodes).
    # Expectata (dreeves, 2026-11-12: "we used to have number of open nodes as a graph. is there a reason we can't have
    # that on the currently running 480:14 search?"; a fanout run's pool chart showed its boxes pending or running from
    # 2026-11-03 until the page's revamp of 2026-11-11): every box has the graph, under its CPU chart; the two form
    # trees' a line through their three points, each at the x of the ETA chart's record of the same estimate (the
    # graphs share their x axis, hours of running, as the CPU chart does), formtree-sym's last point on the axis (0
    # pending: its tree closed), on round count ticks from 0 whose last is at least the most pending; the tilt
    # searches' with no line and no point, grayed (data-empty, its svg's opacity below 1), as a graph without data is.
    r = report(1280)
    tree, tilt, sym, old = r['boxes']
    xs = dict(zip(('tree', 'tilt', 'sym', 'old'), r['etaXs']))
    for name, b, most in (('tree', tree, 760), ('sym', sym, 30)):
        p = b['pending']
        assert not p['empty'] and p['opacity'] == 1 and len(p['line']) == 3, (name, p)
        assert all(abs(x - want) < 0.05 for (x, _), want in zip(p['line'], xs[name])), (name, p['line'], xs[name])
        ticks = [float(t.replace(',', '')) if t[-1].isdigit() else t for t, _ in p['ticks']]
        assert p['ticks'][0][0] == '0', (name, p['ticks'])
    assert abs(sym['pending']['line'][-1][1] - sym['pending']['axis']) < 0.05, (sym['pending']['line'], sym['pending']['axis'])
    assert tree['pending']['line'][0][1] > tree['pending']['line'][-1][1], tree['pending']['line']   # 700 below 760: lower on the page is fewer
    for b in (tilt, old):
        assert not b['parts']['pending'] and b['pending']['line'] == [], (b['label'], b['pending'])


def q_each_box_graphs_its_nodes_per_second():
    # Spec change, 2026-11-14, dreeves: "nodes/s vs time might be interesting to see".
    # Replicata: the same page at desktop and phone widths, with recorded rates rising then falling;
    # the completed tree retains its final measured rate, and the two tilt searches have no node rates.
    # Expectata: each recorded rate at its ETA timestamp, at the correct height on a zero-based scale;
    # the maximum is the middle point, fractional rates survive, and absent data leaves grayed axes.
    # Resultata before: a graph of cumulative tasks finished instead, always rising in this fixture.
    for width in (1280, 390):
        r = report(width)
        tree, tilt, sym, old = r['boxes']
        for i, b, expected in ((0, tree, [250.5, 780.75, 510.25]), (2, sym, [10.25, 50.75, 35.5])):
            f = b['rates']
            assert not f['empty'] and f['opacity'] == 1 and len(f['line']) == 3, (width, b['label'], f)
            assert all(abs(x - want) < 0.05 for (x, _), want in zip(f['line'], r['etaXs'][i])), (width, f['line'], r['etaXs'][i])
            assert f['line'][0][1] > f['line'][1][1] < f['line'][2][1], (width, f['line'])
            ticks = [(float(t.replace(',', '').replace('K', 'e3')), y - 4) for t, y in f['ticks']]
            top, ytop = ticks[-1]
            assert ticks[0][0] == 0 and top >= max(expected), (width, f['ticks'])
            actual = [(f['axis'] - y) * top / (f['axis'] - ytop) for _, y in f['line']]
            assert all(abs(a - e) < top / 1000 for a, e in zip(actual, expected)), (width, actual, expected)
            assert [round(x, 2) for x, _ in f['line']] == [round(x, 2) for x in r['rateXs'][i]], r['rateXs']
        for b in (tilt, old):
            assert not b['parts']['rates'] and b['rates']['line'] == [], (width, b['label'], b['rates'])


def q_pending_click_extrapolates_its_trend_and_future_click_removes_it():
    # Replicata: a running search with pending counts 900, 600 and 300 at equally spaced active times.
    # Click the pending graph halfway from its first sample to its second, then click after "now".
    # Expectata: a dotted line starts at the interpolated value 750 there, passes through the latest 300,
    # and reaches zero one sample interval after the latest point; the future click removes it.
    data = copy.deepcopy(SEARCHES)
    first, last = data['runs'][1]['pending'][0], data['runs'][1]['pending'][-1]
    data['runs'][1]['pending'] = [[first[0] + (last[0] - first[0]) * i / 200,
                                  first[1] + (last[1] - first[1] - 3600) * i / 200,
                                  900 - 600 * i / 200] for i in range(201)]
    r = render(1280, data)
    at_point, at_latest, after_latest, shown, removed = (
        r['trend'][key] for key in ('atPoint', 'atLatest', 'afterLatest', 'shown', 'removed'))
    assert len(at_point['points']) == 2 and abs(at_point['points'][0][0] - r['pendingXs'][0][0]) < 1.1, at_point
    assert len(at_latest['points']) == 2 and abs(at_latest['points'][0][0] - r['pendingXs'][0][-1]) < 1.1, at_latest
    assert len(after_latest['points']) == 2 and after_latest['points'][0][0] > r['pendingXs'][0][-1], after_latest
    assert len(shown['points']) == 2 and shown['strokeDasharray'] != 'none', shown
    click_x = sum(r['pendingXs'][0][:2]) / 2
    last_x = r['pendingXs'][0][-1]
    [[x0, y0], [x1, y1]] = shown['points']
    axis = r['boxes'][0]['pending']['axis']
    ticks = r['boxes'][0]['pending']['ticks']
    label, ytop = min(ticks, key=lambda tick: tick[1])
    compact_value = lambda value: float(value[:-1]) * 10 ** (3 * 'KMBT'.index(value[-1]) + 3) if value[-1] in 'KMBT' else float(value.replace(',', ''))
    top = compact_value(label)
    first_value, second_value = 900, 897
    value = first_value - (first_value - second_value) * (x0 - r['pendingXs'][0][0]) / (r['pendingXs'][0][1] - r['pendingXs'][0][0])
    expected_zero_x = x0 + value * (last_x - x0) / (value - 300)
    latest_y = axis - 300 * (axis - ytop) / top
    assert abs(x0 - click_x) < 1.1 and abs(x1 - expected_zero_x) < .05, (shown, click_x, expected_zero_x)
    assert abs(y1 - axis) < .05
    assert abs(y0 + (y1 - y0) * (last_x - x0) / (x1 - x0) - latest_y) < 1.3, (shown, r['pendingXs'][0], latest_y, ytop, top)
    assert removed['points'] == [], removed


def q_pending_click_left_of_first_sample_and_single_point_do_not_error():
    # Replicata: (1) TREE at 1280 px, whose first pending sample starts after hour 0: click in the left y-axis margin
    # (x = 0) and halfway from the y axis to the first pending sample.  (2) A copy of SEARCHES where TREE has a single
    # pending sample: click in the left y-axis margin and on that sample.
    # Expectata: zero uncaught errors; clicking left of the first sample clamps to the first sample and draws the same
    # dotted trend line as clicking that sample; a single-point series leaves no trend line.
    # Resultata before: TypeError: Cannot read properties of undefined (reading '0') at progress-section.js:846.
    r = report(1280)
    assert r['errs'] == [], r['errs']
    at_left, before_first, at_point = (r['trend'][key] for key in ('atLeftMargin', 'beforeFirst', 'atPoint'))
    assert len(at_left['points']) == 2 and at_left['strokeDasharray'] != 'none', at_left
    assert at_left['points'] == before_first['points'] == at_point['points'], (at_left, before_first, at_point)
    data = copy.deepcopy(SEARCHES)
    data['runs'][1]['pending'] = [data['runs'][1]['pending'][-1]]
    r1 = render(1280, data)
    assert r1['errs'] == [], r1['errs']
    assert r1['singlePointTrend']['atLeftMargin']['points'] == [], r1['singlePointTrend']
    assert r1['singlePointTrend']['atPoint']['points'] == [], r1['singlePointTrend']


def q_all_graphs_use_the_same_clock_across_a_pause():
    # Replicata: TREE's estimates at their original active times, with a two-hour pause before the second.
    # Expectata (dreeves, 2026-11-14: "yes, comparable graphs sounds good"): probability, pending and rate points
    # have the same x as ETA, including after the gap; every graph has the same time ticks and forecast horizon.
    # Resultata before: probability counted the pause and used its own horizon, so aligned borders hid unlike clocks.
    data = copy.deepcopy(SEARCHES)
    for run in data['runs']:
        for key in ('etas', 'pending', 'rates'):
            for row in run[key][1:]: row[0] += 7200
        for row in run['odds']['exists'][1:]: row[0] += 7200
    r = render(1280, data)
    for eta, odds in zip(r['etaXs'], r['oddsXs']):
        assert all(abs(a-b) < 0.01 for a,b in zip(eta, odds)), (eta, odds)
    for w in r['words']:
        assert all(t == w['ticks'][1] for t in w['ticks'][2:]), w['ticks']


def q_hovering_any_graph_reads_all_graphs_together():
    # Replicata: hover each of the five graphs, then leave it, at desktop and phone widths.
    # Expectata: every crosshair follows the selected x; count readouts show recorded numbers, then restore
    # the latest numbers when the pointer leaves. The sample timestamps remain those of the actual measurements.
    # Resultata before: only the hovered graph reacted, and pending/rate values had no numeric readout.
    for width in (1280, 390):
        r = report(width)
        for name, h in r['hovers'].items():
            assert all(shown == 'visible' and abs(x-h['cross']) < .01 for shown,x in h['linked']), (width, name, h)
            assert h['otherVisible'] == 0, (width, name, h)
            assert len(set(h['stamps'])) == 1, (width, name, h['stamps'])
            assert h['after']['visible'] == 0 and h['after']['counts'] == ['760', '510.3'], (width, name, h)
        assert r['hovers']['rates']['counts'] == ['740', '780.8'], r['hovers']['rates']
        assert r['hovers']['rates']['now'] == '0.48', r['hovers']['rates']
        assert len(set(r['futureHover']['stamps'])) == 1 and len(set(r['futureHover']['crosses'])) == 1
        assert abs(r['futureHover']['crosses'][0] - r['futureHover']['x']) < 1, r['futureHover']


def q_linked_hover_keeps_empty_sources_within_the_plot():
    # Replicata: TREE has no rate history; hovering its empty rate chart at the left window edge.
    # Expectata: its readout stays an em dash and other graphs' crosshairs stay within the common plot.
    # Resultata: the raw pointer coordinate from an empty graph put every crosshair left of the y axis.
    # Since 2026-12-11 the empty rates chart is hidden. Probe the visible ETA chart at the same left edge.
    data = copy.deepcopy(SEARCHES)
    data['runs'][1]['rates'] = []
    r = render(390, data)
    assert r['hovers']['rates'] is None, r['hovers']['rates']
    h = r['leftOfPlot']; left, right = r['span']['axes']['eta']
    assert h['counts'][1] == '—' and h['after']['counts'][1] == '—', h
    assert [v for v,x in h['linked']] == ['visible','visible','visible','hidden','visible'], h
    assert all(left <= x <= right for visible,x in h['linked'] if visible == 'visible'), (left, right, h)


def q_cpu_hover_selects_the_interval_containing_its_time():
    # Replicata: CPU intervals [0,5501] and [5501,5502] seconds, with shares60% and70%; pointer at5500s.
    # Expectata:60%, the interval containing the selected instant.
    # Resultata: nearest-midpoint selection chose the one-second interval beginning after the pointer.
    data = copy.deepcopy(SEARCHES)
    data['runs'][1]['cpu'] = [[0, 5501/3600, MADE-5499, .6, .3, .1], [5501/3600, 5502/3600, MADE-5498, .7, .2, .1]]
    h = render(1280, data)['hovers']['cpu']
    assert re.findall(r'\d+%', h['cpu']) == ['60%', '30%', '10%'], h


def q_linked_hover_chooses_the_latest_record_at_a_tied_active_time():
    # Replicata: the first two estimates have the same active time but different wall times and measured values.
    # Expectata: ETA, counts and odds consistently choose the later record at that x.
    # Resultata: ETA chose the later one but count/odds hover could choose the earlier one.
    data = copy.deepcopy(SEARCHES); run = data['runs'][1]
    for rows in [run['etas'], run['pending'], run['rates'], run['odds']['exists']]: rows[1][1] = rows[0][1]
    h = render(1280, data)['hovers']
    for name in ('eta', 'pending', 'rates', 'odds'):
        assert h[name]['counts'] == ['740', '780.8'] and h[name]['now'] == '0.48', (name, h[name])

def q_each_graph_s_title_is_above_it_its_numbers_below_in_one_size():
    # Replicata: the same page, at 1280 px and at 390 px: every box's words of its graphs.
    # Expectata (dreeves, 2026-11-12: "could you improve the consistency of the graphs a little? font sizes and whether
    # graphs are labeled above or below the graph"; that day he titled the nodes pending's graph "Pending nodes vs
    # time:", over it, as the probability graph's title is): each graph's title over it, ending in a colon that points
    # down to it: the CPU key ("CPU usage: ..."; under its chart until then) over the CPU chart, the nodes pending's
    # title over theirs, the runs' counts over the dots, the prior and the title over the probability graph; each
    # graph's numbers under it: the bar's caption under the bar, the status line under the ETA chart, the dots' hint
    # under the dots; and the tip, which reads out the estimate under the pointer, over the ETA chart.  All of them, and
    # the note on Lindy's rule, in one font size, that of the page's other figures' words, Figure 1's readout and legend
    # (dreeves, that afternoon, of the bar caption's size, 0.85rem, which they had taken that noon: "the fonts seem overly
    # shrunk compared to the rest of the page's text"; until that noon the status line, the tip, the runs' counts, the
    # hint, the titles and the note were in the body's size); the tip, its time gone to the x axis, one line, as high
    # as the status line.  The ETA, CPU and pending charts' x axes labeled alike, the same hours (they share the axis);
    # the axis labels of all of them and of the bar in one size (the CPU and pending charts' were unlabeled until then).
    # And (that evening) the graph of tasks finished as the pending one: its title over it, in that size, and its x axis
    # labeled with the same hours, in the same size.
    for width in (1280, 390):
        r = report(width)
        for b, w in zip(r['boxes'], r['words']):
            assert all(w['below'].values()) and all(w['above'].values()), (width, b['label'], w['below'], w['above'])
            assert set(w['sizes'].values()) == {r['figureText']}, (width, b['label'], w['sizes'], r['figureText'])
            assert w['ticks'][1] == w['ticks'][2] == w['ticks'][3] == w['ticks'][4] and len(w['ticks'][1]) >= 2, (width, b['label'], w['ticks'])
            assert len(set(w['tickSizes'])) == 1, (width, b['label'], w['tickSizes'])
        assert all(abs(w['tipHeight'] - w['statusHeight']) < 1 for w in r['words'][:1]), (width, r['words'][0]['tipHeight'], r['words'][0]['statusHeight'])


def q_graphs_span_the_column_and_end_at_the_projected_finish():
    # Replicata: the same page, at 1280 px and at 390 px: the running form tree's box.
    # Expectata (dreeves, 2026-11-12: "could the graphs use more of the available horizontal space? no indenting, for one
    # thing. and we could see a bit more detail if we weren't as zoomed out on the x-axis. how about end the x-axis range
    # right at the purple dashed vertical line?"): its graphs as wide as Figure 1, the page's column (until then the
    # section stopped at the text's measure, 46rem of 62rem); every graph's plot from its left edge, with no indent: its
    # axis line from 0, its y labels inside it, starting at its left edge (until then they stood in a margin of 48 of its
    # 640 units); the ETA chart's x axis ending at the purple dashed line, the projected finish: the guide's vertical at
    # the axis's right end (until then the axis ran on to the next round tick), and the CPU and pending charts, which
    # share that axis, ending there too.  And each chart drawn in CSS px, its drawing as wide and as high as it shows, so
    # that its text and margins are the sizes they say at every width (until then 640 units across: once the charts were
    # as wide as the column, its 12px labels showed at 18px, and on a phone at 7px).
    # Spec change (Opus 5.5, 2026-11-12, later; dreeves, of the value labels inside the plot: "is that standard at all to
    # put the [y]-axis annotations to the right of the [y]-axis? or were you just taking me extremely literally?", then,
    # of a proposal to drop the y axis line: "i'm guessing the axis break slashes will make no visual sense without an axis
    # line"): every graph's value labels outside its plot again, right-aligned in a margin at its left no wider than 40,
    # their right ends 6 short of its y axis, none cut off at the chart's left edge; each graph's y axis line at the
    # margin's edge, m, where its x axis starts, the same in all four graphs (the CPU and nodes pending graphs had none
    # until then); the ETA chart's slashes, shown (this box's bands break its axis), each across that line; and every
    # hour label centered on its tick, the first too.  Until then each plot started at x 0, its value labels inside it,
    # each starting 2 right of its left edge, and the first hour label started at its tick.  (And that evening the
    # graph of tasks finished, the fifth, as the others: its axes, labels and scale, and its x axis ending with the CPU
    # and pending charts' at the projected finish.)
    for width in (1280, 390):
        r = report(width)
        sp = r['span']
        assert abs(sp['svg'] - sp['column']) < 1, (width, sp['svg'], sp['column'])
        m = sp['axes']['eta'][0]
        assert 0 < m <= 40 and all(x1 == m for x1, _ in sp['axes'].values()), (width, sp['axes'])
        assert all(ys and all(a == b == m for a, b in ys) for ys in sp['yaxes'].values()), (width, sp['yaxes'])
        assert len(sp['breaks']) == 2 and all(a < m < b and shown == 'visible' for a, b, shown in sp['breaks']), (width, sp['breaks'])
        assert sp['ylabels'] and all(anchor == 'end' and x <= m - 6 and left >= 0 and right <= m for x, anchor, left, right in sp['ylabels']), (width, sp['ylabels'])
        assert sp['xanchors'] and set(sp['xanchors']) == {'middle'}, (width, sp['xanchors'])
        right = sp['axes']['eta'][1]
        assert [x for x, _ in sp['guide'][1:]] == [right, right] and sp['axes']['cpu'][1] == sp['axes']['pending'][1] == sp['axes']['rates'][1] == right, (width, sp['guide'], sp['axes'])
        assert all(abs(vw - w) < 1 and abs(vh - h) < 1 for vw, w, vh, h in sp['scale']), (width, sp['scale'])


def q_hovering_floats_the_time_on_the_x_axis():
    # Replicata: the same page at 1280 px; the pointer over the running form tree's ETA chart at its second estimate,
    # then away; over its CPU chart in its first row, then away; over its nodes pending at their second point, then away;
    # over its probability graph at its second point, then away.
    # Expectata (dreeves, 2026-11-12: "the wrapping in this screenshot is a little awkward; what if we showed the
    # timestamp more subtly and showed it floating on the x-axis matched up with the dashed vertical line on the graph
    # marking the timestamp in question that we're hovering over?"): in each chart the time under the pointer shows on
    # its x axis, on the row of its hour labels, on the dashed line: centered on it, but within the chart, where a point
    # is near its edge (since that day the plot starts at the chart's left edge); a box under it, the paper's color, a
    # little wider than the text, so that it covers the labels it sits on: over the ETA chart the estimate's clock time, over the CPU
    # chart its row's end, over the nodes pending and over the probability graph their point's (the probability graph
    # since that afternoon; dreeves: "should we have the same hover effect on all graphs consistently? it's missing on
    # the probability graph"), each local, to the minute (YYYY-MM-DD HH:MM); and away, none shows.  The tip over the ETA chart reads out the estimate without its time (no @, not the time on the
    # axis; its finish times stay, the later a date, as every line gives them), from its time so far on; the CPU key
    # has no time.  (And that evening, over the graph of tasks finished at its second point, its point's time, as the
    # pending one's.)
    r = report(1280)
    local = lambda t: time.strftime('%Y-%m-%d %H:%M', time.localtime(t))
    h = r['hovers']
    want = dict(eta=local(TREE['etas'][1][0]), cpu=local(TREE['cpu'][0][2]), pending=local(TREE['pending'][1][0]),
                rates=local(TREE['rates'][1][0]), odds=local(TREE['odds']['exists'][1][0]))
    assert sorted(h) == sorted(want), sorted(h)
    for name, got in h.items():
        assert got['shown'] and got['text'] == want[name], (name, got, want[name])
        x0, w = got['box']
        assert abs(got['y'] - got['tickY']) < 0.5 and abs(x0 + w / 2 - got['x']) < 0.5 and w > 40, (name, got)
        assert x0 <= got['cross'] <= x0 + w and 0 <= x0 and x0 + w <= got['width'], (name, got)   # on the line, within the chart
        assert not got['after']['shown'], (name, got)
    assert re.match(r'\d+h\s\d+m\s\d+s \+ ', h['eta']['tip']) and '@' not in h['eta']['tip'] and want['eta'] not in h['eta']['tip'], h['eta']['tip']
    assert '@' not in h['cpu']['cpu'] and want['cpu'] not in h['cpu']['cpu'], h['cpu']['cpu']


def q_the_prior_line_says_the_probability_now():
    # Replicata: the page 1280 px wide with SEARCHES: each box's prior line, from its prior's number on; then a hover over
    # the running form tree's probability graph at its first point, then away.
    # Expectata (dreeves, 2026-11-13: "for "Prior probability a bipartition exists: 0.5" append a right arrow and then the
    # current probability, and have it update on hover for the graph"): each line ends with its prior, an arrow and its
    # search's latest P(exists), to 2 significant figures (its prior where it has no point); over a point of the graph,
    # that point's P(exists); away, the latest again.  The line's words before the prior are not read.
    # Resultata before: the line ended with the prior.  (The numbers are compared as numbers: JS and Python write some
    # differently, 0.000012 and 1.2e-05.)
    r = report(1280)
    two = lambda p: float(format(p, '.2g'))   # to 2 significant figures
    runs = [x for x in SEARCHES['runs'] if x['state'] == 'running'] + [x for x in SEARCHES['runs'] if x['state'] != 'running']   # the boxes' order
    tails = [b['oddsTail'].split(' → ') for b in r['boxes']]
    assert len(tails) == len(runs) and all(len(t) == 2 for t in tails), tails
    want = [(e['odds']['prior'], two([e['odds']['prior'], *[p for _, _, p in e['odds']['exists']]][-1])) for e in runs]
    assert [(float(a), float(b)) for a, b in tails] == want, (tails, want)
    first, last, h = two(TREE['odds']['exists'][0][2]), two(TREE['odds']['exists'][-1][2]), r['oddsFirst']   # TREE: the first box
    assert first != last and (float(h['now']), float(h['after']['now'])) == (first, last), (first, last, h['now'], h['after']['now'])


def q_the_probability_graph_also_draws_the_search_s_own_chance():
    # Replicata: the page 1280 px wide with SEARCHES and a sweep, whose estimates give P(exists) 0.945, 0.94, 0.93 and the
    # chance that the sweep itself finds a witness 0.36, 0.3, 0.18; then a hover over the running form tree's probability
    # graph at its first point, then away.
    # Expectata (dreeves, 2026-11-27: "if the chance that the current search, the thing we're showing the ETA for, finds a
    # witness is very different from that then that should also be shown on the page. maybe the probability graph could
    # show both, with different colors?"): every box's probability graph has a second line, in another color than the
    # first, with a point for each estimate that states the search's chance (3 for the form trees and the sweep, none for
    # the searches that know only their age), and a number after its label: the latest chance to 2 significant figures,
    # a dash where the search states none; over a point of the graph, that point's; away, the latest again.  The sweep's
    # two lines are apart: 0.93 and 0.18.  The label's words are not read.
    # Resultata before: one line, P(exists); a sweep's box said 0.93 while the sweep had an 18% chance of a find.
    # Spec change that evening (dreeves, of the two lines of text over the graph: "the line with the prior should come first.
    # and let's add a black swatch after the posterier (so the end of the line stating the prior). also, wait, consistency.
    # it should be like this: Prior probability a bipartition exists: 0.91 -> 0.87 [black swatch] / Prior probability this
    # search finds one: 0.099 -> 0.089 [blue swatch]", and "round to a reasonable number of decimal places for
    # probablities, or sigfigs, rather"): the figure is the prior's line, the search's own line, the graph's title and
    # the graph, in that order; each of the two lines ends, after its last number, with a swatch in its graph line's
    # color; the search's own line gives its chance before the search and now, as the prior's line gives P(exists);
    # and all four numbers are to 2 significant figures (a prior of 0.945385133116 reads 0.95).  The chance before the
    # search is 1 - (1 - finds)(1 - prior) / (1 - exists) of the latest estimate: none found so far has probability
    # (1 - prior) / (1 - exists), and the search finds one unless none is found so far and it finds none later.
    sweep = entry('sweep', 528, 12, 'running', None, 'sweep', dict(unit='nodes', done=9.0e11, rate=4.8e8, total=band(5.6e12, 4.9e12, 6.5e12)),
                  2700.0, band(19000.0, 16000.0, 24000.0), dict(runs=11, running=11, frozen=0, ended=0, aborted=0, paused=0, found=0), '3' * 11,
                  [0.945, 0.94, 0.93], [9.6e6, 9.3e6, 9.0e6], [None] * 3, [4.7e8, 5.1e8, 4.8e8], finds=[0.36, 0.3, 0.18])
    sweep['odds']['prior'] = 0.945385133116
    searches = dict(SEARCHES, runs=SEARCHES['runs'] + [sweep])
    r = render(1280, searches)
    two = lambda p: float(format(p, '.2g'))
    runs = [x for x in searches['runs'] if x['state'] == 'running'] + [x for x in searches['runs'] if x['state'] != 'running']   # the boxes' order
    assert [b['findsPoints'] for b in r['boxes']] == [len(e['odds']['finds']) for e in runs] and sorted(b['findsPoints'] for b in r['boxes']) == [0, 0, 3, 3, 3], [b['findsPoints'] for b in r['boxes']]
    assert [b['findsNow'] for b in r['boxes'] if not b['findsPoints']] == ['—', '—'], [b['findsNow'] for b in r['boxes']]
    assert [float(b['findsNow']) for b in r['boxes'] if b['findsPoints']] == [two(e['odds']['finds'][-1][2]) for e in runs if e['odds']['finds']], [b['findsNow'] for b in r['boxes']]
    assert all(b['strokes'][0] != b['strokes'][1] for b in r['boxes']), r['boxes'][0]['strokes']
    box = next(b for b, e in zip(r['boxes'], runs) if e['search'] == 'sweep')
    assert (float(box['now']), float(box['findsNow'])) == (0.93, 0.18), (box['now'], box['findsNow'])
    assert all(b['oddsOrder'] == ['prior', 'own', 'title', 'graph'] for b in r['boxes']), r['boxes'][0]['oddsOrder']
    assert all(b['swatches'] == [[b['strokes'][0], True, True], [b['strokes'][1], True, True]] for b in r['boxes']), (r['boxes'][0]['swatches'], r['boxes'][0]['strokes'])
    before = lambda e: 1 - (1 - e['odds']['finds'][-1][2]) * (1 - e['odds']['prior']) / (1 - e['odds']['exists'][-1][2])
    assert [b['findsPrior'] for b, e in zip(r['boxes'], runs) if not e['odds']['finds']] == ['—', '—'], [b['findsPrior'] for b in r['boxes']]
    assert [float(b['findsPrior']) for b, e in zip(r['boxes'], runs) if e['odds']['finds']] == [two(before(e)) for e in runs if e['odds']['finds']], [b['findsPrior'] for b in r['boxes']]
    assert (box['prior'], box['findsPrior']) == ('0.95', '0.36'), (box['prior'], box['findsPrior'])
    first, last, h = two(TREE['odds']['finds'][0][2]), two(TREE['odds']['finds'][-1][2]), r['oddsFirst']   # TREE: the first box
    assert first != last and (float(h['finds']), float(h['after']['finds'])) == (first, last), (first, last, h['finds'], h['after']['finds'])


# a search whose last run to stop was paused (track.py pause, 2026-11-13), as the watcher writes it: 480:14's form tree of
# four runs, each stopped to be resumed
PAUSED = entry('formtree-p', 480, 14, 'paused', None, 'formtree', dict(unit='nodes', done=4200000, rate=510.25, total=band(9.1e7, 2.2e7, 4.1e8)),
               11000.0, band(170000.0, 35000.0, 800000.0), dict(runs=4, running=0, frozen=0, ended=0, aborted=0, paused=4, found=0), '2222',
               [0.49, 0.485, 0.48], [700, 740, 760], [3000, 3600, 4100], [250.5, 780.75, 510.25])


def q_a_paused_search_says_paused():
    # Replicata: the page 1280 px wide with SEARCHES and a fifth search, PAUSED: formtree-p at 480:14, as the watcher
    # writes a search whose last run to stop was paused (track.py pause): state paused, outcome null, its four runs
    # paused, its dots "2222".
    # Expectata (dreeves, 2026-11-13, of the 480:14 form tree, stopped that morning to free the cores and queued to
    # resume: "should 480:14 formtree say "paused" rather than "aborted"?", then "go ahead and generalize track.py to
    # record pause vs abort or whatever"): its box's state reads paused; its status line is the paused form, "Paused
    # after running for" its time; its runs line counts its paused runs, 4, so that its counts add up to its runs; and
    # the dots' hint, which names each color, names the paused runs beside the frozen ones, the color they share.
    # Resultata before: the runs line had no count of paused runs, and the hint named the pending color frozen alone.
    r = render(1280, dict(SEARCHES, runs=SEARCHES['runs'] + [PAUSED]))
    box = next(b for b in r['boxes'] if b['label'] == 'formtree-p')
    assert box['state'] == ['paused'], box['state']
    assert len(box['status']) == 1 and box['status'][0].startswith('Paused after running for '), box['status']
    assert re.search(r'\b4 runs: 0 running, 0 frozen, 0 ended, 0 aborted, 4 paused; 0 found\b', box['runsLine']), box['runsLine']
    assert re.search(r'frozen or paused', box['hint']), box['hint']


def check_bar_labels(b):
    ticks = b['tickRects']
    assert abs(ticks[0]['x'] - b['bar']['x']) <= 1, b['ticks']
    assert abs(ticks[-1]['right'] - b['bar']['right']) <= 1, b['ticks']
    assert all(a['right'] < z['x'] for a, z in zip(ticks, ticks[1:])), (b['ticks'], ticks)


def q_the_bar_measures_each_search_s_work_in_its_unit():
    # Replicata: the same page, at 1280 px and at 390 px (a phone's).
    # Expectata: formtree's bar counts nodes: its caption reads "4,200,000 nodes checked (510.3 nodes/s) / ~22M–410M"
    # (the nodes exact, the rate to a tenth, the total's band compact), its ticks are round numbers of nodes from 0
    # (0, 100M, ...); tilt's counts its time, the only work a search that knows nothing but its age can count: "1h 0m
    # 0s time spent / ~" and its total's band as durations, with no word of nodes, its ticks in hours from 0, the last
    # with its unit.  In each, to a CSS px: the blue part runs from the track's left end to done / end of the track
    # (end the total's upper end), the band from the total's lo to its hi, the median's tick at its median; the
    # completed formtree-sym's bar is blue to its total, 145,427 nodes, where the band has no width.  No sideways
    # scroll at either width.
    # Spec change (Opus 5.6, 2027-01-01; dreeves's "sure" to "Should the label at the right end of a work bar be rounded like
    # its caption, "46 h" instead of "45.8381 h" and "15 y" instead of "14.56799385 y"?"): the last tick is at the total's
    # upper end, as before, and its label is that end as the caption says it: 410M, 145K, 10 h, 4 h.  Until then the label
    # was that end to the node and the second: 410,000,000, 145,427, 10 h, 4.1667 h.
    for width in (1280, 390):
        r = report(width)
        tree, tilt, sym, old = r['boxes']
        text = lambda s: s.replace(' ', ' ')
        # (2026-11-12: the captions' numbers, not their words, which are dreeves's to change: he made "/ ~" "of ~" that day)
        assert numbers(tree['caption']) == ['4,200,000', '510.3', '22M–410M'], tree['caption']
        assert 'nodes' not in tilt['caption'] and numbers(tilt['caption']) in (['1', '0', '0', '1–10'], ['1', '0', '0', '1.1–10']), tilt['caption']
        assert tree['ticks'][0] == '0' and tree['ticks'][1] == '100M' and tilt['ticks'][0] == '0' and text(tilt['ticks'][-1]).endswith(' h'), (tree['ticks'], tilt['ticks'])
        for b, e, end in [(tree, TREE, '410M'), (sym, SYM, '145K'), (tilt, TILT, '10 h'), (old, OLDTILT, '4 h')]:
            work, x0, W = e['work'], b['bar']['x'], b['bar']['width']
            # December 24: use the upper endpoint even for an interval of zero width.
            hi = work['total']['hi']
            assert text(b['ticks'][-1]) == end == text(b['total']).split('–')[-1], (b['label'], b['ticks'], b['total'])
            check_bar_labels(b)
            at = lambda v: x0 + W * v / hi
            assert abs(b['done']['x'] - x0) <= 1 and abs(b['done']['right'] - at(work['done'])) <= 1, (b['label'], b['done'], end)
            assert abs(b['band']['x'] - at(work['total']['lo'])) <= 1 and abs(b['band']['right'] - at(work['total']['hi'])) <= 1, (b['label'], b['band'])
            assert abs((b['median']['x'] + b['median']['right']) / 2 - at(work['total']['median'])) <= 1, (b['label'], b['median'])
        assert text(sym['caption']).startswith('145,427 nodes checked (35.5 nodes/s)') and sym['band']['width'] <= 1, (sym['caption'], sym['band'])
        assert r['width'] <= width, (width, r['width'])


def q_work_bar_ends_at_the_actual_limit():
    # The 480:13 bar used to end at 100K. Its 50,153 processed cases should fill
    # 50,153 / 73,427 of the track. Also exercise a limit a single case past a
    # round tick, a one-item queue, and the zero-second history in the live data.
    runs = [TREE]
    for name, n, done in [('pricewalk',73427,50153), ('near',60001,50000), ('one',1,0)]:
        runs.append(dict(TREE, search=name, order=13, basis='proof-queue',
                         work=dict(unit='cases', done=done, rate=1, total=band(n,n,n))))
    runs.append(dict(OLDTILT, work=dict(unit='seconds', done=0, rate=1, total=band(0,0,0))))
    for width in (390, 1280):
        result = render(width, dict(SEARCHES, runs=runs))
        boxes = {b['label']: b for b in result['boxes']}
        for r in runs[1:4]:
            b = boxes[r['search']]
            bar, work = b['bar'], r['work']
            total = work['total']['hi']
            assert b['ticks'][-1] == f'{total:,}', b['ticks']
            check_bar_labels(b)
            assert abs(b['done']['width'] - bar['width'] * work['done'] / total) <= 1, (b['done'], bar)
            assert b['band']['width'] == 0 and abs(b['median']['x'] + b['median']['width']/2 - bar['right']) <= 1, b['median']
        zero = boxes['tilt']
        assert zero['ticks'] == ['0'] and zero['done']['width'] == zero['band']['width'] == 0, zero['ticks']
        assert result['width'] <= width, result['width']


def q_a_bar_ends_as_its_caption_s_total_does():
    # Replicata: the page at 390 and 1280 px with one search for each way a total reads: a range of nodes (TREE) and nodes
    # known exactly (SYM); a queue of 73,427 cases; 4,567 sign masks; and, with the numbers on the page that day, two ranges
    # of time, tilted's at 7232:15 and focus.py's at 480:14, and the two fixed allocations, lattice's and masked-completion's.
    # Expectata (dreeves, 2027-01-01: "sure", to "Should the label at the right end of a work bar be rounded like its caption,
    # "46 h" instead of "45.8381 h" and "15 y" instead of "14.56799385 y"?"): in every unit, the track's last label is the upper
    # end of the caption's total, character for character; a total that is one number is said once (dreeves, the same day:
    # "note the "26.83524–26.83524 d to go""); no two labels touch; and each round label between the first and the
    # last stands, to a CSS px, where the number it reads falls on the track, in hours for the times but years for focus.py's.
    # Resultata before: 410,000,000; 145,427, and 145K–145K in the caption; 45.8381 h; 14.56799385 y; 24 h; 12.0001 h.
    N = '\u202f'
    count = lambda name, unit, n: dict(TREE, search=name, basis=name, work=dict(unit=unit, done=1234, rate=0.25, total=band(n, n, n)))
    timed = lambda name, done, lo, median, hi: dict(OLDTILT, search=name, work=dict(unit='seconds', done=done, rate=1, total=band(median, lo, hi)))
    fixed = lambda name, s: dict(timed(name, s, s, s, s), basis='deadline', to_go=band(0, 0, 0), etas=[[t, x, 0, 0, 0] for t, x, *_ in OLDTILT['etas']])
    runs = [TREE, SYM, count('proof-queue', 'cases', 73427), count('masks', 'masks', 4567),
            timed('tilted', 16501.72330904007, 18335.248121155633, 33003.44661808014, 165017.23309040072),
            timed('focus.py', 224874.0671467781, 24474473.66714678, 56998218.16714678, 459730922.6671468),
            fixed('lattice', 86400.02133989334), fixed('masked-completion', 43200.242366075516)]
    want = {'formtree': ('22M–410M', '410M'), 'formtree-sym': ('145K', '145K'), 'proof-queue': ('73,427', '73,427'), 'masks': ('4,567', '4,567'),
            'tilted': ('5–46 h', '46 h'), 'focus.py': ('283 d–15 y', '15 y'), 'lattice': ('1d 0h 0m 0s', '1d 0h 0m 0s'),
            'masked-completion': ('12h 0m 0s', '12h 0m 0s')}
    unit, hi = {'tilted': 3600, 'lattice': 3600, 'masked-completion': 3600, 'focus.py': 31557600}, {e['search']: e['work']['total']['hi'] for e in runs}
    for width in (390, 1280):
        r = render(width, dict(SEARCHES, runs=runs))
        got = {b['label']: (b['total'], b['ticks'][-1]) for b in r['boxes']}
        assert got == {k: tuple(s.replace(' ', N) for s in v) for k, v in want.items()}, (width, got)
        for b in r['boxes']:
            check_bar_labels(b)
            for label, at in [*zip(b['ticks'], b['tickRects'])][1:-1]:
                v = float(label.replace('K', 'e3').replace('M', 'e6')) * unit.get(b['label'], 1)
                assert abs(at['x'] + at['width'] / 2 - b['bar']['x'] - b['bar']['width'] * v / hi[b['label']]) <= 1, (width, b['label'], label, at)
        assert r['width'] <= width, (width, r['width'])


def q_each_box_s_words_follow_its_search_s_data():
    # Replicata: the same page at 1280 px.
    # Expectata: each box's status line is its state's form alone: the running ones' gives the time so far (it goes on
    # with the clock: formtree's 3h 3m 20s at the snapshot, 75 s more by the page's clock) and the time to go; the
    # ended ones' say completed or aborted after their time.  The runs' line counts the search's runs by state, in
    # the data's numbers (formtree: 4 runs, 1 running, 0 frozen, 2 ended, 1 aborted, 0 found), and the dots' hint is
    # the one for a dot per run.  The note that the ETA is Lindy's rule alone shows for the running search of basis
    # lindy and for no other: not for the form tree's, which has an estimate of its own, nor for the ended tilt.
    r = report(1280)
    tree, tilt, sym, old = r['boxes']
    text = lambda s: s.replace(' ', ' ')
    assert len(tree['status']) == len(tilt['status']) == len(sym['status']) == len(old['status']) == 1, [b['status'] for b in r['boxes']]
    assert text(tree['status'][0]).startswith('3h 4m 35s + ') and 'to go' in tree['status'][0], tree['status']
    assert text(sym['status'][0]).startswith('Completed after running for 1h 8m 20s') and text(old['status'][0]).startswith('Aborted after running for 25m 0s'), (sym['status'], old['status'])
    # (Spec change, Fable 5.2, 2026-11-13: the line counts the paused runs too, after the aborted; searchwatch/track.py pause;
    # dreeves: "go ahead and generalize track.py to record pause vs abort or whatever".)
    assert re.match(r'4 runs: 1 running, 0 frozen, 2 ended, 1 aborted, 0 paused; 0 found; running\.', tree['runsLine']), tree['runsLine']
    assert re.match(r'2 runs: 2 running, 0 frozen, 0 ended, 0 aborted, 0 paused; 0 found; running\.', tilt['runsLine']), tilt['runsLine']
    assert all(b['hint'].startswith('One dot per run') for b in r['boxes']), [b['hint'] for b in r['boxes']]
    assert [b['lindy'] for b in r['boxes']] == [False, True, False, False], [b['lindy'] for b in r['boxes']]


def q_a_cell_s_box_briefs_its_searches():
    # Replicata: the same page; then what the section answers when a chart's box asks for the runs at 480:14
    # (progressView.want(480n, 14, put)), and at 7:3, where there is none.
    # Expectata: at 480:14 a brief of each of the two searches there, in the data's order, each its heading, its
    # state and its time so far, then, their work being counted in nodes, the bar's caption: formtree-sym's, then
    # "m*(480) ≥ 14? formtree running 3h 3m 20s" and "4,200,000 nodes checked (510.3 nodes/s) / ~22M–410M", and no
    # more.  At 7:3, an em dash alone.
    r = report(1280)
    text = [s.replace(' ', ' ') for s in r['briefs']]
    assert re.fullmatch(r'm\*\(480\) ≥ 14\? formtree-sym completed 1h 8m 20s', text[0]) and text[1].startswith('145,427 nodes checked'), text
    assert re.fullmatch(r'm\*\(480\) ≥ 14\? formtree running 3h 3m 20s', text[2]), text
    assert numbers(text[3]) == ['4,200,000', '510.3', '22M–410M'], text   # its numbers, not its words (2026-11-12)
    assert len(text) == 4, text
    assert r['none'] == ['—'], r['none']


def q_a_search_that_found_a_witness_says_so_and_links_its_entry():
    # Replicata: the page at 1280 px wide with SEARCHES plus four ended searches that found a witness (outcome 'found'):
    # 2320:13 (recorded in MSTAR.cols, m*(2320) = 13), 7360:15 (recorded in MSTAR.past, m*(7360) = 15), 64:7 (length in
    # the appendix with m*(64) = 6 < 7, so order 7 is not recorded), and an unrecorded length past MSTAR.nmax and
    # MSTAR.past (not in the appendix at all).  Then click 2320:13's result link and check progressView.want(2320n, 13).
    # Expectata (dreeves, 2026-12-10: "in the search progress section of a page, 2320:13 found a witness, correct? so
    # shouldn't it say so and link to the result there next to the ETA graphs etc?"):
    # - Every ended outcome='found' search shows data-label='found' in its summary and data-state='found' right below
    #   its ETA graph, carrying its elapsed time (8h 2m 8s for 2320:13); completed (none) and aborted (null) searches
    #   show no visible result link.
    # - Recorded finds (2320:13 and 7360:15) show an active link [data-result] to their appendix entry (#entry-2320,
    #   #entry-7360; aria-disabled='false'), and clicking 2320:13's link opens section.appendix and brings #entry-2320
    #   into the viewport with zero JS errors.
    # - Unrecorded finds (64:7 and the length absent from the appendix) show [data-result] grayed out (no href,
    #   aria-disabled='true') rather than a broken or premature anchor.
    # - progressView.want(2320n, 13) briefs the found label and #entry-2320 link.
    # Resultata before: labelOf mapped outcome='found' to 'completed', the summary said 'completed', and the status line
    # below the ETA graph said 'Completed after running for ...' with no witness-found notice or link.
    M = page.mstar_data()
    absent_n = max([M['nmax'], *[row[0] for row in M['past']]]) + 12   # 4 | absent_n, never a power of 2 or in MSTAR
    assert absent_n & (absent_n - 1) != 0, absent_n
    found_2320 = entry('bandit', 2320, 13, 'ended', 'found', 'lindy',
                       dict(unit='seconds', done=28928.77, rate=1.0, total=band(113751.0, 39802.0, 487573.0)),
                       28928.77, band(0.0, 0.0, 0.0), dict(runs=48, running=0, frozen=0, ended=41, aborted=7, paused=0, found=1),
                       '0' * 41 + '1' * 7, [0.5, 0.5, 0.5], [None] * 3, [None] * 3, [None] * 3)
    found_past = entry('tilted', 7360, 15, 'ended', 'found', 'lindy',
                       dict(unit='seconds', done=4200.0, rate=1.0, total=band(8400.0, 4600.0, 42000.0)),
                       4200.0, band(0.0, 0.0, 0.0), dict(runs=2, running=0, frozen=0, ended=2, aborted=0, paused=0, found=1),
                       '00', [0.5, 0.5, 0.5], [None] * 3, [None] * 3, [None] * 3)
    found_low = entry('future-ord', 64, 7, 'ended', 'found', 'lindy',
                      dict(unit='seconds', done=900.0, rate=1.0, total=band(1800.0, 1000.0, 9000.0)),
                      900.0, band(0.0, 0.0, 0.0), dict(runs=1, running=0, frozen=0, ended=1, aborted=0, paused=0, found=1),
                      '0', [0.5, 0.5, 0.5], [None] * 3, [None] * 3, [None] * 3)
    found_absent = entry('future-len', absent_n, 17, 'ended', 'found', 'lindy',
                         dict(unit='seconds', done=600.0, rate=1.0, total=band(1200.0, 700.0, 6000.0)),
                         600.0, band(0.0, 0.0, 0.0), dict(runs=1, running=0, frozen=0, ended=1, aborted=0, paused=0, found=1),
                         '0', [0.5, 0.5, 0.5], [None] * 3, [None] * 3, [None] * 3)
    searches = dict(SEARCHES, runs=SEARCHES['runs'] + [found_2320, found_past, found_low, found_absent])
    r = render(1280, searches)
    by_key = {(b['label'], int(b['n']), int(b['order'])): b for b in r['boxes']}
    b2320 = by_key[('bandit', 2320, 13)]
    bpast = by_key[('tilted', 7360, 15)]
    blow = by_key[('future-ord', 64, 7)]
    babsent = by_key[('future-len', absent_n, 17)]
    bsym = by_key[('formtree-sym', 480, 14)]
    bold = by_key[('tilt', 1104, 14)]
    for b in (b2320, bpast, blow, babsent):
        assert b['state'] == ['found'] and b['statusState'] == ['found'], (b['label'], b['state'], b['statusState'])
    assert '8h 2m 8s' in b2320['status'][0].replace('\u202f', ' '), b2320['status']
    assert b2320['result'] and b2320['result']['href'] == '#entry-2320' and b2320['result']['disabled'] == 'false' and b2320['result']['text'], b2320['result']
    assert bpast['result'] and bpast['result']['href'] == '#entry-7360' and bpast['result']['disabled'] == 'false' and bpast['result']['text'], bpast['result']
    assert blow['result'] and blow['result']['href'] is None and blow['result']['disabled'] == 'true', blow['result']
    assert babsent['result'] and babsent['result']['href'] is None and babsent['result']['disabled'] == 'true', babsent['result']
    assert bsym['result'] is None and bold['result'] is None, (bsym['result'], bold['result'])
    # Verify clicking 2320:13's link opens the appendix and lands on #entry-2320, and brief() carries the found state and link
    probe = r"""<script>
(async () => {
  const errs = [], sleep = ms => new Promise(r => setTimeout(r, ms));
  addEventListener('error', e => errs.push(String(e.message)));
  const sec = document.querySelector('section.progress');
  sec.querySelector('details').open = true;
  for (let i = 0; i < 120 && !window.progressView.data; i++) await sleep(50);
  const box = [...sec.querySelectorAll('.progress-run')].find(b => b.querySelector('[data-n]').textContent === '2320');
  box.querySelector('details').open = true;
  await sleep(100);
  const link = box.querySelector('.progress-status [data-state="found"] [data-result]');
  const eta = box.querySelector('.progress-eta svg'), status = box.querySelector('.progress-status');
  const belowEta = !!(eta && status && (eta.compareDocumentPosition(status) & Node.DOCUMENT_POSITION_FOLLOWING));
  const appendixBefore = document.querySelector('section.appendix details').open;
  if (link) link.click();
  await sleep(500);
  const target = document.getElementById('entry-2320'), rect = target && target.getBoundingClientRect();
  const brief = await new Promise(done => window.progressView.want(2320n, 13, done));
  const briefLink = brief[1] && brief[1].querySelector('[data-state="found"] [data-result]');
  const briefLabels = brief[0] ? [...brief[0].querySelectorAll('[data-label]')].filter(e => !e.hidden).map(e => e.dataset.label) : [];
  const pre = document.createElement('pre'); pre.id = 'harness-out';
  pre.textContent = JSON.stringify({
    errs, belowEta, appendixBefore,
    appendixAfter: document.querySelector('section.appendix details').open,
    inAppendix: !!target && target.closest('section.appendix') !== null,
    inView: !!rect && rect.top > -2 && rect.top < innerHeight,
    briefLabels, briefHref: briefLink ? briefLink.getAttribute('href') : null,
  });
  document.body.append(pre);
})();
</script>"""
    with tempfile.TemporaryDirectory(prefix='searches-found-quals-') as d:
        source = page.page().replace('<head>\n', '<head>\n' + page.PROGRESS_REMEMBERED)
        Path(d, 'index.html').write_text(source.replace('</body>', probe + '</body>'))
        page.copy_page_dir(d)
        shutil.copy(page.DATA, page.data_file(d, 'mstar.js'))
        shutil.copy(page.POW2, page.data_file(d, 'pow2.js'))
        Path(page.data_file(d, 'progress.js')).write_text('progressData(' + json.dumps(searches) + ');\n')
        dom = page.chrome(d, ['--window-size=1280,900', '--virtual-time-budget=15000', '--dump-dom',
                              'file://' + str(Path(d, 'index.html'))])
    m = re.search(r'<pre id="harness-out">(.*?)</pre>', dom, re.S)
    assert m, dom[-2000:]
    got = json.loads(html.unescape(m[1]))
    assert got == dict(errs=[], belowEta=True, appendixBefore=False, appendixAfter=True,
                       inAppendix=True, inView=True, briefLabels=['found'], briefHref='#entry-2320'), got


def q_every_live_found_search_links_to_its_recorded_appendix_entry():
    # Replicata: the real page at 1280 px wide loaded with the real pagedata/progress.js, section "Search progress"
    # opened and every ended outcome='found' search inspected against mstar.js and pow2.js.
    # Expectata: 2320:13 (bandit) shows found and links to #entry-2320; every ended outcome='found' run shows
    # data-label='found' and data-state='found', linking to a real #entry-... element inside section.appendix whenever
    # the page's data already records lo >= order, and staying disabled (no href, aria-disabled='true') otherwise.
    M, P = page.mstar_data(), page.pow2_data()
    known = {i + 1: c[0] for i, c in enumerate(M['cols'])}
    for row in M['past']:
        known[row[0]] = row[1]
    for k, c in enumerate(P['cols'], 1):
        known[1 << k] = c[0]
    probe = r"""<script>
(async () => {
  const errs = [], sleep = ms => new Promise(r => setTimeout(r, ms));
  addEventListener('error', e => errs.push(String(e.message)));
  const sec = document.querySelector('section.progress');
  sec.querySelector('details').open = true;
  for (let i = 0; i < 120 && !window.progressView.data; i++) await sleep(50);
  const runs = window.progressView.data.runs;
  const boxes = [...sec.querySelectorAll('.progress-runs .progress-run')];
  const rows = runs.map((run, i) => {
    const box = boxes[i];
    const labels = [...box.querySelectorAll('.progress-run-state [data-label]')].filter(e => !e.hidden).map(e => e.dataset.label);
    const states = [...box.querySelectorAll('.progress-status > [data-state]')].filter(e => !e.hidden).map(e => e.dataset.state);
    const a = box.querySelector('.progress-status [data-state="found"] [data-result]');
    const href = a ? a.getAttribute('href') : null;
    const target = href && href.startsWith('#') ? document.getElementById(href.slice(1)) : null;
    return {search: run.search, n: run.n, order: run.order, state: run.state, outcome: run.outcome, labels, states,
            href, disabled: a ? a.getAttribute('aria-disabled') : null,
            inAppendix: !!target && target.closest('section.appendix') !== null};
  });
  const pre = document.createElement('pre'); pre.id = 'harness-out';
  pre.textContent = JSON.stringify({errs, rows});
  document.body.append(pre);
})();
</script>"""
    with tempfile.TemporaryDirectory(prefix='searches-live-quals-') as d:
        source = page.page().replace('<head>\n', '<head>\n' + page.PROGRESS_REMEMBERED)
        Path(d, 'index.html').write_text(source.replace('</body>', probe + '</body>'))
        page.copy_page_dir(d)
        for name in ('mstar.js', 'pow2.js', 'progress.js'):
            shutil.copy(Path(page.DATA).parent / name, page.data_file(d, name))
        dom = page.chrome(d, ['--window-size=1280,900', '--virtual-time-budget=20000', '--dump-dom',
                              'file://' + str(Path(d, 'index.html'))])
    m = re.search(r'<pre id="harness-out">(.*?)</pre>', dom, re.S)
    assert m, dom[-2000:]
    got = json.loads(html.unescape(m[1]))
    assert got['errs'] == [], got['errs']
    found_rows = [row for row in got['rows'] if row['state'] == 'ended' and row['outcome'] == 'found']
    assert found_rows, 'no ended found runs in pagedata/progress.js'
    r2320 = next((row for row in found_rows if row['n'] == 2320 and row['order'] == 13), None)
    assert r2320 and r2320['labels'] == ['found'] and r2320['states'] == ['found'] and r2320['href'] == '#entry-2320' and r2320['inAppendix'], r2320
    for row in found_rows:
        assert row['labels'] == ['found'] and row['states'] == ['found'], row
        if known.get(row['n'], -1) >= row['order']:
            assert row['href'] and row['href'].startswith('#entry-') and row['disabled'] == 'false' and row['inAppendix'], row
        else:
            assert row['href'] is None and row['disabled'] == 'true', row


def q_a_page_without_the_data_file_says_so():
    # Replicata: the page at 1280 px with no pagedata/progress.js.
    # Expectata: the line that says the data file did not load shows, the snapshot's line has no time, and there is
    # no search's box.
    r = render(1280, None)
    assert r['missing'] and r['made'] == '—' and r['boxes'] == [], r


def q_work_forecasts_name_their_endpoint_and_keep_the_witness_deadline_fixed():
    # A fixed deadline measured 15 minutes before the snapshot, two known queues
    # and a legacy search share a target. The scope and exact counts must survive
    # both entry points, and the snapshot delay must not move the scheduled end.
    def sample(basis, unit, rate):
        r = copy.deepcopy(TREE)
        r.update(search=basis, basis=basis,
                 work=dict(unit=unit, done=1234, total=band(4567,4567,4567), rate=rate))
        return r
    budget = copy.deepcopy(TILT)
    budget.update(n=480, order=14, search='clock', basis='deadline', to_go=band(7200,7200,7200))
    budget['etas'] = [[t-900, x, 7200, 7200, 7200] for t,x,*_ in budget['etas']]
    r = render(1280, dict(SEARCHES, runs=[TREE, budget, sample('masks','masks',0.0321),
                                            sample('proof-queue','cases',0.00987)]))
    legacy, deadline, masks, proof = r['boxes']
    assert not legacy['scope'], legacy
    assert deadline['end'] == page.moment(MADE-900, MADE-900+7200, 0), deadline['end']
    left = page.hms(7200 - 900 - 75)
    assert deadline['toGo'] == left, deadline['toGo']
    assert any(left.replace(' ', ' ') in row and deadline['end'] in row for row in r['briefs']), r['briefs']
    for box in (deadline, masks, proof):
        assert box['end'] and box['end'] == box['tipEnd'], (box['end'], box['tipEnd'])
        assert any(box['end'] in row for row in r['briefs']), (box['end'], r['briefs'])
        assert not box['scope'] and not box['tipScope'], (box['scope'], box['tipScope'])
    # Dreeves, Dec 24. Only the mask count still includes a throughput.
    assert numbers(masks['caption']) == ['1,234','0.0321','4,567'], masks['caption']
    assert numbers(proof['caption']) == ['1,234','4,567'], proof['caption']
    for box in (masks,proof):
        assert box['caption'] in r['briefs'], r['briefs']


def q_the_whole_queue_finish_uses_the_observation_time_in_both_boxes_and_the_graph():
    # The forecast was made fifteen minutes before the watcher published the snapshot.
    # All three places should show its recorded finish interval, even with the live elapsed clock.
    proof = dict(TREE, basis='proof-queue', work=dict(unit='cases', done=1234,
                 total=band(7000,7000,7000), rate=0.25), to_go=band(7200,6900,7500))
    observed = MADE - 900
    proof['etas'] = [[t-900,x-900,7200,6900,7500] for t,x,*_ in TREE['etas']]
    r = render(1280, dict(SEARCHES, runs=[proof]))
    box, = r['boxes']
    end = page.finish(observed, observed+6900, observed+7500, 300)
    assert box['end'] == box['tipEnd'] == end, (box['end'],box['tipEnd'],end)
    # At the page's clock there are 6,225 s to the median, 5,925 to 6,525 s across the band.
    assert numbers(box['toGo']) == ['1.73','1.65–1.81'], box['toGo']
    assert any(end in row and box['toGo'].replace(' ',' ') in row for row in r['briefs']), r['briefs']
    assert not box['scope'] and not box['tipScope'], box
    assert numbers(box['caption']) == ['1,234','7,000'], box['caption']


def q_only_a_fixed_deadline_hides_its_eta_graph_and_leaves_the_other_graphs_linked():
    # The two searches have identical time estimates. Only one has a fixed deadline.
    clock = copy.deepcopy(TREE)
    clock.update(search='timed', basis='deadline', work=dict(unit='seconds', done=11000, rate=1,
                 total=band(18200,18200,18200)), to_go=band(7200,7200,7200))
    clock['etas'] = [[t, x] + [MADE + 7200 - t] * 3 for t, x, *_ in clock['etas']]
    forecast = dict(TREE, to_go=clock['to_go'], etas=clock['etas'])
    for width in (390, 1280):
        r = render(width, dict(SEARCHES, runs=[clock, forecast]))
        fixed, estimated = r['boxes']
        assert not fixed['parts']['eta'] and estimated['parts']['eta'], (width, fixed['parts'], estimated['parts'])
        assert all(v for k, v in fixed['parts'].items() if k != 'eta'), fixed['parts']
        assert fixed['toGo'] == page.hms(7200-75) and page.hms(18200).replace(' ', ' ') in fixed['caption'], fixed
        for name in ('cpu', 'pending', 'rates', 'odds'):
            hover = r['hovers'][name]
            eta, *visible = hover['linked']
            assert eta[0] == 'hidden', (width, name, eta)
            assert all(state == 'visible' and abs(x-hover['cross']) < .01 for state, x in visible), (width, name, visible)
            assert hover['after']['visible'] == 0, (width, name, hover['after'])


def q_a_cached_first_pass_snapshot_has_no_whole_search_eta():
    # A cached data file contains only the superseded per-level observations.
    # The run still shows, with its elapsed time, but those counts and ETAs cannot describe the whole search.
    old = dict(TREE, search='mixed', basis='proof-pass-32',
               work=dict(unit='cases',done=1234,rate=0.25,total=band(7000,7000,7000)))
    r = render(1280, dict(SEARCHES, runs=[TREE, old]))
    box = r['boxes'][1]
    assert box['end'] == box['toGo'] == '—' and box['etaPoints'] == 0, (box['end'],box['toGo'],box['etaPoints'])
    assert not box['scope'] and not box['tipScope'] and not numbers(box['caption']), box
    assert not box['pending']['line'], box['pending']
    brief = r['briefs'][next(i for i,row in enumerate(r['briefs']) if 'mixed' in row):]
    assert any('—' in row for row in brief) and all('1,234' not in row and 'Energy' not in row for row in brief), brief


def q_only_graphs_with_observations_show_and_take_part_in_hover():
    # Mix an empty chart with visible graphs and compare it with recorded zeros and flat lines.
    # A probability prior can be reported before either series has its first measurement.
    t, x, *_ = TREE['etas'][-1]
    sparse = dict(TREE, cpu=[], pending=[], rates=[], odds=dict(TREE['odds'], exists=[[t,x,0.5]], finds=[[t,x,0.25]]))
    empty = dict(TREE, search='empty', etas=[], to_go=None, cpu=[], pending=[], rates=[],
                 odds=dict(TREE['odds'], exists=[], finds=[]))
    zero = dict(TREE, search='zero', etas=[[t,x,0,0,0]], to_go=band(0,0,0),
                cpu=[[0,x/3600,t,0,0,1]], pending=[[t,x,0]], rates=[[t,x,0]],
                odds=dict(TREE['odds'], exists=[[t,x,0]], finds=[]))
    flat = dict(zero, search='flat', pending=[[t-60,x-60,0],[t,x,0]], rates=[[t-60,x-60,3],[t,x,3]],
                odds=dict(zero['odds'], exists=[[t-60,x-60,0.5],[t,x,0.5]]))
    r = render(390, dict(SEARCHES, runs=[sparse, empty, zero, flat]))
    for box, visible in zip(r['boxes'], ({'eta','odds'}, set(), {'eta','cpu','pending','rates','odds'},
                                           {'eta','cpu','pending','rates','odds'})):
        assert {k for k in ('eta','cpu','pending','rates','odds') if box['parts'][k]} == visible, (box['label'],box['parts'])
        assert all(v == (k in visible) for k,v in box['titles'].items()), (box['label'],box['titles'])
        assert all(box['priorShown']) and all(box['parts'][k] for k in ('bar','status','runs','dots')), box['label']
    only, absent, point, constant = r['boxes']
    assert (only['oddsPoints'], only['findsPoints'], absent['prior']) == (1,1,'0.5')
    assert (point['etaPoints'], len(point['pending']['line']), len(point['rates']['line']), point['oddsPoints']) == (1,1,1,1)
    assert all(len(constant[k]['line']) == 2 and len({y for _,y in constant[k]['line']}) == 1 for k in ('pending','rates'))
    for name in ('eta','odds'):
        h = r['hovers'][name]
        assert [v for v,x in h['linked']] == ['visible','hidden','hidden','hidden','visible'], (name,h)
        assert all(abs(x-h['cross']) < .01 for v,x in h['linked'] if v == 'visible'), (name,h)
        assert h['finds'] == '0.25' and h['after']['visible'] == 0, h


def main():
    names = sys.argv[1:] or [n for n in globals() if n.startswith('q_')]
    failed = 0
    for n in names:
        t0 = time.time()
        try:
            globals()[n]()
            # TODO: runner line; says the named qual passed, with its seconds
            print(f'Claude: "PASSED" {n} ({time.time() - t0:.1f} s)', flush=True)
        except Exception:
            failed += 1
            # TODO: runner line; says the named qual failed, with its seconds, followed by the traceback
            print(f'Claude: "FAILED" {n} ({time.time() - t0:.1f} s)\n' + traceback.format_exc(), flush=True)
    # TODO: runner summary; says how many quals passed out of how many
    print(f'Claude: "{len(names) - failed} of {len(names)} passed"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
