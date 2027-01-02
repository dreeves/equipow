// The section "Search progress" (Claude's, at dreeves's request, 2026-10-17; one box, the same for every search, since
// 2026-11-11, Fable 5.2: dreeves, "the search progress code seems like a shitshow; can you revamp it? ... anti-magic
// anti-magic anti-magic").  searchwatch/watch.py writes its data file, progress.js: one call, progressData({made, runs}),
// every entry of runs a search with the same fields (watch.py's docstring).  While the section is open a script element
// loads progress.js, again every POLL ms (a minute, or window.PROGRESS_POLL_MS, which the quals set), skipped while the
// tab is hidden; the section draws only when the snapshot changed, in place, and loads nothing while closed.  This
// browser keeps whether it last left the section open (localStorage, KEPT), and the section opens itself on load if so
// (dreeves, 2026-10-17: reloads, as Live Server's when files change, kept closing it); likewise each run's fold (FOLD,
// 2026-10-25; see remember).  Every word
// it shows is in the section's HTML (its templates); this script writes numbers, times and marks, durations with their
// units, h, d or y (dreeves, 2026-10-23), each to its uncertainty, and times so far in days, hours, minutes and seconds,
// the running ones going on with the clock (HMSFORMAT, 2026-11-07).
// Per search, by one path whatever the search (searchBox): a bar of its work, in the unit it counts its work in
// (workBar); progress.html's ETA chart (eta_chart there: dreeves's design), from its estimates; its status line; the
// machine's CPU under the chart; its nodes pending under that, and its recorded nodes/s under those (countChart,
// 2026-11-14); its runs' counts; the sea,
// one dot per run of the data's groups, each group a block of
// cells (strips below), cells of pitch px, chosen from 10 down to 2 px so that the sea is at most about 560 px tall, a
// dot a device px short of its cell (none short below 3 device px); and last its prior and its graph of P(exists)
// (oddsChart).  Which words and which number forms a box gets is a lookup by its entry's unit and basis, never a test
// of the kind of search.
// Strips: an ordered strip layout (Bederson, Shneiderman and Wattenberg 2002) on whole cells.  The groups, in order,
// fill strips across the cols; a strip's blocks share its height h, each as wide as its count needs at that height, a
// cell's gap between blocks and between strips; h is the least at which the strip's blocks fit across, and a strip
// takes the next group unless that worsens its worst block's aspect ratio.
// window.progressView holds the loads, renders, data and, per run, its layout (rects, cols, rows, pitch;
// place(group, dot): device px), the ETA chart's record x positions (etaXs, in its viewBox) and the count charts'
// point x positions (pendingXs, rateXs), for the quals.
(() => {
  const section = document.querySelector('section.progress');
  const details = section.querySelector('details');
  const runsBox = section.querySelector('.progress-runs');
  const template = section.querySelector('template.progress-run');
  const line = section.querySelector('template.progress-line');      // a snapshot's line: the status line's running form, and the tip
  const missing = section.querySelector('.progress-missing');
  const POLL = window.PROGRESS_POLL_MS || 60000;
  const wall = window.PROGRESS_CLOCK || (() => Date.now() / 1000);   // the clock, in seconds: Date's, or the quals' (as POLL)
  const KEPT = 'progress-open';                // localStorage: "1" while this browser last left the section open
  const FOLD = 'progress-fold ';               // localStorage: "1" under this, a run's program, n and order while its fold is open
  const view = window.progressView = {loads: 0, renders: 0, data: null, layouts: [], pendingTrends: new Map()};
  let poll = null, ticker = null, made = null, resizing = null, clips = 0;   // clips: the charts' clip paths made, for their ids
  // each status line's running form's time so far, as [its element, the clock time it counts from], which tick writes
  // each second as the clock goes on (statusLine; dreeves, 2026-11-07: "make it update second by second")
  let live = [];

  const pad = x => String(x).padStart(2, '0');
  const local = t => {
    const d = new Date(t * 1000);
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  };
  const stamp = t => `${local(t)}:${pad(new Date(t * 1000).getSeconds())}`;
  // HMSFORMAT (dreeves, 2026-11-07: "show elapsed time with full granularity like so: 3d 4h 5m 6s with spacing exactly
  // like that but the spaces are Narrow No-Break Spaces (unicode 8239)", "i do like the explicit hms better than colons,
  // to help distinguish from times-of-day", and "mark this with "HMSFORMAT" in the code so i can find it and fuss with it
  // myself later"): an elapsed time, known to the second, as "3d 4h 5m 6s": its days, hours, minutes and seconds from
  // the largest unit it reaches down to the second, the zeros between shown (so that the form holds still as it ticks),
  // each number with its unit's letter, and a narrow no-break space (U+202F) between them.  Unicode's CLDR has "3d 4h 5m
  // 6s" for English, Intl.DurationFormat's narrow style, with plain spaces and no zero units; in Latin Modern a thin
  // space (U+2009, &thinsp;) is as wide as U+202F (0.20 and 0.19 em, bold), but a line may break at it.
  const hms = sec => {
    assert(Number.isFinite(sec) && sec >= 0, 'an elapsed time', sec);
    const s = Math.floor(sec), parts = [[Math.floor(s / 86400), 'd'], [Math.floor(s / 3600) % 24, 'h'], [Math.floor(s / 60) % 60, 'm'], [s % 60, 's']];
    return parts.slice([86400, 3600, 60, 0].findIndex(k => s >= k)).map(([v, u]) => `${v}${u}`).join('\u202f');
  };
  // Every other figure of time to its uncertainty (dreeves, 2026-11-07: "sane number of sigfigs for everything else based
  // in a principled way on the amount of uncertainty", e.g. "15.6h - 3.1d" as "16h - 3d" and "Sun 11:39am - Tue 10:17pm"
  // as "Sun 12pm - Tue 10pm"): u, the uncertainty, half the width of an estimate's interval (spread), the one to go,
  // which the time in all and the finish times share; a duration in its unit (unitOf) to the place of the first
  // significant digit of u, but no coarser than a whole unit (places), and a day's fraction in hours, "12d 0h" (dayhour); a
  // clock time to the largest of the hour, ten minutes and the minute (STEPS) that u reaches, the hour with no minutes,
  // "12pm".  Nothing here is known to better than a second (u at least 1 s), nor a clock time to better than its minute.
  // Nor is any estimate of the time to go taken as known to better than a twentieth of it (Opus 5.6, 2027-01-01; dreeves, of
  // the D5 replay's, one number for its low end, median and high end: "note the "26.83524–26.83524 d to go". can that be
  // fixed in an anti-magic way, no new if-statements?"): that one reads "27 d".  Of the 108,995 ranges recorded by then, 18
  // lose a digit by it, "2.51–2.70 h" now "2.5–2.7 h".
  const spread = g => Math.max((g.hi - g.lo) / 2, g.lo / 20);
  // A duration's unit (dreeves, 2026-10-23: "more helpful as days or years when over like 48 or maybe 72h"): hours below
  // 72 h, days below a year of 365.25 d, years from there.  Hours and years have decimals, days never (dreeves, 2027-01-01: "i
  // don't ever want to see like "12.0d". instead of fractional days it should show hours, right? so "12d 0h" if we wanted to
  // convey "exactly 12 days""): they are whole where u reaches a day, and else days and hours, the first two parts of
  // HMSFORMAT.  Each [seconds, symbol, the bound below which it serves, the uncertainty from which it serves, its text];
  // with no uncertainty given, an axis's or the work bar's unit, the whole one.
  const places = (u, s) => Math.max(0, -Math.floor(Math.log10(Math.max(u, 1) / s)));   // decimals, in a unit of s seconds
  const decimal = (sec, u, s, symbol) => `${(sec / s).toFixed(places(u, s))}\u202f${symbol}`;   // a narrow no-break space before the unit
  const dayhour = sec => hms(sec + 1800).split('\u202f', 2).join('\u202f');                  // to the nearest hour
  const UNITS = [[3600, 'h', 72, 0, decimal], [86400, 'd', 365.25, 86400, decimal], [86400, 'd', 365.25, 0, dayhour], [31557600, 'y', Infinity, 0, decimal]];
  const unitOf = (sec, u = Infinity) => UNITS.find(([s, , top, least]) => sec / s < top && u >= least);
  const about = (sec, u) => { const [s, symbol, , , text] = unitOf(sec, u); return text(sec, u, s, symbol); };
  const ends = (a, b, dash) => [...new Set([a, b])].join(dash);       // a range's ends as they read, once if they read the same
  // a range of durations, a single unit once when both ends share it: "1–3 h", "16 h–3 d", "4d 5h–4d 7h"; or the range of a
  // work bar's total, each end written by text, its unit's function in WORK
  const range = (lo, hi, u, text = about) => ends(text(lo, u), text(hi, u), '–').replace(/\u202f(\w)(?=–.*\u202f\1$)/, '');
  const ranged = g => g ? range(g.lo, g.hi, spread(g)) : '—';         // an estimate's range ({lo, hi}), or — with none
  const hrs = h => h < 10 ? h.toFixed(1) : h.toFixed(0);             // progress.py's hrs: a tenth below 10, whole from 10
  const STEPS = [3600, 600, 60];                                      // a clock time's, in seconds: the hour, ten minutes, the minute
  const stepOf = u => STEPS.find(s => s <= Math.max(u, 60));
  const rounded = (t, step) => {                                      // the clock time t, local, to the nearest step: a Date
    const d = new Date((t + step / 2) * 1000);
    d.setMinutes(Math.floor(d.getMinutes() * 60 / step) * step / 60, 0, 0);
    return d;
  };
  const ampm = (d, step) => `${d.getHours() % 12 || 12}${step < 3600 ? ':' + pad(d.getMinutes()) : ''}${d.getHours() < 12 ? 'am' : 'pm'}`;   // "6:27am", "6pm"
  const WEEK = 7 * 86400;                // seconds
  const day = d => ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getDay()];
  // A finish time of a snapshot at t, local, as "Mon 6:27am", to its uncertainty u; but a week or more after t as its
  // date, as "2027-03-15" (dreeves, 2026-10-23: "the parenthetical needs disambiguation when >1week").
  const moment = (t, t1, u) => t1 - t < WEEK ? `${day(rounded(t1, stepOf(u)))} ${ampm(rounded(t1, stepOf(u)), stepOf(u))}` : local(t1).slice(0, 10);
  // The finish times of a snapshot at t, local, as "Mon 6:27am – 10:58pm", to their uncertainty u: the first a moment,
  // the second's weekday only when its date differs, and an end a week or more after t as its date; ends that read the
  // same, once.
  const finish = (t, t1, t2, u) => {
    const step = stepOf(u), a = rounded(t1, step), b = rounded(t2, step);
    return t2 - t < WEEK && a.toDateString() === b.toDateString() ? `${day(a)} ${ends(ampm(a, step), ampm(b, step), ' – ')}`
                                                                  : ends(moment(t, t1, u), moment(t, t2, u), ' – ');
  };
  // A snapshot's line (template.progress-line), into el's fields: the snapshot's time t, its seconds of running so far
  // x and its estimate g of the seconds to go ({lo, hi}; null: none), as the frozen, paused, completed and aborted forms
  // take them too.
  const fill = (el, field, text) => { for (const e of el.querySelectorAll(`[data-${field}]`)) e.textContent = text; };
  const snapshot = (el, t, x, g, fixed = false) => {
    fill(el, 'so-far', hms(x));
    if (fixed) {
      fill(el, 'to-go', hms(g.median));
      fill(el, 'sum', hms(x + g.median));
      fill(el, 'done', moment(t, t + g.median, 0));
      return;
    }
    fill(el, 'to-go', ranged(g));
    fill(el, 'sum', g ? range(x + g.lo, x + g.hi, spread(g)) : '—');
    fill(el, 'done', g ? finish(t, t + g.lo, t + g.hi, spread(g)) : '—');
  };
  // A point on the median's course past a run's last record, the dashed line its ETA chart draws there, into el's
  // fields as snapshot writes a record's: the clock t, the seconds of running x and the median's seconds to go m, so
  // that the time in all and the finish time are the median's, each to the record's uncertainty u.
  const course = (el, t, x, m, u) => {
    fill(el, 'so-far', hms(x));
    fill(el, 'to-go', about(m, u));
    fill(el, 'sum', about(x + m, u));
    fill(el, 'done', moment(t, t + m, u));
  };
  const num = v => String(Number(v.toPrecision(12)));
  const pct = v => `${+(100 * v).toFixed(4)}%`;
  const tickStep = top => {                                           // progress.py's tick_step
    const e = Math.floor(Math.log10(top / 5));
    return [1, 2, 5, 10].map(m => m * 10 ** e).find(step => top / step <= 5);
  };
  // round ticks of a count from 0 to the first at or past top, tickStep apart but at least 1 (whole things: the pool
  // chart's boxes, 2026-11-03, and the work bar's nodes, 2026-11-06)
  const countStep = top => Math.max(1, tickStep(top));
  const countTicks = top => {
    const step = countStep(top);
    return Array.from({length: Math.ceil(top / step) + 1}, (_, i) => i * step);
  };
  // each axis's round ticks in the unit of its largest value (unitOf; dreeves, 2026-10-23), as hours, and their labels,
  // the last with the unit: the x axis's up past its top, the y axis's up to its cap (the ETA chart's axes, and the pool
  // chart's x axis, 2026-11-03)
  const axis = top => {
    const [s, u] = unitOf(top * 3600), k = s / 3600, step = tickStep(top / k);
    const ticks = Array.from({length: Math.floor(top / k / step) + 1}, (_, i) => step * i);
    return [ticks.map(v => v * k), ticks.map((v, i) => num(v) + (i === ticks.length - 1 ? '\u202f' + u : ''))];
  };
  const assert = (ok, ...what) => { if (!ok) throw new Error(JSON.stringify(what).replace(/"/g, "'")); };   // as mstar-section.js's
  const NS = 'http://www.w3.org/2000/svg';
  const set = (el, attrs) => { for (const k in attrs) el.setAttribute(k, typeof attrs[k] === 'number' ? attrs[k].toFixed(2) : attrs[k]); return el; };
  const make = (tag, attrs, text) => { const e = set(document.createElementNS(NS, tag), attrs); if (text !== undefined) e.textContent = text; return e; };
  const xy = ps => ps.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' ');   // a polyline's or polygon's points
  // a count compact, "250K" (the work bar's ticks and its total's range)
  const compact = new Intl.NumberFormat('en-US', {notation: 'compact'});

  function load() {
    view.loads += 1;
    const s = document.createElement('script');
    s.src = 'pagedata/progress.js?' + Date.now();
    s.onload = () => s.remove();
    s.onerror = () => { s.remove(); missing.hidden = false; answer(() => [missing.cloneNode(true)]); };
    document.head.appendChild(s);
  }
  // The runs at a target, for the charts' boxes (page/shared.js, 2026-11-04; dreeves's README, [CEL]: "If the cell is
  // black... maybe just summarize the search efforts so far?"): want(n, m, put) loads progress.js, then puts, for each
  // run of the order m at the length n (a BigInt), its brief; — if none is at that target; or, if progress.js does not
  // load, this section's line that says so.  The section draws the data as it does any (render, below).
  const wants = [];
  view.want = (n, m, put) => { wants.push([n, m, put]); load(); };
  const answer = f => wants.splice(0).forEach(([n, m, put]) => put(f(n, m)));
  // Each length's known lower bound on the page (mstar.js and pow2.js), by its digits, matching page/appendix.js's
  // sources, so a search that found a witness links to its appendix entry only once that result is recorded there.
  const KNOWN = new Map([
    ...[...mstarRows()].map(([n, [lo]]) => [String(n), lo]),
    ...POW2.cols.map(([lo], i) => [String(2n ** BigInt(i + 1)), lo]),
  ]);
  // A run's state as its fold's summary and status line name it: running, paused or frozen, or, ended, found if it
  // found a witness (dreeves, 2026-12-10), completed if it recorded another outcome, else aborted (dreeves, 2026-10-25)
  const ENDED = new Map([[null, 'aborted'], ['found', 'found']]);
  const labelOf = run => run.state !== 'ended' ? run.state : (ENDED.get(run.outcome) ?? 'completed');
  // Into a search's box (box) its fold's summary: its question, its label and its state
  function heading(box, run) {
    for (const e of box.querySelectorAll('[data-label]')) e.hidden = e.dataset.label !== labelOf(run);
    box.querySelector('[data-n]').textContent = run.n;
    box.querySelector('[data-order]').textContent = run.order;
    box.querySelector('[data-program]').textContent = run.search;
  }

  // Each second while the section is open: the snapshot's age, and each running form's time so far (live) still on the
  // page, from the clock (wall); none before the first snapshot
  function tick() {
    if (made === null) return;
    const now = wall();
    section.querySelector('[data-age]').textContent = hms(now - made);
    live = live.filter(([e]) => e.isConnected);
    for (const [e, origin, read = hms] of live) e.textContent = read(Math.max(0, now - origin));
  }

  // First estimate of the new view, 2026-12-28 22:14:28 PST. Keep it here because
  // watch.py thins old estimates. The ledger and the forecast always cover the original queue.
  const restart = {
    time: 1798524868, elapsed: 1011962.5, certified: 52015, unresolved: 1, pending: 21411,
    eta: [3219157.9, 2982069.1, 3525788.6], prior: 0.0043813377559449255,
    dots: '20000000011111111222222221111111111111111112222222221211211112222222222333133333123',
  };
  function fresh(run) {
    const {time, elapsed, certified, unresolved, pending, eta, prior, dots} = restart;
    if (run.search !== 'pricewalk' || run.n !== 480 || run.order !== 13 || run.etas.at(-1)?.[0] < time) return run;
    const {work, odds} = run, q = work.queue;
    const total = Object.fromEntries(Object.entries(work.total).map(([k, v]) => [k, v - certified]));
    assert(run.basis === 'proof-queue' && work.unit === 'cases' && q.certified >= certified &&
           work.done === q.certified + q.unresolved && work.done + q.pending === work.total.median &&
           Object.values(total).every(v => v === pending + unresolved), work);
    const later = rows => rows.filter(([t]) => t > time).map(([t, x, ...v]) => [t, x - elapsed, ...v]);
    const series = (values, rows) => [[time, 0, ...values], ...later(rows)];
    const hours = elapsed / 3600;
    const cpu = run.cpu.filter(([, end]) => end > hours)
      .map(([a, b, ...v]) => [Math.max(0, a - hours), b - hours, ...v]);
    // The nine active runs carry on. Dots are in start order, so later runs append to this list.
    const [all] = run.groups;
    assert(run.groups.length === 1 && all.length >= dots.length &&
           [...dots].every((d, i) => d === '3' || d === all[i]), all);
    const kept = [...all].filter((_, i) => i >= dots.length || dots[i] === '3').join('');
    const counts = Object.fromEntries(run.statuses.map((s, i) => [s, kept.split(String(i)).length - 1]));
    const runs = {...run.runs, runs: kept.length, ended: counts.settled, aborted: counts.open,
                  paused: counts.pending - run.runs.frozen};
    return {...run, so_far: run.so_far - elapsed, cpu, runs, counts, groups: [kept],
      work: {...work, total, done: work.done - certified, queue: {...q, certified: q.certified - certified}},
      etas: series(eta, run.etas), pending: series([pending], run.pending),
      finished: series([unresolved], run.finished.map(([t, x, n]) => [t, x, n - certified])),
      odds: {prior, since: time, exists: series([prior], odds.exists), finds: later(odds.finds)}};
  }

  window.progressData = data => {
    missing.hidden = true;
    // Older snapshots counted work for one capped pass. Its elapsed clock and its other graphs still apply.
    const runs = data.runs.map(r => r.basis.startsWith('proof-pass-')
      ? {...r, work: null, etas: [], to_go: null, pending: [], finished: []} : fresh(r));
    answer((n, m) => {
      const here = runs.filter(r => BigInt(r.n) === n && r.order === m);
      return here.length ? here.flatMap(run => brief(run, data.made)) : ['—'];
    });
    if (data.made === made) return;
    made = data.made;
    // running runs first, the rest in the data's order (2026-11-06: the one live run had been listed 10th of 22)
    view.data = {...data, runs: [...runs.filter(r => r.state === 'running'), ...runs.filter(r => r.state !== 'running')]};
    render();
  };

  function render() {
    const data = view.data;
    view.renders += 1;
    section.querySelector('[data-made]').textContent = stamp(data.made);
    // the new runs are built beside the old ones, then swapped in at once, so no layout in between sees a shorter page
    // (dreeves, 2026-10-26: "Every time the graph updates the page scrolls itself": sea's width read had laid out the
    // page with only the runs rebuilt so far, and the browser pulled the scroll position up to fit it)
    const drawn = data.runs.map(run => searchBox(run, data.made));
    view.layouts = drawn.map(d => d.layout);
    runsBox.replaceChildren(...drawn.map(d => d.box));
    // every y label laid out within its margin (ETA_L), or an error: not a label cut off at its chart's edge (2026-11-12)
    // ETA_L is now the minimum; each label's right-aligned x is its actual measured slot (2026-11-15).
    for (const t of runsBox.querySelectorAll('text.ytick')) assert(t.getComputedTextLength() <= +t.getAttribute('x'), 'a y label wider than its margin', t.textContent);
    tick();                                   // the age and the times so far as of now, not the snapshot's, at once
  }

  // The heading and summary rows shared by a cell's brief and the full search box; no charts are drawn here.
  function summaryBox(run, made) {
    const box = template.content.firstElementChild.cloneNode(true);
    box.dataset.runState = run.state;
    heading(box, run);
    staleView(box, run);
    statusLine(box, run, made);
    if (run.work) workBar(box, run.work, run.basis);
    const tip = box.querySelector('[data-tip]');
    tip.replaceChildren(line.content.cloneNode(true));
    return box;
  }

  // A search's box, every search's the same (see the top): the box's template, filled from the search's entry.  Its
  // dots are its runs, a dot each, under the line of their counts, and the note that its ETA is Lindy's rule alone is
  // its basis's (lindy.py's), shown while it runs (the stylesheet's).
  function searchBox(run, made) {
    const box = summaryBox(run, made);
    // a run's charts and status line fold under its heading (dreeves, 2026-10-23: "i don't want to see frozen
    // graphs" and "i don't want graphs to magically disappear"), the fold as this browser last left it, whatever the
    // run's state (remember; dreeves, 2026-10-25); a run not running grayed; the summary names the state, an ended
    // run completed if it recorded an outcome, else aborted (dreeves, 2026-10-25: "can these be clearer when
    // collapsed about what's paused/completed/aborted/running?")
    remember(box.querySelector('details'), `${FOLD}${run.search} ${run.n} ${run.order}`);
    runsLine(box, run);
    const layout = sea(box, run);
    const axes = {eta: etaAxis(run), cpu: {ticks: [1, 0], labels: ['100%', '0']},
                  pending: countAxis(run.pending), rates: countAxis(run.rates), odds: oddsAxis(run)};
    layout.labels = Object.values(axes).flatMap(a => a.labels);
    const L = layout.left = chartMargin(layout.labels);
    layout.etaXs = etaChart(box.querySelector('.progress-eta'), run, L, axes.eta);
    cpuChart(box.querySelector('.progress-cpu'), run, L, axes.cpu);
    layout.pendingXs = countChart(box.querySelector('.progress-pending'), run, run.pending, L, axes.pending);
    layout.rateXs = countChart(box.querySelector('.progress-rates'), run, run.rates, L, axes.rates);
    box.querySelector('[data-lindy]').hidden = run.basis !== 'lindy';
    layout.oddsXs = oddsChart(box.querySelector('.progress-odds'), run, L, axes.odds);
    linkCharts(box, L, run);
    return {box, layout};
  }

  // A search's brief, for a chart's box (want): its heading, its state and its time so far, then the row its work's
  // unit picks: the bar's caption where it counts nodes, the status line where its work is its time (which the caption
  // would say twice)
  const countedRows = ['.progress-bar-caption', '.progress-status'];
  const BRIEF_ROWS = {nodes: ['.progress-bar-caption'], seconds: ['.progress-status'], masks: countedRows, cases: countedRows};
  function brief(run, made) {
    const box = summaryBox(run, made), said = document.createElement('p');
    said.append(...box.querySelector('summary h3').childNodes, ' ', ...box.querySelector('summary').querySelectorAll(':scope > span'),
                ' ', hms(run.so_far));
    const rows = run.work ? BRIEF_ROWS[run.work.unit] : ['.progress-status'];
    return [said, ...rows.map(row => box.querySelector(row))];
  }

  // A search's runs: the line of their counts by state and of what they found, below the CPU chart, and the
  // dots' hint, a dot per run (the templates progress-track and progress-track-hint)
  function runsLine(box, run) {
    const counts = section.querySelector('template.progress-track').content.cloneNode(true);
    for (const e of counts.querySelectorAll('[data-attempt-count]')) {
      const key = e.dataset.attemptCount;
      e.textContent = key === 'found' && run.work?.queue?.reports === false ? '—' : run.runs[key].toLocaleString('en-US');
    }
    counts.querySelector('[data-search-state]').textContent = run.state;
    box.querySelector('[data-track-line]').replaceChildren(counts);
    const hint = section.querySelector('template.progress-track-hint').content;
    box.querySelector('[data-readout]').replaceChildren(hint.cloneNode(true));
    box.querySelector('canvas').setAttribute('aria-label', hint.textContent.trim());
  }

  // A search's work bar (dreeves, 2026-11-06: "i don't like how that progress bar looks. can you revamp it in a way that
  // makes sense to you? also bring back a subtle tick for the median finish time. bigger picture: should that progress
  // bar be measuring amount of work, not time? the ETA graph is for time. we can still have a 90% CI for amount of work
  // remaining, right?"), every search's since 2026-11-11, from its latest estimate's work, {unit, done, rate, total:
  // {median, lo, hi}}: a track from 0 to the upper end of the total's interval; blue up
  // to the work done; the total's band purple, its median a tick; the caption's blue part and (since 2026-11-12) its
  // purple part its unit's (template.progress-unit), with the work done, exact, and its rate, then the total's range.
  // How a unit's numbers read: nodes as counts, the ticks and the range compact (500M, 1B); seconds
  // as times, the work done as the time so far is written (hms) and the ticks and the range as the ETA chart's.
  // A total above zero reads the same in the caption and at the track's end (Opus 5.6, 2027-01-01; dreeves: "sure", to "Should the label
  // at the right end of a work bar be rounded like its caption, "46 h" instead of "45.8381 h" and "15 y" instead of
  // "14.56799385 y"?"): nodes compact, cases and masks exact, a time to the uncertainty of the time to go, as the time in all
  // in the status line (about), and a fixed allocation, known to the second, as the time so far is (hms).
  // Keep a full step free for the right-aligned endpoint, even when it nearly coincides with a round tick.
  const barTicks = (end, step, label) => Array.from({length: Math.floor(end / step)}, (_, i) => [i * step, label(i * step)]);
  const counted = {ticks: end => barTicks(end, countStep(end), compact.format), done: v => v.toLocaleString('en-US')};
  const queue = {...counted, total: counted.done, rate: v => v.toLocaleString('en-US', {maximumSignificantDigits: 3})};
  const timed = {ticks: end => { const [s] = unitOf(end); return barTicks(end, s * tickStep(end / s), v => num(v / s)); }, done: hms};
  const WORK = {nodes: {...counted, total: compact.format}, seconds: {...timed, total: about},
                masks: queue, cases: queue, deadline: {...timed, total: hms}};
  function workBar(box, work, basis) {
    const {done, rate, total} = work, unit = basis === 'deadline' ? 'deadline' : work.unit, form = WORK[unit];
    assert(form && [done, rate, total.lo, total.median, total.hi].every(Number.isFinite) && 0 <= done && done <= total.lo &&
           total.lo <= total.median && total.median <= total.hi, work);
    for (const [part, key] of [['spent', work.unit], ['total', unit]])
      box.querySelector(`.progress-bar-caption .${part}`).replaceChildren(section.querySelector(`template.progress-unit[data-unit~="${key}"][data-part="${part}"]`).content.cloneNode(true));
    const end = total.hi, position = v => pct(end && v / end), u = spread({lo: total.lo - done, hi: total.hi - done});   // the uncertainty of what is left
    const ticks = end ? [...form.ticks(end), [end, form.total(end, u)]] : [[0, '0']];
    const part = name => box.querySelector(`[data-bar="${name}"]`);
    part('done').style.width = position(done);
    part('band').style.left = position(total.lo);
    part('band').style.width = position(total.hi - total.lo);
    part('median').style.left = position(total.median);
    part('ticks').replaceChildren(...ticks.map(([v, label]) => {
      const tick = document.createElement('span');
      tick.style.left = position(v);
      tick.textContent = label;
      return tick;
    }));
    fill(box, 'bar-done', form.done(done));
    fill(box, 'work-rate', form.rate?.(rate) ?? rate.toLocaleString('en-US', {maximumFractionDigits: 1}));
    fill(box, 'bar-range', range(total.lo, total.hi, u, form.total));
    const q = work.queue;
    if (q) {
      for (const t of section.querySelectorAll('template[data-queue-verdicts]'))
        box.querySelector('.progress-bar-caption').append(' ', t.content.cloneNode(true));
      for (const e of box.querySelectorAll('[data-prior-note]')) e.hidden = q.reports;
      for (const e of box.querySelectorAll('[data-verdicts]')) e.hidden = q.certified == null;
      for (const k of ['certified', 'unresolved']) fill(box, k, q[k]?.toLocaleString('en-US') ?? '');
    }
  }

  // A run's status line (p.progress-status), below its ETA chart, and in a chart's box as its brief's row (brief): only
  // its state's form shown, naming the state as its fold's summary does (dreeves, 2026-10-26: "can you change those
  // instances of "ended" to "aborted" or "completed" as appropriate?"), the running form a snapshot's line
  // (template.progress-line); its fields a snapshot's at the run's stale time or else made, the snapshot's time, its
  // time so far and its estimate to go (render's lines until 2026-11-06, when brief came to brief it too); the running
  // form's time so far live (dreeves, 2026-11-07: "make it update second by second"), counted from the clock time the
  // run would have started at, as of its data, the form shown only for a running run
  function statusLine(box, run, made) {
    const status = box.querySelector('.progress-status');
    for (const e of status.querySelectorAll('[data-state]')) e.hidden = e.dataset.state !== labelOf(run);
    status.querySelector('[data-state="running"]').replaceChildren(line.content.cloneNode(true));
    if (run.basis === 'deadline' || run.basis === 'proof-queue') {
      const [observed, elapsed] = run.etas.at(-1);
      const g = run.to_go, fixed = run.basis === 'deadline';
      snapshot(status, observed, elapsed, g, fixed);
      const left = (seconds, age) => Math.max(0, seconds - age);
      const u = spread(g);
      const read = fixed ? age => hms(left(g.median, age)) :
        age => `${about(left(g.median, age), u)} (${range(left(g.lo, age), left(g.hi, age), u)})`;
      const remaining = status.querySelector('[data-state="running"] [data-to-go]');
      remaining.textContent = read(Math.max(0, wall() - observed));
      live.push([remaining, observed, read]);
    } else {
      snapshot(status, run.stale ?? made, run.so_far, run.to_go);
    }
    live.push([status.querySelector('[data-state="running"] [data-so-far]'), (run.stale ?? made) - run.so_far]);
    const link = status.querySelector('[data-result]');
    const key = String(run.n), recorded = (KNOWN.get(key) ?? -1) >= run.order;
    const entry = recorded ? ENTRY.get(key) : undefined;
    assert(!recorded || entry !== undefined, 'a known length with no appendix entry', key, run.order);
    const id = entry && entry.querySelector(':scope > p.entry')?.id;
    assert(!recorded || Boolean(id), 'an appendix entry with no id', key);
    if (id) link.setAttribute('href', `#${id}`); else link.removeAttribute('href');
    link.setAttribute('aria-disabled', String(!id));
  }

  // a run whose survey failed or ran past its limit (progress.py's snapshot, 2026-10-30) shows its last good data,
  // marked stale with their time, which its status line then gives as well; a data file written before then has no
  // stale field, its runs fresh (== null: null or absent)
  function staleView(box, run) {
    const mark = box.querySelector('[data-stale]');
    mark.hidden = run.stale == null;
    mark.querySelector('[data-stale-at]').textContent = run.stale == null ? '' : stamp(run.stale);
  }

  function strips(sizes, W) {
    const sum = a => a.reduce((s, v) => s + v, 0);
    const widths = (g, h) => g.map(s => Math.min(W, Math.max(1, Math.ceil(s / h))));
    const fit = g => {
      let h = Math.max(1, Math.ceil(sum(g) / Math.max(1, W - g.length + 1)));
      while (sum(widths(g, h)) + g.length - 1 > W) h++;
      return h;
    };
    const worst = (g, h) => Math.max(...widths(g, h).map(w => Math.max(w / h, h / w)));
    const rects = [];
    let i = 0, y = 0;
    while (i < sizes.length) {
      let g = [sizes[i]], h = fit(g), j = i + 1;
      while (j < sizes.length && 2 * g.length + 1 <= W) {
        const g2 = g.concat(sizes[j]), h2 = fit(g2);
        if (worst(g2, h2) > worst(g, h)) break;
        g = g2; h = h2; j++;
      }
      let x = 0;
      for (const w of widths(g, h)) { rects.push({x, y, w, h}); x += w + 1; }
      y += h + 1;
      i = j;
    }
    return {rects, rows: Math.max(1, y - 1)};
  }

  function sea(box, run) {
    const canvas = box.querySelector('canvas');
    const css = getComputedStyle(section);
    const colors = run.statuses.map(s => css.getPropertyValue('--progress-' + s).trim());
    const groups = run.groups, sizes = groups.map(g => g.length);
    // the section's own width: a folded canvas has none, and nor has the list of runs while the section is folded, as
    // it is when a chart's box has the data loaded (want, above; runsBox's width until 2026-11-04)
    const Wpx = section.clientWidth, dpr = window.devicePixelRatio || 1;
    let L = null;
    for (let pitch = 10; pitch >= 2 && !L; pitch--) {
      const cols = Math.max(1, Math.floor(Wpx / pitch)), S = strips(sizes, cols);
      if (S.rows * pitch <= 560 || pitch === 2) L = {...S, cols, pitch};
    }
    const cell = L.pitch * dpr, size = Math.round(cell) >= 3 ? Math.round(cell) - 1 : Math.max(1, Math.round(cell));   // no gap below 3 px: a 1-px dot in a 2-px cell reads as white
    L.cell = cell;
    L.size = size;
    L.place = (gi, j) => {
      const r = L.rects[gi];
      return [Math.round((r.x + j % r.w) * cell), Math.round((r.y + Math.floor(j / r.w)) * cell), size];
    };
    canvas.style.height = L.rows * L.pitch + 'px';
    canvas.width = Math.round(Wpx * dpr);
    canvas.height = Math.round(L.rows * L.pitch * dpr);
    const ctx = canvas.getContext('2d');
    groups.forEach((g, gi) => {
      for (let j = 0; j < g.length; j++) {
        const [x, y] = L.place(gi, j);
        ctx.fillStyle = colors[+g[j]];
        ctx.fillRect(x, y, size, size);
      }
    });
    const readout = box.querySelector('[data-readout]'), hint = [...readout.childNodes];
    canvas.addEventListener('mousemove', ev => {
      const b = canvas.getBoundingClientRect();
      const col = Math.floor((ev.clientX - b.left) / L.pitch), row = Math.floor((ev.clientY - b.top) / L.pitch);
      const gi = L.rects.findIndex(r => col >= r.x && col < r.x + r.w && row >= r.y && row < r.y + r.h);
      if (gi < 0 || (row - L.rects[gi].y) * L.rects[gi].w + col - L.rects[gi].x >= sizes[gi]) { readout.replaceChildren(...hint); return; }
      const code = document.createElement('code');
      code.textContent = run.keys[gi] || '∅';
      const parts = [code];
      run.statuses.forEach((s, i) => {
        let k = 0;
        for (const c of groups[gi]) if (+c === i) k++;
        if (!k) return;
        const sw = document.createElement('span');
        sw.className = 'progress-sw';
        sw.dataset.status = s;
        parts.push(sw, document.createTextNode(k.toLocaleString('en-US')));
      });
      readout.replaceChildren(...parts);
    });
    canvas.addEventListener('mouseleave', () => readout.replaceChildren(...hint));
    return L;
  }

  // The ETA chart's x axis: hours of running, from 0 to the projected finish (the last record's elapsed + ETA, the purple
  // dashed line, or the time so far if later), its round ticks within that, and its scale across the chart's width, from
  // the margin ETA_L, which holds the y labels (dreeves, 2026-11-12: "could the graphs use more of the available
  // horizontal space? no indenting, for one thing. ... how about end the x-axis range right at the purple dashed
  // vertical line?"; until then from a margin of 48 of 640 units to the round tick past the projected finish, and a
  // margin of 72 on the right, for the labels at the latest record commented out on 2026-10-17; then, that afternoon,
  // from the chart's left edge, the y labels inside the plot, until dreeves asked "is that standard at all to put the
  // [y]-axis annotations to the right of the [y]-axis?" and said, of dropping the y axis line, "i'm guessing the axis
  // break slashes will make no visual sense without an axis line"): ETA_L 40 CSS px, for the widest y label drawn that
  // day, "0.04 h", 30 px, and 6 between it and the axis; the CPU and pending charts under it share them, so that they
  // line up (2026-11-07), and the probability graph has the same margins.  ETA_R: room for the
  // last hour label's half.  A chart's width W (chartWidth): each chart draws in CSS px, its viewBox as wide and as high
  // as it shows (sized), so that its text and margins are the sizes they say at every width (since 2026-11-12; until then
  // every chart drew 640 units across, so that its 12px text showed at 18px once the charts went as wide as the page's
  // column that day, and at 7px on a phone); a pointer's place in a chart, svgX.
  // Since 2026-11-15, ETA_L is a minimum: a search's five charts share the margin measured from all their labels.
  const ETA_L = 40, ETA_R = 16;
  const chartWidth = () => { const W = section.clientWidth; assert(W > 0, 'a chart with no width', W); return W; };
  const sized = (svg, W, H) => svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const svgX = (svg, ev) => { const b = svg.getBoundingClientRect(); return (ev.clientX - b.left) * svg.viewBox.baseVal.width / b.width; };
  // The ETA chart's tip past the last record advances from it in whole minutes.
  const advanceBy = (x, end, hour) => 60 * Math.round(60 * Math.max(0, x - end) / hour);
  function etaMax(run) {
    const last = run.etas[run.etas.length - 1];
    return Math.max(run.so_far / 3600, 1 / 3600, ...(last ? [(last[1] + last[2]) / 3600] : []));
  }
  // One linear time scale for every search, from its start to its projected finish (dreeves, 2026-12-27: "yes to
  // killing the x-axis break").  From 2026-12-22 until then a queue search whose forecast outlasted its history split
  // the scale at its last estimate, half the plot each, so that slopes could not be compared across "now".
  function etaX(run, W, L) {
    const xmax = etaMax(run);
    const [xticks, xlabels] = axis(xmax);
    return {xmax, xticks, xlabels, X: x => L + (W - L - ETA_R) * x / xmax};
  }
  // A chart's hour labels along its foot, on the row y, each centered on its tick; its value labels in the margin left
  // of its y axis, each right-aligned 6 short of it, 4 below its value, so centered on its gridline (2026-11-12); and its
  // y axis's line, at the margin's edge, from y1 to y2 (every chart's since that day: the CPU and pending charts' had none)
  const xLabels = (ticks, labels, X, y) => ticks.map((v, i) => make('text', {class: 'xtick', x: X(v), y, 'text-anchor': 'middle'}, labels[i]));
  const yLabels = (ticks, labels, Y, L) => ticks.map((v, i) => make('text', {class: 'ytick', x: L - 6, y: Y(v) + 4, 'text-anchor': 'end'}, labels[i]));
  const yAxis = (y1, y2, L) => make('line', {class: 'yaxis', x1: L, y1, x2: L, y2});

  // Measure actual axis strings with the chart's text style, outside every fold so closed graphs have widths too.
  // The hidden SVG is connected only for measurement and contributes no page space. Every chart keeps this same L.
  function chartMargin(labels) {
    const svg = make('svg', {class: 'progress-eta', width: 0, height: 0, 'aria-hidden': 'true',
                             style: 'position:absolute;visibility:hidden;pointer-events:none'});
    const texts = labels.map(label => make('text', {}, label));
    svg.append(...texts);
    section.append(svg);
    const widths = texts.map(text => text.getComputedTextLength());
    svg.remove();
    const L = Math.max(ETA_L, Math.ceil(Math.max(...widths) + 6));
    // TODO: the labels must leave positive horizontal room for the chart.
    assert(L < chartWidth() - ETA_R, 'Spatium graphici insufficiens', L);
    return L;
  }

  const countAxis = rows => {
    const ticks = countTicks(Math.max(1, ...rows.map(r => r[2])));
    return {ticks, labels: ticks.map(v => compact.format(v))};
  };
  const oddsAxis = run => {
    const top = Math.max(0.01, ...run.odds.exists.map(([, , p]) => p), ...run.odds.finds.map(([, , p]) => p)), step = tickStep(top);
    const ticks = Array.from({length: Math.ceil(top / step - 1e-9) + 1}, (_, i) => i * step);
    return {ticks, labels: ticks.map(num)};
  };

  // The time under the pointer, floating on an aligned chart's x axis (the ETA, CPU and pending charts'), on the dashed
  // line through the pointer (dreeves, 2026-11-12: "what if we showed the timestamp more subtly and showed it floating
  // on the x-axis matched up with the dashed vertical line on the graph marking the timestamp in question that we're
  // hovering over?"; until then the ETA chart's tip and the CPU key gave it in words): the group g's text the clock time
  // t, local, to the minute, on the row y of the hour labels, centered on x but within the chart, over a box of the
  // paper's color a little wider than the text, which covers the labels it sits on.
  function stampAt(g, x, y, t) {
    const text = g.querySelector('text');
    g.dataset.time = t;                     // retained for the linked cursor; each label names its actual sample
    text.textContent = local(t);
    const W = g.ownerSVGElement.viewBox.baseVal.width, w = text.getComputedTextLength() + 8, cx = Math.min(W - w / 2, Math.max(w / 2, x));
    set(text, {x: cx, y});
    set(g.querySelector('rect'), {x: cx - w / 2, y: y - 11, width: w, height: 15});
    g.setAttribute('visibility', 'visible');
  }

  // The ETA's axis geometry and labels are computed once, for measurement and drawing together.
  function etaAxis(run) {
    const pts = run.etas.map(([t, x, m, lo, hi]) => [t, x / 3600, m / 3600, lo / 3600, hi / 3600]);
    const H = 240, T = 14, B = 30, HEAD = 1.1, TOP = 40, GAP = 10;
    const now = run.so_far / 3600, last = pts[pts.length - 1], xmax = etaMax(run);
    // the y axis's cap: a bit above the projected finish, the guide's level, and the elapsed time (dreeves, 2026-10-23:
    // "truncate the y-axis a bit above the horizontal purple dashed line"); anything taller goes to the top panel where
    // that gives the main panel a larger scale than one axis up to the tallest value would, i.e. where the tallest is
    // more than room / (room - TOP - GAP) times the cap (dreeves, 2026-11-04, of a break whose band top sat just above
    // the cap: "sounds like your principled fix should work"); else one axis runs up to the tallest value
    const ymax = HEAD * xmax, room = H - B - T;
    const values = pts.flatMap(p => [p[2], p[4], p[1] + p[2], p[1] + p[4]]), tall = Math.max(ymax, ...values);
    const over = (room - TOP - GAP) * tall > room * ymax, cap = over ? ymax : tall;
    const [yticks, ylabels] = axis(cap);
    // The y axis broken canonically, the span between its panels elided (dreeves, 2026-10-23: "can you do something
    // more canonical for the y-axis break? maybe something like this?", a two-panel plot with slashes at the break; "i
    // guess i shouldn't have said truncation when i meant elision"): the values above the cap, the bands' tops mostly,
    // get a top panel TOP units tall, GAP above the main one, linear from lo2, the round tick of their unit at or below
    // the least of them but no lower than the cap, to hi2, the round tick at or above the greatest; with none, the top
    // panel and the gap have no height.
    const tops = values.filter(v => v > cap);              // none unless over: the one axis's cap is the tallest
    const greatest = Math.max(cap, ...tops), least = Math.min(greatest, ...tops);
    const [s2, u2] = unitOf(greatest * 3600), k2 = s2 / 3600, step2 = tickStep(greatest / k2) * k2;
    const lo2 = Math.max(cap, Math.floor(least / step2) * step2);
    const hi2 = Math.max(Math.ceil(greatest / step2) * step2, (Math.floor(lo2 / step2) + 1) * step2);
    const yt = T + TOP * over, yb = yt + GAP * over;     // the top panel's bottom edge, the main panel's top
    const frac = v => Math.min(1, Math.max(0, v));
    // the main panel to scale up to the cap, the gap from it to lo2, the top panel from lo2 to hi2
    const Y = y => H - B - (H - B - yb) * Math.min(y, cap) / cap - (yb - yt) * frac((y - cap) / Math.max(lo2 - cap, 1e-9))
                   - (yt - T) * frac((y - lo2) / (hi2 - lo2));
    // the top panel's round ticks at its ends, as few labels as fit its TOP units (none without it), the last with its unit
    const t2 = [...new Set([Math.ceil(lo2 / step2 - 1e-9), Math.floor(hi2 / step2 + 1e-9)])].slice(0, 2 * over).map(j => j * step2);
    const l2 = t2.map((v, i) => num(v / k2) + (i === t2.length - 1 ? '\u202f' + u2 : ''));
    return {pts, H, T, now, last, cap, yticks, t2, over, lo2, yt, yb, Y, ticks: yticks.concat(t2), labels: ylabels.concat(l2)};
  }

  function etaChart(fig, run, L, a) {
    fig.hidden = run.basis === 'deadline' || !run.etas.length;
    const W = chartWidth(), R = ETA_R, CROWD = 44;
    const {pts, H, T, now, last, cap, yticks, t2, over, lo2, yt, yb, Y} = a;
    const {xticks, xlabels, X} = etaX(run, W, L);
    sized(fig.querySelector('svg'), W, H);
    // a polyline's or polygon's points through the break: where a segment crosses the cap or lo2, the crossing on that
    // edge of the gap, so that each panel draws its part to its own scale and the gap clips the rest away
    const edges = [[cap, yb], [lo2, yt]];
    const trace = ps => ps.flatMap((p, i) => {
      const q = ps[i - 1] || p, crossed = edges.filter(([v]) => (q[1] <= v) !== (p[1] <= v));
      return (q[1] > p[1] ? crossed.reverse() : crossed)
        .map(([v, y]) => [X(q[0] + (p[0] - q[0]) * (v - q[1]) / (p[1] - q[1])), y]).concat([[X(p[0]), Y(p[1])]]);
    });
    const P = ps => trace(ps).map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' ');
    const q = sel => fig.querySelector(sel);
    q('[data-grid]').replaceChildren(...yticks.slice(1).concat(t2).map(v => make('line', {class: 'grid', x1: L, y1: Y(v), x2: W - R, y2: Y(v)})),
                                     make('line', {class: 'axis', x1: L, y1: Y(0), x2: W - R, y2: Y(0)}),
                                     // the y axis's line (dreeves, 2026-10-23: "i think we need a visible y-axis line for
                                     // that to look reasonable"), broken at the gap: the top panel's part has no length
                                     // without one
                                     yAxis(Y(0), yb, L), yAxis(yt, T, L));
    // a slash across each end of the y axis's break: the canonical mark of a broken axis
    q('[data-breaks]').replaceChildren(...[yt, yb].map(y =>
      make('line', {class: 'break', x1: L - 4, y1: y + 4, x2: L + 4, y2: y - 4, visibility: over ? 'visible' : 'hidden'})));
    const clip = q('[data-clip]');                        // the gap clipped away from every mark of the data
    clip.id = `progress-clip-${++clips}`;
    set(clip.children[0], {x: 0, y: 0, width: W, height: yt});
    set(clip.children[1], {x: 0, y: yb, width: W, height: H - yb});
    q('[data-plot]').setAttribute('clip-path', `url(#${clip.id})`);
    const band = up => P(pts.map(p => [p[1], up(p) + p[4]]).concat(pts.slice().reverse().map(p => [p[1], up(p) + p[3]])));   // raised by up(p)
    set(q('[data-band-togo]'), {points: band(p => 0)});
    set(q('[data-band-total]'), {points: band(p => p[1])});
    set(q('[data-spent]'), {points: P([[0, 0], [now, now]])});
    set(q('[data-togo]'), {points: P(pts.map(p => [p[1], p[2]]))});
    set(q('[data-total]'), {points: P(pts.map(p => [p[1], p[1] + p[2]]))});
    q('[data-ticks]').replaceChildren(
      ...yLabels(a.ticks, a.labels, Y, L),
      // (the x labels kept out of the elapsed time's label's way until it was commented out: .filter(([v]) => Math.abs(X(v) - X(now)) >= CROWD))
      ...xLabels(xticks, xlabels, X, H - 8));
    if (!last) return [];
    const fin = last[1] + last[2];               // the projected finish: hours of running when elapsed time meets elapsed + ETA
    set(q('[data-ahead]'), {x1: X(last[1]), y1: Y(last[1]), x2: X(fin), y2: Y(fin)});
    set(q('[data-guide]'), {points: P([[last[1], fin], [fin, fin], [fin, 0]])});      // across from the purple marker, then down
    set(q('[data-ideal]'), {x1: X(last[1]), y1: Y(last[2]), x2: X(fin), y2: Y(0)});    // the ETA's ideal course: an hour less each hour
    // (no range lines at the last record since 2026-11-15: the bands' right edges are its ranges; quals_index's
    // q_progress_eta_chart_keeps_progress_html_s_spec)
    set(q('[data-now-spent]'), {cx: X(last[1]), cy: Y(last[1])});
    set(q('[data-now-togo]'), {cx: X(last[1]), cy: Y(last[2])});
    set(q('[data-now-total]'), {cx: X(last[1]), cy: Y(last[1] + last[2])});
    // The labels at the latest record, commented out at dreeves's request (2026-10-17: "comment it out for now"):
    // set(q('[data-label-togo]'), {x: X(last[1]) + 8, y: Y(last[2]) + 4});
    // q('[data-togo-range]').textContent = `${hrs(last[3])}–${hrs(last[4])}`;
    // set(q('[data-label-total]'), {x: X(last[1]) + 8, y: Y(last[1] + last[2]) - 6});
    // q('[data-total-range]').textContent = `${hrs(last[1] + last[3])}–${hrs(last[1] + last[4])}`;
    // set(q('[data-label-spent]'), {x: X(now), y: H - 8});
    // q('[data-spent-h]').textContent = hrs(now);
    q('[data-marks]').setAttribute('visibility', 'visible');
    const svg = fig.querySelector('svg'), cross = q('[data-cross]'), tip = q('[data-tip]');
    const xsvg = pts.map(p => X(p[1])), end = xsvg[xsvg.length - 1], hour = X(last[1] + 1) - end;   // viewBox units
    // record k's line, with its band, at the record (s = 0); s seconds of running past the last record, in italics
    // (projected; dreeves, 2026-10-18), the median's course alone, the dashed line the chart draws there, as the bands
    // end at the last record (dreeves, 2026-10-30: "that blurb should have just the median, not ranges"): the clock
    // and the hours so far advance together and the median falls second for second, to no less than 0 (the run may
    // be done by then), so that the hours in all and the finish time stay the median's
    const at = (k, s) => {
      const [t, x, median, lo, hi] = run.etas[k];
      if (run.basis === 'deadline') {
        const advance = Math.min(s, median);
        snapshot(tip, t + advance, x + advance, {median: median - advance}, true);
      } else if (s > 0) course(tip, t + s, x + s, Math.max(0, median - s), spread({lo, hi}));
      else snapshot(tip, t, x, {lo, hi});
      tip.classList.toggle('projected', s > 0);
    };
    tip.style.minHeight = '';                   // its height at rest, measured again at the next hover (below)
    at(pts.length - 1, 0);                      // laid out at rest, invisible, as the latest record's line
    set(cross, {x1: X(last[1]), y1: T, x2: X(last[1]), y2: Y(0)});   // hidden at rest; up through the strip
    svg.onmousemove = ev => {
      const x = Math.min(svgX(svg, ev), W - R);   // not past the axis
      // left of the last record, the nearest record (the latest of equals); right of it, the last record carried on to
      // the pointer, in whole minutes (the records' cadence)
      const near = Math.min(x, end), s = advanceBy(x, end, hour);
      let k = 0;
      for (let i = 1; i < xsvg.length; i++) if (Math.abs(xsvg[i] - near) <= Math.abs(xsvg[k] - near)) k = i;
      const cx = xsvg[k] + hour * s / 3600;
      set(cross, {x1: cx, y1: T, x2: cx, y2: Y(0)}).setAttribute('visibility', 'visible');
      stampAt(q('[data-stamp]'), cx, H - 8, run.etas[k][0] + s);
      // the tip keeps the height of its line at rest, the latest record's, measured at the first hover after a draw
      // (laid out by then): the median's line past the last record is shorter, and the status line below must not move
      tip.style.minHeight = tip.style.minHeight || `${tip.getBoundingClientRect().height}px`;
      at(k, s);
      tip.style.visibility = 'visible';           // laid out at rest (the CSS hides it), so showing it moves nothing
    };
    svg.onmouseleave = () => { cross.setAttribute('visibility', 'hidden'); q('[data-stamp]').setAttribute('visibility', 'hidden'); tip.style.visibility = ''; };
    return xsvg;
  }

  // A run's prior P(exists) and its graph of P(exists) given none found so far, every run's (dreeves, 2026-11-04: "1.
  // probability a partition exists, starting from whatever prior and going down as the search proceeds and doesn't find
  // one"; 2026-11-06: "for anti-magic i don't want to conditionally include or exclude graphs", "after the ETA graph,
  // explicitly state the prior probability a bipartition exists ... then show the first probability graph, even though
  // for 288:10 it's uninteresting. then kill everything below that", and "go with 50% as the ignorant prior when there's
  // no model or whatever"; until then, for a run with odds alone, two more graphs, P(found by t | exists) and the
  // chance of a find within 24 h, and a note on their basis), from its odds (watch.py's), {prior, since, exists, finds}:
  // the prior stated as the page writes numbers, and P(exists) at each [t, running seconds, p] of exists, a
  // line over a wash down to 0, a dot on its last point, on round ticks of probability up to 0.01 at least and of hours up to
  // the projected finish, on the same scale as every other chart.  Every search has a point at least: it shows from
  // its first estimate (until 2026-11-11 a run with no model of its search had none, and its graph was grayed axes).
  // The machine's CPU over the run's hours of running, under its ETA chart and on its x axis (etaX), so that a dip lines
  // up with the ETA it moved (dreeves, 2026-11-07: "could we get a nice CPU usage graph on the search page? similar to
  // what activity monitor shows. three colors: one for the search, one for all other processes on the machine, and one
  // for idle, if any", then "maybe aligned with the ETA graph"): run.cpu's rows, [hours of running at an interval's
  // start, at its end, its end's time, the search's share, other processes', idle] (progress.py's cpu_series), stacked
  // from the bottom in that order on 0 to 100%, each band one polygon per stretch of contiguous rows (a gap where the
  // watcher sampled nothing); other processes' share at least 0 where reading the ticks and ps a moment apart left it
  // below (cpu.py's SKEW).  Its key's entries hold the latest row's shares, and its readout that row's time, or at the
  // pointer the row under it's (dreeves, 2026-11-08: "might as well combine the percentages with the legend here";
  // the readout gave both until then). The first recorded interval makes the chart and its key visible.
  function cpuChart(fig, run, L, a) {
    assert(Array.isArray(run.cpu), run.search, run.n, run.order);
    fig.hidden = !run.cpu.length;
    const W = chartWidth(), {xticks, xlabels, X} = etaX(run, W, L), H = 110, T = 16, B = 30, Y = f => H - B - (H - B - T) * f;   // the foot, B, the ETA chart's; T room for "100%" (2026-11-12)
    const q = sel => fig.querySelector(sel), cross = q('[data-cpu-cross]'), svg = fig.querySelector('svg'), stampG = q('[data-stamp]');
    sized(svg, W, H);
    q('[data-cpu-grid]').replaceChildren(...xticks.map(v => make('line', {class: 'grid', x1: X(v), y1: T, x2: X(v), y2: H - B})),
                                         make('line', {class: 'axis', x1: L, y1: Y(0), x2: W - ETA_R, y2: Y(0)}), yAxis(Y(0), T, L));
    q('[data-cpu-ticks]').replaceChildren(...yLabels(a.ticks, a.labels, Y, L), ...xLabels(xticks, xlabels, X, H - 8));
    const tops = r => [r[3], r[3] + Math.max(0, r[4]), r[3] + Math.max(0, r[4]) + r[5]];   // the bands' tops, bottom up
    const stretches = run.cpu.reduce((s, r, i) => (i && run.cpu[i - 1][1] === r[0] ? s[s.length - 1].push(r) : s.push([r]), s), []);
    const bands = ['search', 'other', 'idle'].flatMap((name, j) => stretches.map(rows => {
      const edge = f => rows.flatMap(r => [[X(r[0]), Y(f(r))], [X(r[1]), Y(f(r))]]);
      return make('polygon', {class: `band ${name}`, points: xy(edge(r => tops(r)[j]).concat(edge(r => j && tops(r)[j - 1]).reverse()))});
    }));
    q('[data-cpu-bands]').replaceChildren(...bands);
    // Distribute percentage points left by rounding down to the largest remainders.
    const percentages = r => {
      const shares = [r[3], Math.max(0, r[4]), r[5]], total = shares.reduce((a,b) => a+b);
      const exact = shares.map(s => 100*s/total), whole = exact.map(Math.floor);
      const order = [0,1,2].sort((a,b) => (exact[b]-whole[b]) - (exact[a]-whole[a]));
      for (const i of order.slice(0, 100 - whole.reduce((a,b) => a+b))) whole[i]++;
      return {search: whole[0], other: whole[1], idle: whole[2]};
    };
    const say = r => {
      const values = r && percentages(r);
      for (const e of fig.querySelectorAll('[data-cpu-share]')) e.textContent = values ? `${values[e.dataset.cpuShare]}%` : '';
    };
    const rest = run.cpu[run.cpu.length - 1];
    say(rest);
    svg.onmousemove = ev => {                   // the row under the pointer, or the nearest, and a crosshair through it
      const x = svgX(svg, ev);
      const distance = r => Math.max(X(r[0]) - x, 0, x - X(r[1]));
      const row = run.cpu.reduce((best, r) => distance(r) < distance(best) ? r : best, rest ?? [0, 0]);
      say(rest && row);
      // the dashed line at the row's end, whose time floats on the x axis (2026-11-12; at the pointer until then)
      for (const r of [row].slice(0, rest ? 1 : 0)) {
        set(cross, {x1: X(r[1]), y1: T, x2: X(r[1]), y2: H - B}).setAttribute('visibility', 'visible');
        stampAt(stampG, X(r[1]), H - 8, r[2]);
      }
    };
    svg.onmouseleave = () => { say(rest); cross.setAttribute('visibility', 'hidden'); stampG.setAttribute('visibility', 'hidden'); };
  }

  // A numeric series over a search's hours of running: nodes pending, then recorded nodes/s (2026-11-14;
  // dreeves: "nodes/s vs time might be interesting to see", replacing the cumulative finished-task plot).
  // rows are [time, seconds of running, value], on the ETA chart's x axis (etaX), under the CPU chart so they
  // line up. Node rates are the estimator's recorded rates, already exponentially weighted over three hours
  // for form trees (formtree_eta.rate); this renderer adds no smoothing. A line over a wash down to zero, a
  // dot on its last point, and under the pointer the nearest point's time on the x axis (stampAt).
  // Returns the points' x positions in the viewBox for the quals.
  function countChart(fig, run, rows, L, a) {
    assert(Array.isArray(rows) && rows.every(r => r.length === 3 && r.every(Number.isFinite)), 'malformed counts', fig.className, run.search, run.n, run.order);
    const W = chartWidth(), {xticks, xlabels, X} = etaX(run, W, L), H = 144, T = 16, B = 30, q = sel => fig.querySelector(sel);   // T room for the top value's label (2026-11-12)
    sized(fig.querySelector('svg'), W, H);
    const yticks = a.ticks, Y = v => H - B - (H - B - T) * v / yticks[yticks.length - 1];
    fig.hidden = !rows.length;
    q('[data-count-grid]').replaceChildren(...xticks.map(v => make('line', {class: 'grid', x1: X(v), y1: T, x2: X(v), y2: H - B})),
                                           ...yticks.slice(1).map(v => make('line', {class: 'grid', x1: L, y1: Y(v), x2: W - ETA_R, y2: Y(v)})),
                                           make('line', {class: 'axis', x1: L, y1: Y(0), x2: W - ETA_R, y2: Y(0)}), yAxis(Y(0), T, L));
    q('[data-count-ticks]').replaceChildren(...yLabels(yticks, a.labels, Y, L), ...xLabels(xticks, xlabels, X, H - 8));
    const line = rows.map(([, x, k]) => [X(x / 3600), Y(k)]), ends = [line.slice(0, 1), line.slice(-1)];   // none with no point
    set(q('[data-count-line]'), {points: xy(line)});
    set(q('[data-count-wash]'), {points: xy([...ends[0].map(([x]) => [x, Y(0)]), ...line, ...ends[1].map(([x]) => [x, Y(0)])])});
    q('[data-count-marks]').replaceChildren(...ends[1].map(([cx, cy]) => make('circle', {class: 'mark', r: 3, cx, cy})));
    const xs = line.map(([x]) => x);
    const values = ['—', ...rows.map(r => r[2].toLocaleString('en-US', {maximumFractionDigits: 1}))], say = k => { q('[data-count-now]').textContent = values[k + 1]; };
    say(rows.length - 1);
    hoverPoints(fig, xs, rows.map(r => r[0]), T, H - B, H - 8, say);
    pendingTrend(fig, run, rows, L, W, X, Y, q('[data-count-trend]'));
    return xs;
  }

  // A click on a pending-count graph chooses the slope from that active time to the latest sample. The line continues
  // to zero when that slope is downward, or to the plot's edge or top otherwise; a click after "now" clears it.
  function pendingTrend(fig, run, rows, L, W, X, Y, trend) {
    if (!trend) return;
    const svg = fig.querySelector('svg'), key = `${run.search} ${run.n} ${run.order}`;
    const {xmax} = etaX(run, W, L), points = rows.map(([, x, y]) => [x / 3600, y]);
    const draw = chosen => {
      if (!Number.isFinite(chosen) || points.length < 2) { trend.removeAttribute('points'); return; }
      const nearest = points.reduce((near, point) =>
        Math.abs(X(point[0]) - X(chosen)) < Math.abs(X(near[0]) - X(chosen)) ? point : near);
      const start = Math.max(points[0][0], Math.abs(X(nearest[0]) - X(chosen)) < 1 ? nearest[0] : chosen);
      const before = points.filter(([x]) => x <= start).at(-1);
      const after = points.find(([x]) => x > start);
      const latest = points.at(-1);
      const [a, b] = after ? [before, after] : points.slice(-2);
      if (a[0] >= b[0] || start > run.so_far / 3600) {
        trend.removeAttribute('points');
        return;
      }
      const value = a[1] + (b[1] - a[1]) * (start - a[0]) / (b[0] - a[0]);
      const slope = start < latest[0] ? (latest[1] - value) / (latest[0] - start)
        : (b[1] - a[1]) / (b[0] - a[0]);
      if (!Number.isFinite(slope)) {
        trend.removeAttribute('points');
        return;
      }
      const top = Math.max(1, ...points.map(([, y]) => y));
      let end = slope < 0 ? Math.min(xmax, latest[0] + latest[1] / -slope) : xmax;
      const atEnd = value + slope * (end - start);
      if (atEnd > top) end = start + (top - value) / slope;
      set(trend, {points: xy([[X(start), Y(value)], [X(end), Y(value + slope * (end - start))]])});
    };
    draw(view.pendingTrends.get(key));
    svg.onclick = ev => {
      const x = (svgX(svg, ev) - L) * xmax / (W - L - ETA_R);
      if (x > run.so_far / 3600) view.pendingTrends.delete(key);
      else view.pendingTrends.set(key, x);
      draw(view.pendingTrends.get(key));
    };
  }

  // The hover of a chart of points over time (the nodes pending, the probability graph; dreeves, 2026-11-12: "should we
  // have the same hover effect on all graphs consistently? it's missing on the probability graph"): under the pointer the
  // dashed line at the nearest point, from y1 to y2, whose time floats on the x axis's row y (stampAt); away, neither.
  // xs the points' x positions, in the chart's viewBox, and times their clock times; with no point, nothing.  say(k),
  // if given, hears the point under the pointer, k, and away the last, xs.length - 1 (-1 with no point), so that a
  // readout can follow (the probability graph's, 2026-11-13).
  function hoverPoints(fig, xs, times, y1, y2, y, say = () => {}) {
    const svg = fig.querySelector('svg'), cross = fig.querySelector('line.cross'), stampG = fig.querySelector('[data-stamp]');
    svg.onmousemove = ev => {
      const x = svgX(svg, ev);
      const k = xs.reduce((best, v, i) => Math.abs(v - x) <= Math.abs(xs[best] - x) ? i : best, xs.length - 1);   // -1 with no point
      for (const t of times.slice(k, k + 1)) {
        set(cross, {x1: xs[k], y1, x2: xs[k], y2}).setAttribute('visibility', 'visible');
        stampAt(stampG, xs[k], y, t);
        say(k);
      }
    };
    svg.onmouseleave = () => { cross.setAttribute('visibility', 'hidden'); stampG.setAttribute('visibility', 'hidden'); say(xs.length - 1); };
  }

  // One selection for all five graphs (dreeves, 2026-11-14: "yes, comparable graphs sounds good").
  // The source selects its recorded point, or the ETA's projected minute, as before. Each other chart reads its
  // nearest recorded sample; timestamps still name those samples, so sparse CPU readings are not interpolated.
  // Every visible crosshair shares the selected x. Leaving any graph restores every readout to its latest value.
  function linkCharts(box, L, run) {
    const charts = [...box.querySelectorAll('svg:has(line.cross)')]
      .filter(svg => !svg.closest('[hidden]'))
      .map(svg => ({svg, move: svg.onmousemove, leave: svg.onmouseleave}));
    const eta = charts.find(c => c.svg.closest('.progress-eta'));
    const W = chartWidth(), now = etaX(run, W, L).X(run.so_far / 3600);
    for (const source of charts) {
      source.svg.onmousemove = ev => {
        source.move(ev);
        // An empty source has no selected sample; its pointer still selects an instant in the other charts.
        const selected = [...source.svg.querySelectorAll('line.cross[visibility="visible"]')].map(c => +c.getAttribute('x1'));
        const raw = Math.max(L, Math.min(source.svg.viewBox.baseVal.width - ETA_R, svgX(source.svg, ev)));
        const x = raw > now ? raw : [...selected, raw][0];
        if (eta && raw > now) {
          const b = eta.svg.getBoundingClientRect();
          eta.move({clientX: b.left + x * b.width / eta.svg.viewBox.baseVal.width});
        }
        for (const c of charts.filter(c => c !== source)) {
          const b = c.svg.getBoundingClientRect();
          c.move({clientX: b.left + x * b.width / c.svg.viewBox.baseVal.width});
        }
        const time = +(eta && raw > now ? eta.svg : source.svg).querySelector('[data-stamp]').dataset.time;
        for (const cross of box.querySelectorAll('svg line.cross[visibility="visible"]')) {
          set(cross, {x1: x, x2: x});
          const g = cross.ownerSVGElement.querySelector('[data-stamp]');
          stampAt(g, x, +g.querySelector('text').getAttribute('y'), time);
        }
      };
      source.svg.onmouseleave = () => { for (const c of charts) c.leave(); };
    }
  }

  function oddsChart(fig, run, L, a) {
    assert(run.odds, 'a run without odds', run.search, run.n, run.order);
    const {prior, since, exists, finds} = run.odds;
    const rows = a => Array.isArray(a) && a.every(r => r.length === 3 && r.every(Number.isFinite) && r[1] >= 0 && 0 <= r[2] && r[2] <= 1);
    assert(typeof prior === 'number' && 0 <= prior && prior <= 1 && rows(exists) && rows(finds) && (Number.isFinite(since) || (since === null && !exists.length)), 'malformed odds', run.odds);
    for (const el of fig.querySelectorAll('.progress-odds-title, svg')) el.toggleAttribute('hidden', !exists.length && !finds.length);
    // after the prior, an arrow and P(exists) now, the last point's, to 2 significant figures, or over the graph the point
    // under the pointer's (2026-11-13; dreeves: "append a right arrow and then the current probability, and have it update
    // on hover for the graph"): of the prior and the points, the (k + 1)th, k the point heard (hoverPoints), -1 the prior
    // and the search's own chance of a find (finds; dreeves, 2026-11-27: "if the chance that the current search, the thing
    // we're showing the ETA for, finds a witness is very different from that then that should also be shown on the page.
    // maybe the probability graph could show both, with different colors?"): a second line, and after its label the chance
    // at the same estimate as the first line's number, a dash where that estimate states none.  That evening ("the line
    // with the prior should come first ... it should be like this: Prior probability a bipartition exists: 0.91 -> 0.87
    // [black swatch] / Prior probability this search finds one: 0.099 -> 0.089 [blue swatch]", and "round to a reasonable
    // number of decimal places for probablities, or sigfigs, rather"): all four numbers to 2 significant figures, and
    // before the second line's arrow the search's chance before the search, 1 - (1 - finds)(1 - prior) / (1 - exists) of
    // the latest estimate that states finds with none found: none found so far has probability (1 - prior) / (1 - exists),
    // and the search finds one unless none is found so far and it finds none later
    const two = p => String(Number(p.toPrecision(2))), chance = new Map(finds.map(([t, , p]) => [t, two(p)]));
    const at = new Map(exists.map(([t, , e]) => [t, e]));
    const before = finds.filter(([t]) => at.get(t) < 1).slice(-1).map(([t, , f]) => 1 - (1 - f) * (1 - prior) / (1 - at.get(t)));
    assert(before.every(v => v > -1e-9 && v <= 1), 'a chance before the search out of range', run.odds);
    fill(fig, 'odds-prior', two(prior));
    fill(fig, 'finds-prior', before.map(v => two(Math.max(0, v))).concat('—')[0]);
    const series = [prior, ...exists.map(([, , p]) => p)], own = ['—', ...exists.map(([t]) => chance.get(t) ?? '—')];
    const now = k => { fill(fig, 'odds-now', exists.length ? two(series[k + 1]) : '—'); fill(fig, 'finds-now', own[k + 1]); };
    now(exists.length - 1);
    const W = chartWidth(), H = 160, R = ETA_R, T = 14, B = 30, q = sel => fig.querySelector(sel);   // the ETA chart's margins (2026-11-12)
    sized(fig.querySelector('svg'), W, H);
    const pts = exists.map(([, x, p]) => [x / 3600, p]);
    const pticks = a.ticks;
    // Every graph shares the recorded running-time coordinate and the ETA's projected-finish horizon.
    const {xticks: tticks, xlabels: tlabels, X} = etaX(run, W, L);
    const Y = v => H - B - (H - B - T) * v / pticks[pticks.length - 1];
    q('[data-exists-grid]').replaceChildren(
      ...pticks.slice(1).map(v => make('line', {class: 'grid', x1: L, y1: Y(v), x2: W - R, y2: Y(v)})),
      make('line', {class: 'axis', x1: L, y1: Y(0), x2: W - R, y2: Y(0)}),
      yAxis(Y(0), T, L));
    q('[data-exists-ticks="p"]').replaceChildren(...yLabels(pticks, a.labels, Y, L));
    q('[data-exists-ticks="t"]').replaceChildren(...xLabels(tticks, tlabels, X, H - 8));
    const line = pts.map(([h, p]) => [X(h), Y(p)]), ends = [line.slice(0, 1), line.slice(-1)];   // none with no point
    set(q('[data-exists-line]'), {points: xy(line)});
    set(q('[data-exists-wash]'), {points: xy([...ends[0].map(([x]) => [x, Y(0)]), ...line, ...ends[1].map(([x]) => [x, Y(0)])])});
    q('[data-exists-marks]').replaceChildren(...ends[1].map(([cx, cy]) => make('circle', {class: 'mark', r: 4, cx, cy})));
    const second = finds.map(([, x, p]) => [X(x / 3600), Y(p)]);
    set(q('[data-finds-line]'), {points: xy(second)});
    q('[data-finds-marks]').replaceChildren(...second.slice(-1).map(([cx, cy]) => make('circle', {class: 'mark finds', r: 4, cx, cy})));
    const xs = line.map(([x]) => x);
    hoverPoints(fig, xs, exists.map(([t]) => t), T, Y(0), H - 8, now);   // the hover of the pending chart (2026-11-12), and the readout above
    return xs;
  }

  function sync() {
    clearInterval(poll);
    clearInterval(ticker);
    if (!details.open) return;
    load();
    poll = setInterval(() => { if (!document.hidden) load(); }, POLL);
    ticker = setInterval(tick, 1000);
  }
  // A fold, the section's or a run's, opens or stays closed as this browser last left it, "1" stored under its name
  // while open, until clicked (dreeves, 2026-10-25: "remember in localstorage what their state is and just always stay
  // that way until explicitly clicked").  The stored state is a convenience: where storage is unavailable (a private
  // window, blocked site data) a fold works as without it, starting closed.
  function remember(fold, name) {
    try { fold.open = localStorage.getItem(name) === '1'; } catch (e) {}
    fold.addEventListener('toggle', () => {
      try { if (fold.open) localStorage.setItem(name, '1'); else localStorage.removeItem(name); } catch (e) {}
    });
  }
  remember(details, KEPT);
  details.addEventListener('toggle', sync);
  // back to the tab, a fresh snapshot at once, not at the next minute's poll (dreeves, 2026-10-23: "did you break
  // auto-refresh yet again?": a tab long hidden had polled nothing); sync loads nothing while the section is closed
  document.addEventListener('visibilitychange', sync);
  sync();                                      // in case it is open already: its toggle may have fired before this ran
  let resized = false;                         // a font event must not cancel a pending width change
  const redraw = event => {
    resized ||= event.type === 'resize';
    clearTimeout(resizing);
    // Font completion changes layout only when the measured margin changes; unrelated fonts need no rebuild.
    resizing = setTimeout(() => {
      if (details.open && view.data && (resized || view.layouts.some(l => chartMargin(l.labels) !== l.left))) render();
      resized = false;
    }, 200);
  };
  window.addEventListener('resize', redraw);
  // Re-measure after web fonts replace their temporary faces, with the same redraw guard as resizing.
  document.fonts.addEventListener('loadingdone', redraw);
})();
