"""Chart proof links, keyboard access to both figures, and Table 3 on a narrow phone."""
import unittest

import quals_codes as browser


STATE = """name => {
  const chart = document.getElementById(name + '-chart'), panel = document.getElementById(name + '-panel');
  const hint = document.getElementById(chart.getAttribute('aria-describedby'));
  return {hash: location.hash, shown: !panel.hidden, focused: document.activeElement.id,
    kind: panel.dataset.kind, readout: document.getElementById(name + '-readout').innerText,
    hint: !!hint && hint.checkVisibility() && !!hint.innerText.trim(),
    omitted: [...document.querySelectorAll('#mstar-omit input')].every(e => e.checked)};
}"""


class ChartNavigation(unittest.TestCase):
    def test_each_filtered_column_still_has_its_shared_address(self):
        # Load an odd column's shared address with the default omissions. Then follow links
        # to cells from the other three omitted classes, and one ordinary column as a control.
        steps = [['visit', '#n1'], ['js', STATE, 'mstar']]
        hashes = ['#n1', '#n6m1', '#n12m3', '#n200m7', '#n2']
        for fragment in hashes[1:]:
            steps.extend([['js', """hash => new Promise(done => {
              addEventListener('hashchange', () => requestAnimationFrame(() => done(true)), {once:true});
              location.hash = hash;
            })""", fragment], ['js', STATE, 'mstar']])
        result = browser.drive(browser.DESKTOP, steps)
        self.assertFalse(result['errors'], result['errors'])
        for state, fragment in zip(result['steps'][1::2], hashes):
            with self.subTest(fragment=fragment):
                self.assertEqual([state['hash'], state['shown'], state['focused'], state['omitted']],
                                 [fragment, True, 'mstar-panel-title', True])
                self.assertEqual(state['kind'] == 'column', 'm' not in fragment)

    def test_both_figures_read_and_open_a_keyboard_selection(self):
        # Focus the chart, open the starting cell, return with Escape, and move one column
        # right and one row up. Enter opens that exact proof; Tab can leave the canvas.
        for name, first, second in [('mstar', '#n2m1', '#n4m2'), ('pow2', '#k1d1', '#k2d2')]:
            with self.subTest(chart=name):
                steps = [['visit', ''], ['js', """name => {
                    const e = document.getElementById(name + '-chart'); e.focus(); return e.id;
                  }""", name], ['js', STATE, name], ['key', 'Enter'], ['js', STATE, name],
                         ['key', 'Escape'], ['key', 'ArrowLeft', 8], ['key', 'ArrowDown', 8],
                         ['key', 'ArrowRight', 8], ['key', 'ArrowUp', 8], ['js', STATE, name],
                         ['key', 'Enter'], ['js', STATE, name], ['key', 'Escape'], ['key', 'Tab'],
                         ['js', STATE, name]]
                result = browser.drive(browser.DESKTOP, steps)
                self.assertFalse(result['errors'], result['errors'])
                start, opened, moved, proof, left = (result['steps'][i] for i in (2, 4, 10, 12, 15))
                self.assertTrue(start['hint'], start)
                self.assertEqual([opened['shown'], opened['hash'], opened['focused']],
                                 [True, first, name + '-panel-title'])
                self.assertFalse(moved['shown'], moved)
                self.assertNotEqual(moved['readout'], start['readout'])
                self.assertEqual([proof['shown'], proof['hash'], proof['focused']],
                                 [True, second, name + '-panel-title'])
                self.assertNotEqual(left['focused'], name + '-chart')

    def test_unplotted_proof_links_its_active_omission(self):
        # A shared proof identifies the filter hiding its column. Following its link
        # focuses that checkbox without changing it. Visible columns and rows need no notice.
        inspect = """() => {
          const links = [...document.querySelectorAll('#mstar-panel a[href^="#"]')];
          const link = links.find(a => a.checkVisibility() && document.getElementById(a.hash.slice(1))?.matches('#mstar-omit input'));
          const box = link && document.getElementById(link.hash.slice(1));
          return {factor: box?.dataset.factor, sameLabel: !!box && link.innerText.trim() === box.labels[0].innerText.trim(),
            visible: !!link};
        }"""
        follow = """() => {
          const a = [...document.querySelectorAll('#mstar-panel a[href^="#"]')].find(a =>
            a.checkVisibility() && document.getElementById(a.hash.slice(1))?.matches('#mstar-omit input'));
          a?.click(); return !!a;
        }"""
        focused = """() => {
          const box = document.activeElement, {top, bottom} = box.getBoundingClientRect();
          return [box.dataset.factor, box.checked, top >= 0 && bottom <= innerHeight];
        }"""
        steps = [['visit', '#n6m1'], ['js', inspect], ['js', follow], ['js', focused],
                 ['visit', '?view=ordinary#n2m1'], ['js', inspect],
                 ['visit', '?view=row#m2'], ['js', inspect]]
        result = browser.drive(browser.DESKTOP, steps)
        self.assertFalse(result['errors'], result['errors'])
        self.assertEqual(result['steps'][1], {'factor': '2', 'sameLabel': True, 'visible': True})
        self.assertEqual(result['steps'][3], ['2', True, True])
        self.assertFalse(result['steps'][5]['visible'])
        self.assertFalse(result['steps'][7]['visible'])

    def test_keyboard_selection_can_cross_the_edge_of_the_view(self):
        # Start Figure 2 at k = 1 under its smallest cap. The next column beyond the cap
        # has to become visible as the keyboard reaches it, and its proof must agree.
        setup = """() => {
          document.querySelector('#pow2-caps [data-cap="16"]').click();
          document.getElementById('pow2-chart').focus(); return true;
        }"""
        pressed = """() => !!document.querySelector('#pow2-caps [aria-pressed="true"]')"""
        steps = [['visit', ''], ['js', setup], ['js', pressed]] + [['key', 'ArrowRight', 8]] * 16
        steps.extend([['js', pressed], ['key', 'Enter'], ['js', STATE, 'pow2']])
        result = browser.drive(browser.DESKTOP, steps)
        self.assertFalse(result['errors'], result['errors'])
        self.assertTrue(result['steps'][2])
        self.assertFalse(result['steps'][-3])
        self.assertEqual(result['steps'][-1]['hash'], '#k17d1')
        self.assertTrue(result['steps'][-1]['shown'])

    def test_table_three_fits_a_320_pixel_phone(self):
        # Table 3 should fit between the section margins; the whole page used to scroll
        # sideways because its fourth column ended at x = 328 on a 320 CSS pixel phone.
        measure = """() => {
          const table = document.querySelector('#smallest-table').closest('table');
          return [table.getBoundingClientRect().right, table.closest('section').getBoundingClientRect().right,
            document.documentElement.scrollWidth, document.documentElement.clientWidth];
        }"""
        result = browser.drive(browser.PHONE | {'width': 320}, [['visit', ''], ['js', measure]])
        self.assertFalse(result['errors'], result['errors'])
        edge, available, page, viewport = result['steps'][1]
        self.assertLessEqual(edge, available + 1)
        self.assertEqual(page, viewport)


if __name__ == '__main__':
    unittest.main()
