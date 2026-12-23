// Small SVG charts. Text always goes in as text, never as HTML.
const NS = 'http://www.w3.org/2000/svg';
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'vars') for (const [n, x] of Object.entries(v)) el.style.setProperty(n, x);
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat().filter(k => k != null && k !== false));
  return el;
}
export function s(tag, props = {}, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(props)) el.setAttribute(k, v);
  el.append(...kids);
  return el;
}
const path = pts => pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join('');

export function spark(points, base) {
  const ys = [...points.map(p => p[1]), base], lo = Math.min(...ys), hi = Math.max(...ys), t0 = points[0][0], t1 = points.at(-1)[0];
  const y = v => 31 - 28 * (v - lo) / (hi - lo || 1), x = t => 196 * (t - t0) / (t1 - t0 || 1);
  const pts = points.map(p => [x(p[0]), y(p[1])]);
  return s('svg', { viewBox: '0 0 200 34', preserveAspectRatio: 'none', 'aria-hidden': 'true' },
    s('line', { x1: 0, x2: 200, y1: y(base), y2: y(base), stroke: 'var(--base)', 'vector-effect': 'non-scaling-stroke' }),
    s('path', { d: `${path(pts)}L${pts.at(-1)[0]} 34L0 34Z`, fill: 'var(--s1)', opacity: .1 }),
    s('path', { d: path(pts), fill: 'none', stroke: 'var(--s1)', 'stroke-width': 2, 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke' }));
}

function ticks(lo, hi, want = 5) {
  const raw = (hi - lo) / want || 1, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * p).find(v => v >= raw);
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step) out.push(Math.abs(v) < step / 1e6 ? 0 : v);
  return out;
}

// Round steps for a scale where each step multiplies the value
function logTicks(lo, hi) {
  const out = [];
  for (let e = Math.floor(Math.log10(lo)); 10 ** e <= hi; e++) for (const m of [1, 2, 5]) if (m * 10 ** e >= lo && m * 10 ** e <= hi) out.push(m * 10 ** e);
  if (out.length <= 7) return out;
  const tens = out.filter(v => Math.abs(Math.log10(v) - Math.round(Math.log10(v))) < 1e-9);
  return tens;
}

// series: [{name, color, points: [[x, y|null], ...]}], all sharing the same x values
export function lineChart(box, series, { height = 270, zero, x0, x1, xTicks, fmtX, fmtY, fmtTip = fmtY, label, log = false }) {
  const draw = () => {
    const w = box.clientWidth;
    if (!w) return;
    const left = 52, right = 10, top = 10, bottom = 26, xs = series[0].points.map(p => p[0]);
    const ys = series.flatMap(q => q.points.map(p => p[1])).filter(v => v != null);
    if (zero != null) ys.push(zero);
    let lo = Math.min(...ys), hi = Math.max(...ys);
    const F = log ? Math.log : v => v;
    if (log) { const k = (hi / lo) ** .04; lo /= k; hi *= k; } else { const pad = (hi - lo) * .06 || .5; lo -= pad; hi += pad; }
    const a = x0 ?? xs[0], b = x1 ?? xs.at(-1);
    const X = v => left + (w - left - right) * (v - a) / (b - a || 1), Y = v => top + (height - top - bottom) * (F(hi) - F(v)) / (F(hi) - F(lo));
    const svg = s('svg', { height, viewBox: `0 0 ${w} ${height}`, role: 'img', tabindex: 0, 'aria-label': label });
    for (const v of (log ? logTicks : ticks)(lo, hi)) svg.append(
      s('line', { class: v === zero ? 'zero' : 'grid', x1: left, x2: w - right, y1: Y(v), y2: Y(v) }),
      s('text', { x: left - 8, y: Y(v) + 4, 'text-anchor': 'end' }, fmtY(v)));
    let lastX = -99;
    for (const v of xTicks) {
      const px = X(v);
      if (px - lastX < 58 || px > w - 20 || px < left) continue;
      svg.append(s('text', { x: px, y: height - 6, 'text-anchor': 'middle' }, fmtX(v))); lastX = px;
    }
    for (const q of series) {
      const pts = q.points.filter(p => p[1] != null).map(p => [X(p[0]), Y(p[1])]);
      if (!pts.length) continue;
      svg.append(s('path', { d: path(pts), fill: 'none', stroke: q.color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }),
        s('circle', { cx: pts.at(-1)[0], cy: pts.at(-1)[1], r: 4, fill: q.color, stroke: 'var(--ring)', 'stroke-width': 2 }));
    }
    const hair = s('line', { y1: top, y2: height - bottom, stroke: 'var(--ink-2)', visibility: 'hidden' });
    svg.append(hair);
    const tip = h('div', { class: 'tip', hidden: true });
    let at = xs.length - 1;
    const show = i => {
      at = Math.max(0, Math.min(xs.length - 1, i));
      const px = X(xs[at]);
      hair.setAttribute('x1', px); hair.setAttribute('x2', px); hair.setAttribute('visibility', 'visible');
      tip.replaceChildren(h('span', {}, fmtX(xs[at], true)), ...series.filter(q => q.points[at]?.[1] != null).map(q =>
        h('div', {}, h('i', { class: 'key', vars: { '--c': q.color } }), h('b', {}, fmtTip(q.points[at][1])), h('span', {}, q.name))));
      tip.hidden = false;
      tip.style.left = `${px > w / 2 ? Math.max(0, px - tip.offsetWidth - 12) : Math.min(w - tip.offsetWidth, px + 12)}px`;
    };
    const hide = () => { tip.hidden = true; hair.setAttribute('visibility', 'hidden'); };
    svg.addEventListener('pointermove', e => {
      const v = a + (e.clientX - svg.getBoundingClientRect().left - left) / (w - left - right) * (b - a);
      show(xs.reduce((m, x, i) => Math.abs(x - v) < Math.abs(xs[m] - v) ? i : m, 0));
    });
    svg.addEventListener('pointerleave', hide);
    svg.addEventListener('focus', () => svg.matches(':focus-visible') && show(at));
    svg.addEventListener('blur', hide);
    svg.addEventListener('keydown', e => {
      const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (d) { e.preventDefault(); show(at + d); }
    });
    box.replaceChildren(svg, tip);
  };
  box.watch?.disconnect();
  let last = 0;
  box.watch = new ResizeObserver(() => { if (box.clientWidth !== last) { last = box.clientWidth; draw(); } });
  box.watch.observe(box);
  last = box.clientWidth; draw();
}

// Bends the background at the rim of a glass panel. Chromium only; elsewhere the panel keeps its plain blur.
let lenses = 0;
export function lens(el) {
  if (!navigator.userAgentData || matchMedia('(prefers-reduced-transparency: reduce)').matches) return;
  const id = `lens${++lenses}`, holder = s('svg', { width: 0, height: 0, style: 'position:absolute', 'aria-hidden': 'true' });
  document.body.append(holder);
  new ResizeObserver(() => {
    const w = Math.round(el.offsetWidth), t = Math.round(el.offsetHeight), rim = 22;
    if (!w || !t) return;
    const c = Object.assign(document.createElement('canvas'), { width: w, height: t }), g = c.getContext('2d'), img = g.createImageData(w, t);
    for (let y = 0, i = 0; y < t; y++) for (let x = 0; x < w; x++, i += 4) {
      const dx = Math.min(x, w - 1 - x), dy = Math.min(y, t - 1 - y), f = d => d < rim ? (1 - d / rim) ** 2 : 0;
      img.data[i] = 128 + 127 * f(dx) * (x < w / 2 ? 1 : -1);
      img.data[i + 1] = 128 + 127 * f(dy) * (y < t / 2 ? 1 : -1);
      img.data[i + 2] = 128; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    holder.replaceChildren(s('filter', { id, x: 0, y: 0, width: w, height: t, filterUnits: 'userSpaceOnUse', 'color-interpolation-filters': 'sRGB' },
      s('feImage', { href: c.toDataURL(), x: 0, y: 0, width: w, height: t, result: 'm' }),
      s('feDisplacementMap', { in: 'SourceGraphic', in2: 'm', scale: 70, xChannelSelector: 'R', yChannelSelector: 'G' })));
    el.style.backdropFilter = `blur(5px) url(#${id}) blur(5px) saturate(170%)`;
  }).observe(el);
}
