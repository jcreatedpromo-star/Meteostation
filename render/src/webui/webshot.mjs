// Screenshots of the mocked station web UI. Icon requests to the Iconify API are answered
// locally from @iconify-json/mdi, the same data the real API returns.
import { chromium } from 'playwright';
import fs from 'node:fs';

const [, , url, out, width = '1280', height = '900', scheme = 'light'] = process.argv;
const mdi = JSON.parse(fs.readFileSync(new URL('./node_modules/@iconify-json/mdi/icons.json', import.meta.url)));

function iconReply(names) {
  const icons = {}, aliases = {}, not_found = [];
  for (const n of names) {
    if (mdi.icons[n]) icons[n] = mdi.icons[n];
    else if (mdi.aliases?.[n]) { aliases[n] = mdi.aliases[n]; const p = mdi.aliases[n].parent; icons[p] = mdi.icons[p]; }
    else not_found.push(n);
  }
  return { prefix: 'mdi', icons, aliases, width: mdi.width || 24, height: mdi.height || 24, not_found };
}

const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({
  viewport: { width: +width, height: +height }, deviceScaleFactor: 2, colorScheme: scheme,
  isMobile: +width < 600, hasTouch: +width < 600,
});
const page = await ctx.newPage();
await page.route(/api\.(iconify\.design|simplesvg\.com|unisvg\.com)/, (route) => {
  const u = new URL(route.request().url());
  const names = (u.searchParams.get('icons') || '').split(',').filter(Boolean);
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(iconReply(names)) });
});
const misses = [];
page.on('requestfailed', (r) => misses.push(r.url()));
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(3500);
await page.screenshot({ path: out, fullPage: true });
if (misses.length) console.log('failed requests:', misses.filter((u) => !u.includes('/events')));
await browser.close();
