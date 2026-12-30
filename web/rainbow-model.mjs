export const species = ['Brook trout', 'Rainbow trout'];

export function compare(lakes) {
  const totals = [0, 0];
  let records = 0;
  for (const lake of lakes) {
    for (const [, fish, count] of lake.events) {
      totals[fish] += count;
      records++;
    }
  }
  const gap = totals[0] - totals[1];
  return { totals, records, margin: Math.abs(gap), winner: gap > 0 ? 0 : gap < 0 ? 1 : 2 };
}

export function gameLink(round, selected) {
  const base = '#rainbow=' + round.key;
  if (!selected) return base + '&view=play';
  const keep = round.lakes.filter(lake => selected.includes(lake));
  const filter = keep.length && keep.length < round.lakes.length
    ? '&lakes=' + keep.map(lake => lake.slug).join('.') : '';
  return base + '&view=answer' + filter;
}

export function parseGame(hash, rounds) {
  const params = new URLSearchParams(hash.slice(1));
  const round = rounds.find(r => r.key === params.get('rainbow'));
  if (!round) return null;
  const slugs = params.get('lakes')?.split('.') || [];
  const lakes = round.lakes.filter(lake => slugs.includes(lake.slug));
  const selected = lakes.length && lakes.length === slugs.length ? lakes : round.lakes;
  return { round, answer: params.get('view') === 'answer', selected };
}
