// The complete linked directory already contains the search data, even offline.
const query = document.getElementById('lake-query');
const province = document.getElementById('lake-province');
const status = document.getElementById('lake-status');
const results = document.getElementById('lake-results');
const normalize = value => value.toLocaleLowerCase('en-CA').replace(/\s+/gu, '');
const records = [...document.querySelectorAll('#directory a[data-id]')].map(link => ({
  link,
  province: link.closest('[data-province]').dataset.province,
  text: normalize(link.textContent + ' · ' + link.dataset.id),
}));

function render() {
  const term = normalize(query.value);
  const hits = records.filter(r => r.province === province.value && r.text.includes(term));
  status.textContent = hits.length
    ? `${hits.length} matching ${hits.length === 1 ? 'waterbody' : 'waterbodies'}.${hits.length > 40 ? ' Showing the first 40. Type more to narrow the list.' : ''}`
    : 'No matches. Try a shorter name or switch province.';
  results.replaceChildren();
  for (const {link} of hits.slice(0, 40)) {
    const item = document.createElement('li');
    const count = Number(link.dataset.events);
    item.append(link.cloneNode(true), ` · ${count} recorded ${count === 1 ? 'event' : 'events'}`);
    results.append(item);
  }
}

query.addEventListener('input', render);
province.addEventListener('change', render);
document.getElementById('lake-search').hidden = false;
render();
