// Real result lookups through a headless browser (Streamlit runs over a websocket,
// so plain HTTP can't press "View result"). Heavier per user, so use fewer VUs.
//   k6 run -e BASE_URL=http://<ec2-dns> -e VUS=20 loadtest/result_lookup_browser.js
import { browser } from 'k6/browser';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import { Trend } from 'k6/metrics';

const BASE = __ENV.BASE_URL || 'http://localhost';
const students = new SharedArray('students', () => JSON.parse(open('./students.json')));
const lookupTime = new Trend('result_lookup_ms', true);

export const options = {
  scenarios: {
    lookups: {
      executor: 'constant-vus',
      vus: Number(__ENV.VUS || 10),
      duration: __ENV.DURATION || '2m',
      options: { browser: { type: 'chromium' } },
    },
  },
  thresholds: {
    checks: ['rate>0.95'],
    result_lookup_ms: ['p(95)<3000'],
  },
};

export default async function () {
  const s = students[Math.floor(Math.random() * students.length)];
  const page = await browser.newPage();
  let ok = false;
  try {
    await page.setExtraHTTPHeaders({ 'X-Loadtest': 'campus-k6' });
    await page.goto(BASE, { waitUntil: 'load' });
    const roll = page.locator('input[aria-label="Roll number"]');
    await roll.waitFor({ timeout: 20000 });
    await roll.fill(s.roll);
    await page.locator('input[aria-label="Registration number"]').fill(s.reg);
    const t0 = Date.now();
    await page.locator('button:has-text("View result")').click();
    await page.locator('text=Statement of marks').waitFor({ timeout: 15000 });
    lookupTime.add(Date.now() - t0);
    ok = true;
  } catch (e) {
    console.error(`lookup failed for roll ${s.roll}: ${e}`);
  } finally {
    check(ok, { 'result shown': (v) => v === true });
    await page.close();
  }
}
