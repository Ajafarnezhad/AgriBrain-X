const SVG = 'http://www.w3.org/2000/svg';
const colors = ['#278052', '#728188', '#996422'];

function node(name, attributes, text) {
  const el = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
  if (text !== undefined) el.textContent = text;
  return el;
}

export function plot(chart, legend, { title, series, labels, unit, low, high }) {
  const mobile = window.matchMedia('(max-width: 650px)').matches;
  const width = mobile ? 420 : 720, height = 220;
  const left = 53, right = width - 18, top = 14, bottom = height - 31;
  low ??= Math.min(0, ...series.flatMap(s => s.values));
  high ??= Math.max(1, ...series.flatMap(s => s.values));
  const x = i => left + (right - left) * i / Math.max(1, labels.length - 1);
  const y = v => bottom - (bottom - top) * (v - low) / (high - low);
  const pretty = n => Number(n.toPrecision(3)).toLocaleString('en-US');
  const svg = node('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', 'aria-label': `${title} (${unit})` });
  svg.append(node('desc', {}, series.map(s => `${s.name}: ${pretty(s.values[0])} at ${labels[0]} and ${pretty(s.values.at(-1))} at ${labels.at(-1)}.`).join(' ')));
  for (let i = 0; i <= 4; i++) {
    const value = low + (high - low) * i / 4;
    svg.append(node('line', { x1: left, x2: right, y1: y(value), y2: y(value), stroke: '#dce8df', 'stroke-dasharray': i === 0 ? '' : '3 4' }));
    svg.append(node('text', { x: left - 7, y: y(value) + 4, 'text-anchor': 'end' }, pretty(value)));
  }
  if (low < 0 && high > 0) svg.append(node('line', { x1: left, x2: right, y1: y(0), y2: y(0), stroke: '#95aa9c' }));
  const slots = Math.min(labels.length - 1, mobile ? 4 : 6);
  for (let i = 0; i <= slots; i++) {
    const index = slots ? Math.round(i * (labels.length - 1) / slots) : 0;
    svg.append(node('text', { x: x(index), y: height - 8, 'text-anchor': i === 0 ? 'start' : i === slots ? 'end' : 'middle' }, labels[index]));
  }
  legend.replaceChildren();
  series.forEach(({ name, values }, index) => {
    const ink = colors[index], points = values.map((v, i) => `${x(i)},${y(v)}`);
    if (index === 0) svg.append(node('polygon', { points: `${x(0)},${y(Math.max(0, low))} ${points.join(' ')} ${x(points.length - 1)},${y(Math.max(0, low))}`, fill: ink, opacity: '.12' }));
    svg.append(node('polyline', { points: points.join(' '), fill: 'none', stroke: ink, 'stroke-width': 2.6, 'stroke-linejoin': 'round', 'stroke-dasharray': index === 1 ? '6 4' : '' }));
    values.forEach((value, i) => {
      if (values.length <= 20 || i === values.length - 1) {
        const dot = node('circle', { cx: x(i), cy: y(value), r: 3, fill: '#fff', stroke: ink, 'stroke-width': 1.5 });
        dot.append(node('title', {}, `${labels[i]} · ${name}: ${pretty(value)} ${unit}`));
        svg.append(dot);
      }
    });
    const item = document.createElement('span'), swatch = document.createElement('i');
    swatch.style.setProperty('--line', ink);
    item.append(swatch, name);
    legend.append(item);
  });
  chart.replaceChildren(svg);
}
