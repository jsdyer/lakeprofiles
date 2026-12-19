"""Compare a bounded set of HRM LakeWatchers depth profiles on DataStream."""
from datetime import date
import math
import json
import re
import time
from urllib.parse import quote, urlencode, urlsplit

HOST = 'api.datastream.org'
KEY = 'DATASTREAM_API_KEY'
DOI = '10.25976/85pw-zj92'


def rows(get, endpoint, fields, where):
    path = '/v1/odata/v4/' + endpoint
    url = 'https://' + HOST + path + '?' + urlencode(
        {'$filter': "DOI eq '" + DOI + "'" + where, '$select': fields, '$top': 1000}, quote_via=quote)
    seen = set()
    while url:
        if len(seen) >= 18 or url in seen or urlsplit(url).path != path:
            raise ValueError
        seen.add(url)
        time.sleep(0.6)
        response = get(url)
        print(endpoint, 'rows received:', len(response['value']))
        for row in response['value']:
            if row['DOI'] != DOI:
                raise ValueError
            yield row
        url = response.get('@odata.nextLink')


def normalize(data, sites):
    values = []
    seen = set()
    for r in data:
        if r['Id'] in seen or r['LocationId'] not in sites:
            raise ValueError
        seen.add(r['Id'])
        day = date.fromisoformat(r['ActivityStartDate']).isoformat()
        depth, value = r['ActivityDepthHeightMeasure'], r['ResultValue']
        if value is None or depth is None or r.get('ResultDetectionCondition'):
            continue
        unit = r['ResultUnit']
        if r['ActivityDepthHeightUnit'] != 'm' or unit not in ('deg C','°C','degC','mg/L'):
            continue
        depth = abs(float(depth))
        value = float(value)
        if not math.isfinite(depth) or not math.isfinite(value) or depth > 200 or not -10 < value < 60:
            raise ValueError
        values.append([sites[r['LocationId']], day, depth,
                       'oxygen' if unit == 'mg/L' else 'temperature', value])
    if not values:
        raise ValueError
    return sorted(values)


def collect(get, root):
    metadata, = rows(get, 'Metadata', 'DOI,DatasetName,Citation,Licence,Version', '')
    print('Retrieved HRM metadata')
    if metadata['DatasetName'] != 'HRM LakeWatchers' or not metadata['Citation'] or not metadata['Licence']:
        raise ValueError
    codes = json.loads((root/'lake-sample.json').read_text())['stations']
    locations = list(rows(get, 'Locations', 'DOI,Id,ID,Name', ''))
    print('Locations:', len(locations))
    sites = {r['Id']:r['ID'] for r in locations if r['ID'] in codes}
    print('Matched sites:', len(sites))
    if len(sites) != len(codes) or set(sites.values()) != set(codes):
        raise ValueError
    if not all(str(i).isdigit() for i in sites):
        raise ValueError
    query = (" and LocationId in (" + ','.join(map(str,sites)) +
             ") and CharacteristicName in ('Temperature, water','Dissolved oxygen (DO)')")
    readings = list(rows(get, 'Observations',
        'DOI,Id,LocationId,ActivityStartDate,ActivityDepthHeightMeasure,ActivityDepthHeightUnit,CharacteristicName,ResultUnit,ResultValue,ResultDetectionCondition',
        query))
    print('Observations:', len(readings))
    print('Rows in metres:', sum(r.get('ActivityDepthHeightUnit') == 'm' for r in readings))
    print('Readings in mg/L:', sum(r.get('ResultUnit') == 'mg/L' for r in readings))
    records = normalize(readings, sites)
    if {row[0] for row in records} != set(codes):
        raise ValueError
    return dict(metadata=metadata, count=len(records), records=records)
