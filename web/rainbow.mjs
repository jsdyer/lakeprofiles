import { compare, gameLink, parseGame, species } from './rainbow-model.mjs';

const by = suffix => document.getElementById('rainbow' + (suffix ? '-' + suffix : ''));
const payload = document.getElementById('trout-data');
const number = x => x.toLocaleString('en-CA');
const pageTitle = document.title;
const question = by('title').textContent;
const element = (type, text) => {
  const node = document.createElement(type);
  if (text !== undefined) node.textContent = text;
  return node;
};

function listEvents(selected) {
  const groups = selected.map(lake => {
    const group = element('div');
    const link = element('a', lake.region + (lake.unofficial ? ' (unofficial name)' : '') + ' ↗');
    link.href = './stocking/' + lake.slug + '/';
    group.append(link);
    for (const [year, fish, count] of lake.events) {
      const row = element('div');
      row.append(element('span', year + ' · ' + species[fish]), element('b', number(count)));
      group.append(row);
    }
    return group;
  });
  by('list').replaceChildren(...groups);
}

function chartRows() {
  return species.map(name => {
    const row = element('div');
    const track = element('span');
    track.append(element('i'));
    row.append(element('span', name), track, element('b'));
    return row;
  });
}

function start({ rounds, start, end, retrieved }) {
  const rows = chartRows();
  by('chart').append(...rows);
  by('period').textContent = `Ontario · ${start}–${end}`;
  by('date').textContent = 'Retrieved ' + retrieved;
  let round, selected;

  function setShare(hash) {
    by('share').href = hash;
    by('share').textContent = 'Copy round link';
    by('url').hidden = true;
  }
  by('share').onclick = async event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const url = by('share').href;
    try {
      await navigator.clipboard.writeText(url);
      if (by('share').href === url) by('share').textContent = 'Link copied!';
    } catch {
      if (by('share').href !== url) return;
      by('url').value = url;
      by('url').hidden = false;
      by('url').select();
    }
  };

  function updateTotals(choice) {
    const { totals, margin, winner, records } = compare(selected);
    const maximum = Math.max(...compare(round.lakes).totals);
    const feedback = choice === undefined ? '' : choice === winner ? 'Correct! ' : 'Surprise! ';
    by('result').textContent = feedback + (margin
      ? `${species[winner]} by ${number(margin)}` : 'It’s a tie!');
    rows.forEach((row, i) => {
      row.querySelector('b').textContent = number(totals[i]);
      row.querySelector('i').style.width = 100 * totals[i] / maximum + '%';
    });
    [...by('lakes').children].forEach((button, i) => {
      const included = selected.includes(round.lakes[i]);
      button.setAttribute('aria-pressed', String(included));
      button.setAttribute('aria-disabled', String(included && selected.length === 1));
    });
    const unofficial = round.lakes.find(l => l.unofficial);
    const tip = unofficial
      ? `${selected.includes(unofficial) ? 'Remove' : 'Add'} ${unofficial.region} to ${selected.includes(unofficial) ? 'exclude' : 'include'} the unofficial name.`
      : 'Tap a region to change which lakes count.';
    by('tip').textContent = tip;
    by('count').textContent = `See ${records} stocking ${records === 1 ? 'record' : 'records'} · ${selected.length} ${selected.length === 1 ? 'lake' : 'lakes'}`;
    listEvents(selected);
    setShare(gameLink(round, selected));
    history.replaceState(null, '', by('share').href);
  }

  function reveal(choice, focus = true) {
    by('picks').hidden = by('skip').hidden = true;
    by('answer').hidden = by('again').hidden = by('records').hidden = false;
    by('title').textContent = round.name + ' · Yearlings stocked';
    by('scope').hidden = true;
    by('lakes').replaceChildren(...round.lakes.map(lake => {
      const button = element('button', lake.region);
      button.type = 'button';
      button.onclick = () => {
        if (button.getAttribute('aria-disabled') === 'true') return;
        selected = round.lakes.filter(l => l === lake ? !selected.includes(l) : selected.includes(l));
        updateTotals();
      };
      return button;
    }));
    updateTotals(choice);
    if (focus) by('result').focus({ preventScroll: true });
  }

  function openRound() {
    const state = parseGame(location.hash, rounds);
    by().hidden = !state;
    if (!state) {
      document.title = pageTitle;
      return;
    }
    document.title = state.round.name + ' trout challenge · Lake Profiles · CoolCode';
    round = state.round;
    selected = state.answer ? state.selected : round.lakes;
    const index = rounds.indexOf(round);
    by('round').textContent = `${index + 1} / ${rounds.length}`;
    by('next').href = gameLink(rounds[(index + 1) % rounds.length]);
    by('again').href = gameLink(round);
    setShare(gameLink(round));
    by('answer').hidden = by('again').hidden = by('records').hidden = true;
    by('records').open = false;
    by('picks').hidden = by('skip').hidden = by('scope').hidden = false;
    by('title').textContent = question;
    const extra = round.lakes.some(l => l.unofficial) ? ', including one unofficial name' : '';
    by('scope').replaceChildren('Compare yearlings across ', element('strong', `${round.lakes.length} lakes called ${round.name}`), extra + '.');
    if (state.answer) reveal(undefined, false);
    window.scrollTo(0, 0);
    by('title').focus({ preventScroll: true });
  }

  [...by('picks').children].forEach((button, i) => button.onclick = () => reveal(i));
  by('skip').onclick = () => reveal();
  window.addEventListener('hashchange', openRound);
  openRound();
}

if (payload) start(JSON.parse(payload.textContent));
