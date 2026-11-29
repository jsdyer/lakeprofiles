#!/usr/bin/env python3
"""Download Ontario and Manitoba public fish-stocking records."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.parse import urlencode
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'ON': {'url': 'https://services1.arcgis.com/TJH5KDher0W13Kgo/arcgis/rest/services/FishStockingDataForRecreationalPurposes/FeatureServer/0', 'oid': 'ObjectId'},
    'MB': {'url': 'https://services.arcgis.com/mMUesHYPkXjaFGfS/arcgis/rest/services/Manitoba_Waterbody_Stocking_Records/FeatureServer/0', 'oid': 'OBJECTID'},
}


def query(url, **params):
    parameters = {'where': '1=1', 'f': 'json', **params}
    request = urllib.request.Request(url + '/query?' + urlencode(parameters), headers={'User-Agent': 'CoolCode.ca Lake Profiles'})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.load(response)
    if 'error' in payload:
        raise ValueError(str(payload['error']))
    return payload


def download(province, config):
    count = query(config['url'], returnCountOnly='true')['count']
    def get_page(offset):
        return query(config['url'], outFields='*', returnGeometry='false', resultOffset=offset, resultRecordCount=1000, orderByFields=config['oid'])['features']
    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = list(pool.map(get_page, range(0, count, 1000)))
    rows = [feature['attributes'] for page in pages for feature in page]
    if len(rows) != count or len({row[config['oid']] for row in rows}) != count or count < 5000:
        raise ValueError(f'{province} source changed or returned incomplete pages')
    return rows


def refresh():
    raw = {province: download(province, config) for province, config in SOURCES.items()}
    groups = {}
    for province, rows in raw.items():
        for row in rows:
            if province == 'ON':
                number = str(row.get('Waterbody_Location_Identifier') or '')
                name = row.get('Official_Waterbody_Name') or row.get('Unoffcial_Waterbody_Name') or row.get('Official_French_Waterbody_Name') or 'Unnamed waterbody'
                region = row.get('Geographic_Township') or row.get('MNRF_District') or ''
                event = {'year': row.get('Stocking_Year'), 'species': row.get('Species') or '', 'stage': row.get('Developmental_Stage') or '', 'number': row.get('Number_of_Fish_Stocked')}
            else:
                number = str(row.get('WATERBODY_ID') or '')
                name = row.get('WATERBODY_NAME') or 'Unnamed waterbody'
                region = row.get('FISHING_DIVISION') or ''
                event = {'year': row.get('YEAR'), 'species': row.get('SPECIES') or '', 'stage': row.get('SIZE') or '', 'number': row.get('QUANTITY')}
            if not number:
                continue
            key = (province, number)
            slug = hashlib.sha256((province + ':' + number).encode()).hexdigest()[:16]
            lake = groups.setdefault(key, {'province': province, 'id': number, 'slug': slug, 'name': name, 'region': region, 'events': []})
            lake['events'].append(event)
    for lake in groups.values():
        lake['events'].sort(key=lambda event: (event['year'] or 0, event['species']), reverse=True)
    target = ROOT / 'web/data/stocking.json'
    payload = {'retrieved': datetime.now(timezone.utc).date().isoformat(), 'sources': {key: value['url'] for key, value in SOURCES.items()}, 'lakes': sorted(groups.values(), key=lambda lake: (lake['province'], lake['name'], lake['id']))}
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=target.parent, delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=False, separators=(',', ':'))
        temporary = Path(handle.name)
    temporary.replace(target)
    print(f'Saved {len(groups):,} Ontario and Manitoba waterbody histories')


if __name__ == '__main__':
    refresh()
