#!/usr/bin/env python3
"""Quals for the page's construction formulas as buttons (2026-10-31; dreeves agreed, "i think so? maybe show me a
before/after screenshot if there's any doubt?", to the proposal that the page's construction formulas be clickable like
codes and expand into their derivation): each formula of index.html written over sequences with # and ∨ is either a join
of codes (data-join, which quals_codes covers) or a construction, <span data-construction="N:M">, N its length and M its
order as the page states them.  A construction, clicked, or given Enter or Space while it has focus, shows right below
it its derivation, and the next click hides it: each part with its length n and order m and where that order comes from
(a code of the page, a link to it; τ_j, Thue–Morse; an example the page does not show, cited from mstar.js; a
construction of the page, a link to it), each product and join with the length and order its rule gives (a product
multiplies lengths and adds orders, a join adds lengths and has the least order of its parts), and the bound m*(N) ≥ M.
Run: python3 -B quals/quals_derivations.py [name ...]   (no arguments: all quals).

Each qual is a function q_*: a passing qual returns, a failing one raises.  Each qual's comment gives its replicata (the
setup) and expectata (what must happen); a failure's message or traceback gives the resultata (what happened instead).
The quals load copies of index.html in headless Chrome through quals_codes' harness (drive, a true viewport, real mouse
clicks or touch taps and real key presses), its items here the page's constructions.  What the page shows is held to
this file's own reading of the constructions' TeX (parse, derive), with Python's exact integers, mstar.js's lower bound
at each length n <= NMAX for p_n (the best known sequence of length n, as the powers-of-2 chart's caption says), pow2.js's
at each power of 2 beyond, and the page's new results (mstar.NEW).
"""
import sys
sys.dont_write_bytecode = True
import os, re, math, time, traceback
from functools import lru_cache
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository's root, above quals/
sys.path.insert(0, os.path.join(HERE, 'pagegen'))   # mstar.py's directory since 2026-11-10 ([REF]); the root until then
import mstar
import quals_index as qi                      # read only: page, blank_comments, mstar_data, pow2_data, NMAX, OFF_PAGE
import quals_codes as qc                      # read only: drive, DESKTOP, PHONE and CODE

RUNS = {}                                     # drive's reports by configuration name, made once per process (see run)
# the selector of this file's items: the constructions written in the page, not those of the facts that page/appendix.js
# puts in the appendix's entries (Opus 5.5, 2026-11-18; q_every_construction_of_the_appendix_derives_its_claim)
CONSTRUCTIONS = '[data-construction]:not([data-why] *)'
CONSTRUCTION = re.compile(r'<span data-construction="([^"]*)">\\\((.*?)\\\)</span>', re.S)
# The page's constructions whose orders are less than the lower bounds that the data and the new results give at their
# lengths, by their claims N:M: f, the 2^24 construction of the remarks ("Joint construction", order 25, where the join
# of the 2^22 entry times τ_2 gives 27), and f # f # τ_3 at 2^51 (order 53; 58 there).  Every other construction has
# exactly the lower bound at its length.  Spec change (Opus 5.5, 2026-11-19; quals_index's
# q_sequences_past_the_chart_move_seven_firsts): f # f at 2^48 (order 50; 54 there) left the page with the 2^27 entry's
# sentence, which compared its own join with it and became the lift of the 2^22 entry's join (that sentence kept in its
# TODO comment); until then three, with 26 and 57 the bounds at 2^24 and 2^51.
# Spec change (Fable 5.2, 2026-11-21): and the joins of the 2^17 and 2^18 entries (orders 18 and 19), where the sequence of order 15 at 2^13 times tau_4 and
# tau_5 gives 19 and 20 since that day; each entry says so in a paragraph after its join.
SUPERSEDED = ('131072:18', '262144:19', '16777216:25', '2251799813685248:53')


# ---------------------------------------------------------------------------------------------------------------------
# The constructions' TeX, read here

OPERATOR = {'\\mathbin{\\#}': '#', '\\vee': '∨'}
NAME = re.compile(r'p_\{(\d+)\}|q_\{(\d+)\}|\\tau_(\d)|\\tau_\{(\d+)\}|([a-z])')
TOKEN = re.compile(r'\\mathbin\{\\#\}|\\vee|[()=]|p_\{\d+\}|q_\{\d+\}|\\tau_\d|\\tau_\{\d+\}|[a-z]|\S')


def operands(tex):
    """The operands of tex, a formula of the page without its \\( and \\) and with its links to codes dropped
    (quals_index.unlink), between its operators, its parentheses and its =; or None unless it has # or ∨, two operands
    or more, and every one of them a name: p_{N}, q_{N}, τ_j or a letter.  (The page's definitions of the two,
    f # g = f(x)·g(x^{n_f}) and f ∨ g = f(x) + x^{n_f} g(x), have operands that are not names, and its mentions of
    the symbols alone have none.)"""
    names = [p.strip() for p in re.split(r'\\mathbin\{\\#\}|\\vee|[()=]', tex) if p.strip()]
    return names if any(o in tex for o in OPERATOR) and len(names) >= 2 and all(NAME.fullmatch(p) for p in names) else None


def construction_formulas(texs):
    """Those of texs, formulas of the page (without their \\( and \\)), that build sequences of the page with # and ∨:
    every operand a name of one, p_{N}, q_{N}, τ_j or a letter that a formula among texs names (x = ..., f for the
    2^24 construction); each with its links to codes dropped.  A letter that no formula names is a variable, and its
    formula is about sequences in general: the lattice section's p_192 ∨ q, q the piece its search looked for."""
    found = [(tex, names) for tex in map(qi.unlink, texs) for names in [operands(tex)] if names]
    named = {names[0] for tex, names in found if re.match(r'\s*[a-z]\s*=', tex)}
    return [tex for tex, names in found if all(n in named or not re.fullmatch(r'[a-z]', n) for n in names)]


def leaf(token):
    """A name's leaf: ('p', N) for p_{N}, ('tau', j) for τ_j, ('name', x) for a letter x (q_{N} is none: its order is
    not the best known at N, so a construction cannot name it).  It asserts that the token is one of these."""
    x = re.fullmatch(r'p_\{(\d+)\}|\\tau_(\d)|\\tau_\{(\d+)\}|([a-oq-z])', token)
    assert x, token
    return ('p', int(x[1])) if x[1] else ('tau', int(x[2] or x[3])) if x[2] or x[3] else ('name', x[4])


def operation(items, tex):
    """The node of items, alternately operands and operators, as (operator, operands): two operands or more, all
    with the same operator, which must be # or ∨ (no precedence is assumed between the two: a formula that mixes them
    without parentheses is refused)."""
    operands, operators = items[0::2], items[1::2]
    assert (len(operands) == len(operators) + 1 >= 2 and len(set(operators)) == 1 and operators[0] in ('#', '∨')
            and all(type(x) is tuple for x in operands)), (tex, items)
    return (operators[0], operands)


def parse(tex):
    """(lhs, tree) of a construction's TeX: lhs the leaf before =, or None; tree a leaf or (operator, operands), each
    operand a leaf or a parenthesized node.  A stack of open parentheses, each with its items so far."""
    tokens = TOKEN.findall(tex)
    assert ''.join(tokens) == re.sub(r'\s+', '', tex), tex             # every character but spaces is in a token
    lhs = leaf(tokens[0]) if tokens[1:2] == ['='] else None
    levels = [[]]
    for t in tokens[2 if lhs else 0:]:
        if t == '(':
            levels.append([])
        elif t == ')':
            inner = operation(levels.pop(), tex)
            levels[-1].append(inner)
        else:
            levels[-1].append(OPERATOR[t] if t in OPERATOR else leaf(t))
    assert len(levels) == 1, tex
    return lhs, operation(levels[0], tex)


def text_of(node):
    """A node's formula as the derivations write it, in this file's text of math (sub as _, sup as ^): p_112, τ_1, f,
    and an operation's operands joined by its operator, each operation among them in parentheses."""
    kind, x = node
    if kind in ('#', '∨'):
        return f' {kind} '.join(f'({text_of(k)})' if k[0] in ('#', '∨') else text_of(k) for k in x)
    return {'p': f'p_{x}', 'tau': f'τ_{x}', 'name': x}[kind]


def length_text(n):
    """A length as the derivations write it: 2^k for a power of 2 past the m*(n) chart's last n, as the page names those
    lengths, else its digits (since 2026-11-18; until then 2^k for every power of 2 greater than 2, as the page's
    formulas write 2^2 and 2^8, and 2 itself)."""
    return f'2^{n.bit_length() - 1}' if n > qi.DATA_NMAX and n & (n - 1) == 0 else str(n)


def constructions(text=None):
    """[(claim, tex, lhs, tree)] for each construction of index.html (or of text) outside its comments, in page order:
    its data-construction and its formula's TeX, parsed."""
    blank = qi.blank_comments(qi.page() if text is None else text)
    return [(claim, tex) + parse(tex) for claim, tex in CONSTRUCTION.findall(blank)]


def thue_morse(text=None):
    """Where a derivation links a τ_j, the source of its sequence: the href of the page's derivation template's
    <a data-thue-morse>, read from index.html (or from text).  (Since 2026-11-18, dreeves: "just make every one a link";
    until then the words it wrote in parentheses beside a τ_j, asked for as "Thue–Morse" until 2026-11-09.)"""
    [href] = re.findall(r'<a data-thue-morse href="([^"]*)"></a>', qi.blank_comments(qi.page() if text is None else text))
    return href


def derivations(text=None):
    """[(claim, box, (n, m))] for each construction of index.html (or of text), in page order: box what its derivation
    shows (since 2026-11-18; dreeves, of the table of a step per row: "the first table is confusing and looks
    misaligned", "it seems to have redundancies like repeating the formula and m* inequality", "just make every one a
    link"): parts, its parts once each, in order of first appearance, each {n, m, text, kind, href}, and lines, the texts
    of its three lines: the parts' orders; length = what it works out to; order = (≥, a join in it) what it works out
    to, each worked out a level of the formula at a time; and (n, m) its length and order.  A part p_N has length N and
    mstar.js's lower bound at N as its order, and links to N's entry in the appendix (href None here: its link's target
    is checked to be that entry); τ_j has length 2^j and order j, and links to Thue–Morse (thue_morse); a letter is the
    construction of the page whose formula defines it (x = ...), a link to it, #x.  A product's length is the product of
    its parts', its order their sum; a join's length their sum, its order at least the least of theirs.  (Until that
    day a row per step, a part's before the operation that uses it, each with its formula, its length's arithmetic and
    its order's, and each p_N a link to its code or a citation of its example's label.)"""
    built, cols = constructions(text), qi.mstar_data()['cols']
    defined = {lhs: i for i, (_, _, lhs, _) in enumerate(built) if lhs}
    assert len(defined) == sum(1 for c in built if c[2]), [c[2] for c in built]
    done = {}

    def part(node):
        kind, x = node
        return {'p': lambda: dict(n=x, m=cols[x - 1][0], text=f'order(p_{x}) = {cols[x - 1][0]}', kind='p', href=None),
                'tau': lambda: dict(n=2 ** x, m=x, text=f'order(τ_{x}) = {x}', kind='tau', href=thue_morse(text)),
                'name': lambda: (lambda n, m: dict(n=n, m=m, text=f'order({x}) = {m}', kind='name', href=f'#{x}'))(*value(defined[node]))}[kind]()

    def tree(node, f):                     # its length (f = 0) or order (1): a number at a part, (operator, operands) above
        kind, x = node
        return (kind, [tree(k, f) for k in x]) if kind in ('#', '∨') else (part(node)['n'], part(node)['m'])[f]

    RULE = {('#', 0): math.prod, ('∨', 0): sum, ('#', 1): sum, ('∨', 1): min}
    WRITE = {('#', 0): ' · '.join, ('∨', 0): ' + '.join, ('#', 1): ' + '.join, ('∨', 1): lambda xs: f'min({", ".join(xs)})'}

    def level(t, f):                       # each operation whose operands are all numbers, evaluated
        if not isinstance(t, tuple): return t
        kind, ks = t
        return (kind, [level(k, f) for k in ks]) if any(isinstance(k, tuple) for k in ks) else RULE[kind, f](ks)

    def written(t, f):                     # a join inside a product's length in parentheses
        if not isinstance(t, tuple): return length_text(t) if f == 0 else str(t)
        kind, ks = t
        return WRITE[kind, f]([f'({written(k, f)})' if f == 0 and kind == '#' and isinstance(k, tuple) and k[0] == '∨'
                               else written(k, f) for k in ks])

    def worked(node, f):
        t, out = tree(node, f), []
        while isinstance(t, tuple):
            out.append(written(t, f))
            t = level(t, f)
        return ' = '.join(out + [written(t, f)]), t

    def leaves(node):
        kind, x = node
        return [l for k in x for l in leaves(k)] if kind in ('#', '∨') else [node]

    def joined(node):
        return node[0] == '∨' or (node[0] == '#' and any(joined(k) for k in node[1]))

    def value(i):
        if i not in done:
            done[i] = None                                             # a formula that names itself never ends
            node = built[i][3]
            (length, n), (order, m) = worked(node, 0), worked(node, 1)
            parts = [part(l) for l in dict.fromkeys(leaves(node))]
            lines = [', '.join(p['text'] for p in parts), f'length = {length}', f'order {"≥" if joined(node) else "="} {order}']
            done[i] = (dict(parts=parts, lines=lines), (n, m))
        assert done[i] is not None, built[i]
        return done[i][1]

    for i in range(len(built)): value(i)
    return [(claim, *done[i]) for i, (claim, *_) in enumerate(built)]


def data_lo(n):
    """The data's lower bound on m*(n): mstar.js's at n <= NMAX, pow2.js's at a power of 2 beyond."""
    k = n.bit_length() - 1
    assert n <= qi.NMAX or n == 2 ** k, n
    return qi.mstar_data()['cols'][n - 1][0] if n <= qi.NMAX else qi.pow2_data()['cols'][k - 1][0]


# ---------------------------------------------------------------------------------------------------------------------
# The browser runs

# The functions below run in the page, as quals_codes' DRIVER runs them (its op js), after its load has put the
# constructions there as qualsItems.
# The focus (the index of the focused construction, -1 for none), the scroll, the viewport and the page's width, each
# construction as [its data-construction, role, tabIndex, aria-expanded], and how many derivations (class derivation)
# show
LOOK = """() => ({active: qualsItems().indexOf(document.activeElement), scrollX, scrollY, innerWidth, innerHeight,
  scrollW: document.documentElement.scrollWidth,
  items: qualsItems().map(e => [e.dataset.construction, e.getAttribute('role'), e.tabIndex, e.getAttribute('aria-expanded')]),
  shown: [...document.querySelectorAll('.derivation')].filter(e => e.checkVisibility()).length})"""
# Construction i and the element its aria-controls names: if that is a derivation (class derivation), whether it shows,
# its box, each part of it (each [data-part-order]: its data-n and data-m, its text, and its links, each [its href, its
# text, and for an href #id the tag, data-construction and data-lengths of the element that id names]), the texts of
# its lines (its p's), its length and order (its data-n and data-m: claim), and how far any element of it reaches past
# its right edge (spill, CSS px).  A text is written as this file writes math: each sup as ^ and its text, each sub as
# _ and its text, runs of spaces as one.  (Since 2026-11-18; until then each row of its table of steps and its bound.)
READ = """i => {
  const e = qualsItems()[i], next = document.getElementById(e.getAttribute('aria-controls'));
  const rect = x => { const b = x.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const text = x => { const c = x.cloneNode(true);
    c.querySelectorAll('sup').forEach(s => s.replaceWith('^' + s.textContent));
    c.querySelectorAll('sub').forEach(s => s.replaceWith('_' + s.textContent));
    return c.textContent.replace(/\\s+/g, ' ').trim(); };
  const target = h => { const t = h.startsWith('#') && document.getElementById(h.slice(1));
    return t ? [t.tagName, t.dataset.construction ?? null, t.dataset.lengths ?? null] : null; };
  const box = next && next.classList.contains('derivation') ? next : null;
  return {claim: e.dataset.construction, expanded: e.getAttribute('aria-expanded'), rect: rect(e),
    box: box && {shown: box.checkVisibility(), rect: rect(box),
      parts: [...box.querySelectorAll('[data-part-order]')].map(x => ({n: x.dataset.n, m: x.dataset.m, text: text(x),
        links: [...x.querySelectorAll('a')].map(a => [a.getAttribute('href'), text(a), target(a.getAttribute('href'))])})),
      lines: [...box.querySelectorAll(':scope > p')].map(text), claim: [box.dataset.n, box.dataset.m],
      spill: Math.max(...[...box.querySelectorAll('*')].map(x => x.getBoundingClientRect().right)) - rect(box)[2]}};
}"""
# Every formula KaTeX drew, as [its TeX (KaTeX's annotation), and of the construction or join it is in, if any: its
# role, and its data-construction or "join " and its data-join]
# (since 2026-11-18 not those of the facts that page/appendix.js puts in the appendix's entries, drawn when the appendix
# opens: q_every_construction_of_the_appendix_derives_its_claim holds those)
SCAN = """() => [...document.querySelectorAll('.katex annotation[encoding="application/x-tex"]')].filter(a => !a.closest('[data-why]')).map(a => {
  const b = a.closest('[data-construction], [data-join]');
  return [a.textContent, b && b.getAttribute('role'), b && (b.dataset.construction ?? 'join ' + b.dataset.join)];
})"""

# The page changed, each change with the index of the construction it changes (the 2^17 construction's is 4, f # f #
# τ_3's 8; 9 until 2026-11-19, when the 2^27 entry's sentence, which held f # f, became the lift of the 2^22 entry's join:
# since then at() reads each index off the page, Opus 5.5), for the quals that it fails loudly: claim says the 2^17 construction has order 19 (its rules give 18);
# undefined names g, which no construction defines, in dreeves's f # f # τ_3 of the 2^51 entry; mixed drops the
# parentheses around the 2^17 construction's first product, so that # and ∨ meet with no parentheses between them.  And
# for the qual of a join's order: unequal makes the 2^17 construction's second product times τ_2 in place of τ_1, so
# that its two products have orders 18 and 19 (each join of the page joins products of equal orders), its claim the
# least, 172544:18; larger claims the larger, 172544:19.
F17 = '<span data-construction="131072:18">\\((p_{112} \\mathbin{\\#} p_{800}) \\vee'
F51 = '<span data-construction="2251799813685248:53">\\(f \\mathbin{\\#} f'
F17_ALL = F17 + ' (p_{48} \\mathbin{\\#} p_{432} \\mathbin{\\#} \\tau_1)\\)</span>'


def at(claim):
    """The index of the page's construction of that claim among the constructions written in index.html, in page order."""
    claims = [m.group(1) for m in CONSTRUCTION.finditer(qi.page())]
    assert claims.count(claim) == 1, (claim, claims)
    return claims.index(claim)


CHANGES = {'claim': (F17, F17.replace('131072:18', '131072:19'), at('131072:18')),
           'undefined': (F51, F51.replace('\\(f \\mathbin', '\\(g \\mathbin'), at('2251799813685248:53')),
           'mixed': (F17, F17.replace('\\((p_{112} \\mathbin{\\#} p_{800})', '\\(p_{112} \\mathbin{\\#} p_{800}'), at('131072:18')),
           'unequal': (F17_ALL, F17_ALL.replace('131072:18', '172544:18').replace('\\tau_1', '\\tau_2'), at('131072:18')),
           'larger': (F17_ALL, F17_ALL.replace('131072:18', '172544:19').replace('\\tau_1', '\\tau_2'), at('131072:18'))}


def changed(name):
    """index.html with the change CHANGES[name] made, its old text found exactly once."""
    old, new, _ = CHANGES[name]
    text = qi.page()
    assert text.count(old) == 1, (name, text.count(old))
    return text.replace(old, new)


def largest():
    """The index of the construction with the longest derivation, by its lines' characters (since 2026-11-18; the most
    steps until then)."""
    sizes = [sum(map(len, box['lines'])) for _, box, _ in derivations()]
    return sizes.index(max(sizes))


def run(name):
    """drive's report for one configuration, made on first use, its items the page's constructions:
    light: 1280 px wide; at load the constructions; then Tab pressed until one has focus, and Enter, Enter, Space and
           Space to it, the page looked at before and after each and the construction read after each; then each
           construction clicked twice, read after each click; then every formula KaTeX drew scanned.
    phone: 390 px wide, a phone's; the largest derivation's construction tapped and read, the page looked at; then every
           other construction tapped and read, and the page looked at.
    claim, undefined, mixed, unequal, larger: the page with CHANGES[name], looked at as loaded, then the construction
           it changes clicked and read."""
    if name not in RUNS:
        assert constructions(), 'no construction on the page'
        n, big = len(constructions()), largest()
        keys = [['tabTo', CONSTRUCTIONS, 800], ['js', LOOK]] + [
            s for k in ('Enter', 'Enter', 'Space', 'Space') for s in (['js', LOOK], ['key', k], ['js', LOOK], ['js', READ, 0])]
        steps = {                                      # each configuration's (viewport, steps, page), made when run
            'light': lambda: (qc.DESKTOP, [['load'], ['js', LOOK]] + keys
                              + [s for i in range(n) for s in (['click', i], ['js', READ, i]) * 2] + [['js', SCAN]], None),
            'phone': lambda: (qc.PHONE, [['load'], ['click', big], ['js', READ, big], ['js', LOOK]]
                              + [s for i in range(n) if i != big for s in (['click', i], ['js', READ, i])]
                              + [['js', LOOK]], None),
        }.get(name, lambda: (qc.DESKTOP, [['load'], ['js', LOOK], ['click', CHANGES[name][2]], ['js', READ, CHANGES[name][2]]],
                             changed(name)))()
        RUNS[name] = qc.drive(steps[0], steps[1], steps[2], items=CONSTRUCTIONS)
    return RUNS[name]


def opened(R):
    """The light run's reads of open derivations (aria-expanded true), by index of their construction, from its clicks."""
    n = len(constructions())
    clicks = R['steps'][-4 * n - 1:-1]
    return {i: clicks[4 * i + 1] for i in range(n)}


# ---------------------------------------------------------------------------------------------------------------------
# Quals

def q_every_construction_of_the_appendix_derives_its_claim():
    # Replicata: index.html loaded on its own (headless Chrome, its own profile), and in the page, once it has loaded, a
    # click (the element's click()) on each construction of the facts that page/appendix.js puts in the appendix's
    # entries, one after another, each read: its claim, and the bound of the derivation it shows.
    # Expectata (Opus 5.5, 2026-11-18; dreeves, of the appendix: "make everything consistent and complete and
    # anti-magic"): one construction for each length whose lower bound is a join or a product, by mstar.js up to its
    # last n and by pow2.js past it; each derives its claim, the bound n:m of its derivation; nothing is thrown.  A part
    # p_N with no code on the page whose own lower bound is a join or a product links to N's entry (page/codes.js).
    # Resultata before: a click on 356's construction, p_8 ∨ p_348, threw ['356:3','348',['join',8,340]]: codes.js
    # could only cite an example for a part with no code, and 348's lower bound is a join.
    got = appendix_derivations()
    # 2026-11-30: include the appendix's first four past product rows too.
    # A power of two past the cap takes its Figure 2 construction on overlap.
    data = qi.mstar_data()
    rows = qi.mstar_rows(data)
    rows.update({2**k: row for k, row in enumerate(qi.pow2_data()['cols'], 1) if 2**k > data['nmax']})
    want = [f'{n}:{row[0]}' for n, row in rows.items() if n % 4 == 0 and row[2][0] in ('join', 'product', 'joins')]
    assert got['errs'] == [] and sorted(c for c, _, _ in got['out']) == sorted(want), (got['errs'][:3], len(got['out']), len(want))   # (an entry by hand of several lengths holds their facts at its first)
    # (the box's data-n and data-m since 2026-11-18, when its bound under the steps went: until then that bound's text)
    bad = [(c, b) for c, b, _ in got['out'] if b != c]
    assert bad == [], bad[:5]


@lru_cache(maxsize=None)
def appendix_derivations():
    """index.html loaded on its own (headless Chrome, its own profile), and in the page, once it has loaded, a click (the
    element's click()) on each construction of the facts that page/appendix.js puts in the appendix's entries, one
    after another, each read: {out: [[its claim, the bound n:m of the derivation it shows, its parts' links], ...],
    errs: what was thrown}, a part's link [its words, its href, the element that the href names, as [its tag, its
    classes, its data-lengths], or null].  (Shared since 2026-11-19 by the two quals of the appendix's derivations; the
    first's own run, without the links, until then.)"""
    import json, html, shutil, tempfile
    probe = ('<script>addEventListener("load", () => setTimeout(() => { const errs = []; addEventListener("error", e => errs.push(String(e.message)));'
             ' const at = h => { const t = h.startsWith("#") ? document.getElementById(h.slice(1)) : null; return t ? [t.tagName, t.className, t.dataset.lengths ?? null] : null; };'
             ' const out = [...document.querySelectorAll("section.appendix [data-why] [data-construction]")].map(e => { e.click();'
             ' const box = document.getElementById(e.getAttribute("aria-controls") || "");'
             ' return [e.dataset.construction, box ? box.dataset.n + ":" + box.dataset.m : null,'
             ' box ? [...box.querySelectorAll("[data-parts] a")].map(a => [a.textContent, a.getAttribute("href"), at(a.getAttribute("href"))]) : null]; });'
             ' document.documentElement.dataset.derived = JSON.stringify({out, errs}); }, 1500));</script>')
    d = tempfile.mkdtemp(prefix='derivations-quals-')
    try:
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(qi.page().replace('</body>', probe + '</body>'))
        qi.copy_page_dir(d)
        shutil.copy(qi.DATA, qi.data_file(d, 'mstar.js'))
        shutil.copy(qi.POW2, qi.data_file(d, 'pow2.js'))
        dom = qi.chrome(d, ['--window-size=1280,1000', '--virtual-time-budget=20000', '--dump-dom', 'file://' + os.path.join(d, 'index.html')])
    finally:
        shutil.rmtree(d)
    m = re.search(r'<html[^>]* data-derived="([^"]*)"', dom)
    assert m, dom[:300]
    return json.loads(html.unescape(m[1]))


def q_every_part_p_n_of_the_appendix_links_to_its_entry():
    # Replicata: the appendix's derivations, each clicked (appendix_derivations), and in each its parts' links: their
    # words, their hrefs and the elements those name.
    # Expectata (Opus 5.5, 2026-11-19; dreeves, of the parts past the chart, which linked to their codes in the Symmetry
    # section: "yes, full anti-magic, add the new entries"): every part p_N of every derivation links to N's entry in
    # the appendix, a p.entry whose data-lengths lists N, as q_leaves_resolve has the page's own derivations do since
    # 2026-11-18; the parts past the chart among them (p_2096, p_2528 and p_2608, of the joins of powers of 2 from 2^22
    # on), the control that the run reaches them.  Nothing is thrown.
    # Resultata before: p_2096, p_2528 and p_2608 linked to their codes in the Symmetry section, #2096:12, #2528:13 and
    # #2608:13 (page/codes.js), the appendix having no entry past 2048 but those of powers of 2.
    got = appendix_derivations()
    ps = [(claim, int(text[1:]), href, at) for claim, _, links in got['out'] for text, href, at in links if re.fullmatch(r'p\d+', text)]
    lands = lambda n, at: at is not None and at[0] == 'P' and 'entry' in at[1].split() and str(n) in (at[2] or '').split()
    bad = [x for x in ps if not lands(x[1], x[3])]
    assert got['errs'] == [] and bad == [], (got['errs'][:3], len(bad), bad[:5])
    # (Fable 5.2, 2026-11-21, with quals_index's q_powers_of_2_on_the_page_follow_pow2_js: the parts past the chart are those of pow2.js's joins,
    # whichever they are; {2096, 2528, 2608} as a literal until then, of which the firsts of that day left 2528 alone.)
    long = {n for c in qi.pow2_data()['cols'] if c[2][0] == 'joins' for q in c[2][1] for n, m in q if n > qi.DATA_NMAX and n != 2 ** m}
    assert long and long <= {n for _, n, _, _ in ps}, (sorted(long), sorted({n for _, n, _, _ in ps if n > qi.DATA_NMAX}))


def q_every_construction_formula_is_expandable():
    # Replicata: index.html outside its comments: every formula \( ... \) that builds sequences of the page with # and ∨
    # (construction_formulas); and the light run (1280 px): at load, each construction (data-construction); each
    # clicked twice, read after each click; then every formula KaTeX drew.
    # Expectata (dreeves agreed, 2026-10-31, that "the page's construction formulas should be clickable like codes, and
    # expand into their derivation"): every such formula is the whole of a construction, <span
    # data-construction="N:M">, or of a join of codes (data-join); there is one construction at least; each is a button
    # (role button, in the tab order, collapsed at load, aria-expanded false), under the pointer at each click; its first
    # click shows its derivation below it (after its block, quals_codes' q_boxes_open_after_their_blocks), expanded
    # (aria-expanded true), the derivation the element its aria-controls names, and its second click hides
    # it, collapsed again; after the page loaded, every such formula that KaTeX drew is in such a button, its TeX the
    # TeX of the page's source; and nothing is logged.
    # Resultata before: no construction: the 10 such formulas other than the 528 entry's join were KaTeX text, their
    # names links to codes, and none a button.
    blank = qi.blank_comments(qi.page())
    formulas = construction_formulas(m.group(1) for m in re.finditer(r'\\\((.*?)\\\)', blank, re.S))
    wrapped = ([tex for _, tex in CONSTRUCTION.findall(blank)]
               + re.findall(r'<span data-join="[^"]*" data-order="\d+">\\\((.*?)\\\)</span>', blank, re.S))
    assert sorted(formulas) == sorted(wrapped), ([tex for tex in formulas if tex not in wrapped], wrapped)
    built = constructions()
    assert built, 'no construction'
    R = run('light')
    assert R['errors'] == [], R['errors'][:5]
    load = R['steps'][1]
    assert load['items'] == [[claim, 'button', 0, 'false'] for claim, *_ in built] and load['shown'] == 0, load
    bad = []
    clicks = R['steps'][-4 * len(built) - 1:-1]
    for i, (claim, *_) in enumerate(built):
        first, shown, second, hidden = clicks[4 * i:4 * i + 4]
        box = shown['box']
        states = [shown['claim'], shown['expanded'], bool(box and box['shown'] and box['rect'][1] >= shown['rect'][3] - 0.5),
                  hidden['expanded'], bool(hidden['box'] and hidden['box']['shown']), first[2], second[2]]
        if states != [claim, 'true', True, 'false', False, True, True]: bad.append((i, claim, states))
    assert bad == [], bad
    drawn = construction_formulas(tex for tex, _, _ in R['steps'][-1])
    scan = [s for s in R['steps'][-1] if qi.unlink(s[0]) in drawn]
    assert scan and all(role == 'button' and owner for _, role, owner in scan), [s for s in scan if s[1] != 'button']
    assert ([(owner, tex.strip()) for tex, _, owner in scan if not owner.startswith('join ')]
            == [(claim, tex.strip()) for claim, tex, *_ in built]), (scan, built)


def q_derivations_total_the_stated_bounds():
    # Replicata: each construction of index.html, its claim N:M (data-construction: the bound m*(N) ≥ M that the page
    # states with it), the light run's read of its derivation (each construction clicked), this file's derivation of its
    # TeX (derivations: mstar.js's lower bounds for p_N, τ_j, and the page's constructions for their letters), the
    # data's lower bound at N (mstar.js, or pow2.js at a power of 2 beyond 1024) and the page's new results there
    # (mstar.NEW, which mstar.py holds to the page's table of new results).
    # Expectata (the request: "the total, which must equal the bound the page states, or it fails loudly"; "Each
    # derivation's total equals the page's stated bound and the data's"): the derivation shows every step that this
    # file derives, in the same order, each with the same texts (its formula, its length's arithmetic and its order's)
    # and the same exact n and m (data-n, data-m); its last step's n and m are N and M, and its bound reads m^*(N) ≥ M;
    # and M is the data's lower bound at N and the new results' lower bound there, except for SUPERSEDED, where M is less
    # than both.  Spec change (Opus 5.5, 2026-11-18, the box redone at dreeves's word: "the first table is confusing and
    # looks misaligned", "it seems to have redundancies like repeating the formula and m* inequality"): the derivation
    # shows its parts and its lines as this file derives them (each part's text, n and m; the parts' orders, its length
    # worked out, its order worked out), and its own length and order (data-n, data-m) are N and M; no steps, no bound.
    # Resultata before: no construction and no derivation.
    R = run('light')
    shown, mine = opened(R), derivations()
    assert mine, 'no construction'
    bad = []
    for i, (claim, made, (n, m)) in enumerate(mine):
        box = shown[i]['box']
        got = box and ([(x['text'], x['n'], x['m']) for x in box['parts']], box['lines'], box['claim'])
        want = ([(x['text'], str(x['n']), str(x['m'])) for x in made['parts']], made['lines'], [str(n), str(m)])
        if got != want or claim != f'{n}:{m}':
            bad.append((claim, got, want))
    assert bad == [], bad
    below = [(claim, data_lo(n), mstar.NEW[n][0]) for claim, _, (n, m) in mine if not m == data_lo(n) == mstar.NEW[n][0]]
    assert sorted(claim for claim, *_ in below) == sorted(SUPERSEDED), below
    assert all(int(claim.split(':')[1]) < min(lo, new) for claim, lo, new in below), below


def q_leaves_resolve():
    # Replicata: the light run's reads of the derivations (each construction clicked), their parts (the steps of a
    # name: p_N, τ_j or a letter), with their links and what each link names; quals_index.OFF_PAGE, the names of
    # examples the page does not show; mstar.js's columns.
    # Expectata (the request: "page codes: show N, M and a jump to the code, where it expands; τ_j: Thue–Morse, length
    # 2^j, order j; any off-page code, such as BGPW's p240 in 2^20's construction (quals_index.OFF_PAGE): its stated
    # order and its source, cited, not expanded"): a part p_N whose code the page shows, <code id="N:M"> with M
    # mstar.js's lower bound at N, has length N and order M and is a link to that code; τ_j has length 2^j and order j,
    # from Thue–Morse, with no link; a part p_N whose code the page does not show has no link, its name is in OFF_PAGE,
    # and it cites mstar.js's example label at N, its order mstar.js's lower bound there; a letter is a link to the
    # construction of the page that defines it; and the parts cited are exactly OFF_PAGE's.
    # Spec change (Opus 5.5, 2026-11-18; dreeves: "why do we need to specify inline in the expansion where the
    # littlewood polynomials come from? just make every one a link. the entry linked to can say where it came from (BGPW
    # table 4 or whatever). consistency/anti-magic"): every part one link, which lands: p_N on N's entry in the appendix
    # (a p.entry whose data-lengths lists N), its order mstar.js's lower bound at N; τ_j on Thue–Morse at the OEIS
    # (thue_morse), its length 2^j; a letter on the construction that defines it.  No part cited (OFF_PAGE).
    # Resultata before: no derivation, so no part.
    R = run('light')
    shown, mine = opened(R), derivations()
    cols = qi.mstar_data()['cols']
    defines = {lhs[1]: claim for claim, _, lhs, _ in constructions() if lhs}
    bad = []
    for i, (claim, made, _) in enumerate(mine):
        for x, got in zip(made['parts'], shown[i]['box']['parts'], strict=True):
            n, m, kind, links = x['n'], x['m'], x['kind'], got['links']
            lands = {'p': lambda h, t, at: (t == f'p_{n}' and h.startswith('#entry-') and at is not None and at[0] == 'P'
                                            and str(n) in at[2].split() and cols[n - 1][0] == m),
                     'tau': lambda h, t, at: t == f'τ_{m}' and h == thue_morse() and n == 2 ** m,
                     'name': lambda h, t, at: h == x['href'] and at == ['SPAN', defines[h[1:]], None]}[kind]
            if not (len(links) == 1 and lands(*links[0])): bad.append((claim, x['text'], got))
    assert bad == [], bad


def q_constructions_take_tab_enter_and_space():
    # Replicata: the light run, as loaded: Tab pressed until a construction has focus; then, to it, Enter, Enter, Space
    # and Space, real key presses, the page looked at before and after each and the construction read after each.
    # Expectata: the button semantics a reader with a keyboard needs, as the codes have: Tab reaches the constructions,
    # the page's first one first; Enter shows its derivation, Enter hides it, Space shows it and Space hides it
    # (aria-expanded true, false, true, false); the focus stays on it; and Space does not scroll the page.
    # Resultata before: Tab never reached a construction (800 presses): there was none.
    R = run('light')
    tabs, look = R['steps'][2], R['steps'][3]
    assert look['active'] == 0, (tabs, look['active'])
    presses = [R['steps'][4 + 4 * j:8 + 4 * j] for j in range(4)]      # look, key, look, read
    got = [(key, after['active'], read['expanded'], bool(read['box'] and read['box']['shown']))
           for before, key, after, read in presses]
    assert got == [('Enter', 0, 'true', True), ('Enter', 0, 'false', False),
                   ('Space', 0, 'true', True), ('Space', 0, 'false', False)], got
    assert all(before['scrollY'] == after['scrollY'] for before, key, after, read in presses if key == 'Space'), \
        [(before['scrollY'], after['scrollY']) for before, key, after, read in presses]


def q_derivations_fit_a_phone():
    # Replicata: index.html as a phone shows it (390 px wide, 844 tall, 3 device px per CSS px, touch; the phone run):
    # the construction with the largest derivation (the most steps) tapped, then every other construction tapped too,
    # each read after its tap.
    # Expectata (no sideways scroll at phone width): the largest derivation shows within the viewport's width with the
    # page no wider than the viewport; every derivation shows, no element of it reaching past its right edge and none
    # taller than the viewport; with every derivation shown, the page is still no wider than the viewport; and nothing
    # is logged.
    # Resultata before: no construction to tap.
    R = run('phone')
    assert R['errors'] == [], R['errors'][:5]
    read, look, last = R['steps'][2], R['steps'][3], R['steps'][-1]
    box = read['box']
    assert box and box['shown'] and box['lines'] == derivations()[largest()][1]['lines'], read   # (its lines since 2026-11-18: its steps until then)
    left, top, right, bottom = box['rect']
    assert 0 <= left and right <= look['innerWidth'] == 390 and look['scrollW'] <= look['innerWidth'], (box['rect'], look['scrollW'])
    reads = [read] + R['steps'][5:-1:2]
    assert sorted(r['claim'] for r in reads) == sorted(c[0] for c in constructions()), [r['claim'] for r in reads]
    bad = [(r['claim'], r['box'] and (r['box']['shown'], r['box']['rect'], r['box']['spill'])) for r in reads
           if not (r['box'] and r['box']['shown'] and r['box']['spill'] <= 0.5
                   and r['box']['rect'][3] - r['box']['rect'][1] <= look['innerHeight'])]
    assert bad == [], bad
    assert last['scrollW'] <= last['innerWidth'] and all(c[3] == 'true' for c in last['items']), \
        (last['scrollW'], [c for c in last['items'] if c[3] != 'true'])


def q_a_construction_that_is_not_its_claim_fails_loudly():
    # Replicata: the page changed three ways (CHANGES), each loaded, then the construction it changes clicked: the 2^17
    # construction said to have order 19 (claim); g, which no construction defines, in place of the first f of
    # f # f # τ_3 (undefined); and the 2^17 construction's first product without its parentheses, # and ∨ meeting
    # (mixed).
    # Expectata (fail loudly, never fix silently; as a code's, a construction's form is checked as the page loads and its
    # arithmetic, which reads mstar.js, at its click): the claim's and the undefined name's pages load with every
    # construction a button, and the click throws an error that names the construction (its data-construction) and
    # shows no derivation, the construction staying collapsed (nothing logged before the click: the error may be logged
    # as the next step begins, the browser reporting it on its own time); the mixed formula's page throws as it loads,
    # naming the construction, and no construction is a button.
    # Resultata before: no construction, so none of the three changes could be made.  Then (2026-10-31, the arithmetic
    # checked as the page loaded) quals_index's charts, drawn from made-up data, failed on the constructions' errors.
    for name, claim in (('claim', '131072:19'), ('undefined', '2251799813685248:53')):
        R = run(name)                         # steps: load, look, click (step 2), read
        assert R['errors'] and all(k >= 2 for k, _ in R['errors']) and any(claim in line for _, line in R['errors']), (name, R['errors'])
        assert all(c[1] == 'button' for c in R['steps'][1]['items']), (name, R['steps'][1]['items'])
        read = R['steps'][3]
        assert read['claim'] == claim and read['expanded'] == 'false' and read['box'] is None, (name, read)
    R = run('mixed')                          # steps: load (step 0), look, click, read
    assert R['errors'] and all(k == 0 for k, _ in R['errors']) and any('131072:18' in line for _, line in R['errors']), R['errors']
    assert all(c[1] is None for c in R['steps'][1]['items']), R['steps'][1]['items']


def q_a_join_has_the_least_order_of_its_parts():
    # Replicata: the page with the 2^17 construction's second product times τ_2 in place of τ_1 (CHANGES), so that its
    # two products have orders 18 and 19: claimed as 172544:18, the lesser, loaded and the construction clicked
    # (unequal); and claimed as 172544:19, the larger, loaded (larger).
    # Expectata (the request: "a join has at least the smaller order of its parts"; and "Check whether any join inside a
    # construction claims more than the smaller order of its parts"): the derivation's join has min(18, 19) = 18, and its
    # bound reads m^*(172544) ≥ 18, nothing logged; the claim of the larger order throws at the click, naming it, and
    # shows no derivation.
    # Resultata before: the page's joins all join products of equal orders, so that no qual above tells the least
    # order from the greatest: a page script that gave a join the greater of its parts' orders passed them all
    # (scratch/derive-20261031/mutants.log), and failed this qual (scratch/derive-20261031/red/).
    R = run('unequal')
    assert R['errors'] == [], R['errors'][:5]
    read = R['steps'][3]
    assert read['claim'] == '172544:18' and read['box'] and read['box']['shown'], read
    # (Spec change, 2026-11-18, the box redone at dreeves's word: its length and order worked out, and its own data-n and
    # data-m, in place of its last step's cells and its bound, m^*(172544) ≥ 18.)
    lines = read['box']['lines']
    assert lines[1:] == ['length = 112 · 800 + 48 · 432 · 4 = 89600 + 82944 = 172544',
                         'order ≥ min(7 + 11, 6 + 11 + 2) = min(18, 19) = 18'] and read['box']['claim'] == ['172544', '18'], (lines, read['box']['claim'])
    R = run('larger')                         # steps: load, look, click (step 2), read
    assert R['errors'] and all(k >= 2 for k, _ in R['errors']) and any('172544:19' in line for _, line in R['errors']), R['errors']
    assert R['steps'][3]['expanded'] == 'false' and R['steps'][3]['box'] is None, R['steps'][3]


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
