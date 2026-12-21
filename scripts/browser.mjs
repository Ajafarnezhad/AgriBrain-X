import assert from 'node:assert/strict';
import { mkdir, readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = fileURLToPath(new URL('../docs/screenshots/', import.meta.url));
const baseURL = process.env.AGRI_URL || 'http://127.0.0.1:4561';
const capture = process.argv.includes('--capture');
if (capture) await mkdir(root, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
const errors = [];

try {
  const page = await browser.newPage({ baseURL, viewport: { width: 1440, height: 1120 }, deviceScaleFactor: 1 });
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => { if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`); });
  const shot = async (p, filename) => {
    if (capture) await p.screenshot({ path: `${root}${filename}.png`, fullPage: true, animations: 'disabled' });
  };
  await page.goto('/');
  await page.waitForFunction(() => document.querySelector('#risk').textContent !== '—');
  await shot(page, '01-field-monitor');
  for (const [name, value] of [['sun', '.93'], ['temperature', '.84'], ['moisture', '.18'], ['duration', '42']]) {
    await page.locator(`[name=${name}]`).evaluate((slider, next) => {
      slider.value = next;
      slider.dispatchEvent(new Event('input', { bubbles: true }));
    }, value);
  }
  await page.getByRole('button', { name: 'Run field analysis' }).click();
  await page.getByText('Crop protection', { exact: true }).waitFor();
  assert.equal(await page.locator('#risk').textContent(), '100.0%');
  await shot(page, '06-drought-scenario');
  await page.locator('[name=rain]').check();
  await page.getByRole('button', { name: 'Run field analysis' }).click();
  await page.getByText('Rain collection', { exact: true }).waitFor();
  assert.equal(await page.locator('#angle').textContent(), '75.0°');
  await page.locator('[name=frost]').check();
  await page.getByRole('button', { name: 'Run field analysis' }).click();
  await page.getByText('Frost protection', { exact: true }).waitFor();
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Export report' }).click();
  const download = await downloadPromise;
  const report = JSON.parse(await readFile(await download.path(), 'utf8'));
  assert.equal(report.angle, 180);
  assert.equal(report.conditions.rain, true);
  for (const [tab, heading, filename] of [
    ['Seasonal lab', 'Synthetic field conditions', '02-seasonal-lab'],
    ['Energy outlook', 'Cumulative generation', '03-energy-outlook'],
    ['Financial model', 'Undiscounted cumulative cash flow', '04-financial-model'],
  ]) {
    await page.getByRole('link', { name: tab }).click();
    await page.getByRole('img', { name: new RegExp(heading) }).waitFor();
    await shot(page, filename);
  }
  await page.locator('#finance-panels').fill('1234');
  const [recalculated] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith('/api/project') && response.ok()),
    page.getByRole('button', { name: 'Run scenario' }).click(),
  ]);
  assert.equal((await recalculated.json()).scenario.panels, 1234);
  const mobile = await browser.newPage({ baseURL, viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  mobile.on('pageerror', error => errors.push(error.message));
  await mobile.goto('/');
  await mobile.waitForFunction(() => document.querySelector('#risk').textContent !== '—');
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
  await shot(mobile, '05-mobile-monitor');
  assert.deepEqual(errors, []);
  console.log('Browser checks passed: four views, dry-heat scenario, rain/frost, JSON export, scenario recalculation, mobile layout.');
} finally {
  await browser.close();
}
