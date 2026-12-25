// Снимок карточки «Настройки сети» с макета station_mock.py.  node netshot.mjs <url> <out.png> [light|dark]
import { chromium } from 'playwright';
const [, , url, out, scheme = 'light'] = process.argv;
const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome', args: ['--no-sandbox'] });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2, colorScheme: scheme, locale: 'ru-RU' })).newPage();
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(1500);
const b = await page.locator('#k-netset').boundingBox();
await page.screenshot({ path: out, clip: { x: b.x - 12, y: b.y - 12, width: b.width + 24, height: b.height + 24 }, fullPage: true });
await browser.close();
