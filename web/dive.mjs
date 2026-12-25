import { by, el, choices } from './common.mjs';
import { fields, format } from './model.mjs';
import { diveOptions, startingRow, linksFor } from './dive-model.mjs';

const shortDay = day => new Intl.DateTimeFormat('en-CA', {
  month:'short', day:'numeric', year:'numeric', timeZone:'UTC'
}).format(new Date(day+'T00:00:00Z'));

function label(value, metric) {
  return format(value) + (metric === 'temperature' ? '°C' : ' mg/L');
}

function relative(reading, surface, metric) {
  if (reading === surface) return 'Same as surface';
  return label(Math.abs(reading - surface),metric) + (reading > surface ? ' above' : ' below') + ' surface reading';
}

function description(row, metric) {
  const where = row.depth === 0 ? 'At the surface' : format(row.depth) + ' m down';
  if (row.a === row.b) return where + ', the readings matched. Try another depth.';
  const direction = metric === 'temperature'
    ? (row.a < row.b ? 'warmer' : 'colder')
    : (row.a < row.b ? 'higher' : 'lower');
  const subject = metric === 'temperature' ? 'the water was' : 'dissolved oxygen was';
  return where + ', ' + subject + ' ' + label(row.gap,metric) + ' ' + direction + ' on the second visit.';
}

// Opposed bars share a zero at the inner edge of each column.
// The adjacent numbers preserve the reading even for very short bars.
function strip(value, top) {
  const track = el('span');
  track.className = 'dive-track';
  const fill = el('span');
  fill.style.width = (100 * value / top) + '%';
  track.append(fill);
  return track;
}

function drawRows(dive, pick) {
  const plot = by('dive-plot');
  const scale = Math.max(1,Math.ceil(Math.max(...dive.rows.flatMap(r => [r.a,r.b]))));
  const bands = dive.rows.map(({depth,a,b},i) => {
    const band = el('div');
    band.className = 'dive-row';
    band.append(el('span',format(a)), strip(a,scale), el('b',format(depth)+' m'),
      strip(b,scale), el('span',format(b)));
    band.addEventListener('click',() => pick(i));
    return band;
  });
  plot.classList.toggle('many', bands.length > 16);
  plot.replaceChildren(...bands);
  by('dive-legend').textContent = fields[dive.metric].name + ' · Each bar runs from zero towards ' +
    label(scale,dive.metric) + '. Tap a row or move the slider.';
  return bands;
}

export function startDive(data) {
  const params = new URLSearchParams(location.search);
  const pinned = params.get('dive');
  const options = diveOptions(data.stations);
  if (!options.length) return;
  // Leave direct links to a station, the full chart or the DataStream
  // comparison uncluttered and keep the field selections in those URLs.
  if (!pinned && (['station','first','second','metric','depth'].some(k => params.has(k)) ||
                  ['#work','#datastream'].includes(location.hash))) {
    by('dive-nav').href = './#dive';
    by('dive-nav').textContent = 'Try guided comparisons';
    return;
  }
  const initial = options.find(d => d.id === pinned);
  if (pinned && !initial) {
    const message = el('p','That guided comparison is unavailable in this snapshot. ');
    const link = el('a','Open the available lake comparisons');
    link.href = './#dive';
    message.append(link);
    by('dive').before(message);
    return;
  }
  const select = by('dive-site'), slider = by('dive-depth');
  const optionLabel = d => d.name + ' · ' + (d.metric==='oxygen'?'Oxygen':'Temperature');
  choices('dive-site',options.map(d => [d.id,optionLabel(d)]),initial?.id || options[0].id);
  function show(dive,requested) {
    const {days,metric,rows} = dive;
    const top = rows[0];
    const max = rows.reduce((best,row,i) => row.gap > rows[best].gap ? i : best,0);
    const surface = top.gap === 0
      ? 'Both visits recorded ' + label(top.a,metric) + ' at the surface.'
      : 'Surface readings were ' + label(top.a,metric) + ' and ' + label(top.b,metric) +
        ', just ' + label(top.gap,metric) + ' apart.';
    by('dive-surface').textContent = surface;
    by('dive-first').textContent = shortDay(days[0]);
    by('dive-second').textContent = shortDay(days[1]);
    by('dive-credit').textContent = dive.name + ' · ' + dive.code + ' · ' + days.join(' and ') +
      '. The comparison uses the Halifax Regional Municipality LakeWatchers records retrieved on ' +
      data.retrieved + '. These visits were chosen to show how similar surface readings can hide differences below.';
    slider.max = rows.length - 1;
    const bands = drawRows(dive,selectRow);
    function selectRow(i) {
      const row = rows[i];
      const depth = format(row.depth) + ' m';
      slider.value = i;
      slider.setAttribute('aria-valuetext',depth + ' below the surface');
      by('dive-value').value = depth;
      by('dive-a').textContent = label(row.a,metric);
      by('dive-b').textContent = label(row.b,metric);
      by('dive-a-change').textContent = relative(row.a,top.a,metric);
      by('dive-b-change').textContent = relative(row.b,top.b,metric);
      const spoken = el('span',' ' + days[0] + ', ' + label(row.a,metric) + '. ' +
        days[1] + ', ' + label(row.b,metric) + '.');
      spoken.className = 'dive-spoken';
      by('dive-result').replaceChildren(description(row,metric),spoken);
      bands.forEach((node,j) => node.classList.toggle('chosen',i===j));
      const links = linksFor(dive,row.depth);
      by('dive-full').href = links.full;
      by('dive-source').href = links.source;
      by('dive-source').textContent = row.depth === 0 ? 'Open the municipal surface readings' :
        'Open the municipal readings at the surface and ' + depth;
      by('dive-check').href = links.editions;
      by('dive-check').hidden = !['CHO_SD','BAN_SD'].includes(dive.code);
      by('dive-share').href = links.share;
    }
    by('dive-top').onclick = () => selectRow(0);
    by('dive-gap').onclick = () => selectRow(max);
    slider.oninput = () => selectRow(Number(slider.value));
    selectRow(startingRow(dive,requested));
  }
  select.onchange = () => show(options[select.selectedIndex]);
  show(options[select.selectedIndex],params.get('metres'));
  by('dive').hidden = false;
  by('dive-notes').hidden = false;
  if (location.hash === '#dive') by('dive').scrollIntoView();
}
