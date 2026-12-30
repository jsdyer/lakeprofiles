"""Lock the Rainbow Lake example to distinct provincial records and a fixed period."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from rainbow import embed, prepare


class RainbowLakes(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / 'web/rainbow.json').read_text())
        self.data = json.loads((ROOT / 'web/data/stocking.json').read_text())

    def test_opening_records_and_scope(self):
        game = prepare(self.config, self.data)
        self.assertEqual((game['start'], game['end']), (2017, 2025))
        self.assertEqual(len(game['rounds']), 8)
        self.assertEqual(game['rounds'][0]['key'], 'ontario')
        lakes = game['rounds'][0]['lakes']
        self.assertEqual([(l['region'], l['unofficial'], l['events']) for l in lakes], [
            ('Bridgland', False, [[2017, 1, 1000], [2020, 1, 1000], [2023, 1, 1000]]),
            ('Hunter', False, [[2025, 0, 2300]]),
            ('Viel', True, [[2018, 0, 350], [2021, 0, 350], [2024, 0, 350]]),
        ])

    def test_ignores_other_places_stages_species_and_years(self):
        before = prepare(self.config, self.data)
        lake = next(lake for lake in self.data['lakes'] if lake['slug'] == 'a7ab61112a9d1f83')
        event = lake['events'][0]
        self.data['lakes'].extend([dict(lake, province='MB'), dict(lake, name='Rainbow Lakes')])
        lake['events'].extend([dict(event, year=2016), dict(event, year=2026),
                               dict(event, stage='Fry'), dict(event, species='Lake Trout')])
        self.assertEqual(before, prepare(self.config, self.data))

    def test_missing_count_fails_closed(self):
        lake = next(lake for lake in self.data['lakes'] if lake['slug'] == 'ae76c01c15993fbc')
        for event in lake['events']:
            event['number'] = None
        with self.assertRaisesRegex(ValueError, 'yearling numbers'):
            prepare(self.config, self.data)

    def test_source_content_cannot_end_the_json_block(self):
        result = embed('<!-- trout-data -->', {'label': '</script><img>'})
        self.assertEqual(result.count('</script>'), 1)
        self.assertNotIn('<img', result)
