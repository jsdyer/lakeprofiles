import { by, el, row } from './common.mjs';
import { crossCheck } from './compare.mjs';
import { fields } from './model.mjs';

function renderTable(target, rows) {
  const reading = values => values.length ? values.join(' / ') : 'Unavailable';
  const body = by(target);
  const labels = Array.from(body.closest('table').querySelectorAll('th'), th => th.textContent);
  body.replaceChildren(...rows.map(item => {
    const cells = row([
      item.day, item.depth + ' m', fields[item.metric].name + ' (' + fields[item.metric].unit + ')',
      reading(item.municipal), reading(item.archived), item.label
    ]);
    Array.from(cells.children).forEach((td, index) => td.dataset.label = labels[index]);
    return cells;
  }));
}

export async function loadComparison(stations) {
  const response = await fetch('./api-sample.json');
  if (!response.ok) throw Error();
  const {metadata, records, count, checkedAt} = await response.json();
  if (metadata.DOI !== '10.25976/85pw-zj92' || !count || count !== records.length) throw Error();
  const scope = new Set(records.map(r => r[0]));
  const comparisons = new Map(stations.filter(s => scope.has(s.code))
    .map(s => [s.code, crossCheck(s, records)]));
  by('ds-citation').textContent = metadata.Citation;
  by('ds-status').textContent = 'DataStream checked ' + checkedAt.slice(0,10) + ' UTC.';
  fetch('./api-health.json').then(r => r.json()).then(([check]) => {
    if (check.status !== 'ok') by('ds-status').append(' Latest update failed. Showing the saved copy.');
  }).catch(() => by('ds-status').append(' Update status unavailable.'));
  by('ds-sites').replaceChildren(...stations.filter(s => scope.has(s.code)).map(s => {
    const link = el('a', s.name);
    link.href = '?station=' + encodeURIComponent(s.code) + '#datastream';
    return link;
  }));
  return function compare(station, first, second, depth, metric) {
    const report = comparisons.get(station.code);
    by('ds-result').hidden = !report;
    if (!report) {
      by('ds-summary').textContent = 'This station is outside the two-lake sample. Try a lake below.';
      return;
    }
    const {rows, matches, archivedCount, municipalCount} = report;
    by('ds-summary').textContent = station.name + ' · ' + matches + ' exact matches across all visits. ' +
      municipalCount + ' municipal measurements and ' + archivedCount + ' on DataStream.';
    const selected = [...new Set([first, second])].map(day =>
      rows.find(r => day === r.day && r.depth === depth && r.metric === metric)
        ?? {day, depth, metric, municipal:[], archived:[], label:'No reading'});
    renderTable('ds-selected', selected);
    const differences = rows.filter(r => r.label !== 'Match');
    by('ds-differences').hidden = !differences.length;
    by('ds-change-count').textContent = 'Inspect ' + differences.length + ' unmatched or changed groups';
    renderTable('ds-changes', differences);
  };
}
