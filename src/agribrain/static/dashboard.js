import { plot } from './charts.js';

const get = id => document.getElementById(id);
const put = (id, text) => { get(id).textContent = text; };
const views = ['overview', 'seasonal', 'energy', 'finance'];
const ready = new Set(), latest = new Map();
const sliders = [...document.querySelectorAll('#conditions input[type="range"]')];
const percent = n => `${(n * 100).toFixed(1)}%`;
const usd = n => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', notation: 'compact', maximumFractionDigits: 2 }).format(n);
const fixed = (n, digits = 2) => n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
let current = JSON.parse(get('initial-data').textContent);

async function post(path, payload) {
  const response = await fetch(`api/${path}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);
  return result;
}

function renderField(data) {
  current = data;
  put('risk', percent(data.risk));
  put('risk-note', `${data.engine === 'ltc' ? 'LTC checkpoint' : 'Demo heuristic'} · not a probability`);
  put('angle', `${data.angle.toFixed(1)}°`);
  put('angle-note', `${data.angle_change > 0 ? '+' : ''}${data.angle_change.toFixed(1)}° from current tilt`);
  put('mode', data.mode);
  put('mode-note', data.conditions.frost || data.conditions.rain ? 'Manual scenario override' : 'Adaptive control policy');
  put('decision-message', data.message);
  get('dial-panel').setAttribute('transform', `rotate(${-data.angle} 230 163)`);
  get('dial-current').setAttribute('transform', `rotate(${-data.conditions.current_angle} 230 163)`);
  document.querySelector('.dial').setAttribute('aria-label', `Suggested tilt ${data.angle.toFixed(1)} degrees; current tilt ${data.conditions.current_angle} degrees.`);
}

function markSlider(slider) {
  const suffix = slider.name === 'duration' ? ' s' : slider.name === 'current_angle' ? '°' : '';
  const text = suffix ? `${slider.value}${suffix}` : Number(slider.value).toFixed(2);
  put(`out-${slider.name}`, text);
}

for (const slider of sliders) {
  markSlider(slider);
  slider.addEventListener('input', () => markSlider(slider));
}

async function run(form, error, task) {
  const button = form.querySelector('button');
  if (button.disabled) return;
  button.disabled = true;
  form.setAttribute('aria-busy', 'true');
  error.hidden = true;
  try { await task(); }
  catch (failure) {
    error.textContent = failure instanceof Error ? failure.message : 'The request failed.';
    error.hidden = false;
  } finally {
    button.disabled = false;
    form.removeAttribute('aria-busy');
  }
}

get('conditions').addEventListener('submit', event => {
  event.preventDefault();
  const form = event.currentTarget;
  void run(form, get('field-error'), async () => {
    const values = Object.fromEntries(sliders.map(el => [el.name, Number(el.value)]));
    for (const key of ['rain', 'frost']) values[key] = form.elements[key].checked;
    renderField(await post('analyze', values));
  });
});

get('export').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify({ exported_at: new Date().toISOString(),
    disclaimer: 'Research simulation only. No hardware control.', ...current }, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob), link = document.createElement('a');
  link.href = url; link.download = 'agribrain-field-report.json'; link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function renderMetrics(el, cards) {
  el.replaceChildren(...cards.map(([name, value, note, icon], i) => {
    const article = document.createElement('article');
    article.className = 'metric';
    article.innerHTML = `<div><span class="tile ${['amber', 'mint', 'blue'][i]}"><svg class="icon" aria-hidden="true"><use href="static/icons.svg#${icon}"/></svg></span><span class="metric-tag">0${i + 1} / ESTIMATE</span></div><p></p><strong></strong><small></small>`;
    article.querySelector('p').textContent = name;
    article.querySelector('strong').textContent = value;
    article.querySelector('small').textContent = note;
    return article;
  }));
}

function renderScenario(page, data) {
  const view = get(`view-${page}`), find = selector => view.querySelector(`[data-${selector}]`);
  let labels, metrics, series, title, note, unit, low, high;
  if (page === 'seasonal') {
    labels = data.months.map(row => `Y${row.year}·${String(row.month).padStart(2, '0')}`);
    const seriesFor = (key, name) => ({ name, values: data.months.map(m => 100 * m[key]) });
    series = [seriesFor('risk', 'Crop stress'), seriesFor('moisture', 'Soil moisture'), seriesFor('temperature', 'Temperature')];
    title = 'Synthetic field conditions'; unit = '%'; low = 0; high = 100;
    note = 'Each day is scored independently. Monthly averages summarize all generated days; this is not a weather forecast.';
    metrics = [['Peak monthly stress', percent(data.peak_risk), 'Highest monthly mean', 'activity'],
      ['Mean daily stress', percent(data.mean_risk), 'Across the full horizon', 'sprout'],
      ['Simulated days', fixed(data.days, 0), `${data.engine.toUpperCase()} engine · no leap days`, 'clock']];
  } else {
    const key = page === 'energy' ? 'kwh' : 'cash', divisor = page === 'energy' ? 1e6 : 1e6;
    labels = data.series.map(row => `Y${row.year}`);
    series = [['adaptive', 'Adaptive array'], ['fixed', 'Fixed tilt']].map(([which, name]) => ({ name, values: data.series.map(row => row[`${which}_${key}`] / divisor) }));
    if (page === 'energy') {
      title = 'Cumulative generation'; unit = 'GWh';
      note = 'Same array size for both systems. Fixed specific yield is 1,700 kWh/kWp/year. The tracking uplift is an assumption, not a measured result.';
      metrics = [['Array capacity', `${fixed(data.capacity_kwp / 1000)} MWp`, 'Rated DC capacity', 'layers'],
        ['Additional generation', `${fixed(data.extra_kwh / 1e6)} GWh`, `Over ${data.scenario.years} years`, 'bolt'],
        ['Assumed yield uplift', percent(data.assumptions.tracking_gain), 'Adaptive vs fixed tilt', 'trend']];
    } else {
      title = 'Undiscounted cumulative cash flow'; unit = 'USD M';
      note = 'Simple payback uses constant annual net income. Excludes discounting, taxes, degradation and financing; incentives and crop value are hypothetical.';
      metrics = [['Adaptive payback', data.payback_adaptive == null ? 'N/A' : `${data.payback_adaptive.toFixed(1)} yr`, `Fixed: ${data.payback_fixed == null ? 'N/A' : `${data.payback_fixed.toFixed(1)} yr`}`, 'clock'],
        ['Adaptive net income', usd(data.net_adaptive), 'Per year after operating cost', 'wallet'],
        ['Adaptive cash flow', usd(data.series.at(-1).adaptive_cash), `Through year ${data.scenario.years}`, 'trend']];
      const box = find('breakdown');
      box.replaceChildren(...Object.entries(data.annual_revenue).map(([label, amount]) => {
        const item = document.createElement('div'), strong = document.createElement('strong');
        strong.textContent = `${usd(amount)}/yr`;
        item.append(label[0].toUpperCase() + label.slice(1), strong);
        return item;
      }));
      box.hidden = false;
    }
  }
  find('chart-title').textContent = title;
  find('chart-unit').textContent = unit;
  find('note').textContent = note;
  renderMetrics(find('metrics'), metrics);
  plot(find('chart'), find('legend'), { title, series, labels, unit, low, high });
}

function runScenario(form, page) {
  return run(form, form.closest('.card').querySelector('[data-error]'), async () => {
    const inputs = Object.fromEntries([...new FormData(form)].map(([key, value]) => [key, Number(value)]));
    const result = await post(page === 'seasonal' ? 'seasonal' : 'project', inputs);
    latest.set(page, result);
    renderScenario(page, result);
    ready.add(page);
  });
}

for (const form of document.querySelectorAll('[data-scenario]')) {
  form.addEventListener('submit', event => { event.preventDefault(); void runScenario(form, form.dataset.scenario); });
}

function show() {
  const hash = location.hash.slice(1), page = views.includes(hash) ? hash : 'overview';
  for (const key of views) {
    get(`view-${key}`).hidden = key !== page;
    const link = document.querySelector(`[data-view="${key}"]`);
    if (key === page) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (page !== 'overview' && !ready.has(page)) void runScenario(document.querySelector(`[data-scenario="${page}"]`), page);
}

window.matchMedia('(max-width: 650px)').addEventListener('change', () => {
  for (const [page, data] of latest) renderScenario(page, data);
});
window.addEventListener('hashchange', show);
renderField(current);
show();
