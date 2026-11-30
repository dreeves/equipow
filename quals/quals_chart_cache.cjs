// Replicata: initialize the real Figure 1 scripts from either side of the
// 2026-11-30 release in a fresh classic-script context, then call the
// appendix's witness(n) entry point. Only its HTML template is replaced.
// Expectata: both halves of every mixed pair show the exact witness code,
// including a product whose factor is itself beyond the chart.
// Resultata before: either rows.get or MSTAR.cols[n-1] was undefined.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');
const {execFileSync} = require('node:child_process');
const root = path.join(__dirname, '..');
const previous = 'b784a62';
const sources = {};
for (const file of ['page/shared.js', 'page/mstar-section.js', 'pagedata/mstar.js']) {
  sources[file] = {
    old: execFileSync('git', ['-C', root, 'show', previous + ':' + file], {encoding: 'utf8'}),
    current: fs.readFileSync(path.join(root, file), 'utf8'),
  };
}

function factReader(shared, chart, data, prepare = () => {}) {
  const finished = new Error('Figure 1 facts registered');
  const element = () => ({dataset: {}, querySelectorAll: () => [], closest: element});
  const legend = {classList: {contains: () => true}, parentNode: {childNodes: []}};
  const document = {
    getElementById: element, createElement: element,
    querySelectorAll: s => ({'main > section': [], '.legend .key': [legend],
      '#mstar-omit input': [{checked: false, dataset: {factor: 1, from: 1, order: 0}}]})[s],
  };
  const c = vm.createContext({document, finished});
  vm.runInContext(sources['pagedata/mstar.js'][data], c);
  prepare(vm.runInContext('MSTAR', c));
  vm.runInContext(sources['page/shared.js'][shared], c);
  vm.runInContext(`filled = (name, slots) => ({slots, querySelector: () => ({dataset: {}})});
    Object.defineProperty(FACTS, 'mstar', {set(facts) { globalThis.lookup = facts.witness; throw finished; }});`, c);
  try {
    vm.runInContext(sources['page/mstar-section.js'][chart], c);
  } catch (error) {
    if (error !== finished) throw error;
  }
  assert.equal(typeof c.lookup, 'function');
  return n => c.lookup(n).parts[0].slots.codes[0].textContent;
}

// Expand the printed base sequences directly, independently of columnSigns,
// COMBINE and codeOf. The product with the length-two sequence replaces
// each sign with that sign followed by its negative.
const page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
function halfHex(bits) {
  return bits.slice(0, bits.length / 2).match(/.{1,4}/g)
    .map(x => Number.parseInt(x.padEnd(4, '0'), 2).toString(16).toUpperCase()).join('');
}
function doubled(n, m, levels) {
  const hex = page.match(new RegExp('<code id="' + n + ':' + m + '">([0-9A-F]+)</code>'))[1];
  const left = [...hex].map(x => Number.parseInt(x, 16).toString(2).padStart(4, '0')).join('');
  const reverse = [...left].reverse().map(x => String(Number(x) ^ (m % 2))).join('');
  let bits = left + reverse;
  for (let i = 0; i < levels; ++i) bits = [...bits].map(x => x === '1' ? '10' : '01').join('');
  return bits;
}

for (const shared of ['old', 'current']) for (const chart of ['old', 'current']) {
  for (const data of ['old', 'current']) test([shared, chart, data].join(' / '), () => {
    const hex = factReader(shared, chart, data);
    assert.equal(hex(3296), halfHex(doubled(1648, 12, 1)), [shared, chart, data, 3296]);
    // Both unmodified historical scripts can display the original columns.
    // A new past construction requires at least one of the two corrected scripts.
    if (shared === 'old' && chart === 'old' && data === 'current') assert.throws(() => hex(13120));
    if (data === 'current' && (shared === 'current' || chart === 'current')) {
      for (const [n, m, levels] of [[3280, 13, 1], [1648, 12, 2], [3280, 13, 2], [1648, 12, 3]]) {
        assert.equal(hex(n * 2**levels), halfHex(doubled(n, m, levels)), [shared, chart, data, n, levels]);
      }
    }
  });
}

for (const [shared, chart] of [['old', 'current'], ['current', 'old']]) {
  test('past example, join and odd factor / ' + shared + ' / ' + chart, () => {
    const base = doubled(3280, 13, 1);
    const hex = factReader(shared, chart, 'current', data => {
      data.past.find(r => r[0] === 6560)[3] = ['example', 'p6560'];
      data.examples.push([6560, halfHex(base), '#entry-6560']);
      data.examples.sort((a, b) => a[0] - b[0]);
      data.past.push([5001, 0, 0, ['none'], ['odd']],
                     [10002, 1, 1, ['product', 2, 5001], ['two']],
                     [19680, 14, 31, ['join', 6560, 6560, 6560], ['two']]);
      data.past.sort((a, b) => a[0] - b[0]);
    });
    assert.equal(hex(19680), halfHex(base.repeat(3)));
    assert.equal(hex(10002), halfHex('10'.repeat(5001)));
  });
}
