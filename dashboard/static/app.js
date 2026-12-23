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
// There is no server: these are files that build_site.py rewrites on a schedule.
const get = async (name, key) => {
  const r = await fetch(`data/${name}${key ? `/${encodeURIComponent(key)}` : ''}.json`, { cache: 'no-cache' }); if (!r.ok) throw new Error(r.status); return r.json();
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
function drawStatus() {
  const el = $('status');
  if (!live) return;
  const now = Date.now() / 1000, q = live.quotes, x = live.session;
  if (!x) { el.replaceChildren(h('b', {}, 'Prices are unavailable.'), ' Yahoo Finance did not answer. Trying again.'); return; }
  const open = now >= x.open && now < x.close && now - x.last < 3 * 3600, late = open && now - q.at > 45 * 60;
  const state = open ? 'Market open' : 'Market closed';
  const last = `Last SPY trade ${sameDay(x.last, now) ? 'today' : day(x.last)} at ${time(x.last)} ${zone(x.last)}`;
  el.replaceChildren(h('b', {}, `${state}. `), `${last}. Prices saved ${ago(now - q.at)}.`, late ? ' Updates are running late.' : '', q.error ? ' The latest check failed, so these prices are older.' : '');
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
      l.drop != null && [h('dt', {}, 'Worst drop'), h('dd', {}, `${pct(l.drop, 0)}${all?.spyRisk.drop != null ? `, SPY ${pct(all.spyRisk.drop, 0)}` : ''}`)],
      l.swing != null && [h('dt', {}, 'Yearly swing'), h('dd', {}, `${l.swing.toFixed(0)}%${all?.spyRisk.swing != null ? `, SPY ${all.spyRisk.swing.toFixed(0)}%` : ''}`)],
      l.leverage && [h('dt', {}, 'Leverage'), h('dd', { class: 'lev' }, 'Yes, losses grow too')],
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
    `${n === 1 ? 'This one' : `These ${n}`} made more than holding SPY in the past test. ${best < 3 ? 'None is proven: we tried ' + live.tested + ' things, and the gains are small enough to be luck.' : 'That is past data and may not repeat.'}`;
  $('leaders').replaceChildren(...live.leaders.map(leader));
  const g = live.signals;
  $('source').textContent = ('This page is saved by GitHub about every 15 minutes in market hours and about once an hour otherwise. GitHub sometimes runs late, so check the time at the top. ') +
    `Prices come from Yahoo Finance's free feed. US prices are often close to real time, but some can be 15 minutes late or more. ` +
    (g.asOf ? `Holdings use closing prices through ${longDay(fromIso(g.asOf))}, and are worked out again after each close. Percentages are what each rule bought at its last trade, so they ignore drift since then.` : 'Holdings are not available yet.') +
    (g.asOf && g.asOf < g.expected ? ` A newer close (${g.expected}) is not in yet.` : '') + (g.error ? ` ${g.error}, so holdings may be out of date.` : '');
}
async function pollLive() {
  try { live = await get('live'); drawLive(); }
  catch (e) { console.error(e); $('status').replaceChildren(h('b', {}, 'Not updating.'), ' The page could not load its data. Trying again.'); }
  setTimeout(pollLive, 120000);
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
// ----- typed amounts -----
const USUAL = { start: 10000, month: 100 }, MOST = 1e8;
const money = { ...USUAL };
try { const kept = JSON.parse(localStorage.getItem('amounts')); for (const k in USUAL) if (kept?.[k] >= 0 && kept[k] <= MOST) money[k] = kept[k]; if (!money.start && !money.month) Object.assign(money, USUAL); } catch { /* private window: use the usual amounts */ }
const parse = text => { const t = text.replace(/[$,\s]/g, ''); return /^\d*\.?\d*$/.test(t) && +t <= MOST ? +t : null; };   // an empty box counts as 0
// Results scale with the money put in. `monthly` says what $1 added each month became, in the strategy and in SPY.
function fit(r, early = false) {
  const months = early ? 0 : money.month, lump = money.start / r.capital, m = r.monthly;
  if (months && !m) return { ...r, put: null, profit: null, after: null, odds: r.luck?.all, final: null, spy: null, noNews: null, sameStocks: null, gap: null };
  const put = money.start + (months ? months * m.n : 0), final = lump * r.final + (months ? months * m.grew : 0);
  const spy = lump * (r.capital + r.spy) + (months ? months * m.spy : 0) - put, profit = final - put;
  const x = early ? null : r.taxed, after = x && money.start * x.start + money.month * x.month - put, spyAfter = x && money.start * x.spyStart + money.month * x.spyMonth - put;
  const own = r.outcome === 'less' && r.profit > r.spy;   // beat SPY but not simply holding its own stocks
  return { ...r, put, final, profit, spy, after, spyAfter, odds: early ? null : r.luck?.all, gap: profit - spy, outcome: profit <= 0 ? 'lost' : profit > spy && !own ? 'worked' : 'less', own,
    noNews: r.noNews == null || months ? null : lump * r.noNews, sameStocks: r.sameStocks == null || months ? null : lump * r.sameStocks };
}
const tooSmall = r => r.need && money.start < r.need;
const about1 = v => `$${(+v.toPrecision(2)).toLocaleString('en-US')}`;
function amountNote() {
  const small = all.now.filter(tooSmall).length, waiting = money.month ? all.now.filter(r => !r.monthly).length : 0;
  $('amtnote').textContent = `The results below update to match. ${money.month ? '"Before 2017" uses only the starting amount. ' : ''}` +
    (small ? `${small} futures and options results are marked because one contract is bigger than your starting amount could hold, so you could not have copied them. ` : '') +
    (waiting ? `${waiting} results show n/a because they have no monthly history yet. ` : '') + 'Assumes you can buy part of a share.';
}
function setupAmounts() {
  const boxes = { start: $('amtstart'), month: $('amtmonth') }, show = () => { for (const k in boxes) { boxes[k].value = money[k].toLocaleString('en-US'); boxes[k].removeAttribute('aria-invalid'); } };
  const change = () => {
    const got = { start: parse(boxes.start.value), month: parse(boxes.month.value) };
    for (const k in boxes) got[k] == null ? boxes[k].setAttribute('aria-invalid', 'true') : boxes[k].removeAttribute('aria-invalid');
    if (got.start == null || got.month == null) { $('amtnote').textContent = 'Type a plain dollar amount up to $100 million, such as 2500.'; return; }
    if (!got.start && !got.month) { $('amtnote').textContent = 'Type an amount above 0 in at least one box.'; return; }
    Object.assign(money, got);
    try { localStorage.setItem('amounts', JSON.stringify(money)); } catch { /* not saved in a private window */ }
    if (all) drawAmounts();
  };
  for (const k in boxes) { boxes[k].addEventListener('input', change); boxes[k].addEventListener('change', () => { if (parse(boxes[k].value) === money[k]) boxes[k].value = money[k].toLocaleString('en-US'); }); }
  $('amounts').addEventListener('submit', e => e.preventDefault());
  $('amtreset').addEventListener('click', () => { Object.assign(money, USUAL); show(); change(); });
  show();
}
const view = { period: 'now', outcome: 'all', kind: 'all', find: '', sort: 'profit', down: true };
const OUTCOME = { worked: ['Beat SPY', 'M4 12l5 5L20 6', 'up'], less: ['Made less than SPY', 'M5 12h14', ''], lost: ['Lost money', 'M6 6l12 12M18 6L6 18', 'down'] };
function badge(r) {
  const [text, d, cls] = OUTCOME[r.outcome];
  const words = r.outcome === 'less' && (r.own ?? r.profit > r.spy) ? 'Behind its own stocks' : text;
  return h('span', { class: `verdict ${cls}` }, s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d })), words);
}
const title = r => r.kind === 'mix' ? `${r.name} + news` : r.name;
const KIND = { price: 'Price rule', news: 'News rule', mix: 'With news', deriv: 'Futures or options', fund: 'Fund' };
// How real the prices behind each futures and options test are
const DATA = {
  'options index': ['Options, from a Cboe index', 'Uses real option prices, as a paper portfolio run by Cboe. It has no single trades to list, so trades counts how often the option was replaced.'],
  'modelled futures': ['Futures, modelled', 'Worked out from fund returns minus the T-bill rate, not from real futures trades.'],
  'real futures prices': ['Futures, real prices', 'Uses real daily settlement prices of VIX futures.'],
  'real fund': ['Real fund', 'A real fund that could be bought. Holding it is one trade.'],
};
const about = r => r.kind === 'mix' ? `Only when ${r.newsRule}` : r.kind === 'deriv' ? DATA[r.data]?.[0] ?? r.data : r.kind === 'fund' ? (r.group === 'fund' ? 'Real fund' : r.group) : KIND[r.kind];
const COLS = [
  ['name', 'Strategy', r => h('div', {}, h('button', { class: 'link', type: 'button' }, title(r)), h('small', {}, [about(r), r.from > '2017-12-31' && view.period === 'now' && `, since ${r.from.slice(0, 4)}`, r.leverage && h('span', { class: 'lev' }, ', uses leverage'), tooSmall(r) && h('span', { class: 'lev' }, `, needs about ${about1(r.need)}`)]))],
  ['outcome', 'Outcome', r => r.put == null ? 'n/a' : badge(r), 'l'],
  ['put', 'You put in', r => usd(r.put)],
  ['profit', 'Profit', r => h('span', { class: 'profit' }, usd(r.profit))],
  ['after', 'After tax', r => r.after == null ? h('span', { class: 'sub' }, r.put == null ? 'n/a' : 'not estimated') : h('div', {}, usd(r.after), r.after > r.spyAfter && h('small', {}, 'beats SPY'))],
  ['drop', 'Worst drop', r => pct(r.drop, 0)],
  ['gap', 'Versus SPY', gapCell],
  ['trades', 'Trades', r => num(r.trades)],
  ['sharpe', 'Return for risk', r => r.sharpe.toFixed(2).replace('-', '−')],
  ['odds', 'Chance of luck', r => r.odds == null ? 'n/a' : h('div', {}, chance(r.odds), h('small', {}, `${chance(r.luck.alone)} alone`))],
];
const chance = p => p > 99 ? 'over 99%' : p < 1 ? 'under 1%' : `${Math.round(p)}%`;
const cols = () => COLS.filter(([k]) => view.period === 'now' || !['after', 'odds'].includes(k));   // no tax or luck estimate before 2017
const TAX = 'After tax is an estimate for a regular US account: 22% on interest and gains held a year or less, 15% on longer gains and most dividends, no state tax, and everything sold on the last day.';
const LUCK = 'Chance of luck is how often a strategy with no real edge would look this good. "All tests" allows for how many we tried, so it is the fairer number.';
let span = [0, 1];
function gapCell(r) {
  if (r.gap == null) return 'n/a';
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
    seg('kind', [['all', 'All types'], ['price', 'Price rules'], ['news', 'News rules'], ['mix', 'With news'], ['deriv', 'Futures and options'], ['fund', 'Other funds']], 'Type'),
    h('input', { class: 'glass dark-glass', type: 'search', placeholder: 'Find a strategy', 'aria-label': 'Find a strategy', value: view.find, oninput: e => { view.find = e.target.value; drawTable(); } }));
}
function benchRow() {
  const b = all.now.find(r => r.kind === 'price' && r.from === all.now.reduce((a, r) => r.from < a ? r.from : a, '9')), k = all.spyRisk, f = fit(b);
  const cells = ['Holding SPY', '', usd(f.put), usd(f.spy), f.spyAfter == null ? 'n/a' : usd(f.spyAfter), pct(k.drop, 0), '', money.month ? '' : '1', k.sharpe.toFixed(2), ''];
  return h('tr', { class: 'bench' }, cells.map(c => h('td', {}, c)));
}
function drawTable() {
  const rows = view.period === 'now' ? all.now.map(r => fit(r)) : all.early.map(r => fit(r, true));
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
  const head = cols().map(([k, label, , cls]) => h('th', { class: cls, scope: 'col', 'aria-sort': view.sort === k ? (view.down ? 'descending' : 'ascending') : null },
    h('button', { type: 'button', 'data-sort': k, onclick: () => {
      view.down = view.sort === k ? !view.down : !['name', 'odds'].includes(k); view.sort = k; drawTable();
      document.querySelector(`[data-sort=${k}]`).focus();
    } }, label + (view.sort === k ? (view.down ? ' ↓' : ' ↑') : ''))));
  const mixEmpty = view.period === 'early' && view.kind === 'mix';
  $('table').replaceChildren(shown.length ? h('table', { class: 'data' }, h('thead', {}, h('tr', {}, head)),
    h('tbody', {}, view.period === 'now' && benchRow(), shown.map(r => h('tr', { 'data-key': r.key, onclick: () => openDetail(r) }, cols().map(([, , cell, cls]) => h('td', { class: cls }, cell(r)))))))
    : h('p', { class: 'empty' }, mixEmpty ? 'Results before 2017 for news mixes are inside each mix. Choose "2017 to now" and open one.' : 'Nothing matches these filters.'));
}
function drawAmounts() { drawCounts(); drawTable(); drawBorrow(); amountNote(); }
function drawStrategies() { $('method').textContent = `${TAX} ${LUCK}`; drawFilters(); drawAmounts(); drawSingle(); drawBroad(); }
function drawCounts() {
  const now = all.now.map(r => fit(r)).map((r, i) => r.put == null ? { ...all.now[i], put: null } : r), solo = now.filter(r => r.kind === 'price' || r.kind === 'news'), funds = now.filter(r => r.kind === 'fund'), derivs = now.filter(r => r.kind === 'deriv'), mixes = now.filter(r => r.kind === 'mix'), is = (l, o) => l.filter(r => r.outcome === o).length;
  const first = solo.reduce((a, b) => a.from <= b.from ? a : b);
  $('range').textContent = `Tested on ${longDay(fromIso(first.from))} to ${longDay(fromIso(first.to))}`;
  const split = o => h('p', { class: 'sub' }, `${many(is(solo, o), 'strategy', 'strategies')}, ${many(is(mixes, o), 'news mix', 'news mixes')}${derivs.length ? `, ${is(derivs, o)} futures or options` : ''}${funds.length ? `, ${many(is(funds, o), 'other fund', 'other funds')}` : ''}`);
  setTiles($('counts'), [
    tile('Tried', num(now.length), h('p', { class: 'sub' }, `${solo.length} strategies, ${mixes.length} news mixes${derivs.length ? `, ${derivs.length} futures or options` : ''}${funds.length ? `, ${funds.length} other funds` : ''}`)),
    tile('Beat holding SPY', num(is(now, 'worked')), split('worked')),
    tile('Made money, but less', num(is(now, 'less')), split('less')),
    tile('Lost money', num(is(now, 'lost')), split('lost')),
    tile('Just holding SPY', signed(first.spy), h('p', { class: 'sub' }, `Profit on ${usd(first.put)} put in${money.month ? ` over ${first.monthly.n} months` : ''}`)),
  ]);
  const lucky = now.filter(r => r.luck).sort((a, b) => a.luck.all - b.luck.all)[0], taxed = now.filter(r => r.after != null), won = taxed.filter(r => r.after > r.spyAfter).length;
  const helped = all.now.filter(r => r.kind === 'mix' && r.profit > r.noNews).length;
  const picks = mixes.filter(r => r.chosen).map(r => r.periods.find(p => p.label === '2022 onwards')).filter(Boolean), kept = picks.filter(p => p.profit > p.noNews).length;
  $('proof').textContent = (lucky ? `Beating SPY here is not proof. Counting all ${lucky.luck.tests} tests, even the strongest result, ${title(lucky)}, has a ${chance(lucky.luck.all)} chance of being luck${lucky.luck.all > 5 ? ', and 5% is the usual limit' : ''}. ${all.single?.mainLuck && lucky.key === 'sp_2x' ? `Counting the ${num(all.single.tests)} single stock tests too, it is ${all.single.mainLuck}%. ` : ''}` : 'Beating SPY here is not proof. ') +
    (taxed.length ? `After tax, ${won} of ${taxed.length} beat SPY. ` : '') +
    (mixes.length ? `Adding news raised profit in ${helped} of ${mixes.length} mixes. Of the ${picks.length} mixes picked on 2017 to 2021, ${kept} still beat ${picks.length === 1 ? 'its' : 'their'} no-news version from 2022.` : '') +
    (derivs.some(r => r.outcome === 'worked') ? ` ${is(derivs, 'worked')} of ${derivs.length} futures and options tests beat SPY${derivs.filter(r => r.outcome === 'worked').every(r => r.leverage) ? ', using borrowed exposure that also makes crashes worse' : ''}.` : '');
}
function drawBorrow() {
  const x = money.start / 10000, slice = p => (p.match(/(\d+)% of account/)?.[1] ?? 100) / 100;
  const catch_ = p => /^Margin loan/.test(p) && money.start < 2000 ? 'Not allowed: a margin loan needs at least $2,000' : /^Calls/.test(p) && money.start * slice(p) < 2342 ? 'Modelled option prices. Your slice may be too small for one contract, which cost about $2,300 in November 2026' : /call/i.test(p) ? 'Modelled option prices' : '';
  $('borrowamt').textContent = usd(money.start);
  $('borrowcard').hidden = !all.borrow.length || !money.start;
  if (all.borrow.length) $('borrow').replaceChildren(h('table', { class: 'data' },
    h('thead', {}, h('tr', {}, ['Plan', 'Typical result', 'Worst result', 'Made money', 'Beat SPY', 'Margin call', 'Lost 90% or more'].map(x => h('th', { scope: 'col' }, x)))),
    h('tbody', {}, all.borrow.map(b => h('tr', { class: /^Hold SPY/.test(b.plan) ? 'bench' : null }, h('td', {}, b.plan, catch_(b.plan) && h('small', { class: catch_(b.plan) === 'Modelled option prices' ? null : 'lev' }, catch_(b.plan))), h('td', { class: 'profit' }, usd(x * b.typical_final)), h('td', {}, usd(x * b.worst_final)),
      ...['made_money_pct', 'beat_spy_pct', 'margin_call_pct', 'wiped_out_pct'].map(k => h('td', {}, b[k] == null ? 'n/a' : `${Math.round(b[k])}%`)))))));
}
function drawSingle() {
  const s = all.single;
  $('singlecard').hidden = !s;
  if (!s) return;
  const n = Object.keys(s.by).length, of = (a, b) => `${a} of ${b}`, table = (heads, rows) => h('table', { class: 'data' }, h('thead', {}, h('tr', {}, heads.map(x => h('th', { scope: 'col' }, x)))), h('tbody', {}, rows));
  const ruleName = r => [r.strategy, r.strategy === 'Volatility managed' && h('small', { class: 'lev' }, 'can borrow up to half the account')];
  $('singlenote').replaceChildren(h('b', {}, `Mostly not. ${s.beat} of ${s.tests} tests (${Math.round(100 * s.beat / s.tests)}%) beat simply holding the same stock. `),
    `We tried ${s.rules.length} timing rules on each of the ${n} stocks from the History page, with ${usd(s.capital)} put in once. After tax, ${s.beatTax} did. ` +
    `Of the ${s.wonBoth[1]} wins we could also test before 2017, only ${s.wonBoth[0]} had won back then too. Counting all ${num(s.allTests)} tests we have run, even the strongest win has a ${chance(s.bestLuck)} chance of being luck. ` +
    `The ${n} were picked because people know them today, so companies that failed are missing.`);
  $('single').replaceChildren(table(['Rule', 'Beat holding', 'After tax', 'Before 2017', 'Smaller worst drop', 'Typical profit', 'Typical if held'], s.rules.map(r => h('tr', {}, h('td', {}, ruleName(r)),
    h('td', { class: 'profit' }, of(r.beat_hold, r.stocks)), h('td', {}, of(r.beat_hold_after_tax, r.stocks)), h('td', {}, of(r.early_beat_hold, r.early_stocks)), h('td', {}, of(r.smaller_drop, r.stocks)), h('td', {}, usd(r.median_profit)), h('td', {}, usd(r.median_hold_profit))))));
  const pick = $('singlepick'), was = pick.value;
  pick.replaceChildren(...Object.entries(s.by).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([t, x]) => h('option', { value: t, selected: t === was }, `${x.name} (${t})`)));
  pick.onchange = () => {
    const x = s.by[pick.value], won = x.rules.filter(r => r[4]).length;
    $('onenote').textContent = `${won} of ${x.rules.length} rules beat holding ${x.name}. ${usd(s.capital)} from ${longDay(fromIso(x.from))} to ${longDay(fromIso(s.to))}, after trading costs and before tax. A win here could easily be luck.`;
    $('one').replaceChildren(table(['Rule', 'Profit', 'Versus holding it', 'Worst drop', 'Trades'], [
      h('tr', { class: 'bench' }, h('td', {}, `Holding ${x.name}`), h('td', {}, usd(x.hold)), h('td', {}, ''), h('td', {}, pct(x.holdDrop, 0)), h('td', {}, '1')),
      ...x.rules.map(([i, profit, drop, trades]) => h('tr', {}, h('td', {}, ruleName(s.rules[i])), h('td', { class: 'profit' }, usd(profit)), h('td', {}, signed(profit - x.hold)), h('td', {}, pct(drop, 0)), h('td', {}, num(trades))))]));
  };
  pick.onchange();
}
function drawBroad() {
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
    h('div', { class: 'top' }, h('div', {}, h('h2', { id: 'dname' }, title(r)), h('p', { class: 'sub' }, about(r))),
      h('button', { class: 'close', type: 'button', onclick: () => box.close() }, 'Close')),
    r.kind === 'deriv' ? h('p', {}, r.rule, ' ', h('span', { class: 'sub' }, DATA[r.data]?.[1] ?? '')) : r.rule ? h('p', {}, r.rule, ' ', h('span', { class: 'sub' }, `Trades: ${r.universe}. Source: `, link ? h('a', { href: r.source, target: '_blank', rel: 'noopener noreferrer' }, new URL(r.source).hostname.replace('www.', '')) : r.source, '.')) : '',
    h('p', {}, badge(r)),
    h('dl', { class: 'facts' }, fact('You put in', usd(r.put)), fact('Profit', usd(r.profit)), fact('Final value', usd(r.final)), fact('Holding SPY', usd(r.spy)),
      r.after != null && fact('Profit after tax', usd(r.after)), r.after != null && fact('SPY after tax', usd(r.spyAfter)),
      r.odds != null && fact('Chance of luck, all tests', chance(r.luck.all)), r.odds != null && fact('Chance of luck, alone', chance(r.luck.alone)), r.odds != null && fact('Moves with SPY', `${r.luck.beta.toFixed(1).replace('-', '−')}x`),
      r.noNews != null && fact('Same without news', usd(r.noNews)), r.sameStocks != null && fact('Holding its stocks', usd(r.sameStocks)), fact('Trades', num(r.trades)),
      fact('Win rate', r.win == null ? 'n/a' : `${Math.round(r.win)}%`), r.yearly != null && fact('Per year', pct(r.yearly, 1)), fact('Worst drop', pct(r.drop, 0)), r.swing != null && fact('Yearly swing', `${r.swing.toFixed(0)}%`), fact('Return for risk', r.sharpe.toFixed(2).replace('-', '−')),
      r.t != null && fact(r.kind === 'mix' ? 'Gain from news, t-stat' : 'Edge score, t-stat', r.t.toFixed(1))),
    h('p', { class: 'sub' }, `${longDay(fromIso(r.from))} to ${longDay(fromIso(r.to))}, ${money.month && !early ? `${usd(money.start)} at the start plus ${usd(money.month)} a month, ` : ''}after trading costs.${tooSmall(r) ? ` It needs whole contracts, so an account under about ${about1(r.need)} could not have copied it.` : ''}${r.leverage ? ' This one uses leverage, so losses are magnified too.' : ''} Yearly swing is how much the value moves around in a typical year. Return for risk is the Sharpe ratio, and higher is better.${r.t == null ? '' : ' A t-stat under about 3 could be luck, given how many we tried.'}`),
    r.odds == null ? '' : h('p', { class: 'sub' }, `${LUCK} "Moves with SPY" above 1x means extra market risk, which the luck score does not count against it.`), early ? '' : h('p', { class: 'sub' }, r.taxed ? TAX : 'After-tax profit is not estimated here, because this mixes stock and options that are taxed differently.'), chart, more);
  if (r.periods) chart.replaceWith(h('div', {}, h('h3', {}, 'Did it hold up in each period?'), h('p', { class: 'sub' }, `Profit on ${usd(r.capital)} put in once.`), h('table', { class: 'data' },
    h('thead', {}, h('tr', {}, ['Period', 'Profit with news', 'Without news', 'Holding SPY'].map(x => h('th', {}, x)))),
    h('tbody', {}, r.periods.map(p => h('tr', {}, h('td', {}, p.label), h('td', { class: 'profit' }, usd(p.profit)), h('td', {}, usd(p.noNews)), h('td', {}, usd(p.spy))))))));
  box.dataset.key = key; if (!box.open) box.showModal(); box.scrollTop = 0;
  if (early) { more.replaceChildren(h('p', { class: 'sub' }, 'The backtester saves trade lists and daily values only for 2017 to now.')); return; }
  try {
    const d = await get('strategy', key);
    if (box.dataset.key !== key || !box.open) return;
    if (!r.periods && d.curve.length && r.put != null) {
      const pts = d.curve.map(([x, v, spy, dep, spyDep]) => [fromIso(x), money.start * v / r.capital + money.month * (dep ?? 0), spy == null ? null : money.start * spy / r.capital + money.month * (spyDep ?? 0)]), years = [];
      for (let y = +r.from.slice(0, 4) + 1; y <= +r.to.slice(0, 4); y++) years.push(Date.UTC(y, 0, 1) / 1000);
      const both = [{ name: r.name, color: 'var(--s1)', points: pts.map(p => [p[0], p[1]]) }];
      if (pts.some(p => p[2] != null)) both.push({ name: 'Holding SPY', color: 'var(--ink)', points: pts.map(p => [p[0], p[2]]) });
      const plot = h('div', { class: 'chart' });
      chart.replaceChildren(h('h3', {}, money.month ? 'Account value' : `Value of ${usd(money.start)}`), h('div', { class: 'legend' }, both.map(b => h('span', {}, h('i', { class: 'key', vars: { '--c': b.color } }), b.name))), plot);
      lineChart(plot, both, { height: 240, xTicks: years, label: 'Account value over time against holding SPY. Use the arrow keys to read values.',
        fmtX: (t, full) => full ? longDay(t) : new Date(t * 1000).getUTCFullYear(), fmtY: short, fmtTip: v => usd(v) });
    }
    const p = d.position, t = d.trades;
    more.replaceChildren(
      r.kind === 'deriv' ? '' : h('p', {}, h('b', {}, 'Holding now: '), p ? `${words(p.weights)}, since ${longDay(p.since)}.` : r.kind === 'mix' ? 'not worked out live for news mixes.' : d.lastHeld.length ? `not worked out live. On ${r.to} the backtest held ${d.lastHeld.join(', ')}.` : `not worked out live. The backtest held nothing on ${r.to}.`),
      !t.total ? '' : h('h3', { style: 'margin:18px 0 4px' }, t.total > t.rows.length ? `Newest ${t.rows.length} of ${num(t.total)} trades` : `${num(t.total)} ${t.total === 1 ? 'trade' : 'trades'}`), !t.total ? '' : h('p', { class: 'sub' }, `As tested with ${usd(r.capital)} and nothing added.`),
      !t.total ? '' : h('div', { class: 'scroll' }, h('table', { class: 'data' }, h('thead', {}, h('tr', {}, r.kind === 'deriv' ? ['Market', 'Opened', 'Closed', 'Capital in', 'Profit', 'Return'].map(x => h('th', { scope: 'col' }, x)) : ['Ticker', 'Bought', 'Sold', 'Capital in', 'Profit', 'Return'].map(x => h('th', { scope: 'col' }, x)))),
        h('tbody', {}, t.rows.map(x => h('tr', {}, h('td', {}, x.ticker, x.direction && h('small', {}, x.direction === 'short' ? 'Bet on a fall' : 'Bet on a rise')), h('td', {}, x.entry_date), h('td', {}, x.status === 'closed' ? x.exit_date : 'still open'), h('td', {}, usd(x.capital_in)),
          h('td', { class: 'profit' }, usd(x.profit)), h('td', {}, pct(x.return_pct, 1))))))));
  } catch (e) { console.error(e); more.replaceChildren(h('p', {}, 'Could not load the trades. Close this and try again.')); }
}
async function pollStrategies() {
  try { const d = await get('strategies'); if (d.version !== all?.version) { all = d; drawStrategies(); if (live) drawLive(); } }
  catch (e) { console.error(e); if (!all) $('range').textContent = 'Could not read the results files. Trying again.'; }
  setTimeout(pollStrategies, 60000);
}

// ---------- paper trading ----------
let paper;
const PAPER_COLORS = {};
function drawRule(p) {
  const r = p.rule, j = p.judged, begun = Object.keys(j.accounts).length > 0, names = Object.fromEntries(p.accounts.map(a => [a.key, a.name]));
  $('ruletitle').textContent = j.final ? 'Pass or fail result' : 'Pass or fail rule';
  $('ruledates').textContent = `Set on ${longDay(fromIso(r.set))}, before the first pretend trade. ${j.final ? `Judged on the ${longDay(fromIso(j.asOf))} close.` : `Judged on ${longDay(fromIso(r.check))}.`} It will not be changed.`;
  $('ruletext').textContent = r.text;
  const mark = (ok, yes, no) => h('span', { class: `verdict ${ok ? 'up' : 'down'}` }, s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d: OUTCOME[ok ? 'worked' : 'lost'][1] })), ok ? yes : no);
  $('rulerows').replaceChildren(h('table', { class: 'data' }, h('thead', {}, h('tr', {}, ['Strategy', 'Versus SPY', 'Worst drop', "SPY's worst drop", j.final ? 'Result' : 'If judged today', 'Chance of passing by luck'].map(x => h('th', { scope: 'col' }, x)))),
    h('tbody', {}, Object.entries(r.luck.each).map(([k, luck]) => { const a = j.accounts[k]; return h('tr', {}, h('td', {}, names[k] ?? k),
      h('td', {}, a ? signed(Math.round(a.gap)) : 'n/a'), h('td', {}, a ? pct(a.drop, 1) : 'n/a'), h('td', {}, a ? pct(j.spyDrop, 1) : 'n/a'),
      h('td', {}, !a ? 'No trades yet' : j.final ? mark(a.pass, 'Pass', 'Fail') : a.pass ? 'Would pass' : 'Would fail'), h('td', {}, `about ${luck}%`)); }))));
  $('ruleluck').replaceChildren(h('b', {}, '12 months is too short to rule out luck. '), `If none of the 4 had any real edge, there would still be about a ${r.luck.any}% chance that at least one passes. So a pass means "keep watching", not "proven" and not "use real money".`);
  $('rulehow').textContent = `${r.how} The luck figures are our estimates from how these strategies moved against SPY since 2017.`;
}
function drawPaper() {
  const p = paper, on = p.accounts.length > 0;
  $('papercard').hidden = p.days.length < 2; $('papertradescard').hidden = !p.trades.length; $('papertiles').hidden = !on;
  $('papernote').textContent = 'This is pretend money. It tests the strategies on days that had not happened yet, so nobody could tune them to fit. Expect it to take many months before it says much.';
  drawRule(p);
  if (!on) {
    $('paperstatus').textContent = 'Not started yet';
    $('paperaccounts').replaceChildren(h('p', { class: 'empty' }, 'The first record is saved the next time GitHub updates this page.'));
    return;
  }
  const last = p.days.at(-1).session, spy = p.accounts.find(a => a.key === 'SPY'), rest = p.accounts.filter(a => a.key !== 'SPY').sort((a, b) => b.value - a.value);
  p.accounts.filter(a => a.key !== 'SPY').map(a => a.key).sort().forEach((k, i) => { PAPER_COLORS[k] = COLORS[i % 4]; }); PAPER_COLORS.SPY = 'var(--ink)';
  $('paperstatus').textContent = `Started after the ${longDay(fromIso(p.started))} close. ` + (p.days.length > 1 ? `Recorded through ${longDay(fromIso(last))}, ${many(p.days.length - 1, 'trading day', 'trading days')} so far.` : 'First orders go in at the next open.') + (last < p.expected ? ' The newest close is not recorded yet.' : '');
  const gain = a => 100 * (a.value / p.capital - 1);
  setTiles($('papertiles'), [spy, ...rest].map(a => tile(a.name, usd(a.value), h('p', {}, move(gain(a)), h('span', { class: 'sub' }, a === spy ? ' since the start' : ` ${signed(Math.round(a.value - spy.value))} vs SPY`)))));
  if (p.days.length > 1) {
    const lines = [...rest, spy].map(a => ({ name: a.name, color: PAPER_COLORS[a.key], points: p.days.map(d => [fromIso(d.session), d.values[a.key]]), now: a.value })), xs = p.days.map(d => fromIso(d.session));
    $('paperlegend').replaceChildren(...lines.map(l => h('span', {}, h('i', { class: 'key', vars: { '--c': l.color } }), l.name, h('b', {}, usd(l.now)))));
    lineChart($('paperchart'), lines, { zero: p.capital, xTicks: xs, label: 'Pretend account values at each close. Use the arrow keys to read values.',
      fmtX: (t, full) => full ? longDay(t) : new Date(t * 1000).toLocaleDateString([], { month: 'short', day: 'numeric' }), fmtY: v => usd(v), fmtTip: v => usd(v, 2) });
  }
  const orders = a => a.order ? `Buy or keep ${words(Object.fromEntries(Object.entries(a.order.weights).filter(([, w]) => w)))}` : 'None';
  const holds = a => words(Object.fromEntries(Object.entries(a.hold).map(([k, v]) => [k, v / a.value])));
  $('paperaccounts').replaceChildren(h('table', { class: 'data' }, h('thead', {}, h('tr', {}, ['Account', 'Started with', 'Value', 'Profit', 'Versus SPY', 'Worst drop', 'Trades', 'Costs', 'Holds', 'Next order'].map((x, i) => h('th', { scope: 'col', class: i > 7 ? 'l' : null }, x)))),
    h('tbody', {}, [spy, ...rest].map(a => h('tr', { class: a === spy ? 'bench' : null }, h('td', {}, a.name), h('td', {}, usd(p.capital)), h('td', {}, usd(a.value, 2)), h('td', { class: 'profit' }, usd(a.value - p.capital, 2)),
      h('td', {}, a === spy ? '' : usd(a.value - spy.value, 2)), h('td', {}, pct(a.drop, 1)), h('td', {}, num(a.trades)), h('td', {}, usd(a.costs, 2)), h('td', { class: 'l wrap' }, holds(a)), h('td', { class: 'l wrap' }, orders(a)))))));
  $('papertrades').replaceChildren(h('table', { class: 'data' }, h('thead', {}, h('tr', {}, ['Account', 'Day', 'Ticker', 'Action', 'Amount', 'Opening price', 'Cost'].map(x => h('th', { scope: 'col' }, x)))),
    h('tbody', {}, p.trades.map(t => h('tr', {}, h('td', {}, t.account), h('td', {}, t.session), h('td', {}, t.ticker), h('td', {}, t.amount > 0 ? 'Bought' : 'Sold'), h('td', {}, usd(Math.abs(t.amount), 2)), h('td', {}, usd(t.price, 2)), h('td', {}, usd(t.fee, 2)))))));
}
async function pollPaper() {
  try { paper = await get('paper'); drawPaper(); }
  catch (e) { console.error(e); if (!paper) $('paperstatus').textContent = 'Could not load the record. Trying again.'; }
  setTimeout(pollPaper, 600000);
}

// ---------- history ----------
let past;
const seen = {}, look = { span: 'y10', stock: 'AAPL', sort: 'grew', down: true };
const START = 10000, SPANS = [['y1', '1 year'], ['y5', '5 years'], ['y10', '10 years'], ['y20', '20 years'], ['y30', '30 years'], ['all', 'All']];
const times = g => 100 * (g - 1);
const big = v => v >= 1e6 ? `$${(v / 1e6).toLocaleString('en-US', { maximumFractionDigits: v < 1e7 ? 1 : 0 })} million` : usd(v);
const short = v => v >= 1e6 ? `$${+(v / 1e6).toPrecision(3)}M` : v >= 1000 ? `$${+(v / 1000).toPrecision(3)}K` : usd(v);
const growth = v => Math.abs(v) >= 1000 ? `${v < 0 ? '−' : '+'}${Math.round(Math.abs(v)).toLocaleString('en-US')}%` : pct(v, 0);
const prices = name => seen[name] ??= get('history', name).catch(e => { delete seen[name]; throw e; });
const gapWords = (a, b) => { const n = Math.round((fromIso(b) - fromIso(a)) / 86400 / 30.44); return n < 1 ? 'under a month' : n < 24 ? many(n, 'month', 'months') : `${+(n / 12).toFixed(1)} years`; };
function drawHistory() {
  const crash = past.crashes.find(c => c.key === look.span), pick = past.stocks.find(x => x.key === look.stock) ?? past.stocks[0], mine = pick.spans[look.span];
  const every = look.span === 'all', words = crash ? crash.name : every ? 'its whole history' : `the last ${SPANS.find(x => x[0] === look.span)[1].replace('1 year', 'year')}`;
  $('histstatus').textContent = `Prices through ${longDay(fromIso(past.asOf))}. Dividends are counted as reinvested.`;
  const select = h('select', { class: 'glass dark-glass', 'aria-label': 'Stock', onchange: e => { look.stock = e.target.value; drawHistory(); $('histfilters').querySelector('select').focus(); } },
    [...past.stocks].sort((a, b) => a.name.localeCompare(b.name)).map(x => h('option', { value: x.key, selected: x === pick }, `${x.name} (${x.key})`)));
  $('histfilters').replaceChildren(h('div', { class: 'seg glass dark-glass', role: 'group', 'aria-label': 'Period' }, SPANS.map(([k, text]) =>
    h('button', { type: 'button', 'data-span': k, 'aria-pressed': String(look.span === k), onclick: () => { look.span = k; look.sort = 'grew'; look.down = true; drawHistory(); $('histfilters').querySelector(`[data-span=${k}]`).focus(); } }, text))), select);
  const m = past.market[look.span], grown = every ? pick.spans.all.market : m.grew, y = past.years, year = v => v == null ? '' : `, ${pct(v, 1)} a year`;
  const marketYearly = every ? 100 * (grown ** (365.25 * 86400 / (fromIso(past.asOf) - fromIso(pick.from))) - 1) : m.yearly;
  setTiles($('histtiles'), [
    tile(crash ? '$10,000 in the US market, at the low' : 'US market turned $10,000 into', big(START * grown), h('p', { class: 'sub' }, growth(times(grown)) + (crash ? '' : year(marketYearly)))),
    mine ? tile(crash ? `$10,000 in ${pick.name}, same day` : `${pick.name} turned $10,000 into`, big(START * mine.grew), h('p', { class: 'sub' }, growth(times(mine.grew)) + (crash ? '' : year(mine.yearly))))
      : tile(pick.name, 'n/a', h('p', { class: 'sub' }, `Price history starts ${longDay(fromIso(pick.from))}`)),
    tile('Worst drop on the way', mine ? pct(mine.drop, 0) : 'n/a', h('p', { class: 'sub' }, `${mine ? pick.name : 'No prices then'}${every ? '' : `. US market ${pct(m.drop, 0)}`}`)),
    tile(`Years the market rose since ${y.from}`, `${y.up} of ${y.n}`, h('p', { class: 'sub' }, `Best ${y.best[0]}, ${pct(y.best[1], 0)}. Worst ${y.worst[0]}, ${pct(y.worst[1], 0)}`)),
  ]);
  $('histtitle').textContent = crash ? `${crash.name}: what happened to $10,000` : `What $10,000 became over ${words}`;
  drawPast(crash, pick, mine);
  $('crashes').replaceChildren(h('table', { class: 'data' }, h('thead', {}, h('tr', {}, ['Crash', 'High', 'Low', 'US market', 'Time to fall', 'Back to its high', pick.name].map(x => h('th', { scope: 'col' }, x)))),
    h('tbody', {}, [...past.crashes].reverse().map(c => h('tr', { 'data-key': c.key, class: c === crash ? 'bench' : null, onclick: () => { look.span = c.key; look.sort = 'grew'; look.down = true; drawHistory(); $('history').scrollIntoView(); } },
      h('td', {}, h('button', { class: 'link', type: 'button', 'aria-pressed': String(c === crash) }, c.name)), h('td', {}, longDay(fromIso(c.peak))), h('td', {}, longDay(fromIso(c.low))), h('td', { class: 'profit' }, pct(c.fall, 0)),
      h('td', {}, gapWords(c.peak, c.low)), h('td', {}, c.back ? `after ${gapWords(c.peak, c.back)}` : 'not yet'), h('td', {}, pick.spans[c.key] ? pct(times(pick.spans[c.key].grew), 0) : 'n/a'))))));
  drawPastStocks(crash, words, every);
}
function drawPastStocks(crash, words, every) {
  const rows = past.stocks.filter(x => x.spans[look.span]).map(x => ({ ...x, ...x.spans[look.span] })).map(x => ({ ...x, edge: x.grew - x.market })), none = past.stocks.length - rows.length;
  const cols = [['name', 'Stock', r => h('button', { class: 'link', type: 'button' }, `${r.name} (${r.key})`)], every && ['from', 'Since', r => longDay(fromIso(r.from))], ['grew', '$10,000 became', r => h('span', { class: 'profit' }, big(START * r.grew))],
    ['change', 'Change', r => growth(times(r.grew))], !crash && look.span !== 'y1' && ['yearly', 'Per year', r => pct(r.yearly, 1)], ['edge', 'US market, same days', r => big(START * r.market)], ['drop', 'Worst drop', r => pct(r.drop, 0)]].filter(Boolean);
  const val = r => look.sort === 'change' ? r.grew : r[look.sort];
  rows.sort((a, b) => { const x = val(a), y = val(b); return (typeof x === 'string' ? x.localeCompare(y) : x - y) * (look.down ? -1 : 1); });
  const beat = rows.filter(r => r.edge > 0).length;
  $('histlisttitle').textContent = crash ? `${crash.name}: how well-known stocks did` : `How ${rows.length} well-known stocks did over ${every ? 'their whole history' : words}`;
  const s = past.survivors;
  $('histlistnote').replaceChildren(h('b', {}, 'This list flatters stocks. '), `It has companies people still know today, so ones that failed, like Enron and Lehman Brothers, are missing. Free price feeds drop them. `,
    s ? `Of the ${s.then} S&P 500 companies on file for the start of 2000, only ${s.still} have stayed in under the same ticker. Others were bought, shrank, changed ticker or failed. ` : '',
    `Here ${beat} of ${rows.length} beat the US market, but that is not your chance of picking a winner.`, none ? ` ${many(none, 'stock is', 'stocks are')} left out because ${none === 1 ? 'its' : 'their'} prices start later.` : '');
  $('histlistnote').hidden = !rows.length;
  $('histstocks').replaceChildren(!rows.length ? h('p', { class: 'empty' }, 'Free stock prices only go back to 1970, so this crash has the whole market but no single stocks.') : h('table', { class: 'data' }, h('thead', {}, h('tr', {}, cols.map(([k, label]) => h('th', { scope: 'col', 'aria-sort': look.sort === k ? (look.down ? 'descending' : 'ascending') : null },
    h('button', { type: 'button', 'data-past': k, onclick: () => { look.down = look.sort === k ? !look.down : !['name', 'from', 'drop'].includes(k); look.sort = k; drawPastStocks(crash, words, every); document.querySelector(`[data-past=${k}]`).focus(); } }, label + (look.sort === k ? (look.down ? ' ↓' : ' ↑') : '')))))),
    h('tbody', {}, rows.map(r => h('tr', { 'data-key': r.key, class: r.key === look.stock ? 'bench' : null, onclick: () => { look.stock = r.key; drawHistory(); $('history').scrollIntoView(); } }, cols.map(([, , cell]) => h('td', {}, cell(r))))))));
}
async function drawPast(crash, pick, mine) {
  const box = $('histchart'), ask = box.dataset.ask = `${look.span} ${pick.key}`;
  try {
    const [market, stock] = await Promise.all([prices('market'), mine ? prices(pick.key) : null]);
    if (box.dataset.ask !== ask) return;
    const D = market.dates, on = d => { const n = Date.parse(d + 'T00:00:00Z') / 864e5; let i = D.findIndex(x => x > n); return (i < 0 ? D.length : i) - 1; };
    const end = D.length - 1, back = new Date(past.asOf + 'T00:00:00Z');
    const a = crash ? on(crash.peak) : look.span === 'all' ? stock.from : (back.setUTCFullYear(back.getUTCFullYear() - +look.span.slice(1)), on(back.toISOString().slice(0, 10)));
    const b = crash?.back ? on(crash.back) : end, step = Math.max(1, Math.ceil((b - a) / 900)), at = [];
    for (let i = a; i < b; i += step) at.push(i);
    at.push(b);
    const line = f => at.map(i => [D[i] * 86400 + 43200, START * f.v[i - f.from] / f.v[a - f.from]]);
    const lines = [mine && { name: pick.name, color: 'var(--s1)', points: line(stock) }, { name: 'Whole US market', color: 'var(--ink)', points: line(market) }].filter(Boolean);
    const all = lines.flatMap(l => l.points.map(p => p[1])), log = Math.max(...all) / Math.min(...all) > 20, days = D[b] - D[a], ticks = [];
    const from = new Date(D[a] * 864e5), months = days > 1500 ? 12 : days > 500 ? 6 : days > 150 ? 2 : 1;
    for (let d = new Date(Date.UTC(from.getUTCFullYear(), Math.ceil((from.getUTCMonth() + 1) / months) * months, 1)); d / 864e5 <= D[b]; d.setUTCMonth(d.getUTCMonth() + months)) ticks.push(d / 1000 + 43200);
    $('histsub').textContent = (crash ? `From the high on ${longDay(fromIso(crash.peak))} ${crash.back ? `until the market was back to it on ${longDay(fromIso(crash.back))}` : 'to now'}. ` : `From ${longDay(D[a] * 86400 + 43200)}. `) +
      (log ? 'Each step up the side multiplies the money, so early years stay visible.' : '');
    $('histlegend').replaceChildren(...lines.map(l => h('span', {}, h('i', { class: 'key', vars: { '--c': l.color } }), l.name, h('b', {}, big(l.points.at(-1)[1])))));
    lineChart(box, lines, { zero: START, xTicks: ticks, log, height: 300, label: `What $10,000 became in ${lines.map(l => l.name).join(' and ')}. Use the arrow keys to read values.`,
      fmtX: (t, full) => full ? longDay(t) : months === 12 ? new Date(t * 1000).getUTCFullYear() : new Date(t * 1000).toLocaleDateString([], { month: 'short', year: 'numeric' }), fmtY: short, fmtTip: v => usd(v) });
  } catch (e) { console.error(e); if (box.dataset.ask === ask) { box.watch?.disconnect(); box.replaceChildren(h('p', { class: 'empty' }, 'Could not load this chart. Pick the period again to retry.')); } }
}
async function pollHistory() {
  try {
    const d = await get('history');
    if (d.asOf !== past?.asOf || d.code !== past.code || d.stocks.length !== past.stocks.length) {
      past = d; for (const k in seen) delete seen[k];
      drawHistory();
      $('histfine').textContent = `The US market line is every US-listed stock since ${d.marketFrom.slice(0, 4)}, including companies that failed, from Kenneth French's free data library. That file ends ${longDay(fromIso(d.joined))}, and later days follow SPY. ` +
        `Its falls differ a little from the S&P 500 numbers you may have read, which leave dividends out. Stock prices come from Yahoo Finance and go back to 1970 at most. Not adjusted for inflation, taxes or trading costs. Past results may not repeat.`;
    }
  } catch (e) { console.error(e); if (!past) $('histstatus').textContent = 'Could not load past prices. Trying again.'; }
  setTimeout(pollHistory, 600000);
}

// ---------- pages ----------
function page() {
  const pages = { live: 'Live', strategies: 'Strategies', history: 'History', paper: 'Paper trading' }, name = location.hash.slice(1) in pages ? location.hash.slice(1) : 'live';
  for (const id in pages) $(id).hidden = id !== name;
  for (const a of document.querySelectorAll('.side a')) a.getAttribute('href') === `#${name}` ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  document.title = `${pages[name]} · Stock Bot`;
  scrollTo(0, 0);
}
addEventListener('hashchange', page);
$('detail').addEventListener('click', e => { if (e.target === $('detail')) $('detail').close(); });
page(); setupAmounts(); lens(document.querySelector('.side'));
pollLive(); pollNews(); pollStrategies(); pollPaper(); pollHistory();
setInterval(drawStatus, 5000);
