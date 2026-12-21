from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from stocking_pages import browse_index, directory_html, related_html


class StockingNavigation(unittest.TestCase):
    def test_full_directory_and_related_links(self):
        lakes = json.loads((ROOT / 'web/data/stocking.json').read_text())['lakes']
        by_id = {lake['slug']: lake for lake in lakes}
        labels, titles, namesakes, related, groups = browse_index(lakes)
        self.assertEqual(len(set(titles.values())), len(lakes))
        self.assertEqual(len(set(labels.values())), len(lakes))
        directory = directory_html(groups, labels, by_id)
        self.assertCountEqual(re.findall(r'href="./([a-f0-9]{16})/"', directory), by_id.keys())
        for lake in lakes:
            slug = lake['slug']
            html = related_html(lake, labels, namesakes, related)
            paths = re.findall(r'href="../([a-f0-9]{16})/"', html)
            self.assertNotIn(slug, paths)
            self.assertEqual(len(paths), len(set(paths)))
            for dest in paths:
                target = by_id[dest]
                self.assertEqual(lake['province'], target['province'])
                if dest in namesakes[slug]:
                    self.assertEqual(lake['name'].casefold(), target['name'].casefold())
                elif related[slug][dest][0] == 'region':
                    self.assertEqual(lake['region'].casefold(), target['region'].casefold())
                else:
                    for item in (lake, target):
                        self.assertIn(related[slug][dest][1],
                                      {e['species'].strip().casefold() for e in item['events'] if e['species']})

    def test_names_reused_in_province_and_region(self):
        records = [dict(slug=f'{n:016x}', name='A & B', region=area, province='ON',
                        id=f'X-{n}', events=[]) for n, area in enumerate(('NORTH', 'South', 'SOUTH'))]
        labels, titles, names, links, groups = browse_index(records)
        self.assertIn('A & B fish stocking — North, ON', titles.values())
        self.assertIn('A & B fish stocking — South, ON · X-2', titles.values())
        self.assertIn('A &amp; B — South, ON · X-1', related_html(records[0], labels, names, links))
        self.assertEqual(titles, browse_index(list(reversed(records)))[1])
        records[0]['slug'] = '../outside'
        with self.assertRaises(ValueError):
            browse_index(records)
