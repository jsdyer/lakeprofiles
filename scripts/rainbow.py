"""Prepare small, fixed-window trout comparisons from the national directory input."""
from datetime import date
import json
import re

SPECIES = ('Brook Trout', 'Rainbow Trout')
SUFFIX = ' (Unofficial Name)'


def prepare(config, data):
    start, end = config['from'], config['to']
    names = config['rounds']
    if (start > end or names.get('ontario') != 'Rainbow Lake'
            or len(names) != len(set(names.values()))):
        raise ValueError('Check the stocking window and Rainbow Lake round')
    rounds = []
    for key, name in names.items():
        if not re.fullmatch('[a-z0-9-]+', key):
            raise ValueError('Use a stable link key for ' + name)
        lakes = []
        for row in data['lakes']:
            if row['province'] != 'ON' or row['name'].removesuffix(SUFFIX) != name:
                continue
            events = []
            for event in row['events']:
                if (event['stage'] != 'Yearlings' or event['species'] not in SPECIES
                        or not start <= (event['year'] or 0) <= end):
                    continue
                count = event['number']
                if type(count) is not int or count < 0:
                    raise ValueError('Check yearling numbers for ' + row['id'])
                events.append([event['year'], SPECIES.index(event['species']), count])
            if not events:
                continue
            label = row['region'].strip()
            if not label or not re.fullmatch('[a-f0-9]{16}', row['slug']):
                raise ValueError('Check stocking record ' + row['id'])
            lakes.append(dict(region=label.title() if label.isupper() else label,
                              unofficial=row['name'].endswith(SUFFIX),
                              slug=row['slug'], events=sorted(events)))
        species = {fish for lake in lakes for _, fish, count in lake['events'] if count}
        if (len(lakes) < 2 or len(species) != len(SPECIES)
                or any(len({lake[k] for lake in lakes}) != len(lakes) for k in ('slug', 'region'))):
            raise ValueError('Review yearling coverage for ' + name)
        lakes.sort(key=lambda l: (l['unofficial'], l['region']))
        rounds.append(dict(key=key, name=name, lakes=lakes))
    return dict(start=start, end=end, retrieved=date.fromisoformat(data['retrieved']).isoformat(),
                rounds=rounds)


def embed(page, game):
    marker = '<!-- trout-data -->'
    if page.count(marker) != 1:
        raise ValueError('Missing trout comparison')
    payload = json.dumps(game, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return page.replace(marker, '<script type="application/json" id="trout-data">' + payload + '</script>')
