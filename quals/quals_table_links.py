"""Tables 1 and 2 in Chrome. Run with python3 -B quals/quals_table_links.py."""
import html
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

import quals_index as page


PROBE = """<script>
addEventListener('load', async () => {
  const wait = () => new Promise(resolve => setTimeout(resolve, 1000));
  await wait();
  const fold = document.querySelector('section.appendix details');
  const rows = ['ns', 'vals'].map(c => [...document.querySelectorAll('.new-block tr.' + c + ' td')]);
  const links = rows.map(row => row.map(td => {
    const a = td.querySelector('a[href]');
    const target = document.getElementById(a?.hash.slice(1));
    return [a?.getAttribute('href'), target?.closest('section.appendix p.entry')?.dataset.lengths,
            a?.textContent === td.textContent];
  }));
  const clicks = [];
  for (const td of [rows[1].at(-1), rows[0][0]]) {
    td.querySelector('a')?.click();
    await wait();
    const p = document.querySelector('section.appendix p.entry:target');
    const top = p?.getBoundingClientRect().top;
    clicks.push([location.hash, fold.open, top > -1 && top < innerHeight, !!p?.querySelector('.katex')]);
    fold.open = false;
    await wait();
  }
  document.documentElement.dataset.probe = JSON.stringify({links, clicks});
  document.body.replaceChildren();  // Leave the rendered appendix out of Chrome's DOM dump.
});
</script>"""


class TableLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = [str(n) for frame in page.new_block_cells() for table in frame for n, *_ in table]
        with tempfile.TemporaryDirectory(prefix='table-links-') as d:
            page.copy_page_dir(d)
            for name in ('mstar.js', 'pow2.js', 'progress.js'):
                shutil.copy(Path(page.HERE, page.PAGEDATA, name), page.data_file(d, name))
            path = Path(d, 'index.html')
            path.write_text(page.page().replace('</body>', PROBE + '</body>'), encoding='utf-8')
            dom = page.chrome(d, ['--window-size=1280,900', '--virtual-time-budget=12000', '--dump-dom', path.as_uri()])
        result = re.search(r'<html[^>]* data-probe="([^"]*)"', dom)
        assert result, dom[:500]
        cls.report = json.loads(html.unescape(result[1]))

    def test_every_length_and_bound_links_to_its_entry(self):
        # Read each table as written, then follow each cell's fragment to its actual appendix heading.
        for row in self.report['links']:
            self.assertEqual(len(row), len(self.ns))
            for n, cell in zip(self.ns, row):
                self.assertEqual(cell, ['#entry-' + n, n, True])

    def test_clicks_open_the_fold_and_land_on_the_drawn_heading(self):
        # Follow Table 2's last bound before KaTeX draws the appendix, close it and follow Table 1's first n.
        self.assertEqual(self.report['clicks'], [['#entry-' + n, True, True, True] for n in (self.ns[-1], self.ns[0])])


if __name__ == '__main__':
    unittest.main()
