import { h, s, spark, lineChart, lens } from './charts.js';

const $ = id => document.getElementById(id);
const usd = (v, d = 0) => v == null ? 'n/a' : (v < 0 ? '−' : '') + '$' + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = v => (v > 0 ? '+' : '') + usd(v);
const pct = (v, d = 2) => v == null ? 'n/a' : (v = +v.toFixed(d), `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}%`);
const many = (n, one, more) => `${n} ${n === 1 ? one : more}`;
const num = v => v == null ? 'n/a' : v.toLocaleString('en-US');
const time = t => new Date(t * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const zone = t => new Date(t * 1000).toLocaleTimeString([], { timeZoneName: 'short' }).split(' ').pop();
const sameDay = (a, b) => new Date(a * 1000).toDateString() === new Date(b * 1000).toDateString();
const day = t => new Date(t * 1000).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });
const longDay = t => new Date(t * 1000).toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' });
const fromIso = d => Date.parse(d + 'T12:00:00Z') / 1000;
const move = (v, d = 2) => (v = +v.toFixed(d), h('span', { class: `move ${v > 0 ? 'up' : v < 0 ? 'down' : ''}` }, `${v > 0 ? '▲ ' : v < 0 ? '▼ ' : ''}${pct(v, d)}`));
// On GitHub Pages there is no server: the same answers are files, rewritten on a schedule by build_site.py.
const WEB = 'web' in document.documentElement.dataset;
const get = async (name, key) => {
  const r = await fetch(WEB ? `data/${name}${key ? `/${encodeURIComponent(key)}` : ''}.json` : `api/${name}${key ? `?key=${encodeURIComponent(key)}` : ''}`, { cache: 'no-cache' }); if (!r.ok) throw new Error(r.status); return r.json();
};
const COLORS = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)'];

// ---------- live ----------
let live, colors = {};
function tile(label, value, extra, chart) {
  return h('article', { class: 'glass tile' }, h('p', { class: 'label' }, label), h('p', { class: 'value' }, value), extra, chart);
}
function setTiles(box, tiles) {
  // Keep the same panels between updates so the glass does not flicker.
  if (box.children.length !== tiles.length) { box.replaceChildren(...tiles); tiles.forEach(lens); }
  else tiles.forEach((t, i) => box.children[i].replaceChildren(...t.childNodes));
}
function ago(sec) {
  if (sec < 90) return `${Math.max(1, Math.round(sec))} seconds ago`;
  if (sec < 5400) return `${Math.round(sec / 60)} minutes ago`;
  return sec < 172800 ? `${Math.round(sec / 3600)} hours ago` : `${Math.round(sec / 86400)} days ago`;
}
let clockSkew = 0;
function drawStatus() {
  const el = $('status');
  if (!live) return;
  const now = Date.now() / 1000 - clockSkew, q = live.quotes, x = live.session;
  if (!x) { el.replaceChildren(h('b', {}, 'Prices are unavailable.'), ' Yahoo Finance did not answer. Trying again.'); return; }
  const open = WEB ? now >= x.open && now < x.close && now - x.last < 3 * 3600 : live.open, late = WEB && open && now - q.at > 45 * 60;
  const state = open ? 'Market open' : 'Market closed';
  const last = `Last SPY trade ${sameDay(x.last, now) ? 'today' : day(x.last)} at ${time(x.last)} ${zone(x.last)}`;
  el.replaceChildren(h('b', {}, `${state}. `), `${last}. Prices ${WEB ? 'saved' : 'checked'} ${ago(now - q.at)}.`, late ? ' Updates are running late.' : '', q.error ? ' The latest check failed, so these prices are older.' : '');
}
function words(w) {
  const t = Object.entries(w);
  if (!t.length) return 'cash';
  if (t.length === 1) return `${Math.round(t[0][1] * 100)}% ${t[0][0]}`;
  return t.map(([k]) => k).join(', ');
}
function holdings(w) {
  const t = Object.entries(w).sort((a, b) => b[1] - a[1]), total = t.reduce((a, [, v]) => a + v, 0);
  if (!t.length) return h('p', { class: 'cash' }, 'All cash');
  const line = (name, v, chg) => h('tr', {}, h('td', {}, name), h('td', {}, `${(v * 100).toFixed(v * 100 % 1 > .05 ? 1 : 0)}%`), h('td', {}, chg));
  return h('table', { class: 'holds' }, h('tbody', {}, t.map(([k, v]) => line(h('span', { title: live.holdings[k]?.name }, k), v, live.holdings[k] ? move(live.holdings[k].change) : 'no price')),
    total < .995 && line('Cash', 1 - total, ''), total > 1.005 && line('Borrowed', total - 1, '')));
}
function nextWords(l) {
  if (!l.next) return 'No change signalled yet';
  return `${day(l.next.at)}, ${time(l.next.at)}: move to ${words(l.next.weights)}`;
}
function leader(l) {
  const c = colors[l.key];
  return h('article', { class: 'glass card leader' },
    h('div', { class: 'top' }, h('h3', {}, c && h('i', { class: 'key', vars: { '--c': c } }), l.name), l.today == null ? '' : move(l.today)),
    h('p', { class: 'sub' }, l.rule ?? ''),
    l.weights ? holdings(l.weights) : h('p', {}, l.lastHeld?.length ? `No live signal for this one. On ${l.to} the backtest held ${l.lastHeld.join(', ')}.` : `No live signal for this one. The backtest held nothing on ${l.to}.`),
    h('dl', {}, l.since && [h('dt', {}, 'Held since'), h('dd', {}, longDay(l.since))],
      l.weights && [h('dt', {}, 'Next'), h('dd', {}, nextWords(l))],
      h('dt', {}, 'Past test'), h('dd', {}, `${signed(l.profit)} on ${usd(l.capital)}, SPY ${signed(l.spy)}`),
      h('dt', {}, 'Edge score'), h('dd', {}, `${l.t.toFixed(1)} (${l.t >= 3 ? 'strong' : 'could be luck'})`)));
}
function drawLive() {
  drawStatus();
  setTiles($('tiles'), live.indexes.map(i => tile(i.label, i.symbol === '^TNX' ? `${i.price.toFixed(2)}%` : i.symbol === '^VIX' ? i.price.toFixed(2) : usd(i.price, 2),
    i.symbol === '^TNX' ? h('span', { class: 'move' }, `${i.price >= i.before ? '+' : '−'}${Math.abs(i.price - i.before).toFixed(2)} points`) : move(i.change), i.points.length > 1 ? spark(i.points, i.before) : null)));
  colors = Object.fromEntries(live.leaders.map(l => l.key).sort().slice(0, 4).map((k, i) => [k, COLORS[i]]));
  const lines = live.leaders.filter(l => l.line?.length > 1 && colors[l.key]).map(l => ({ name: l.name, color: colors[l.key], points: l.line, now: l.today }));
  if (live.spyLine?.length > 1) {
    lines.push({ name: 'Holding SPY', color: 'var(--ink)', points: live.spyLine, now: live.indexes.find(i => i.symbol === 'SPY').change });
    $('legend').replaceChildren(...lines.map(l => h('span', {}, h('i', { class: 'key', vars: { '--c': l.color } }), l.name, h('b', {}, pct(l.now)))));
    const { open, close } = live.session, hours = [];
    for (let t = Math.ceil(open / 3600) * 3600; t <= close; t += 3600) hours.push(t);
    lineChart($('today'), lines, { zero: 0, x0: open, x1: Math.max(close, lines[0].points.at(-1)[0]), xTicks: hours, label: 'Move since the last close for each leading strategy and SPY. Use the arrow keys to read values.',
      fmtX: (t, full) => full ? `${day(t)}, ${time(t)}` : new Date(t * 1000).toLocaleTimeString([], { hour: 'numeric' }), fmtY: v => pct(v, 1), fmtTip: v => pct(v) });
  } else { $('legend').replaceChildren(); $('today').replaceChildren(h('p', { class: 'empty' }, 'No prices for this session yet.')); }
  const n = live.leaders.length, best = Math.max(...live.leaders.map(l => l.t));
  $('livenote').textContent = !n ? 'No strategy beat holding SPY in the latest results.' :
    `${n === 1 ? 'This one' : `These ${n}`} made more than holding SPY in the past test. ${best < 3 ? 'None is proven: we tried ' + live.tested + ' rules and mixes, and the gains are small enough to be luck.' : 'That is past data and may not repeat.'}`;
  $('leaders').replaceChildren(...live.leaders.map(leader));
  const g = live.signals;
  $('source').textContent = (WEB ? 'This web copy is saved by GitHub about every 15 minutes in market hours and about once an hour otherwise. GitHub sometimes runs late, so check the time at the top. ' : '') +
    `Prices come from Yahoo Finance's free feed. US prices are often close to real time, but some can be 15 minutes late or more. ` +
    (g.asOf ? `Holdings use closing prices through ${longDay(fromIso(g.asOf))}, and are worked out again after each close. Percentages are what each rule bought at its last trade, so they ignore drift since then.` : 'Holdings are still being worked out. The first run takes about a minute.') +
    (g.asOf && g.asOf < g.expected ? ` A newer close (${g.expected}) is not in yet.` : '') + (g.error ? ` ${g.error}, so holdings may be out of date.` : '');
}
async function pollLive() {
  try { live = await get('live'); clockSkew = WEB ? 0 : Date.now() / 1000 - live.now; drawLive(); }
  catch (e) { console.error(e); $('status').replaceChildren(h('b', {}, 'Not updating.'), WEB ? ' The page could not load its data. Trying again.' : ' The dashboard program on this computer is not answering. Start it again to continue.'); }
  setTimeout(pollLive, WEB ? 120000 : !live || live.open || !live.signals.asOf ? 30000 : 120000);
}
async function pollNews() {
  try {
    const n = await get('news');
    if (n.data) {
      $('news').replaceChildren(...n.data.map(i => h('li', {}, h('a', { href: i.link, target: '_blank', rel: 'noopener noreferrer' }, i.title),
        h('small', {}, [i.from, sameDay(i.at, Date.now() / 1000) ? time(i.at) : `${day(i.at)}, ${time(i.at)}`, i.tickers.slice(0, 5).join(', ')].filter(Boolean).join(' · ')))));
      $('newsnote').textContent = `Top stories, plus the funds and stocks held below. Checked at ${time(n.at)}.`;
    } else $('newsnote').textContent = 'The news feeds did not answer. Trying again soon.';
  } catch { $('newsnote').textContent = 'Headlines are not updating.'; }
  setTimeout(pollNews, 300000);
}

// ---------- strategies ----------
let all;
const view = { period: 'now', outcome: 'all', kind: 'all', find: '', sort: 'profit', down: true };
const OUTCOME = { worked: ['Beat SPY', 'M4 12l5 5L20 6', 'up'], less: ['Made less than SPY', 'M5 12h14', ''], lost: ['Lost money', 'M6 6l12 12M18 6L6 18', 'down'] };
function badge(r) {
  const [text, d, cls] = OUTCOME[r.outcome];
  const words = r.outcome === 'less' && r.profit > r.spy ? 'Behind its own stocks' : text;
  return h('span', { class: `verdict ${cls}` }, s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d })), words);
}
const title = r => r.kind === 'mix' ? `${r.name} + news` : r.name;
const KIND = { price: 'Price rule', news: 'News rule', mix: 'With news' };
const COLS = [
  ['name', 'Strategy', r => h('div', {}, h('button', { class: 'link', type: 'button' }, title(r)), h('small', {}, r.kind === 'mix' ? `Only when ${r.newsRule}` : KIND[r.kind]))],
  ['outcome', 'Outcome', badge, 'l'],
  ['capital', 'Capital in', r => usd(r.capital)],
  ['profit', 'Profit', r => h('span', { class: 'profit' }, usd(r.profit))],
  ['gap', 'Versus holding SPY', gapCell],
  ['trades', 'Trades', r => num(r.trades)],
  ['win', 'Win rate', r => r.win == null ? 'n/a' : `${Math.round(r.win)}%`],
  ['drop', 'Worst drop', r => `${r.drop.toFixed(0).replace('-', '−')}%`],
  ['from', 'Tested from', r => r.from.slice(0, 4)],
];
let span = [0, 1];
function gapCell(r) {
  const [lo, hi] = span, z = -lo / (hi - lo) * 100, w = Math.abs(r.gap) / (hi - lo) * 100;
  const bar = h('i', { class: r.gap >= 0 ? 'p' : 'n' }); bar.style.width = `${w}%`; bar.style.left = `${r.gap >= 0 ? z : z - w}%`;
  return h('span', { class: 'gap' }, signed(r.gap), h('span', { class: 'track', vars: { '--z': `${z}%` } }, bar));
}
function seg(name, options, label) {
  return h('div', { class: 'seg glass dark-glass', role: 'group', 'aria-label': label }, options.map(([v, text]) =>
    h('button', { type: 'button', 'aria-pressed': String(view[name] === v), onclick: e => {
      view[name] = v;
      for (const b of e.target.parentNode.children) b.setAttribute('aria-pressed', String(b === e.target));
      drawTable();
    } }, text)));
}
function drawFilters() {
  $('filters').replaceChildren(
    seg('period', [['now', '2017 to now'], ['early', 'Before 2017']], 'Period'),
    seg('outcome', [['all', 'All outcomes'], ['worked', 'Beat SPY'], ['less', 'Made less'], ['lost', 'Lost money']], 'Outcome'),
    seg('kind', [['all', 'All types'], ['price', 'Price rules'], ['news', 'News rules'], ['mix', 'With news']], 'Type'),
    h('input', { class: 'glass dark-glass', type: 'search', placeholder: 'Find a strategy', 'aria-label': 'Find a strategy', value: view.find, oninput: e => { view.find = e.target.value; drawTable(); } }));
}
function drawTable() {
  const rows = (view.period === 'now' ? all.now : all.early).map(r => ({ ...r, gap: r.profit - r.spy }));
  span = [Math.min(0, ...rows.map(r => r.gap)), Math.max(0, ...rows.map(r => r.gap))];
  const find = view.find.trim().toLowerCase(), order = { worked: 2, less: 1, lost: 0 };
  const val = r => view.sort === 'outcome' ? order[r.outcome] : r[view.sort];
  const shown = rows.filter(r => (view.outcome === 'all' || r.outcome === view.outcome) && (view.kind === 'all' || r.kind === view.kind) &&
    (!find || `${r.name} ${r.newsRule ?? ''} ${r.rule ?? ''}`.toLowerCase().includes(find)));
  shown.sort((a, b) => {
    const x = val(a), y = val(b);
    if (x == null || y == null) return (x == null) - (y == null);
    return (typeof x === 'string' ? x.localeCompare(y) : x - y) * (view.down ? -1 : 1);
  });
  const head = COLS.map(([k, label, , cls]) => h('th', { class: cls, scope: 'col', 'aria-sort': view.sort === k ? (view.down ? 'descending' : 'ascending') : null },
    h('button', { type: 'button', 'data-sort': k, onclick: () => {
      view.down = view.sort === k ? !view.down : !['name', 'from'].includes(k); view.sort = k; drawTable();
      document.querySelector(`[data-sort=${k}]`).focus();
    } }, label + (view.sort === k ? (view.down ? ' ↓' : ' ↑') : ''))));
  const mixEmpty = view.period === 'early' && view.kind === 'mix';
  $('table').replaceChildren(shown.length ? h('table', { class: 'data' }, h('thead', {}, h('tr', {}, head)),
    h('tbody', {}, shown.map(r => h('tr', { 'data-key': r.key, onclick: () => openDetail(r) }, COLS.map(([, , cell, cls]) => h('td', { class: cls }, cell(r)))))))
    : h('p', { class: 'empty' }, mixEmpty ? 'Results before 2017 for news mixes are inside each mix. Choose "2017 to now" and open one.' : 'Nothing matches these filters.'));
}
function drawStrategies() {
  const now = all.now, solo = now.filter(r => r.kind !== 'mix'), mixes = now.filter(r => r.kind === 'mix'), is = (l, o) => l.filter(r => r.outcome === o).length;
  const first = solo.reduce((a, b) => a.from <= b.from ? a : b);
  $('range').textContent = `Tested on ${longDay(fromIso(first.from))} to ${longDay(fromIso(first.to))}`;
  const split = o => h('p', { class: 'sub' }, `${many(is(solo, o), 'strategy', 'strategies')}, ${many(is(mixes, o), 'news mix', 'news mixes')}`);
  setTiles($('counts'), [
    tile('Tried', num(now.length), h('p', { class: 'sub' }, `${solo.length} strategies, ${mixes.length} news mixes`)),
    tile('Beat holding SPY', num(is(now, 'worked')), split('worked')),
    tile('Made money, but less', num(is(now, 'less')), split('less')),
    tile('Lost money', num(is(now, 'lost')), split('lost')),
    tile('Just holding SPY', signed(first.spy), h('p', { class: 'sub' }, `Profit on ${usd(first.capital)}, one trade`)),
  ]);
  const t = Math.max(...solo.map(r => r.t)), helped = mixes.filter(r => r.profit > r.noNews).length;
  const picks = mixes.filter(r => r.chosen).map(r => r.periods.find(p => p.label === '2022 onwards')).filter(Boolean), kept = picks.filter(p => p.profit > p.noNews).length;
  $('proof').textContent = (t < 3 ? `Beating SPY here is not proof. The best edge score is ${t.toFixed(1)}, and with ${now.length} things tried it should be near 3 before you rule out luck. `
    : `The best edge score is ${t.toFixed(1)}. Near 3 is the bar when this many things are tried, but past results may not repeat. `) +
    (mixes.length ? `Adding news raised profit in ${helped} of ${mixes.length} mixes. Of the ${picks.length} mixes picked on 2017 to 2021, ${kept} still beat ${picks.length === 1 ? 'its' : 'their'} no-news version from 2022.` : '');
  drawFilters(); drawTable();
  $('broadcard').hidden = !all.broad.length;
  if (all.broad.length) $('broad').replaceChildren(h('table', { class: 'data' },
    h('thead', {}, h('tr', {}, ['Portfolio', '2000 to 2016', '2017 onwards', 'Dot-com crash', '2008 crash'].map(x => h('th', { scope: 'col' }, x)))),
    h('tbody', {}, all.broad.map(b => h('tr', {}, h('td', {}, b.portfolio), h('td', {}, usd(b.profit_2000)), h('td', {}, usd(b.profit_2017)), h('td', {}, pct(b['Dot-com crash'], 0)), h('td', {}, pct(b['2008 crash'], 0)))))));
}
async function openDetail(r) {
  const box = $('detail'), early = view.period === 'early', fact = (k, v) => h('div', {}, h('dt', {}, k), h('dd', {}, v)), key = r.key;
  const link = /^https?:/.test(r.source ?? '');
  const chart = h('div', { class: 'chart' }), more = h('div', {}, h('p', { class: 'sub' }, 'Loading trades'));
  box.replaceChildren(
    h('div', { class: 'top' }, h('div', {}, h('h2', { id: 'dname' }, title(r)), h('p', { class: 'sub' }, r.kind === 'mix' ? `Only when ${r.newsRule}` : KIND[r.kind])),
      h('button', { class: 'close', type: 'button', onclick: () => box.close() }, 'Close')),
    r.rule ? h('p', {}, r.rule, ' ', h('span', { class: 'sub' }, `Trades: ${r.universe}. Source: `, link ? h('a', { href: r.source, target: '_blank', rel: 'noopener noreferrer' }, new URL(r.source).hostname.replace('www.', '')) : r.source, '.')) : '',
    h('p', {}, badge(r)),
    h('dl', { class: 'facts' }, fact('Capital in', usd(r.capital)), fact('Profit', usd(r.profit)), fact('Final value', usd(r.final)), fact('Holding SPY', usd(r.spy)),
      r.noNews != null && fact('Same without news', usd(r.noNews)), r.sameStocks != null && fact('Holding its stocks', usd(r.sameStocks)), fact('Trades', num(r.trades)),
      fact('Win rate', r.win == null ? 'n/a' : `${Math.round(r.win)}%`), r.yearly != null && fact('Per year', pct(r.yearly, 1)), fact('Worst drop', pct(r.drop, 0)),
      fact(r.kind === 'mix' ? 'Gain from news, t-stat' : 'Edge score, t-stat', r.t.toFixed(1))),
    h('p', { class: 'sub' }, `${longDay(fromIso(r.from))} to ${longDay(fromIso(r.to))}, after trading costs. A t-stat under about 3 could be luck, given how many we tried.`), chart, more);
  if (r.periods) chart.replaceWith(h('div', {}, h('h3', {}, 'Did it hold up in each period?'), h('table', { class: 'data' },
    h('thead', {}, h('tr', {}, ['Period', 'Profit with news', 'Without news', 'Holding SPY'].map(x => h('th', {}, x)))),
    h('tbody', {}, r.periods.map(p => h('tr', {}, h('td', {}, p.label), h('td', { class: 'profit' }, usd(p.profit)), h('td', {}, usd(p.noNews)), h('td', {}, usd(p.spy))))))));
  box.dataset.key = key; if (!box.open) box.showModal(); box.scrollTop = 0;
  if (early) { more.replaceChildren(h('p', { class: 'sub' }, 'The backtester saves trade lists and daily values only for 2017 to now.')); return; }
  try {
    const d = await get('strategy', key);
    if (box.dataset.key !== key || !box.open) return;
    if (!r.periods && d.curve.length) {
      const pts = d.curve.map(([x, v, spy]) => [fromIso(x), v, spy]), years = [];
      for (let y = +r.from.slice(0, 4) + 1; y <= +r.to.slice(0, 4); y++) years.push(Date.UTC(y, 0, 1) / 1000);
      const both = [{ name: r.name, color: 'var(--s1)', points: pts.map(p => [p[0], p[1]]) }];
      if (pts.some(p => p[2] != null)) both.push({ name: 'Holding SPY', color: 'var(--ink)', points: pts.map(p => [p[0], p[2]]) });
      const plot = h('div', { class: 'chart' });
      chart.replaceChildren(h('h3', {}, `Value of ${usd(r.capital)}`), h('div', { class: 'legend' }, both.map(b => h('span', {}, h('i', { class: 'key', vars: { '--c': b.color } }), b.name))), plot);
      lineChart(plot, both, { height: 240, xTicks: years, label: 'Account value over time against holding SPY. Use the arrow keys to read values.',
        fmtX: (t, full) => full ? longDay(t) : new Date(t * 1000).getUTCFullYear(), fmtY: v => `$${Math.round(v / 100) / 10}K`, fmtTip: v => usd(v) });
    }
    const p = d.position, t = d.trades;
    more.replaceChildren(
      h('p', {}, h('b', {}, 'Holding now: '), p ? `${words(p.weights)}, since ${longDay(p.since)}.` : r.kind === 'mix' ? 'not worked out live for news mixes.' : d.lastHeld.length ? `not worked out live. On ${r.to} the backtest held ${d.lastHeld.join(', ')}.` : `not worked out live. The backtest held nothing on ${r.to}.`),
      h('h3', { style: 'margin:18px 0 4px' }, t.total > t.rows.length ? `Newest ${t.rows.length} of ${num(t.total)} trades` : `${num(t.total)} ${t.total === 1 ? 'trade' : 'trades'}`),
      h('div', { class: 'scroll' }, h('table', { class: 'data' }, h('thead', {}, h('tr', {}, ['Ticker', 'Bought', 'Sold', 'Capital in', 'Profit', 'Return'].map(x => h('th', { scope: 'col' }, x)))),
        h('tbody', {}, t.rows.map(x => h('tr', {}, h('td', {}, x.ticker), h('td', {}, x.entry_date), h('td', {}, x.status === 'closed' ? x.exit_date : 'still open'), h('td', {}, usd(x.capital_in)),
          h('td', { class: 'profit' }, usd(x.profit)), h('td', {}, pct(x.return_pct, 1))))))));
  } catch (e) { console.error(e); more.replaceChildren(h('p', {}, 'Could not load the trades. Close this and try again.')); }
}
async function pollStrategies() {
  try { const d = await get('strategies'); if (d.version !== all?.version) { all = d; drawStrategies(); } }
  catch (e) { console.error(e); if (!all) $('range').textContent = 'Could not read the results files. Trying again.'; }
  setTimeout(pollStrategies, 60000);
}

// ---------- pages ----------
function page() {
  const name = location.hash === '#strategies' ? 'strategies' : 'live';
  for (const id of ['live', 'strategies']) $(id).hidden = id !== name;
  for (const a of document.querySelectorAll('.side a')) a.getAttribute('href') === `#${name}` ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  document.title = `${name === 'live' ? 'Live' : 'Strategies'} · Stock Bot`;
  scrollTo(0, 0);
}
addEventListener('hashchange', page);
$('detail').addEventListener('click', e => { if (e.target === $('detail')) $('detail').close(); });
page(); lens(document.querySelector('.side'));
pollLive(); pollNews(); pollStrategies();
setInterval(drawStatus, 5000);
