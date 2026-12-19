import { fields } from './model.mjs';

// Both publications describe the same sampling program. Match repeats one to one.
export function crossCheck(station, records) {
  const samples = new Map();
  function group(day, depth, metric) {
    const id = day + '/' + depth + '/' + metric;
    if (!samples.has(id)) samples.set(id, {day, depth, metric, municipal: [], archived: []});
    return samples.get(id);
  }
  for (const [code, day, depth, metric, value] of records) {
    if (station.code === code) group(day, depth, metric).archived.push(value);
  }
  if (!samples.size) return null;
  for (const reading of station.values) {
    for (const [metric, {index}] of Object.entries(fields)) {
      if (Number.isFinite(reading[index])) group(reading[0], reading[1], metric).municipal.push(reading[index]);
    }
  }
  const rows = [...samples.values()].sort((a,b) =>
    a.day.localeCompare(b.day) || a.depth-b.depth || a.metric.localeCompare(b.metric));
  let matches = 0, municipalCount = 0, archivedCount = 0;
  for (const item of rows) {
    const {municipal, archived} = item;
    const available = archived.slice();
    municipalCount += municipal.length;
    archivedCount += archived.length;
    for (const value of municipal) {
      const i = available.indexOf(value);
      if (i >= 0) {
        available.splice(i, 1);
        matches++;
      }
    }
    item.label = !municipal.length ? 'DataStream only'
      : !archived.length ? 'Municipal only'
      : available.length || municipal.length !== archived.length ? 'Values or counts differ'
      : 'Match';
  }
  return {rows, matches, municipalCount, archivedCount};
}
