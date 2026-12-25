import { fields } from './model.mjs';

// Editorial choices pin particular visits, never readings. Depths in metres.
export const dives = [
  { id:'chocolate', code:'CHO_SD', days:['2022-08-18','2024-08-16'], metric:'temperature', depth:11 },
  { id:'sandy', code:'SAN-GA_SD', days:['2023-08-14','2024-08-20'], metric:'oxygen', depth:5 },
  { id:'mccabe', code:'MCC_SD', days:['2022-08-18','2023-08-08'], metric:'temperature', depth:4.5 },
  { id:'chain', code:'FIRCH_SD', days:['2022-08-26','2023-08-21'], metric:'oxygen', depth:11.5 }
];

export function pairedSamples(station, days, metric) {
  if (!station || !Object.hasOwn(fields, metric) || days.length !== 2 || days[0] === days[1]) return [];
  const visits = days.map(day => {
    const readings = new Map();
    for (const row of station.values) {
      if (row[0] !== day || !Number.isFinite(row[1]) || row[1] < 0) continue;
      const value = row[fields[metric].index];
      if (!Number.isFinite(value)) continue;
      // A repeated measurement, even if numerically identical, is ambiguous.
      readings.set(row[1], readings.has(row[1]) ? null : value);
    }
    return readings;
  });
  return [...visits[0]].flatMap(([depth,a]) => {
    const b = visits[1].get(depth);
    if (a === null || !Number.isFinite(b)) return [];
    const gap = Math.round(Math.abs(b - a) * 1e8) / 1e8;
    return [{depth,a,b,gap}];
  }).sort((a,b) => a.depth - b.depth);
}

export function diveOptions(stations, presets = dives) {
  return presets.flatMap(spec => {
    const station = stations.find(s => s.code === spec.code);
    const rows = pairedSamples(station,spec.days,spec.metric);
    if (rows.length < 2 || rows[0].depth !== 0 || !rows.some(r => r.depth === spec.depth)) return [];
    return [{...spec, name:station.name, rows}];
  });
}

export function startingRow(dive, metres) {
  const selected = dive.rows.findIndex(r => String(r.depth) === metres);
  return selected < 0 ? dive.rows.findIndex(r => r.depth === dive.depth) : selected;
}

export function linksFor(dive, depth) {
  const [first,second] = dive.days;
  const query = new URLSearchParams({station:dive.code,first,second,metric:dive.metric,depth});
  // ArcGIS stores the depths below water as negative numbers. The clause
  // uses the two curated dates and the numeric depth, never raw URL input.
  const depths = depth === 0 ? 'DEPTH=0' : 'DEPTH IN (0,-'+depth+')';
  const source = new URL('https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/LakeWatchers_OD_View/FeatureServer/43/query');
  source.search = new URLSearchParams({
    where: "SAMPTYPE='D' AND MONLOCID='" + dive.code + "' AND MON_DATE IN (DATE '" +
      first + "',DATE '" + second + "') AND " + depths,
    outFields: 'OBJECTID,MONLOCID,MON_DATE,DEPTH,DO,TEMP,INSTRUMT',
    returnGeometry: 'false', f:'html'
  });
  return {
    source:source.href,
    share: '?' + new URLSearchParams({dive:dive.id,metres:depth}) + '#dive',
    full: '?' + query + '#work',
    editions: '?' + query + '#datastream'
  };
}
