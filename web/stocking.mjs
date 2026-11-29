export function matchesLake(lake, query, province) {
  const text = [lake.name, lake.region, lake.id].join(' ').toLocaleLowerCase('en-CA');
  return (!province || lake.province === province) && text.includes(query.trim().toLocaleLowerCase('en-CA'));
}

async function initialise() {
  const query = document.getElementById('lake-query');
  const province = document.getElementById('lake-province');
  const status = document.getElementById('lake-status');
  const results = document.getElementById('lake-results');
  if (!query || !province || !status || !results) return;
  try {
    const response = await fetch(new URL('./data/stocking.json', import.meta.url));
    if (!response.ok) throw new Error('Data unavailable');
    const data = await response.json();
    function render() {
      const hits = data.lakes.filter(lake => matchesLake(lake, query.value, province.value));
      status.textContent = `${hits.length} matching waterbodies. Showing up to 40.`;
      results.replaceChildren();
      for (const lake of hits.slice(0, 40)) {
        const item = document.createElement('li');
        const link = document.createElement('a'); link.href = `./${lake.slug}/`; link.textContent = lake.name;
        const info = document.createElement('span'); info.textContent = ` — ${lake.region}, ${lake.province} · ${lake.events.length} recorded events`;
        item.append(link, info); results.append(item);
      }
    }
    query.addEventListener('input', render); province.addEventListener('change', render); render();
  } catch { status.textContent = 'The stocking data could not be loaded. Reload to try again.'; }
}
if (typeof document !== 'undefined') initialise();
