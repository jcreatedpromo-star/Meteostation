// Screenshots of the custom station page served by ui/mock2.py. The page keeps sensor history
// only while it is open, so for the picture an hour of history is filled in through window.station.
import { chromium } from 'playwright';
const [, , url, out, width = '1280', height = '900', scheme = 'light', extra = ''] = process.argv;
const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({
  viewport: { width: +width, height: +height }, deviceScaleFactor: 2, colorScheme: scheme,
  isMobile: +width < 600, hasTouch: +width < 600, locale: 'ru-RU',
});
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(1500);
await page.evaluate(() => {
  const st = window.station, now = Date.now();
  let seed = 11;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) - 0.5;
  for (const [id, amp, d] of [['sensor/Temperature', 0.25, 1], ['sensor/Humidity', 1.5, 0], ['sensor/Pressure', 0.5, 1]]) {
    const end = st.S[id].value, pts = [];
    let v = 0, dv = 0;
    for (let i = 0; i < 120; i++) { dv = dv * 0.85 + rnd() * amp * 0.12; v += dv; pts.push(v); }
    const shift = end - pts[pts.length - 1];
    st.H[id] = pts.map((p, i) => [now - (119 - i) * 30000, +(p + shift).toFixed(d)]);
  }
  st.render();
});
if (extra.includes('log')) await page.click('#k-log summary');
await page.waitForTimeout(600);
await page.screenshot({ path: out, fullPage: !extra.includes('viewport') });
if (errors.length) console.log('page errors:', errors);
await browser.close();
